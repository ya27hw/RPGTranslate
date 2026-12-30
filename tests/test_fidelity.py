"""Context and register across provider calls, retries, cached edits and export."""

from contextlib import closing
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rpgtranslate import editor, fidelity, jobs, provider, text
from rpgtranslate.base import Document, Unit


class Fidelity(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(
            patch.dict(os.environ, RPGTRANSLATE_HOME=str(self.root / "private"))
        )
        self.game = self.root / "game"
        self.data = self.game / "data"
        self.data.mkdir(parents=True)
        (self.data / "System.json").write_text("{}")
        (self.game / "js").mkdir()
        (self.game / "js/plugins.js").write_text("var $plugins = [];")
        self.profile = provider.Profile(batch=12, concurrency=1, retries=1)
        self.calls = []
        self.answers = {}
        self.enterContext(
            patch.object(provider.Profile, "request", side_effect=self.request)
        )

    def write(self, table, *records):
        (self.data / f"{table}.json").write_text(json.dumps([None, *records]))

    def project(self):
        return self.enterContext(closing(editor.Project(self.game, "en", "ja")))

    def request(self, route, payload=None):
        if route == "/models":
            return {"data": [{"id": "test-model", "context_length": 16384}]}
        sys, user = payload["messages"]
        prompt = json.loads(user["content"])
        self.calls.append((sys["content"], prompt))
        out = {}
        for row in prompt["lines"]:
            value = self.answers[row["text"]]
            if isinstance(value, list):
                value = value.pop(0)
            out[str(row["id"])] = value
        return {"choices": [{"message": {"content": json.dumps(out)}}]}

    def requests_for(self, source):
        return [
            (rules, prompt, row)
            for rules, prompt in self.calls
            for row in prompt["lines"]
            if row["text"] == source
        ]

    def test_renamed_actor_used_as_an_address_after_a_style_code(self):
        self.write(
            "CommonEvents",
            {
                "list": [
                    {"code": 320, "parameters": [7, "貴女"]},
                    {"code": 401, "parameters": [r"\C[3]おはよう、\N[7]！"]},
                ]
            },
        )
        self.answers = {
            "貴女": "You (female)",
            "[[RT0]]おはよう、[[RT1]]！": "[[RT0]]Good morning to [[RT1]]!",
        }
        p = self.project()
        p.fill(self.profile)
        self.assertEqual(p.rows[0].value, "You")
        self.assertEqual(self.requests_for("貴女")[0][2]["usage"], "inline address")
        line = p.rows[1]
        p.fill(self.profile, selection={line.key: line.revision})
        requests = self.requests_for("[[RT0]]おはよう、[[RT1]]！")
        self.assertEqual(len(requests), 2)
        for _, _, item in requests:
            self.assertEqual(
                item["insertions"], {"[[RT1]]": "may be a pronoun or title"}
            )
        p.edit(0, "Custom address")
        self.assertEqual(p.export(self.root / "out")["patch"], "verified")
        result = json.loads((self.root / "out/data/CommonEvents.json").read_text())[1][
            "list"
        ]
        self.assertEqual(result[0]["parameters"][1], "Custom address")
        self.assertEqual(result[1]["parameters"][0], r"\C[3]Good morning to \N[7]!")

    def test_no_cleanup_for_literals_annotations_or_speaker_boxes(self):
        unit = Unit("/2/list/3/parameters/1", "君", "name", actor_id=7)
        line = Unit("k", r"\n<\n[7]>風", "dialogue")
        ctx = fidelity.Context({"x": Document([unit, line], None)}, "mv")
        self.assertFalse(ctx.inline(unit))
        self.assertEqual(ctx.clean(unit, "You (M)"), "You (M)")
        ref = Unit("k", r"\N[7]へ", "dialogue")
        ctx = fidelity.Context({"x": Document([unit, ref], None)}, "mz")
        self.assertTrue(ctx.inline(unit))
        for source in ("君（男性）", "名前", "村人"):
            name = Unit(unit.key, source, "name", actor_id=7)
            self.assertEqual(ctx.clean(name, "You (male)"), "You (male)")
        test = Unit("test", "君", "name", actor_id=7, compares_name=True)
        self.assertEqual(ctx.clean(test, "You (male)"), "You (male)")
        self.assertEqual(ctx.clean(unit, "You (captain)"), "You (captain)")
        self.assertFalse(
            fidelity.Context({"x": Document([unit, ref], None)}, "xp").inline(unit)
        )

    def test_examples_are_local_bounded_and_exclude_ambiguous_assignments(self):
        name = Unit("/1/list/0/parameters/1", "あの場所", "name", actor_id=7)
        lines = [
            Unit(f"/1/list/{i}", rf"\N<\N[9]>{i} \N[7] \C[4]", "dialogue")
            for i in range(1, 5)
        ]
        other = Unit("/2/list/1", r"elsewhere \N[7]", "dialogue")
        doc = Document([name, *lines, other], None)
        ctx = fidelity.Context({"x": doc}, "mv")
        self.assertEqual(
            ctx.describe(name, [], 1)["usage_examples"],
            ["…1 <slot> …", "…2 <slot> …"],
        )
        self.assertNotIn("usage_examples", ctx.describe(name, [], 0))
        doc.units.append(Unit("/1/list/7", "腕", "name", actor_id=7))
        ctx = fidelity.Context({"x": doc}, "mz")
        self.assertNotIn("usage_examples", ctx.describe(name, [], 1))
        self.assertTrue(fidelity.warning(name, "thing"))
        self.assertFalse(fidelity.warning(Unit("k", "性別", "term"), "Sex"))

    def test_one_retry_per_suspect_row_and_record_local_skill_context(self):
        self.write(
            "Skills",
            {
                "name": "あの場所攻撃 Lv4",
                "description": "鋭い一撃",
                "message1": "を狙う！",
                "note": "excluded",
            },
            {"name": "霧", "description": "霧を呼ぶ"},
        )
        self.answers = {
            "あの場所攻撃 Lv4": ["Hit Down There Lv4", "Shoulder Strike Lv4"],
            "鋭い一撃": "Sharp blow",
            "を狙う！": "aims!",
            "霧": "Mist",
            "霧を呼ぶ": "Call mist",
        }
        p = self.project()
        state = p.fill(self.profile)
        self.assertFalse(state["errors"])
        self.assertEqual(p.rows[0].value, "Shoulder Strike Lv4")
        calls = self.requests_for("あの場所攻撃 Lv4")
        self.assertEqual(len(calls), 2)
        for rules, prompt, item in calls:
            self.assertEqual(
                item["skill_fields"],
                {"description": "鋭い一撃", "message1": "を狙う！"},
            )
            self.assertIn("skill_fields", rules)
            self.assertFalse(item["after"] or item["before"])
        self.assertEqual(len(calls[1][1]["lines"]), 1)
        self.assertIn("combat", calls[1][1]["correction"])
        self.assertEqual(len(self.requests_for("霧")), 1)

    def test_temporary_debuff_is_not_a_physical_description(self):
        self.write(
            "States",
            {
                "name": "虚弱",
                "message1": "力が抜ける！",
                "traits": [{"code": 21, "dataId": 2, "value": 0.75}],
                "autoRemovalTiming": 2,
                "minTurns": 2,
                "maxTurns": 4,
            },
        )
        self.answers = {
            "虚弱": "Frailty",
            "力が抜ける！": ["went limp!", "lost strength!"],
        }
        p = self.project()
        p.fill(self.profile)
        self.assertEqual(p.rows[1].value, "lost strength!")
        first, second = self.requests_for("力が抜ける！")
        self.assertIn("only to disambiguate", first[0])
        self.assertIn("attack", first[2]["state_effect"])
        self.assertIn("2-4", first[2]["state_effect"])
        self.assertIn("strength", second[1]["correction"])
        self.assertEqual(len(self.requests_for("虚弱")), 1)
        self.assertFalse(
            text.quality_warning(Unit("k", "力が抜ける！", "dialogue"), "went limp!")
        )

    def test_saved_warnings_are_advisory_and_cache_export_is_offline(self):
        self.write(
            "CommonEvents", {"list": [{"code": 401, "parameters": ["あの場所のこと？"]}]}
        )
        self.answers = {"あの場所のこと？": "Do you mean vague targets?"}
        provider.configure("demo", {"batch": 1, "retries": 2, "concurrency": 1})
        jid = jobs.create(
            self.game,
            self.root / "out",
            "demo",
            source="ja",
            target="en",
            fresh=False,
            encoding=None,
            style="faithful",
        )
        result = jobs.Job(jid).run()
        self.assertEqual(result["fidelity_warning_count"], 1)
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(result["completed"], 1)
        self.assertNotIn(
            "あの場所",
            json.dumps(jobs.report(jid)["fidelity_warnings"], ensure_ascii=False),
        )
        self.calls.clear()
        jobs.Job(jid).run(offline=True)
        self.assertFalse(self.calls)
        self.assertEqual(jobs.report(jid)["fidelity_warning_count"], 1)

    def test_do_not_force_a_ui_label_on_dialogue_or_reject_an_explicit_term(self):
        self.write(
            "CommonEvents",
            {
                "list": [
                    {"code": 320, "parameters": [5, "あの場所"]},
                    {"code": 401, "parameters": ["あの場所を見た？"]},
                ]
            },
        )
        self.answers = {"あの場所": "Shoulder", "あの場所を見た？": "Did you look down there?"}
        p = self.project()
        self.assertFalse(p.fill(self.profile)["errors"])
        self.assertNotIn(
            "あの場所", self.requests_for("あの場所を見た？")[0][1]["glossary"]
        )
        self.assertEqual(len(self.requests_for("あの場所を見た？")), 1)
        self.assertTrue(text.quality_warning(Unit("k", "手首", "term"), "Down there"))
        self.assertFalse(text.quality_warning(Unit("k", "手首", "term"), "Wrist"))
        self.assertFalse(text.quality_warning(Unit("k", "肩", "dialogue"), "Shoulder"))

    def test_consistent_explicit_ranks_with_independent_descriptions(self):
        self.write(
            "Skills",
            {"name": "旋風 Lv1", "description": "小さい"},
            {"name": "旋風 Lv2", "description": "大きい"},
            {"name": "旋風 Lv3", "description": "最大"},
            {"name": "旋風 2"},
            {"name": "旋風 Rank 2"},
            {"name": "疾風 Lv2"},
        )
        self.answers = {
            "旋風 Lv1": "Whirlwind Lv1",
            "小さい": "Small",
            "大きい": "Big",
            "最大": "Biggest",
            "旋風 2": "Tornado 2",
            "旋風 Rank 2": "Gust Rank 2",
            "疾風 Lv2": "Gale Lv2",
        }
        p = self.project()
        self.profile.batch = 1
        self.profile.concurrency = 2
        self.assertFalse(p.fill(self.profile)["errors"])
        self.assertEqual(
            [r.value for r in p.rows],
            [
                "Whirlwind Lv1",
                "Small",
                "Whirlwind Lv2",
                "Big",
                "Whirlwind Lv3",
                "Biggest",
                "Tornado 2",
                "Gust Rank 2",
                "Gale Lv2",
            ],
        )
        self.assertFalse(self.requests_for("旋風 Lv3"))
        self.assertEqual(self.requests_for("旋風 Lv1")[0][2]["rank_suffix"], "Lv1")
        self.assertEqual(p.export(self.root / "ranked")["patch"], "verified")

    def test_ranks_do_not_overwrite_a_saved_edit_or_copy_an_unusable_result(self):
        self.write(
            "Skills", {"name": "旋風 Lv1"}, {"name": "旋風 Lv2"}, {"name": "旋風 Lv3"}
        )
        self.answers = {"旋風 Lv1": "Wind", "旋風 Lv3": "Wind Lv3"}
        p = self.project()
        p.edit(1, "My spell")
        self.assertFalse(p.fill(self.profile)["errors"])
        self.assertEqual([r.value for r in p.rows], ["Wind", "My spell", "Wind Lv3"])
        self.assertEqual(len(self.requests_for("旋風 Lv3")), 1)
        original = p.rows[0].unit
        follow = p.rows[2].unit
        self.assertIsNone(fidelity.adapt_rank(original, "Wind Lv5", follow))
        self.assertFalse(
            fidelity.rank(Unit("k", r"\C[5]旋風 Lv1", "skill", "skills /2/name"))
        )
        self.assertFalse(fidelity.rank(Unit("k", "旋風 Lv1", "item", "items /2/name")))

    def test_gender_in_a_conditional_key_is_never_stripped_automatically(self):
        self.write(
            "CommonEvents",
            {
                "list": [
                    {"code": 320, "parameters": [7, "貴女"]},
                    {"code": 111, "parameters": [4, 7, 1, "貴女"]},
                    {"code": 401, "parameters": [r"\N[7]へ"]},
                ]
            },
        )
        self.profile.retries = 0
        self.answers = {"貴女": "You (Female)", "[[RT0]]へ": "To [[RT0]]"}
        p = self.project()
        self.assertFalse(p.fill(self.profile)["errors"])
        self.assertEqual(p.rows[0].value, "You (Female)")
        self.assertEqual(len(p.rows[0].places), 2)

    def test_ambiguous_body_label_in_a_skill_triggers_contextual_review_only(self):
        u = Unit("k", "あの場所の技 Lv2", "skill", "skills /4/name")
        self.assertIn("combat", text.quality_warning(u, "Down-There Move Lv2"))
        self.assertFalse(
            text.quality_warning(
                Unit("k", "あそこは町です", "dialogue"), "The town is down there."
            )
        )
        self.assertFalse(
            text.quality_warning(
                Unit("k", "上を見る", "skill", "skills /9/name"), "Look Down There"
            )
        )
