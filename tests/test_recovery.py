"""Regression cases from a large, interrupted MV translation."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rpgtranslate import games, jobs, provider, text
from rpgtranslate.base import Unit
from rpgtranslate.cli import parser, dispatch


class Recovery(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.base = Path(tmp)
        self.game = self.base / "source"
        self.data = self.game / "data"
        self.data.mkdir(parents=True)
        (self.data / "System.json").write_text("{}")
        self.lines = ["朝の挨拶です", "昼の挨拶です", "夜の挨拶です"]
        self.write_map(self.lines)
        self.enterContext(
            patch.dict(os.environ, RPGTRANSLATE_HOME=str(self.base / "private"))
        )
        provider.configure(
            "local",
            dict(
                batch=12, retries=0, max_tokens=384, concurrency=1, backoff=0, width=12
            ),
        )
        self.answers = []
        self.calls = []
        self.discoveries = 0
        self.enterContext(
            patch.object(provider.Profile, "request", side_effect=self.request)
        )
        self.jid = jobs.create(
            self.game,
            self.base / "out",
            "local",
            source="ja",
            target="en",
            encoding=None,
            fresh=False,
            style="test",
        )

    def write_map(self, lines):
        commands = [dict(code=401, parameters=[s]) for s in lines]
        (self.data / "Map001.json").write_text(
            json.dumps(dict(events=[None, dict(pages=[dict(list=commands)])]))
        )

    def request(self, route, payload=None):
        if route == "/models":
            self.discoveries += 1
            return dict(data=[dict(id="pinned", context_length=8192)])
        self.calls.append(payload)
        lines = self.prompt()["lines"]
        answer = self.answers.pop(0) if self.answers else ["Hello"] * len(lines)
        if isinstance(answer, Exception):
            raise answer
        finish = "stop"
        if isinstance(answer, tuple):
            finish, answer = answer
        content = answer if isinstance(answer, str) else json.dumps(answer)
        return dict(
            choices=[dict(message=dict(content=content), finish_reason=finish)],
            usage=dict(prompt_tokens=8, completion_tokens=4),
        )

    def prompt(self, i=-1):
        return json.loads(self.calls[i]["messages"][1]["content"])

    def cli(self, command, *args):
        return dispatch(parser().parse_args([command, self.jid, *args]))

    def test_missing_load_status_keeps_cli_contract_and_discovery(self):
        listed = dispatch(parser().parse_args(["models", "--profile", "local"]))
        self.assertIs(listed["models"][0]["loaded"], False)
        checked = dispatch(parser().parse_args(["doctor", "--profile", "local"]))
        self.assertEqual(checked["model"], "pinned")
        self.assertFalse(self.calls)

    def test_blocked_report_and_offline_fallback(self):
        original = games.manifest(self.game)
        self.answers = [["Hello", "", "Goodnight"]]
        result = self.cli("resume")
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["export_blocked_by"], 1)
        self.assertEqual(result["error_summary"], {"Missing text": 1})
        self.assertIsNone(result["eta_seconds"])
        report = self.cli("report")
        self.assertNotIn(self.lines[1], json.dumps(report, ensure_ascii=False))
        self.assertEqual(report["configured_model"], "auto")
        self.assertEqual(report["errors"][0]["class"], "validation")
        self.assertEqual(report["errors"][0]["attempts"], 1)
        self.assertEqual(report["errors"][0]["limit"], 12)
        self.assertEqual(report["errors"][0]["finish_reason"], "stop")
        self.assertEqual(
            self.cli("report", "--include-source")["errors"][0]["source_excerpt"],
            self.lines[1],
        )
        self.assertFalse((self.base / "out").exists())
        result = self.cli("export", "--on-unresolved", "keep-source")
        self.assertEqual(result["status"], "partial")
        self.assertEqual((result["completed"], result["skipped_count"]), (2, 1))
        self.assertEqual(len(self.cli("report")["skipped"]), 1)
        self.assertTrue(jobs.validate(self.jid)["validated"])
        self.assertEqual((len(self.calls), self.discoveries), (1, 1))
        self.assertEqual(games.manifest(self.game), original)
        doc = games.scan(self.base / "out")[1]["data/Map001.json"]
        self.assertEqual(
            [u.text for u in doc.units], ["Hello", self.lines[1], "Goodnight"]
        )
        other = jobs.create(
            self.game,
            None,
            "local",
            source="ja",
            target="en",
            style="test",
            fresh=False,
            encoding=None,
        )
        self.assertEqual(jobs.Job(other).run()["status"], "complete")
        self.assertEqual([x["text"] for x in self.prompt()["lines"]], [self.lines[1]])

    def test_repair_retains_cache_and_only_sends_pending(self):
        self.answers = [["Hi", "", "Hey"], [""], ["Bye"]]
        self.cli("resume")
        path = jobs.path_for(self.jid) / "analysis.json"
        fingerprint = path.stat().st_mtime_ns
        result = self.cli("repair", "--wait", "--max-passes", "4", "--stall-exit", "2")
        self.assertEqual(
            (result["before"], result["after"], result["error_delta"]), (2, 3, -1)
        )
        self.assertEqual((result["passes"], result["status"]), (2, "complete"))
        self.assertEqual(list(result["attempts"].values()), [2])
        self.assertEqual(path.stat().st_mtime_ns, fingerprint)
        self.assertEqual([len(self.prompt(i)["lines"]) for i in range(3)], [3, 1, 1])
        self.assertGreater(self.calls[1]["temperature"], self.calls[0]["temperature"])
        self.assertTrue(self.cli("report")["analysis_cached"])

    def test_stall_and_reasons(self):
        self.answers = [["Hi", "", "Hey"]] + [[""]] * 6
        self.cli("resume")
        result = self.cli("repair", "--wait", "--max-passes", "6", "--stall-exit", "2")
        self.assertEqual(
            (result["status"], result["passes"], result["stop_reason"]),
            ("failed", 2, "stalled"),
        )
        self.assertEqual(self.cli("report")["errors"][0]["attempts"], 3)
        self.assertEqual(len(self.calls), 3)
        self.assertFalse((self.base / "out").exists())

    def test_length_retries_larger_before_parsing(self):
        provider.configure("local", dict(retries=1))
        self.answers = [
            ("length", '[{"id":'),
            {"2": "Evening", "0": "Morning", "1": "Noon"},
        ]
        result = self.cli("resume")
        self.assertEqual(result["status"], "complete", result)
        self.assertGreater(self.calls[1]["max_tokens"], self.calls[0]["max_tokens"])
        self.assertEqual(result["output_tokens"], 8)
        self.assertEqual(self.cli("report")["retry_counts"]["truncation"], 1)

    def test_count_failure_splits_into_singles(self):
        provider.configure("local", dict(retries=1))
        self.answers = [["orphan"]]
        self.assertEqual(self.cli("resume")["status"], "complete")
        self.assertEqual(
            [len(self.prompt(i)["lines"]) for i in range(len(self.calls))], [3, 1, 1, 1]
        )

    def test_modern_dialogue_overflow_is_visible_but_ui_stays_strict(self):
        self.answers = [["Good morning, traveler!", "Noon", "Evening"]]
        result = self.cli("resume")
        self.assertEqual(result["status"], "complete", result)
        self.assertEqual(result["width_warning_count"], 1)
        warning = self.cli("report")["width_warnings"][0]
        self.assertIn("23 cells", warning["reason"])
        with self.assertRaisesRegex(
            provider.Retry, r"line 1: 10 cells > limit 8 .*unit.limit"
        ):
            text.validate(
                Unit("a", "午後", "choice", limit=8), "Afternoons", "ja", "en", 8
            )

    def test_transient_retries_and_backpressure(self):
        provider.configure("local", dict(retries=1, concurrency=3))
        self.answers = [provider.Transient("Provider HTTP 502")]
        result = self.cli("resume")
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["requests"], 2)
        self.assertGreater(result["uncertain_tokens"], 0)
        self.assertEqual(result["error_summary"], {})
        self.assertEqual(self.cli("report")["retry_counts"]["provider"], 1)
        self.assertLess(result["effective_concurrency"], 3)

    def test_keyed_reply_rejects_duplicate_ids_and_wrong_keys(self):
        self.assertEqual(text.parse_reply('{"1":"B","0":"A"}', 2), ["A", "B"])
        for value in ['{"0":"a","0":"b"}', '{"1":"b"}', '{"0":1}']:
            with self.assertRaises(provider.Retry):
                text.parse_reply(value, 1)

    def test_terminal_rc1_status_drops_eta_and_counts_pending(self):
        s = jobs.get(self.jid)
        s.update(
            status="cancelled",
            stage="dialogue",
            eta_seconds=122,
            unique=5240,
            completed=5236,
            errors=[dict(unit="a", reason="Missing text")],
        )
        jobs.write(jobs.path_for(self.jid) / "job.json", s)
        for action in ["status", "report"]:
            result = self.cli(action)
            self.assertIsNone(result["eta_seconds"])
            self.assertEqual(result["export_blocked_by"], 4)
            self.assertEqual(result["error_summary"], {"Missing text": 1})
        self.assertEqual(jobs.get(self.jid), s)

    def test_no_export_after_input_change(self):
        self.answers = [["Hi", "", "Hey"]]
        self.cli("resume")
        (self.game / "new").touch()
        result = self.cli("export", "--on-unresolved", "keep-source")
        self.assertIn("Source changed", result["error"])
        self.assertFalse((self.base / "out").exists())

    def test_invalid_limits(self):
        for opt in ["--max-passes", "--stall-exit"]:
            proc = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-m",
                    "rpgtranslate",
                    "repair",
                    self.jid,
                    opt,
                    "0",
                ],
                capture_output=True,
            )
            self.assertEqual(proc.returncode, 2)

    def test_broken_analysis_cache_is_rebuilt(self):
        self.answers = [["Morning", "", "Night"], ["Noon"]]
        self.cli("resume")
        path = jobs.path_for(self.jid) / "analysis.json"
        path.write_text('{"keys":["tampered"]}')
        self.assertEqual(self.cli("repair")["status"], "complete")
        self.assertFalse(self.cli("report")["analysis_cached"])
        self.assertEqual(len(json.loads(path.read_text())["keys"]), 3)
        self.assertEqual(len(self.prompt()["lines"]), 1)

    def test_discovery_outage_keeps_previous_diagnostics(self):
        self.answers = [["Hello", "", "Bye"]]
        self.cli("resume")
        prior = self.cli("report")["errors"]
        provider.configure("local", dict(retries=1))
        with patch.object(
            provider.Profile,
            "models",
            side_effect=provider.Transient("Provider HTTP 502"),
        ) as models:
            result = self.cli("repair", "--wait", "--max-passes", "4")
        self.assertEqual(result["stage"], "provider")
        self.assertEqual(result["status"], "failed")
        self.assertEqual(models.call_count, 2)
        self.assertEqual(self.cli("report")["errors"], prior)
        self.assertEqual(result["completed"], 2)
        self.assertEqual(len(self.calls), 1)

    def test_provider_storm_stops_before_visiting_whole_game(self):
        provider.configure("local", dict(batch=1, retries=1))
        self.write_map([f"おはよう {i}" for i in range(40)])
        self.answers = [provider.Transient("Provider HTTP 502")] * 100
        result = self.cli("repair", "--max-passes", "4")
        self.assertEqual(result["stop_reason"], "provider_unavailable")
        self.assertEqual(result["requests"], 6)
        self.assertEqual(result["unresolved"], 40)
        self.assertEqual(result["error_classes"], {"provider": 3})
        self.assertEqual(result["pending_tokens"], 0)
        self.assertFalse((self.base / "out").exists())

    def test_fixed_token_cap_and_validation_remain_strict(self):
        provider.configure("local", dict(retries=1, auto_tokens=False, max_tokens=128))
        self.answers = [("length", "{}"), ["Good"], ["Hello"], ["Hello"]]
        result = self.cli("resume")
        self.assertEqual(result["status"], "complete")
        self.assertTrue(all(p["max_tokens"] == 128 for p in self.calls))
        self.assertEqual(len(self.calls), 4)

    def test_strict_mode_cannot_reuse_warning_as_success(self):
        self.answers = [["Good morning, traveler!", "Noon", "Evening"]]
        self.assertEqual(self.cli("resume")["status"], "complete")
        jid = jobs.create(
            self.game,
            None,
            "local",
            source="ja",
            target="en",
            style="test",
            fresh=False,
            encoding=None,
            strict_width=True,
        )
        self.answers = [["Good morning, traveler!"]]
        result = jobs.Job(jid).run()
        self.assertEqual(result["status"], "failed")
        self.assertEqual(len(self.prompt()["lines"]), 1)
        self.assertIn("profile.width", jobs.report(jid)["errors"][0]["reason"])

    def test_throttle_and_eta_recovery(self):
        from rpgtranslate.inference import Progress

        state = dict(stage="dialogue")
        progress = Progress(state, 2)
        progress.pending.update(dialogue=100, choice=2)
        for _ in range(2):
            progress.observe(["choice"], ["choice"], 0.05)
        self.assertIsNone(state["eta_seconds"])
        for _ in range(3):
            progress.observe(["dialogue"], ["dialogue"], 2)
        self.assertEqual(state["eta_seconds"], 97)
        for _ in range(3):
            progress.observe(["dialogue"], ["dialogue"], 10)
        self.assertTrue(state["throughput_degraded"])
        self.assertIsNone(state["eta_seconds"])
        progress.observe(["dialogue"], [], 1, True)
        self.assertEqual(state["effective_concurrency"], 1)
        for _ in range(16):
            progress.observe(["dialogue"], ["dialogue"], 1)
        self.assertEqual(state["effective_concurrency"], 2)
        self.assertFalse(state["throughput_degraded"])

    def test_no_collision_when_keeping_unresolved_names(self):
        (self.data / "Actors.json").write_text(
            json.dumps([None, dict(name="Alice"), dict(name="Bob")])
        )
        path = self.data / "Map001.json"
        v = json.loads(path.read_text())
        v["events"][1]["pages"][0]["list"].append(
            dict(code=111, parameters=[4, 1, 1, "Bob"])
        )
        path.write_text(json.dumps(v))
        self.answers = [["Bob", ""], ["Hi", "Noon", "Night"]]
        result = self.cli("resume", "--on-unresolved", "keep-source")
        self.assertEqual(result["status"], "failed")
        self.assertIn("comparison", result["error"])
        self.assertFalse((self.base / "out").exists())

    def test_keep_source_never_swallows_budget_failure(self):
        provider.configure("local", dict(token_budget=10))
        result = self.cli("resume", "--on-unresolved", "keep-source")
        self.assertIn("budget", result["error"])
        self.assertEqual(result["requests"], 0)
        self.assertFalse((self.base / "out").exists())

    def test_last_validation_survives_transient_failure(self):
        provider.configure("local", dict(retries=1))
        self.answers = [["Hello", "", "Bye"], provider.Transient("Provider HTTP 502")]
        result = self.cli("resume")
        self.assertEqual(result["completed"], 2)
        error = self.cli("report")["errors"][0]
        self.assertEqual(error["last_validation"], "Missing text")
        self.assertEqual(error["class"], "provider")
        self.assertEqual(error["attempts"], 2)

    def test_length_exhaustion_has_finish_reason(self):
        self.answers = [("length", "{")]
        result = self.cli("resume")
        self.assertEqual(result["error_classes"], {"truncation": 3})
        self.assertTrue(
            all(e["finish_reason"] == "length" for e in self.cli("report")["errors"])
        )

    def test_background_repair_immediately_queued_and_cancellable(self):
        jobs.cancel(self.jid)
        with patch("rpgtranslate.cli.subprocess.Popen") as start:
            self.cli("repair", "--background")
            self.assertEqual(self.cli("status")["status"], "queued")
            with self.assertRaises(provider.Fault):
                self.cli("repair", "--background")
            self.assertEqual(start.call_count, 1)
            self.assertEqual(jobs.cancel(self.jid)["status"], "cancelled")
            self.assertEqual(jobs.Job(self.jid).run(True)["status"], "cancelled")
        self.assertFalse(self.calls)

    def test_stalled_request_does_not_show_stale_eta(self):
        state = jobs.get(self.jid)
        state.update(status="running", pending_tokens=100, eta_seconds=10, updated=1)
        with jobs.exclusive(jobs.path_for(self.jid) / "lock"):
            result = jobs.summary(state)
        self.assertIsNone(result["eta_seconds"])
        self.assertTrue(result["throughput_degraded"])

    def test_offline_export_does_not_checkpoint_once_per_skipped_row(self):
        self.write_map([f"テスト {i}" for i in range(120)])
        s = jobs.get(self.jid)
        s["model"] = "pinned"
        jobs.write(jobs.path_for(self.jid) / "job.json", s)
        with patch.object(jobs, "write", wraps=jobs.write) as writes:
            result = self.cli("export", "--on-unresolved", "keep-source")
        self.assertEqual(result["skipped_count"], 120)
        self.assertLess(writes.call_count, 30)
        self.assertEqual(self.discoveries, 0)


class Transport(unittest.TestCase):
    def test_load_status_and_model_selection(self):
        # A missing load flag is normal for OpenAI-compatible APIs.
        cfg = provider.Profile()
        with patch.object(
            provider.Profile,
            "request",
            return_value={
                "data": [
                    {"id": "ordinary"},
                    {"id": "unavailable", "loaded": False},
                    {
                        "id": "ready",
                        "status": {"value": "loaded"},
                        "context_length": 4096,
                    },
                ]
            },
        ):
            cfg.check_model()
        self.assertEqual((cfg.model, cfg.context), ("ready", 4096))
        for unavailable in (
            {"loaded": False, "data": [{"id": "demo"}]},
            {"data": [{"id": "demo", "status": {"value": "unloaded"}}]},
        ):
            with (
                self.subTest(response=unavailable),
                patch.object(provider.Profile, "request", return_value=unavailable),
                self.assertRaisesRegex(provider.Fault, "No model loaded"),
            ):
                provider.Profile(model="demo").check_model()

    def test_explicit_id_only_bypasses_unsupported_discovery(self):
        cfg = provider.Profile(model="demo")
        for code in (404, 405):
            with patch.object(
                provider.Profile,
                "request",
                side_effect=provider.Fault(f"Provider HTTP {code}"),
            ):
                self.assertEqual(cfg.check_model(), "unsupported")
        with patch.object(provider.Profile, "request", return_value={"data": []}):
            with self.assertRaisesRegex(provider.Fault, "No models listed"):
                cfg.check_model()

    def test_http_failure_closes_response_before_retry(self):
        import io
        import urllib.error

        body = io.BytesIO(b"private diagnostic")
        with patch("urllib.request.build_opener") as build:
            build.return_value.open.side_effect = urllib.error.HTTPError(
                "http://localhost/", 502, "gateway", {}, body
            )
            with self.assertRaisesRegex(provider.Transient, "^Provider HTTP 502$"):
                provider.Profile().models()
            self.assertTrue(body.closed)
