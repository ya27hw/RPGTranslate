"""Isolated provider tests. No provider, account or network is needed."""

import io
import json
import os
import tempfile
import time
import unittest
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from datetime import datetime
from email.utils import formatdate
from pathlib import Path
from unittest.mock import MagicMock, patch

from rpgtranslate import astra, provider, text


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(
            patch.dict(
                os.environ,
                RPGTRANSLATE_HOME=str(self.root / "app"),
                CODEX_HOME=str(self.root),
                TRANSLATION_TOKEN="credential-a",
            )
        )
        self.enterContext(
            patch("rpgtranslate.astra.executable", return_value=str(self.root / "fake"))
        )

    def cli(self, body, signed_in=True):
        program = self.root / "fake"
        if signed_in:
            body = (
                "if sys.argv[1] == 'login':\n"
                "    print('Logged in using ChatGPT', file=sys.stderr)\n"
                "    sys.exit(0)\n"
            ) + body
        program.write_text(
            "#!/usr/bin/env python3\nimport sys, os, json, time\nfrom pathlib import Path\n"
            + body
        )
        program.chmod(0o700)
        return provider.astra_profile()

    def messages(self):
        return text.messages(
            [{"id": 0, "text": "Start", "kind": "menu"}],
            "en",
            "fr",
            "faithful",
            {},
            {},
        )

    def test_profile_storage_keeps_existing_profiles_and_model_pin(self):
        provider.configure(
            "demo",
            {
                "url": "http://localhost:8080/api",
                "key_env": "TRANSLATION_TOKEN",
                "concurrency": 5,
            },
        )
        previous = provider.profiles()["demo"]
        provider.configure("cloud", {"adapter": "codex"})
        provider.configure("cloud", {"batch": 40, "concurrency": None, "adapter": None})
        cfg = provider.load("cloud")
        self.assertEqual(cfg, provider.astra_profile(batch=40))
        self.assertIsInstance(replace(cfg, concurrency=2), astra.Astra)
        self.assertTrue(cfg.adaptive)
        self.assertFalse(provider.load("demo").adaptive)
        self.assertEqual(provider.profiles()["demo"], previous)
        self.assertNotIn("credential-a", json.dumps(provider.profiles()))
        for option in [
            {"model": "anything-else"},
            {"url": "https://example.com"},
            {"key_env": "TOKEN"},
            {"strata_profile": "other"},
            {"token_budget": 5},
        ]:
            with self.subTest(option=option), self.assertRaises(provider.Fault):
                provider.from_options(asdict(cfg) | option)
        with self.assertRaises(provider.Fault):
            provider.from_options({"adapter": "other"})
        with self.assertRaises(provider.Fault):
            provider.configure("cloud", {"url": "https://example.invalid"})
        provider.configure("cloud", {"adapter": "api"})
        self.assertEqual(provider.load("cloud"), provider.Profile())

    def test_identity_detects_a_changed_credential_without_storing_it(self):
        cfg = provider.Profile(key_env="TRANSLATION_TOKEN")
        identity = provider.profile_identity(cfg)
        self.assertEqual(identity, provider.profile_identity(replace(cfg)))
        self.assertNotIn("credential-a", identity)
        with patch.dict(os.environ, TRANSLATION_TOKEN="credential-b"):
            self.assertNotEqual(identity, provider.profile_identity(cfg))
        cfg = provider.astra_profile()
        auth = self.root / "auth.json"
        with self.assertRaises(provider.Fault):
            provider.profile_identity(cfg)
        auth.write_text("x")
        with patch.object(
            Path, "read_text", side_effect=AssertionError("never read Codex secrets")
        ):
            old = provider.profile_identity(cfg)
            auth.unlink()
            auth.write_text("placeholder")
            self.assertNotEqual(old, provider.profile_identity(cfg))

    def test_login_and_pinned_request_are_local_and_ephemeral(self):
        cfg = self.cli("""
if sys.argv[1]=='login':
    print("Logged in using ChatGPT",file=sys.stderr)
    sys.exit(0)
assert 'OPENAI_API_KEY' not in os.environ
assert '--ephemeral' in sys.argv and '--ignore-user-config' in sys.argv
assert sys.argv[sys.argv.index('--sandbox')+1]=='read-only'
assert sys.argv[sys.argv.index('--model')+1]=='gpt-6.3-astra'
assert 'Start' not in str(sys.argv)
prompt=sys.stdin.read()
assert '"target":"fr"' in prompt
schema=json.loads(Path(sys.argv[sys.argv.index('--output-schema')+1]).read_text())
assert schema["required"]==["0"]
print("model: gpt-6.3-astra",file=sys.stderr)
print("provider: openai",file=sys.stderr)
print("user",file=sys.stderr)
print(prompt,file=sys.stderr)
Path(sys.argv[sys.argv.index('--output-last-message')+1]).write_text('{"0":"Debut"}')
""")
        with patch.dict(os.environ, OPENAI_API_KEY="ignored"):
            self.assertEqual(cfg.check_model(), "pinned")
            self.assertEqual(cfg.models()[0]["id"], astra.MODEL)
            account = MagicMock()
            messages = self.messages()
            cfg._control = provider.RunControl()
            answer = cfg.complete(messages, account)
        self.assertEqual(text.parse_reply(answer, 1), ["Debut"])
        self.assertEqual(len(cfg._control.telemetry()[1]), 1)
        account.assert_called_once_with(None, messages, answer)

    def test_no_key_login_or_provider_substitution(self):
        cfg = self.cli("print('Logged in using an API key')\n", signed_in=False)
        with self.assertRaisesRegex(provider.Fault, "ChatGPT"):
            cfg.check_model()
        with self.assertRaisesRegex(provider.Fault, "ChatGPT"):
            cfg.complete(self.messages(), MagicMock())
        for diagnostics in [
            "provider: openai\\nmodel: substituted",
            "provider: local\\nmodel: gpt-6.3-astra",
            "user\\nmodel: gpt-6.3-astra\\nprovider: openai",
        ]:
            cfg = self.cli(f"""
print('{diagnostics}',file=sys.stderr)
Path(sys.argv[sys.argv.index('--output-last-message')+1]).write_text('{{"0":"Debut"}}')
""")
            with (
                self.subTest(diagnostics=diagnostics),
                self.assertRaisesRegex(provider.Fault, "verify"),
            ):
                cfg.complete(self.messages(), MagicMock())

    def test_stored_codex_profile_reaches_the_desktop_draft_and_export(self):
        from rpgtranslate import editor
        from test_editor import fixture

        self.cli("""
prompt = sys.stdin.read()
lines = json.loads(prompt.splitlines()[-1])['lines']
result = {str(row['id']): ('Ouvrir' if row['text']=='Open' else 'Somme [[RT0]]')
          for row in lines}
print('provider: openai',file=sys.stderr)
print('model: gpt-6.3-astra',file=sys.stderr)
Path(sys.argv[sys.argv.index('--output-last-message')+1]).write_text(json.dumps(result))
""")
        provider.configure("cloud", {"adapter": "codex"})
        draft = editor.Project(fixture(self.root / "input"), "fr", "en")
        self.addCleanup(draft.close)
        with patch.object(
            provider.Profile, "request", side_effect=AssertionError("No API fallback")
        ):
            draft.fill(provider.load("cloud"))
        self.assertEqual([r.value for r in draft.rows], ["Ouvrir", "Somme %1"])
        self.assertEqual(draft.export(self.root / "result")["patch"], "verified")

    def test_cli_rejects_an_unavailable_service_without_exposing_the_prompt(self):
        cfg = self.cli("""
print("user", file=sys.stderr)
print(sys.stdin.read(), file=sys.stderr)
print("ERROR: Rate limit, try again in 90 seconds.", file=sys.stderr)
sys.exit(1)
""")
        messages = self.messages()
        messages[0]["content"] += " Private game data mentions usage limit 401."
        with self.assertRaises(provider.RateLimited) as error:
            cfg.complete(messages, MagicMock())
        self.assertNotIn("Private", str(error.exception))
        self.assertAlmostEqual(error.exception.reset_at, time.time() + 90, delta=2)

    def test_stop_and_timeout_terminate_only_the_active_child(self):
        cfg = self.cli(
            'Path(os.environ["CODEX_HOME"],"started").touch()\ntime.sleep(10)\n'
        )
        ctrl = cfg._control = provider.RunControl()
        with ThreadPoolExecutor(1) as pool:
            future = pool.submit(cfg.complete, self.messages(), MagicMock())
            deadline = time.monotonic() + 3
            while not (self.root / "started").exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertTrue((self.root / "started").exists())
            self.assertEqual(ctrl.telemetry()[0], 1)
            ctrl.set()
            with self.assertRaisesRegex(provider.Fault, "Stopped"):
                future.result(2)
        self.assertEqual(ctrl.telemetry()[0], 0)
        cfg = replace(cfg, timeout=0.15)
        with self.assertRaisesRegex(provider.Transient, "timed out"):
            cfg.complete(self.messages(), MagicMock())

    def test_reset_dates_and_durations(self):
        now = datetime(2027, 5, 1, 21).timestamp()
        with patch("time.time", return_value=now):
            self.assertEqual(
                provider.http_failure(
                    429,
                    {
                        "X-RateLimit-Reset-Requests": "2m30s",
                        "X-RateLimit-Reset-Tokens": "5m",
                        "X-RateLimit-Remaining-Tokens": "100",
                    },
                ).reset_at,
                now + 150,
            )
            self.assertEqual(
                provider.http_failure(429, {"Retry-After-Ms": "250"}).reset_at,
                now + 0.25,
            )
            self.assertEqual(astra._reset("try again in 2 hours 5 minutes"), now + 7500)
            self.assertEqual(astra._reset("try again at 10:30 PM."), now + 5400)
            self.assertEqual(
                astra._reset("try again at 2:00 AM."),
                datetime(2027, 5, 2, 2).timestamp(),
            )
            self.assertEqual(
                astra._reset("try again at May 4, 2027, 3:25 PM"),
                datetime(2027, 5, 4, 15, 25).timestamp(),
            )
            self.assertIsNone(astra._reset("try again at 2:00 AM CET"))
            self.assertIsNone(astra._reset("try again in 2 fortnights"))

    def test_http_dates_quota_and_api_error_paths(self):
        now = 1_800_000_000
        with patch("time.time", return_value=now):
            for value, expected in [
                ("3600", 3600),
                (formatdate(now + 100, usegmt=True), 100),
                ("0.5", 0.5),
            ]:
                err = provider.http_failure(429, {"Retry-After": value})
                self.assertIsInstance(err, provider.RateLimited)
                self.assertEqual(err.reset_at, now + expected)
            self.assertIsNone(
                provider.http_failure(429, {"retry-after": "oops"}).reset_at
            )
            self.assertIs(
                type(
                    provider.http_failure(
                        429, {}, b'{"error":{"code":"insufficient_quota"}}'
                    )
                ),
                provider.Fault,
            )
            self.assertIs(
                type(provider.http_failure(401, {"retry-after": "900"})), provider.Fault
            )
            self.assertIs(type(provider.http_failure(503, {})), provider.Transient)
            self.assertEqual(
                provider.http_failure(503, {"retry-after": "12"}).reset_at, now + 12
            )
            self.assertEqual(
                provider.http_failure(
                    429, {"x-ratelimit-reset": str((now + 123) * 1000)}
                ).reset_at,
                now + 123,
            )
            cfg = provider.Profile()
            with patch("urllib.request.build_opener") as opener:
                body = io.BytesIO(b'{"error":"private"}')
                opener.return_value.open.side_effect = urllib.error.HTTPError(
                    "http://localhost/", 429, "busy", {"Retry-After": "120"}, body
                )
                with self.assertRaises(provider.RateLimited) as caught:
                    cfg.models()
                self.assertEqual(caught.exception.reset_at, now + 120)
                self.assertNotIn("private", str(caught.exception))
                self.assertTrue(body.closed)
            cfg._control = provider.RunControl()
            with patch("http.client.HTTPConnection") as factory:
                response = (
                    factory.return_value.getresponse.return_value.__enter__.return_value
                )
                response.status = 429
                response.headers = {"Retry-After": "90"}
                response.read.return_value = b""
                with self.assertRaises(provider.RateLimited) as caught:
                    cfg.models()
                self.assertEqual(caught.exception.reset_at, now + 90)

    def test_cli_reset_signals_and_bad_arguments(self):
        with patch("time.time", return_value=1_800_000_000):
            for msg, seconds in [
                ("rate limit retry-after: 10", 10),
                ("Usage limit. Try again in 2 minutes.", 120),
                ('"usage_limit_reached","resets_at":1800000200', 200),
            ]:
                error = astra._failure(msg)
                self.assertIsInstance(error, provider.RateLimited)
                self.assertEqual(error.reset_at, 1_800_000_000 + seconds)
            self.assertIs(type(astra._failure("Usage limit reached")), provider.Fault)
            self.assertIs(type(astra._failure("Unauthorized")), provider.Fault)
            self.assertIs(type(astra._failure("Connection failed")), provider.Transient)
            self.assertNotIn("private", str(astra._failure("private")))

    def test_context_compaction_never_erases_unseen_or_translated_neighbors(self):
        rows = [
            dict(id=0, kind="dialogue", text="First", scene=1),
            dict(
                id=1,
                kind="dialogue",
                text="Second",
                scene=1,
                before=[{"source": "First"}],
            ),
            dict(
                id=2,
                kind="dialogue",
                text="Third",
                scene=2,
                before=[{"source": "Second"}],
            ),
            dict(
                id=3,
                kind="dialogue",
                text="Fourth",
                scene=2,
                before=[{"source": "Third", "translation": "Context"}],
            ),
        ]
        messages = text.messages(rows, "en", "fr", "faithful", {}, {})
        prompt, _ = astra._format(messages)
        lines = json.loads(prompt.decode().splitlines()[-1])["lines"]
        self.assertNotIn("before", lines[1])
        self.assertEqual(lines[2]["before"], rows[2]["before"])
        self.assertEqual(lines[3]["before"], rows[3]["before"])


