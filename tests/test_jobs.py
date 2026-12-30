import json, os, subprocess, sys, tempfile, unittest, threading, time, socket
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
from rpgtranslate import games, jobs, provider, text
from rpgtranslate.base import Unit
from rpgtranslate.cli import dispatch, parser


class Endpoint(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, data):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_GET(self):
        if self.server.get_errors:
            self.send_error(self.server.get_errors.pop(0))
            return
        self.reply({"data": [{"id": "unit-test", "meta": {"n_ctx": 8192}}]})

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        prompt = json.loads(data["messages"][1]["content"])
        server = self.server
        with server.mutex:
            server.calls.append(prompt)
            server.active += 1
            server.peak = max(server.active, server.peak)
            behavior = server.actions.pop(0) if server.actions else ""
        try:
            if type(behavior) is int:
                self.send_error(behavior)
                return
            if behavior == "disconnect":
                self.connection.shutdown(socket.SHUT_RDWR)
                return
            if server.delay:
                time.sleep(server.delay)
            rows = [
                dict(
                    id=x["id"],
                    text="Mina"
                    if x["kind"] == "name"
                    else "Hello" + "".join(text.MARK.findall(x["text"])),
                )
                for x in prompt["lines"]
            ]
            body = behavior or json.dumps(rows)
            self.reply(
                dict(
                    choices=[dict(message=dict(content=body), finish_reason="stop")],
                    usage=dict(prompt_tokens=20, completion_tokens=10),
                )
            )
        finally:
            with server.mutex:
                server.active -= 1


