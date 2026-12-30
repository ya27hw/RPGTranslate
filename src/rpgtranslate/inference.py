"""Bounded completion requests, usage reservations and progress estimates."""

from collections import Counter, defaultdict, deque
from contextlib import contextmanager
from dataclasses import replace
from threading import Condition
import time

from .provider import Fault, RateLimited, Retry, RunControl, Transient
from .scheduling import Adaptive


def cost_bound(messages):
    # Conservative byte ceiling for prompt and chat framing.
    return 100 + sum(len(m["content"].encode()) for m in messages)


def backoff(job, profile, attempt, *, check=None):
    check = check or job.check_cancel
    remaining = min(30, profile.backoff * 2**attempt)
    while remaining > 0:
        check()
        time.sleep(min(remaining, 0.25))
        remaining -= 0.25


def wait_ready(job, check=None):
    """A paused run must still notice stop or another worker's hard failure."""
    check = check or job.check_cancel
    control = getattr(job, "stop", None)
    if isinstance(control, RunControl):
        while not control.ready.wait(0.2):
            check()
    elif hasattr(job, "wait_ready"):
        job.wait_ready()
    check()


def wait_for_reset(job):
    """Also used on restart, before provider discovery sends any requests."""
    state = job.state
    while state.get("reset_at"):
        job.check_cancel()
        remaining = state["reset_at"] - time.time()
        if remaining > 0:
            time.sleep(min(remaining, 0.25))
            continue
        wait_ready(job)
        state.update(
            reset_at=None,
            recovering_probe=True,
            speed_reason="Checking provider after reset",
        )
        job.save()


def check_provider(job, profile):
    attempt = 0
    while True:
        wait_for_reset(job)
        wait_ready(job)
        try:
            if hasattr(job, "verify_binding"):
                job.verify_binding(profile)
            return profile.check_model()
        except Transient as exc:
            if isinstance(exc, RateLimited) and (exc.reset_at or 0) > time.time():
                job.state.update(
                    reset_at=exc.reset_at,
                    speed_reason="Waiting for provider reset",
                    effective_concurrency=1,
                    eta_seconds=None,
                )
                job.save()
                continue
            if attempt == profile.retries:
                raise
            backoff(job, profile, attempt)
            attempt += 1


def output_limit(profile, units, previous=0):
    ceiling = profile.context // 2
    if not profile.auto_tokens:
        return min(ceiling, profile.max_tokens)
    # A reply contains translated strings and short numeric keys, not the prompt.
    # The estimate only controls completion space. Never discount prompt bytes.
    estimate = sum(max(48, len(u.text.encode()) + 24) for u in units)
    return min(ceiling, 131072, max(profile.max_tokens, estimate, 2 * previous))


