"""A view over row indexes, so large inputs do not create a widget per string."""

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtGui import QColor

from .. import text


def issue(row):
    if row.issue:
        return row.issue
    if row.value:
        return text.overflow(row.unit, row.value, row.unit.limit or 52) or ""
    return ""


class Table(QAbstractTableModel):
    def __init__(self, project, parent=None):
        super().__init__(parent)
        self.project = project
        self.indices = list(range(len(project.rows)))

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.indices)

    def columnCount(self, parent=QModelIndex()):
        return 4

    def headerData(self, section, direction, role):
        if role == Qt.DisplayRole and direction == Qt.Horizontal:
            return ("#", "Original", "Translation", "Status")[section]

    def data(self, index, role):
        if not index.isValid():
            return
        i = self.indices[index.row()]
        row = self.project.rows[i]
        col = index.column()
        if role == Qt.DisplayRole:
            if col == 0:
                return str(i + 1)
            if col == 1:
                return row.unit.text.replace("\n", " ↵ ")
            if col == 2:
                return row.value.replace("\n", " ↵ ") or "—"
            return (
                "Review" if issue(row) else ("Translated" if row.value else "Missing")
            )
        if role == Qt.ForegroundRole and col in (0, 3):
            if col == 0:
                return QColor("#637984")
            return QColor(
                "#98510d" if issue(row) else "#116858" if row.value else "#6c7d87"
            )

    def select(self, file, status, needle):
        self.beginResetModel()
        q = needle.strip().casefold()
        self.indices = [
            i
            for i, r in enumerate(self.project.rows)
            if (not file or any(loc[0] == file for loc in r.places))
            and (
                not status
                or (status == 1 and not r.value)
                or (status == 2 and r.value)
                or (status == 3 and issue(r))
            )
            and (
                not q
                or q in r.unit.text.casefold()
                or q in r.value.casefold()
                or q in r.unit.speaker.casefold()
            )
        ]
        self.endResetModel()
