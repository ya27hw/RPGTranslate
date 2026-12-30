"""Generated MV and MZ name-entry cases. Do not load any runtime scripts."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rpgtranslate import editor, games, provider, pipeline


class NameInput(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(
            patch.dict(os.environ, RPGTRANSLATE_HOME=str(self.root / "state"))
        )
        self.game = self.root / "game"
        self.data = self.game / "data"
        self.data.mkdir(parents=True)
        self.out = self.root / "out"
        self.system = self.data / "System.json"
        self.system.write_bytes(
            b'\xef\xbb\xbf { "locale" : "ja_JP", "gameTitle": "Test", "note": "ja_JP" }\r\n'
        )
        self.commands((303, 1, 6), (111, 4, 1, 1, "青空"))

    def commands(self, *commands):
        records = [
            dict(code=code, parameters=list(params)) for code, *params in commands
        ]
        (self.data / "CommonEvents.json").write_text(
            json.dumps([None, dict(list=records)])
        )

    def project(self, target="en"):
        p = editor.Project(self.game, target, "ja")
        self.addCleanup(p.close)
        return p

    def enter(self, p, source, value):
        r = next(r for r in p.rows if r.unit.text == source)
        p.edit(p.positions[r.key], value)

    def test_preserve_every_other_byte_and_verify_with_linked_actor(self):
        (self.data / "Actors.json").write_text(json.dumps([None, dict(name="青空")]))
        before = games.manifest(self.game)
        p = self.project()
        self.assertEqual(
            len(next(r for r in p.rows if r.unit.text == "青空").places), 2
        )
        for value in ["abcdefgh", "O'Neil", "Sky?", "A.B", "Star,"]:
            with self.assertRaisesRegex(provider.Fault, "typeable"):
                self.enter(p, "青空", value)
        self.enter(p, "青空", "Sky")
        p.export(self.out, keep_source=True)
        self.assertEqual(
            (self.out / "data/System.json").read_bytes(),
            self.system.read_bytes().replace(b"ja_JP", b"en_US", 1),
        )
        self.assertEqual(games.manifest(self.game), before)
        self.assertFalse(p.verify(self.out)["differences"])
        (self.out / "data/System.json").write_bytes(self.system.read_bytes())
        self.assertEqual(p.verify(self.out)["differences"], ["data/System.json"])

    def test_shortest_prompt_wins_for_a_linked_condition(self):
        self.commands((303, 1, 8), (303, 1, 3), (111, 4, 1, 1, "青空"), (303, 2, 1))
        p = self.project()
        with self.assertRaisesRegex(provider.Fault, "at most 3"):
            self.enter(p, "青空", "Blue")
        self.enter(p, "青空", "Sky")

    def test_wrong_actor_and_no_prompt_leave_locale_alone(self):
        self.commands((303, 2, 3), (111, 4, 1, 1, "青空"))
        p = self.project()
        self.enter(p, "青空", "Azure Sky")
        p.export(self.out, keep_source=True)
        self.assertEqual(
            (self.out / "data/System.json").read_bytes(), self.system.read_bytes()
        )

    def test_non_english_target_preserves_locale(self):
        p = self.project("fr")
        self.enter(p, "青空", "Ciel")
        p.export(self.out, keep_source=True)
        self.assertEqual(
            (self.out / "data/System.json").read_bytes(), self.system.read_bytes()
        )

    def test_mixed_partial_keyboard_refuses_incompatible_names(self):
        self.commands((303, 1, 8), (111, 4, 1, 1, "夕焼け"), (111, 4, 1, 1, "青空"))
        p = self.project()
        self.enter(p, "青空", "Sky")
        with self.assertRaisesRegex(provider.Fault, "keyboard"):
            p.export(self.out, keep_source=True)
        self.assertFalse(self.out.exists())

    def test_advises_model_and_rejects_untypable_translation_before_commit(self):
        p = self.project()
        r = next(r for r in p.rows if r.unit.text == "青空")

        def respond(route, payload=None):
            if route == "/models":
                return {"data": [{"id": "example"}]}
            body = json.loads(payload["messages"][1]["content"])
            self.assertIn("6 Latin", body["lines"][0]["name_input"])
            return {
                "choices": [
                    {"message": {"content": json.dumps({"0": "LongerThanSix"})}}
                ]
            }

        with patch.object(provider.Profile, "request", side_effect=respond):
            p.fill(provider.Profile(retries=0), selection={r.key: r.revision})
        self.assertFalse(r.value)
        self.assertIn("typeable", r.issue)

    def test_different_display_aliases_can_match_unless_an_operand_changes_branch(self):
        self.commands((111, 4, 1, 1, "青空"), (320, 1, "風"), (320, 1, "かぜ"))
        p = self.project()
        for source, value in [("青空", "Sky"), ("風", "Breeze"), ("かぜ", "Breeze")]:
            self.enter(p, source, value)
        p.export(self.out, keep_source=True)
        self.enter(p, "青空", "Breeze")
        with self.assertRaisesRegex(provider.Fault, "distinct"):
            p.export(self.root / "bad", keep_source=True)

    def test_legacy_keys_stay_stable_when_plugin_rows_are_appended(self):
        from rpgtranslate.base import Document, Unit

        plain = [
            Unit("/1", "Blue", "term"),
            Unit("/2", r"\N<Guide>Hi", "dialogue", scene="1"),
        ]
        extra = [
            Unit("/3", "Options", "menu", "plugin field input test"),
            Unit("/4", "Guide", "speaker"),
        ]

        def keys(units):
            doc = Document(units, lambda values: b"")
            return pipeline.index_rows({"path": doc}, "mv", "draft-v1")[2]

        current = keys(plain + extra)
        for loc, key in keys(plain).items():
            self.assertEqual(current[loc], key)

    def test_cli_rechecks_previously_cached_keyboard_values(self):
        from rpgtranslate import jobs

        provider.configure("demo", {"batch": 5, "concurrency": 1, "retries": 0})
        jid = jobs.create(
            self.game,
            self.out,
            "demo",
            source="ja",
            target="en",
            fresh=False,
            encoding=None,
            style="test",
        )
        asked = []

        def respond(route, payload=None):
            if route == "/models":
                return {"data": [{"id": "demo"}]}
            lines = json.loads(payload["messages"][1]["content"])["lines"]
            asked.extend(item["text"] for item in lines)
            return {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {str(item["id"]): "Sky" for item in lines}
                            )
                        }
                    }
                ]
            }

        real = jobs.Job.saved

        def obsolete(job, keys, fresh):
            saved = real(job, keys, fresh)
            if job.state["stage"] != "dialogue":
                return {k: "TooLongName" for k in keys}
            return saved

        with (
            patch.object(jobs.Job, "saved", obsolete),
            patch.object(provider.Profile, "request", side_effect=respond),
        ):
            result = jobs.Job(jid).run()
        self.assertTrue(self.out.is_dir(), result)
        self.assertEqual(asked, ["青空"])
        self.assertEqual(
            json.loads((self.out / "data/System.json").read_text("utf-8-sig"))[
                "locale"
            ],
            "en_US",
        )

    def test_dynamic_name_with_only_an_elongation_needs_no_added_words(self):
        from rpgtranslate.base import Unit

        u = Unit("id", r"\N[9]ー！", "dialogue")
        self.assertEqual(editor.checked(u, r"\N[9]—!", "ja", "en"), r"\N[9]—!")
        with self.assertRaises(provider.Fault):
            editor.checked(
                Unit("id", r"\N[9]待て！", "dialogue"), r"\N[9]—!", "ja", "en"
            )
