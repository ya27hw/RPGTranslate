"""Choose a provider without exposing existing credentials or rewriting CLI profiles."""

import re
from dataclasses import asdict, replace
from urllib.parse import urlsplit

from PySide6.QtWidgets import QComboBox, QDialog, QLineEdit

from .. import jobs, provider
from .design import Worker, button, label, layout, notice


def destination(profile):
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
                "Connect to an OpenAI-compatible API. Manual editing works offline.",
                "muted",
                True,
            )
        )
        self.profiles = QComboBox()
        self.profiles.addItem("New connection", None)
        for name in sorted(provider.profiles()):
            self.profiles.addItem(name, name)
        self.name = QLineEdit()
        self.name.setPlaceholderText("New profile name")
        self.url = QLineEdit()
        self.key = QLineEdit()
        self.key.setPlaceholderText("Optional, e.g. TRANSLATION_API_KEY")
        self.model = QComboBox()
        self.model.setEditable(True)
        self.model.lineEdit().setPlaceholderText("Auto-detect or type a model ID")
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
            col.addWidget(item)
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
        self.profiles.currentIndexChanged.connect(self.load)
        self.url.textChanged.connect(self.changed)
        self.key.textChanged.connect(self.changed)
        self.profiles.setCurrentIndex(max(0, self.profiles.findData(selected)))
        self.load()

    def load(self):
        name = self.profiles.currentData()
        self.base = provider.load(name) if name else provider.Profile()
        self.name.setVisible(not name)
        self.name_caption.setVisible(not name)
        self.url.setReadOnly(bool(name))
        self.key.setReadOnly(bool(name))
        self.url.setText(self.base.url)
        self.key.setText(self.base.key_env)
        self.model.clear()
        self.model.setEditText(self.base.model)
        self.status.setText(
            "Saved profiles stay unchanged. Model selection applies to this session."
            if name
            else "Enter a variable name only. Never paste a secret here. Find models checks the server without sending project text."
        )

    def changed(self):
        self.model.clear()
        self.status.setText("Find models sends a discovery request to this server.")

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
        if not notice(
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
        self.status.setText("Checking the server…")
        self.setEnabled(False)
        self.worker.start()

    def results(self):
        self.setEnabled(True)
        worker, self.worker = self.worker, None
        worker.deleteLater()
        if worker.error:
            self.status.setText(worker.error + ". Check the URL or enter a model ID.")
            return
        self.model.clear()
        models = worker.result
        self.model.addItems([m["id"] for m in models])
        chosen = [m["id"] for m in models if m["loaded"]]
        if len(chosen) == 1:
            self.model.setCurrentText(chosen[0])
        self.status.setText(
            f"Found {len(models)} models. Select one above."
            if models
            else "No models listed. Enter a model ID."
        )

    def reject(self):
        if not self.worker:
            super().reject()

    def choose(self):
        try:
            cfg = self.profile()
            name = self.profiles.currentData()
            if not name:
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
