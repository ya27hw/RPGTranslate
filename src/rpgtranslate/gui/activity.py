"""Read-only, nonblocking telemetry for explicitly configured local Strata instances."""

import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from urllib.parse import urlsplit

from PySide6.QtCore import QTimer


def sample(profile):
    """Return aggregate activity only. Never attribute a shared GPU to one run."""
    if not profile.strata_profile or urlsplit(profile.url).hostname not in (
        "localhost",
        "127.0.0.1",
        "::1",
    ):
        return None
    response = (
        replace(profile, timeout=min(profile.timeout, 1.5))
        .validate()
        .request("/telemetry")
    )
    model = response.get("model")
    unloaded = response.get("loaded") is False or (
        isinstance(model, dict) and model.get("loaded") is False
    )
    work = response.get("work")
    if not isinstance(work, dict):
        work = {}
    active, queued = work.get("active"), work.get("queued")
    if not all(type(v) is int and 0 <= v < 10**7 for v in (active, queued)):
        return (False, "Strata (shared)  ·  No model loaded") if unloaded else None
    busy = bool(active or queued or work.get("admission_reserved"))
    state = "Busy" if busy else "Idle"
    parts = ["Strata (shared)", "No model loaded" if unloaded else state]
    if busy:
        parts.extend((f"{active} active", f"{queued} queued"))
        speed = (response.get("rates") or {}).get("answer_tok_s")
        if type(speed) in (int, float) and 0 < speed < 1e8:
            parts.append(f"{speed:.1f} tok/s")
        elif any(
            isinstance(row, dict) and row.get("state") == "reading"
            for row in (work.get("requests") or [])
        ):
            parts.append("Reading prompt")
    devices = response.get("devices") or []
    if isinstance(devices, list) and len(devices) == 1 and isinstance(devices[0], dict):
        util = devices[0].get("util")
        if type(util) in (int, float) and 0 <= util <= 100:
            parts.append(f"GPU {util:.0f}%")
    return busy, "  ·  ".join(parts)


class ServerWatch:
    """At most one short request in flight, even on an unresponsive host."""

    def __init__(self, window):
        self.window = window
        self.executor = ThreadPoolExecutor(1, thread_name_prefix="strata-status")
        self.timer = QTimer(window)
        self.timer.setInterval(180)
        self.timer.timeout.connect(self.poll)
        self.future = None
        self.profile = None
        self.summary = ""

    def reset(self):
        self.timer.stop()
        if self.future is not None:
            self.future.cancel()
        self.future = None
        self.profile = None
        self.summary = ""
        if self.window.project:
            self.window.server_status.hide()

    def start(self, profile):
        self.reset()
        if not profile.strata_profile:
            return
        self.profile = profile
        self.deadline = None
        self.next_check = time.monotonic() + 0.5
        self.timer.start()

    def finish(self, observe):
        if not self.profile:
            return
        profile = self.profile
        self.reset()
        if observe:
            self.start(profile)
            self.deadline = time.monotonic() + 180
            self.display("Stopped locally  ·  Checking shared Strata activity…")

    def display(self, summary):
        self.summary = summary
        w = self.window
        w.server_status.setText(summary)
        w.server_status.setToolTip(
            summary + "\nServer-wide activity includes other clients."
        )
        w.server_status.show()
        if w.monitor and w.monitor.isVisible() and w.stats:
            w.update_monitor()

    def poll(self):
        if self.deadline is None and not self.window.stats.get("requests"):
            return  # Discovery alone cannot start a translation.
        now = time.monotonic()
        if self.future is not None:
            if not self.future.done():
                return
            try:
                reading = self.future.result()
            except Exception:
                reading = None
            self.future = None
            if reading is None:
                self.display("Strata activity unavailable")
                self.timer.stop()
                return
            busy, summary = reading
            if self.deadline and (not busy or now >= self.deadline):
                self.display("After stop  ·  " + summary + "  ·  Last sample")
                self.timer.stop()
                return
            self.display(summary)
            self.next_check = now + 1.5
        if now >= self.next_check:
            self.future = self.executor.submit(sample, self.profile)

    def close(self):
        self.reset()
        self.executor.shutdown(wait=False, cancel_futures=True)
