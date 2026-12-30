"""Generated dialogue and offline provider responses."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rpgtranslate import dialogue, editor, inference, provider
from test_editor import fixture


class CastAnalysis(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, RPGTRANSLATE_HOME=tmp + "/private"))
        game = fixture(Path(tmp) / "game")
        commands = []
        for name, line in [
            ("Lina", "Call me Lin. I am Jo's sister."),
            ("Jo", "Thanks, Lin."),
        ]:
            commands.extend(
                [
                    {"code": 101, "parameters": ["", 0, 0, 2, name]},
                    {"code": 401, "parameters": [line]},
                ]
            )
        (game / "data/Map001.json").write_text(
            json.dumps({"events": [None, {"pages": [{"list": commands}]}]})
        )
        self.p = editor.Project(game, "fr", "en")
        self.addCleanup(self.p.close)
        self.calls = []
        self.cfg = provider.Profile(retries=0, concurrency=1)
        self.card = dict(
            name="Lina",
            aliases=["Lin"],
            gender="female",
            pronouns="she/her",
            relationships="Jo's sister",
            evidence=[0],
        )
        self.answer = {"characters": [self.card]}
        self.enterContext(
            patch.object(provider.Profile, "request", side_effect=self.reply)
        )

    def reply(self, route, payload=None):
        if route == "/models":
            return {"data": [{"id": "demo", "context_length": 8192}]}
        messages = payload["messages"]
        self.assertLessEqual(
            inference.cost_bound(messages) + payload["max_tokens"],
            self.cfg.context or 8192,
        )
        data = json.loads(messages[1]["content"])
        self.calls.append(data)
        result = (
            self.answer
            if "dialogue" in data
            else {
                str(r["id"]): "Bonjour" if "RT" not in r["text"] else "Merci [[RT0]]"
                for r in data["lines"]
            }
        )
        return {"choices": [{"message": {"content": json.dumps(result)}}]}

    def test_explicit_scan_profiles_available_for_batch_and_line(self):
        self.p.fill(self.cfg, analysis_only=True)
        state = self.p.fill(self.cfg, style="custom style")
        self.assertIn("dialogue", self.calls[0])
        self.assertNotIn("custom style", str(self.calls[0]))
        self.assertEqual(state["requests"], len(self.calls) - 1)
        self.assertEqual(dialogue.load(self.p.path)[0]["aliases"], "Lin")
        self.assertEqual(
            self.calls[-1]["characters"]["Lina"]["relationships"], "Jo's sister"
        )
        self.calls.clear()
        row = next(r for r in self.p.rows if r.unit.speaker == "Lina")
        self.p.fill(self.cfg, selection={row.key: row.revision})
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.calls[0]["characters"]["Lina"]["pronouns"], "she/her")

    def test_manual_facts_win_and_unverified_aliases_are_ignored(self):
        row = dict(
            name="Lina", aliases="", gender="manual", pronouns="", relationships=""
        )
        dialogue.save(self.p.path, [row])
        self.card["aliases"].append("Not in dialogue")
        self.answer["characters"].extend(
            [dict(self.card, pronouns="they/them"), dict(self.card, name="Invented")]
        )
        self.p.fill(self.cfg, analysis_only=True)
        profiles = dialogue.load(self.p.path)
        self.assertEqual([r["name"] for r in profiles], ["Lina", "Jo"])
        self.assertEqual(profiles[0]["gender"], "manual")
        self.assertEqual(profiles[0]["pronouns"], "")
        self.assertEqual(profiles[0]["aliases"], "Lin")
        self.assertEqual(self.p.done, 0)
        self.assertEqual(len(self.calls), 1)

    def test_old_modes_never_trigger_scan(self):
        row = next(r for r in self.p.rows if r.unit.speaker == "Lina")
        mode = self.p.folder / "cast-mode"
        for setting in ("any", "project", "off"):
            mode.write_text(setting)
            self.p.fill(self.cfg, selection={row.key: row.revision})
            self.p.edit(0, "")
            self.p.fill(self.cfg)
            self.assertEqual(mode.read_text(), setting)
        self.assertTrue(
            all("lines" in item and "dialogue" not in item for item in self.calls)
        )
        self.assertFalse((self.p.folder / "cast-complete").exists())

    def test_new_draft_translates_directly(self):
        self.p.fill(self.cfg)
        self.assertTrue(all("lines" in item for item in self.calls))
        self.assertEqual(self.p.done, len(self.p.rows))

    def test_cancel_discards_partial_result(self):
        from rpgtranslate import jobs

        stop = provider.RunControl()

        def cancel(route, payload=None):
            if payload:
                stop.set()
            return self.reply(route, payload)

        with patch.object(provider.Profile, "request", side_effect=cancel):
            with self.assertRaises(jobs.Cancelled):
                self.p.fill(self.cfg, stop=stop, analysis_only=True)
        self.assertFalse(dialogue.cast_path(self.p.path).exists())
        self.assertFalse((self.p.folder / "cast-complete").exists())

    def test_small_window_fragments_round_trip(self):
        from rpgtranslate import cast_analysis
        from rpgtranslate.base import Document, Unit
        from types import SimpleNamespace

        content = "大きな木" * 5000
        p = SimpleNamespace(
            source="ja",
            target="en",
            docs={"map": Document([Unit("k", content, "dialogue")], None)},
        )
        groups = list(cast_analysis.chunks(p, 2000))
        self.assertGreater(len(groups), 1)
        self.assertEqual(
            "".join(line["text"] for group, _ in groups for line in group), content
        )
        self.assertTrue(
            all(
                inference.cost_bound(cast_analysis.messages(p, g)) <= 2000
                for g, _ in groups
            )
        )

    def test_desktop_analyze_now_and_review(self):
        try:
            from rpgtranslate.gui import window
            from PySide6.QtWidgets import QPushButton, QTableWidget
            from PySide6.QtCore import QTimer
        except ImportError:
            self.skipTest("Desktop required")
        import time

        app = window.application()
        w = window.Window()
        self.addCleanup(w.close)
        w.opened(self.p)
        w.connection = "mock", self.cfg
        self.enterContext(patch.object(w.watch, "start"))
        confirm = self.enterContext(patch.object(window, "notice", return_value=True))
        reviewed = []

        def click():
            dialog = app.activeModalWidget()
            next(
                b for b in dialog.findChildren(QPushButton) if "analyze now" in b.text()
            ).click()

        def review():
            dialog = app.activeModalWidget()
            if not dialog:
                if time.monotonic() < deadline:
                    QTimer.singleShot(10, review)
                return
            table = dialog.findChild(QTableWidget)
            reviewed.append(table.item(0, 3).text())
            dialog.reject()

        QTimer.singleShot(5, click)
        w.actions["cast"].trigger()
        deadline = time.monotonic() + 3
        QTimer.singleShot(10, review)
        while time.monotonic() < deadline and not reviewed:
            app.processEvents()
            time.sleep(0.002)
        self.assertEqual(reviewed, ["she/her"])
        self.assertIn("all 2 dialogue lines", confirm.call_args.args[2])
        self.assertEqual(self.p.done, 0)

    def test_desktop_direct_translation_and_reopen(self):
        try:
            from rpgtranslate.gui import window
        except ImportError:
            self.skipTest("Desktop required")
        import time

        app = window.application()
        w = window.Window()
        self.addCleanup(w.close)
        w.opened(self.p)
        w.connection = "mock", self.cfg
        self.enterContext(patch.object(w.watch, "start"))
        confirm = self.enterContext(patch.object(window, "notice", return_value=True))
        w.fill()
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline and w.worker:
            app.processEvents()
            time.sleep(0.003)
        self.assertFalse(w.worker)
        self.assertNotIn("all 2 dialogue lines", confirm.call_args_list[0].args[2])
        self.assertNotIn("dialogue", self.calls[0])
        self.assertEqual(self.p.done, len(self.p.rows))
        w.close()
        reopened = editor.Project(self.p.path, "fr", "en")
        self.addCleanup(reopened.close)
        reopened.edit(0, "")
        self.calls.clear()
        reopened.fill(self.cfg)
        self.assertEqual(len(self.calls), 1)
        self.assertNotIn("dialogue", self.calls[0])

    def test_unknown_optional_fields_and_duplicate_evidence_keys(self):
        from rpgtranslate import cast_analysis

        lines = [{"speaker": "Lina", "text": "Hello"}]
        self.card.update(gender=None, aliases=None)
        cards = cast_analysis.parse(json.dumps(self.answer), lines)
        self.assertEqual((cards[0]["gender"], cards[0]["aliases"]), ("", ""))
        with self.assertRaises(provider.Protocol):
            cast_analysis.parse(
                '{"characters":[{"name":"Lina","evidence":[99],"evidence":[0]}]}', lines
            )

    def test_retry_keeps_budget(self):
        self.card["evidence"] = [99]

        from rpgtranslate import cast_analysis

        group, _ = next(cast_analysis.chunks(self.p, 6144))
        self.cfg.token_budget = (
            inference.cost_bound(cast_analysis.messages(self.p, group)) + 2048
        )
        with self.assertRaisesRegex(provider.Fault, "budget"):
            self.p.fill(self.cfg, analysis_only=True)
        self.assertEqual(len(self.calls), 1)
        self.assertFalse((self.p.folder / "cast-complete").exists())

    def test_saved_profiles_used_without_scan(self):
        original = [
            dict(
                name="Lina", gender="manual", aliases="", pronouns="", relationships=""
            )
        ]
        dialogue.save(self.p.path, original)
        (self.p.folder / "cast-mode").write_text("project")
        self.p.fill(self.cfg)
        self.assertEqual(dialogue.load(self.p.path), original)
        self.assertEqual(self.calls[-1]["characters"]["Lina"]["gender"], "manual")
        self.assertFalse(any("dialogue" in c for c in self.calls))

    def test_split_malformed_group_and_renumber(self):
        def reply(route, payload=None):
            if payload:
                lines = json.loads(payload["messages"][1]["content"]).get("dialogue")
                if lines:
                    self.assertEqual(lines[0]["id"], 0)
                    self.answer = {
                        "characters": [
                            dict(
                                self.card,
                                name=lines[0]["speaker"],
                                evidence=[99 if len(lines) > 1 else 0],
                            )
                        ]
                    }
            return self.reply(route, payload)

        with patch.object(provider.Profile, "request", side_effect=reply):
            state = self.p.fill(self.cfg, analysis_only=True)
        self.assertEqual(sum("dialogue" in c for c in self.calls), 3)
        self.assertEqual(state["profiles"], 2)
        self.assertTrue((self.p.folder / "cast-complete").exists())
        self.assertEqual(self.p.done, 0)

    def test_late_manual_failure_discards_partial_scan(self):
        from rpgtranslate import cast_analysis

        group, _ = next(cast_analysis.chunks(self.p, 6144))

        def groups(project, space):
            for number in range(1, 71):
                yield group, number * len(group)
            self.card["evidence"] = [999]
            yield group, 71 * len(group)

        with patch.object(cast_analysis, "chunks", groups):
            with self.assertRaises(provider.Protocol):
                self.p.fill(self.cfg, analysis_only=True)
        self.assertFalse(dialogue.cast_path(self.p.path).exists())
        self.assertFalse((self.p.folder / "cast-complete").exists())
        self.assertEqual(self.p.done, 0)

    def test_manual_invalid_never_translates(self):
        self.card["evidence"] = [99]
        with self.assertRaises(provider.Protocol):
            self.p.fill(self.cfg, analysis_only=True)
        self.assertEqual(self.p.done, 0)
        self.assertEqual(len(self.calls), 2)

    def test_truncated_response_splits_before_writing(self):
        def split(route, payload=None):
            if payload:
                lines = json.loads(payload["messages"][1]["content"])["dialogue"]
                if len(lines) > 1:
                    return {
                        "choices": [
                            {"message": {"content": "{"}, "finish_reason": "length"}
                        ]
                    }
                self.assertFalse(dialogue.cast_path(self.p.path).exists())
                if lines[0]["speaker"] == "Jo":
                    self.answer = {"characters": []}
            return self.reply(route, payload)

        with patch.object(provider.Profile, "request", side_effect=split):
            state = self.p.fill(self.cfg, analysis_only=True)
        self.assertEqual(state["requests"], 3)
        self.assertEqual(dialogue.load(self.p.path)[0]["gender"], "female")

    def test_small_model_leaves_room_for_dialogue(self):
        self.cfg.context = 2048
        self.p.fill(self.cfg, analysis_only=True)
        self.assertEqual(self.calls[0]["dialogue"][0]["speaker"], "Lina")
