"""Check the stock engines' different battle-log message conventions."""

import json
import os
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from rpgtranslate import editor, games, modern, publication


class BattleMessages(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(
            patch.dict(os.environ, RPGTRANSLATE_HOME=str(self.root / "private"))
        )
        self.data = self.root / "game" / "data"
        self.data.mkdir(parents=True)

    def database(self, name, entries):
        path = self.data / (name + ".json")
        path.write_text(json.dumps([None, *entries]))
        return path

    def publish(self, engine, path, edits, target="en"):
        doc = modern.parse(path, engine)
        original = {u.key: u.text for u in doc.units}
        values = original | edits
        before = values.copy()
        raw = path.read_bytes()
        output = self.root / path.name
        output.write_bytes(publication.render(doc, values, target=target))
        again = modern.parse(output, engine)
        self.assertEqual(
            {u.key: u.text for u in again.units},
            publication.expected(doc, values, target=target),
        )
        self.assertEqual(values, before)
        self.assertEqual(path.read_bytes(), raw)
        self.assertEqual(doc.render(original), raw)
        return json.loads(output.read_text())

    def test_mv_action_and_states_only_where_name_is_prepended(self):
        for table in ("Skills", "States", "Items"):
            fields = [f"message{i}" for i in range(1, 5)]
            path = self.database(table, [dict.fromkeys([*fields, "name"], "元")])
            edits = {"/1/" + field: "glows!" for field in fields}
            edits["/1/name"] = "Spark"
            result = self.publish("mv", path, edits)[1]
            self.assertEqual(result["name"], "Spark")
            for field in fields:
                prefix = table == "States" or table == "Skills" and field == "message1"
                self.assertEqual(result[field], " glows!" if prefix else "glows!")

    def test_mv_preserves_formatting_and_punctuation(self):
        cases = [
            ("falls!", " falls!"),
            (" falls!", " falls!"),
            ("  falls!", "  falls!"),
            ("'s shield breaks!", "'s shield breaks!"),
            ("’s turn!", "’s turn!"),
            ("...waits.", "...waits."),
            ("攻撃する", "攻撃する"),
            ("%1 hits!", "%1 hits!"),
            (r"\C[2]casts %1!", r" \C[2]casts %1!"),
            (r"\C[2] casts %1!", r"\C[2] casts %1!"),
            (r"\C[2]'s shield!", r"\C[2]'s shield!"),
            (r"\N[1] acts.", r"\N[1] acts."),
            (r"\I[4] Bonus!", r"\I[4] Bonus!"),
        ]
        path = self.database("Skills", [dict(message1="元") for _ in cases])
        edits = {f"/{i}/message1": v for i, (v, _) in enumerate(cases, 1)}
        records = self.publish("mv", path, edits, "en-GB")
        self.assertEqual([r["message1"] for r in records[1:]], [v for _, v in cases])

    def test_unchanged_original_and_unrelated_edits(self):
        path = self.database("Skills", [dict(name="青", message1="unchanged")])
        doc = modern.parse(path, "mv")
        self.assertIsNone(
            publication.render(doc, {"/1/message1": "unchanged"}, target="en")
        )
        self.assertEqual(
            self.publish("mv", path, {"/1/name": "Blue"})[1]["message1"], "unchanged"
        )

    def test_preserve_mz_whole_sentences_and_nonspacing_targets(self):
        path = self.database("States", [dict(message1="%1 元", message2="変化")])
        for engine, lang in (("mz", "en"), ("mv", "ja"), ("mv", "zh"), ("mv", "th")):
            result = self.publish(
                engine,
                path,
                {"/1/message1": "Now %1 glows.", "/1/message2": "HP上昇"},
                lang,
            )
            self.assertEqual(
                result[1], dict(message1="Now %1 glows.", message2="HP上昇")
            )

    def test_editor_export_and_reopen_preserve_draft(self):
        (self.data / "System.json").write_text("{}")
        self.database("Skills", [dict(message1="光る"), dict(message1="光り出す")])
        self.database("States", [dict(message1="倒れた")])
        before = games.manifest(self.data.parent)
        dest = self.root / "published"
        with closing(editor.Project(self.data.parent, "en", "ja")) as project:
            for i, row in enumerate(project.rows):
                project.edit(
                    i,
                    {
                        "光る": "glows!",
                        "光り出す": " starts glowing!",
                        "倒れた": "fell!",
                    }[row.unit.text],
                )
            saved = [r.value for r in project.rows]
            self.assertEqual(project.export(dest)["patch"], "verified")
            self.assertEqual([r.value for r in project.rows], saved)
        with closing(editor.Project(self.data.parent, "en", "ja")) as project:
            self.assertEqual([r.value for r in project.rows], saved)
            self.assertEqual(project.verify(dest)["patch"], "verified")
            output = dest / "data/Skills.json"
            skills = json.loads(output.read_text())
            self.assertEqual(
                [s["message1"] for s in skills[1:]], [" glows!", " starts glowing!"]
            )
            skills[1]["message1"] = "glows!"
            output.write_text(json.dumps(skills))
            self.assertEqual(project.verify(dest)["patch"], "mismatch")
        self.assertEqual(games.manifest(self.data.parent), before)
