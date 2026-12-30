"""Exercise navigation and view preferences on generated, linked records."""

import json
import os
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from test_editor import fixture

from rpgtranslate import editor

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    import PySide6
except ImportError:
    PySide6 = None

if PySide6:
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    from rpgtranslate.gui import window


@unittest.skipUnless(PySide6, "Install the desktop extra for Qt tests")
class EditorNavigation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = window.application()

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.enterContext(
            patch.dict(os.environ, RPGTRANSLATE_HOME=str(root / "private"))
        )
        self.src = fixture(root / "input")
        data = self.src / "data"
        (data / "Actors.json").write_text(
            json.dumps([None, {"name": "Blue"}, {"name": "Green"}])
        )
        condition = {"code": 111, "parameters": [4, 1, 1, "Blue"]}
        (data / "Map001.json").write_text(
            json.dumps(
                {"events": [None, {"pages": [{"list": [condition, condition]}]}]}
            )
        )
        self.notice = self.enterContext(
            patch.object(window, "notice", return_value=False)
        )
        self.w = window.Window()
        self.addCleanup(self.dispose)
        self.w.resize(870, 650)
        self.w.show()
        self.open_editor()

    def open_editor(self):
        self.w.opened(editor.Project(self.src, "fr", "en"))
        self.app.processEvents()

    def dispose(self):
        self.notice.return_value = True
        self.w.close()
        self.w.deleteLater()
        self.app.processEvents()

    def test_invalid_edit_keeps_applied_filters_and_text(self):
        w = self.w
        w.files.setCurrentRow(2)
        w.table.selectRow(1)
        w.translation.insertPlainText("Missing code")
        w.status.setCurrentIndex(2)
        self.assertEqual(w.status.currentIndex(), 0)
        w.files.setCurrentRow(1)
        self.assertEqual(w.files.currentRow(), 2)
        w.search.setText("Open")
        QTest.qWait(230)
        self.assertEqual(w.search.text(), "")
        self.assertEqual(w.model.indices, [2, 3])
        self.assertEqual(w.current, 3)
        self.assertEqual(w.translation.toPlainText(), "Missing code")
        self.assertEqual(w.project.done, 0)
        self.assertTrue(self.notice.called)

    def test_invalid_shortcuts_preserve_draft_and_cancel_pending_search(self):
        w = self.w
        w.table.selectRow(3)
        w.translation.insertPlainText("Missing code")
        w.search.setText("Open")
        w.save_shortcut()
        self.assertFalse(w.timer.isActive())
        self.assertEqual(w.search.text(), "")
        w.next_missing.click()
        self.assertEqual(w.current, 3)
        self.assertEqual(w.translation.toPlainText(), "Missing code")
        self.assertEqual(w.project.done, 0)

    def test_optional_columns_and_context_match(self):
        w = self.w
        row = w.project.rows[1]
        row.unit = replace(row.unit, speaker="Guide")
        w.view.options["speaker"].trigger()
        w.view.options["type"].trigger()
        w.search.setText("gUiDe")
        w.scope.setCurrentText("Speaker")
        self.assertEqual(w.model.indices, [1])
        self.assertEqual(w.model.index(0, 4).data(), "Guide")
        self.assertEqual(w.model.index(0, 5).data(), "name")
        w.search.setText("description")
        w.scope.setCurrentText("Context")
        self.assertEqual(w.model.indices, [3])

    def test_linked_progress_counts_each_row_once_and_updates_on_clear(self):
        w = self.w
        w.translation.insertPlainText("Bleu")
        w.save_shortcut()
        for i, expected in enumerate(("1/4", "1/2", "0/2", "1/1")):
            self.assertIn(expected, w.files.item(i).text())
        w.files.setCurrentRow(3)
        self.assertEqual(w.model.indices, [0])
        w.translation.selectAll()
        w.translation.textCursor().removeSelectedText()
        w.save_shortcut()
        self.assertIn("0/2", w.files.item(1).text())
        self.assertIn("0/1", w.files.item(3).text())

    def test_next_missing_wraps_in_file_and_saves_before_moving(self):
        w = self.w
        w.files.setCurrentRow(1)
        w.table.selectRow(1)
        w.translation.setFocus()
        w.translation.insertPlainText("Vert")
        QTest.keyClick(w.translation, Qt.Key_F4)
        self.assertEqual(w.current, 0)
        self.assertEqual(w.project.rows[1].value, "Vert")
        self.assertTrue(w.translation.hasFocus())
        w.translation.insertPlainText("Bleu")
        w.next_missing.click()
        self.assertEqual(w.project.done, 2)
        self.assertEqual(w.current, 0)
        self.assertIn("No missing", w.hint.text())

    def test_scoped_search_and_reset(self):
        w = self.w
        w.translation.insertPlainText("Bleu")
        w.search.setText("bleu")
        w.scope.setCurrentText("Original")
        self.assertEqual(w.model.indices, [])
        w.scope.setCurrentText("Translation")
        self.assertEqual(w.model.indices, [0])
        w.search.setText("Map001")
        w.scope.setCurrentText("File")
        self.assertEqual(w.model.indices, [0])
        w.status.setCurrentIndex(1)
        self.assertEqual(w.model.indices, [])
        w.reset_filters.click()
        self.assertEqual(w.model.indices, [0, 1, 2, 3])
        self.assertFalse(w.timer.isActive())

    def test_click_and_save_shortcut_remove_rows_that_leave_filter(self):
        w = self.w
        w.status.setCurrentIndex(1)
        w.translation.insertPlainText("Bleu")
        point = w.table.visualRect(w.model.index(2, 1)).center()
        QTest.mouseClick(w.table.viewport(), Qt.LeftButton, Qt.NoModifier, point)
        self.app.processEvents()
        selected = w.table.selectionModel().selectedRows()
        self.assertEqual([i.row() for i in selected], [1])
        self.assertEqual(w.current, 2)
        self.assertEqual(w.model.indices, [1, 2, 3])
        w.translation.insertPlainText("Ouvrir")
        w.save_shortcut()
        self.assertEqual(w.model.indices, [1, 3])
        self.assertEqual(w.current, 3)

    def test_view_options_survive_reopen_without_saving_search(self):
        w = self.w
        w.search.setText("Blue")
        w.view.options["large"].trigger()
        w.view.options["compact"].trigger()
        w.view.options["speaker"].trigger()
        w.home()
        self.open_editor()
        self.assertFalse(w.table.isColumnHidden(4))
        self.assertLess(w.table.verticalHeader().defaultSectionSize(), 40)
        self.assertGreater(w.translation.font().pixelSize(), 14)
        self.assertEqual(w.search.text(), "")
        w.view.restore()
        self.assertTrue(w.table.isColumnHidden(4))
        self.assertEqual(w.table.verticalHeader().defaultSectionSize(), 40)
