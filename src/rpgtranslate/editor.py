"""Editable, local drafts. Only an explicit export can publish a copy."""

import csv
import tempfile
import hashlib
import re
import sqlite3
import threading
from contextlib import ExitStack
from dataclasses import dataclass, field, replace
from pathlib import Path

from . import (
    cast_analysis,
    games,
    inference,
    jobs,
    pipeline,
    provider,
    publication,
    recovery,
    terminology,
    text,
)
from .base import Unit
from .provider import Fault


@dataclass
class Row:
    key: str
    unit: Unit
    places: list = field(default_factory=list)
    value: str = ""
    issue: str = ""
    revision: int = 0
    flagged: bool = False
    term_warning: str = ""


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
            sample = games.language_sample(self.docs) if not source else ""
            self.source = source or text.detect(sample)
        self.dialogue_count = sum(
            u.kind == "dialogue" for doc in self.docs.values() for u in doc.units
        )
        self.engine = self.info["engine"]
        split_from = {}
        self.catalog = pipeline.index_rows(
            self.docs, self.engine, "draft-v1", split_from
        )
        _, groups, locations, _, self.names, self.compared = self.catalog
        self.lock = threading.RLock()
        self.changed = set()
        self.all_rows = {k: Row(k, u) for k, (u, _, _) in groups.items()}
        self.by_location = {loc: self.all_rows[k] for loc, k in locations.items()}
        for loc, row in self.by_location.items():
            row.places.append(loc)
        self.rows = [
            r for r in self.all_rows.values() if pipeline.translatable(r.unit.text)
        ]
        self.positions = {row.key: i for i, row in enumerate(self.rows)}
        if not self.rows:
            raise Fault("No translatable text was found in this project.")
        self.id = pipeline.key(
            str(self.path), self.original, self.source, target, encoding
        )
        drafts = provider.home() / "drafts"
        if (
            not source
            and not (drafts / self.id).exists()
            and re.search("[ｦ-ﾟ・]", sample)
        ):
            # Preserve access to drafts created before language detection improved.
            old_source = text.detect(sample, legacy=True)
            old_id = pipeline.key(
                str(self.path), self.original, old_source, target, encoding
            )
            if (drafts / old_id / "edits.sqlite").is_file():
                self.source, self.id = old_source, old_id
        self.folder = drafts / self.id
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.resources = ExitStack()
        try:
            self.resources.enter_context(jobs.exclusive(self.folder / "lock"))
            self.db = sqlite3.connect(
                self.folder / "edits.sqlite", check_same_thread=False
            )
            self.resources.callback(self.db.close)
            recovery.install(self.db)
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS edits (k TEXT PRIMARY KEY, v TEXT)"
            )
            # Copy previously shared edits once, before independent occurrences diverge.
            if split_from:
                with self.db:
                    self.db.execute(
                        "CREATE TABLE IF NOT EXISTS split_rows (k TEXT PRIMARY KEY)"
                    )
                    for new, old in split_from.items():
                        if self.db.execute(
                            "INSERT OR IGNORE INTO split_rows VALUES (?)", (new,)
                        ).rowcount:
                            self.db.execute(
                                "INSERT OR IGNORE INTO edits SELECT ?,v FROM edits WHERE k=?",
                                (new, old),
                            )
            for k, value in self.db.execute("SELECT k,v FROM edits"):
                if k in self.all_rows:
                    self.all_rows[k].value = value
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS issues (k TEXT PRIMARY KEY, reason TEXT)"
            )
            for k, reason in self.db.execute("SELECT k,reason FROM issues"):
                if k in self.all_rows:
                    self.all_rows[k].issue = reason
            self.db.execute("CREATE TABLE IF NOT EXISTS flags (k TEXT PRIMARY KEY)")
            for (k,) in self.db.execute("SELECT k FROM flags"):
                if k in self.all_rows:
                    self.all_rows[k].flagged = True
            self.done = sum(bool(r.value) for r in self.rows)
            self.term_groups = {}
            if self.engine in ("mv", "mz"):
                for row in self.rows:
                    family = terminology.family(row.unit)
                    if family:
                        self.term_groups.setdefault(family, []).append(row)
                self._review_terms(self.term_groups)
                self.changed.clear()
        except BaseException:
            self.close()
            raise

    def close(self):
        self.resources.close()

    def flag(self, index):
        with self.lock:
            row = self.rows[index]
            with self.db:
                self.db.execute(
                    "DELETE FROM flags WHERE k=?"
                    if row.flagged
                    else "INSERT OR IGNORE INTO flags VALUES (?)",
                    (row.key,),
                )
            row.flagged = not row.flagged
            self.changed.add(index)

    def _review_terms(self, groups):
        for family in groups:
            rows = self.term_groups.get(family, ())
            if len(rows) < 2:
                continue
            conflict = len({r.value for r in rows if r.value}) > 1
            for row in rows:
                warning = (
                    "Check inconsistent translations of this term"
                    if conflict and row.value
                    else ""
                )
                if row.term_warning != warning:
                    row.term_warning = warning
                    self.changed.add(self.positions[row.key])

    def update_rows(self, edits):
        """Apply a validated batch atomically, then publish it to the view."""
        if not edits:
            return
        with self.lock:
            with self.db:
                recovery.accepted(self.db, edits)
                self.db.executemany(
                    "INSERT OR REPLACE INTO edits VALUES (?,?)",
                    [(row.key, value) for row, value in edits],
                )
                self.db.executemany(
                    "DELETE FROM issues WHERE k=?",
                    [(row.key,) for row, _ in edits if row.issue],
                )
            for row, value in edits:
                self.done += bool(value) - bool(row.value)
                row.value, row.issue = value, ""
                row.revision += 1
                self.changed.add(self.positions[row.key])
            if self.term_groups:
                self._review_terms({terminology.family(row.unit) for row, _ in edits})

    def take_changes(self):
        with self.lock:
            changes, self.changed = self.changed, set()
            return changes

    def edit(self, index, value):
        row = self.rows[index]
        if value:
            value = checked(row.unit, value, self.source, self.target)
        self.update_rows([(row, value)])

    def fill(
        self,
        profile,
        style="natural, faithful",
        stop=None,
        report=None,
        *,
        selection=None,
        snapshots=None,
        analysis_only=False,
        profile_name=None,
        resume_id=None,
    ):
        # Capture revision numbers before dispatch in the GUI. A user's edit or
        # deliberate clear invalidates any older response for that same row.
        if analysis_only and not self.dialogue_count:
            raise Fault("No dialogue found to analyze.")
        if selection is None:
            selection = {r.key: r.revision for r in self.rows if not r.value}
        if not selection and not analysis_only:
            raise Fault("All lines already have translations.")
        run = DraftRun(self, stop, report)
        run.selection = selection
        run.snapshots = snapshots
        run.state["options"]["style"] = style
        profile = replace(profile).validate()
        if isinstance(stop, provider.RunControl):
            profile._control = stop
        if resume_id and (not profile_name or analysis_only):
            raise Fault("Recovery needs the original saved translation profile.")
        if profile_name and not analysis_only:
            run.checkpoint = recovery.Checkpoint(run, profile, profile_name, resume_id)
        outcome = "attention"
        try:
            inference.check_provider(run, profile)
            if run.checkpoint and run.checkpoint.expected_model:
                run.verify_binding(profile)
            run.state["model"] = profile.model
            if analysis_only:
                cast_analysis.analyze(run, profile)
                return run.state
            pipeline.translate(run, self.docs, profile)
            outcome = "complete" if not run.state["errors"] else "attention"
        except pipeline.Unresolved:
            pass
        except Fault:
            run.check_cancel()
            raise
        finally:
            run.save_issues()
            if run.checkpoint:
                run.checkpoint.save()
                run.checkpoint.finish("stopped" if run.stop.is_set() else outcome)
        return run.state

    def export_csv(self, path):
        dest = Path(path).absolute()
        if dest.is_symlink() or any(
            dest.resolve().is_relative_to(root.resolve())
            for root in (self.path, provider.home())
        ):
            raise Fault("Choose a file outside the game and private state folders.")
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", dir=dest.parent, delete=False
        ) as stream:
            temp = Path(stream.name)
            try:
                writer = csv.writer(stream)
                writer.writerow(
                    (
                        "original",
                        "translated",
                        "file",
                        "location",
                        "kind",
                        "status",
                        "issue",
                        "flagged",
                    )
                )
                with self.lock:
                    for (rel, loc), row in self.by_location.items():
                        status = (
                            "translated"
                            if row.value
                            else ("missing" if row.key in self.positions else "skipped")
                        )
                        writer.writerow(
                            (
                                row.unit.text,
                                row.value,
                                rel,
                                loc,
                                row.unit.kind,
                                status,
                                row.issue
                                or row.term_warning
                                or text.quality_warning(row.unit, row.value),
                                row.flagged,
                            )
                        )
                stream.close()
                temp.replace(dest)
            finally:
                temp.unlink(missing_ok=True)

    def reset_translations(self):
        with self.lock:
            self.update_rows([(row, "") for row in self.rows if row.value or row.issue])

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
        edits = self._edits()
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
            # Confirm the published path still matches the exact bytes read back
            # during staging. A successful write alone does not imply a patch.
            result = self._check_copy(dest, jobs.read(self.folder / "expected.json"))
        return dict(result, fonts=run.state["fonts"])

    def _edits(self):
        edits = {rel: {} for rel in self.docs}
        names = {}
        for (rel, loc), row in self.by_location.items():
            value = row.value or row.unit.text
            if self.compared and row.key in self.names:
                domain = self.names[row.key]
                if terminology.collision(names, domain, row.unit.text, value):
                    raise Fault(
                        "Different configuration options need distinct translations."
                        if domain == "option"
                        else "Different names used in conditions need distinct translations."
                    )
            edits[rel][loc] = value
        return edits

    def verify(self, path):
        """Reconstruct the expected output from this draft, independent of export history."""
        selected = Path(path).expanduser()
        dest = selected.resolve()
        if (
            selected.is_symlink()
            or not dest.is_dir()
            or dest.is_relative_to(self.path)
            or self.path.is_relative_to(dest)
            or dest.is_relative_to(provider.home())
            or provider.home().is_relative_to(dest)
        ):
            raise Fault(
                "Choose the exported game folder, separate from your original and private drafts."
            )
        edits = self._edits()
        expected = self.original.copy()
        # Refresh archive-backed documents whose renderer needs the temporary files.
        with games.source(self.path) as root:
            if games.manifest(root) != self.original:
                raise Fault("The source changed. Reopen it before checking this copy.")
            _, docs = games.scan(root, self.encoding)
            keyboard = publication.keyboard_file(self.engine, self.target, docs, edits)
            for rel, doc in docs.items():
                data = publication.render(
                    doc, edits[rel], keyboard=rel == keyboard, target=self.target
                )
                if data is not None:
                    expected[rel] = hashlib.sha256(data).hexdigest()
        return self._check_copy(dest, expected)

    def _check_copy(self, dest, expected):
        if dest.is_symlink() or not dest.is_dir():
            raise Fault("The output folder is missing or was replaced.")
        actual = games.manifest(dest)
        remaining = len(self.rows) - self.done
        differences = sorted(
            k
            for k in actual.keys() | expected.keys()
            if actual.get(k) != expected.get(k)
        )
        if actual == self.original:
            status = "unchanged"
        elif differences:
            status = "mismatch"
        else:
            status = "partial" if remaining else "verified"
        changed = (
            sum(bool(r.value) and r.value != r.unit.text for r in self.rows)
            if status in ("partial", "verified")
            else 0
        )
        return dict(
            output=str(dest),
            patch=status,
            remaining=remaining,
            changed=changed,
            differences=differences,
        )


