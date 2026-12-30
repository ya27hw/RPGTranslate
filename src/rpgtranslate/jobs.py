"""Crash-safe checkpoints and private content-addressed translation memory."""

import json
import os
import secrets
import shutil
import sqlite3
import time
import tempfile
import re
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit
from . import games, inference, text, pipeline, publication, provider, recovery
from .provider import Fault, atomic, home, load, state_path


class BadSerialization(Fault):
    pass


class Cancelled(Fault):
    pass


@contextmanager
def exclusive(path):
    with path.open("a+b") as f:
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Fault("Job or destination is busy") from None
        yield


def read(p):
    return json.loads(p.read_text("utf-8"))


def write(p, value):
    atomic(p, json.dumps(value, ensure_ascii=False).encode())


def path_for(jid):
    if not re.fullmatch("[a-f0-9]{16}", jid):
        raise Fault("Invalid job ID")
    return home() / jid


def summary(state):
    minimal = (
        "id",
        "status",
        "stage",
        "profile",
        "engine",
        "model",
        "language",
        "target",
        "units",
        "unique",
        "completed",
        "eta_seconds",
        "output",
        "error",
        "input_tokens",
        "output_tokens",
        "estimated_usage",
        "uncertain_tokens",
        "pending_tokens",
        "cost_usd",
        "requests",
        "validated",
        "updated",
        "unchanged_text",
        "warning_count",
        "width_warning_count",
        "fidelity_warning_count",
        "skipped_count",
        "skipped_locations",
        "throughput_degraded",
        "effective_concurrency",
        "speed_reason",
        "saved_per_minute",
        "timings",
        "reset_at",
        "pass_number",
        "stop_reason",
    )
    result = {k: state[k] for k in minimal if k in state}
    if state.get("status") == "running" or (
        state.get("status") == "queued" and time.time() - state["updated"] > 60
    ):
        try:
            with exclusive(path_for(state["id"]) / "lock"):
                result["status"] = "interrupted"
        except Fault:
            pass
    if result.get("status") != "running":
        result["eta_seconds"] = None
    elif state.get("pending_tokens") and time.time() - state["updated"] > 60:
        result.update(eta_seconds=None, throughput_degraded=True)
    errors = state.get("errors", [])
    result["error_summary"] = dict(Counter(e["reason"] for e in errors))
    result["error_classes"] = dict(Counter(e.get("class", "unknown") for e in errors))
    left = max(0, state.get("unique", 0) - state.get("completed", 0))
    result["unresolved"] = left
    blocked = left if result["status"] in ("failed", "cancelled", "interrupted") else 0
    result["export_blocked_by"] = blocked
    if blocked:
        result["export_status"] = f"Export blocked by {blocked} " + (
            "unit" if blocked == 1 else "units"
        )
    return result


def report(jid, include_source=False):
    state = get(jid)
    state.update(summary(state))
    state["playability"] = "untested"
    state["coverage_scope"] = "recognized text locations only"
    state["configured_model"] = state.get("configured_model") or "auto"
    # Keep the endpoint binding in the private job, never print an API path or secret.
    binding = state.pop("endpoint", None)
    for key in ("provider_identity", "inflight_rows", "uncertain_rows"):
        state.pop(key, None)
    state["endpoint_profile"] = state["profile"]
    try:
        cfg = load(state["profile"])
        if binding == pipeline.key(cfg.url, cfg.key_env, cfg.strata_profile):
            url = urlsplit(cfg.url)
            # Omit private route segments, credentials and instance configuration.
            state["endpoint"] = f"{url.scheme}://{url.netloc}"
    except (ValueError, OSError, TypeError):
        pass  # A removed profile must not prevent reading the job.
    if include_source:
        sidecar = path_for(jid) / "error-sources.json"
        excerpts = read(sidecar) if sidecar.exists() else {}
        for entry in state["errors"] + state.get("skipped", []):
            if entry["unit"] in excerpts:
                entry["source_excerpt"] = excerpts[entry["unit"]]
    return state


