"""Native workspace layout. All operations are shared with menu and keyboard actions."""

from PySide6.QtCore import Qt, QTimer, QSettings, QSize
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHeaderView,
    QLineEdit,
    QPlainTextEdit,
    QProgressBar,
    QSizePolicy,
    QSplitter,
    QTableView,
    QWidget,
    QListWidget,
    QListWidgetItem,
)
from .. import provider
from .design import button, icon, label, layout, logo
from .table import ProjectFiles, Table
from .view import ViewMenu


def rule():
    frame = QFrame()
    frame.setObjectName("line")
    frame.setFixedHeight(1)
    return frame


def elastic(text="", style="muted"):
    item = label(text, style)
    item.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
    return item


def splitter(direction):
    widget = QSplitter(direction)
    widget.setChildrenCollapsible(False)
    widget.setHandleWidth(4)
    return widget


class Workspace:
    def welcome(self):
        from .window import language_menu

        self.settings = QSettings(
            str(provider.home() / "editor-view.ini"), QSettings.IniFormat
        )
        page = QWidget()
        outer = layout(page, True, (32, 16, 32, 16))
        center = QWidget()
        center.setMaximumWidth(940)
        outer.addWidget(center)
        col = layout(center, space=16)
        col.addStretch(2)
        head = layout(horizontal=True, space=12)
        mark = label("")
        mark.setPixmap(logo().pixmap(46, 46))
        head.addWidget(mark)
        head.addWidget(label("RPGTranslate", "brand"))
        head.addWidget(label(self.version, "muted"))
        head.addStretch()
        head.addWidget(label("RPG MAKER   /   TRANSLATION EDITOR", "eyebrow"))
        col.addLayout(head)
        col.addWidget(rule())
        row = layout(horizontal=True, space=42)
        side = layout(space=9)
        side.addWidget(label("Open project", "heading"))
        side.addWidget(label("Choose the language pair for your local draft.", "muted"))
        side.addSpacing(5)
        self.source, self.target = language_menu(True), language_menu()
        for title, menu in [
            ("Original language", self.source),
            ("Translate into", self.target),
        ]:
            side.addWidget(label(title, "strong"))
            side.addWidget(menu)
        side.addSpacing(6)
        actions = layout(horizontal=True)
        self.open_folder = button("Open folder", self.pick_folder, "folder", "main")
        self.open_archive = button("Open archive", self.pick_archive, "archive")
        actions.addWidget(self.open_folder)
        actions.addWidget(self.open_archive)
        side.addLayout(actions)
        side.addWidget(
            label("Or drop a game folder, ZIP or .nw archive here.", "muted", True)
        )
        side.addStretch()
        row.addLayout(side, 4)
        history = layout(space=9)
        hdr = layout(horizontal=True)
        hdr.addWidget(label("Recent projects", "heading"))
        hdr.addStretch()
        self.forget = button("Clear list", self.forget_recent, style="quiet")
        hdr.addWidget(self.forget)
        history.addLayout(hdr)
        self.recent = QListWidget()
        self.recent.setAccessibleName(
            "Double-click to reopen a project and its language pair"
        )
        self.recent.itemActivated.connect(self.reopen)
        self.recent.setIconSize(QSize(20, 20))
        history.addWidget(self.recent, 1)
        self.intro = QFrame()
        self.intro.setObjectName("panel")
        intro = layout(self.intro, margin=18, space=12)
        intro.addWidget(label("Editor shortcuts", "strong"))
        for glyph, desc, keys in [
            ("folder", "Open folder", "Ctrl+O"),
            ("search", "Find text", "Ctrl+F"),
            ("translate", "Translate current line", "F6"),
            ("arrow", "Next missing line", "F4"),
            ("save", "Save and advance", "Ctrl+Enter"),
        ]:
            hint = layout(horizontal=True)
            art = label("")
            art.setPixmap(icon(glyph).pixmap(16, 16))
            hint.addWidget(art)
            hint.addWidget(label(desc))
            hint.addStretch()
            hint.addWidget(label(keys, "tag"))
            intro.addLayout(hint)
        intro.addStretch()
        history.addWidget(self.intro, 1)
        self.recent_hint = label("", "muted", True)
        history.addWidget(self.recent_hint)
        row.addLayout(history, 5)
        col.addLayout(row)
        col.addWidget(rule())
        col.addWidget(
            label(
                "Opening a project stays offline. Edits are saved locally and exported to a separate copy.",
                "muted",
                True,
            )
        )
        col.addStretch(3)
        self.load_recent()
        return page

    def load_recent(self):
        import json
        from pathlib import Path

        self.recent.clear()
        try:
            data = json.loads(self.settings.value("recent", "[]"))
            if not isinstance(data, list):
                raise ValueError
            self.history = [
                item
                for item in data[:8]
                if isinstance(item, list)
                and len(item) == 3
                and all(isinstance(v, str) for v in item)
            ]
        except (TypeError, ValueError):
            self.history = []
        for entry in self.history:
            path, src, dst = entry
            file = Path(path)
            item = QListWidgetItem(
                icon("folder"),
                f"{file.name}     {src.upper()} → {dst.upper()}\n{file.parent}",
                self.recent,
            )
            item.setData(Qt.UserRole, entry)
        self.recent.setVisible(bool(self.history))
        self.intro.setVisible(not self.history)
        self.forget.setVisible(bool(self.history))
        self.recent_hint.setText(
            "Double-click a project to resume its draft."
            if self.history
            else "Your recently opened projects will appear here."
        )

    def remember(self, entries):
        import json

        self.settings.setValue("recent", json.dumps(entries[:8]))
        self.settings.sync()
        self.load_recent()

    def forget_recent(self):
        self.remember([])

    def reopen(self, item):
        path, src, dst = item.data(Qt.UserRole)
        for menu, lang in ((self.source, src), (self.target, dst)):
            idx = menu.findData(lang)
            if idx < 0:
                menu.setEditText(lang)
            else:
                menu.setCurrentIndex(idx)
        self.open_path(path)

    def build_editor(self):
        p = self.project
        page = QWidget()
        page.setObjectName("page")
        col = layout(page, space=0)
        self.columns = splitter(Qt.Horizontal)
        col.addWidget(self.columns, 1)
        left = QWidget()
        left.setObjectName("rail")
        left.setMinimumWidth(166)
        rail = layout(left, margin=(10, 12, 10, 7), space=5)
        top = layout(horizontal=True)
        top.addWidget(label("PROJECT", "eyebrow"))
        top.addStretch()
        self.percent = label("", "tag")
        top.addWidget(self.percent)
        rail.addLayout(top)
        self.title = elastic(p.path.name, "title")
        from html import escape

        self.title.setToolTip("<p>" + escape(str(p.path)) + "</p>")
        rail.addWidget(self.title)
        self.meter = QProgressBar()
        self.meter.setRange(0, len(p.rows))
        self.meter.setTextVisible(False)
        self.meter.setAccessibleName("Project translation progress")
        self.meter.setFixedHeight(6)
        rail.addSpacing(3)
        rail.addWidget(self.meter)
        self.tally = elastic()
        rail.addWidget(self.tally)
        self.status_buttons = []
        for i, (name, glyph, color) in enumerate(
            [
                ("All lines", "all", "#b9c4d7"),
                ("Missing", "missing", "#f3b66e"),
                ("Translated", "done", "#86afff"),
                ("Review", "review", "#d4a6ff"),
            ]
        ):
            tab = button(
                "", lambda checked=False, i=i: self.choose_status(i), style="nav"
            )
            tab.setCheckable(True)
            tab.setAccessibleName(name)
            tab.setIcon(icon(glyph, color))
            tab.setIconSize(QSize(16, 16))
            self.status_buttons.append(tab)
            rail.addWidget(tab)
        self.status_buttons[3].setToolTip(
            "Failed translations and possible overflows. Can overlap other counts."
        )
        rail.addSpacing(3)
        rail.addWidget(rule())
        rail.addSpacing(4)
        rail.addWidget(label("PROJECT FILES", "eyebrow"))
        self.find_file = QLineEdit()
        self.find_file.setPlaceholderText("Filter files")
        self.find_file.setAccessibleName("Filter file names")
        self.find_file.setClearButtonEnabled(True)
        rail.addWidget(self.find_file)
        self.files = ProjectFiles(p)
        self.files.setMinimumWidth(130)
        self.files.setIconSize(QSize(14, 14))
        self.find_file.textChanged.connect(self.filter_files)
        rail.addWidget(self.files, 1)
        rail.addWidget(
            button(
                f"Scan notes  ({len(p.info['warnings']):,})",
                self.notes,
                "file",
                "quiet",
            )
        )
        self.columns.addWidget(left)

        center = QWidget()
        work = layout(center, space=0)
        tools = layout(horizontal=True, margin=(10, 7, 10, 7), space=6)
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText("Find in project    Ctrl+F")
        self.search.setAccessibleName("Search strings")
        self.search.addAction(icon("search"), QLineEdit.LeadingPosition)
        tools.addWidget(self.search, 1)
        self.scope = QComboBox()
        self.scope.setAccessibleName("Search in")
        for title, key in [
            ("All text", "all"),
            ("Original", "original"),
            ("Translation", "translation"),
            ("Speaker", "speaker"),
            ("Context", "context"),
            ("File", "file"),
        ]:
            self.scope.addItem(title, key)
        tools.addWidget(self.scope)
        self.status = QComboBox()
        self.status.setAccessibleName("Filter by status")
        self.status.addItems(
            [
                "All statuses",
                "Missing",
                "Translated",
                "Review",
                "Glossary",
                "Identical to source",
            ]
        )
        tools.addWidget(self.status)
        self.reset_filters = button("Reset", self.clear_filters, style="quiet")
        self.reset_filters.setToolTip("Show all files, statuses and lines")
        tools.addWidget(self.reset_filters)
        self.original, self.translation = QPlainTextEdit(), QPlainTextEdit()
        self.model = Table(p, page)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.view = ViewMenu(self.table, self.original, self.translation)
        tools.addWidget(self.view)
        work.addLayout(tools)
        self.split = splitter(Qt.Vertical)
        work.addWidget(self.split, 1)
        self.table.setAccessibleName("Translations")
        self.table.verticalHeader().hide()
        self.table.setSelectionMode(QTableView.ExtendedSelection)
        self.table.setSelectionBehavior(QTableView.SelectRows)
        self.table.setWordWrap(False)
        self.table.setVerticalScrollMode(QTableView.ScrollPerPixel)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(104)
        h = self.table.horizontalHeader()
        h.setDefaultAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        h.setHighlightSections(False)
        h.setSectionsClickable(True)
        h.sectionClicked.connect(self.header_menu)
        h.setMinimumSectionSize(36)
        h.setSectionResizeMode(1, QHeaderView.Stretch)
        h.setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.setColumnWidth(0, 65)
        self.table.setColumnWidth(4, 106)
        self.table.setColumnWidth(5, 92)
        self.table.setColumnWidth(6, 42)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.table.clicked.connect(self.line_clicked)
        self.table.doubleClicked.connect(self.focus_line)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.row_menu)
        self.split.addWidget(self.table)
        inspector = QWidget()
        inspect = layout(inspector, margin=(12, 5, 12, 8), space=5)
        navigation = layout(horizontal=True, space=6)
        self.detail = elastic()
        navigation.addWidget(self.detail, 1)
        self.locations = button("References", self.show_locations, "file", "quiet")
        navigation.addWidget(self.locations)
        self.next_missing = button(
            "Next missing   F4", self.jump_missing, "arrow", "quiet"
        )
        self.next_missing.setToolTip(
            "Save and jump to the next missing line in these results"
        )
        navigation.addWidget(self.next_missing)
        inspect.addLayout(navigation)
        pair = layout(horizontal=True, space=10)
        self.original.setReadOnly(True)
        self.translation.setPlaceholderText(
            "Type a translation or press F6 to translate this line"
        )
        for title, box, code in (
            ("Original", self.original, p.source),
            ("Translation", self.translation, p.target),
        ):
            box.setAccessibleName(title)
            side = layout(space=5)
            captions = layout(horizontal=True)
            captions.addWidget(label(title, "strong"))
            captions.addWidget(label(code.upper(), "tag"))
            captions.addStretch()
            if box is self.translation:
                self.width = label("", "muted")
                captions.addWidget(self.width)
            side.addLayout(captions)
            box.setMinimumHeight(68)
            side.addWidget(box, 1)
            pair.addLayout(side, 1)
        inspect.addLayout(pair, 1)
        actions = layout(horizontal=True, space=5)
        self.copy = button("Copy original", self.copy_original, "copy", "quiet")
        actions.addWidget(self.copy)
        self.hint = elastic()
        actions.addWidget(self.hint, 1)
        self.revert = button("Revert", self.revert_edit, "undo", "quiet")
        actions.addWidget(self.revert)
        self.line_options = button("Options ▾", self.line_options_menu)
        actions.addWidget(self.line_options)
        self.save = button("Save && next", self.save_next, "check", "main")
        self.save.setToolTip("Save and advance  ·  Ctrl+Enter")
        actions.addWidget(self.save)
        inspect.addLayout(actions)
        self.split.addWidget(inspector)
        self.split.setStretchFactor(0, 1)
        self.split.setStretchFactor(1, 0)
        self.split.setSizes([500, 225])
        self.columns.addWidget(center)
        self.columns.setStretchFactor(0, 0)
        self.columns.setStretchFactor(1, 1)
        self.columns.setSizes([245, 990])
        for key, split in (("columns", self.columns), ("split", self.split)):
            if self.settings.contains(key):
                split.restoreState(self.settings.value(key))
            split.splitterMoved.connect(
                lambda pos, idx, k=key, s=split: self.settings.setValue(
                    k, s.saveState()
                )
            )
        footer = QFrame()
        footer.setObjectName("footer")
        foot = layout(footer, True, (13, 5, 13, 5), 18)
        foot.addWidget(label(p.engine.upper(), "tag"))
        foot.addWidget(label(f"{p.source.upper()}  →  {p.target.upper()}", "strong"))
        self.results = label("", "muted")
        foot.addWidget(self.results)
        self.selected_count = label("", "muted")
        foot.addWidget(self.selected_count)
        self.server_status = label("", "tag")
        self.server_status.hide()
        foot.addWidget(self.server_status)
        foot.addStretch()
        self.connection_info = elastic("Manual editing", "muted")
        self.connection_info.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        foot.addWidget(self.connection_info, 1)
        col.addWidget(footer)

        self.timer = QTimer(page)
        self.timer.setSingleShot(True)
        self.timer.setInterval(180)
        self.timer.timeout.connect(self.filter_rows)
        self.search.textChanged.connect(lambda: self.timer.start())
        self.files.currentRowChanged.connect(self.filter_rows)
        self.status.currentIndexChanged.connect(self.filter_rows)
        self.scope.currentIndexChanged.connect(self.filter_rows)
        self.applied = (0, 0, 0, "")
        self.table.selectionModel().currentRowChanged.connect(self.select_row)
        self.table.selectionModel().selectionChanged.connect(self.update_selection)
        self.translation.textChanged.connect(self.editing)
        self.current = None
        self.refresh()
        self.update_results()
        self.table.selectRow(0)
        return page
