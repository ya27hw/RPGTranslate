"""Offline desktop and CLI restart tests using generated game data only."""

from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from rpgtranslate import editor, inference, jobs, provider, recovery, prompt_profiles
from rpgtranslate.base import Unit
from test_editor import fixture

# Hard exit a disposable child inside a provider call. No Python shutdown
# handlers run. This exercises the on-disk record rather than a mock restore.
CHILD = """
from rpgtranslate import recovery, provider, editor, jobs
from unittest.mock import patch
import os,sys
def abrupt(self,messages,account):
    with open('dispatches','a') as f: f.write('sent\\n')
    os._exit(63)
with patch.object(provider.Profile,'complete',abrupt),patch.object(provider.Profile,'check_model',return_value='pinned'):
    if sys.argv[1]=='new':
        p=editor.Project('game','fr','en')
        p.fill(provider.load('demo'),profile_name='demo')
    elif sys.argv[1]=='resume':
        p,name,cfg,selection,style,rid=recovery.open_run(recovery.pending()[0])
        p.fill(cfg,selection=selection,style=style,profile_name=name,resume_id=rid)
    else:
        jobs.Job(sys.argv[1]).run()
"""


def fake(self, messages, account):
    tasks = json.loads(messages[-1]["content"])["lines"]
    data = {
        str(x["id"]): "Bonjour" + (" [[RT0]]" if "[[RT0]]" in x["text"] else "")
        for x in tasks
    }
    reply = json.dumps(data)
    account(dict(prompt_tokens=10, completion_tokens=12), messages, reply)
    return reply


