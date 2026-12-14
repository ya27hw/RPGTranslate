"""Native desktop workflow. Files and provider replies are always plain text."""

import sys
import threading
from collections import Counter
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHeaderView,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPlainTextEdit,
    QProgressBar,
    QSizePolicy,
    QStackedWidget,
    QTableView,
    QWidget,
)

from .. import editor, jobs
from .connection import Connection, destination
from .design import STYLES, Banner, Worker, button, icon, label, layout, logo, notice
from .table import Table, issue

LANGUAGES = {
    "en": "English",
    "ar": "Arabic",
    "zh": "Chinese",
    "nl": "Dutch",
    "fr": "French",
    "de": "German",
    "id": "Indonesian",
    "it": "Italian",
    "ja": "Japanese",
    "ko": "Korean",
    "pl": "Polish",
    "pt": "Portuguese",
    "ru": "Russian",
    "es": "Spanish",
    "th": "Thai",
    "tr": "Turkish",
    "uk": "Ukrainian",
    "vi": "Vietnamese",
}


def language_menu(source=False):
    menu = QComboBox()
    menu.setAccessibleName("Source language" if source else "Target language")
    if source:
        menu.addItem("Detect automatically", None)
    for code, name in LANGUAGES.items():
        menu.addItem(name, code)
    menu.setEditable(True)
    menu.setInsertPolicy(QComboBox.NoInsert)
    return menu


def language(menu):
    index = menu.findText(menu.currentText())
    if index >= 0:
        return menu.itemData(index)
    return menu.currentText().strip()


