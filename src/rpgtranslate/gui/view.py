"""Local editor display preferences. Only boolean display flags are persisted."""

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QMenu, QPushButton

from .. import provider
from .design import icon


class ViewMenu(QPushButton):
    def __init__(self, table, original, translation):
        super().__init__("View")
        self.setAccessibleName("Editor view options")
        self.setIcon(icon("model"))
        self.table = table
        self.boxes = original, translation
        self.settings = QSettings(
            str(provider.home() / "editor-view.ini"), QSettings.IniFormat
        )
        menu = QMenu(self)
        self.setMenu(menu)
        self.options = {}
        for key, title in [
            ("large", "Larger text"),
            ("compact", "Compact rows"),
            ("speaker", "Show speaker column"),
            ("type", "Show text type column"),
        ]:
            action = menu.addAction(title)
            action.setCheckable(True)
            action.setChecked(self.settings.value(key, False, type=bool))
            action.triggered.connect(self.save)
            self.options[key] = action
        menu.addSeparator()
        menu.addAction("Restore default view", self.restore)
        self.apply()

    def restore(self):
        for action in self.options.values():
            action.setChecked(False)
        self.save()

    def save(self):
        for key, action in self.options.items():
            self.settings.setValue(key, action.isChecked())
        self.settings.sync()
        self.apply()

    def apply(self):
        large = self.options["large"].isChecked()
        compact = self.options["compact"].isChecked()
        for box in self.boxes:
            box.setStyleSheet("QPlainTextEdit { font-size: 18px; }" if large else "")
        self.table.setStyleSheet("QTableView { font-size: 17px; }" if large else "")
        self.table.verticalHeader().setDefaultSectionSize(
            (34 if large else 30) if compact else (46 if large else 40)
        )
        self.table.setColumnWidth(3, 164 if large else 133)
        self.table.setColumnHidden(4, not self.options["speaker"].isChecked())
        self.table.setColumnHidden(5, not self.options["type"].isChecked())
