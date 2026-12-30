"""Native desktop workflow. Files and provider replies are always plain text."""

from pathlib import Path
from PySide6.QtCore import QProcess, QSettings
from .play import command
import sqlite3
import sys
import time
from bisect import bisect_left, bisect_right
from dataclasses import replace

from PySide6.QtCore import QSignalBlocker, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QShortcut, QPalette, QColor
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QMainWindow,
    QPlainTextEdit,
    QProgressBar,
    QStackedWidget,
    QWidget,
)

from .. import editor, jobs, text, provider, prompt_profiles
from .connection import Connection, destination
from .design import STYLES, Worker, button, icon, label, layout, logo, notice
from .table import issue
from .commands import Commands
from .activity import ServerWatch
from . import background
from .workspace import Workspace, elastic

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
    palette = app.palette()
    for role, color in (
        (QPalette.Window, "#202228"),
        (QPalette.Base, "#191b21"),
        (QPalette.Text, "#e1e4eb"),
        (QPalette.WindowText, "#e1e4eb"),
        (QPalette.Button, "#333741"),
        (QPalette.ButtonText, "#e1e4eb"),
        (QPalette.PlaceholderText, "#909aae"),
        (QPalette.Highlight, "#395ba2"),
        (QPalette.HighlightedText, "#ffffff"),
    ):
        palette.setColor(role, QColor(color))
    app.setPalette(palette)
    app.setStyleSheet(STYLES)
    app.setWindowIcon(logo())
    return app


