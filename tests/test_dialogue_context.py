import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rpgtranslate import editor, provider, inference
from test_editor import fixture

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


class Dialogue(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(
            patch.dict(os.environ, RPGTRANSLATE_HOME=str(root / "private"))
        )
        game = fixture(root / "game")
        commands = []
        for i in range(18):
            if i == 1:
                commands.append(dict(code=111, parameters=[0, 1, 0]))
            if i == 16:
                commands.append(dict(code=411, parameters=[]))
            name = "Kai" if i % 2 else "Ren"
            commands.extend(
                [
                    dict(code=101, parameters=["", 0, 0, 2, name]),
                    dict(code=401, parameters=[f"Message {i}"]),
                ]
            )
        (game / "data/Map001.json").write_text(
            json.dumps(
                {
                    "events": [
                        None,
                        {"pages": [{"list": commands}, {"list": commands[:2]}]},
                    ]
                }
            )
        )
        self.p = editor.Project(game, "en", "ja")
        self.addCleanup(self.p.close)
        self.rows = {r.unit.text: r for r in self.p.rows}
        self.p.edit(self.p.positions[self.rows["Message 8"].key], "Edited")
        self.calls = []

    def run_rows(self, *numbers, context=16384):
        def reply(route, payload=None):
            if route == "/models":
                return {"data": [{"id": "demo", "context_length": context}]}
            msg = payload["messages"]
            self.assertLessEqual(
                inference.cost_bound(msg) + payload["max_tokens"], context
            )
            data = json.loads(msg[1]["content"])
            self.calls.append(data)
            return {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {str(r["id"]): "Done" for r in data["lines"]}
                            )
                        }
                    }
                ]
            }

        selection = {
            r.key: r.revision for i in numbers for r in [self.rows[f"Message {i}"]]
        }
        with patch.object(provider.Profile, "request", side_effect=reply):
            self.p.fill(
                provider.Profile(retries=0, context=context, batch=16),
                selection=selection,
            )
        return [row for call in self.calls for row in call["lines"]]

    def test_batch_and_retranslate(self):
        batch = self.run_rows(9, 10)
        self.assertEqual(len(batch), 2)
        self.calls.clear()
        (single,) = self.run_rows(9)
        self.assertEqual(single["before"], batch[0]["before"])
        self.assertEqual(len(single["before"]), 8)
        self.assertEqual(
            single["before"][-1],
            {"source": "Message 8", "speaker": "Ren", "translation": "Edited"},
        )
        self.assertEqual(len(single["after"]), 4)
        self.assertEqual(single["after"][0]["translation"], "Done")

    def test_next_batch_sees_newly_saved_translation(self):
        from test_desktop_run import answer

        requests = []

        def reply(route, payload=None):
            if payload:
                requests.append(
                    json.loads(payload["messages"][1]["content"])["lines"][0]
                )
            return answer(route, payload)

        selection = {
            r.key: r.revision for r in (self.rows["Message 9"], self.rows["Message 10"])
        }
        with patch.object(provider.Profile, "request", side_effect=reply):
            self.p.fill(provider.Profile(batch=1, concurrency=1), selection=selection)
        self.assertEqual(requests[1]["before"][-1]["translation"], "Ouvrir")

    def test_boundaries(self):
        a, b = self.run_rows(15, 16)
        self.assertEqual(len(self.calls), 1)
        self.assertNotEqual(a["scene"], b["scene"])
        self.assertFalse(a["after"])
        self.assertFalse(b["before"])
        self.assertEqual(len(b["after"]), 1)

    def test_short_scenes_pack_without_shared_speaker_examples(self):
        a, b, c = self.run_rows(15, 16, 17)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(b["scene"], c["scene"])
        self.assertNotEqual(a["scene"], b["scene"])
        self.assertEqual(self.calls[0]["characters"], {})
        self.assertEqual([r["source"] for r in c["before"]], ["Message 16"])

    def test_pack_respects_limits_and_non_dialogue_boundaries(self):
        from rpgtranslate import dialogue

        scenes = dialogue.Scenes({}, {}, [])
        scenes.positions = {i: ([], 0) for i in range(25) if i != 13}
        batches = list(scenes.chunks(range(25), 12, pack=True))
        self.assertEqual([len(b) for b in batches], [12, 1, 1, 11])
        self.assertEqual([k for b in batches for k in b], list(range(25)))
        self.assertEqual(len(list(scenes.chunks(range(25), 12))), 25)

    def test_budget(self):
        (row,) = self.run_rows(9, context=3072)
        self.assertLess(len(row["before"]) + len(row["after"]), 12)

    def test_cast(self):
        from rpgtranslate import dialogue

        records = [
            dict(
                name="K",
                aliases="Kai",
                gender="unspecified",
                pronouns="they",
                relationships="Ren's mentor",
            )
        ]
        dialogue.save(self.p.path, records)
        self.assertEqual(dialogue.load(self.p.path), records)
        self.assertEqual(dialogue.load(self.p.path.parent), [])
        with self.assertRaises(ValueError):
            dialogue.save(self.p.path, records * 2)
        self.run_rows(9)
        self.assertEqual(self.calls[0]["characters"]["Kai"], records[0])

    def test_split_previous_shared_edit(self):
        game = self.p.path
        self.p.close()
        line = {"code": 401, "parameters": ["Echo"]}
        group = [
            {"code": 401, "parameters": ["Start"]},
            line,
            {"code": 401, "parameters": ["End"]},
        ]
        path = game / "data/Map001.json"
        path.write_text(
            json.dumps(
                {
                    "events": [
                        None,
                        {"pages": [{"list": group + [{"code": 411}] + group}]},
                    ]
                }
            )
        )
        p = editor.Project(game, "en", "ja")
        self.addCleanup(p.close)
        first, second = [r for r in p.rows if r.unit.text == "Echo"]
        p.edit(p.positions[first.key], "Shared")
        with p.db:
            p.db.execute("DELETE FROM split_rows")
        p.close()
        p = editor.Project(game, "en", "ja")
        self.addCleanup(p.close)
        self.assertEqual(p.all_rows[second.key].value, "Shared")
        p.edit(p.positions[second.key], "Other")
        p.close()
        p = editor.Project(game, "en", "ja")
        self.addCleanup(p.close)
        self.assertEqual(p.all_rows[second.key].value, "Other")
        self.assertEqual(p.all_rows[first.key].value, "Shared")

    def test_character_editor(self):
        try:
            from rpgtranslate.gui import window
            from PySide6.QtWidgets import QTableWidget, QPushButton
            from PySide6.QtCore import QTimer
        except ImportError:
            self.skipTest("desktop extra required")
        from rpgtranslate import dialogue

        app = window.application()
        w = window.Window()
        self.addCleanup(w.close)
        w.opened(self.p)

        def click():
            dialog = app.activeModalWidget()
            buttons = {b.text(): b for b in dialog.findChildren(QPushButton)}
            buttons["Add detected speakers"].click()
            table = dialog.findChild(QTableWidget)
            table.item(0, 3).setText("they")
            buttons["Save"].click()

        QTimer.singleShot(10, click)
        w.actions["cast"].trigger()
        records = dialogue.load(self.p.path)
        self.assertEqual([r["name"] for r in records], ["Kai", "Ren"])
        self.assertEqual(records[0]["pronouns"], "they")

    def test_older_event_branches(self):
        from test_rgss import HEADER, array, command, record, string
        from rpgtranslate import rgss, dialogue

        for engine, suffix in (
            ("xp", ".rxdata"),
            ("vx", ".rvdata"),
            ("vxace", ".rvdata2"),
        ):
            path = self.p.path.parent / ("CommonEvents" + suffix)
            path.write_bytes(
                HEADER
                + record(
                    "CommonEvent",
                    list=array(
                        command(401, string("【Ren】Hi")),
                        command(401, string("Next")),
                        command(411),
                        command(401, string("Other")),
                    ),
                )
            )
            a, b, c = rgss.parse(path, engine, None).units
            self.assertEqual(dialogue.speaker_label(a), "Ren")
            self.assertTrue(a.scene)
            self.assertEqual(a.scene, b.scene)
            self.assertNotEqual(a.scene, c.scene)