def application():
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName("RPGTranslate")
    app.setStyle("Fusion")
    app.setStyleSheet(STYLES)
    app.setWindowIcon(logo())
    return app


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("RPGTranslate")
        self.resize(1160, 790)
        self.setMinimumSize(870, 650)
        self.setAcceptDrops(True)
        self.project = self.worker = self.connection = None
        self.current = None
        self.stop = None
        self.changing = False
        canvas = QWidget()
        canvas.setObjectName("canvas")
        self.setCentralWidget(canvas)
        col = layout(canvas, space=0)
        bar = QFrame()
        bar.setObjectName("bar")
        head = layout(bar, True, (24, 12, 24, 12))
        mark = label("")
        mark.setPixmap(logo().pixmap(36, 36))
        head.addWidget(mark)
        head.addWidget(label("RPGTranslate", "brand"))
        head.addStretch()
        self.provider = button("Set up provider", self.configure, "model", "quiet")
        head.addWidget(self.provider)
        self.help_button = button("Help", self.help, "help", "quiet")
        head.addWidget(self.help_button)
        col.addWidget(bar)
        self.pages = QStackedWidget()
        self.pages.addWidget(self.welcome())
        col.addWidget(self.pages, 1)
        self.activity = QFrame()
        foot = layout(self.activity, True, (24, 4, 24, 12))
        self.message = label("", "strong", True)
        foot.addWidget(self.message, 1)
        self.cancel = button("Stop after batch", self.request_stop)
        foot.addWidget(self.cancel)
        self.activity.hide()
        col.addWidget(self.activity)
        QShortcut("Ctrl+O", self, self.pick_shortcut)
        QShortcut("Ctrl+F", self, self.focus_search)
        QShortcut("Ctrl+Return", self, self.next_shortcut)
        QShortcut("Ctrl+Enter", self, self.next_shortcut)
        QShortcut("Ctrl+S", self, self.save_shortcut)

    def welcome(self):
        page = QWidget()
        outer = layout(page, True, (36, 16, 36, 16))
        center = QWidget()
        center.setMaximumWidth(940)
        outer.addWidget(center)
        col = layout(center, space=18)
        col.addStretch(2)
        banner = Banner()
        inside = layout(banner, margin=(32, 22, 28, 22), space=8)
        inside.addStretch()
        inside.addWidget(label("RPG MAKER  /  LOCALIZATION", "eyebrow"))
        inside.addWidget(label("Translate a project", "heading"))
        inside.addWidget(label("Drop a folder or archive here to start or resume.", ""))
        inside.addSpacing(10)
        actions = layout(horizontal=True, space=12)
        self.open_folder = button("Open folder", self.pick_folder, "folder", "main")
        self.open_archive = button("Open archive", self.pick_archive, "archive")
        actions.addWidget(self.open_folder)
        actions.addWidget(self.open_archive)
        actions.addStretch()
        inside.addLayout(actions)
        inside.addStretch()
        col.addWidget(banner)
        languages = QFrame()
        languages.setObjectName("card")
        pair = layout(languages, True, (24, 18, 24, 20), 18)
        self.source, self.target = language_menu(True), language_menu()
        for title, menu in (
            ("Original language", self.source),
            ("Translate into", self.target),
        ):
            if menu is self.target:
                arrow = label("")
                arrow.setPixmap(icon("arrow").pixmap(22, 22))
                arrow.setContentsMargins(0, 26, 0, 0)
                pair.addWidget(arrow)
            side = layout(space=7)
            side.addWidget(label(title, "strong"))
            side.addWidget(menu)
            pair.addLayout(side, 1)
        col.addWidget(languages)
        col.addSpacing(2)
        info = layout(horizontal=True, margin=(5, 0, 5, 0), space=26)
        for glyph, title, body in [
            (
                "edit",
                "Edit by hand",
                "Search the original text and save each translation as you go.",
            ),
            (
                "auto",
                "Fill missing lines",
                "Optionally connect a model and review its suggestions.",
            ),
            (
                "shield",
                "Export a copy",
                "Check the translated files in a new folder. The original stays intact.",
            ),
        ]:
            side = layout(space=6)
            caption = layout(horizontal=True, space=8)
            art = label("")
            art.setPixmap(icon(glyph).pixmap(19, 19))
            caption.addWidget(art)
            caption.addWidget(label(title, "strong"))
            caption.addStretch()
            side.addLayout(caption)
            side.addWidget(label(body, "muted", True))
            side.addStretch()
            info.addLayout(side, 1)
        col.addLayout(info)
        col.addStretch(3)
        bottom = label(
            "Drafts stay on this device. Opening a project sends no text to a provider.",
            "muted",
            True,
        )
        bottom.setAlignment(Qt.AlignCenter)
        col.addWidget(bottom)
        return page

    def build_editor(self):
        p = self.project
        page = QWidget()
        col = layout(page, margin=(22, 15, 22, 15), space=12)
        header = layout(horizontal=True)
        header.addWidget(button("Projects", self.home, "back", "quiet"))
        header.addWidget(label(p.engine.upper(), "tag"))
        self.title = label(p.path.name, "title")
        self.title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        header.addWidget(self.title, 1)
        header.addWidget(
            label(
                f"{LANGUAGES.get(p.source, p.source)}  →  {LANGUAGES.get(p.target, p.target)}",
                "strong",
            )
        )
        self.fill_button = button("Fill missing", self.fill, "auto")
        self.export_button = button("Export copy", self.export, "export", "main")
        header.addWidget(self.fill_button)
        header.addWidget(self.export_button)
        col.addLayout(header)
        body = layout(horizontal=True, space=16)
        left = QWidget()
        left.setFixedWidth(195)
        rail = layout(left, space=10)
        rail.addWidget(label("PROGRESS", "eyebrow"))
        self.tally = label("", "strong")
        rail.addWidget(self.tally)
        self.meter = QProgressBar()
        self.meter.setRange(0, len(p.rows))
        self.meter.setTextVisible(False)
        self.meter.setFixedHeight(7)
        rail.addWidget(self.meter)
        rail.addSpacing(6)
        rail.addWidget(label("PROJECT FILES", "eyebrow"))
        self.files = QListWidget()
        self.files.setAccessibleName("Project files")
        self.files.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.files.setTextElideMode(Qt.ElideMiddle)
        counts = Counter(f for r in p.rows for f in {place[0] for place in r.places})
        self.files.addItem(f"All files   ({len(p.rows):,})")
        for path in sorted(counts):
            item = QListWidgetItem(
                icon("file"), f"{Path(path).name}   ({counts[path]:,})"
            )
            item.setData(Qt.UserRole, path)
            self.files.addItem(item)
        self.files.setCurrentRow(0)
        rail.addWidget(self.files, 1)
        rail.addWidget(
            button(
                f"Scan notes ({len(p.info['warnings'])})", self.notes, "file", "quiet"
            )
        )
        body.addWidget(left)
        work = layout(space=10)
        tools = layout(horizontal=True)
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText("Search original or translation   ·   Ctrl+F")
        self.search.setAccessibleName("Search strings")
        tools.addWidget(self.search, 1)
        self.status = QComboBox()
        self.status.setAccessibleName("Filter by status")
        self.status.addItems(["All statuses", "Missing", "Translated", "Review"])
        self.status.setMinimumWidth(158)
        tools.addWidget(self.status)
        work.addLayout(tools)
        self.model = Table(p, page)
        self.table = QTableView()
        self.table.setAccessibleName("Translations")
        self.table.setModel(self.model)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(40)
        self.table.setSelectionMode(QTableView.SingleSelection)
        self.table.setSelectionBehavior(QTableView.SelectRows)
        self.table.setWordWrap(False)
        self.table.setVerticalScrollMode(QTableView.ScrollPerPixel)
        self.table.setShowGrid(False)
        h = self.table.horizontalHeader()
        h.setDefaultAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        h.setHighlightSections(False)
        h.setSectionResizeMode(1, QHeaderView.Stretch)
        h.setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.setColumnWidth(0, 65)
        self.table.setColumnWidth(3, 115)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        work.addWidget(self.table, 1)
        self.detail = label("", "muted")
        self.detail.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        work.addWidget(self.detail)
        pair = layout(horizontal=True, space=12)
        self.original, self.translation = QPlainTextEdit(), QPlainTextEdit()
        self.original.setReadOnly(True)
        self.translation.setPlaceholderText("Type your translation here…")
        for title, box in (
            ("Original", self.original),
            ("Translation", self.translation),
        ):
            box.setAccessibleName(title)
            side = layout(space=5)
            side.addWidget(label(title, "strong"))
            box.setMinimumHeight(88)
            box.setMaximumHeight(144)
            side.addWidget(box)
            pair.addLayout(side, 1)
        work.addLayout(pair)
        buttons = layout(horizontal=True)
        self.copy = button("Copy original", self.copy_original, "copy", "quiet")
        buttons.addWidget(self.copy)
        self.hint = label("", "muted", True)
        buttons.addWidget(self.hint, 1)
        self.revert = button("Revert", self.revert_edit, style="quiet")
        buttons.addWidget(self.revert)
        self.save = button("Save && next", self.save_next, "check", "main")
        self.save.setToolTip("Save and advance  ·  Ctrl+Enter")
        buttons.addWidget(self.save)
        work.addLayout(buttons)
        body.addLayout(work, 1)
        col.addLayout(body, 1)
        self.timer = QTimer(page)
        self.timer.setSingleShot(True)
        self.timer.setInterval(180)
        self.timer.timeout.connect(self.filter_rows)
        self.search.textChanged.connect(lambda: self.timer.start())
        self.files.currentRowChanged.connect(self.filter_rows)
        self.status.currentIndexChanged.connect(self.filter_rows)
        self.table.selectionModel().currentRowChanged.connect(self.select_row)
        self.translation.textChanged.connect(self.editing)
        self.current = None
        self.refresh()
        self.table.selectRow(0)
        return page

    def refresh(self):
        p = self.project
        self.meter.setValue(p.done)
        self.tally.setText(f"{p.done:,} of {len(p.rows):,} translated")
        self.fill_button.setEnabled(p.done < len(p.rows))

    def editing(self):
        if self.translation.document().isModified():
            self.hint.setText("Save with Ctrl+Enter")
            self.hint.setObjectName("muted")

    def revert_edit(self):
        if self.current is not None:
            self.show_line(self.current)
            self.translation.setFocus()

    def copy_original(self):
        self.translation.selectAll()
        self.translation.insertPlainText(self.original.toPlainText())
        self.translation.setFocus()

    def commit(self):
        if self.current is None or not self.translation.document().isModified():
            return True
        try:
            self.project.edit(self.current, self.translation.toPlainText())
            saved = self.project.rows[self.current].value
            if saved.replace("\r\n", "\n") != self.translation.toPlainText():
                self.translation.setPlainText(saved)
        except Exception as exc:
            notice(self, "Translation needs attention", jobs.describe(exc))
            self.translation.setFocus()
            return False
        self.translation.document().setModified(False)
        self.refresh()
        self.table.viewport().update()
        self.hint.setText("Saved locally")
        return True

    def show_line(self, index):
        self.current = index
        row = self.project.rows[index] if index is not None else None
        for widget in (self.translation, self.copy, self.revert, self.save):
            widget.setEnabled(row is not None)
        self.original.setPlainText(row.unit.text if row else "")
        self.translation.setPlainText(row.value if row else "")
        self.translation.document().setModified(False)
        if row:
            unit = row.unit
            where = [row.places[0][0], unit.kind, unit.speaker, unit.context]
            if len(row.places) > 1:
                where.insert(0, f"{len(row.places)} linked locations")
            self.detail.setText("  ·  ".join(v for v in where if v))
            self.hint.setText(
                issue(row) or ("Saved locally" if row.value else "Ctrl+Enter to save")
            )
        else:
            self.detail.setText("No matching lines. Change the search or filter.")
            self.hint.clear()

    def select_row(self, now, old):
        if self.changing or not now.isValid():
            return
        if not self.commit():
            self.changing = True
            self.table.selectRow(old.row())
            self.changing = False
            return
        self.show_line(self.model.indices[now.row()])
        self.table.scrollTo(now)

    def filter_rows(self, *args, position=0):
        if self.worker or not self.project or not self.commit():
            return
        self.changing = True
        self.model.select(
            self.files.currentItem().data(Qt.UserRole),
            self.status.currentIndex(),
            self.search.text(),
        )
        if self.model.indices:
            i = min(max(position, 0), len(self.model.indices) - 1)
            self.table.selectRow(i)
            self.show_line(self.model.indices[i])
        else:
            self.show_line(None)
        self.changing = False

    def save_next(self):
        last_saved = self.current
        if not self.commit():
            return
        i = self.table.currentIndex().row()
        if self.status.currentIndex() or self.search.text():
            self.filter_rows(position=i)
            if (
                self.table.currentIndex().isValid()
                and self.current == last_saved
                and i + 1 < self.model.rowCount()
            ):
                self.table.selectRow(i + 1)
        elif i + 1 < self.model.rowCount():
            self.table.selectRow(i + 1)
        else:
            self.show_line(self.current)
        self.translation.setFocus()

    def pick_shortcut(self):
        if not self.project and not self.worker:
            self.pick_folder()

    def focus_search(self):
        if self.project and not self.worker:
            self.search.setFocus()
            self.search.selectAll()

    def next_shortcut(self):
        if self.project and not self.worker and self.current is not None:
            self.save_next()

    def save_shortcut(self):
        if self.project and not self.worker:
            self.commit()

    def home(self):
        if self.worker or not self.commit():
            return
        self.timer.stop()
        page = self.pages.currentWidget()
        self.pages.setCurrentIndex(0)
        self.pages.removeWidget(page)
        page.deleteLater()
        self.project.close()
        self.project = None
        self.current = None
        self.activity.hide()

    def pick_folder(self):
        path = QFileDialog.getExistingDirectory(self, "Choose a project folder")
        if path:
            self.open_path(path)

    def pick_archive(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose an archive", "", "Archives (*.zip *.nw *.ZIP *.NW)"
        )
        if path:
            self.open_path(path)

    def dragEnterEvent(self, event):
        urls = event.mimeData().urls()
        if (
            not self.project
            and not self.worker
            and len(urls) == 1
            and urls[0].isLocalFile()
        ):
            event.acceptProposedAction()

    def dropEvent(self, event):
        if self.project or self.worker:
            return
        urls = event.mimeData().urls()
        if len(urls) == 1 and urls[0].isLocalFile():
            self.open_path(urls[0].toLocalFile())
            event.acceptProposedAction()

    def open_path(self, path):
        source, target = language(self.source), language(self.target)
        if not target:
            notice(
                self, "Choose a target language", "Select a language or type its code."
            )
            return
        self.run(
            "Reading files and checking the project…",
            lambda report: editor.Project(path, target, source),
            self.opened,
        )

    def opened(self, project):
        self.project = project
        self.pages.setCurrentIndex(self.pages.addWidget(self.build_editor()))

    def configure(self):
        try:
            dialog = Connection(self, self.connection[0] if self.connection else None)
            if dialog.exec():
                self.connection = dialog.selection
                self.provider.setText("Provider  ·  " + self.connection[0][:24])
                return True
        except Exception as exc:
            notice(self, "Could not open providers", jobs.describe(exc))
        return False

    def fill(self):
        if not self.commit():
            return
        if self.project.done == len(self.project.rows):
            return
        if not self.connection and not self.configure():
            return
        name, cfg = self.connection
        p = self.project
        pending = len(p.rows) - p.done
        budget = (
            f"Token budget for this run: {cfg.token_budget:,}"
            if cfg.token_budget
            else "No token limit for this run."
        )
        if not notice(
            self,
            f"Fill {pending:,} missing translations?",
            f"{name}  ·  {cfg.model or 'Automatic model selection'}\n{destination(cfg)}\n\n"
            "Lines, nearby text, speaker examples and glossary terms will be sent to this provider. "
            f"Saved translations stay in place. {budget}",
            "Start translation",
        ):
            return
        stop = threading.Event()
        self.run(
            "Connecting to the selected provider…",
            lambda progress: p.fill(replace(cfg), stop=stop, report=progress),
            self.filled,
            stop,
        )

    def filled(self, result):
        p = self.project
        left = len(p.rows) - p.done
        cost = result.get("cost_usd")
        extra = f" · Estimated cost ${cost:.4f}" if cost is not None else ""
        self.message.setText(
            f"{result['requests']:,} requests{extra}  ·  "
            + (
                f"{left:,} still missing. Filter by Missing to review or retry."
                if left
                else "All lines filled. Review your translation before exporting."
            )
        )
        self.activity.show()

    def export(self):
        if not self.commit():
            return
        p = self.project
        left = len(p.rows) - p.done
        if left and not notice(
            self,
            f"Keep {left:,} untranslated lines?",
            "The new copy will use original text for missing lines. Your draft will remain editable.",
            "Keep originals",
        ):
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Name a new output folder",
            str(p.path.with_name(f"{p.path.stem}-{p.target}")),
            "",
            options=QFileDialog.DontConfirmOverwrite,
        )
        if path:
            self.run(
                "Checking the source and preparing a copy…",
                lambda progress: p.export(
                    path, keep_source=bool(left), report=progress
                ),
                self.exported,
            )

    def exported(self, result):
        fonts = result["fonts"]
        concerns = sum(f["missing"] != 0 for f in fonts["checked"])
        warning = f"\n{concerns} fonts need review." if concerns else ""
        if notice(
            self,
            "Copy saved and checked",
            f"{result['output']}\n\n{result['remaining']:,} lines kept their original text."
            f"{warning}\nFiles passed readback. Check fonts, layout and behavior in a separate play test.",
            "Show folder",
        ):
            QDesktopServices.openUrl(QUrl.fromLocalFile(result["output"]))

    def run(self, caption, action, callback, stop=None):
        if self.worker:
            return
        self.stop = stop
        self.callback = callback
        self.pages.setEnabled(False)
        self.provider.setEnabled(False)
        self.message.setText(caption)
        self.cancel.setVisible(stop is not None)
        self.cancel.setEnabled(True)
        self.activity.show()
        self.worker = Worker(self, action)
        self.worker.progress.connect(self.progress)
        self.worker.finished.connect(self.finished)
        self.worker.start()

    def progress(self, stage, done, requests):
        if self.stop and self.stop.is_set():
            return
        if stage in ("inject", "verify"):
            self.message.setText(
                "Writing a new copy…"
                if stage == "inject"
                else "Verifying output files…"
            )
        elif self.project:
            self.meter.setValue(done)
            self.tally.setText(f"{done:,} of {len(self.project.rows):,} translated")
            self.message.setText(f"Translating {stage}  ·  {requests:,} requests")
            self.table.viewport().update()

    def request_stop(self):
        if self.stop:
            self.stop.set()
            self.cancel.setEnabled(False)
            self.message.setText("Stopping after any requests in progress…")

    def finished(self):
        worker, self.worker = self.worker, None
        worker.deleteLater()
        self.pages.setEnabled(True)
        self.provider.setEnabled(True)
        self.cancel.hide()
        self.activity.hide()
        if self.stop:
            self.refresh()
            self.filter_rows(position=self.table.currentIndex().row())
        self.stop = None
        if worker.error:
            notice(self, "Operation stopped", worker.error)
        else:
            self.callback(worker.result)

    def notes(self):
        p = self.project
        details = QPlainTextEdit()
        details.setReadOnly(True)
        details.setPlainText(
            f"{p.info['files']:,} recognized files  ·  {p.info['units']:,} text locations\n"
            "Linked references share a translation. Only recognized text is editable.\n\n"
            + ("\n".join(p.info["warnings"]) or "No scan warnings.")
        )
        from PySide6.QtWidgets import QDialog

        dialog = QDialog(self)
        dialog.setWindowTitle("Scan notes")
        dialog.resize(540, 340)
        col = layout(dialog, margin=16)
        col.addWidget(details)
        col.addWidget(button("Close", dialog.accept))
        dialog.exec()

    def help(self):
        notice(
            self,
            "Using RPGTranslate",
            "1. Choose a target language, then open a folder, ZIP or plain .nw archive. "
            "Open the same unchanged input and languages to resume.\n\n"
            "2. Edit the translation and press Ctrl+Enter to save and advance. "
            "Ctrl+S saves in place. Copy original helps preserve control codes. "
            "Clear the translation and save to mark it missing. Ctrl+F searches.\n\n"
            "3. Optional: choose a trusted provider and use Fill missing. "
            "Review the destination before sending any text.\n\n"
            "4. Export copy writes to a new folder. Check Scan notes and test the copy. "
            "Drafts and configuration are stored locally and are not encrypted.",
        )

    def closeEvent(self, event):
        if self.worker:
            event.ignore()
            self.request_stop()
            return
        if self.project:
            if not self.commit() and not notice(
                self,
                "Discard this unsaved edit?",
                "Previously saved lines will remain in the draft.",
                "Discard edit",
            ):
                event.ignore()
                return
            self.project.close()
        event.accept()
