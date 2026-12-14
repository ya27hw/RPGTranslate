"""Exercise native controls with generated strings and no external provider."""

import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from rpgtranslate import provider
from test_editor import fixture

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    import PySide6
except ImportError:
    PySide6 = None

if PySide6:
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from rpgtranslate.gui import window
    from rpgtranslate.gui.connection import Connection


@unittest.skipUnless(PySide6, "Install the desktop extra for Qt tests")
class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = window.application()

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.enterContext(
            patch.dict(os.environ, RPGTRANSLATE_HOME=str(self.base / "drafts"))
        )
        self.src = fixture(self.base / "input")
        self.notice = self.enterContext(
            patch.object(window, "notice", return_value=False)
        )
        self.w = w = window.Window()
        w.resize(880, 660)
        w.show()
        self.addCleanup(self.dispose)
        w.target.setCurrentIndex(w.target.findData("fr"))
        with patch.object(
            window.QFileDialog, "getExistingDirectory", return_value=str(self.src)
        ):
            w.open_folder.click()
        self.wait(w)
        self.assertIsNotNone(w.project)
        self.assertEqual(w.project.target, "fr")

    def dispose(self):
        self.wait(self.w)
        self.notice.return_value = True
        self.w.close()
        self.w.deleteLater()
        self.app.processEvents()

    def wait(self, widget):
        end = time.monotonic() + 8
        while widget.worker and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.005)
        self.app.processEvents()
        self.assertIsNone(widget.worker)

    def test_keyboard_filter_export_reopen(self):
        w = self.w
        self.assertEqual(w.original.toPlainText(), "Open")
        w.translation.setFocus()
        QTest.keyClicks(w.translation, "Ouvrir")
        QTest.keyClick(w.translation, Qt.Key_Return, Qt.ControlModifier)
        self.assertEqual(w.current, 1)
        self.assertEqual(w.project.done, 1)
        w.status.setCurrentIndex(1)
        self.assertEqual(w.model.indices, [1])
        w.translation.insertPlainText("Somme")
        w.save.click()
        self.assertTrue(self.notice.called)
        self.assertEqual(w.current, 1)
        self.assertEqual(w.project.done, 1)
        w.translation.insertPlainText(" %1")
        w.save.click()
        self.assertEqual(w.model.indices, [])
        self.assertEqual(w.project.done, 2)
        self.assertFalse(w.fill_button.isEnabled())
        w.status.setCurrentIndex(0)
        w.search.setText("Somme")
        QTest.qWait(240)
        self.assertEqual(w.model.indices, [1])
        out = self.base / "result"
        with patch.object(
            window.QFileDialog, "getSaveFileName", return_value=(str(out), "")
        ):
            w.export_button.click()
        self.wait(w)
        data = json.loads((out / "data/Items.json").read_text())
        self.assertEqual(data[1], {"name": "Ouvrir", "description": "Somme %1"})
        w.home()
        self.assertIsNone(w.project)
        w.open_path(self.src)
        self.wait(w)
        self.assertEqual(w.project.done, 2)
        self.assertEqual(w.translation.toPlainText(), "Ouvrir")

    def test_explicit_provider_and_partial_consent(self):
        w = self.w
        w.connection = "unit", provider.Profile()
        with (
            patch.object(provider.Profile, "request") as call,
            patch.object(window.QFileDialog, "getSaveFileName") as choose,
        ):
            w.fill_button.click()
            w.export_button.click()
            call.assert_not_called()
            choose.assert_not_called()
            self.assertIsNone(w.worker)

    def test_model_worker_and_review(self):
        w = self.w
        w.connection = "unit", provider.Profile()
        self.notice.return_value = True

        def reply(route, payload=None):
            if route == "/models":
                return {"data": [{"id": "mock"}]}
            line = json.loads(payload["messages"][1]["content"])["lines"][0]
            result = "Ouvrir" if line["text"] == "Open" else "Somme [[RT0]]"
            return {"choices": [{"message": {"content": json.dumps([result])}}]}

        with patch.object(provider.Profile, "request", side_effect=reply):
            w.fill_button.click()
            self.wait(w)
        self.assertEqual([r.value for r in w.project.rows], ["Ouvrir", "Somme %1"])
        self.assertEqual(w.translation.toPlainText(), "Ouvrir")
        self.assertFalse(w.fill_button.isEnabled())

    def test_profile_discovery_and_no_credential_storage(self):
        w = self.w
        dialog = Connection(w)
        self.addCleanup(dialog.close)
        dialog.name.setText("demo")
        dialog.key.setText("TRANSLATION_API_KEY")
        with (
            patch.dict(os.environ, TRANSLATION_API_KEY="fake-test-value"),
            patch("rpgtranslate.gui.connection.notice", return_value=True),
            patch.object(
                provider.Profile,
                "models",
                return_value=[{"id": "sample", "loaded": True}],
            ),
        ):
            dialog.find_models()
            self.wait(dialog)
            self.assertEqual(dialog.model.currentText(), "sample")
            dialog.use.click()
        self.assertEqual(dialog.selection[0], "demo")
        saved = provider.profiles()
        self.assertEqual(saved["demo"]["key_env"], "TRANSLATION_API_KEY")
        self.assertNotIn("fake-test-value", json.dumps(saved))
        saved_dialog = Connection(w, "demo")
        self.addCleanup(saved_dialog.close)
        self.assertEqual(saved_dialog.model.currentText(), "sample")
        self.assertTrue(saved_dialog.url.isReadOnly())

    def test_invalid_navigation_keeps_input(self):
        w = self.w
        w.table.selectRow(1)
        w.translation.insertPlainText("Bad")
        w.table.selectRow(0)
        self.assertEqual(w.current, 1)
        self.assertEqual(w.table.currentIndex().row(), 1)
        self.assertEqual(w.translation.toPlainText(), "Bad")
        self.assertEqual(w.project.done, 0)
