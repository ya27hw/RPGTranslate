import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from rpgtranslate import ocr, provider


class OCRTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.image = root / "scene.png"
        self.original = b"\x89PNG\r\n\x1a\npixels"
        self.image.write_bytes(self.original)
        self.out = root / "translated.json"
        self.args = SimpleNamespace(
            path=self.image,
            output=self.out,
            ocr_lang="eng",
            profile="test",
            target="fr",
            style="natural",
            source="en",
        )
        self.enterContext(
            patch.dict(os.environ, RPGTRANSLATE_HOME=str(root / "private"))
        )
        self.enterContext(
            patch(
                "rpgtranslate.ocr.subprocess.run",
                return_value=SimpleNamespace(stdout=b"Hello\nMorning\n"),
            )
        )
        self.enterContext(
            patch.object(
                provider.Profile, "models", return_value=[dict(id="test", context=8192)]
            )
        )
        self.calls = []
        self.responses = []

        def respond(profile, frames, account):
            self.calls.append(json.loads(frames[1]["content"])["lines"])
            reply = self.responses.pop(0)
            account(dict(prompt_tokens=10, completion_tokens=5), frames, reply)
            return reply

        self.enterContext(patch.object(provider.Profile, "complete", respond))
        provider.configure(
            "test",
            dict(
                model="test",
                concurrency=1,
                batch=2,
                retries=0,
                backoff=0,
                input_price=1,
                output_price=2,
            ),
        )

    def tearDown(self):
        self.assertEqual(self.image.read_bytes(), self.original)

    def test_budget_and_context_stop_before_inference(self):
        provider.configure("test", dict(token_budget=1))
        with self.assertRaisesRegex(provider.Fault, "budget"):
            ocr.translate_image(self.args)
        provider.configure("test", dict(token_budget=0, context=50))
        with self.assertRaises(provider.Fault):
            ocr.translate_image(self.args)
        self.assertEqual(self.calls, [])
        self.assertFalse(self.out.exists())

    def test_batch_retry_accounting_and_no_overwrite(self):
        provider.configure("test", dict(retries=1))
        self.responses = ['["Bonjour",""]', '["Matin"]']
        report = ocr.translate_image(self.args)
        self.assertEqual([len(rows) for rows in self.calls], [2, 1])
        self.assertEqual(self.calls[1][0]["text"], "Morning")
        self.assertEqual(report["requests"], 2)
        self.assertEqual(report["input_tokens"], 20)
        self.assertEqual(report["output_tokens"], 10)
        self.assertAlmostEqual(report["cost_usd"], 0.00004)
        self.assertEqual(
            json.loads(self.out.read_text()),
            [
                {"original": "Hello", "translation": "Bonjour"},
                {"original": "Morning", "translation": "Matin"},
            ],
        )
        with self.assertRaises(ValueError):
            ocr.translate_image(self.args)

    def test_restart_keeps_validated_rows_and_spent_tokens(self):
        self.responses = ['["Bonjour",""]']
        with self.assertRaises(provider.Fault):
            ocr.translate_image(self.args)
        self.assertFalse(self.out.exists())
        self.responses = ['["Matin"]']
        report = ocr.translate_image(self.args)
        self.assertEqual(report["requests"], 2)
        self.assertEqual(report["input_tokens"], 20)
        self.assertEqual(len(self.calls[1]), 1)
        self.assertEqual(self.calls[1][0]["text"], "Morning")

    def test_resume_refuses_provider_change(self):
        self.responses = ["invalid"]
        with self.assertRaises(provider.Fault):
            ocr.translate_image(self.args)
        provider.configure("test", dict(url="http://localhost:9876/v1", model="test"))
        with self.assertRaisesRegex(provider.Fault, "changed"):
            ocr.translate_image(self.args)
        self.assertEqual(len(self.calls), 1)

    def test_publication_race_preserves_existing_file(self):
        self.responses = ['["Bonjour","Matin"]']
        real_link = os.link

        def collision(src, dest):
            self.out.write_bytes(b"other")
            real_link(src, dest)

        with (
            patch("os.link", side_effect=collision),
            self.assertRaises(FileExistsError),
        ):
            ocr.translate_image(self.args)
        self.assertEqual(self.out.read_bytes(), b"other")