class Window(Workspace, Commands, QMainWindow):
    closed = Signal()

    def __init__(self):
        super().__init__()
        from importlib.metadata import PackageNotFoundError, version

        try:
            self.version = version("rpgtranslate")
        except PackageNotFoundError:
            self.version = "development"
        self.setWindowTitle("RPGTranslate  " + self.version)
        self.resize(1260, 840)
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
        self.overrides = {}
        self.stats = {}
        self.monitor = None
        self.watch = ServerWatch(self)
        self.close_when_stopped = False
        self.background = False
        self.recovering = False
        self.recovery_queue = []
        self.analysis_only = False
        self.last_edit = []
        self.install_commands()
        self.pages = QStackedWidget()
        self.pages.addWidget(self.welcome())
        col.addWidget(self.pages, 1)
        self.activity = QFrame()
        self.activity.setObjectName("activity")
        foot = layout(self.activity, True, (12, 5, 12, 5), 7)
        self.run_bar = QProgressBar()
        self.run_bar.setTextVisible(False)
        self.run_bar.setAccessibleName("Current translation run progress")
        self.run_bar.setFixedSize(96, 7)
        foot.addWidget(self.run_bar)
        self.message = elastic("", "strong")
        foot.addWidget(self.message, 1)
        self.details = button("Details", self.run_details, style="quiet")
        self.pause = button("Pause", self.toggle_pause, "pause")
        self.cancel = button("Stop", self.request_stop, "stop", "stop")
        self.dismiss = button("Dismiss", self.activity.hide, style="quiet")
        for b in (self.details, self.pause, self.cancel, self.dismiss):
            foot.addWidget(b)
        self.activity.hide()
        col.addWidget(self.activity)
        self.clock = QTimer(self)
        self.clock.setInterval(180)
        self.clock.timeout.connect(self.tick)
        QShortcut("Ctrl+Return", self, self.next_shortcut)
        QShortcut("Ctrl+Enter", self, self.next_shortcut)

    def refresh(self):
        p = self.project
        self.files.recount()
        self.known = [bool(r.value) for r in p.rows]
        self.review = {i for i, r in enumerate(p.rows) if issue(r)}
        p.take_changes()
        self.update_totals()

    def update_totals(self):
        p = self.project
        total = len(p.rows)
        self.meter.setValue(p.done)
        self.percent.setText(f"{100 * p.done // total}%")
        self.tally.setText(f"{p.done:,} of {total:,} translated")
        for i, count in enumerate((total, total - p.done, p.done, len(self.review))):
            b = self.status_buttons[i]
            b.setText(f"  {b.accessibleName()}    {count:,}")
            b.setChecked(i == self.status.currentIndex())
        self.sync_commands()

    def track_change(self, i):
        row = self.project.rows[i]
        self.files.edited(row, bool(row.value) - self.known[i])
        self.known[i] = bool(row.value)
        if issue(row):
            self.review.add(i)
        else:
            self.review.discard(i)

    def sync_changes(self):
        changes = self.project.take_changes()
        if not changes:
            return
        for i in changes:
            self.track_change(i)
        self.update_totals()
        if self.translation.document().isModified():
            # A pending local edit must stay visible, even in a Missing filter.
            changes.discard(self.current)
        pos = max(0, self.table.currentIndex().row())
        self.changing = True
        try:
            self.model.sync(changes)
            if self.current is None or self.current in changes:
                ids = self.model.indices
                index = (
                    bisect_left(ids, self.current) if self.current is not None else -1
                )
                if index < 0 or index >= len(ids) or ids[index] != self.current:
                    if ids:
                        index = min(pos, len(ids) - 1)
                        self.table.selectRow(index)
                    else:
                        self.show_line(None)
                if ids:
                    self.show_line(ids[index])
        finally:
            self.changing = False
        self.update_results()

    def editing(self):
        if self.current is not None:
            unit = self.project.rows[self.current].unit
            width = max(
                (
                    text.width(text.visible(s))
                    for s in self.translation.toPlainText().splitlines()
                ),
                default=0,
            )
            limit = unit.limit or 52
            self.width.setText(
                f"{width} / {limit} cells" + ("   Over width" if width > limit else "")
            )
        else:
            self.width.clear()
        if self.translation.document().isModified():
            self.hint.setText("Unsaved  ·  Ctrl+S")
            self.hint.setToolTip("")

    def revert_edit(self):
        if self.current is not None:
            self.show_line(self.current)
            if self.left_filter():
                self.filter_rows(position=self.table.currentIndex().row())
            self.translation.setFocus()

    def copy_original(self):
        self.translation.selectAll()
        self.translation.insertPlainText(self.original.toPlainText())
        self.translation.setFocus()

    def commit(self):
        if self.current is None or not self.translation.document().isModified():
            return True
        try:
            p = self.project
            with p.lock:
                row = p.rows[self.current]
                previous = row.value
                p.edit(self.current, self.translation.toPlainText())
                saved = row.value
                p.changed.discard(self.current)
                self.last_edit = [(row, previous, row.revision)]
            if saved.replace("\r\n", "\n") != self.translation.toPlainText():
                self.translation.setPlainText(saved)
        except Exception as exc:
            # Cancel a pending search before the modal dialog spins its event loop.
            self.timer.stop()
            self.set_filters(self.applied)
            notice(self, "Translation needs attention", jobs.describe(exc))
            self.translation.setFocus()
            return False
        self.translation.document().setModified(False)
        self.track_change(self.current)
        self.update_totals()
        self.table.viewport().update()
        self.hint.setText("Saved locally")
        return True

    def show_line(self, index):
        self.current = index
        row = self.project.rows[index] if index is not None else None
        for widget in (
            self.translation,
            self.copy,
            self.revert,
            self.save,
            self.line_options,
            self.locations,
        ):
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
        self.detail.setToolTip(self.detail.text())
        self.hint.setToolTip(self.hint.text())
        self.update_selection()
        self.sync_commands()

    def select_row(self, now, old):
        if self.changing or not now.isValid():
            return
        if not self.commit():
            self.changing = True
            self.table.selectRow(old.row())
            self.changing = False
            self.sync_highlight()
            return
        if self.left_filter():
            # Retain the clicked row when the old edit drops out of the results.
            self.filter_rows(position=now.row() - int(old.row() < now.row()))
            self.sync_highlight()
            return
        self.show_line(self.model.indices[now.row()])
        self.table.scrollTo(now)

    def sync_highlight(self):
        # Qt finishes its mouse selection *after* currentRowChanged. Reapply the
        # current index once that event ends, since its row number may have moved.
        table = self.table
        QTimer.singleShot(0, table, lambda: table.selectRow(table.currentIndex().row()))

    def left_filter(self):
        return self.current is not None and not self.model.matches(
            self.project.rows[self.current]
        )

    def set_filters(self, state):
        file, status, scope, query = state
        with (
            QSignalBlocker(self.files),
            QSignalBlocker(self.status),
            QSignalBlocker(self.scope),
            QSignalBlocker(self.search),
        ):
            self.files.setCurrentRow(file)
            self.status.setCurrentIndex(status)
            self.scope.setCurrentIndex(scope)
            self.search.setText(query)

    def clear_filters(self):
        self.find_file.clear()
        self.set_filters((0, 0, 0, ""))
        self.filter_rows()

    def update_results(self):
        count = self.model.rowCount()
        self.results.setText(f"{count:,} line" if count == 1 else f"{count:,} lines")
        self.reset_filters.setEnabled(any(self.applied) or bool(self.find_file.text()))
        self.next_missing.setEnabled(bool(count))
        self.update_totals()

    def filter_rows(self, *args, position=0):
        if (self.worker and not self.stop) or not self.project:
            return False
        self.timer.stop()
        if not self.commit():
            return False
        self.applied = (
            self.files.currentRow(),
            self.status.currentIndex(),
            self.scope.currentIndex(),
            self.search.text(),
        )
        self.changing = True
        self.model.select(
            self.files.currentItem().data(Qt.UserRole),
            self.status.currentIndex(),
            self.search.text(),
            self.scope.currentData(),
        )
        if self.model.indices:
            i = min(max(position, 0), len(self.model.indices) - 1)
            self.table.selectRow(i)
            self.show_line(self.model.indices[i])
        else:
            self.show_line(None)
        self.changing = False
        self.update_results()
        return True

    def jump_missing(self, *, reverse=False):
        if (self.worker and not self.stop) or not self.project:
            return
        start = self.current
        if self.timer.isActive():
            if not self.filter_rows():
                return
        elif not self.commit():
            return
        elif self.left_filter():
            self.filter_rows(position=self.table.currentIndex().row())
        indices = self.model.indices
        first = bisect_right(indices, start) if start is not None else 0
        if reverse:
            first = bisect_left(indices, start) - 1 if start is not None else -1
        for step in range(len(indices)):
            i = (first - step if reverse else first + step) % len(indices)
            if not self.project.rows[indices[i]].value:
                self.table.selectRow(i)
                self.translation.setFocus()
                if indices[i] == start:
                    self.hint.setText("Only missing line in these results")
                return
        self.hint.setText("No missing lines in these results")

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

    def focus_search(self):
        if self.project and (not self.worker or self.stop):
            self.search.setFocus()
            self.search.selectAll()

    def next_shortcut(self):
        if self.project and (not self.worker or self.stop) and self.current is not None:
            self.save_next()

    def save_shortcut(self):
        if (
            self.project
            and (not self.worker or self.stop)
            and self.commit()
            and self.left_filter()
        ):
            self.filter_rows(position=self.table.currentIndex().row())

    def home(self):
        if self.worker or not self.commit():
            return
        self.timer.stop()
        self.watch.reset()
        if self.monitor:
            self.monitor.hide()
        for action in self.view.menu().actions():
            self.menus["View"].removeAction(action)
        page = self.pages.currentWidget()
        self.pages.setCurrentIndex(0)
        self.pages.removeWidget(page)
        page.deleteLater()
        self.project.close()
        self.project = None
        self.current = None
        self.activity.hide()
        self.stats = {}
        self.last_edit = []
        self.replaced = None
        self.setWindowTitle("RPGTranslate  " + self.version)
        self.sync_commands()
        if self.recovery_queue:
            QTimer.singleShot(0, self.recover_next)

    def show_editor(self):
        self.background = False
        if self.isMinimized():
            self.showNormal()
        else:
            self.show()
        self.raise_()
        self.activateWindow()

    def recover_pending(self):
        """Only the explicit login entry requests recovery. Opening a game stays offline."""
        from .. import recovery

        if self.recovering or self.recovery_queue:
            return
        self.recovery_queue = list(recovery.pending())
        if self.worker or self.project:
            # A manual open may have won the race with the login entry. It
            # owns the draft lock but not the interrupted run. Only drop work
            # the translation worker is already handling.
            if self.project and self.stop and not self.analysis_only:
                self.recovery_queue = [
                    item
                    for item in self.recovery_queue
                    if item != self.project.folder / "edits.sqlite"
                ]
            if self.recovery_queue:
                message = "Use File → Close project to resume the waiting translation."
                background.notify("RPGTranslate", message)
                if self.project and not self.worker:
                    self.hint.setText(message)
                    self.hint.setToolTip(message)
            return
        self.recover_next()

    def recover_next(self):
        from .. import recovery

        if self.project or self.worker:
            return
        if not self.recovery_queue:
            if self.background:
                self.close()
            return
        descriptor = self.recovery_queue.pop(0)
        self.recovering = True
        self.run(
            "Checking the saved translation…",
            lambda report: recovery.open_run(descriptor),
            self.resume_run,
        )

    def resume_run(self, result):
        project, name, cfg, selection, style, run_id = result
        self.recovering = False
        if self.close_when_stopped:
            try:
                self.persist_control("stopped", project)
            finally:
                project.close()
            return
        self.opened(project)
        self.connection = name, cfg
        self.provider.setToolTip("Provider settings  ·  " + name)
        self.begin_run(
            name,
            cfg,
            selection,
            "recovered translation",
            len(selection),
            style=style,
            resume_id=run_id,
        )

    def quit_editor(self):
        """File → Quit is an explicit stop. The window close button can hide."""
        if self.worker:
            if self.project and not self.commit():
                return
            self.close_when_stopped = True
            self.recovery_queue.clear()
            if self.stop:
                self.request_stop()
            return
        self.close()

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
        self.setWindowTitle(f"{project.path.name} — RPGTranslate  {self.version}")
        entry = [str(project.path), project.source, project.target]
        self.remember([entry] + [item for item in self.history if item != entry])
        self.menus["View"].addActions(self.view.menu().actions())
        self.sync_commands()

    def configure(self):
        try:
            dialog = Connection(self, self.connection[0] if self.connection else None)
            if dialog.exec():
                self.watch.reset()
                self.connection = dialog.selection
                self.provider.setToolTip("Provider settings  ·  " + self.connection[0])
                self.sync_commands()
                return True
        except Exception as exc:
            notice(self, "Could not open providers", jobs.describe(exc))
        return False

    def fill(self):
        self.start_translation("project", range(len(self.project.rows)))

    def translate_line(self):
        if self.current is not None:
            self.start_translation(
                f"line {self.current + 1:,}", [self.current], single=True
            )

    def translate_selected(self):
        self.start_translation("selection", self.selected_rows())

    def translate_results(self):
        if self.timer.isActive() and not self.filter_rows():
            return
        self.start_translation("filtered results", self.model.indices)

    def start_translation(self, scope, indices, single=False, *, analysis_only=False):
        if self.worker or not self.commit():
            return
        p = self.project
        selection = {
            p.rows[i].key: p.rows[i].revision
            for i in indices
            if single or not p.rows[i].value
        }
        if not selection and not analysis_only:
            notice(
                self,
                "No missing translations",
                f"There are no missing lines in this {scope}.",
            )
            return
        if not self.connection and not self.configure():
            return
        name, base = self.connection
        cfg = replace(base, **self.overrides)
        if single or cfg.token_budget:
            cfg.concurrency = 1
        overwrite = single and bool(p.rows[self.current].value)
        budget = (
            f"Budget of {cfg.token_budget:,} tokens."
            if cfg.token_budget
            else "No token budget set."
        )
        count = len(selection)
        overlap = None
        parallel_note = (
            f"Automatic, up to {cfg.concurrency} parallel"
            if cfg.adaptive
            else f"{cfg.concurrency} parallel"
        )
        if (
            scope == "project"
            and count > 1
            and cfg.strata_profile
            and cfg.concurrency == 1
            and not cfg.adaptive
            and not cfg.token_budget
            and "concurrency" not in self.overrides
        ):
            # Only the validated local Strata connection can opt in. Keep the
            # shared profile untouched and use the existing bounded worker pool.
            preference = f"parallelFill/{name}"
            overlap = QCheckBox("Allow two parallel requests to Strata")

            def set_parallel(enabled):
                cfg.concurrency = 2 if enabled else 1

            overlap.toggled.connect(set_parallel)
            overlap.setChecked(self.settings.value(preference, True, type=bool))
            parallel_note = "1 request at a time if unchecked"
        heading = (
            ("Replace translation for " if overwrite else "Translate ") + scope + "?"
            if single
            else f"Fill {count:,} missing lines in {scope}?"
        )
        note = (
            "Only this line and its linked references will change."
            if single
            else "Saved lines are skipped."
            + (" Includes hidden rows." if scope == "project" else "")
        )
        if analysis_only:
            disclosure = (
                f"Character analysis sends all {p.dialogue_count:,} dialogue lines to this provider "
                "and uses additional tokens. It fills empty profile fields only."
            )
            count = p.dialogue_count
            if not notice(
                self,
                "Analyze character profiles?",
                f"{name}  ·  {cfg.model or 'Automatic model selection'}\n{destination(cfg)}\n\n"
                f"{disclosure} No translations will change. {budget}",
                "Analyze now",
            ):
                return
        elif not notice(
            self,
            heading,
            f"{name}  ·  {cfg.model or 'Automatic model selection'}\n{destination(cfg)}\n\n"
            f"{note} The provider receives the source, nearby text, speaker examples and relevant terms.\n\n"
            f"Up to {min(cfg.batch, count)} lines per request  ·  {parallel_note}  ·  {budget}\n\n"
            "Closing the window keeps translation running. Unfinished jobs may resume at login. "
            "Use Stop or File → Quit to end this run.",
            "Replace translation" if overwrite else "Start translation",
            checkbox=overlap,
        ):
            return
        if overlap is not None:
            self.settings.setValue(preference, cfg.concurrency == 2)
        self.begin_run(name, cfg, selection, scope, count, overwrite, analysis_only)

    def begin_run(
        self,
        name,
        cfg,
        selection,
        scope,
        count,
        overwrite=False,
        analysis_only=False,
        *,
        style=None,
        resume_id=None,
    ):
        p = self.project
        self.analysis_only = analysis_only
        self.speed_mode = "Automatic" if cfg.adaptive else "Manual"
        self.speed_cap = cfg.concurrency
        stop = provider.RunControl()

        self.watch.start(cfg)
        self.run_control = stop
        self.run_total = count
        self.run_scope = scope
        self.started = time.monotonic()
        self.pause_start = None
        self.paused_time = 0
        self.run_bar.setRange(0, count)
        self.run_bar.setValue(0)
        self.stats = dict(
            stage="provider",
            requests=0,
            saved=0,
            errors=0,
            retries=0,
            concurrency=1 if cfg.adaptive else cfg.concurrency,
            eta=None,
            tokens=0,
            estimated=False,
            degraded=False,
            model=cfg.model,
        )
        self.last_edit = []
        self.replaced = (
            (
                p.rows[self.current],
                p.rows[self.current].value,
                p.rows[self.current].revision + 1,
            )
            if overwrite
            else None
        )
        self.run(
            "Connecting to the selected provider…",
            lambda progress: p.fill(
                cfg,
                style=prompt_profiles.selected_prompt(p.id) if style is None else style,
                stop=stop,
                selection=selection,
                snapshots=self.receive_stats,
                analysis_only=analysis_only,
                # Temporary connections have no durable identity for a later login.
                profile_name=name
                if (not analysis_only and (resume_id or name in provider.profiles()))
                else None,
                resume_id=resume_id,
            ),
            self.profiles_ready if analysis_only else self.filled,
            stop,
        )

    def receive_stats(self, stats):
        # Called by workers. Publish an immutable snapshot, never touch a widget.
        self.stats = stats

    def toggle_pause(self):
        if not self.stop or self.stop.is_set():
            return
        if self.stop.ready.is_set():
            if not self.persist_control("paused"):
                return
            self.stop.ready.clear()
            self.pause_start = time.monotonic()
            self.pause.setText("Resume")
            self.pause.setIcon(icon("play"))
            self.actions["pause"].setText("Resume")
        else:
            if not self.persist_control("running"):
                return
            self.paused_time += time.monotonic() - self.pause_start
            self.pause_start = None
            self.stop.ready.set()
            self.pause.setText("Pause")
            self.pause.setIcon(icon("pause"))
            self.actions["pause"].setText("Pause after active requests")
        self.tick()

    @staticmethod
    def duration(seconds):
        minutes, seconds = divmod(int(seconds), 60)
        if minutes >= 60:
            return f"{minutes // 60}:{minutes % 60:02d}:{seconds:02d}"
        return f"{minutes:d}:{seconds:02d}"

    def wait_label(self):
        until = self.stats.get("reset_at")
        if not until:
            return ""
        remaining = max(0, until - time.time())
        if not remaining:
            return "Checking provider availability"
        return "Provider limit · resumes in " + self.duration(remaining + 0.999)

    def tick(self):
        if self.stop is None:
            return
        self.sync_changes()
        stats = self.stats
        self.elapsed = max(
            0.001,
            (self.pause_start or time.monotonic()) - self.started - self.paused_time,
        )
        n = stats["saved"]
        self.run_bar.setValue(min(self.run_total, n + stats["errors"]))
        self.rate = n * 60 / self.elapsed
        if self.monitor and self.monitor.isVisible():
            self.update_monitor()
        stage = {
            "provider": "Connecting",
            "glossary": "Glossary",
            "dialogue": "Dialogue",
        }.get(stats["stage"], "Translating")
        if self.stop.is_set():
            stage = "Stopping…"
        elif self.pause_start:
            stage = "Paused · active requests finish"
        elif self.wait_label():
            stage = self.wait_label()
        eta = stats["eta"]
        eta_text = (
            "  ·  ETA " + self.duration(eta)
            if eta and not self.pause_start and not stats.get("reset_at")
            else ""
        )
        self.message.setText(
            f"{stage}   {n:,}/{self.run_total:,} saved   ·   {self.rate:.1f} lines/min"
            f"   ·   {self.speed_mode} {stats['concurrency']}/{self.speed_cap}{eta_text}   ·   {stats['requests']:,} requests"
        )
        if stats["stage"] == "characters":
            done = stats["analyzed"]
            total = self.project.dialogue_count
            self.run_bar.setValue(int(self.run_total * done / max(1, total)))
            status = (
                stage
                if self.stop.is_set() or self.pause_start
                else "Analyzing characters"
            )
            self.message.setText(
                f"{status}   ·   {done:,}/{total:,} dialogue lines   ·   {stats['requests']:,} requests"
            )
        self.message.setToolTip(self.message.text())
        self.sync_commands()

    def run_details(self):
        if not self.stats:
            return
        if not self.monitor:
            from PySide6.QtWidgets import QDialog

            self.monitor = QDialog(self)
            self.monitor.setWindowTitle("Translation activity")
            self.monitor.resize(610, 530)
            col = layout(self.monitor, margin=18)
            self.monitor_label = label("", "strong", True)
            self.monitor_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            col.addWidget(self.monitor_label, 1)
            col.addWidget(button("Close", self.monitor.hide))
        self.update_monitor()
        self.monitor.show()
        self.monitor.raise_()

    def update_monitor(self):
        s = self.stats
        if s.get("provider_error"):
            self.monitor_label.setText(s["provider_error"])
            return
        active, history = self.run_control.telemetry()
        speeds = [speed for elapsed, speed in history if speed is not None]
        times = [elapsed for elapsed, speed in history]
        lines = [
            f"Scope     {self.run_scope}  /  {self.run_total:,} lines",
            f"Model     {s['model'] or 'Discovering…'}",
            f"Saved     {s['saved']:,}    ·    Unresolved     {s['errors']:,}",
            f"Requests     {s['requests']:,}    ·    Retry rounds     {s['retries']:,}",
            f"Open connections     {active}   ·   Parallel limit     {s['concurrency']}",
            f"Active time     {self.duration(self.elapsed)}    ·    {self.rate:.1f} saved lines/min",
            f"Output tokens     {s['tokens']:,}"
            + ("  (estimated)" if s["estimated"] else ""),
            "",
            f"Last {len(times)} replies   ·   Round trip {min(times):.2f}–{max(times):.2f} s"
            if times
            else "Waiting for response timing",
            f"Provider decode   ·   {speeds[-1]:.1f} tokens/s   ·   Range {min(speeds):.1f}–{max(speeds):.1f}"
            if speeds
            else "Provider decode speed unavailable",
            "",
            "Throughput slowed. ETA withheld."
            if s["degraded"]
            else "ETA appears when enough dialogue samples are available.",
            "Saved lines/min includes provider latency, retries, validation and writes.",
        ]
        sizes, gaps = self.run_control.batch_stats()
        if sizes:
            lines.insert(
                4,
                f"Lines per request     {sum(sizes) / len(sizes):.1f} avg   ·   {sizes[-1]} last   ·   Last {len(sizes)} requests",
            )
            gap = f"{1000 * max(gaps):,.0f} ms longest" if gaps else "None recorded"
            lines.insert(5, f"Gaps between requests (incl. pauses)     {gap}")
        if self.watch.summary:
            lines.extend(
                ["", self.watch.summary, "Shared activity may include other clients."]
            )
        lines.insert(
            2,
            f"Speed     {self.speed_mode}   ·   Maximum parallel requests     {self.speed_cap}",
        )
        if self.wait_label():
            lines.insert(3, self.wait_label())
        elif s.get("speed_reason"):
            lines.insert(3, "Pace     " + s["speed_reason"])
        if s.get("saved_per_minute") is not None:
            lines.append(f"Recent pace     {s['saved_per_minute']:.1f} saved lines/min")
        if timings := s.get("timings"):
            lines.extend(
                [
                    "",
                    "Total request times (parallel requests may overlap)",
                    "   ·   ".join(
                        f"{title} {timings.get(key, 0):.1f}s"
                        for key, title in (
                            ("preparation", "Prepare"),
                            ("provider", "Provider"),
                            ("validation", "Check"),
                            ("save", "Save"),
                        )
                    ),
                ]
            )
        self.monitor_label.setText("\n".join(lines))

    def profiles_ready(self, result):
        self.message.setText(
            f"Analysis finished   ·   {result['profiles']:,} character profiles   ·   {result['requests']:,} requests"
        )
        if not self.close_when_stopped:
            self.actions["cast"].trigger()

    def filled(self, result):
        cost = result.get("cost_usd")
        extra = f"  ·  About ${cost:.4f}" if cost is not None else ""
        left = len(self.project.rows) - self.project.done
        unresolved = self.stats["errors"]
        outcome = (
            f"{unresolved:,} unresolved · See Review" if unresolved else "Finished"
        )
        self.message.setText(
            f"{outcome}   ·   {self.stats['saved']:,} saved   ·   {left:,} missing in project   ·   {result['requests']:,} requests{extra}"
        )
        if (
            self.replaced
            and self.replaced[0].revision == self.replaced[2]
            and not self.last_edit
        ):
            self.last_edit = [self.replaced]

    def export_csv(self):
        if not self.commit():
            return
        p = self.project
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export review CSV",
            str(p.path.with_name(f"{p.path.stem}-{p.target}.csv")),
            "CSV files (*.csv)",
        )
        if path:
            try:
                p.export_csv(path)
            except Exception as exc:
                notice(self, "CSV export failed", jobs.describe(exc))
                return
            self.hint.setText(f"Exported {len(p.by_location):,} occurrences to {path}")

    def reset_translations(self):
        p = self.project
        if not notice(
            self,
            f"Reset all translations for {p.path.name} ({p.target})?",
            f"This clears {p.done:,} saved translations, translation errors and unsaved typing "
            "across all filters. Originals and review marks stay intact. This cannot be undone.",
            "Reset all translations",
        ):
            return
        try:
            p.reset_translations()
        except Exception as exc:
            notice(self, "Reset failed", jobs.describe(exc))
            return
        self.last_edit = None
        self.show_line(self.current)
        self.update_after_edit()
        self.hint.setText("All translations reset")

    def play_copy(self):
        if not self.commit() or self.worker:
            return
        p = self.project
        key = "play/" + p.folder.name
        default = p.path.with_name(f"{p.path.stem}-{p.target}")
        path = Path(QSettings("RPGTranslate", "Desktop").value(key, str(default)))
        if path.exists():
            self.run("Checking translated copy…", lambda progress: p.verify(path),
                     self.launch_copy)
        else:
            self.export(play=True)

    def launch_copy(self, result):
        if result["patch"] == "mismatch":
            if notice(self, "Copy differs from this draft",
                      "Edits or saves may have changed the copy. Choose a new folder to keep the old copy intact.",
                      "Export new copy"):
                self.export(play=True)
            return
        if result["patch"] not in ("verified", "partial"):
            self.exported(result)
            return
        folder = Path(result["output"])
        try:
            args = command(folder)
            runner = "Wine" if len(args) > 1 else "Linux"
            if not notice(self, "Run this game?",
                          f"{args[-1]}\n\n{runner} will run this program with your user permissions. Only play games you trust.\n"
                          f"{result['remaining']:,} untranslated lines.",
                          "Launch game"):
                return
            started, _ = QProcess.startDetached(args[0], args[1:], str(folder))
            if not started:
                raise OSError("Could not start the game launcher.")
            self.hint.setText(f"Launch requested via {runner} · {folder}")
        except OSError as exc:
            notice(self, "Cannot launch game", f"{exc}\n{folder}")

    def export(self, *, play=False):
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
                self.play_exported if play else self.exported,
            )

    def play_exported(self, result):
        if result["patch"] in ("verified", "partial"):
            QSettings("RPGTranslate", "Desktop").setValue("play/" + self.project.folder.name, result["output"])
        self.launch_copy(result)

    def verify_copy(self):
        if not self.commit():
            return
        p = self.project
        path = QFileDialog.getExistingDirectory(
            self, "Select the exported copy to check", str(p.path.parent)
        )
        if path:
            self.run(
                "Comparing the copy with your saved draft…",
                lambda progress: p.verify(path),
                self.exported,
            )

    def exported(self, result):
        status = result["patch"]
        title = {
            "verified": "Patch verified",
            "partial": "Partial patch verified",
            "unchanged": "No text changes detected",
            "mismatch": "Copy does not match this draft",
        }[status]
        lines = [result["output"], ""]
        if status == "mismatch":
            differences = result["differences"]
            lines.append(
                f"{len(differences):,} file or folder differences. Check for edits, added saves or missing files."
            )
            lines.extend(name[:100] for name in differences[:4])
            lines.append(
                "Select the correct copy or export the current draft to a new folder."
            )
        elif status == "unchanged":
            lines.append(
                "The files match the original game data. Save a translation that changes the text, then export a new copy."
            )
        else:
            changed = result["changed"]
            lines.append(
                f"{changed:,} of {len(self.project.rows):,} editable lines changed. All files match this draft."
            )
            if result["remaining"]:
                lines.append(
                    f"{result['remaining']:,} missing translations kept the original wording."
                )
            same = len(self.project.rows) - changed - result["remaining"]
            if same:
                lines.append(f"{same:,} saved lines are identical to the original.")
            warnings = len(self.project.info["warnings"])
            if warnings:
                lines.append(
                    f"Review {warnings:,} scan notes for content outside the check."
                )
            concerns = sum(
                f["missing"] != 0 for f in result.get("fonts", {}).get("checked", [])
            )
            if concerns:
                lines.append(f"{concerns} fonts need review.")
            lines.append("Check fonts, layout and gameplay separately.")
        if notice(self, title, "\n".join(lines), "Show folder"):
            QDesktopServices.openUrl(QUrl.fromLocalFile(result["output"]))

    def run(self, caption, action, callback, stop=None):
        if self.worker:
            return
        self.stop = stop
        self.callback = callback
        self.pages.setEnabled(stop is not None)
        self.message.setText(caption)
        self.dismiss.hide()
        for widget in (self.cancel, self.pause, self.details, self.run_bar):
            widget.setVisible(stop is not None)
        self.pause.setEnabled(True)
        self.pause.setText("Pause")
        self.pause.setIcon(icon("pause"))
        self.actions["pause"].setText("Pause after active requests")
        self.cancel.setEnabled(True)
        self.activity.show()
        self.worker = Worker(self, action)
        self.worker.progress.connect(self.progress)
        self.worker.finished.connect(self.finished)
        if stop:
            self.tick()
            self.clock.start()
        self.sync_commands()
        self.worker.start()

    def progress(self, stage, done, requests):
        if stage in ("inject", "verify"):
            self.message.setText(
                "Writing a new copy…"
                if stage == "inject"
                else "Verifying output files…"
            )

    def persist_control(self, status, project=None):
        if project is None:
            if self.analysis_only or not self.project:
                return True
            project = self.project
        from .. import recovery

        try:
            recovery.control(project, status)
            return True
        except (sqlite3.Error, OSError):
            if status == "stopped":
                background.notify(
                    "RPGTranslate",
                    "Stopping locally. Could not save the stop request for the next login.",
                )
            else:
                notice(
                    self,
                    "Could not save the change",
                    "The run is unchanged. Check draft storage and try again.",
                )
            return False

    def request_stop(self):
        if self.stop:
            try:
                self.persist_control("stopped")
            finally:
                self.stop.set()
            self.cancel.setEnabled(False)
            self.pause.setEnabled(False)
            self.tick()

    def finished(self):
        worker = self.worker
        if self.stop:
            self.clock.stop()
            self.tick()
        self.worker = None
        worker.deleteLater()
        self.pages.setEnabled(True)
        self.cancel.hide()
        self.pause.hide()
        self.dismiss.show()
        stopped = self.stop and self.stop.is_set()
        was_run = self.stop is not None
        if not was_run:
            self.activity.hide()
        self.stop = None
        if was_run:
            self.watch.finish(
                not self.background
                and self.stats["requests"] > 0
                and (stopped or bool(worker.error))
            )
        if worker.error:
            self.recovering = False
        self.sync_commands()
        if stopped:
            self.message.setText(
                f"Stopped   ·   {self.stats['saved']:,} saved   ·   Local requests closed · Server cancellation unconfirmed"
            )
        elif was_run and worker.error and self.stats["stage"] == "provider":
            self.message.setText(worker.error + "   ·   Translation not started")
            self.stats["provider_error"] = (
                worker.error
                + "\n\nNo project text was sent. You can keep editing offline. "
                "Open Provider and choose Find models to check again."
            )
            if self.monitor and self.monitor.isVisible():
                self.update_monitor()
            if not self.background:
                notice(self, "Translation not started", self.stats["provider_error"])
        elif worker.error:
            if was_run:
                self.message.setText("Stopped   ·   " + worker.error)
            if not self.background:
                notice(self, "Operation stopped", worker.error)
        else:
            self.callback(worker.result)
        self.message.setToolTip(self.message.text())
        self.sync_commands()
        if self.close_when_stopped:
            self.close_when_stopped = False
            QTimer.singleShot(0, self.close)
        elif self.background and not self.worker:
            if worker.error:
                # Notification text can appear on the lock screen. Keep private
                # paths, game data and provider error bodies in the editor.
                detail = (
                    worker.error
                    if not was_run and worker.error.startswith("Recovery paused.")
                    else "Translation needs attention. Check the project and provider settings."
                )
            elif stopped:
                detail = "Translation stopped. Saved edits are available."
            elif self.stats.get("errors"):
                detail = "Translation finished with unresolved lines. Open Review to inspect them."
            else:
                detail = "Translation finished. Reopen the project to review it."
            background.notify("RPGTranslate", detail)
            if not self.recovery_queue:
                self.close()
            elif self.project:
                self.home()
            else:
                self.recover_next()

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
            "For Game.rgss2a, open its game folder. Reopen the same input and languages to resume.\n\n"
            "2. Edit the translation and press Ctrl+Enter to save and advance. "
            "Ctrl+S saves in place. Copy original helps preserve control codes. "
            "Clear the translation and save to mark it missing. Ctrl+F searches. "
            "F4 saves and finds the next missing line in the results. "
            "Use View for larger text, compact rows and extra columns.\n\n"
            "3. Click a status or the dots on a row for options. F6 translates one line. "
            "Shift+F6 fills a selection, Ctrl+F6 fills the results and F8 fills the project. "
            "F9 pauses new requests. Shift+F8 disconnects this run. A server may continue processing. "
            "Review the destination before sending any text.\n\n"
            "4. Export copy writes a new folder. Verify copy compares that folder with this draft. Check Scan notes and play-test separately. "
            "Drafts and configuration are stored locally and are not encrypted.\n\n"
            "5. Close the window to keep translating in the background. Launch the app again "
            "to see progress. Stop or File → Quit ends a translation. Eligible interrupted "
            "jobs resume at Linux login with the desktop installer.",
        )

    def closeEvent(self, event):
        if self.worker:
            event.ignore()
            if self.stop and self.analysis_only:
                self.close_when_stopped = True
                self.request_stop()
            elif (self.stop or self.recovering) and self.commit():
                self.background = True
                if self.monitor:
                    self.monitor.hide()
                self.hide()
                background.notify(
                    "RPGTranslate",
                    "Translation continues in the background. Reopen the editor for progress and controls.",
                )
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
        self.watch.close()
        event.accept()
        self.closed.emit()