def create(src, out, profile, **opts):
    src = Path(src).expanduser().resolve(strict=True)
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9-]{0,29}", opts["target"]):
        raise Fault("Use a language code or name")
    jid = secrets.token_hex(8)
    out = (
        Path(out).expanduser()
        if out
        else src.with_name(src.stem + "-" + opts["target"] + "-" + jid)
    )
    dest = out.resolve()
    if (
        out.is_symlink()
        or dest.exists()
        or dest.is_relative_to(src)
        or state_path().is_relative_to(src)
    ):
        raise Fault(
            "Choose a new destination outside the original game and keep state separate"
        )
    if not dest.parent.is_dir():
        raise Fault("Destination parent does not exist")
    if dest.is_relative_to(home()):
        raise Fault("Destination cannot be in the private job store")
    cfg = load(profile)
    p = path_for(jid)
    p.mkdir(mode=0o700)
    state = dict(
        id=jid,
        status="queued",
        profile=profile,
        endpoint=pipeline.key(cfg.url, cfg.key_env, cfg.strata_profile),
        configured_model=cfg.model,
        token_budget=cfg.token_budget,
        input=str(src),
        destination=str(dest),
        target=opts["target"],
        options=opts,
        requests=0,
        input_tokens=0,
        output_tokens=0,
        estimated_usage=False,
        cost_usd=None,
        updated=time.time(),
        errors=[],
    )
    write(p / "job.json", state)
    return jid


def get(jid):
    return read(path_for(jid) / "job.json")


def queue(jid):
    """Reserve a background run before the CLI can report a successful submission."""
    path = path_for(jid)
    with exclusive(path / "lock"):
        state = get(jid)
        if state["status"] in ("complete", "partial"):
            validate(jid)
            return summary(state)
        if recently_queued(state):
            raise Fault("Background worker is already queued")
        (path / "cancel").unlink(missing_ok=True)
        state.update(
            status="queued",
            stage="queued",
            worker_pending=True,
            error=None,
            stop_reason=None,
            updated=time.time(),
        )
        write(path / "job.json", state)


def recently_queued(state):
    return (
        state["status"] == "queued"
        and state.get("worker_pending")
        and time.time() - state["updated"] <= 60
    )


def cancel(jid):
    state = get(jid)
    if state["status"] in ("complete", "partial", "failed", "cancelled"):
        return summary(state)
    p = path_for(jid)
    (p / "cancel").touch()
    try:
        with exclusive(p / "lock"):
            state = get(jid)
            if state["status"] in ("running", "queued"):
                state.update(status="cancelled", updated=time.time())
                write(p / "job.json", state)
            return summary(state)
    except Fault:
        pass
    return dict(id=jid, status="cancellation requested")


def validate(jid):
    p = path_for(jid)
    state = get(jid)
    if "output" not in state:
        raise Fault("No published output")
    out = Path(state["output"])
    if (
        not out.is_dir()
        or out.is_symlink()
        or read(p / "expected.json")
        != games.manifest(out, legacy=state.get("manifest_version", 1) == 1)
    ):
        raise Fault("Output inventory or contents changed")
    return dict(
        id=jid,
        validated=True,
        check="full inventory and SHA-256 against readback",
        output=str(out),
        playability="untested",
        status=state["status"],
        skipped_count=state.get("skipped_count", 0),
    )


