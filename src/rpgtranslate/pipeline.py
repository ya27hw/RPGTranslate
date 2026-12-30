"""Translation stages. Model replies are data. Only validated rows enter memory."""

import json
import hashlib
import threading
import time
from typing import NamedTuple
from contextlib import nullcontext
from dataclasses import replace
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from . import dialogue, fidelity, inference, text, terminology
from .provider import Fault, RateLimited, Retry, Transient, Truncated
from .scheduling import SceneQueue

TERMS = ("name", "item", "skill", "enemy", "term", "menu", "speaker", "config_option")


class PreparedBatch(NamedTuple):
    units: list
    limit: int
    messages: list
    prompt_cost: int
    context: dict


class Glossary:
    """Narrow substring searches while retaining the original prompt order."""

    def __init__(self, terms):
        self.terms = terms
        self.index = defaultdict(list)
        if len(terms) >= 128:
            for rank, (word, translation) in enumerate(terms.items()):
                # Prefer the less crowded end for terms sharing a common prefix.
                bucket = min(
                    (word[:2], word[-2:]),
                    key=lambda part: len(self.index.get(part, ())),
                )
                self.index[bucket].append((rank, word, translation))

    def matches(self, phrase):
        if not self.index:
            yield from ((k, v) for k, v in self.terms.items() if k in phrase)
            return
        parts = set(phrase)
        parts.add("")
        parts.update(phrase[i : i + 2] for i in range(len(phrase) - 1))
        hits = [
            item
            for part in parts
            for item in self.index.get(part, ())
            if item[1] in phrase
        ]
        for _, word, value in sorted(hits):
            yield word, value


