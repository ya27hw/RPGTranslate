from pathlib import Path

from PySide6.QtWidgets import QComboBox, QFileDialog, QMessageBox, QPlainTextEdit

from .. import prompt_profiles as profiles
from .design import button, label, layout, notice


def prompt_fields(dialog, col, game):
    prompts, selected = profiles.load(game)
    col.addWidget(label("Prompt profile", "strong"))
    names = QComboBox()
    names.setEditable(True)
    names.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
    names.addItems(list(prompts))
    names.setCurrentText(selected)
    col.addWidget(names)
    editor = QPlainTextEdit(prompts[selected])
    editor.setMinimumHeight(100)
    col.addWidget(editor)
    names.activated.connect(lambda i: editor.setPlainText(prompts[names.itemText(i)]))
    scope = "this game" if game else "games without a saved choice"
    col.addWidget(
        label(
            f"Apply selects the profile for {scope}. Type a new name to save a copy. "
            "The prompt is sent to the selected provider.",
            "muted",
            True,
        )
    )

    def transfer(export):
        choose = QFileDialog.getSaveFileName if export else QFileDialog.getOpenFileName
        filename, _ = choose(
            dialog,
            "Export prompt" if export else "Import prompt",
            "prompt.json" if export else "",
            "JSON (*.json)",
        )
        if not filename:
            return
        try:
            if export:
                profiles.export_prompt(
                    Path(filename), names.currentText(), editor.toPlainText()
                )
            else:
                name, prompt = profiles.read_prompt(Path(filename))
                names.setEditText(name)
                editor.setPlainText(prompt)
        except (ValueError, OSError, RecursionError) as exc:
            notice(dialog, "Profile error", str(exc))

    row = layout(horizontal=True)
    row.addWidget(button("Import…", lambda: transfer(False)))
    row.addWidget(button("Export…", lambda: transfer(True)))
    col.addLayout(row)

    def apply():
        try:
            name, prompt = profiles.validate(names.currentText(), editor.toPlainText())
            if (
                name in prompts
                and prompts[name] != prompt
                and (
                    QMessageBox.question(
                        dialog,
                        "Update profile?",
                        "Replace this prompt for all games using it?",
                    )
                    != QMessageBox.StandardButton.Yes
                )
            ):
                return
            profiles.save(game, name, prompt)
        except (ValueError, OSError) as exc:
            notice(dialog, "Profile error", str(exc))
            return
        dialog.accept()

    return apply
