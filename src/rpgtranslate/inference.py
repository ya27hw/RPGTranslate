"""Bounded completion requests, usage reservations and progress estimates."""

from collections import Counter, defaultdict, deque
from contextlib import contextmanager
from dataclasses import replace
from threading import Condition
import time

from .provider import Fault, Transient


def cost_bound(messages):
    # Conservative byte ceiling for prompt and chat framing.
    return 100 + sum(len(m["content"].encode()) for m in messages)


def backoff(job, profile, attempt):
    remaining = min(30, profile.backoff * 2**attempt)
    while remaining > 0:
        job.check_cancel()
        time.sleep(min(remaining, 0.25))
        remaining -= 0.25


def check_provider(job, profile):
    for attempt in range(profile.retries + 1):
        job.check_cancel()
        try:
            return profile.check_model()
        except Transient:
            if attempt == profile.retries:
                raise
            backoff(job, profile, attempt)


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

    def __init__(self, state, limit):
        self.state = state
        self.limit = limit
        self.samples = defaultdict(lambda: deque(maxlen=16))
        self.pending = Counter()
        self.pressure = 0
        self.healthy = 0
        self.active = 0
        self.gate = Condition()
        state.update(
            effective_concurrency=limit, throughput_degraded=False, eta_seconds=None
        )

    @contextmanager
    def slot(self, job):
        with self.gate:
            while self.active >= self.state["effective_concurrency"]:
                job.check_cancel()
                self.gate.wait(0.25)
            job.check_cancel()
            self.active += 1
        try:
            yield
        finally:
            with self.gate:
                self.active -= 1
                self.gate.notify_all()

    def observe(self, kinds, accepted, seconds, transient=False):
        state = self.state
        with self.gate:
            if transient:
                self.pressure = 6
                self.healthy = 0
                state["effective_concurrency"] = max(
                    1, state["effective_concurrency"] // 2
                )
            elif accepted:
                self.healthy += 1
                self.pressure = max(0, self.pressure - 1)
                if self.healthy >= 6:
                    self.healthy = 0
                    state["effective_concurrency"] = min(
                        self.limit, state["effective_concurrency"] + 1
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


def request(job, lock, profile, messages, budget, record_attempt):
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
        job.save()
    try:
        return profile.complete(messages, account)
    finally:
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
    return replace(profile, max_tokens=limit, temperature=temp)
