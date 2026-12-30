"""Edit per-game character metadata outside project files."""

from PySide6.QtWidgets import (
    QDialog,
    QHeaderView,
    QTableWidget,
    QTableWidgetItem,
)

from .. import dialogue
from .design import button, label, layout, notice


def edit_cast(parent):
    project = parent.project
    try:
        records = dialogue.load(project.path)
    except (OSError, ValueError) as exc:
        notice(parent, "Character profiles", str(exc))
        return
    dialog = QDialog(parent)
    dialog.setWindowTitle("Character profiles")
    dialog.resize(820, 490)
    col = layout(dialog, margin=16)
    col.addWidget(
        label(
            "Use the original speaker name or a comma-separated alias. Leave unknown details blank. Relevant profiles are sent to the translation provider. Changes apply to future requests for this game.",
            "muted",
            True,
        )
    )
    complete = (project.folder / "cast-complete").exists() and dialogue.cast_path(
        project.path
    ).exists()
    status = (
        "Already analyzed. Saved profiles are available for translation."
        if complete
        else f"{project.dialogue_count:,} dialogue lines in this draft."
    )
    col.addWidget(
        label(
            status
            + " Only “Save & analyze now” sends all dialogue to the selected provider and uses tokens. It fills blanks only. Review inferred details before relying on them.",
            "muted",
            True,
        )
    )
    table = QTableWidget(0, len(dialogue.FIELDS))
    table.setHorizontalHeaderLabels([field.title() for field in dialogue.FIELDS])
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    col.addWidget(table)

    def append(record):
        i = table.rowCount()
        table.insertRow(i)
        for j, field in enumerate(dialogue.FIELDS):
            table.setItem(i, j, QTableWidgetItem(record.get(field, "")))

    for record in records:
        append(record)

    def values():
        return [
            dict(
                zip(
                    dialogue.FIELDS,
                    [
                        table.item(i, j).text().strip() if table.item(i, j) else ""
                        for j in range(table.columnCount())
                    ],
                    strict=True,
                )
            )
            for i in range(table.rowCount())
        ]

    def detect():
        known = {n for row in values() for n in dialogue.names(row)}
        for speaker in sorted(
            {
                dialogue.speaker_label(r.unit)
                for r in project.rows
                if r.unit.kind == "dialogue"
            }
        ):
            if speaker.strip() and speaker.strip().casefold() not in known:
                append({"name": speaker})
                known.add(speaker.strip().casefold())

    analyze_now = False

    def save(*, analyze=False):
        nonlocal analyze_now
        try:
            records = dialogue.validate([r for r in values() if any(r.values())])
            dialogue.save(project.path, records)
        except (ValueError, OSError) as exc:
            notice(dialog, "Cannot save characters", str(exc))
            return
        analyze_now = analyze
        dialog.accept()

    row = layout(horizontal=True)
    row.addWidget(button("Add", lambda: append({})))
    row.addWidget(button("Add detected speakers", detect))
    row.addWidget(button("Remove row", lambda: table.removeRow(table.currentRow())))
    row.addStretch()
    analyze_button = button("Save && analyze now…", lambda: save(analyze=True))
    analyze_button.setEnabled(bool(project.dialogue_count))
    row.addWidget(analyze_button)
    row.addWidget(button("Cancel", dialog.reject))
    row.addWidget(button("Save", save, style="main"))
    col.addLayout(row)
    if dialog.exec() and analyze_now:
        parent.start_translation("character analysis", (), analysis_only=True)
