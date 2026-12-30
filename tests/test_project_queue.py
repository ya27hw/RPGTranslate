"""Exercise project-wide batching with a generated game and a blocked fake provider."""

import json
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from test_desktop_run import answer, window
from test_editor import fixture

from rpgtranslate import editor, provider


@unittest.skipUnless(window, "Requires desktop extra")
class ProjectQueue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = window.application()

    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, RPGTRANSLATE_HOME=tmp + "/private"))
        src = fixture(Path(tmp) / "game")
        (src / "data/Items.json").write_text(
            json.dumps([None] + [{"name": f"Stone {i}"} for i in range(36)])
        )
        self.w = w = window.Window()
        w.opened(editor.Project(src, "fr", "en"))
        self.profile = provider.Profile(
            batch=12, concurrency=1, max_tokens=640, strata_profile="fake"
        )
        w.connection = "local", self.profile
        self.enterContext(patch.object(w.watch, "start"))
        self.confirm = self.enterContext(
            patch.object(window, "notice", return_value=True)
        )
        self.release = threading.Event()
        self.started = []
        self.enterContext(
            patch.object(provider.Profile, "request", side_effect=self.reply)
        )
        self.addCleanup(self.dispose)

    def reply(self, route, payload=None):
        if payload:
            self.started.append(json.loads(payload["messages"][1]["content"])["lines"])
            self.release.wait(5)
        return answer(route, payload)

    def wait_for(self, condition):
        deadline = time.monotonic() + 2
        while not condition() and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(0.003)
        self.assertTrue(condition())

    def dispose(self):
        if self.w.worker:
            self.w.request_stop()
            self.release.set()
            self.wait_for(lambda: not self.w.worker)
        self.w.close()
        self.w.deleteLater()
        self.app.processEvents()

    def test_single_worker_prepares_exactly_one_ahead(self):
        from rpgtranslate import text

        w = self.w
        w.overrides = {"concurrency": 1}
        build = self.enterContext(patch.object(text, "messages", wraps=text.messages))
        w.fill()
        self.wait_for(lambda: len(self.started) == 1)
        self.wait_for(lambda: build.call_count >= 2)
        self.assertEqual(build.call_count, 2)
        self.assertEqual(len(self.started), 1)
        self.assertEqual(w.stats["requests"], 1)
        self.release.set()
        self.wait_for(lambda: not w.worker)
        self.assertEqual(w.project.done, 36)
        self.assertEqual(build.call_count, 3)
        self.assertEqual(len(self.started), 3)

    def test_stop_with_prepared_work_never_dispatches_it(self):
        from rpgtranslate import text

        w = self.w
        w.overrides = {"concurrency": 1}
        build = self.enterContext(patch.object(text, "messages", wraps=text.messages))
        w.fill()
        self.wait_for(lambda: len(self.started) == 1 and build.call_count == 2)
        w.request_stop()
        self.release.set()
        self.wait_for(lambda: not w.worker)
        self.assertEqual(len(self.started), 1)
        self.assertEqual(w.project.done, 0)

    def test_project_keeps_two_batches_in_flight_and_respects_pause(self):
        w = self.w
        w.fill_button.click()
        self.wait_for(lambda: len(self.started) == 2)
        self.assertEqual(self.profile.concurrency, 1)
        w.pause.click()
        self.release.set()
        self.wait_for(lambda: w.project.done == 24)
        self.assertEqual(len(self.started), 2)
        w.pause.click()
        self.wait_for(lambda: not w.worker)
        self.assertEqual(w.project.done, 36)
        self.assertEqual(len(self.started), 3)
        self.assertEqual(len({r["text"] for batch in self.started for r in batch}), 36)

    def test_stop_discards_both_late_replies(self):
        w = self.w
        w.fill_button.click()
        self.wait_for(lambda: len(self.started) == 2)
        w.request_stop()
        self.release.set()
        self.wait_for(lambda: not w.worker)
        self.assertEqual(len(self.started), 2)
        self.assertEqual(w.project.done, 0)
        self.assertIn("server cancellation unconfirmed", w.message.text().lower())

    def test_confirmation_remembers_one_request_only_when_accepted(self):
        from rpgtranslate.gui import design

        w = self.w
        seen = []

        def choose():
            box = self.app.activeModalWidget()
            option = box.checkBox()
            if option is None:
                box.reject()
                return
            seen.append(option.isChecked())
            if len(seen) > 1:
                option.setChecked(True)
                box.reject()
                return
            option.setChecked(False)
            next(
                b
                for b in box.buttons()
                if box.buttonRole(b) == design.QMessageBox.AcceptRole
            ).click()

        self.confirm.side_effect = design.notice
        window.QTimer.singleShot(0, choose)
        w.fill()
        self.assertEqual(seen, [True])
        self.wait_for(lambda: len(self.started) == 1)
        self.assertEqual(w.stats["concurrency"], 1)
        w.request_stop()
        self.release.set()
        self.wait_for(lambda: not w.worker)
        for _ in range(2):
            window.QTimer.singleShot(0, choose)
            w.fill()
        self.assertEqual(seen, [True, False, False])
        self.assertFalse(w.worker)

    def test_no_offer_for_explicit_limits_other_profiles_or_partial_runs(self):
        w = self.w
        self.confirm.return_value = False
        w.overrides = {"concurrency": 1}
        w.fill()
        self.assertIsNone(self.confirm.call_args.kwargs["checkbox"])
        w.overrides = {}
        self.profile.token_budget = 50000
        w.fill()
        self.assertIsNone(self.confirm.call_args.kwargs["checkbox"])
        self.profile.token_budget = 0
        w.start_translation("selection", range(24))
        self.assertIsNone(self.confirm.call_args.kwargs["checkbox"])
        self.profile.concurrency = 3
        w.fill()
        self.assertIsNone(self.confirm.call_args.kwargs["checkbox"])
        self.assertIn("3 parallel", self.confirm.call_args.args[2])
        self.profile.concurrency = 1
        self.profile.strata_profile = ""
        w.fill()
        self.assertIsNone(self.confirm.call_args.kwargs["checkbox"])
        self.assertFalse(self.started)
