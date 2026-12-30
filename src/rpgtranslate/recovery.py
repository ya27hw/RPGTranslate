"""Private desktop checkpoints and the shared limit on uncertain resends.

Only the active Project owns the write lock. Its SQLite transaction saves a
translation and removes the corresponding work item together. No login helper
ever reads API keys out of a checkpoint, or replays an arbitrary command.
"""

import json
import secrets
import sqlite3
from contextlib import closing
from dataclasses import asdict, replace
from pathlib import Path

from . import pipeline, prompt_profiles, provider
from .provider import Fault

# Keep large histories, prompts, endpoint URLs and error text out of snapshots.
_FIELDS = (
    "input_tokens",
    "output_tokens",
    "pending_tokens",
    "uncertain_tokens",
    "estimated_usage",
    "cost_usd",
    "requests",
    "reset_at",
    "recovering_probe",
    "inflight_rows",
    "uncertain_rows",
    "model",
    "timings",
)
_OVERRIDES = ("batch", "concurrency", "adaptive", "model")


class Requests:
    """Methods called under the pipeline lock, before each provider dispatch."""

    def recover_requests(self):
        # Each still-running request might have reached the model. A new
        # process may resend it only if this wasn't already the recovery try.
        pending = self.state.pop("inflight_rows", {})
        if pending:
            unsure = self.state.setdefault("uncertain_rows", {})
            for key, attempt in pending.items():
                unsure[key] = max(unsure.get(key, 0), attempt)
        # Reserve interrupted calls BEFORE discovery can save a new checkpoint.
        if self.state.get("pending_tokens"):
            self.state["uncertain_tokens"] = (
                self.state.get("uncertain_tokens", 0) + self.state["pending_tokens"]
            )
            self.state.update(pending_tokens=0, estimated_usage=True)

    def can_request(self, key):
        return self.state.get("uncertain_rows", {}).get(key, 0) < 2

    def request_started(self, keys, budget):
        if any(not self.can_request(k) for k in keys):
            raise Fault(
                "Recovery attempt already used. Review the interrupted entries."
            )
        pending = self.state.setdefault("inflight_rows", {})
        uncertain = self.state.get("uncertain_rows", {})
        for k in keys:
            if k in uncertain:
                uncertain[k] = 2
            pending[k] = 2 if k in uncertain else 1

    def request_finished(self, keys, rejected=False):
        pending = self.state.get("inflight_rows", {})
        for k in keys:
            if pending.pop(k, 0) == 2 and rejected:
                # A definite refusal before processing did not spend the retry.
                self.state["uncertain_rows"][k] = 1


def install(db):
    with db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS desktop_run (slot INTEGER PRIMARY KEY CHECK(slot=1), "
            "run_id TEXT, status TEXT, config TEXT, snapshot TEXT)"
        )
        db.execute("CREATE TABLE IF NOT EXISTS desktop_pending (k TEXT PRIMARY KEY)")


def accepted(db, edits):
    """Part of Project.update_rows. Also protects explicit clears after restart."""
    db.executemany(
        "DELETE FROM desktop_pending WHERE k=?", ((r.key,) for r, _ in edits)
    )


def _record(db):
    return db.execute(
        "SELECT run_id, status, config, snapshot FROM desktop_run WHERE slot=1"
    ).fetchone()


def _check(test, reason):
    if not test:
        raise Fault("Recovery paused. " + reason)


def _signature(profile):
    return pipeline.key(asdict(profile), provider.profile_identity(profile))


def _load_config(config, draft_id):
    profile = provider.load(config["profile"])
    _check(
        pipeline.key(asdict(profile)) == config["base"],
        "The saved connection settings changed.",
    )
    selected = replace(profile, **{k: config[k] for k in _OVERRIDES}).validate()
    _check(
        _signature(selected) == config["signature"],
        "The provider, model, account or settings changed.",
    )
    style = prompt_profiles.selected_prompt(draft_id)
    _check(pipeline.key(style) == config["style"], "The selected prompt changed.")
    return selected, style


def _marker(project):
    return project.folder / "pending-run"


def pending():
    """Find eligible jobs without opening games or contacting providers."""
    result = []
    for marker in sorted((provider.home() / "drafts").glob("*/pending-run")):
        path = marker.parent / "edits.sqlite"
        if marker.is_symlink() or path.is_symlink() or not path.is_file():
            continue
        try:
            with closing(
                sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)
            ) as db:
                rec = _record(db)
                # A crash just after committing the last edit can leave a marker.
                if (
                    rec
                    and rec[1] == "running"
                    and marker.read_text() == rec[0]
                    and db.execute("SELECT 1 FROM desktop_pending LIMIT 1").fetchone()
                ):
                    result.append(path)
        except (sqlite3.Error, OSError, UnicodeError):
            continue
    return result