def key(*items):
    return hashlib.sha256(
        json.dumps(items, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


class Unresolved(Fault):
    """Only unresolved translations, never structural failures, permit fallback."""


def translatable(value):
    return any(c.isalpha() for c in text.visible(value))


def index_rows(docs, engine, prefix, split_from=None):
    """Group identical contexts and link referenced names before translating."""
    characters = defaultdict(list)
    rows = {}
    mapped = {}
    grouped = [[], []]
    for path, doc in docs.items():
        # Supplemental plugin rows must never shift an existing draft's keys.
        original = [u for u in doc.units if not terminology.supplement(u)]
        for i, u in enumerate(doc.units):
            before = after = ""
            if i < len(original):
                before = original[i - 1].text[:180] if i else ""
                after = original[i + 1].text[:180] if i + 1 < len(original) else ""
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
            elif u.kind in ("speaker", "config_option") or u.context.startswith(
                "plugin field shop "
            ):
                ctx = ("linked label",)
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
            if u.kind == "dialogue" and k in rows and u.scene:
                previous_key = k
                k = key(k, path, u.key)
                if split_from is not None:
                    split_from[k] = previous_key
            mapped[path, u.key] = k
            if k not in rows:
                rows[k] = (u, before, after)
                grouped[int(u.kind not in TERMS)].append(k)
    # A linked actor's representative can be an Actors database record.
    # Attach input limits to that same row, keeping the old stable identifier.
    for rel, check, limit in terminology.input_checks(docs):
        k = mapped[rel, check.key]
        unit, before, after = rows[k]
        rows[k] = (
            replace(unit, name_limit=min(unit.name_limit or limit, limit)),
            before,
            after,
        )
    domains = terminology.comparison_domains(docs, mapped, engine)
    return characters, rows, mapped, grouped, domains, bool(domains)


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
    draft = getattr(job, "catalog", None)
    characters, rows, mapped, grouped, name_keys, compared = draft or index_rows(
        docs, state["engine"], prefix
    )
    if draft:
        # Drafts already have stable per-project keys. Only saved terms are
        # needed as context outside the explicit translation scope.
        grouped = [
            [k for k in group if k in job.selection or (i == 0 and job.ids[k].value)]
            for i, group in enumerate(grouped)
        ]
    if hasattr(job, "bind_rows"):
        job.bind_rows(mapped)
    results = job.saved(set(grouped[0]), config["fresh"])
    state.setdefault("uncertain_tokens", 0)
    state["uncertain_tokens"] += state.get("pending_tokens", 0)
    state["pending_tokens"] = 0
    if state["uncertain_tokens"]:
        state["estimated_usage"] = True
    previous = {e["unit"]: e for e in state.get("errors", [])}
    if draft:
        for k in job.selection:
            hint = text.repair_hint(job.ids[k].issue)
            if hint:
                previous[k] = {"last_validation": hint}
    state.setdefault("retry_counts", {})
    state.update(
        skipped=[],
        skipped_count=0,
        skipped_locations=0,
        fidelity_warnings=[],
        fidelity_warning_count=0,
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
                if terminology.collision(
                    seen, name_keys[k], rows[k][0].text, results[k]
                ):
                    del results[k]
    lock = threading.RLock()
    workers = 1 if profile.token_budget else profile.concurrency
    progress = inference.Progress(state, workers, adaptive=profile.adaptive, lock=lock)
    attempts = Counter()
    errors = {}
    locations = Counter(mapped.values())

    def check():
        job.check_cancel()
        if progress.failure is not None:
            raise progress.failure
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

    def accept(k, value, staged=None):
        with lock:
            if (
                compared
                and k in name_keys
                and any(
                    other != k
                    and terminology.clash(name_keys[other], name_keys[k])
                    and results.get(other) == value
                    and rows[other][0].text != rows[k][0].text
                    for other in name_keys
                )
            ):
                raise Retry(
                    "Choose distinct translations for different configuration options"
                    if name_keys[k] == "option"
                    else "Choose distinct translations for different actor names in event conditions"
                )
            if staged is None:
                job.store(k, value)
            else:
                staged.append((k, value))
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

    records = dialogue.load(state["input"]) if not offline else []
    scenes = None
    references = fidelity.Context(docs if not offline else {}, state["engine"])
    japanese_english = text.language(source) == "ja" and text.language(target) == "en"

    def translated_value(k):
        if draft:
            with job.project.lock:
                return job.ids[k].value
        with lock:
            return results.get(k)

    def make_request(keys, feedback, depth, lookup):
        items = []
        speakers = {}
        relevant = {}
        scene_ids = scenes.scene_ids(keys) if draft else []
        mixed = len(set(scene_ids)) > 1
        for i, k in enumerate(keys):
            u, prev, nxt = rows[k]
            if u.kind == "dialogue":
                prev, nxt = scenes.window(k, max(0, depth), lookup)
                if u.speaker and depth > 0 and not mixed:
                    samples = speakers.setdefault(u.speaker, [])
                    for line in [*prev, *nxt]:
                        if (
                            line["speaker"] == u.speaker
                            and len(samples) < 4
                            and line["source"][:160] not in samples
                        ):
                            samples.append(line["source"][:160])
            elif u.speaker and depth > 0:
                speakers[u.speaker] = characters[u.speaker]
            mask, codes = text.protect(u.text)
            hints = references.describe(u, codes, depth)
            if (
                u.state_context
                or u.context.startswith("skills /")
                or "usage_examples" in hints
            ):
                # Never borrow the previous or next record as evidence for this action.
                prev = nxt = ""
            items.append(
                dict(
                    id=i,
                    text=mask,
                    kind=u.kind,
                    speaker=dialogue.speaker_label(u)
                    if u.kind == "dialogue"
                    else u.speaker[:120],
                    context=u.context[:160],
                    before=prev,
                    after=nxt,
                    width=u.limit or profile.width,
                    **hints,
                    **(
                        {
                            "name_input": f"Use at most {u.name_limit} Latin letters, digits or spaces. The player must be able to type this exact name."
                        }
                        if u.name_limit and text.language(target) == "en"
                        else {}
                    ),
                    **(
                        {"correction": previous[k]["last_validation"]}
                        if previous.get(k, {}).get("last_validation") and not feedback
                        else {}
                    ),
                )
            )
            if mixed:
                items[-1]["scene"] = scene_ids[i]
            phrase = u.text + u.speaker
            for term, translation in glossary.matches(phrase):
                if len(relevant) >= 40:
                    break
                if japanese_english and fidelity.contextual_term(term):
                    continue
                relevant[term] = translation
        if depth >= 0:
            scenes.describe(speakers, items)
        return text.messages(items, source, target, style, relevant, speakers, feedback)

    exhausted = 0

    def prepare(keys, feedback="", previous_limit=0):
        started = time.monotonic()
        # Track only dialogue values actually used by the prepared prompt.
        context = {}

        def lookup(k):
            if k not in context:
                context[k] = translated_value(k)
            return context[k]

        units = [rows[k][0] for k in keys]
        correction = feedback or (
            "Use plain display text that survives serialization"
            if state.get("repair_attempts")
            else ""
        )
        limit = inference.output_limit(profile, units, previous_limit)
        for depth in (8, 6, 4, 3, 2, 1, 0, -1):
            check()
            context.clear()
            msg = make_request(keys, correction, depth, lookup)
            prompt_cost = inference.cost_bound(msg)
            if prompt_cost + limit <= profile.context:
                break
            if len(keys) > 1 and depth == 1:
                break
        progress.elapsed("preparation", started)
        return PreparedBatch(units, limit, msg, prompt_cost, context)

    def eligible(keys):
        remaining = []
        with lock:
            for k in keys:
                if draft and job.ids[k].revision != job.selection[k]:
                    continue
                if hasattr(job, "can_request") and not job.can_request(k):
                    if k not in errors:
                        issue(
                            k,
                            "Automatic recovery retry already used. Review this line.",
                            "recovery",
                        )
                    continue
                remaining.append(k)
        return remaining

    def batch(keys, feedback="", attempt=0, previous_limit=0, *, prepared=None):
        while True:
            check()
            current = eligible(keys)
            if not current:
                return
            try:
                return send(
                    current,
                    feedback,
                    attempt,
                    previous_limit,
                    prepared if current == keys else None,
                )
            except inference.Waiting:
                # Explicit reset signals consume no validation retry. Rebuild
                # the prompt after the wait, including any intervening edits.
                prepared = None

    def send(keys, feedback, attempt, previous_limit, prepared):
        nonlocal exhausted
        check()
        if prepared is not None:
            inference.wait_ready(job, check)
            # A previous request or manual edit may have supplied new context
            # during lookahead. Recalculate the fit if the prompt changed.
            if any(
                translated_value(k) != value for k, value in prepared.context.items()
            ):
                prepared = None
        units, limit, msg, prompt_cost, context = prepared or prepare(
            keys, feedback, previous_limit
        )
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
        staged = [] if draft else None
        with progress.slot(job) as sample:
            if draft:
                inference.wait_ready(job, check)
            check()
            # A prompt may have waited behind a reset or a reduced cap.
            if draft and (
                eligible(keys) != keys
                or any(translated_value(k) != value for k, value in context.items())
            ):
                raise inference.Waiting()
            start = time.monotonic()

            def record_attempt():
                attempts.update(keys)
                if hasattr(job, "attempts"):
                    job.attempts.update(keys)

            rejected = False
            validated = []
            validating = None
            try:
                reply = inference.request(
                    job,
                    lock,
                    client,
                    msg,
                    prompt_cost + limit,
                    record_attempt,
                    line_count=len(keys),
                    keys=keys,
                    progress=progress,
                )
                if draft:
                    job.check_cancel()
                validating = time.monotonic()
                values = text.parse_reply(reply, len(keys))
                for k, unit, value in zip(keys, units, values):
                    try:
                        if japanese_english and k not in name_keys:
                            value = references.clean(unit, value)
                        value = text.validate(
                            unit,
                            value,
                            source,
                            target,
                            unit.limit or profile.width,
                            warn_width=soft_width(unit),
                        )
                        # One focused retry when configured. A wording concern alone
                        # must never make a structurally valid line unexportable.
                        if (
                            japanese_english
                            and not attempt
                            and profile.retries
                            and (reason := fidelity.warning(unit, value))
                        ):
                            raise Retry(reason)
                        validated.append((k, unit.kind, value))
                    except Retry as exc:
                        failures[k] = str(exc)
            except Retry as exc:
                if draft:
                    job.check_cancel()
                rejected = isinstance(exc, RateLimited)
                category = (
                    "provider"
                    if isinstance(exc, Transient)
                    else "truncation"
                    if isinstance(exc, Truncated)
                    else "protocol"
                )
                failures = dict.fromkeys(keys, str(exc))
            if validating is not None:
                progress.elapsed("validation", validating)
            with lock:
                saving = time.monotonic()
                with job.project.lock if draft else nullcontext():
                    changed = (
                        scenes.groups(
                            k for k, v in context.items() if translated_value(k) != v
                        )
                        if draft
                        else set()
                    )
                    for k, kind, value in validated:
                        if draft and job.ids[k].revision != job.selection[k]:
                            continue
                        if changed and not scenes.groups([k]).isdisjoint(changed):
                            failures[k] = (
                                "Scene context changed. Translate with the updated context."
                            )
                            continue
                        try:
                            accept(k, value, staged)
                            accepted.append(kind)
                        except Retry as exc:
                            failures[k] = str(exc)
                    if staged:
                        job.store_batch(staged)
                    if not rejected and hasattr(job, "request_finished"):
                        job.request_finished(keys)
                progress.elapsed("save", saving)
                progress.observe(
                    [u.kind for u in units],
                    accepted,
                    time.monotonic() - start,
                    category == "provider",
                    sample,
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
            inference.backoff(job, profile, attempt, check=check)
            batch(keys, feedback, attempt + 1, previous_limit)
        elif (
            category == "truncation"
            and inference.output_limit(profile, units, limit) > limit
        ):
            batch(keys, feedback, attempt + 1, limit)
        elif (
            draft
            and category == "protocol"
            and len(keys) > 2
            and attempt + 1 < profile.retries
        ):
            # One malformed object should not turn a batch into dozens of
            # serial requests. Preserve a final isolated attempt for each ID.
            mid = len(keys) // 2
            reason = next(iter(failures.values()))
            batch(keys[:mid], reason, attempt + 1)
            batch(keys[mid:], reason, attempt + 1)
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
            relevant = dict(glossary.matches(unit.text + unit.speaker))
            yield key(old, relevant, characters.get(unit.speaker, []))

    for index, group in enumerate(grouped):
        glossary = Glossary(terms)
        if index and not draft:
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
        if scenes is None or (index and not draft):
            scenes = dialogue.Scenes(docs, mapped, records)
        state["stage"] = "dialogue" if index else "glossary"
        if index:
            progress.new_phase()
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
                invalid_name = (
                    unit.name_limit
                    and text.language(target) == "en"
                    and results[k] != unit.text
                    and text.keyboard_warning(results[k], unit.name_limit)
                )
                if not draft and (invalid_name or (reason and not soft_width(unit))):
                    del results[k]
            if draft and k not in job.selection:
                continue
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
        links = {}
        if not index and state["engine"] in ("mv", "mz") and not offline:
            # Only reuse exact terminology for empty slots. Explicit retranslations
            # still reach the model, and existing human edits remain independent.
            protected = {k for k in pending if draft and job.ids[k].value}
            links = terminology.reuse_plan(rows, group, pending, results, protected)
            if japanese_english:
                fidelity.rank_links(rows, pending, links)
            pending = [k for k in pending if k not in links]
        state["completed"] = len(results)
        progress.pending = Counter(rows[k][0].kind for k in pending)
        job.save()
        if pending and hasattr(job, "ensure_provider"):
            try:
                job.ensure_provider(profile)
            except Fault:
                # Desktop hints are not error records. Its saved issues already
                # live in the draft and must not be reinserted on cancellation.
                if draft:
                    raise
                # A failed discovery did not attempt any pending translations.
                state["errors"].extend(
                    e
                    for k, e in previous.items()
                    if k not in results and k not in errors
                )
                raise
        # A split scene is a dependency, not just a hint in the prompt.
        # Only the coordinator releases a continuation after its predecessor
        # and any repairs have finished. Independent scenes can still overlap.
        queue = SceneQueue(
            scenes, scenes.chunks(pending, profile.batch, pack=bool(draft))
        )
        with ThreadPoolExecutor(workers) as pool:
            active = {}
            ahead = None
            try:
                while active or queue.ready or ahead:
                    while (queue.ready or ahead) and len(active) < state[
                        "effective_concurrency"
                    ]:
                        if draft:
                            inference.wait_ready(job, check)
                        check()
                        if ahead:
                            number, chunk, prepared = ahead
                            ahead = None
                        else:
                            number, chunk = queue.take()
                            prepared = None
                        active[pool.submit(batch, chunk, prepared=prepared)] = number
                    if not active:
                        continue
                    if (
                        draft
                        and queue.ready
                        and not ahead
                        and not any(f.done() for f in active)
                    ):
                        # One lookahead only. Do not acquire a slot, reserve
                        # tokens or start a request until a worker is free.
                        inference.wait_ready(job, check)
                        number, chunk = queue.take()
                        ahead = number, chunk, prepare(chunk)
                    done, _ = wait(active, return_when=FIRST_COMPLETED)
                    for future in done:
                        future.result()
                        queue.finish(active.pop(future))
            except BaseException as exc:
                progress.abort(exc)
                raise
        check()
        while links:
            # If an anchor fails, request a single replacement per family.
            # Each pass consumes at least one row per remaining family.
            staged = [] if draft else None
            retry = {}
            following = {}
            for k, main in links.items():
                if draft:
                    job.wait_ready()
                check()
                value = translated_value(main)
                if value:
                    unit = rows[k][0]
                    try:
                        value = fidelity.adapt_rank(rows[main][0], value, unit)
                        if value is None:
                            raise Retry("Cannot safely derive this skill rank")
                        mask, codes = text.protect(value)
                        if codes != text.protect(unit.text)[1]:
                            raise Retry("Stored label has different controls")
                        checked = text.validate(
                            unit, mask, source, target, unit.limit or profile.width
                        )
                        accept(k, checked, staged)
                        continue
                    except Retry:
                        pass
                if main in retry:
                    following[k] = retry[main]
                else:
                    retry[main] = k
            if staged:
                job.wait_ready()
                job.store_batch(staged)
            progress.pending.update(rows[k][0].kind for k in retry.values())
            for chunk in scenes.chunks(
                list(retry.values()), profile.batch, pack=bool(draft)
            ):
                if draft:
                    job.wait_ready()
                if hasattr(job, "ensure_provider"):
                    job.ensure_provider(profile)
                batch(chunk)
            links = following
        if draft:
            job.save()
        if index == 0:
            for k in group:
                value = translated_value(k)
                if value and translatable(rows[k][0].text):
                    terms.setdefault(rows[k][0].text, value)
            state["glossary_size"] = len(terms)

    if draft:
        # The editable project validates widths in its view and exports from
        # saved edits. Do not rebuild a second, unused game-sized change map.
        return
    for k, value in results.items():
        unit = rows[k][0]
        if japanese_english and (reason := fidelity.warning(unit, value)):
            state["fidelity_warnings"].append(
                dict(unit=k, reason=reason, locations=locations[k])
            )
        if soft_width(unit) and (reason := text.overflow(unit, value, profile.width)):
            state["width_warnings"].append(
                dict(unit=k, reason=reason, locations=locations[k])
            )
    state["fidelity_warning_count"] = len(state["fidelity_warnings"])
    state["width_warning_count"] = len(state["width_warnings"])
    state["warning_count"] = (
        len(state.get("warnings", []))
        + state["width_warning_count"]
        + state["fidelity_warning_count"]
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
                if terminology.collision(seen, name_keys[k], rows[k][0].text, name):
                    raise Fault(
                        "Source fallback would change a name or option comparison"
                    )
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