class DraftRun(jobs.Job):
    """Use the existing batch engine and checked publisher without promoting drafts."""

    reviewed_draft = True

    def __init__(self, project, stop=None, report=None):
        self.project = project
        self.id, self.p = project.id[:16], project.folder
        self.stop = stop or threading.Event()
        self.report = report
        self.catalog = project.catalog
        self.ids = project.all_rows
        self.snapshots = None
        self.selection = {}
        self.saved_count = 0
        self.reported_errors = 0
        self.saved_errors = 0
        self.checkpoint = None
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

    def wait_ready(self):
        if isinstance(self.stop, provider.RunControl):
            self.stop.ready.wait()
        self.check_cancel()

    def save(self):
        if self.checkpoint:
            self.checkpoint.save()
        if self.snapshots:
            self.save_issues()
            state = self.state
            self.snapshots(
                dict(
                    stage=state["stage"],
                    analyzed=state.get("analyzed", 0),
                    requests=state["requests"],
                    saved=self.saved_count,
                    errors=self.saved_errors,
                    retries=sum(state.get("retry_counts", {}).values()),
                    concurrency=state.get("effective_concurrency", 1),
                    eta=state.get("eta_seconds"),
                    model=state.get("model", ""),
                    tokens=state["output_tokens"],
                    estimated=state["estimated_usage"],
                    degraded=state.get("throughput_degraded", False),
                    reset_at=state.get("reset_at"),
                    speed_reason=state.get("speed_reason", ""),
                    saved_per_minute=state.get("saved_per_minute", 0),
                    timings=dict(state.get("timings", {})),
                )
            )
        if self.report:
            self.report(self.state["stage"], self.project.done, self.state["requests"])

    def ensure_provider(self, profile):
        # Discovery was completed before constructing the model-specific row keys.
        self.check_cancel()

    def verify_binding(self, profile):
        if self.checkpoint:
            self.checkpoint.verify(profile)

    def saved(self, rows, fresh):
        return {
            k: self.ids[k].value
            for k in rows
            if k not in self.selection and self.ids[k].value
        }

    def store(self, k, value):
        # The publisher also binds nonverbal units, which are not editable.
        if k in self.selection:
            self.store_batch([(k, value)])

    def store_batch(self, values):
        with self.project.lock:
            self.check_cancel()
            edits = [
                (self.ids[k], value)
                for k, value in values
                if self.selection.get(k) == self.ids[k].revision
            ]
            self.project.update_rows(edits)
            self.saved_count += len(edits)

    def save_issues(self):
        errors = self.state["errors"][self.reported_errors :]
        if not errors:
            return
        p = self.project
        with p.lock:
            issues = [
                (e["unit"], e["reason"])
                for e in errors
                if self.selection.get(e["unit"]) == self.ids[e["unit"]].revision
            ]
            with p.db:
                p.db.executemany("INSERT OR REPLACE INTO issues VALUES (?,?)", issues)
            for k, reason in issues:
                self.ids[k].issue = reason
                p.changed.add(p.positions[k])
            self.reported_errors += len(errors)
            self.saved_errors += len(issues)

    def invalidate(self, rel, locators):
        raise Fault(f"Could not verify edited text in {rel}. Review it and try again.")

    def promote(self):
        # Editable values must stay out of the CLI's shared translation memory.
        pass
