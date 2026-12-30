"""Local-only desktop run regressions. No game data or external endpoints."""

import json
import os
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from rpgtranslate import editor, provider
from test_editor import fixture

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from rpgtranslate.gui import window
except ImportError:
    window = None


def answer(route, payload=None):
    if route == "/models":
        return {"data": [{"id": "demo", "context_length": 8192}]}
    lines = json.loads(payload["messages"][1]["content"])["lines"]
    values = [
        "Somme [[RT0]]" if "[[RT0]]" in line["text"] else "Ouvrir" for line in lines
    ]
    return {"choices": [{"message": {"content": json.dumps(values)}}]}


@unittest.skipUnless(window, "Requires desktop extra")
class LiveEditor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = window.application()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.enterContext(
            patch.dict(os.environ, RPGTRANSLATE_HOME=str(self.base / "storage"))
        )
        self.enterContext(patch.object(window, "notice", return_value=True))
        self.enterContext(patch("rpgtranslate.gui.commands.notice", return_value=True))
        self.src = fixture(self.base / "game")
        self.w = w = window.Window()
        w.show()
        w.opened(editor.Project(self.src, "fr", "en"))
        w.connection = "local", provider.Profile(timeout=2, retries=0)
        self.addCleanup(self.dispose)
        self.app.processEvents()

    def dispose(self):
        if self.w.worker:
            self.w.request_stop()
            self.wait_until(lambda: not self.w.worker, 5)
        self.w.close()
        self.w.deleteLater()
        self.app.processEvents()

    def wait_until(self, check, timeout=2):
        end = time.monotonic() + timeout
        while not check() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.004)
        self.app.processEvents()
        self.assertTrue(check())

    def test_interaction_and_manual_edit_win(self):
        w = self.w
        entered, release = threading.Event(), threading.Event()

        def slow(route, payload=None):
            if payload:
                entered.set()
                release.wait(3)
            return answer(route, payload)

        with patch.object(provider.Profile, "request", side_effect=slow):
            w.fill_button.click()
            try:
                self.wait_until(entered.is_set)
                for control in (w.search, w.files, w.table, w.translation, w.status):
                    self.assertTrue(control.isEnabled(), control.accessibleName())
                self.assertFalse(w.export_button.isEnabled())
                w.search.setText("Open")
                self.wait_until(lambda: w.model.indices == [0])
                w.translation.insertPlainText("Manuel")
                w.save_shortcut()
                self.assertEqual(w.project.rows[0].value, "Manuel")
                w.reset_filters.click()
                w.table.selectRow(1)
                w.translation.insertPlainText("En cours %1")
            finally:
                release.set()
                self.wait_until(lambda: not w.worker)
        self.assertEqual(w.project.rows[0].value, "Manuel")
        self.assertEqual(w.translation.toPlainText(), "En cours %1")
        self.assertTrue(w.translation.document().isModified())
        w.save_shortcut()
        self.assertEqual(w.project.done, 2)
        self.assertIn("2/2", w.files.item(1).text())

    def test_stop_disconnects_pending_completion(self):
        started, disconnected = threading.Event(), threading.Event()

        class Server(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(answer("/models")).encode())

            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                started.set()
                self.connection.settimeout(4)
                if self.connection.recv(1) == b"":
                    disconnected.set()

        server = ThreadingHTTPServer(("127.0.0.1", 0), Server)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        w = self.w
        w.connection[1].url = f"http://127.0.0.1:{server.server_port}/v1"
        w.fill_button.click()
        self.wait_until(started.is_set)
        w.cancel.click()
        self.wait_until(lambda: disconnected.is_set() and not w.worker, 0.8)
        self.assertEqual(w.project.done, 0)
        self.assertIn("Stopped", w.message.text())

    def test_single_line_from_left_click(self):
        w = self.w
        with patch.object(provider.Profile, "request", side_effect=answer) as calls:
            point = w.table.visualRect(w.model.index(1, 3)).center()
            QTest.mouseClick(w.table.viewport(), Qt.LeftButton, Qt.NoModifier, point)
            self.app.processEvents()
            menu = self.app.activePopupWidget()
            self.assertIsNotNone(menu)
            try:
                action = next(a for a in menu.actions() if "Translate line" in a.text())
                action.trigger()
            finally:
                menu.close()
            self.wait_until(lambda: not w.worker)
            self.assertEqual(calls.call_count, 2)
        self.assertEqual([r.value for r in w.project.rows], ["", "Somme %1"])

    def test_pause_progress_resume_and_missing_filter(self):
        w = self.w
        started, release = threading.Event(), threading.Event()
        requests = []

        def slow(route, payload=None):
            if payload:
                requests.append(payload)
                started.set()
                release.wait(3)
            return answer(route, payload)

        w.status_buttons[1].click()
        with patch.object(provider.Profile, "request", side_effect=slow):
            w.fill_button.click()
            try:
                self.wait_until(started.is_set)
                w.pause.click()
                release.set()
                self.wait_until(lambda: w.model.indices == [1])
                self.assertEqual(len(requests), 1)
                self.assertEqual(w.meter.value(), 1)
                self.assertEqual(w.run_bar.value(), 1)
                self.assertEqual(w.current, 1)
                self.assertIn("1/2", w.files.item(1).text())
                self.assertIn("Paused", w.message.text())
                w.details.click()
                self.assertIn(
                    "Provider decode speed unavailable", w.monitor_label.text()
                )
                self.assertFalse(w.monitor.isModal())
                w.pause.click()
                self.wait_until(lambda: not w.worker)
            finally:
                release.set()
        self.assertEqual(w.project.done, 2)
        self.assertEqual(w.model.indices, [])
        self.assertIsNone(w.current)
        self.assertEqual(w.run_bar.value(), 2)
        w.status_buttons[2].click()
        self.assertEqual(w.model.indices, [0, 1])

    def test_saved_flags_and_rejected_reply_survive_reopen(self):
        w = self.w
        w.actions["flag"].trigger()
        w.table.selectRow(1)

        def bad(route, payload=None):
            if not payload:
                return answer(route)
            return {"choices": [{"message": {"content": '["lost placeholder"]'}}]}

        with patch.object(provider.Profile, "request", side_effect=bad):
            w.translate_button.click()
            self.wait_until(lambda: not w.worker)
        self.assertEqual(w.project.done, 0)
        w.home()
        self.app.processEvents()
        w.reopen(w.recent.item(0))
        self.wait_until(lambda: not w.worker)
        w.status_buttons[3].click()
        self.assertEqual(w.model.indices, [0, 1])
        self.assertIn("review", w.hint.text())
        w.actions["flag"].trigger()
        self.assertEqual(w.model.indices, [1])
        self.assertIn("placeholders", w.hint.text())
        with patch.object(provider.Profile, "request", side_effect=answer):
            w.translate_button.click()
            self.wait_until(lambda: not w.worker)
        self.assertEqual(w.model.indices, [])
        self.assertEqual(w.review, set())
        w.home()
        w.forget.click()
        self.assertEqual(w.recent.count(), 0)

    def test_scoped_run_and_retranslation_undo(self):
        w = self.w
        w.search.setText("Total")
        with patch.object(provider.Profile, "request", side_effect=answer):
            w.actions["visible"].trigger()
            self.wait_until(lambda: not w.worker)
            self.assertEqual([r.value for r in w.project.rows], ["", "Somme %1"])
            w.clear_filters()
            w.translation.insertPlainText("Manuel")
            w.save_shortcut()
            w.translate_button.click()
            self.wait_until(lambda: not w.worker)
            self.assertEqual(w.project.rows[0].value, "Ouvrir")
            w.actions["restore"].trigger()
            self.assertEqual(w.translation.toPlainText(), "Manuel")
            self.assertEqual(w.project.done, 2)

    def test_selection_filter_isolation_and_no_provider_change(self):
        w = self.w
        (self.src / "data/Actors.json").write_text(
            json.dumps([None, {"name": "Pearl"}, {"name": "River"}])
        )
        w.home()
        w.opened(editor.Project(self.src, "fr", "en"))
        w.table.selectRow(1)
        w.overrides = dict(concurrency=1, batch=1)
        with patch.object(provider.Profile, "request", side_effect=answer):
            w.actions["selected"].trigger()
            self.wait_until(lambda: not w.worker)
        self.assertEqual([r.value for r in w.project.rows], ["", "Ouvrir", "", ""])
        self.assertEqual(w.connection[1].batch, 10)
        w.search.setText("Open")
        w.scope.setCurrentIndex(1)
        self.assertEqual(w.model.indices, [2])
        w.actions["prev"].trigger()
        self.assertEqual(w.current, 2)
        w.find_file.setText("nomatch")
        w.reset_filters.click()
        self.assertFalse(w.files.item(1).isHidden())

    def test_atomic_replace_and_undo(self):
        w = self.w
        w.translation.insertPlainText("Total")
        w.save.click()
        w.translation.insertPlainText("Total %1")
        w.save_shortcut()
        w.replace_matches("Total", "Total %2")
        self.assertEqual([r.value for r in w.project.rows], ["Total", "Total %1"])
        w.replace_matches("total", "Somme", False)
        self.assertEqual([r.value for r in w.project.rows], ["Somme", "Somme %1"])
        w.undo_saved()
        self.assertEqual([r.value for r in w.project.rows], ["Total", "Total %1"])

    def test_empty_discovery_stops_before_translation_and_allows_retry(self):
        w = self.w
        w.connection = "local", provider.Profile(strata_profile="mock")
        with patch.object(
            provider.Profile, "request", return_value={"data": []}
        ) as get:
            w.fill_button.click()
            self.wait_until(lambda: not w.worker)
            get.assert_called_once_with("/models")
            self.assertIn("No models listed", w.message.text())
            self.assertFalse(w.watch.timer.isActive())
            w.details.click()
            details = w.monitor_label.text()
            self.assertIn("No models listed", details)
            self.assertIn("Find models", details)
            self.assertNotIn("Discovering", details)
            self.assertEqual(w.project.done, 0)
            self.assertTrue(w.export_button.isEnabled())
            w.translation.insertPlainText("Manuel")
            w.save_shortcut()
        with patch.object(provider.Profile, "request", side_effect=answer) as calls:
            w.fill_button.click()
            self.wait_until(lambda: not w.worker)
            self.assertEqual(calls.call_count, 2)
        self.assertEqual([r.value for r in w.project.rows], ["Manuel", "Somme %1"])
        self.assertNotIn("No models listed", w.monitor_label.text())

    def test_unloaded_model_never_receives_project_text(self):
        w = self.w
        for model in ("", "demo"):
            w.connection = "local", provider.Profile(model=model, strata_profile="mock")
            data = [{"id": "demo", "loaded": False}]
            if model:
                data.append({"id": "other", "loaded": True})
            with (
                self.subTest(model=model),
                patch.object(
                    provider.Profile, "request", return_value={"data": data}
                ) as get,
            ):
                w.translate_button.click()
                self.wait_until(lambda: not w.worker)
                get.assert_called_once_with("/models")
                self.assertIn("loaded", w.message.text())
                self.assertEqual(w.stats["requests"], 0)
                self.assertEqual(w.project.done, 0)
                self.assertFalse(w.review)
                self.assertEqual(w.connection[1].model, model)

    def test_unloaded_telemetry_is_distinct_from_idle_or_unavailable(self):
        from rpgtranslate.gui import activity

        cfg = provider.Profile(strata_profile="mock")
        for work in ({}, {"work": {"active": 0, "queued": 0}}):
            with (
                self.subTest(work=work),
                patch.object(
                    provider.Profile, "request", return_value={"loaded": False, **work}
                ),
            ):
                reading = activity.sample(cfg)
                self.assertIsNotNone(reading)
                busy, text = reading
                self.assertFalse(busy)
                self.assertIn("No model loaded", text)
                self.assertNotIn("Idle", text)

    def test_post_stop_unloaded_sample_ends_watch_without_claiming_idle(self):
        w = self.w
        cfg = provider.Profile(strata_profile="mock")
        sample = {"model": {"loaded": False}, "work": {"active": 0, "queued": 0}}
        with patch.object(provider.Profile, "request", return_value=sample) as get:
            w.watch.start(cfg)
            w.watch.finish(True)
            w.watch.next_check = 0
            self.wait_until(lambda: not w.watch.timer.isActive())
            get.assert_called_once_with("/telemetry")
        self.assertIn("No model loaded", w.server_status.text())
        self.assertIn("Last sample", w.server_status.text())

    def test_strata_after_stop_is_server_wide_and_bounded(self):
        from rpgtranslate.gui import activity

        w = self.w
        sample = {
            "work": {"active": 1, "queued": 0, "requests": [{"state": "reading"}]},
            "devices": [{"util": 96}],
        }
        with patch.object(provider.Profile, "request", return_value=sample) as mock:
            self.assertIsNone(activity.sample(provider.Profile()))
            mock.assert_not_called()
            cfg = provider.Profile(strata_profile="mock")
            w.watch.start(cfg)
            w.watch.finish(True)
            w.watch.next_check = 0
            self.wait_until(lambda: "Reading prompt" in w.server_status.text())
            self.assertIn("GPU 96%", w.server_status.text())
            self.assertIn("shared", w.server_status.text())
            sample["work"] = {"active": 0, "queued": 0}
            w.watch.next_check = 0
            self.wait_until(lambda: not w.watch.timer.isActive())
            self.assertIn("Idle", w.server_status.text())
            self.assertEqual(mock.call_count, 2)
        w.home()
        self.assertFalse(w.watch.timer.isActive())

    def test_late_success_after_stop_is_discarded(self):
        w = self.w
        started, release = threading.Event(), threading.Event()

        def slow(route, payload=None):
            if payload:
                started.set()
                release.wait(3)
            return answer(route, payload)

        with patch.object(provider.Profile, "request", side_effect=slow) as calls:
            w.fill_button.click()
            self.wait_until(started.is_set)
            w.request_stop()
            release.set()
            self.wait_until(lambda: not w.worker)
            self.assertEqual(calls.call_count, 2)
        self.assertEqual(w.project.done, 0)
        self.assertEqual(w.review, set())

    def test_decode_metrics_only_use_real_provider_timings(self):
        w = self.w

        def timed(route, payload=None):
            data = answer(route, payload)
            data["timings"] = {"predicted_per_second": 31.2}
            return data

        with patch.object(provider.Profile, "request", side_effect=timed):
            w.fill_button.click()
            self.wait_until(lambda: not w.worker)
        w.details.click()
        self.assertIn("31.2 tokens/s", w.monitor_label.text())
        self.assertIn("Lines per request", w.monitor_label.text())
        self.assertIn("Gaps between requests", w.monitor_label.text())


