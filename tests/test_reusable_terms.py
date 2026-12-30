"""Exercise glossary reuse through the editor, CLI and exported MV data."""

import json
import os
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from rpgtranslate import editor, games, jobs, provider


class ReusableTerms(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(
            patch.dict(os.environ, RPGTRANSLATE_HOME=str(self.root / "state"))
        )
        self.game = self.root / "game"
        self.out = self.root / "out"
        self.data = self.game / "data"
        self.data.mkdir(parents=True)
        self.write("System", {})
        (self.game / "js").mkdir()
        (self.game / "js/plugins.js").write_text(
            'var $plugins = [{"name":"YEP_MessageCore","status":true,"parameters":{}}];'
        )
        self.profile = provider.Profile(batch=1, concurrency=1, retries=0)
        self.prompts = []
        # A distinct answer for each role makes accidental extra inference visible.
        self.answers = {
            "name": "Lina",
            "enemy": "Leena",
            "speaker": "Lena",
            "item": "Starlight",
            "skill": "Starshine",
        }
        self.request = self.enterContext(
            patch.object(provider.Profile, "request", side_effect=self.respond)
        )

    def write(self, stem, records):
        (self.data / f"{stem}.json").write_text(json.dumps(records))

    def project(self):
        p = editor.Project(self.game, "en", "ja")
        self.addCleanup(p.close)
        return p

    def respond(self, route, payload=None):
        if route == "/models":
            return {"data": [{"id": "demo", "context_length": 16384}]}
        prompt = json.loads(payload["messages"][1]["content"])
        self.prompts.append(prompt)
        reply = {}
        for row in prompt["lines"]:
            if row["kind"] == "dialogue":
                marker = "[[RT0]]" if row["text"].startswith("[[RT0]]") else ""
                value = f"{marker}Line {len(self.prompts)}"
            else:
                value = self.answers[row["kind"]]
            reply[str(row["id"])] = value
        return {"choices": [{"message": {"content": json.dumps(reply)}}]}

    def calls(self):
        return Counter(r["kind"] for p in self.prompts for r in p["lines"])

    def characters(self):
        self.write("Actors", [None, {"name": "リナ"}])
        self.write("Enemies", [None, {"name": "リナ"}])
        commands = [
            {"code": 401, "parameters": [line]}
            for line in (r"\N<リナ>朝だ", r"\N<リナ>朝だ", "リナ", "星明かり")
        ]
        self.write("CommonEvents", [None, {"list": commands}])

    def equipment(self):
        for stem in ("Items", "Skills"):
            self.write(stem, [None, {"name": "星明かり"}])

    def test_one_request_per_term_with_separate_dialogue_and_export(self):
        self.characters()
        self.equipment()
        before = games.manifest(self.game)
        p = self.project()
        # Single-row batches and multiple workers must not race to choose a spelling.
        self.profile.concurrency = 2
        state = p.fill(self.profile)
        self.assertFalse(state["errors"])
        self.assertEqual(p.done, len(p.rows))
        self.assertEqual(self.calls(), {"name": 1, "item": 1, "dialogue": 4})
        labels = {r.unit.kind: r.value for r in p.rows if r.unit.kind != "dialogue"}
        self.assertEqual(
            labels,
            {
                "name": "Lina",
                "enemy": "Lina",
                "speaker": "Lina",
                "item": "Starlight",
                "skill": "Starlight",
            },
        )
        lines = [r for r in p.rows if r.unit.kind == "dialogue"]
        self.assertEqual(len({r.key for r in lines}), 4)
        self.assertTrue(all("Line " in r.value for r in lines))
        self.assertEqual(
            next(
                q["glossary"]
                for q in self.prompts
                if q["lines"][0]["kind"] == "dialogue"
                and q["lines"][0]["text"] == "リナ"
            ),
            {"リナ": "Lina"},
        )
        self.request.reset_mock()
        self.assertEqual(p.export(self.out)["patch"], "verified")
        self.assertEqual(p.verify(self.out)["patch"], "verified")
        self.request.assert_not_called()
        commands = json.loads((self.out / "data/CommonEvents.json").read_text())[1][
            "list"
        ]
        for c in commands[:2]:
            self.assertTrue(c["parameters"][0].startswith(r"\N<Lina>Line "))
        self.assertEqual(games.manifest(self.game), before)

    def test_saved_term_seeds_missing_rows_but_not_an_explicit_retranslation(self):
        self.characters()
        p = self.project()
        rows = {r.unit.kind: r for r in p.rows}
        p.edit(p.positions[rows["enemy"].key], "Lyn")
        select = {rows[k].key: 0 for k in ("name", "speaker")}
        p.fill(self.profile, selection=select)
        self.assertFalse(self.prompts)
        self.assertEqual(
            [rows[k].value for k in ("name", "enemy", "speaker")], ["Lyn"] * 3
        )
        self.assertFalse(rows["dialogue"].value)
        target = rows["speaker"]
        p.fill(self.profile, selection={target.key: target.revision})
        self.assertEqual(self.calls(), {"speaker": 1})
        self.assertEqual(target.value, "Lena")
        self.assertEqual(rows["name"].value, "Lyn")
        self.assertEqual(rows["enemy"].value, "Lyn")

    def test_conflicting_saved_spellings_are_never_overwritten_or_assumed(self):
        self.characters()
        p = self.project()
        rows = {r.unit.kind: r for r in p.rows}
        p.edit(p.positions[rows["name"].key], "First")
        p.edit(p.positions[rows["enemy"].key], "Second")
        p.fill(self.profile, selection={rows["speaker"].key: 0})
        self.assertEqual(self.calls(), {"speaker": 1})
        self.assertEqual(
            [rows[k].value for k in ("name", "enemy", "speaker")],
            ["First", "Second", "Lena"],
        )

    def test_failed_anchor_does_not_leave_conflicting_followers(self):
        self.characters()
        self.answers["name"] = ""
        p = self.project()
        p.fill(self.profile)
        translated = {r.value for r in p.rows if r.unit.kind in ("enemy", "speaker")}
        self.assertEqual(len(translated), 1)
        self.assertNotIn("", translated)
        self.assertEqual(self.calls()["enemy"] + self.calls()["speaker"], 1)

    def test_manual_conflict_appears_in_review_and_clears_on_correction(self):
        self.characters()
        p = self.project()
        rows = {r.unit.kind: r for r in p.rows}
        a, b = rows["name"], rows["enemy"]
        p.edit(p.positions[a.key], "A")
        p.edit(p.positions[b.key], "B")
        self.assertTrue(a.term_warning and b.term_warning)
        p.close()
        p = self.project()
        self.assertTrue(p.all_rows[a.key].term_warning)
        p.edit(p.positions[b.key], "A")
        self.assertFalse(
            p.all_rows[a.key].term_warning or p.all_rows[b.key].term_warning
        )

    def test_identical_text_across_different_families_stays_independent(self):
        self.write("Actors", [None, {"name": "光"}])
        self.write("Map001", {"displayName": "光", "events": []})
        self.write("Skills", [None, {"name": "光"}])
        self.write("Items", [None, {"name": "光"}, {"name": "光の石"}])
        p = self.project()
        p.fill(self.profile)
        self.assertEqual(self.calls(), {"name": 2, "item": 2})
        self.assertEqual(p.by_location["data/Actors.json", "/1/name"].value, "Lina")
        self.assertEqual(
            p.by_location["data/Skills.json", "/1/name"].value, "Starlight"
        )

    def test_saved_value_must_be_valid_for_the_destination(self):
        self.characters()
        p = self.project()
        rows = {r.unit.kind: r for r in p.rows}
        # A '>' may be displayed in a plain field, but cannot close a name box.
        p.edit(p.positions[rows["enemy"].key], "Unit > 1")
        p.fill(self.profile, selection={rows["speaker"].key: 0})
        self.assertEqual(self.calls(), {"speaker": 1})
        self.assertEqual(rows["speaker"].value, "Lena")
        self.assertEqual(rows["enemy"].value, "Unit > 1")

    def test_unrelated_renames_do_not_block_compared_names(self):
        self.write(
            "CommonEvents",
            [
                None,
                {
                    "list": [
                        {"code": 111, "parameters": [4, 1, 1, "昼"]},
                        {"code": 320, "parameters": [1, "夜"]},
                        {"code": 320, "parameters": [2, "朝"]},
                        {"code": 320, "parameters": [3, "夕"]},
                    ]
                },
            ],
        )
        p = self.project()
        state = p.fill(self.profile)
        self.assertEqual(len(state["errors"]), 1)
        self.assertIn("actor names", state["errors"][0]["reason"])
        rows = {r.unit.text: r for r in p.rows}
        self.assertEqual(rows["朝"].value, rows["夕"].value)
        self.assertEqual(rows["朝"].value, "Lina")
        self.assertEqual(sum(bool(rows[k].value) for k in ("昼", "夜")), 1)
        bad = next(r for r in p.rows if r.issue)
        p.edit(p.positions[bad.key], "Lina")
        with self.assertRaisesRegex(provider.Fault, "distinct"):
            p.export(self.out)
        p.edit(p.positions[bad.key], "Other")
        self.assertEqual(p.export(self.out)["patch"], "verified")

    def test_cli_anchor_failure_retries_follower_and_offline_keeps_missing_source(self):
        self.equipment()
        self.answers["item"] = ""
        provider.configure("test", {"batch": 1, "retries": 0, "concurrency": 1})
        jid = jobs.create(
            self.game,
            self.out,
            "test",
            source="ja",
            target="en",
            fresh=False,
            encoding=None,
            style="test",
        )
        result = jobs.Job(jid).run()
        self.assertEqual(result["status"], "failed", result)
        self.assertEqual(self.calls(), {"item": 1, "skill": 1})
        self.assertEqual(result["completed"], 1)
        self.request.reset_mock()
        result = jobs.Job(jid).run(offline=True, on_unresolved="keep-source")
        self.request.assert_not_called()
        self.assertEqual(result["status"], "partial", result)
        self.assertEqual(result["skipped_count"], 1)
        for stem, expected in [("Items", "星明かり"), ("Skills", "Starshine")]:
            records = json.loads((self.out / f"data/{stem}.json").read_text())
            self.assertEqual(records[1]["name"], expected)

    def test_width_issue_is_carried_into_new_request(self):
        self.equipment()
        p = self.project()
        row = next(r for r in p.rows if r.unit.kind == "item")
        row.issue = "line 1: 57 cells > limit 52 (profile.width), shorten the line"
        p.fill(self.profile, selection={row.key: row.revision})
        prompt = self.prompts[0]["lines"][0]
        self.assertIn("Shorten", prompt["correction"])
        self.assertFalse(row.issue)

    def test_weapon_category_review_is_advisory(self):
        from rpgtranslate import text
        from rpgtranslate.base import Unit

        u = Unit("tag", "氷の槍", "skill", "skills /1/name")
        self.assertIn("weapon", text.quality_warning(u, "Frozen Fist"))
        self.assertFalse(text.quality_warning(u, "Frozen Spear"))
        self.assertFalse(text.quality_warning(u, "Glacier"))

    def test_stop_on_repair_keeps_prior_error_and_does_not_send_line(self):
        self.equipment()
        p = self.project()
        row = next(r for r in p.rows if r.unit.kind == "item")
        row.issue = "Altered placeholders or new control syntax"
        stop = provider.RunControl()
        with self.assertRaises(jobs.Cancelled):
            p.fill(
                self.profile,
                selection={row.key: row.revision},
                stop=stop,
                snapshots=lambda _: stop.set(),
            )
        self.assertFalse(self.prompts)
        self.assertEqual(row.issue, "Altered placeholders or new control syntax")