def open_run(descriptor):
    """Return a locked project. The caller owns it until its worker has ended."""
    from .editor import Project

    path = descriptor
    _check(
        not path.is_symlink()
        and path.name == "edits.sqlite"
        and path.resolve().parent.parent == provider.home() / "drafts",
        "The stored draft is unavailable.",
    )
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        rec = _record(db)
    _check(rec and rec[1] == "running", "This job is not active.")
    run_id, _, raw, _ = rec
    config = json.loads(raw)
    _check(
        config.get("version") == 1 and config["draft"] == path.parent.name,
        "The draft or checkpoint version changed.",
    )
    source = config["input"]
    _check(
        Path(source).resolve() == Path(source) and Path(source).exists(),
        "The original project is unavailable.",
    )
    p = Project(source, config["target"], config["source"], config["encoding"])
    try:
        _check(
            p.id == config["draft"] and p.folder == path.parent,
            "The original game changed.",
        )
        _check(
            _record(p.db) == rec and _marker(p).read_text() == run_id,
            "The job changed while connecting.",
        )
        profile, style = _load_config(config, p.id)
        keys = {k for (k,) in p.db.execute("SELECT k FROM desktop_pending")}
        _check(keys <= p.positions.keys(), "The selected text locations changed.")
        selection = {k: p.all_rows[k].revision for k in keys}
        if not selection:
            control(p, "stopped")
            raise Fault("The saved job has no pending translations.")
        return p, config["profile"], profile, selection, style, run_id
    except BaseException:
        p.close()
        raise


def control(project, status):
    if project is None:
        return
    if status not in ("running", "paused", "stopped"):
        raise ValueError("Unknown job control")
    with project.lock:
        try:
            with project.db:
                project.db.execute(
                    "UPDATE desktop_run SET status=? WHERE status IN ('running','paused')",
                    (status,),
                )
        except sqlite3.Error:
            # A full database must not turn an explicit Stop into a restart.
            if status in ("paused", "stopped"):
                _marker(project).unlink(missing_ok=True)
            raise


class Checkpoint:
    def __init__(self, job, profile, name, resume_id):
        self.job, self.project = job, job.project
        p = self.project
        style = job.state["options"]["style"]
        self.run_id = resume_id or secrets.token_hex(16)
        self.expected_model = None
        with p.lock:
            job.check_cancel()
            if resume_id:
                rec = _record(p.db)
                _check(
                    rec
                    and rec[0] == resume_id
                    and (
                        rec[1] == "running"
                        or (
                            rec[1] == "paused"
                            and hasattr(job.stop, "ready")
                            and not job.stop.ready.is_set()
                        )
                    ),
                    "Job stopped or replaced.",
                )
                config = json.loads(rec[2])
                _check(
                    config["profile"] == name
                    and _signature(profile) == config["signature"]
                    and pipeline.key(style) == config["style"],
                    "The connection or prompt changed.",
                )
                job.state.update(
                    {k: v for k, v in json.loads(rec[3]).items() if k in _FIELDS}
                )
                job.recover_requests()
                self.expected_model = job.state.get("model")
                allowed = {k for (k,) in p.db.execute("SELECT k FROM desktop_pending")}
                job.selection = {
                    k: v
                    for k, v in job.selection.items()
                    if k in allowed and p.all_rows[k].revision == v
                }
                _check(job.selection, "No work remains in the original selection.")
            else:
                try:
                    base = provider.load(name)
                except Fault:
                    # Temporary connections are usable in-session, but recovery
                    # requires an identically configured saved connection.
                    base = profile
                config = dict(
                    version=1,
                    draft=p.id,
                    input=str(p.path),
                    source=p.source,
                    target=p.target,
                    encoding=p.encoding,
                    profile=name,
                    base=pipeline.key(asdict(base)),
                    signature=_signature(profile),
                    style=pipeline.key(style),
                    **{k: getattr(profile, k) for k in _OVERRIDES},
                )
                status = (
                    "paused"
                    if hasattr(job.stop, "ready") and not job.stop.ready.is_set()
                    else "running"
                )
                with p.db:
                    p.db.execute("DELETE FROM desktop_pending")
                    p.db.executemany(
                        "INSERT INTO desktop_pending VALUES (?)",
                        (
                            (k,)
                            for k, revision in job.selection.items()
                            if p.all_rows[k].revision == revision
                        ),
                    )
                    p.db.execute(
                        "INSERT OR REPLACE INTO desktop_run VALUES(1,?,?,?,?)",
                        (self.run_id, status, json.dumps(config), "{}"),
                    )
                provider.atomic(_marker(p), self.run_id.encode())
            self.config = config

    def verify(self, profile):
        # Provider discovery may resolve an automatic model and context. Check
        # the original configuration, then separately compare the resolved model.
        _load_config(self.config, self.project.id)
        expected = self.job.state.get("model") or self.expected_model
        if expected and profile.model and expected != profile.model:
            raise Fault("Model changed. Restore the original model to continue.")

    def save(self):
        p = self.project
        state = self.job.state
        with p.lock, p.db:
            payload = json.dumps({k: state[k] for k in _FIELDS if k in state})
            p.db.execute(
                "UPDATE desktop_run SET snapshot=? WHERE run_id=?",
                (payload, self.run_id),
            )

    def finish(self, status):
        p = self.project
        with p.lock:
            with p.db:
                p.db.execute(
                    "UPDATE desktop_run SET status=? WHERE run_id=? AND status!='stopped'",
                    (status, self.run_id),
                )
            _marker(p).unlink(missing_ok=True)
