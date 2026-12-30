"""Choose a provider without exposing existing credentials or rewriting CLI profiles."""

import re
from dataclasses import asdict, replace
from urllib.parse import urlsplit

from PySide6.QtWidgets import QCheckBox, QComboBox, QDialog, QLineEdit

from .. import jobs, provider
from .design import Worker, button, label, layout, notice

NEW_CODEX = ":codex"  # Outside the set of valid saved names.


def destination(profile):
    if profile.adapter == "codex":
        return (
            "OpenAI · Codex · Astra 6.3\n"
            "Project text goes to OpenAI using your signed-in Codex CLI. "
            "Requests use your ChatGPT allowance."
        )
    url = urlsplit(profile.url)
    local = url.hostname in ("127.0.0.1", "localhost", "::1")
    if local:
        note = "This address is on this computer. A local proxy may forward requests."
    elif url.scheme == "http":
        note = "Remote server over unencrypted HTTP. Text and credentials could be exposed."
    else:
        note = "Remote server. The provider may retain text and charge for requests."
    return f"{url.scheme}://{url.netloc}\n{note}"


class Connection(QDialog):
    def __init__(self, parent, selected=None):
        super().__init__(parent)
        self.setWindowTitle("Translation provider")
        self.setMinimumWidth(495)
        self.worker = None
        self.selection = None
        col = layout(self, margin=24, space=9)
        col.addWidget(label("Translation provider", "title"))
        col.addWidget(
            label(
                "Choose an API or the signed-in Codex CLI. Manual editing works offline.",
                "muted",
                True,
            )
        )
        self.profiles = QComboBox()
        self.profiles.addItem("New connection", None)
        saved = provider.profiles()
        if not any(entry.get("adapter") == "codex" for entry in saved.values()):
            self.profiles.addItem("Codex · Astra 6.3", NEW_CODEX)
        for name in sorted(saved):
            caption = (
                f"{name}  ·  Codex · Astra 6.3"
                if saved[name].get("adapter") == "codex"
                else name
            )
            self.profiles.addItem(caption, name)
        self.name = QLineEdit()
        self.name.setPlaceholderText("New profile name")
        self.url = QLineEdit()
        self.key = QLineEdit()
        self.key.setPlaceholderText("Optional, e.g. TRANSLATION_API_KEY")
        self.model = QComboBox()
        self.model.setEditable(True)
        self.model.setInsertPolicy(QComboBox.NoInsert)
        for title, item in [
            ("Profile", self.profiles),
            ("Save as", self.name),
            ("API base URL", self.url),
            ("API key environment variable", self.key),
            ("Model", self.model),
        ]:
            caption = label(title, "strong")
            caption.setBuddy(item)
            item.setAccessibleName(title)
            col.addWidget(caption)
            if item is self.name:
                self.name_caption = caption
            elif item is self.url:
                self.url_caption = caption
            elif item is self.key:
                self.key_caption = caption
            col.addWidget(item)
        self.adaptive = QCheckBox("Adjust parallel requests automatically")
        col.addWidget(self.adaptive)
        self.status = label("", "muted", True)
        col.addWidget(self.status)
        row = layout(horizontal=True)
        self.discover = button("Find models", self.find_models)
        row.addWidget(self.discover)
        row.addStretch()
        row.addWidget(button("Cancel", self.reject))
        self.use = button("Use provider", self.choose, style="main")
        row.addWidget(self.use)
        col.addLayout(row)
        self.available = None
        self.model.currentTextChanged.connect(self.update_choice)
        self.profiles.currentIndexChanged.connect(self.load)
        self.url.textChanged.connect(self.changed)
        self.key.textChanged.connect(self.changed)
        if selected is None and len(saved) == 1:
            # Show the one saved connection for review. No network request or
            # selection is made until the user chooses an explicit action.
            selected = next(iter(saved))
        self.profiles.setCurrentIndex(max(0, self.profiles.findData(selected)))
        self.load()

    def load(self):
        name = self.profiles.currentData()
        new = name in (None, NEW_CODEX)
        if name == NEW_CODEX:
            self.base = provider.astra_profile()
        elif name:
            self.base = provider.load(name)
        else:
            self.base = provider.Profile(adaptive=True)
        codex = self.base.adapter == "codex"
        for item in (self.url_caption, self.url, self.key_caption, self.key):
            item.setVisible(not codex)
        self.adaptive.setChecked(self.base.adaptive)
        self.adaptive.setVisible(new)
        self.discover.setText("Check sign-in" if codex else "Find models")
        self.name.setVisible(not name)
        self.name_caption.setVisible(not name)
        self.url.setReadOnly(bool(name))
        self.key.setReadOnly(bool(name))
        self.url.setText(self.base.url)
        self.key.setText(self.base.key_env)
        self.reset_models(self.base.model)
        self.model.lineEdit().setReadOnly(codex)
        if codex:
            self.status.setText(
                destination(self.base)
                + "\nUse Check sign-in to verify the CLI without sending project text."
            )
            return
        self.status.setText(
            "Saved profiles stay unchanged. Model selection applies to this session."
            if name
            else "Enter a variable name only. Never paste a secret here. Find models checks the server without sending project text."
        )

    def reset_models(self, previous=""):
        self.available = None
        self.model.setEnabled(True)
        self.model.lineEdit().setPlaceholderText("Auto-detect or type a model ID")
        self.use.setEnabled(True)
        self.model.clear()
        self.model.setEditText(previous)

    def changed(self):
        self.reset_models()
        self.status.setText("Find models sends a discovery request to this server.")

    def update_choice(self):
        if self.available is not None:
            current = self.model.currentText().strip()
            valid = current in self.available
            self.use.setEnabled(valid)
            if current and not valid:
                self.status.setText(
                    "That model is unavailable. Select a listed model or use Find models again."
                )
            else:
                self.status.setText(
                    "Model available." if valid else "Choose a model from the list."
                )

    def profile(self):
        key = self.key.text().strip()
        if (
            not self.profiles.currentData()
            and key
            and not re.fullmatch("[A-Z_][A-Z_0-9]{0,63}", key)
        ):
            raise provider.Fault(
                "Use an uppercase environment variable name, not an API key."
            )
        cfg = replace(
            self.base,
            url=self.url.text().strip(),
            key_env=key,
            model=self.model.currentText().strip(),
            adaptive=self.adaptive.isChecked(),
        ).validate()
        if key:
            cfg.key()
        return cfg

    def find_models(self):
        try:
            cfg = self.profile()
        except Exception as exc:
            self.status.setText(jobs.describe(exc))
            return
        codex = cfg.adapter == "codex"
        if not codex and not notice(
            self,
            "Request model list?",
            destination(cfg) + "\nNo project text will be sent.",
            "Find models",
        ):
            return
        self.worker = Worker(
            self, lambda progress: replace(cfg, timeout=min(cfg.timeout, 12)).models()
        )
        self.worker.finished.connect(self.results)
        self.status.setText(
            "Checking Codex sign-in…" if codex else "Checking the server…"
        )
        self.setEnabled(False)
        self.worker.start()

    def results(self):
        self.setEnabled(True)
        worker, self.worker = self.worker, None
        worker.deleteLater()
        previous = self.model.currentText().strip()
        self.reset_models(previous)
        if self.base.adapter == "codex":
            self.status.setText(
                worker.error
                or "Codex is signed in with ChatGPT. Astra 6.3 is selected."
            )
            self.use.setEnabled(not worker.error)
            return
        if worker.error:
            self.status.setText(worker.error + ". Check the URL or enter a model ID.")
            return
        try:
            models = provider.available_models(worker.result)
        except provider.Fault as exc:
            self.model.setEnabled(False)
            self.model.lineEdit().setPlaceholderText("No models available")
            self.use.setEnabled(False)
            self.status.setText(
                f"{exc} Choose Find models to check again, or cancel to keep editing offline."
            )
            return
        self.available = [m["id"] for m in models]
        self.model.addItems(self.available)
        chosen = provider.automatic_choice(models)
        # QComboBox selects its first item automatically. Never replace a pinned ID.
        current = previous or (chosen["id"] if chosen else "")
        self.model.setCurrentIndex(self.model.findText(current))
        self.model.setEditText(current)
        self.update_choice()

    def reject(self):
        if not self.worker:
            super().reject()

    def choose(self):
        try:
            cfg = self.profile()
            name = self.profiles.currentData()
            if name == NEW_CODEX:
                saved = provider.profiles()
                name = "codex-astra"
                n = 1
                while name in saved:
                    n += 1
                    name = f"codex-astra-{n}"
                provider.configure(name, asdict(cfg))
            elif not name:
                name = self.name.text().strip()
                if not name:
                    raise provider.Fault(
                        "Give this connection a name so you can reuse it."
                    )
                if name in provider.profiles():
                    raise provider.Fault(
                        "That name is already in use. Choose a new one."
                    )
                provider.configure(name, asdict(cfg))
            self.selection = name, cfg
            self.accept()
        except Exception as exc:
            self.status.setText(jobs.describe(exc))