class Progress:
    """Track recent request time per kind, including failed attempts and retries."""

    def __init__(self, state, limit, *, adaptive=False, lock=None):
        self.state = state
        self.limit = limit
        self.tuner = Adaptive(limit) if adaptive else None
        self.samples = defaultdict(lambda: deque(maxlen=16))
        self.pending = Counter()
        self.pressure = 0
        self.healthy = 0
        self.active = 0
        self.gate = Condition(lock)
        self.failure = None
        self.started = time.monotonic()
        self.saved = 0
        state.update(
            effective_concurrency=1 if adaptive else limit,
            throughput_degraded=False,
            eta_seconds=None,
            saved_per_minute=None,
            speed_samples=[],
            speed_reason=self.tuner.reason if adaptive else "Manual limit",
            timings=dict(preparation=0.0, provider=0.0, validation=0.0, save=0.0),
        )
        if state.get("reset_at") or state.get("recovering_probe"):
            self.defer(state.get("reset_at") or time.time())

    def new_phase(self):
        # A glossary of short labels is not a representative dialogue sample.
        if (
            self.tuner
            and not self.state.get("reset_at")
            and not self.state.get("recovering_probe")
        ):
            self.tuner = Adaptive(self.limit)
            self.state.update(effective_concurrency=1, speed_reason=self.tuner.reason)

    def elapsed(self, phase, started):
        with self.gate:
            self.state["timings"][phase] += time.monotonic() - started

    def abort(self, error):
        with self.gate:
            if self.failure is None:
                self.failure = error
            self.gate.notify_all()

    def defer(self, at):
        """A reset applies to the whole run. An older reply cannot shorten it."""
        with self.gate:
            self.state.update(
                reset_at=max(at, self.state.get("reset_at") or 0),
                recovering_probe=True,
                effective_concurrency=1,
                eta_seconds=None,
                speed_reason="Waiting for provider reset",
            )
            self.healthy = 0
            self.pressure = 6
            if self.tuner:
                self.tuner.pressure("Checking provider after reset", reset=True)
            self.gate.notify_all()

    def check_dispatch(self, job):
        """Run again under the request reservation lock after acquiring a slot."""
        if self.failure is not None:
            raise self.failure
        job.check_cancel()
        if self.state.get("reset_at"):
            raise Waiting()

    @contextmanager
    def slot(self, job):
        with self.gate:
            while True:
                if self.failure is not None:
                    raise self.failure
                job.check_cancel()
                at = self.state.get("reset_at") or 0
                delay = at - time.time()
                if delay <= 0 and self.active < self.state["effective_concurrency"]:
                    if at:
                        self.state.update(
                            reset_at=None, speed_reason="Checking provider after reset"
                        )
                    break
                self.gate.wait(min(0.25, delay) if delay > 0 else 0.25)
            self.active += 1
            sample = self.tuner.start(time.monotonic()) if self.tuner else None
        try:
            yield sample
        except Waiting:
            raise
        except BaseException as exc:
            self.abort(exc)
            raise
        finally:
            with self.gate:
                self.active -= 1
                self.gate.notify_all()

    def observe(self, kinds, accepted, seconds, transient=False, sample=None):
        state = self.state
        now = time.monotonic()
        self.saved += len(accepted)
        if now > self.started:
            state["saved_per_minute"] = round(self.saved * 60 / (now - self.started), 2)
        with self.gate:
            if state.get("reset_at"):
                # A concurrent success may still save its translations, but
                # can't clear a cooldown or count as a post-reset probe.
                pass
            elif transient:
                self.pressure = 6
                self.healthy = 0
                state["effective_concurrency"] = max(
                    1, state["effective_concurrency"] // 2
                )
                state["speed_reason"] = "Temporary provider pressure"
                if self.tuner:
                    self.tuner.pressure(state["speed_reason"])
                self.gate.notify_all()
            else:
                if accepted:
                    state["recovering_probe"] = False
                    self.healthy += 1
                    self.pressure = max(0, self.pressure - 1)
                if self.tuner:
                    report = self.tuner.observe(sample, now, len(kinds), len(accepted))
                    if report:
                        state["speed_samples"] = (state["speed_samples"] + [report])[
                            -32:
                        ]
                    state.update(
                        effective_concurrency=self.tuner.current,
                        speed_reason=self.tuner.reason,
                    )
                elif self.healthy >= 6:
                    self.healthy = 0
                    state["effective_concurrency"] = min(
                        self.limit, state["effective_concurrency"] + 1
                    )
                    state["speed_reason"] = (
                        "Manual limit"
                        if state["effective_concurrency"] == self.limit
                        else "Recovering after provider pressure"
                    )
                self.gate.notify_all()
        self.pending.subtract(accepted)
        for kind, count in Counter(kinds).items():
            self.samples[kind].append(
                (seconds * count / len(kinds), accepted.count(kind))
            )
        seconds_left = 0
        degraded = bool(self.pressure)
        ready = state["stage"] == "dialogue"
        rates = {}
        for kind, left in self.pending.items():
            if left <= 0:
                continue
            samples = list(self.samples[kind])
            total = sum(s for s, _ in samples)
            done = sum(n for _, n in samples)
            if len(samples) < 2 or not done or not total:
                ready = False
                continue
            rates[kind] = round(done / total, 3)
            seconds_left += left * total / done
            if len(samples) >= 6:
                prev, recent = samples[:-3], samples[-3:]
                degraded |= sum(t for t, _ in recent) * sum(
                    n for _, n in prev
                ) > 2 * sum(t for t, _ in prev) * sum(n for _, n in recent)
        state["throughput_degraded"] = degraded
        state["units_per_worker_second"] = rates
        state["eta_seconds"] = (
            round(seconds_left / state["effective_concurrency"])
            if ready and not degraded
            else None
        )