class BatchWrites(unittest.TestCase):
    def test_gaps_only_when_all_requests_are_idle(self):
        control = provider.RunControl()
        with patch.object(provider.time, "monotonic", side_effect=[1.0, 1.25, 2.0]):
            with control.translation_request(8):
                with control.translation_request(4):
                    pass
                with control.translation_request(5):
                    pass
            with self.assertRaises(ValueError), control.translation_request(2):
                raise ValueError
        self.assertEqual(control.batch_stats(), ([8, 4, 5, 2], [0.25]))
        self.assertEqual(control.inflight, 0)

    def test_repair_splits_bad_object_without_twelve_separate_calls(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(os.environ, RPGTRANSLATE_HOME=tmp + "/draft"),
        ):
            src = fixture(Path(tmp) / "game")
            (src / "data/Items.json").write_text(
                json.dumps([None] + [{"name": f"Stone {i}"} for i in range(12)])
            )
            p = editor.Project(src, "fr", "en")
            self.addCleanup(p.close)
            sizes = []

            def split(route, payload=None):
                if payload:
                    sizes.append(
                        len(json.loads(payload["messages"][1]["content"])["lines"])
                    )
                    if len(sizes) == 1:
                        return {"choices": [{"message": {"content": "bad"}}]}
                return answer(route, payload)

            with patch.object(provider.Profile, "request", side_effect=split):
                p.fill(provider.Profile(batch=12, retries=2))
            self.assertEqual(sizes, [12, 6, 6])
            self.assertEqual(p.done, 12)
            p.close()

    def test_batch_is_one_checkpoint(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(os.environ, RPGTRANSLATE_HOME=tmp + "/draft"),
        ):
            src = fixture(Path(tmp) / "game")
            (src / "data/Items.json").write_text(
                json.dumps([None] + [{"name": f"Item {i}"} for i in range(12)])
            )
            p = editor.Project(src, "fr", "en")
            try:
                statements = []
                p.db.set_trace_callback(statements.append)
                with patch.object(provider.Profile, "request", side_effect=answer):
                    result = p.fill(provider.Profile(batch=12))
                self.assertEqual(result["requests"], 1)
                self.assertEqual(p.done, 12)
                self.assertEqual(statements.count("COMMIT"), 1)
            finally:
                p.close()
