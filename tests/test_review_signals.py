import unittest
import csv
import tempfile
import os
from pathlib import Path
from unittest.mock import patch
from rpgtranslate import editor, pipeline, text
from rpgtranslate.base import Unit
from test_editor import fixture


class ReviewSignals(unittest.TestCase):
    def test_review_signals(self):
        line = Unit(
            "k",
            r"Please take ２ apples to the old tower before sunrise. \V[7]",
            "dialogue",
        )
        self.assertIn(
            "number", text.quality_warning(line, r"Bring 3 apples before dawn. \V[7]")
        )
        self.assertFalse(
            text.quality_warning(
                line, r"Bring 2 apples to the tower before dawn. \V[7]"
            )
        )
        line = Unit(
            "k", "Please take these apples to the old tower before sunrise.", "dialogue"
        )
        self.assertIn("short", text.quality_warning(line, "Yes"))
        self.assertIn(
            "repeated",
            text.quality_warning(line, "Bring them bring them bring them bring them"),
        )
        self.assertFalse(
            text.quality_warning(
                Unit("k", "No no no no", "dialogue"), "Non non non non"
            )
        )

    def test_glossary_index_preserves_order_and_overlap(self):
        terms = {str(i): str(-i) for i in range(180)}
        terms.update({"薬": "Potion", "薬草": "Herb", "草": "Grass", "100薬": "Bundle"})
        lookup = pipeline.Glossary(terms)
        for phrase in ["", "100薬草", "123456789", "草薬草", "nothing"]:
            self.assertEqual(
                list(lookup.matches(phrase)),
                [(k, v) for k, v in terms.items() if k in phrase],
            )

    def test_omission_visible_in_csv(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(os.environ, RPGTRANSLATE_HOME=tmp + "/state"),
        ):
            root = fixture(Path(tmp) / "game")
            (root / "data/Items.json").write_text(
                '[null,{"name":"Blue","description":"Collect 30 stones today"}]'
            )
            project = editor.Project(root, "fr", "en")
            try:
                project.edit(1, "Ramassez des pierres")
                dest = Path(tmp) / "review.csv"
                project.export_csv(dest)
                with dest.open(encoding="utf8") as stream:
                    row = list(csv.DictReader(stream))[1]
                self.assertIn("number", row["issue"])
                self.assertEqual(project.rows[1].value, "Ramassez des pierres")
            finally:
                project.close()