class Waiting(Exception):
    """Another worker received a reset signal just before dispatch."""


def request(
    job,
    lock,
    profile,
    messages,
    budget,
    record_attempt,
    *,
    line_count=0,
    keys=(),
    progress=None,
):
    state = job.state
    accounted = False

    def account(usage, messages, reply):
        nonlocal accounted
        estimated = not isinstance(usage, dict) or not all(
            type(usage.get(t)) is int and usage[t] >= 0
            for t in ("prompt_tokens", "completion_tokens")
        )
        if estimated:
            usage = dict(
                prompt_tokens=cost_bound(messages),
                completion_tokens=len(reply.encode()),
            )
        with lock:
            accounted = True
            state["pending_tokens"] -= budget
            state["estimated_usage"] |= estimated
            state["input_tokens"] += usage["prompt_tokens"]
            state["output_tokens"] += usage["completion_tokens"]
            if profile.input_price is not None and profile.output_price is not None:
                state["cost_usd"] = (
                    state["input_tokens"] * profile.input_price
                    + state["output_tokens"] * profile.output_price
                ) / 1e6
            job.save()

    with lock:
        if progress:
            progress.check_dispatch(job)
        if hasattr(job, "verify_binding"):
            job.verify_binding(profile)
        if profile.token_budget and (
            state["pending_tokens"]
            + state["uncertain_tokens"]
            + budget
            + state["input_tokens"]
            + state["output_tokens"]
            > profile.token_budget
        ):
            raise Fault("Token budget exhausted or reserved by active requests")
        record_attempt()
        state["pending_tokens"] += budget
        state["requests"] += 1
        if keys and hasattr(job, "request_started"):
            job.request_started(keys, budget)
        job.save()
    started = time.monotonic()
    try:
        control = getattr(profile, "_control", None)
        if line_count and control is not None:
            with control.translation_request(line_count):
                return profile.complete(messages, account)
        return profile.complete(messages, account)
    except RateLimited as exc:
        # A timed gateway failure can arrive after the model ran. Only a
        # definite refusal refunds the allowance and any recovery retry.
        with lock:
            if not accounted:
                state["pending_tokens"] -= budget
                if not exc.rejected:
                    state["uncertain_tokens"] += budget
                    state["estimated_usage"] = True
                accounted = True
            deferred = progress and (exc.reset_at or 0) > time.time()
            if deferred:
                progress.defer(exc.reset_at)
                retries = state["retry_counts"]
                retries["provider"] = 1 + retries.get("provider", 0)
            if keys and hasattr(job, "request_finished"):
                job.request_finished(keys, rejected=exc.rejected)
            job.save()
        if deferred:
            raise Waiting() from None
        raise
    except Retry:
        raise
    except BaseException as exc:
        if progress:
            progress.abort(exc)
        raise
    finally:
        if progress:
            progress.elapsed("provider", started)
        if not accounted:
            with lock:
                state["pending_tokens"] -= budget
                state["uncertain_tokens"] += budget
                state["estimated_usage"] = True
                job.save()


def for_attempt(profile, limit, attempt):
    # Each request has its own options and finish reason, even with parallel workers.
    temp = profile.temperature
    if attempt:
        temp = max(temp, min(0.8, temp + 0.2 * attempt))
    client = replace(profile, max_tokens=limit, temperature=temp)
    if hasattr(profile, "_control"):
        client._control = profile._control
    return client
