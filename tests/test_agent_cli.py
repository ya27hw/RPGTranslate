"""The portable entry point works without connecting to any translation service."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rpgtranslate import cli, text


class AgentCLI(unittest.TestCase):
    def test_json_preview_and_install(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        destination = base / "local skills"
        self.enterContext(
            patch.object(cli.provider, "load", side_effect=AssertionError)
        )
        for flags, field in ((["--dry-run"], "would_install"), ([], "installed")):
            with redirect_stdout(StringIO()) as output:
                code = cli.main(["install-skills", str(destination), *flags, "--json"])
            self.assertEqual(code, 0)
            result = json.loads(output.getvalue())
            self.assertEqual(result[field], ["rpgtranslate", "rpgtranslate-review"])
            self.assertEqual(destination.exists(), not flags)
        custom = destination / "rpgtranslate" / "SKILL.md"
        custom.write_text("user's changes")
        with redirect_stdout(StringIO()) as output:
            code = cli.main(["--json", "install-skills", str(destination), "--replace"])
        self.assertEqual(code, 2)
        self.assertIn("error", json.loads(output.getvalue()))
        self.assertEqual(custom.read_text(), "user's changes")

    def test_register_guidance_applies_to_single_and_batched_lines(self):
        for lines in [
            [{"text": "one"}],
            [{"text": "one", "before": []}, {"text": "two"}],
        ]:
            rules, data = text.messages(lines, "ja", "en", "brief", {}, {})
            self.assertEqual(json.loads(data["content"])["lines"], lines)
            self.assertIn("strong language", rules["content"])
            self.assertIn("playful diminutives", rules["content"])
            self.assertIn("Never censor or intensify", rules["content"])
