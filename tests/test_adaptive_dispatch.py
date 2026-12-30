"""Offline examples for adaptive scheduling and provider reset coordination."""

import json
import os
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from rpgtranslate import dialogue, editor, inference, jobs, provider
from rpgtranslate.scheduling import Adaptive, SceneQueue


class Capacity(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        self.tuner = Adaptive(4)

    def window(self, rate, accepted=10):
        """Complete two waves of ten-row requests at a supplied aggregate rate."""
        t = self.tuner
        count = 2 * t.current
        for _ in range(count):
            sample = t.start(self.now)
            self.now += accepted * 60 / rate
            report = t.observe(sample, self.now, 10, accepted)
        self.assertEqual(report["saved_per_minute"], rate)

    def test_probe_then_hold_at_highest_reliable_rate(self):
        self.window(60)
        self.assertEqual(self.tuner.current, 1)
        self.window(60)
        self.assertEqual(self.tuner.current, 2)
        self.window(117)
        self.assertEqual(self.tuner.current, 2)
        self.window(114)
        self.assertEqual(self.tuner.current, 3)
        self.window(90)
        self.assertEqual(self.tuner.current, 2)
        self.assertIn("gain", self.tuner.reason)
        for _ in range(6):
            self.window(117)
            self.assertEqual(self.tuner.current, 2)

    def test_rejection_pressure_even_when_raw_rate_improves(self):
        for _ in range(2):
            self.window(60)
        self.assertEqual(self.tuner.current, 2)
        self.window(90, accepted=8)
        self.assertEqual(self.tuner.current, 1)
        self.assertIn("Validation", self.tuner.reason)

    def test_slowdown_at_stable_setting_without_http_errors(self):
        self.tuner = Adaptive(2)
        for speed in [60, 60, 100, 100]:
            self.window(speed)
        self.assertEqual(self.tuner.current, 2)
        self.window(47)
        self.window(49)
        self.assertEqual(self.tuner.current, 1)

    def test_probe_respects_cap_and_drops_late_samples(self):
        for rate in [60, 60, 120, 120, 180, 180, 240, 240, 240, 240]:
            self.window(rate)
        self.assertEqual(self.tuner.current, 4)
        old = self.tuner.start(self.now)
        self.tuner.pressure("Throttled")
        self.assertEqual(self.tuner.current, 2)
        self.tuner.start(self.now)
        self.assertIsNone(self.tuner.observe(old, self.now + 3, 10, 10))
        self.assertEqual(self.tuner.completed, 0)

    def test_dependencies_of_a_mixed_batch_are_all_required(self):
        scenes = dialogue.Scenes({}, {}, [])
        first, second = [], []
        scenes.positions = dict(
            a=(first, 0), b=(second, 0), c=(first, 1), d=(second, 1)
        )
        queue = SceneQueue(scenes, [["a"], ["b"], ["c", "d"], ["other"]])
        self.assertEqual(queue.take()[0], 0)
        self.assertEqual(queue.take()[0], 1)
        queue.finish(1)
        self.assertEqual(queue.take()[0], 3)
        self.assertEqual(queue.ready, [])
        queue.finish(0)
        self.assertEqual(queue.take()[0], 2)

    def test_model_discovery_waits_for_deadline_without_using_retries(self):
        clock = [1000.0]

        def advance(seconds):
            clock[0] += seconds

        job = Mock(state=dict(reset_at=1001.0))
        seen = []

        def probe():
            seen.append(clock[0])
            if len(seen) == 1:
                raise provider.RateLimited(reset_at=clock[0] + 7200)
            return "selected"

        profile = SimpleNamespace(check_model=probe, retries=0)
        with patch.object(
            inference, "time", SimpleNamespace(time=lambda: clock[0], sleep=advance)
        ):
            self.assertEqual(inference.check_provider(job, profile), "selected")
        self.assertEqual(seen, [1001, 8201])
        self.assertIsNone(job.state["reset_at"])
        self.assertTrue(job.state["recovering_probe"])
        self.assertEqual(job.verify_binding.call_count, 2)

    def test_stop_while_already_paused_at_restart_never_contacts_provider(self):
        for deadline in (None, time.time() - 1):
            control = provider.RunControl()
            control.ready.clear()
            job = Mock(state={"reset_at": deadline}, stop=control)
            profile = Mock()
            waiting = threading.Event()
            wait = control.ready.wait

            def pause(timeout=None):
                waiting.set()
                return wait(timeout)

            def check():
                if control.is_set():
                    raise jobs.Cancelled("Stopped")

            job.check_cancel.side_effect = check
            with (
                patch.object(control.ready, "wait", pause),
                ThreadPoolExecutor(1) as pool,
            ):
                future = pool.submit(inference.check_provider, job, profile)
                try:
                    self.assertTrue(waiting.wait(2))
                finally:
                    control.set()
                with self.assertRaises(jobs.Cancelled):
                    future.result(timeout=2)
            profile.check_model.assert_not_called()


class Dispatch(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(
            patch.dict(os.environ, RPGTRANSLATE_HOME=str(self.root / "state"))
        )
        self.cfg = provider.Profile(
            batch=1, context=16384, retries=0, concurrency=2, backoff=0
        )

    def project(self, *scenes):
        data = self.root / "game" / "data"
        data.mkdir(parents=True)
        (data / "System.json").write_text('{"advanced":{}}')
        pages = []
        for rows in scenes:
            commands = [dict(code=101, parameters=["", 0, 0, 2])]
            commands.extend(dict(code=401, parameters=[s]) for s in rows)
            pages.append(dict(list=commands))
        (data / "Map001.json").write_text(
            json.dumps(dict(events=[None, dict(pages=pages)]))
        )
        project = editor.Project(data.parent, "fr", "en")
        self.addCleanup(project.close)
        return project

    def respond(self, callback):
        def mock(route, payload=None):
            if route == "/models":
                return {"data": [{"id": "test", "context_length": 16384}]}
            rows = json.loads(payload["messages"][1]["content"])["lines"]
            values = callback(rows)
            return dict(
                choices=[dict(message=dict(content=json.dumps(values)))],
                usage=dict(prompt_tokens=9, completion_tokens=4),
            )

        return patch.object(provider.Profile, "request", side_effect=mock)

    def test_independent_scene_can_pass_a_blocked_continuation(self):
        p = self.project(["First", "Next"], ["Separate"])
        released = threading.Event()
        started = []

        def reply(rows):
            (item,) = rows
            started.append(item["text"])
            if item["text"] == "First":
                self.assertTrue(released.wait(2), "Independent scene did not run")
            elif item["text"] == "Separate":
                released.set()
            else:
                self.assertEqual(item["before"][-1]["translation"], "Traduit")
            return ["Traduit"]

        with self.respond(reply):
            result = p.fill(self.cfg)
        self.assertEqual(started[-1], "Next")
        self.assertEqual(p.done, 3)
        self.assertGreater(result["saved_per_minute"], 0)
        self.assertEqual(
            set(result["timings"]), {"preparation", "provider", "validation", "save"}
        )
        self.assertTrue(all(v > 0 for v in result["timings"].values()))

    def test_editing_context_during_a_request_requires_fresh_translation(self):
        p = self.project(["First", "Next"])
        self.cfg.retries = 1
        p.edit(0, "Premiere")
        requests = []

        def reply(rows):
            (item,) = rows
            requests.append(item["before"][-1]["translation"])
            if len(requests) == 1:
                p.edit(0, "Corrige")
                return ["Old"]
            return ["New"]

        with self.respond(reply):
            p.fill(self.cfg)
        self.assertEqual(requests, ["Premiere", "Corrige"])
        self.assertEqual([r.value for r in p.rows], ["Corrige", "New"])

    def test_probe_after_reset_does_not_overlap_or_send_early(self):
        p = self.project(["One"], ["Two"], ["Three"], ["Four"])
        barrier = threading.Barrier(2, timeout=3)
        times = []
        lock = threading.Lock()
        reset = []
        inflight = 0
        peak_after = 0

        def reply(rows):
            nonlocal inflight, peak_after
            with lock:
                number = len(times)
                times.append(time.time())
            if number < 2:
                barrier.wait()
                if number == 0:
                    reset.append(time.time() + 0.10)
                    raise provider.RateLimited(reset_at=reset[0])
                time.sleep(0.02)
                return ["Ok"]
            with lock:
                inflight += 1
                peak_after = max(peak_after, inflight)
            time.sleep(0.01)
            with lock:
                inflight -= 1
            return ["Ok"]

        with (
            self.respond(reply),
            patch.object(editor.DraftRun, "verify_binding", autospec=True) as verify,
        ):
            result = p.fill(self.cfg)
        self.assertEqual(p.done, 4)
        self.assertEqual(len(times), 5)
        self.assertGreaterEqual(min(times[2:]), reset[0])
        self.assertEqual(peak_after, 1)
        self.assertEqual(result["retry_counts"]["provider"], 1)
        self.assertEqual(result["uncertain_tokens"], 0)
        self.assertIsNone(result["reset_at"])
        self.assertFalse(result["recovering_probe"])
        self.assertEqual(verify.call_count, 1 + len(times))  # discovery and each send

    def test_stop_overrides_hours_long_wait(self):
        p = self.project(["Only"])
        stop = provider.RunControl()
        events = []

        def reply(rows):
            raise provider.RateLimited(reset_at=time.time() + 7200)

        def cancel(job):
            if job.state.get("reset_at"):
                events.append(job.state["requests"])
                stop.set()

        save = editor.DraftRun.save

        def watch(job):
            save(job)
            cancel(job)

        with self.respond(reply), patch.object(editor.DraftRun, "save", watch):
            with self.assertRaises(jobs.Cancelled):
                p.fill(self.cfg, stop=stop)
        self.assertEqual(events, [1])
        self.assertEqual(p.done, 0)

    def test_budget_forces_single_request_even_with_automatic_mode(self):
        p = self.project(*[[f"Entry {i}"] for i in range(10)])
        self.cfg.adaptive = True
        self.cfg.token_budget = 1000000
        self.cfg.concurrency = 4
        with self.respond(lambda rows: ["Ok"]):
            result = p.fill(self.cfg)
        self.assertEqual(p.done, 10)
        self.assertTrue(result["speed_samples"])
        self.assertEqual({s["concurrency"] for s in result["speed_samples"]}, {1})

    def test_failure_unblocks_other_waiting_workers_without_new_calls(self):
        p = self.project(["One"], ["Two"], ["Three"])
        barrier = threading.Barrier(2, timeout=3)
        calls = []

        def reply(rows):
            calls.append(rows[0]["text"])
            barrier.wait()
            if rows[0]["text"] == "One":
                raise provider.RateLimited(reset_at=time.time() + 1.5)
            time.sleep(0.02)
            raise provider.Fault("Invalid credentials")

        with self.respond(reply):
            with self.assertRaisesRegex(provider.Fault, "Invalid credentials"):
                p.fill(self.cfg)
        self.assertEqual(len(calls), 2)
        self.assertEqual(p.done, 0)

    def test_hard_failure_interrupts_pause_without_resuming_dispatch(self):
        p = self.project(["One"], ["Two"], ["Three"])
        barrier = threading.Barrier(2, timeout=3)
        control = provider.RunControl()
        waiting = threading.Event()
        wait = control.ready.wait
        calls = []

        def pause(timeout=None):
            if not control.ready.is_set():
                waiting.set()
            return wait(timeout)

        def reply(rows):
            calls.append(rows[0]["text"])
            barrier.wait()
            if rows[0]["text"] == "One":
                control.ready.clear()
                return ["Ok"]
            self.assertTrue(waiting.wait(2))
            raise provider.Fault("Invalid credentials")

        with (
            self.respond(reply),
            patch.object(control.ready, "wait", pause),
            ThreadPoolExecutor(1) as pool,
        ):
            future = pool.submit(p.fill, self.cfg, stop=control)
            try:
                with self.assertRaisesRegex(provider.Fault, "Invalid credentials"):
                    future.result(timeout=3)
                self.assertFalse(control.ready.is_set())
            finally:
                control.ready.set()
        self.assertEqual(len(calls), 2)
        self.assertEqual(p.done, 1)
