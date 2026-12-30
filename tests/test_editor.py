"""Private drafts and explicit publication, using generated records only."""

import json
import os
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from rpgtranslate import editor, games, jobs, provider


def fixture(root):
    data = root / "data"
    data.mkdir(parents=True)
    (data / "System.json").write_text('{"advanced":{}}')
    (data / "Items.json").write_text(
        json.dumps([None, dict(name="Open", description="Total: %1")])
    )
    return root


class DraftTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.enterContext(
            patch.dict(os.environ, RPGTRANSLATE_HOME=str(self.root / "private"))
        )
        self.source = fixture(self.root / "input")
        self.before = games.manifest(self.source)
        self.out = self.root / "output"

    def project(self, source=None, target="fr"):
        p = editor.Project(source or self.source, target)
        self.addCleanup(p.close)
        return p

    def test_abrupt_worker_exit_preserves_committed_draft(self):
        import subprocess
        import sys

        child = subprocess.run(
            [
                sys.executable,
                "-c",
                """
import os, sys
from rpgtranslate.editor import Project
p = Project(sys.argv[1],"fr")
p.edit(0,"Ouvrir")
p.flag(0)
os._exit(23)
""",
                str(self.source),
            ],
            timeout=15,
        )
        self.assertEqual(child.returncode, 23)
        project = self.project()
        self.assertEqual(project.rows[0].value, "Ouvrir")
        self.assertTrue(project.rows[0].flagged)
        self.assertEqual(games.manifest(self.source), self.before)

    def test_existing_draft_survives_language_detection_change(self):
        (self.source / "data/Items.json").write_text('[null,{"name":"你好・世界"}]')
        p = editor.Project(self.source, "fr", "ja")
        p.edit(0, "Bonjour")
        p.close()
        reopened = self.project()
        self.assertEqual(reopened.id, p.id)
        self.assertEqual(reopened.rows[0].value, "Bonjour")

    def test_review_roundtrip(self):
        import csv

        p = self.project()
        value = '日本語, "test"\n\\V[1]'
        p.update_rows([(p.rows[0], value)])
        with self.assertRaises(provider.Fault):
            p.export_csv(self.source / "review.csv")
        p.export_csv(self.out)
        with self.out.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(rows[0]["translated"], value)
        self.assertEqual(len(rows), len(p.by_location))
        p.reset_translations()
        p.close()
        self.assertEqual(self.project().done, 0)
        self.assertEqual(games.manifest(self.source), self.before)

    def test_manual_restart_and_readback(self):
        with patch.object(provider.Profile, "request", side_effect=AssertionError):
            p = self.project()
            self.assertEqual(len(p.rows), 2)
            p.edit(0, "Ouvrir")
            p.close()
            other = self.project(target="de")
            self.assertEqual(other.done, 0)
            p = self.project()
            self.assertEqual(p.rows[0].value, "Ouvrir")
            with self.assertRaises(provider.Fault):
                p.edit(1, "Total")
            with self.assertRaises(provider.Fault):
                p.edit(1, "Total %2")
            p.edit(1, "Somme : %1")
            p.export(self.out)
            saved = json.loads((self.out / "data/Items.json").read_text())[1]
            self.assertEqual(saved, {"name": "Ouvrir", "description": "Somme : %1"})
            self.assertEqual(games.manifest(self.source), self.before)
            self.assertFalse((provider.home() / "memory.sqlite").exists())

    def test_explicit_partial_and_unsafe_destinations(self):
        p = self.project()
        p.edit(0, "Ouvrir")
        for dest in (
            self.out,
            self.source,
            self.source / "nested",
            provider.home() / "out",
        ):
            with self.assertRaises(provider.Fault):
                p.export(dest, keep_source=dest != self.out)
        self.assertFalse(self.out.exists())
        result = p.export(self.out, keep_source=True)
        self.assertEqual(result["remaining"], 1)
        self.assertEqual(
            json.loads((self.out / "data/Items.json").read_text())[1]["description"],
            "Total: %1",
        )
        with self.assertRaises(provider.Fault):
            p.export(self.out, keep_source=True)

    def test_changed_source_and_second_window(self):
        p = self.project()
        with self.assertRaises(provider.Fault):
            self.project()
        (self.source / "added").touch()
        with self.assertRaisesRegex(provider.Fault, "changed"):
            p.export(self.out, keep_source=True)
        self.assertFalse(self.out.exists())

    def test_archive_and_clear(self):
        z = self.root / "archive.zip"
        with zipfile.ZipFile(z, "w") as f:
            for path in self.source.rglob("*.json"):
                f.write(path, path.relative_to(self.source))
        p = self.project(z)
        p.edit(0, "Ouvrir")
        p.edit(0, "")
        self.assertEqual(p.done, 0)
        p.export(self.out, keep_source=True)
        self.assertEqual(games.manifest(self.out), self.before)

    def test_translate_only_missing_and_persist(self):
        p = self.project()
        p.edit(0, "Ouvrir")
        requests = []

        def respond(profile, route, payload=None):
            if route == "/models":
                return {"data": [{"id": "mock", "context_length": 8192}]}
            requests.append(json.loads(payload["messages"][1]["content"])["lines"])
            return {
                "choices": [{"message": {"content": json.dumps(["Somme : [[RT0]]"])}}]
            }

        with patch.object(provider.Profile, "request", respond):
            p.fill(provider.Profile())
        self.assertEqual(len(requests), 1)
        self.assertEqual([u["text"] for u in requests[0]], ["Total: [[RT0]]"])
        self.assertFalse(self.out.exists())
        p.close()
        p = self.project()
        self.assertEqual([r.value for r in p.rows], ["Ouvrir", "Somme : %1"])
        p.export(self.out)

    def test_cancel_before_network(self):
        p = self.project()
        stop = threading.Event()
        stop.set()
        with patch.object(provider.Profile, "request", side_effect=AssertionError):
            with self.assertRaises(jobs.Cancelled):
                p.fill(provider.Profile(), stop=stop)
        self.assertEqual(p.done, 0)

    def test_linked_names_and_comparisons(self):
        data = self.source / "data"
        (data / "Actors.json").write_text(
            json.dumps([None, {"name": "Blue"}, {"name": "Green"}])
        )
        commands = [dict(code=111, parameters=[4, 1, 1, "Blue"])]
        (data / "Map001.json").write_text(
            json.dumps(dict(events=[None, dict(pages=[dict(list=commands)])]))
        )
        p = self.project()
        ids = {row.unit.text: i for i, row in enumerate(p.rows)}
        self.assertEqual(len(p.rows[ids["Blue"]].places), 2)
        p.edit(ids["Blue"], "Vert")
        p.edit(ids["Green"], "Vert")
        with self.assertRaisesRegex(provider.Fault, "distinct"):
            p.export(self.out, keep_source=True)
        p.edit(ids["Blue"], "Bleu")
        p.export(self.out, keep_source=True)
        self.assertIn("Bleu", (self.out / "data/Map001.json").read_text())

    def test_windows_line_endings(self):
        from rpgtranslate.base import Unit

        unit = Unit("a", "First\r\nSecond", "description")
        self.assertEqual(editor.checked(unit, "Un\nDeux", "en", "fr"), "Un\r\nDeux")
