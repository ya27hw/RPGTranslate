"""Translation stages. Model replies are data. Only validated rows enter memory."""

import json
import hashlib
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from . import inference, text
from .provider import Fault, Retry, Transient, Truncated

TERMS = ("name", "item", "skill", "enemy", "term", "menu")


def key(*items):
    return hashlib.sha256(
        json.dumps(items, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


class Unresolved(Fault):
    """Only unresolved translations, never structural failures, permit fallback."""


def translatable(value):
    return any(c.isalpha() for c in text.visible(value))


def index_rows(docs, engine, prefix):
    """Group identical contexts and link referenced names before translating."""
    characters = defaultdict(list)
    rows = {}
    mapped = {}
    grouped = [[], []]
    name_keys = set()
    compared = any(
        "Actor names are compared" in warning
        for doc in docs.values()
        for warning in doc.warnings
    )
    for path, doc in docs.items():
        for i, u in enumerate(doc.units):
            before = doc.units[i - 1].text[:180] if i else ""
            after = doc.units[i + 1].text[:180] if i + 1 < len(doc.units) else ""
            if u.speaker and len(characters[u.speaker]) < 4:
                characters[u.speaker].append(u.text[:160])
            ctx = (path, u.context, u.speaker, before, after, u.encoding, u.limit)
            linked = u.kind == "name" and (
                engine in ("2000", "2003")
                or not (
                    u.context.endswith("/displayName")
                    or u.context.endswith("@display_name")
                )
            )
            if linked:
                ctx = ("linked actor name",)
            elif u.kind == "dialogue":
                ctx = (
                    path,
                    u.context.rsplit("/list/", 1)[0],
                    u.speaker,
                    before,
                    after,
                    u.encoding,
                    u.limit,
                )
            k = key(prefix, u.kind, ctx, u.text)
            if linked:
                name_keys.add(k)
            mapped[path, u.key] = k
            if k not in rows:
                rows[k] = (u, before, after)
                grouped[int(u.kind not in TERMS)].append(k)
    return characters, rows, mapped, grouped, name_keys, compared


def translate(job, docs, profile, *, offline=False, allow_partial=False):
    state = job.state
    config = state["options"]
    source = state["language"]
    target = config["target"]
    style = config["style"]
    terms = {}
    prefix = (
        state["input"],
        state["engine"],
        profile.url,
        profile.model,
        source,
        target,
        style,
        profile.width,
        "v2",
    )
    characters, rows, mapped, grouped, name_keys, compared = index_rows(
        docs, state["engine"], prefix
    )
    if hasattr(job, "bind_rows"):
        job.bind_rows(mapped)
    results = job.saved(set(grouped[0]), config["fresh"])
    state.setdefault("uncertain_tokens", 0)
    state["uncertain_tokens"] += state.get("pending_tokens", 0)
    state["pending_tokens"] = 0
    if state["uncertain_tokens"]:
        state["estimated_usage"] = True
    previous = {e["unit"]: e for e in state.get("errors", [])}
    state.setdefault("retry_counts", {})
    state.update(
        skipped=[],
        skipped_count=0,
        skipped_locations=0,
        width_warnings=[],
        width_warning_count=0,
        unique=len(rows),
        completed=len(results),
        errors=[],
        characters=len(characters),
        unchanged_nonverbal=0,
    )
    if compared:
        # Historical shared entries may predate an added name comparison.
        seen = {}
        for k in grouped[0]:
            if k in name_keys and k in results:
                if results[k] in seen and seen[results[k]] != rows[k][0].text:
                    del results[k]
                else:
                    seen[results[k]] = rows[k][0].text
    lock = threading.Lock()
    workers = 1 if profile.token_budget else profile.concurrency
    progress = inference.Progress(state, workers)
    attempts = Counter()
    errors = {}
    locations = Counter(mapped.values())

    def check():
        job.check_cancel()
        if state.get("stop_reason") == "provider_unavailable":
            raise Fault(
                "Provider unavailable after three exhausted batches. Resume when the endpoint recovers"
            )

    def soft_width(unit):
        return (
            state["engine"] in ("mv", "mz")
            and unit.kind == "dialogue"
            and not unit.limit
            and not unit.context.startswith("script ")
            and not config.get("strict_width")
        )

    def accept(k, value):
        with lock:
            if (
                compared
                and k in name_keys
                and any(
                    other != k
                    and results.get(other) == value
                    and rows[other][0].text != rows[k][0].text
                    for other in name_keys
                )
            ):
                raise Retry(
                    "Choose distinct translations for different actor names in event conditions"
                )
            job.store(k, value)
            results[k] = value
            state["completed"] = len(results)

    def issue(k, reason, category, finish=None):
        u = rows[k][0]
        with lock:
            prior = previous.get(k, {})
            entry = {
                "unit": k,
                "kind": u.kind,
                "class": category,
                "reason": reason,
                "limit": u.limit or profile.width,
                "limit_origin": "unit.limit" if u.limit else "profile.width",
                "attempts": prior.get("attempts", 0) + attempts[k],
                "finish_reason": finish,
                "locations": locations[k],
            }
            if category == "validation":
                entry["last_validation"] = reason
            elif prior.get("last_validation"):
                entry["last_validation"] = prior["last_validation"]
            errors[k] = entry
            state["errors"].append(entry)
            if hasattr(job, "excerpts"):
                job.excerpts[k] = u.text[:160]

    def make_request(keys, feedback):
        items = []
        speakers = {}
        relevant = {}
        for i, k in enumerate(keys):
            u, prev, nxt = rows[k]
            if u.speaker:
                speakers[u.speaker] = characters[u.speaker]
            mask, _ = text.protect(u.text)
            items.append(
                dict(
                    id=i,
                    text=mask,
                    kind=u.kind,
                    speaker=u.speaker[:120],
                    context=u.context[:160],
                    before=prev,
                    after=nxt,
                    width=u.limit or profile.width,
                    **(
                        {"correction": previous[k]["last_validation"]}
                        if previous.get(k, {}).get("last_validation") and not feedback
                        else {}
                    ),
                )
            )
            for term, translation in terms.items():
                if term in u.text + u.speaker and len(relevant) < 40:
                    relevant[term] = translation
        return text.messages(items, source, target, style, relevant, speakers, feedback)

    exhausted = 0

    def batch(keys, feedback="", attempt=0, previous_limit=0):
        nonlocal exhausted
        check()
        units = [rows[k][0] for k in keys]
        msg = make_request(
            keys,
            feedback
            or (
                "Use plain display text that survives serialization"
                if state.get("repair_attempts")
                else ""
            ),
        )
        limit = inference.output_limit(profile, units, previous_limit)
        prompt_cost = inference.cost_bound(msg)
        if prompt_cost + limit > profile.context:
            if len(keys) > 1:
                mid = len(keys) // 2
                batch(keys[:mid], feedback, attempt)
                batch(keys[mid:], feedback, attempt)
                return
            limit = profile.context - prompt_cost
            if limit < 32:
                issue(keys[0], "Unit exceeds context window", "context")
                return
        old_attempts = max(previous.get(k, {}).get("attempts", 0) for k in keys)
        client = inference.for_attempt(profile, limit, attempt + old_attempts)
        failures = {}
        accepted = []
        category = "validation"
        with progress.slot(job):
            check()
            start = time.monotonic()

            def record_attempt():
                attempts.update(keys)
                if hasattr(job, "attempts"):
                    job.attempts.update(keys)

            try:
                reply = inference.request(
                    job, lock, client, msg, prompt_cost + limit, record_attempt
                )
                values = text.parse_reply(reply, len(keys))
                for k, unit, value in zip(keys, units, values):
                    try:
                        value = text.validate(
                            unit,
                            value,
                            source,
                            target,
                            unit.limit or profile.width,
                            warn_width=soft_width(unit),
                        )
                        accept(k, value)
                        accepted.append(unit.kind)
                    except Retry as exc:
                        failures[k] = str(exc)
            except Retry as exc:
                category = (
                    "provider"
                    if isinstance(exc, Transient)
                    else "truncation"
                    if isinstance(exc, Truncated)
                    else "protocol"
                )
                failures = dict.fromkeys(keys, str(exc))
            with lock:
                progress.observe(
                    [u.kind for u in units],
                    accepted,
                    time.monotonic() - start,
                    category == "provider",
                )
                if category != "provider":
                    exhausted = 0
                elif attempt == profile.retries:
                    exhausted += 1
                    if exhausted >= 3:
                        state["stop_reason"] = "provider_unavailable"
                if failures and attempt < profile.retries:
                    retries = state["retry_counts"]
                    retries[category] = retries.get(category, 0) + 1
                job.save()
        if not failures:
            return
        finish = getattr(client, "finish_reason", None)
        if attempt >= profile.retries:
            for k, reason in failures.items():
                issue(k, reason, category, finish)
            with lock:
                job.save()
            return
        if category == "provider":
            inference.backoff(job, profile, attempt)
            batch(keys, feedback, attempt + 1, previous_limit)
        elif (
            category == "truncation"
            and inference.output_limit(profile, units, limit) > limit
        ):
            batch(keys, feedback, attempt + 1, limit)
        else:
            # Never guess which translation belongs to a missing or duplicate ID.
            # Retry only rejected rows, each with its own concrete correction.
            for k, reason in failures.items():
                with lock:
                    if category == "validation":
                        previous[k] = previous.get(k, {}) | {"last_validation": reason}
                batch([k], reason, attempt + 1)

    def build_keys():
        for old in grouped[1]:
            unit = rows[old][0]
            relevant = {t: v for t, v in terms.items() if t in unit.text + unit.speaker}
            yield key(old, relevant, characters.get(unit.speaker, []))

    for index, group in enumerate(grouped):
        if index:
            # Retain rc1 row keys. The analysis cache only avoids re-matching
            # every glossary term against every line on subsequent passes.
            updated = dict(
                zip(
                    group,
                    job.analysis(terms, characters, group, build_keys),
                    strict=True,
                )
            )
            for old, new in updated.items():
                rows[new] = rows.pop(old)
            group = list(updated.values())
            mapped = {loc: updated.get(k, k) for loc, k in mapped.items()}
            locations = Counter(mapped.values())
            if hasattr(job, "bind_rows"):
                job.bind_rows(mapped)
            results.update(job.saved(set(group), config["fresh"]))
        state["stage"] = "dialogue" if index else "glossary"
        pending = []
        for k in group:
            check()
            unit = rows[k][0]
            if not translatable(unit.text):
                state["unchanged_nonverbal"] += 1
                if k not in results:
                    accept(k, unit.text)
                continue
            if k in results:
                reason = text.overflow(unit, results[k], unit.limit or profile.width)
                if (
                    reason
                    and not soft_width(unit)
                    and not getattr(job, "reviewed_draft", False)
                ):
                    del results[k]
            if k not in results:
                if offline:
                    old = previous.get(k, {})
                    issue(
                        k,
                        old.get("reason", "No saved translation"),
                        old.get("class", "pending"),
                        old.get("finish_reason"),
                    )
                    continue
                try:
                    text.protect(unit.text)
                except Retry as exc:
                    issue(k, str(exc), "validation")
                    continue
                pending.append(k)
        state["completed"] = len(results)
        progress.pending = Counter(rows[k][0].kind for k in pending)
        job.save()
        if pending and hasattr(job, "ensure_provider"):
            try:
                job.ensure_provider(profile)
            except Fault:
                # A failed discovery did not attempt any pending translations.
                state["errors"].extend(
                    e
                    for k, e in previous.items()
                    if k not in results and k not in errors
                )
                raise
        with ThreadPoolExecutor(workers) as pool:
            active = set()
            for start in range(0, len(pending), profile.batch):
                check()
                active.add(pool.submit(batch, pending[start : start + profile.batch]))
                if len(active) >= workers:
                    done, active = wait(active, return_when=FIRST_COMPLETED)
                    for future in done:
                        future.result()
            for future in active:
                future.result()
        check()
        if index == 0:
            for k in group:
                if k in results and translatable(rows[k][0].text):
                    terms.setdefault(rows[k][0].text, results[k])
            state["glossary_size"] = len(terms)

    for k, value in results.items():
        unit = rows[k][0]
        if soft_width(unit) and (reason := text.overflow(unit, value, profile.width)):
            state["width_warnings"].append(
                dict(unit=k, reason=reason, locations=locations[k])
            )
    state["width_warning_count"] = len(state["width_warnings"])
    state["warning_count"] = (
        len(state.get("warnings", [])) + state["width_warning_count"]
    )
    if errors and not allow_partial:
        raise Unresolved(
            f"Export blocked by {len(errors)} units. Repair or export with --on-unresolved keep-source"
        )
    if errors:
        if compared:
            seen = {}
            for k in name_keys:
                name = results.get(k, rows[k][0].text)
                if name in seen and seen[name] != rows[k][0].text:
                    raise Fault("Source fallback would change an actor name comparison")
                seen[name] = rows[k][0].text
        state["skipped"] = list(errors.values())
        state["skipped_count"] = len(errors)
        state["skipped_locations"] = sum(locations[k] for k in errors)
    changes = defaultdict(dict)
    for (path, locator), k in mapped.items():
        changes[path][locator] = results.get(k, rows[k][0].text)
    state["unchanged_text"] = sum(
        translatable(rows[k][0].text) and value == rows[k][0].text
        for k, value in results.items()
    )
    # Unresolved originals must never become shared translation memory.
    job.locations = {loc: k for loc, k in mapped.items() if k in results}
    return changes
