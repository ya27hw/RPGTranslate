"""Generated desktop recovery cases. Never contact external providers or the real GUI."""

import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from test_desktop_run import answer, window
from test_editor import fixture
from rpgtranslate import editor, prompt_profiles, provider, recovery


@unittest.skipUnless(window, "Requires the desktop extra")
class BackgroundTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = window.application()

    def setUp(self):
        self.root = root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(
            patch.dict(
                os.environ,
                RPGTRANSLATE_HOME=str(root / "private"),
                XDG_CONFIG_HOME=str(root / "xdg"),
                QT_QPA_PLATFORM="offscreen",
            )
        )
        self.src = fixture(root / "game")
        self.notice = self.enterContext(
            patch.object(window, "notice", return_value=True)
        )
        self.toast = self.enterContext(patch.object(window.background, "notify"))
        provider.configure("test", {"model": "demo", "concurrency": 2})
        self.w = w = window.Window()
        w.show()
        w.opened(editor.Project(self.src, "fr", "en"))
        w.connection = "test", provider.load("test")
        self.release = threading.Event()
        self.started = threading.Event()
        self.addCleanup(self.dispose)

    def dispose(self):
        w = self.w
        if w.worker:
            w.request_stop()
            self.release.set()
            self.wait(lambda: not w.worker)
        w.close()
        w.deleteLater()
        self.app.processEvents()

    def wait(self, condition, timeout=3):
        end = time.monotonic() + timeout
        while not condition() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.003)
        self.app.processEvents()
        self.assertTrue(condition(), self.w.message.text())

    def start(self, fail=False):
        def slow(route, payload=None):
            if payload:
                self.started.set()
                self.release.wait(5)
                if fail:
                    raise provider.Fault("Mock failure")
            return answer(route, payload)

        self.enterContext(patch.object(provider.Profile, "request", side_effect=slow))
        self.w.fill()
        self.wait(self.started.is_set)

    def test_close_hides_and_reopen_reuses_owner_and_preserves_edit(self):
        w = self.w
        self.start()
        w.translation.insertPlainText("Manuel")
        w.close()
        self.assertFalse(w.isVisible())
        self.assertFalse(w.stop.is_set())
        self.assertEqual(w.project.rows[0].value, "Manuel")
        self.assertTrue(recovery.pending())
        w.recover_pending()
        self.assertEqual(w.recovery_queue, [])
        w.show_editor()
        self.assertTrue(w.isVisible())
        w.toggle_pause()
        self.assertFalse(recovery.pending())
        w.toggle_pause()
        self.assertTrue(recovery.pending())
        self.release.set()
        self.wait(lambda: not w.worker)
        self.assertEqual(w.project.rows[0].value, "Manuel")
        self.assertFalse(recovery.pending())

    def test_explicit_quit_stops_and_prevents_recovery(self):
        w = self.w
        closed = []
        w.closed.connect(lambda: closed.append(True))
        self.start()
        w.actions["exit"].trigger()
        self.assertTrue(w.stop.is_set())
        self.assertFalse(recovery.pending())
        self.release.set()
        self.wait(lambda: bool(closed))
        self.assertEqual(w.project.done, 0)
        self.assertFalse(recovery.pending())

    def test_manual_open_before_login_defers_until_project_closes(self):
        w = self.w
        p = w.project
        interrupted = editor.DraftRun(p, provider.RunControl())
        interrupted.state["options"]["style"] = prompt_profiles.selected_prompt(p.id)
        interrupted.selection = {p.rows[0].key: p.rows[0].revision}
        interrupted.checkpoint = recovery.Checkpoint(
            interrupted, w.connection[1], "test", None
        )
        w.home()
        with patch.object(provider.Profile, "request", side_effect=answer) as request:
            w.opened(editor.Project(self.src, "fr", "en"))
            w.recover_pending()
            self.assertEqual(len(w.recovery_queue), 1)
            self.assertIn("Close project", w.hint.text())
            self.assertIn("Close project", self.toast.call_args.args[1])
            request.assert_not_called()
            w.actions["close"].trigger()
            self.wait(lambda: w.project and not w.worker)
            self.assertEqual(w.project.done, 1)
            self.assertFalse(recovery.pending())

    def test_hidden_failure_releases_lock_and_avoids_modal(self):
        w = self.w
        self.start(fail=True)
        w.close()
        self.notice.reset_mock()
        self.release.set()
        self.wait(lambda: not w.worker)
        self.notice.assert_not_called()
        self.assertIn("attention", self.toast.call_args.args[1])
        self.assertNotIn("Mock failure", self.toast.call_args.args[1])
        editor.Project(self.src, "fr", "en").close()

    def test_storage_failure_prevents_resume_but_still_stops_locally(self):
        w = self.w
        self.start()
        w.toggle_pause()
        with patch.object(recovery, "control", side_effect=sqlite3.OperationalError):
            w.toggle_pause()
            self.assertFalse(w.stop.ready.is_set())
            self.assertIn("Could not save", self.notice.call_args.args[1])
            w.request_stop()
            self.assertTrue(w.stop.is_set())
            self.assertIn("Stopping locally", self.toast.call_args.args[1])
        self.release.set()
        self.wait(lambda: not w.worker)
        self.assertFalse(recovery.pending())

    def test_speed_and_countdown_in_activity(self):
        w = self.w
        w.overrides = dict(adaptive=True, concurrency=4)
        self.start()
        self.assertFalse(w.connection[1].adaptive)
        self.assertEqual(w.connection[1].concurrency, 2)
        self.assertIn("Automatic, up to 4", self.notice.call_args.args[2])
        w.stats = dict(
            w.stats,
            reset_at=time.time() + 3700,
            speed_reason="Limited",
            timings={"provider": 9.8},
        )
        w.tick()
        self.assertIn("resumes in 1:01", w.message.text())
        w.run_details()
        details = w.monitor_label.text()
        self.assertIn("Maximum parallel requests     4", details)
        self.assertIn("Provider 9.8s", details)
        w.toggle_pause()
        self.assertIn("Paused", w.message.text())
        w.toggle_pause()
        self.release.set()
        self.wait(lambda: not w.worker)

    def test_settings_select_auto_manual_and_restore_default(self):
        from PySide6.QtWidgets import QDialog, QComboBox

        w = self.w
        for choice, expected in (
            (1, {"adaptive": True}),
            (2, {"adaptive": False}),
            (0, {}),
        ):

            def accept(dialog):
                speed = next(
                    c
                    for c in dialog.findChildren(QComboBox)
                    if c.accessibleName() == "Translation speed"
                )
                speed.setCurrentIndex(choice)
                return QDialog.Accepted

            with patch.object(QDialog, "exec", accept):
                w.translation_options()
            self.assertEqual(w.overrides, expected)

    def test_installer_uses_stable_launcher_and_respects_existing_files(self):
        from rpgtranslate.gui.background import install_autostart

        launch = self.root / "test with spaces" / "rpgtranslate-gui"
        path = install_autostart(launch)
        self.assertIn(f'Exec="{launch}" --recover', path.read_text())
        path.write_text(path.read_text() + "Hidden=true\n")
        self.assertIn("Hidden=true", install_autostart(launch).read_text())
        path.write_text("unmanaged")
        with self.assertRaises(ValueError):
            install_autostart(launch)
        self.assertEqual(path.read_text(), "unmanaged")

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux IPC")
    def test_existing_private_owner_handles_simultaneous_login_and_launch(self):
        from rpgtranslate.gui import background
        from rpgtranslate import jobs

        w = self.w
        self.start()
        w.close()
        with jobs.exclusive(provider.home() / "editor.lock"):
            server = background.listen(background.endpoint(provider.home()), w)
            self.addCleanup(server.close)
            for arguments in (["--recover"], []):
                with subprocess.Popen(
                    [sys.executable, "-m", "rpgtranslate.gui", *arguments]
                ) as proc:
                    try:
                        self.wait(lambda: proc.poll() is not None, 5)
                    finally:
                        if proc.poll() is None:
                            proc.terminate()
                    self.assertEqual(proc.returncode, 0)
            self.assertTrue(w.isVisible())
            self.assertTrue(w.worker)
            self.assertFalse(w.recovery_queue)
            self.release.set()
            self.wait(lambda: not w.worker)
            self.assertEqual(w.project.done, 2)

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux login")
    def test_real_login_command_recovers_only_the_selected_rows(self):
        w = self.w
        w.home()
        launch = """import os, sys
from rpgtranslate import editor, provider, prompt_profiles
def interrupt(self, route, payload=None):
    if route == "/models":
        return {"data":[{"id":"demo","context_length":8192}]}
    os._exit(23)
provider.Profile.request = interrupt
p = editor.Project(sys.argv[1],"fr","en")
p.fill(provider.load("test"), style=prompt_profiles.selected_prompt(p.id),
       profile_name="test", selection={p.rows[0].key:p.rows[0].revision})
"""
        child = subprocess.run(
            [sys.executable, "-c", launch, str(self.src)], timeout=12
        )
        self.assertEqual(child.returncode, 23)
        self.assertEqual(len(recovery.pending()), 1)
        login = """import json
from rpgtranslate import gui, provider
def reply(self, route, payload=None):
    if route == "/models":
        return {"data":[{"id":"demo","context_length":8192}]}
    lines=json.loads(payload["messages"][1]["content"])["lines"]
    assert len(lines)==1 and lines[0]["text"]=="Open"
    return {"choices":[{"message":{"content":json.dumps(["Ouvrir"])}}]}
provider.Profile.request = reply
raise SystemExit(gui.main())
"""
        for _ in range(2):
            result = subprocess.run(
                [sys.executable, "-c", login, "--recover"], timeout=12
            )
            self.assertEqual(result.returncode, 0)
            self.assertFalse(recovery.pending())
        p = editor.Project(self.src, "fr", "en")
        self.addCleanup(p.close)
        self.assertEqual([r.value for r in p.rows], ["Ouvrir", ""])
