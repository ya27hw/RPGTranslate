"""Shared desktop commands, selection tools and local, validated bulk edits."""

from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QInputDialog,
    QLineEdit,
    QMenu,
    QPlainTextEdit,
    QSizePolicy,
    QSpinBox,
    QToolBar,
    QWidget,
)

from .. import editor, jobs
from .design import button, icon, label, layout, notice
from .prompts import prompt_fields
from .cast import edit_cast


class Commands:
    def install_commands(self):
        self.actions = {}
        self.menus = {}
        for name in ("File", "Edit", "View", "Go", "Translate", "Tools", "Help"):
            self.menus[name] = self.menuBar().addMenu("&" + name)

        def add(menu, key, name, slot, shortcut=None, glyph=None):
            action = QAction(name, self)
            if shortcut:
                action.setShortcut(shortcut)
            if glyph:
                action.setIcon(icon(glyph))
            action.triggered.connect(lambda: slot())
            self.actions[key] = action
            self.menus[menu].addAction(action)

        add("File", "open", "Open folder…", self.pick_folder, "Ctrl+O", "folder")
        add(
            "File",
            "archive",
            "Open archive…",
            self.pick_archive,
            "Ctrl+Shift+O",
            "archive",
        )
        add("File", "close", "Close project", self.home, "Ctrl+W", "back")
        self.menus["File"].addSeparator()
        add("File", "save", "Save line", self.save_shortcut, "Ctrl+S", "save")
        add("File", "export", "Export copy…", self.export, "Ctrl+Shift+E", "export")
        add("File", "play", "Play translated copy", self.play_copy)
        add("File", "csv", "Export review CSV…", self.export_csv)
        add("File", "verify", "Verify copy…", self.verify_copy, None, "shield")
        self.menus["File"].addSeparator()
        add("File", "exit", "Quit", self.quit_editor, "Ctrl+Q")
        add(
            "Edit", "undo", "Undo typing", lambda: self.translation.undo(), None, "undo"
        )
        add(
            "Edit", "redo", "Redo typing", lambda: self.translation.redo(), None, "redo"
        )
        add("Edit", "reset_all", "Reset all translations…", self.reset_translations)
        add("Edit", "restore", "Undo last saved edit", self.undo_saved, "Ctrl+Alt+Z")
        self.menus["Edit"].addSeparator()
        add(
            "Edit",
            "copy",
            "Copy original into translation",
            self.copy_original,
            "Ctrl+Shift+C",
            "copy",
        )
        add("Edit", "clear", "Clear translation", self.clear_translation)
        add("Edit", "flag", "Mark for review", self.toggle_flag, "Ctrl+M", "review")
        add("Edit", "revert", "Revert unsaved edit", self.revert_edit)
        self.menus["Edit"].addSeparator()
        add("Edit", "find", "Find…", self.focus_search, "Ctrl+F", "search")
        add(
            "Edit",
            "replace",
            "Find and replace in translations…",
            self.replace_text,
            "Ctrl+H",
        )
        add(
            "Edit",
            "select",
            "Select all results",
            lambda: self.table.selectAll(),
            "Ctrl+Shift+A",
        )
        for i, title in enumerate(
            [
                "All lines",
                "Missing",
                "Translated",
                "Review",
                "Glossary",
                "Identical to source",
            ]
        ):
            add(
                "View",
                f"status{i}",
                title,
                lambda i=i: self.choose_status(i),
                f"Alt+{i + 1}",
            )
        add("View", "reset", "Reset filters", self.clear_filters, "Ctrl+Shift+F")
        self.menus["View"].addSeparator()
        add("Go", "goto", "Go to line…", self.go_to, "Ctrl+G")
        add("Go", "next", "Next missing", self.jump_missing, "F4", "arrow")
        add(
            "Go",
            "prev",
            "Previous missing",
            lambda: self.jump_missing(reverse=True),
            "Shift+F4",
            "back",
        )
        add("Go", "refs", "Show references…", self.show_locations, "Ctrl+L", "file")
        add(
            "Translate",
            "single",
            "Translate line…",
            self.translate_line,
            "F6",
            "translate",
        )
        add(
            "Translate",
            "selected",
            "Translate missing in selection…",
            self.translate_selected,
            "Shift+F6",
        )
        add(
            "Translate",
            "visible",
            "Translate missing in results…",
            self.translate_results,
            "Ctrl+F6",
        )
        add("Translate", "fill", "Fill missing in project…", self.fill, "F8", "grid")
        self.menus["Translate"].addSeparator()
        add(
            "Translate",
            "pause",
            "Pause after active requests",
            self.toggle_pause,
            "F9",
            "pause",
        )
        add(
            "Translate",
            "stop",
            "Stop translation",
            self.request_stop,
            "Shift+F8",
            "stop",
        )
        add("Tools", "provider", "Provider settings…", self.configure, None, "model")
        add("Tools", "run", "Translation settings…", self.translation_options)
        add("Tools", "cast", "Character profiles…", lambda: edit_cast(self))
        add("Tools", "log", "Run details…", self.run_details)
        add("Tools", "notes", "Scan notes…", self.notes, None, "file")
        add("Help", "help", "Editor help", self.help, "F1", "help")
        add("Help", "about", "About RPGTranslate", self.about)
        self.bar = bar = QToolBar("Project tools", self)
        bar.setMovable(False)
        bar.setFloatable(False)
        bar.setIconSize(QSize(17, 17))
        self.addToolBar(bar)
        bar.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)

        self.toolbar_items = {}

        def tool(key, title, glyph, style="quiet"):
            act = self.actions[key]
            item = button(title, act.trigger, glyph, style)
            item.setToolTip((act.text() + "   " + act.shortcut().toString()).strip())
            self.toolbar_items[key] = bar.addWidget(item)
            act.changed.connect(lambda: item.setEnabled(act.isEnabled()))
            return item

        self.projects_button = tool("close", "Projects", "back")
        self.open_tool = tool("open", "Open", "folder")
        self.archive_tool = tool("archive", "Archive", "archive")
        self.save_tool = tool("save", "Save", "save")
        bar.addSeparator()
        self.translate_button = tool("single", "Translate line", "translate")
        self.fill_button = tool("fill", "Fill missing", "grid", "main")
        self.settings_tool = tool("run", "", "model")
        self.settings_tool.setAccessibleName("Translation settings")
        bar.addSeparator()
        self.export_button = tool("export", "Export copy", "export")
        self.play_button = tool("play", "Play translated copy", "play")
        self.verify_button = tool("verify", "Verify", "shield")
        space = QWidget()
        space.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        bar.addWidget(space)
        self.provider = tool("provider", "Provider", "server")
        self.help_button = tool("help", "", "help")
        self.help_button.setAccessibleName("Editor help")
        self.sync_commands()

    def sync_commands(self):
        if not hasattr(self, "actions"):
            return
        active = self.project is not None
        idle = self.worker is None
        running = self.stop is not None and not self.stop.is_set()
        line = active and self.current is not None
        for key, act in self.actions.items():
            if key in ("exit", "about", "help"):
                enabled = True
            elif key in ("open", "archive"):
                enabled = idle and not active
            elif key in ("provider", "run"):
                enabled = idle
            elif key in (
                "close",
                "export",
                "play",
                "csv",
                "reset_all",
                "verify",
                "replace",
                "cast",
            ):
                enabled = active and idle
            elif key in ("pause", "stop"):
                enabled = running
            elif key == "fill":
                enabled = active and idle and self.project.done < len(self.project.rows)
            elif key in ("visible", "selected"):
                enabled = active and idle and bool(self.model.indices)
            elif key == "single":
                enabled = line and idle
            elif key in (
                "undo",
                "redo",
                "copy",
                "clear",
                "revert",
                "refs",
                "save",
                "flag",
            ):
                enabled = line and (idle or self.stop is not None)
            elif key == "restore":
                enabled = active and idle and bool(self.last_edit)
            elif key == "log":
                enabled = active and bool(self.stats)
            else:
                enabled = active and (idle or self.stop is not None)
            act.setEnabled(bool(enabled))
        self.toolbar_items["close"].setVisible(active)
        self.toolbar_items["open"].setVisible(not active)
        self.toolbar_items["archive"].setVisible(not active)
        if line:
            self.actions["flag"].setText(
                "Remove review mark"
                if self.project.rows[self.current].flagged
                else "Mark for review"
            )
        if active and hasattr(self, "connection_info"):
            self.connection_info.setText(
                self.connection[0]
                + "  /  "
                + (self.connection[1].model or self.stats.get("model") or "Auto-detect")
                if self.connection
                else "Manual editing"
            )
            self.connection_info.setToolTip(self.connection_info.text())

    def choose_status(self, i):
        if self.status.currentIndex() != i:
            self.status.setCurrentIndex(i)
        self.update_totals()

    def filter_files(self, query):
        self.reset_filters.setEnabled(bool(query) or any(self.applied))
        for name, item in self.files.items.items():
            item.setHidden(bool(name and query.casefold() not in name.casefold()))

    def update_selection(self, *args):
        n = len(self.table.selectionModel().selectedRows())
        self.selected_count.setText(
            f"{n:,} selected"
            if n > 1
            else (f"Line {self.current + 1:,}" if self.current is not None else "")
        )

    def selected_rows(self):
        return sorted(
            {
                self.model.indices[i.row()]
                for i in self.table.selectionModel().selectedRows()
            }
        )

    def focus_line(self, index):
        if index.column() in (1, 2):
            self.translation.setFocus()
            self.translation.selectAll()

    def header_menu(self, section):
        header = self.table.horizontalHeader()
        if section == 6:
            self.line_options_menu()
            return
        if section == 3:
            menu = QMenu(self)
            menu.setAttribute(Qt.WA_DeleteOnClose)
            menu.addActions(
                [self.actions[f"status{i}"] for i in range(self.status.count())]
            )
            menu.popup(
                header.mapToGlobal(
                    QPoint(header.sectionViewportPosition(section), header.height())
                )
            )

    def line_clicked(self, index):
        if index.isValid() and index.column() in (3, 6):
            self.row_menu(self.table.visualRect(index).bottomLeft(), index)

    def line_options_menu(self):
        self.row_menu(None)

    def row_menu(self, point, index=None):
        if point is not None:
            index = index or self.table.indexAt(point)
            if not index.isValid() or index.row() >= len(self.model.indices):
                return
            target = self.model.indices[index.row()]
            if target != self.current:
                self.table.selectRow(index.row())
                if self.current != target:
                    return
        if self.current is None:
            return
        menu = QMenu(self)
        menu.setAttribute(Qt.WA_DeleteOnClose)
        for key in (
            "single",
            "selected",
            "visible",
            None,
            "copy",
            "clear",
            "revert",
            "flag",
            None,
            "refs",
            "next",
        ):
            if key:
                menu.addAction(self.actions[key])
            else:
                menu.addSeparator()
        menu.addSeparator()
        menu.addAction(
            "Copy source text",
            lambda: QApplication.clipboard().setText(self.original.toPlainText()),
        )
        menu.addAction(
            "Copy translation",
            lambda: QApplication.clipboard().setText(self.translation.toPlainText()),
        )
        menu.popup(
            self.table.viewport().mapToGlobal(point)
            if point is not None
            else self.line_options.mapToGlobal(QPoint(0, 0))
        )

    def toggle_flag(self):
        if self.current is None or not self.commit():
            return
        try:
            self.project.flag(self.current)
        except Exception as exc:
            notice(self, "Could not change review mark", jobs.describe(exc))
            return
        self.update_after_edit()

    def clear_translation(self):
        self.translation.selectAll()
        self.translation.textCursor().removeSelectedText()
        self.translation.setFocus()

    def show_locations(self):
        if self.current is None:
            return
        row = self.project.rows[self.current]
        self.text_dialog(
            "Line references",
            f"{len(row.places):,} linked locations share this translation.\n\n"
            + "\n".join(f"{path}   /   {key}" for path, key in row.places),
        )

    def text_dialog(self, title, text):
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.resize(570, 350)
        col = layout(dialog, margin=14)
        box = QPlainTextEdit()
        box.setReadOnly(True)
        box.setPlainText(text)
        col.addWidget(box)
        col.addWidget(button("Close", dialog.accept))
        dialog.exec()

    def go_to(self):
        number, valid = QInputDialog.getInt(
            self,
            "Go to line",
            "Project line number",
            (self.current or 0) + 1,
            1,
            len(self.project.rows),
        )
        if valid and self.commit():
            self.clear_filters()
            self.table.selectRow(number - 1)

    def update_after_edit(self):
        self.sync_changes()
        self.sync_commands()

    def undo_saved(self):
        if not self.last_edit or self.worker:
            return
        if self.current is not None and self.translation.document().isModified():
            notice(self, "Unsaved changes", "Save or revert your current edit first.")
            return
        edits = self.last_edit
        if any(row.revision != version for row, value, version in edits):
            notice(
                self,
                "Edit superseded",
                "One of these lines has changed since this edit.",
            )
            return
        try:
            self.project.update_rows([(row, value) for row, value, version in edits])
        except Exception as exc:
            notice(self, "Unable to undo", jobs.describe(exc))
            return
        self.last_edit = []
        self.update_after_edit()

    def replace_text(self):
        if self.worker or not self.commit():
            return
        if self.timer.isActive() or self.left_filter():
            self.filter_rows()
        dialog = QDialog(self)
        dialog.setWindowTitle("Replace in saved translations")
        dialog.resize(470, 260)
        col = layout(dialog, margin=16)
        needle, replacement = QLineEdit(), QLineEdit()
        for title, box in (
            ("Find literal text", needle),
            ("Replace with", replacement),
        ):
            col.addWidget(label(title, "strong"))
            col.addWidget(box)
        exact = QCheckBox("Match case")
        exact.setChecked(True)
        col.addWidget(exact)
        preview = label("", "muted", True)
        col.addWidget(preview)
        apply = button("Review changes…", dialog.accept, style="main")
        col.addWidget(apply)

        def count():
            query = needle.text()
            matches = sum(
                bool(
                    query
                    and (
                        query in self.project.rows[i].value
                        if exact.isChecked()
                        else query.casefold() in self.project.rows[i].value.casefold()
                    )
                )
                for i in self.model.indices
            )
            preview.setText(
                f"{matches:,} matching lines in {len(self.model.indices):,} results. The original game stays unchanged."
            )
            apply.setEnabled(bool(matches))

        needle.textChanged.connect(count)
        exact.toggled.connect(count)
        count()
        if dialog.exec():
            self.replace_matches(needle.text(), replacement.text(), exact.isChecked())

    def replace_matches(self, needle, replacement, exact=True):
        import re

        if not needle or self.worker:
            return
        pattern = re.compile(re.escape(needle), 0 if exact else re.I)
        edits = []
        p = self.project
        try:
            for i in self.model.indices:
                row = p.rows[i]
                value = pattern.sub(lambda _: replacement, row.value)
                if value != row.value:
                    checked = (
                        editor.checked(row.unit, value, p.source, p.target)
                        if value
                        else ""
                    )
                    edits.append((row, checked))
        except Exception as exc:
            notice(
                self,
                f"Line {i + 1:,} failed validation",
                jobs.describe(exc) + " No changes saved.",
            )
            return
        if not edits:
            return
        preview = "\n\n".join(
            f"{r.value[:90]}  →  {v[:90] or '[Missing]'}" for r, v in edits[:3]
        )
        if not notice(
            self,
            f"Change {len(edits):,} saved lines?",
            preview + "\n\nUse Edit → Undo last saved edit to reverse this batch.",
            "Replace",
        ):
            return
        before = [(r, r.value, r.revision + 1) for r, v in edits]
        try:
            p.update_rows(edits)
        except Exception as exc:
            notice(self, "Replace failed", jobs.describe(exc))
            return
        self.last_edit = before
        self.update_after_edit()

    def translation_options(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Translation settings")
        dialog.resize(560, 650)
        col = layout(dialog, margin=16, space=7)
        cfg = self.connection[1] if self.connection else None
        col.addWidget(
            label(
                "Speed settings apply to this session. Zero uses the provider profile. "
                "A token budget limits runs to one active request.",
                "muted",
                True,
            )
        )
        speed = QComboBox()
        speed.setAccessibleName("Translation speed")
        current = "Provider profile"
        if cfg:
            current += " (automatic)" if cfg.adaptive else " (manual)"
        speed.addItem(current, None)
        speed.addItem("Automatic — adapt to the provider", True)
        speed.addItem("Manual — use the selected limit", False)
        mode = self.overrides.get("adaptive")
        speed.setCurrentIndex(0 if mode is None else 1 if mode else 2)
        col.addWidget(label("Translation speed", "strong"))
        col.addWidget(speed)
        fields = []
        for title, key, limit in [
            ("Lines per request", "batch", 128),
            ("Maximum parallel requests", "concurrency", 32),
        ]:
            spin = QSpinBox()
            spin.setRange(0, limit)
            spin.setSpecialValueText(
                f"Profile ({getattr(cfg, key)})" if cfg else "Provider profile"
            )
            spin.setValue(self.overrides.get(key, 0))
            col.addWidget(label(title, "strong"))
            col.addWidget(spin)
            fields.append((key, spin))
        game = self.project.id if self.project else ""
        apply_prompt = prompt_fields(dialog, col, game)
        col.addWidget(
            label(
                "Automatic adjusts the pace up to your limit. Manual uses your limit "
                "and backs off on provider errors.",
                "muted",
                True,
            )
        )
        row = layout(horizontal=True)
        row.addStretch()
        row.addWidget(button("Cancel", dialog.reject))
        row.addWidget(button("Apply", apply_prompt, style="main"))
        col.addLayout(row)
        if dialog.exec():
            self.overrides = {k: spin.value() for k, spin in fields if spin.value()}
            if speed.currentData() is not None:
                self.overrides["adaptive"] = speed.currentData()

    def about(self):
        notice(
            self,
            "RPGTranslate",
            "Version "
            + self.version
            + "\nNative desktop editor for RPG Maker projects.\nLocal drafts and verified copy export.",
        )
