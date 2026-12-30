import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rpgtranslate import prompt_profiles as profiles


class PromptProfiles(unittest.TestCase):
    def test_roundtrip(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.dict("os.environ", RPGTRANSLATE_HOME=directory),
        ):
            path = Path(directory) / "export.json"
            profiles.export_prompt(path, "A", "One\n二")
            self.assertEqual(profiles.read_prompt(path), ("A", "One\n二"))
            self.assertEqual(set(json.loads(path.read_text())), {"name", "prompt"})
            profiles.save("first", "A", "One\n二")
            self.assertEqual(profiles.load("first")[1], "A")
            self.assertEqual(profiles.load("second")[1], "Default")
            profiles.save("second", "B", "Two")
            self.assertEqual(profiles.load("first")[0]["A"], "One\n二")
            for value in ["", None, "x" * 4097]:
                path.write_text(json.dumps({"name": "A", "prompt": value}))
                with self.assertRaises(ValueError):
                    profiles.read_prompt(path)