class DesktopPicker(unittest.TestCase):
    def test_explicit_selection_saves_codex_without_http(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        try:
            from PySide6.QtWidgets import QApplication
            from rpgtranslate.gui.connection import Connection, NEW_CODEX, destination
        except ImportError:
            self.skipTest("Desktop extra required")
        app = QApplication.instance() or QApplication([])
        self.assertIsNotNone(app)
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, RPGTRANSLATE_HOME=temp))
        provider.configure(
            "codex-astra", {"url": "http://localhost:1234/v1", "adaptive": True}
        )
        with (
            patch.object(provider.Profile, "request", side_effect=AssertionError),
            patch.object(astra, "_run", side_effect=AssertionError),
        ):
            dialog = Connection(None)
            self.addCleanup(dialog.close)
            self.assertEqual(dialog.profiles.currentData(), "codex-astra")
            dialog.profiles.setCurrentIndex(dialog.profiles.findData(NEW_CODEX))
            self.assertEqual(dialog.model.currentText(), astra.MODEL)
            self.assertTrue(dialog.url.isHidden())
            self.assertTrue(dialog.key.isHidden())
            self.assertTrue(dialog.adaptive.isChecked())
            self.assertIn("ChatGPT", destination(dialog.profile()))
            dialog.use.click()
            name, selection = dialog.selection
            self.assertNotEqual(name, "codex-astra")
            self.assertEqual(provider.load(name), selection)
            self.assertEqual(provider.load("codex-astra").adapter, "api")
            reopened = Connection(None, name)
            self.addCleanup(reopened.close)
            self.assertEqual(reopened.profile(), selection)