class Jobs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Endpoint)
        cls.server.mutex = threading.Lock()
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.base = Path(d.name)
        self.game = self.base / "www"
        data = self.game / "data"
        data.mkdir(parents=True)
        (data / "System.json").write_text('{"advanced":{}}')
        (data / "Actors.json").write_text('[null,{"name":"ミナ"}]')
        rows = [
            (320, [1, "ミナ"]),
            (111, [4, 1, 1, "ミナ"]),
            (101, ["", 0, 0, 2, "ミナ"]),
            (401, [r"こんにちは\V[1]"]),
            (401, ["ありがとう"]),
        ]
        (data / "Map001.json").write_text(
            json.dumps(
                dict(
                    events=[
                        None,
                        dict(
                            pages=[
                                dict(list=[dict(code=k, parameters=p) for k, p in rows])
                            ]
                        ),
                    ]
                )
            )
        )
        self.orig = games.manifest(self.game)
        self.out = self.base / "copy"
        self.env = patch.dict(
            os.environ, {"RPGTRANSLATE_HOME": str(self.base / "store")}
        )
        self.env.start()
        self.addCleanup(self.env.stop)
        self.server.get_errors = []
        self.server.actions = []
        self.server.calls = []
        self.server.peak = self.server.active = 0
        self.server.delay = 0
        self.url = "http://127.0.0.1:%d/v1" % self.server.server_port
        provider.configure(
            "test",
            dict(
                url=self.url,
                batch=1,
                retries=0,
                backoff=0,
                concurrency=1,
                input_price=1,
                output_price=2,
            ),
        )

    def create(self, output=None):
        return jobs.create(
            self.game,
            output or self.out,
            "test",
            source="ja",
            target="en",
            encoding=None,
            fresh=False,
            style="friendly",
        )

    def test_restart(self):
        self.server.actions = ["", "disconnect"]
        jid = self.create()
        first = jobs.Job(jid).run()
        self.assertEqual(first["status"], "failed")
        self.assertFalse(self.out.exists())
        self.assertEqual(first["completed"], 2)
        result = jobs.Job(jid).run()
        self.assertEqual(result["status"], "complete", result)
        self.assertEqual(len(self.server.calls), 4)
        self.assertTrue(jobs.validate(jid)["validated"])
        self.assertEqual(self.server.calls[-1]["glossary"].get("ミナ"), "Mina")
        self.assertIn("ミナ", self.server.calls[-1]["characters"])
        self.assertEqual(games.manifest(self.game), self.orig)
        data = json.loads((self.out / "data" / "Map001.json").read_text())
        commands = data["events"][1]["pages"][0]["list"]
        self.assertEqual(commands[1]["parameters"][3], "Mina")
        self.assertEqual(commands[3]["parameters"], [r"Hello\V[1]"])
        self.assertEqual(result["cost_usd"], 0.00012)
        again = jobs.Job(self.create(self.base / "other")).run()
        self.assertEqual(again["requests"], 0)
        (self.out / "extra").touch()
        with self.assertRaises(provider.Fault):
            jobs.validate(jid)

    def test_retries(self):
        provider.configure("test", dict(retries=3))
        self.server.actions = ["not json", "[]", "disconnect"]
        result = jobs.Job(self.create()).run()
        self.assertEqual(result["status"], "complete", result)
        self.assertGreaterEqual(result["requests"], 6)

    def test_cancel(self):
        jid = self.create()
        jobs.cancel(jid)
        self.assertEqual(jobs.Job(jid).run(True)["status"], "cancelled")
        self.assertFalse(self.out.exists())
        self.assertEqual(jobs.Job(jid).run()["status"], "complete")

    def test_concurrent(self):
        # Two independent dialogue pages are eligible for parallel requests.
        path = self.game / "data/Map001.json"
        data = json.loads(path.read_text())
        pages = data["events"][1]["pages"]
        lines = pages[0]["list"]
        pages.append(dict(list=[lines[2], lines.pop()]))
        path.write_text(json.dumps(data))
        self.server.delay = 0.05
        provider.configure("test", dict(concurrency=2))
        self.assertEqual(jobs.Job(self.create()).run()["status"], "complete")
        self.assertEqual(self.server.peak, 2)

    def test_concurrent_keeps_same_scene_in_order(self):
        self.server.delay = 0.02
        provider.configure("test", dict(concurrency=2))
        self.assertEqual(jobs.Job(self.create()).run()["status"], "complete")
        self.assertEqual(self.server.peak, 1)
        previous = self.server.calls[-1]["lines"][0]["before"][-1]
        self.assertEqual(previous["translation"], r"Hello\V[1]")

    def test_pin(self):
        jid = self.create()
        provider.configure("test", dict(url=self.url + "/changed"))
        self.assertEqual(jobs.Job(jid).run()["status"], "failed")
        self.assertEqual(len(self.server.calls), 0)

    def test_private(self):
        with patch.dict(os.environ, {"TEST_KEY": "veryprivate\n"}):
            with self.assertRaises(ValueError) as err:
                provider.Profile(url=self.url, key_env="TEST_KEY").models()
            self.assertNotIn("veryprivate", str(err.exception))
        with patch.dict(
            os.environ,
            {"RPGTRANSLATE_HOME": str(self.base / "store" / ".." / "www" / "private")},
        ):
            with self.assertRaises(provider.Fault):
                self.create()
        self.assertFalse((self.game / "private").exists())

    def test_find(self):
        self.assertEqual(
            dispatch(parser().parse_args(["find", str(self.game)]))["games"][0]["path"],
            str(self.game),
        )

    def test_changed(self):
        jid = self.create()
        self.server.actions = ["bad"]
        jobs.Job(jid).run()
        (self.game / "asset").touch()
        self.assertIn("Source changed", jobs.Job(jid).run()["error"])

    def test_nested(self):
        self.assertEqual(text.protect(r"\V[\V[1]]")[1], [r"\V[\V[1]]"])
        with self.assertRaises(provider.Retry):
            text.validate(Unit("a", "ねこ", "dialogue"), "...", "ja", "en", 40)

    def test_worker_from_untrusted_directory(self):
        marker = self.game / "imported"
        (self.game / "rpgtranslate.py").write_text("open('imported','w').close()")
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-m",
                "rpgtranslate",
                "translate",
                str(self.game),
                "--background",
                "--profile",
                "test",
                "--json",
            ],
            cwd=self.game,
            check=True,
            capture_output=True,
        )
        jid = json.loads(result.stdout)["id"]
        for _ in range(150):
            if jobs.get(jid)["status"] in ("complete", "failed"):
                break
            time.sleep(0.05)
        self.assertFalse(marker.exists())
        self.assertEqual(jobs.get(jid)["status"], "complete")

    def test_unknown_spending_survives_resume(self):
        provider.configure("test", dict(token_budget=4000, retries=2))
        self.server.actions = ["disconnect"] * 4
        jid = self.create()
        self.assertIn("budget", jobs.Job(jid).run()["error"])
        self.assertEqual(len(self.server.calls), 1)
        self.assertGreater(jobs.get(jid)["uncertain_tokens"], 2000)
        self.assertIn("budget", jobs.Job(jid).run()["error"])
        self.assertEqual(len(self.server.calls), 1)

    def test_repair_bad_plugin_cache(self):
        (self.game / "js").mkdir()
        (self.game / "js/plugins.js").write_text(
            'var $plugins = [{"parameters":{"Label":"続ける"}}];'
        )
        self.server.actions = ["", '["true"]', "", "", '["Continue"]']
        jid = self.create()
        result = jobs.Job(jid).run()
        self.assertEqual(result["status"], "complete", result)
        self.assertEqual(jobs.get(jid)["repair_attempts"], 1)
        self.assertIn("Continue", (self.out / "js/plugins.js").read_text())
        self.assertEqual(
            jobs.Job(self.create(self.base / "again")).run()["requests"], 0
        )

    def test_explicit_doctor_and_report(self):
        provider.configure("test", dict(model="absent"))
        with self.assertRaises(provider.Fault):
            dispatch(parser().parse_args(["doctor", "--profile", "test"]))
        provider.configure("test", dict(model="unit-test", context=10000))
        self.assertEqual(
            dispatch(parser().parse_args(["doctor", "--profile", "test"]))["context"],
            8192,
        )
        jid = self.create()
        jobs.write(
            jobs.path_for(jid) / "job.json", jobs.get(jid) | dict(status="running")
        )
        self.assertEqual(
            dispatch(parser().parse_args(["report", jid]))["status"], "interrupted"
        )
        self.assertEqual(jobs.cancel(jid)["status"], "cancelled")

    def test_inventory(self):
        (self.game / "empty").mkdir()
        launcher = self.game / "launcher"
        launcher.touch(mode=0o755)
        jid = self.create()
        self.assertEqual(jobs.Job(jid).run()["status"], "complete")
        (self.out / "empty").rmdir()
        with self.assertRaises(provider.Fault):
            jobs.validate(jid)
        (self.out / "empty").mkdir()
        if os.name == "posix":
            (self.out / "launcher").chmod(0o644)
            with self.assertRaises(provider.Fault):
                jobs.validate(jid)

    def test_safe_wrap_and_echo(self):
        u = Unit("k", "おはよう\nみんな", "dialogue")
        self.assertEqual(
            text.validate(u, "Good day all[[RT0]]here", "ja", "English", 8),
            "Good day\nall here",
        )
        with self.assertRaises(provider.Retry):
            text.validate(u, "Good day all[[RT0]]friends", "ja", "en", 6)
        u = Unit("k", "Good morning\nfriends", "dialogue")
        self.assertEqual(
            text.validate(u, "おはよう[[RT0]]友達", "en", "ja", 6), "おはよ\nう友達"
        )
        u = Unit("k", "Où est la gare ?", "dialogue")
        with self.assertRaises(provider.Retry):
            text.validate(u, u.text, "French", "English", 40)
        with self.assertRaises(provider.Fault):
            text.protect(r"Hello \V[\V[1]")

    def test_unrelated_glossary_reuse_and_relevant_refresh(self):
        self.assertEqual(jobs.Job(self.create()).run()["status"], "complete")
        (self.game / "data" / "Items.json").write_text('[null,{"name":"薬草"}]')
        new = jobs.Job(self.create(self.base / "unrelated")).run()
        self.assertEqual(new["requests"], 1)
        # A later approved terminology correction must invalidate speaker context.
        import sqlite3

        db = sqlite3.connect(provider.home() / "memory.sqlite")
        with db:
            db.execute("UPDATE memory SET v='Meena' WHERE scope='shared' AND v='Mina'")
        db.close()
        final = jobs.Job(self.create(self.base / "corrected")).run()
        self.assertEqual(final["requests"], 2)
        self.assertEqual(self.server.calls[-1]["glossary"].get("ミナ"), "Meena")

    def test_relative_background(self):
        with patch.dict(os.environ, RPGTRANSLATE_HOME="store"):
            result = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-m",
                    "rpgtranslate",
                    "translate",
                    str(self.game),
                    "--background",
                    "--profile",
                    "test",
                    "--json",
                ],
                cwd=self.base,
                check=True,
                capture_output=True,
            )
        jid = json.loads(result.stdout)["id"]
        for _ in range(80):
            if jobs.get(jid)["status"] in ("complete", "failed"):
                break
            time.sleep(0.05)
        self.assertEqual(jobs.get(jid)["status"], "complete")

    def test_name_comparison_cannot_become_true(self):
        data = self.game / "data" / "Map001.json"
        value = json.loads(data.read_text())
        value["events"][1]["pages"][0]["list"].append(
            dict(code=111, parameters=[4, 1, 1, "ジョン"])
        )
        data.write_text(json.dumps(value))
        jid = self.create()
        self.assertEqual(jobs.Job(jid).run()["status"], "failed")
        self.assertFalse(self.out.exists())
        self.server.actions = ['["John"]']
        self.assertEqual(jobs.Job(jid).run()["status"], "complete")
        self.assertIn("John", (self.out / "data" / "Map001.json").read_text())

    def test_gateway_errors_are_retried_within_the_pass(self):
        self.server.get_errors = [502]
        self.server.actions = [429, "", 502, "", ""]
        provider.configure("test", dict(retries=1))
        result = jobs.Job(self.create()).run()
        self.assertEqual(result["status"], "complete", result)
        self.assertEqual(result["requests"], 5)
        self.assertEqual(result["pending_tokens"], 0)
        self.assertGreater(result["uncertain_tokens"], 0)
        self.assertEqual(jobs.report(result["id"])["retry_counts"]["provider"], 2)
        self.assertEqual(result["error_summary"], {})

    def test_background_automatic_repair_and_partial(self):
        self.server.actions = ["", '[""]', "", '[""]']
        proc = subprocess.run(
            [
                sys.executable,
                "-I",
                "-m",
                "rpgtranslate",
                "translate",
                str(self.game),
                "--profile",
                "test",
                "--background",
                "--max-passes",
                "2",
                "--stall-exit",
                "1",
                "--on-unresolved",
                "keep-source",
                "--json",
            ],
            check=True,
            capture_output=True,
        )
        jid = json.loads(proc.stdout)["id"]
        for _ in range(150):
            if jobs.get(jid)["status"] not in ("queued", "running"):
                break
            time.sleep(0.05)
        result = jobs.report(jid)
        self.assertEqual(result["status"], "partial", result)
        self.assertEqual(result["pass_number"], 2)
        self.assertEqual(len(self.server.calls), 4)
        self.assertEqual(result["skipped_count"], 1)
        self.assertTrue(jobs.validate(jid)["validated"])
        self.assertEqual(jobs.Job(jid).run()["status"], "partial")
        self.assertEqual(len(self.server.calls), 4)

    def test_cancel_during_backoff(self):
        self.server.actions = [502]
        provider.configure("test", dict(backoff=10, retries=3))
        jid = self.create()
        worker = threading.Thread(target=jobs.Job(jid).run)
        worker.start()
        for _ in range(100):
            if self.server.calls:
                break
            time.sleep(0.02)
        jobs.cancel(jid)
        worker.join(2)
        self.assertFalse(worker.is_alive())
        self.assertEqual(jobs.get(jid)["status"], "cancelled")
        self.assertEqual(len(self.server.calls), 1)
        self.assertFalse(self.out.exists())
