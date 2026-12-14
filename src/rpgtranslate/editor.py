"""Editable, local drafts. Only an explicit export can publish a copy."""

import re
import sqlite3
import threading
from contextlib import ExitStack
from dataclasses import dataclass, field
from pathlib import Path

from . import games, inference, jobs, pipeline, provider, text
from .base import Unit
from .provider import Fault


@dataclass
class Row:
    key: str
    unit: Unit
    places: list = field(default_factory=list)
    value: str = ""
    issue: str = ""


def checked(unit, value, source, target):
    # The editor displays real control codes. The pipeline expects numbered markers.
    masked, codes = text.protect(value)
    # Plain text widgets normalize CRLF to LF. Restore the original sequence
    # through the numbered markers when validating the translated line.
    original = text.protect(unit.text)[1]
    normalized = ["\n" if code in ("\r", "\r\n") else code for code in original]
    if codes != original and codes != normalized:
        raise Fault(
            "Keep the original control codes and line breaks in the same order."
        )
    return text.validate(
        unit, masked, source, target, unit.limit or 52, warn_width=not unit.limit
    )


class Project:
    """A draft is scoped to the selected path, input bytes and target language."""

    def __init__(self, path, target, source=None, encoding=None):
        if not re.fullmatch("[A-Za-z][A-Za-z0-9-]{0,29}", target):
            raise Fault("Choose a target language or type its language code.")
        self.path = Path(path).expanduser().resolve(strict=True)
        if provider.state_path().is_relative_to(self.path):
            raise Fault(
                "Choose the project folder, outside the private state directory."
            )
        self.target, self.encoding = target, encoding
        with games.source(self.path) as root:
            self.original = games.manifest(root)
            self.info, self.docs = games.scan(root, encoding)
            if not 0 < self.info["units"] <= 1_000_000:
                raise Fault("Expected between 1 and 1,000,000 editable strings.")
            self.source = source or text.detect(games.language_sample(self.docs))
        self.engine = self.info["engine"]
        _, groups, locations, _, self.names, self.compared = pipeline.index_rows(
            self.docs, self.engine, "draft-v1"
        )
        self.all_rows = {k: Row(k, u) for k, (u, _, _) in groups.items()}
        self.by_location = {loc: self.all_rows[k] for loc, k in locations.items()}
        for loc, row in self.by_location.items():
            row.places.append(loc)
        self.rows = [
            r for r in self.all_rows.values() if pipeline.translatable(r.unit.text)
        ]
        if not self.rows:
            raise Fault("No translatable text was found in this project.")
        self.id = pipeline.key(
            str(self.path), self.original, self.source, target, encoding
        )
        self.folder = provider.home() / "drafts" / self.id
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.resources = ExitStack()
        try:
            self.resources.enter_context(jobs.exclusive(self.folder / "lock"))
            self.db = sqlite3.connect(
                self.folder / "edits.sqlite", check_same_thread=False
            )
            self.resources.callback(self.db.close)
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS edits (k TEXT PRIMARY KEY, v TEXT)"
            )
            for k, value in self.db.execute("SELECT k,v FROM edits"):
                if k in self.all_rows:
                    self.all_rows[k].value = value
            self.done = sum(bool(r.value) for r in self.rows)
        except BaseException:
            self.close()
            raise

    def close(self):
        self.resources.close()

    def write(self, row, value):
        if not pipeline.translatable(row.unit.text):
            return
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO edits VALUES (?,?)", (row.key, value)
            )
        self.done += bool(value) - bool(row.value)
        row.value, row.issue = value, ""

    def edit(self, index, value):
        row = self.rows[index]
        if value:
            value = checked(row.unit, value, self.source, self.target)
        self.write(row, value)

    def fill(self, profile, style="natural, faithful", stop=None, report=None):
        if self.done == len(self.rows):
            raise Fault("All lines already have translations.")
        run = DraftRun(self, stop, report)
        run.state["options"]["style"] = style
        profile.validate()
        inference.check_provider(run, profile)
        try:
            pipeline.translate(run, self.docs, profile)
        except pipeline.Unresolved:
            pass
        finally:
            for error in run.state["errors"]:
                run.ids[error["unit"]].issue = error["reason"]
        return run.state

    def export(self, path, keep_source=False, report=None):
        out = Path(path).expanduser()
        dest = out.resolve()
        if (
            out.is_symlink()
            or dest.exists()
            or not dest.parent.is_dir()
            or dest.is_relative_to(self.path)
            or dest.is_relative_to(provider.home())
        ):
            raise Fault("Choose a new folder outside the input and private storage.")
        remaining = len(self.rows) - self.done
        if remaining and not keep_source:
            raise Fault(
                "Finish the missing translations or explicitly keep their originals."
            )
        if self.path.resolve() != self.path:
            raise Fault("The input location changed. Reopen the project.")
        edits = {rel: {} for rel in self.docs}
        names = {}
        for (rel, loc), row in self.by_location.items():
            value = row.value or row.unit.text
            if self.compared and row.key in self.names:
                if names.setdefault(value, row.unit.text) != row.unit.text:
                    raise Fault(
                        "Different names used in conditions need distinct translations."
                    )
            edits[rel][loc] = value
        run = DraftRun(self, report=report)
        with jobs.exclusive(
            provider.home() / ("output-" + pipeline.key(str(dest)) + ".lock")
        ):
            with games.source(self.path) as root:
                if games.manifest(root) != self.original:
                    raise Fault("The source changed. Reopen it before exporting.")
                # Archive readers may refer to files in the temporary unpack directory.
                _, docs = games.scan(root, self.encoding)
                run.publish(root, self.original, docs, edits, dest)
        return dict(output=str(dest), remaining=remaining, fonts=run.state["fonts"])


class DraftRun(jobs.Job):
    """Use the existing batch engine and checked publisher without promoting drafts."""

    reviewed_draft = True

    def __init__(self, project, stop=None, report=None):
        self.project = project
        self.id, self.p = project.id[:16], project.folder
        self.stop = stop or threading.Event()
        self.report = report
        self.ids = {}
        self.state = dict(
            input=str(project.path),
            engine=project.engine,
            language=project.source,
            options=dict(target=project.target, encoding=project.encoding, fresh=True),
            requests=0,
            input_tokens=0,
            output_tokens=0,
            estimated_usage=False,
            cost_usd=None,
            errors=[],
            stage="provider",
        )

    def check_cancel(self):
        if self.stop.is_set():
            raise jobs.Cancelled("Stopped. Saved translations are ready for review.")

    def save(self):
        if self.report:
            self.report(self.state["stage"], self.project.done, self.state["requests"])

    def ensure_provider(self, profile):
        # Discovery was completed before constructing the model-specific row keys.
        self.check_cancel()

    def analysis(self, terms, characters, group, build_keys):
        return build_keys()

    def bind_rows(self, mapped):
        self.ids.update((k, self.project.by_location[loc]) for loc, k in mapped.items())

    def saved(self, rows, fresh):
        return {k: self.ids[k].value for k in rows if self.ids[k].value}

    def store(self, k, value):
        self.project.write(self.ids[k], value)

    def invalidate(self, rel, locators):
        raise Fault(f"Could not verify edited text in {rel}. Review it and try again.")

    def promote(self):
        # Editable values must stay out of the CLI's shared translation memory.
        pass
