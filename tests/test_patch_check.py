"""Recheck separately published folders against the open local draft."""

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rpgtranslate import editor, games, provider
from test_editor import fixture


class PatchChecks(unittest.TestCase):
    def setUp(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, RPGTRANSLATE_HOME=str(base / "state")))
        self.enterContext(
            patch.object(provider.Profile, "request", side_effect=AssertionError)
        )
        self.src = fixture(base / "input")
        self.out = base / "copy"
        self.p = editor.Project(self.src, "fr")
        self.addCleanup(self.p.close)

    def test_no_edits_and_copied_originals_are_not_patches(self):
        result = self.p.export(self.out, keep_source=True)
        self.assertEqual(result["patch"], "unchanged")
        self.p.edit(0, "Open")
        self.p.edit(1, "Total: %1")
        result = self.p.verify(self.out)
        self.assertEqual(result["patch"], "unchanged")
        self.assertEqual(result["changed"], 0)
        self.assertEqual(result["remaining"], 0)

    def test_partial_reopen_stale_and_changed_files(self):
        self.p.edit(0, "Ouvrir")
        result = self.p.export(self.out, keep_source=True)
        self.assertEqual(result["patch"], "partial")
        self.assertEqual(result["changed"], 1)
        self.p.close()
        p = editor.Project(self.src, "fr")
        self.addCleanup(p.close)
        self.assertEqual(p.verify(self.out)["patch"], "partial")
        p.edit(1, "Somme %1")
        self.assertEqual(p.verify(self.out)["patch"], "mismatch")
        second = self.out.with_name("second")
        self.assertEqual(p.export(second)["patch"], "verified")
        self.assertEqual(p.verify(second)["changed"], 2)
        self.assertEqual(p.verify(self.out)["patch"], "mismatch")
        file = second / "data/Items.json"
        file.write_text(file.read_text().replace("Ouvrir", "Wrong"))
        result = p.verify(second)
        self.assertEqual(result["patch"], "mismatch")
        self.assertIn("data/Items.json", result["differences"])

    def test_unpatched_copy_and_unrelated_changes(self):
        self.p.edit(0, "Ouvrir")
        shutil.copytree(self.src, self.out)
        self.assertEqual(self.p.verify(self.out)["patch"], "unchanged")
        other = self.out.with_name("other")
        self.p.export(other, keep_source=True)
        (other / "Game.rgss2a").touch()
        self.assertEqual(self.p.verify(other)["patch"], "mismatch")
        (other / "data/Items.json").unlink()
        self.assertIn("data/Items.json", self.p.verify(other)["differences"])

    def test_declines_source_symlinks_and_missing_folder(self):
        before = games.manifest(self.src)
        with self.assertRaises(provider.Fault):
            self.p.verify(self.src)
        with self.assertRaises(provider.Fault):
            self.p.verify(self.out)
        self.out.symlink_to(self.src)
        with self.assertRaises(provider.Fault):
            self.p.verify(self.out)
        self.assertEqual(before, games.manifest(self.src))
