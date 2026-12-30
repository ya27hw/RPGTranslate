"""Use temporary skills directories only. No agent, login or server is needed."""

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rpgtranslate import agent_install as installer
from rpgtranslate.provider import Fault


class AgentInstall(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.root = self.base / "My Agent" / "skills"

    def test_packaged_pair_and_read_only_preview(self):
        names = ["rpgtranslate", "rpgtranslate-review"]
        preview = installer.install(self.root, dry_run=True)
        self.assertEqual(preview["would_install"], names)
        self.assertFalse(self.root.parent.exists())
        result = installer.install(self.root)
        self.assertEqual(json.loads(json.dumps(result))["installed"], names)
        self.assertEqual(set(self.root.iterdir()), {self.root / name for name in names})
        for name in names:
            folder = self.root / name
            self.assertIn(f"name: {name}\n", (folder / "SKILL.md").read_text("utf-8"))
            self.assertTrue((folder / "agents/openai.yaml").is_file())
        with patch.object(installer, "_publish", side_effect=AssertionError):
            self.assertEqual(installer.install(self.root)["unchanged"], names)

    def test_conflict_on_second_skill_prevents_partial_install(self):
        other = self.root / "unrelated"
        other.mkdir(parents=True)
        (other / "SKILL.md").write_text("custom")
        second = self.root / "rpgtranslate-review"
        second.mkdir()
        (second / "SKILL.md").write_text("unmanaged")
        for replace in (True, False):
            with self.assertRaises(Fault):
                installer.install(self.root, replace=replace)
        self.assertFalse((self.root / "rpgtranslate").exists())
        self.assertEqual((second / "SKILL.md").read_text(), "unmanaged")
        self.assertEqual((other / "SKILL.md").read_text(), "custom")

    def test_missing_packaged_resource_does_not_create_destination(self):
        with patch.object(installer, "files", return_value=self.base):
            with self.assertRaisesRegex(Fault, "packaged"):
                installer.install(self.root)
        self.assertFalse(self.root.parent.exists())

    def test_reject_file_and_dangling_link_before_install(self):
        self.root.parent.mkdir()
        self.root.write_text("custom")
        with self.assertRaises(Fault):
            installer.install(self.root)
        self.assertEqual(self.root.read_text(), "custom")
        self.root.unlink()
        if os.name != "nt":
            self.root.symlink_to(self.base / "missing", target_is_directory=True)
            with self.assertRaises(Fault):
                installer.install(self.root, dry_run=True)
            self.assertFalse((self.base / "missing").exists())

    def test_only_unchanged_managed_skills_can_upgrade(self):
        installer.install(self.root)
        name = "rpgtranslate"
        path = self.root / name / "SKILL.md"
        original = path.read_bytes()
        bundles = {n: installer._bundle(n) for n in installer._SKILLS}
        bundles[name]["SKILL.md"] += b"\nUpdated\n"
        with patch.object(installer, "_bundle", side_effect=bundles.__getitem__):
            with self.assertRaisesRegex(Fault, "--replace"):
                installer.install(self.root)
            preview = installer.install(self.root, replace=True, dry_run=True)
            self.assertEqual(preview["would_update"], [name])
            self.assertEqual(path.read_bytes(), original)
            result = installer.install(self.root, replace=True)
            self.assertEqual(result["updated"], [name])
            self.assertEqual(result["unchanged"], ["rpgtranslate-review"])
            self.assertEqual(path.read_bytes(), bundles[name]["SKILL.md"])
            self.assertFalse(installer.install(self.root)["updated"])

    def test_protect_local_changes_even_with_replace(self):
        for rel in (
            "SKILL.md",
            "agents/openai.yaml",
            "agents/extra",
            ".rpgtranslate.json",
        ):
            with self.subTest(rel=rel):
                root = self.base / rel
                installer.install(root)
                custom = root / "rpgtranslate-review" / rel
                custom.write_text("mine")
                with self.assertRaises(Fault):
                    installer.install(root, replace=True)
                self.assertEqual(custom.read_text(), "mine")

    @unittest.skipIf(os.name == "nt", "Creating symbolic links can require privileges")
    def test_refuse_redirects_in_every_part_of_the_path(self):
        for name in (
            "agent",
            "skills",
            "rpgtranslate",
            "agents",
            "openai.yaml",
            "SKILL.md",
            ".rpgtranslate.json",
        ):
            with (
                self.subTest(name=name),
                tempfile.TemporaryDirectory(dir=self.base) as td,
            ):
                root = Path(td) / "agent/skills"
                installer.install(root)
                path = next(p for p in Path(td).rglob("*") if p.name == name)
                elsewhere = Path(td) / "moved"
                path.rename(elsewhere)
                path.symlink_to(elsewhere, target_is_directory=elsewhere.is_dir())
                with self.assertRaises(Fault):
                    installer.install(root, replace=True)
                self.assertTrue(path.is_symlink())
                self.assertTrue(elsewhere.exists())

    def test_rollback_on_second_publish_failure(self):
        installer.install(self.root)
        before = {f: f.read_bytes() for f in self.root.rglob("*") if f.is_file()}
        rename, bundle = Path.rename, installer._bundle

        def publish(source, target):
            if (
                target == self.root / "rpgtranslate-review"
                and source.name == target.name
            ):
                raise OSError("simulated failure")
            return rename(source, target)

        def upgraded(name):
            return bundle(name) | {"SKILL.md": b"New data"}

        with (
            patch.object(installer, "_bundle", upgraded),
            patch.object(Path, "rename", publish),
        ):
            with self.assertRaisesRegex(OSError, "simulated failure"):
                installer.install(self.root, replace=True)
        self.assertEqual(
            before, {f: f.read_bytes() for f in self.root.rglob("*") if f.is_file()}
        )