class DurableRuns(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(
            patch.dict(os.environ, RPGTRANSLATE_HOME=str(self.path / "state"))
        )
        self.src = fixture(self.path / "game")
        provider.configure(
            "demo", dict(model="demo", batch=1, context=8192, retries=0, concurrency=1)
        )
        self.profile = provider.load("demo")
        self.enterContext(
            patch.object(provider.Profile, "check_model", return_value="pinned")
        )
        self.enterContext(patch.object(provider.Profile, "complete", fake))
        self.enterContext(
            patch.object(
                provider.Profile,
                "request",
                side_effect=AssertionError("unexpected network"),
            )
        )

    def crash(self, kind):
        # Resolve the same package as this test, including non-editable wheel runs.
        root = Path(editor.__file__).resolve().parents[1]
        command = "import sys;sys.path.insert(0," + repr(str(root)) + ")\n" + CHILD
        c = subprocess.run(
            [sys.executable, "-I", "-c", command, kind],
            cwd=self.path,
            capture_output=True,
            timeout=20,
            text=True,
        )
        self.assertEqual(c.returncode, 63, c.stderr)

    def project(self):
        return editor.Project(self.src, "fr", "en")

    def run_record(self, p):
        run = editor.DraftRun(p, provider.RunControl())
        run.state["options"]["style"] = "natural, faithful"
        run.selection = {r.key: r.revision for r in p.rows}
        run.checkpoint = recovery.Checkpoint(run, self.profile, "demo", None)
        return run

    def restore(self):
        (descriptor,) = recovery.pending()
        p, name, cfg, sel, style, rid = recovery.open_run(descriptor)
        with closing(p):
            result = p.fill(
                cfg, selection=sel, style=style, profile_name=name, resume_id=rid
            )
            return result, p.done, len(p.rows)

    def test_crash_while_retrying_never_sends_third_request(self):
        self.crash("new")
        self.crash("resume")
        sent = []

        def ok(client, messages, account):
            sent.extend(
                row["text"] for row in json.loads(messages[-1]["content"])["lines"]
            )
            return fake(client, messages, account)

        with patch.object(provider.Profile, "complete", ok):
            result, done, total = self.restore()
        self.assertEqual(
            (self.path / "dispatches").read_text().splitlines(), ["sent", "sent"]
        )
        self.assertEqual(done, total - 1)
        self.assertEqual(len(sent), total - 1)
        self.assertEqual(result["errors"][0]["class"], "recovery")
        self.assertGreater(result["uncertain_tokens"], 0)
        self.assertFalse(recovery.pending())

    def test_single_retry_within_original_budget(self):
        provider.configure("demo", dict(token_budget=50000))
        self.crash("new")
        r, n, total = self.restore()
        self.assertEqual(n, total)
        self.assertGreater(r["uncertain_tokens"], 0)
        self.assertEqual(r["requests"], total + 1)
        self.assertEqual(r["pending_tokens"], 0)
        self.assertFalse(recovery.pending())

    def test_no_budget_reset(self):
        with closing(self.project()) as p:
            provider.configure("demo", dict(token_budget=6000))
            self.profile = provider.load("demo")
            run = self.run_record(p)
            run.state.update(model="demo", pending_tokens=5999, requests=1)
            run.request_started([p.rows[0].key], 5999)
            run.save()
        with patch.object(
            provider.Profile, "complete", side_effect=AssertionError("would overspend")
        ):
            with self.assertRaisesRegex(provider.Fault, "budget"):
                self.restore()
        self.assertFalse(recovery.pending())

    def test_pause_stop_reset_and_manual_edits(self):
        with closing(self.project()) as p:
            run = self.run_record(p)
            run.state.update(reset_at=time.time() + 3600, model="demo")
            run.save()
            recovery.control(p, "paused")
            run.save()
            self.assertFalse(recovery.pending())
            recovery.control(p, "running")
            self.assertEqual(len(recovery.pending()), 1)
            with self.assertRaisesRegex(provider.Fault, "busy"):
                recovery.open_run(recovery.pending()[0])
            p.edit(0, "Bonjour")
            p.edit(0, "")
            run.store_batch([(p.rows[0].key, "Too late")])
            self.assertEqual(p.rows[0].value, "")
        p, name, cfg, selection, style, rid = recovery.open_run(recovery.pending()[0])
        with closing(p):
            self.assertNotIn(p.rows[0].key, selection)
            rec = recovery._record(p.db)
            self.assertGreater(json.loads(rec[3])["reset_at"], time.time())
            recovery.control(p, "stopped")
            recovery.control(p, "running")
            self.assertFalse(recovery.pending())

    def test_wait_resumes_and_pins_identity(self):
        with closing(self.project()) as p:
            job = self.run_record(p)
            job.state.update(model="demo", reset_at=time.time() - 1)
            job.save()
        provider.configure("demo", {"model": "replaced"})
        with self.assertRaisesRegex(provider.Fault, "settings changed"):
            recovery.open_run(recovery.pending()[0])
        provider.configure("demo", {"model": "demo"})
        result, done, total = self.restore()
        self.assertEqual(done, total)
        self.assertFalse(result["reset_at"])

    def test_changed_prompt_or_original_never_resumes(self):
        with closing(self.project()) as p:
            job = self.run_record(p)
            job.save()
            prompt_profiles.save(p.id, "changed", "different")
        with self.assertRaisesRegex(provider.Fault, "prompt changed"):
            recovery.open_run(recovery.pending()[0])
        (self.src / "new.dat").write_bytes(b"changed")
        with self.assertRaisesRegex(provider.Fault, "original game changed"):
            recovery.open_run(recovery.pending()[0])

    def test_cli_double_crash_preserves_reservation(self):
        jid = jobs.create(
            self.src,
            self.path / "out",
            "demo",
            source="en",
            target="fr",
            fresh=True,
            encoding=None,
            style="natural, faithful",
        )
        self.crash(jid)
        self.crash(jid)
        status = jobs.Job(jid).run()
        self.assertGreater(status["uncertain_tokens"], 0)
        self.assertEqual(status["status"], "failed")
        self.assertEqual(status["error_classes"].get("recovery"), 1)
        self.assertFalse((self.path / "out").exists())

    def test_already_english_and_source_script(self):
        line = "The gates are open."
        self.assertEqual(
            editor.checked(Unit("id", line, "dialogue"), line, "ja", "en"), line
        )
        for lang, source in [("en", line), ("ja", "明日の朝にまたここで会いましょう")]:
            with self.assertRaises(provider.Fault):
                editor.checked(
                    Unit("id", source, "dialogue"),
                    source,
                    lang,
                    "fr" if lang == "en" else "en",
                )

    def test_model_selected_for_session_survives_restart(self):
        self.profile.model = "session-model"
        with closing(self.project()) as p:
            job = self.run_record(p)
            job.state.update(model="session-model", reset_at=time.time() - 1)
            job.save()
        result, done, total = self.restore()
        self.assertEqual(done, total)
        self.assertEqual(result["model"], "session-model")
        self.assertEqual(provider.load("demo").model, "demo")

    def test_credential_rotation_prevents_the_next_send(self):
        self.enterContext(patch.dict(os.environ, DEMO_SECRET="before"))
        provider.configure("demo", {"key_env": "DEMO_SECRET"})
        calls = []

        def switch(client, messages, account):
            calls.append(1)
            os.environ["DEMO_SECRET"] = "after"
            return fake(client, messages, account)

        with (
            patch.object(provider.Profile, "complete", switch),
            closing(self.project()) as p,
        ):
            with self.assertRaisesRegex(provider.Fault, "account"):
                p.fill(provider.load("demo"), profile_name="demo")
            self.assertEqual(calls, [1])
            self.assertEqual(p.done, 1)

    def test_gateway_wait_cannot_refund_an_uncertain_retry(self):
        self.crash("new")
        with closing(self.project()) as p:
            reservation = json.loads(recovery._record(p.db)[3])["pending_tokens"]
        self.assertGreater(reservation, 0)
        calls = []

        def once(client, messages, account):
            calls.append(messages[-1]["content"])
            if len(calls) == 1:
                raise provider.http_failure(503, {"Retry-After": "0.05"})
            return fake(client, messages, account)

        with patch.object(provider.Profile, "complete", once):
            result, done, total = self.restore()
        self.assertEqual(done, total - 1)
        self.assertEqual(len(calls), total)
        self.assertEqual(result["errors"][0]["class"], "recovery")
        self.assertFalse(recovery.pending())
        self.assertEqual(result["pending_tokens"], 0)
        self.assertEqual(result["uncertain_tokens"], reservation * 2)

    def test_hard_limit_never_uses_generic_retry_header(self):
        error = provider.http_failure(
            429,
            {"Retry-After": "60"},
            b'{"error":{"code":"billing_hard_limit_reached"}}',
        )
        self.assertIs(type(error), provider.Fault)

    def test_configuring_codex_requires_name(self):
        from rpgtranslate import cli

        args = cli.parser().parse_args(["configure", "--adapter", "codex"])
        with self.assertRaisesRegex(provider.Fault, "--profile"):
            cli.dispatch(args)
        self.assertEqual(set(provider.profiles()), {"demo"})

    def test_last_commit_before_exit_needs_no_login_recovery(self):
        with closing(self.project()) as p:
            run = self.run_record(p)
            run.save()
            self.assertTrue(recovery.pending())
            run.store_batch([(row.key, "Bonjour") for row in p.rows])
            self.assertFalse(recovery.pending())

    def test_stop_removes_login_marker_when_storage_refuses_status_change(self):
        with closing(self.project()) as p:
            self.run_record(p)
            self.assertTrue(recovery.pending())
            p.db.execute("""CREATE TRIGGER full BEFORE UPDATE ON desktop_run
                          BEGIN SELECT RAISE(FAIL, 'storage full'); END""")
            with self.assertRaises(sqlite3.Error):
                recovery.control(p, "stopped")
            self.assertFalse(recovery.pending())

    def test_login_before_reset_waits_before_discovery_and_send(self):
        from types import SimpleNamespace

        clock = [1000.0]

        def advance(delay):
            clock[0] += delay

        with closing(self.project()) as p:
            job = self.run_record(p)
            job.state.update(reset_at=4600.0, model="demo")
            job.save()
        events = []

        def send(client, messages, account):
            events.append(("send", clock[0]))
            return fake(client, messages, account)

        with (
            patch.object(
                inference,
                "time",
                SimpleNamespace(
                    time=lambda: clock[0], sleep=advance, monotonic=time.monotonic
                ),
            ),
            patch.object(
                provider.Profile,
                "check_model",
                side_effect=lambda: events.append(("discover", clock[0])),
            ),
            patch.object(provider.Profile, "complete", send),
        ):
            result, done, total = self.restore()
        self.assertEqual(events[:2], [("discover", 4600.0), ("send", 4600.0)])
        self.assertEqual(done, total)
        self.assertFalse(result["reset_at"])
