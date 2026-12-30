"""Views over row indexes, so large inputs do not create a widget per string."""

from collections import Counter
from html import escape
from pathlib import Path

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QListWidget, QListWidgetItem

from .. import dialogue, text, pipeline
from .design import icon


def issue(row):
    if row.issue:
        return row.issue
    if row.term_warning:
        return row.term_warning
    if row.flagged:
        return "Marked for review"
    if row.value:
        return text.overflow(
            row.unit, row.value, row.unit.limit or 52
        ) or text.quality_warning(row.unit, row.value)
    return ""


def paths(row):
    # Multiple linked occurrences in one file share one editable row.
    return {place[0] for place in row.places}


class ProjectFiles(QListWidget):
    def __init__(self, project):
        super().__init__()
        self.project = project
        self.setAccessibleName("Project files, translated lines out of total")
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setTextElideMode(Qt.ElideMiddle)
        self.totals = Counter(path for row in project.rows for path in paths(row))
        self.items = {None: QListWidgetItem(self)}
        self.complete = icon("done", "#88adff")
        self.file_icon = icon("file")
        for path in sorted(self.totals):
            item = QListWidgetItem(self.file_icon, "", self)
            item.setData(Qt.UserRole, path)
            self.items[path] = item
        self.setCurrentRow(0)

    def recount(self):
        self.done = Counter(
            path for row in self.project.rows if row.value for path in paths(row)
        )
        for path in self.items:
            self.display_count(path)

    def edited(self, row, delta):
        if delta:
            for path in paths(row):
                self.done[path] += delta
                self.display_count(path)
            self.display_count(None)

    def display_count(self, path):
        item = self.items[path]
        if path is None:
            name = "All files"
            done, total = self.project.done, len(self.project.rows)
        else:
            name = Path(path).name
            done, total = self.done[path], self.totals[path]
        if path:
            item.setIcon(self.complete if done == total else self.file_icon)
        item.setText(f"{name}   {done:,}/{total:,}")
        summary = f"{path or name} — {done:,} of {total:,} translated"
        item.setData(Qt.AccessibleTextRole, summary)
        item.setToolTip(f"<p>{escape(summary)}</p>")


class Table(QAbstractTableModel):
    headers = ("#", "Original", "Translation", "Status   ▾", "Speaker", "Type", "⋯")

    def __init__(self, project, parent=None):
        super().__init__(parent)
        self.project = project
        self.indices = list(range(len(project.rows)))
        self.icons = {
            key: icon(key, tint)
            for key, tint in (
                ("missing", "#f5bb7b"),
                ("done", "#98baff"),
                ("review", "#d7acff"),
            )
        }
        self.file = None
        self.status = 0
        self.needle = ""
        self.scope = "all"

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.indices)

    def columnCount(self, parent=QModelIndex()):
        return len(self.headers)

    def headerData(self, section, direction, role):
        if role == Qt.DisplayRole and direction == Qt.Horizontal:
            return self.headers[section]

    def data(self, index, role):
        if not index.isValid():
            return
        i = self.indices[index.row()]
        row = self.project.rows[i]
        col = index.column()
        if role == Qt.DisplayRole:
            if col == 6:
                return "•••"
            if col == 0:
                return str(i + 1)
            if col == 1:
                return row.unit.text.replace("\n", " ↵ ")
            if col == 2:
                return row.value.replace("\n", " ↵ ") or "—"
            if col == 4:
                return dialogue.speaker_label(row.unit) or "—"
            if col == 5:
                return row.unit.kind
            return (
                "Review" if issue(row) else ("Translated" if row.value else "Missing")
            )
        if role == Qt.ToolTipRole:
            if col in (3, 6):
                return escape(
                    (issue(row) + "\n" if issue(row) else "")
                    + "Click for line actions  ·  F6 to translate"
                )
            if col in (1, 2):
                return (
                    "<p>"
                    + escape((row.unit.text if col == 1 else row.value)[:1400]).replace(
                        "\n", "<br>"
                    )
                    + "</p>"
                )
        if role == Qt.DecorationRole and col == 3:
            state = "review" if issue(row) else "done" if row.value else "missing"
            return self.icons[state]
        if role == Qt.ForegroundRole and col in (0, 3, 6):
            if col != 3:
                return QColor("#a0abc1")
            return QColor(
                "#d7acff" if issue(row) else "#98baff" if row.value else "#f5bb7b"
            )

    def matches(self, row):
        if (
            (self.status == 1 and row.value)
            or (self.status == 2 and not row.value)
            or (self.status == 3 and not issue(row))
            or (self.status == 4 and row.unit.kind not in pipeline.TERMS)
            or (self.status == 5 and row.value != row.unit.text)
        ):
            return False
        q, scope = self.needle, self.scope
        if not q:
            return True
        if scope == "file":
            return any(q in place[0].casefold() for place in row.places)
        unit = row.unit
        return (
            (scope in ("all", "original") and q in unit.text.casefold())
            or (scope in ("all", "translation") and q in row.value.casefold())
            or (
                scope in ("all", "speaker")
                and q in dialogue.speaker_label(unit).casefold()
            )
            or (
                scope == "context"
                and (q in unit.context.casefold() or q in unit.kind.casefold())
            )
        )

    def sync(self, changed):
        """Update filtered membership by row id, preserving other persistent indexes."""
        from bisect import bisect_left

        for i in sorted(changed):
            row = self.project.rows[i]
            pos = bisect_left(self.indices, i)
            shown = pos < len(self.indices) and self.indices[pos] == i
            visible = (not self.file or self.file in paths(row)) and self.matches(row)
            if shown and not visible:
                self.beginRemoveRows(QModelIndex(), pos, pos)
                self.indices.pop(pos)
                self.endRemoveRows()
            elif visible and not shown:
                self.beginInsertRows(QModelIndex(), pos, pos)
                self.indices.insert(pos, i)
                self.endInsertRows()
            elif shown:
                self.dataChanged.emit(self.index(pos, 2), self.index(pos, 3))

    def select(self, file, status, needle, scope="all"):
        self.beginResetModel()
        self.file = file
        self.status = status
        self.needle = needle.strip().casefold()
        self.scope = scope
        self.indices = [
            i
            for i, row in enumerate(self.project.rows)
            if (not file or any(loc[0] == file for loc in row.places))
            and self.matches(row)
        ]
        self.endResetModel()