class Job(recovery.Requests):
    def __init__(self, jid):
        self.p = path_for(jid)
        self.id = jid
        self.db = None

    def save(self):
        self.state["updated"] = time.time()
        write(self.p / "job.json", self.state)

    def check_cancel(self):
        if (self.p / "cancel").exists():
            raise Cancelled("Cancelled at checkpoint")

    def analysis(self, terms, characters, group, build_keys):
        path = self.p / "analysis.json"
        signature = pipeline.key(
            "analysis-v1", self.state["signature"], terms, characters, group
        )
        if path.exists() and self.state.get("analysis_signature") == signature:
            try:
                cached = read(path)
                if pipeline.key(cached) == self.state.get("analysis_digest"):
                    self.state["analysis_cached"] = True
                    return cached["keys"]
            except (ValueError, KeyError, OSError):
                pass
        data = dict(glossary=terms, characters=characters, keys=list(build_keys()))
        write(path, data)
        self.state.update(
            analysis_cached=False,
            analysis_signature=signature,
            analysis_digest=pipeline.key(data),
        )
        return data["keys"]

    def verify_binding(self, profile):
        s = self.state
        current = load(s["profile"])
        binding = provider.profile_identity(current)
        if s.get("provider_identity", binding) != binding:
            raise Fault("Provider or login changed. Restore the original connection.")
        if s.get("model") and profile.model not in (s["model"], s["configured_model"]):
            raise Fault("Model changed. Restore the original model.")
        s["provider_identity"] = binding

    def ensure_provider(self, profile):
        if self.provider_checked:
            return
        s = self.state
        stage = s["stage"]
        s["stage"] = "provider"
        self.verify_binding(profile)
        self.save()
        profile.model = s["configured_model"]
        inference.check_provider(self, profile)
        if s.get("model", profile.model) != profile.model:
            raise Fault("Model changed. Restore the original model or start a new job")
        s.update(stage=stage, model=profile.model, context=profile.context)
        self.provider_checked = True
        self.save()

    def saved(self, rows, fresh):
        if self.db:
            self.db.close()
        self.db = sqlite3.connect(
            home() / "memory.sqlite", timeout=30, check_same_thread=False
        )
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS memory (scope TEXT, k TEXT, v TEXT, PRIMARY KEY(scope,k))"
        )
        results = {}
        for scope in [self.id] if fresh else ["shared", self.id]:
            for k, v in self.db.execute(
                "SELECT k,v FROM memory WHERE scope=?", (scope,)
            ):
                if k in rows:
                    results[k] = v
        return results

    def store(self, k, value):
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO memory VALUES(?,?,?)", (self.id, k, value)
            )

    def promote(self):
        # Other jobs can only see values after adapter readback.
        with self.db:
            self.db.executemany(
                "INSERT OR REPLACE INTO memory SELECT 'shared',k,v FROM memory WHERE scope=? AND k=?",
                ((self.id, k) for k in set(self.locations.values())),
            )

    def invalidate(self, rel, locators):
        keys = [
            self.locations[rel, loc] for loc in locators if (rel, loc) in self.locations
        ]
        if not keys:
            raise Fault(f"Structural mismatch in {rel}")
        with self.db:
            self.db.executemany(
                "DELETE FROM memory WHERE k=? AND scope IN (?, 'shared')",
                [(k, self.id) for k in keys],
            )
        self.state["errors"] = [
            dict(unit=k, reason="Serialized value did not survive readback")
            for k in keys[:100]
        ]
        self.state["completed"] = max(0, self.state["completed"] - len(set(keys)))
        raise BadSerialization(
            f"Invalidated {len(keys)} values in {rel} after failed serialization"
        )

    def run(
        self,
        initial=False,
        *,
        max_passes=1,
        stall_exit=2,
        on_unresolved="fail",
        offline=False,
        repair=False,
        concurrency=None,
    ):
        with exclusive(self.p / "lock"):
            self.state = s = get(self.id)
            if s["status"] in ("complete", "partial"):
                validate(self.id)
                return summary(s)
            if not initial:
                if recently_queued(s):
                    raise Fault("Background worker is already queued")
                (self.p / "cancel").unlink(missing_ok=True)
            s.pop("worker_pending", None)
            self.recover_requests()
            self.provider_checked = False
            self.max_passes = max_passes
            self.stall_exit = stall_exit
            self.allow_partial = on_unresolved == "keep-source"
            self.offline = offline
            self.concurrency = concurrency
            self.attempts = Counter()
            self.excerpts = {}
            before = s.get("completed", 0)
            errors_before = len(s["errors"])
            s.update(
                status="running",
                stage="detect",
                error=None,
                eta_seconds=None,
                pass_number=0,
                on_unresolved=on_unresolved,
                stop_reason=None,
            )
            self.save()
            try:
                self.check_cancel()
                try:
                    self.process()
                except BadSerialization:
                    if offline:
                        raise
                    s["repair_attempts"] = s.get("repair_attempts", 0) + 1
                    self.save()
                    self.process()
                s.update(
                    status="partial" if s.get("skipped_count") else "complete",
                    stage="exported",
                    validated=True,
                    output=s["destination"],
                )
            except (KeyboardInterrupt, Cancelled):
                s.update(status="cancelled", error="Cancelled. Resume to continue")
            except Exception as e:
                s.update(status="failed", error=describe(e))
            finally:
                if self.db:
                    self.db.close()
                s["eta_seconds"] = None
                if self.excerpts or not s["errors"]:
                    write(
                        self.p / "error-sources.json",
                        {
                            e["unit"]: self.excerpts[e["unit"]]
                            for e in s["errors"]
                            if e["unit"] in self.excerpts
                        },
                    )
                self.save()
            result = summary(s)
            if repair:
                result.update(
                    before=before,
                    after=s.get("completed", 0),
                    error_delta=len(s["errors"]) - errors_before,
                    passes=s["pass_number"],
                    attempts=dict(self.attempts),
                )
            return result

    def translate(self, docs, profile):
        s = self.state
        stalls = 0
        for number in range(1, self.max_passes + 1):
            self.check_cancel()
            before = s.get("completed", 0)
            s["pass_number"] = number
            try:
                return pipeline.translate(
                    self,
                    docs,
                    profile,
                    offline=self.offline,
                    allow_partial=self.allow_partial and number == self.max_passes,
                )
            except pipeline.Unresolved:
                stalls = stalls + 1 if s["completed"] <= before else 0
                if stalls >= self.stall_exit or number == self.max_passes:
                    s["stop_reason"] = (
                        "stalled" if stalls >= self.stall_exit else "max_passes"
                    )
                    if self.allow_partial:
                        return pipeline.translate(
                            self, docs, profile, offline=True, allow_partial=True
                        )
                    raise
                if any(e["class"] == "provider" for e in s["errors"]):
                    inference.backoff(self, profile, number - 1)

    def process(self):
        s = self.state
        opts = s["options"]
        dest = Path(s["destination"])
        src = Path(s["input"])
        if (
            dest.resolve() != dest
            or src.resolve() != src
            or state_path().is_relative_to(src)
            or dest.is_relative_to(src)
        ):
            raise Fault("Source or output path changed")
        with exclusive(home() / ("output-" + pipeline.key(str(dest)) + ".lock")):
            if dest.exists():
                if (self.p / "expected.json").exists() and games.manifest(dest) == read(
                    self.p / "expected.json"
                ):
                    return
                raise Fault("Destination exists. Refusing to overwrite")
            with games.source(src) as root:
                original = games.manifest(root)
                s["manifest_version"] = 2
                signature = pipeline.key(original)
                if s.get("signature", signature) != signature:
                    raise Fault("Source changed. Start a new job")
                s["signature"] = signature
                info, docs = games.scan(root, opts["encoding"])
                s.update(info, warning_count=len(info["warnings"]), stage="analyze")
                if not s["units"]:
                    raise Fault("No editable units found")
                if s["units"] > 1000000:
                    raise Fault("Too many units")
                if not s.get("language"):
                    s["language"] = opts["source"] or text.detect(
                        games.language_sample(docs)
                    )
                self.save()
                profile = load(s["profile"])
                if not self.offline:
                    if s.get("token_budget", profile.token_budget) != profile.token_budget:
                        raise Fault("Job token budget changed. Restore the original budget.")
                    s["token_budget"] = profile.token_budget
                if self.concurrency is not None:
                    profile.concurrency = self.concurrency
                    profile.validate()
                anchor = pipeline.key(
                    profile.url, profile.key_env, profile.strata_profile
                )
                if (
                    s.get("endpoint", anchor) != anchor
                    or s.get("configured_model", profile.model) != profile.model
                ):
                    raise Fault("Profile endpoint changed. Start a new job")
                s["endpoint"] = anchor
                s.setdefault("configured_model", profile.model)
                if s.get("model"):
                    # Build the exact original keys before any provider access.
                    # Discover again only when sending new text to a model.
                    profile.model = s["model"]
                    if self.provider_checked:
                        profile.context = s["context"]
                elif self.offline:
                    raise Fault("No saved model for offline export")
                else:
                    self.ensure_provider(profile)
                edits = self.translate(docs, profile)
                self.publish(root, original, docs, edits, dest)

    def publish(self, root, original, docs, edits, dest):
        """Stage a separate copy, reparse edits and compare the full inventory."""
        s = self.state
        opts = s["options"]
        self.check_cancel()
        s["stage"] = "inject"
        self.save()
        with tempfile.TemporaryDirectory(
            prefix=".rpgtranslate-" + self.id + "-", dir=dest.parent
        ) as tmp:
            stage = Path(tmp) / "copy"
            shutil.copytree(root, stage, symlinks=True)
            if games.manifest(stage) != original:
                raise Fault("Input changed during copy")
            expected = original.copy()
            keyboard = publication.keyboard_file(
                s["engine"], opts["target"], docs, edits
            )
            for rel, doc in docs.items():
                self.check_cancel()
                changes = edits.get(rel, {})
                try:
                    data = publication.render(
                        doc, changes, keyboard=rel == keyboard, target=opts["target"]
                    )
                    if data is None:
                        continue
                except (ValueError, UnicodeError):
                    self.invalidate(rel, changes)
                f = stage / rel
                f.write_bytes(data)
                expected[rel] = games.digest(f)
            s["stage"] = "verify"
            self.save()
            if games.manifest(stage) != expected or games.manifest(root) != original:
                raise Fault("Original or output integrity failure")
            codecs = (
                {rel: d.units[0].encoding for rel, d in docs.items() if d.units}
                if s["engine"] in ("2000", "2003")
                else None
            )
            info2, readback = games.scan(stage, opts["encoding"], codecs=codecs)
            if info2["engine"] != s["engine"] or set(docs) != set(readback):
                raise Fault("Engine or data files changed")
            for rel, doc in readback.items():
                actual = {u.key: u.text for u in doc.units}
                planned = publication.expected(
                    docs[rel], edits.get(rel, {}), target=opts["target"]
                )
                if actual != planned:
                    bad = [loc for loc, v in planned.items() if actual.get(loc) != v]
                    self.invalidate(rel, bad or planned)
            s["fonts"] = text.font_check(
                stage,
                "".join(
                    text.visible(v)
                    for changes in edits.values()
                    for v in changes.values()
                ),
            )
            s["validation"] = (
                "Reopened every edited format and verified output file hashes"
            )
            self.save()
            write(self.p / "expected.json", expected)
            self.check_cancel()
            self.promote()
            if dest.exists() or dest.is_symlink():
                raise Fault("Output appeared during export")
            stage.rename(dest)


def describe(exc):
    if isinstance(exc, Fault):
        return str(exc)[:300]
    if isinstance(exc, UnicodeError):
        return "Text encoding error. Check the source code page"
    if isinstance(exc, ValueError):
        return str(exc)[:240]
    if isinstance(exc, OSError):
        return f"Filesystem or dependency error ({exc.errno})"
    return f"Operation failed ({type(exc).__name__})"
