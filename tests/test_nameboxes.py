"""Static, generated MV/MZ fixtures. No plugins or game code are executed."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from rpgtranslate import modern, nameboxes, text
from rpgtranslate.base import Unit


class NameBoxTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "CommonEvents.json"

    def document(self, *lines, engine="mv"):
        commands = [{"code": 401, "parameters": [s]} for s in lines]
        raw = json.dumps([{"list": commands}], ensure_ascii=False).encode()
        self.path.write_bytes(raw)
        plain = modern.parse(self.path, engine)
        doc = nameboxes.expand(plain)
        self.assertEqual(doc.units[: len(plain.units)], plain.units)
        self.assertEqual(doc.render({}), raw)
        return doc

    def roundtrip(self, doc, edits, engine="mv"):
        rendered = doc.render(edits)
        self.path.write_bytes(rendered)
        again = nameboxes.expand(modern.parse(self.path, engine))
        self.assertEqual([u.key for u in again.units], [u.key for u in doc.units])
        self.assertEqual(
            {u.key: u.text for u in again.units}, nameboxes.expected(doc, edits)
        )
        return again

    def test_body_and_name_are_independent_and_preserve_original_spacing(self):
        for engine in ("mv", "mz"):
            with self.subTest(engine=engine):
                doc = self.document(r"\n<  先生 >おはよう！", engine=engine)
                line, label = doc.units
                self.assertEqual(line.kind, "dialogue")
                self.assertEqual(label.kind, "speaker")
                self.assertTrue(label.context.startswith("namebox "))
                self.assertEqual(label.text, "先生")
                self.assertEqual(nameboxes.speaker(line), "先生")
                self.assertEqual(nameboxes.speaker(label), "")
                self.assertEqual(text.visible(line.text), "おはよう！")
                for edits, output in [
                    ({label.key: "Teacher"}, r"\n<  Teacher >おはよう！"),
                    ({line.key: r"Hi!\n<  先生 >"}, r"Hi!\n<  先生 >"),
                    (
                        {line.key: r"Hi!\n<  先生 >", label.key: "Teacher"},
                        r"Hi!\n<  Teacher >",
                    ),
                ]:
                    again = self.roundtrip(doc, edits, engine)
                    self.assertEqual(again.units[0].text, output)

    def test_all_alignments_and_label_only_lines(self):
        for symbol in ("n", "N1", "n2", "N3", "n4", "N5", "Nc", "nr"):
            with self.subTest(symbol=symbol):
                line = "\\" + symbol + "<案内人>"
                doc = self.document(line)
                self.assertEqual(text.visible(doc.units[0].text), "")
                editor = doc.units[1]
                again = self.roundtrip(doc, {editor.key: "Guide"})
                self.assertEqual(again.units[0].text, "\\" + symbol + "<Guide>")

    def test_mixed_controls_repeated_and_merged_names(self):
        doc = self.document(
            r"\N<\N[1]>\N<先生>はい\Nr<\C[6]博士\C[0]>",
            r"\n<先輩>次",
            r"\n<先生>最後",
            r"\n<\N[2]の助手>",
        )
        labels = doc.units[4:]
        self.assertEqual(
            [u.text for u in labels],
            ["先生", r"\C[6]博士\C[0]", "先輩", "先生", r"\N[2]の助手"],
        )
        self.assertEqual(nameboxes.speaker(doc.units[3]), "の助手")
        edits = {
            u.key: s
            for u, s in zip(
                labels,
                ["Tutor", r"\C[6]Doctor\C[0]", "Tutor", "Tutor", r"\N[2]'s aide"],
            )
        }
        edits[doc.units[0].key] = r"\N<\N[1]>\N<先生>Yes\Nr<\C[6]博士\C[0]>"
        again = self.roundtrip(doc, edits)
        self.assertEqual(
            again.units[0].text, r"\N<\N[1]>\N<Tutor>Yes\Nr<\C[6]Doctor\C[0]>"
        )
        self.assertEqual(again.units[3].text, r"\n<\N[2]'s aide>")

    def test_nonliteral_escaped_and_unsupported_patterns_are_untouched(self):
        lines = [
            r"\N<\n[3]>",
            r"\N<\V[12]>",
            r"\N<…？!>",
            r"\N<\C[1]???\C[0]>",
            r"\\n<Plant>",
            r"\n7<Plant>",
            r"\Name<Plant>",
            r"\N<unfinished",
            r"\N[2]",
            r"\N<>",
            r"\N< >",
        ]
        doc = self.document(*lines)
        self.assertEqual([u.text for u in doc.units], lines)
        self.assertFalse(any(nameboxes.speaker(u) for u in doc.units))
        with self.assertRaises(ValueError):
            doc.render({doc.units[0].key: r"\N<\n[9]>"})
        self.assertFalse(nameboxes.speaker(Unit("a", r"\n<Row>", "item")))
        self.assertFalse(
            nameboxes.speaker(Unit("b", r"\n<Row>", "dialogue", "script alert"))
        )
        odd = self.document(r"\\\n<案内人>")
        self.assertEqual(odd.units[1].text, "案内人")

    def test_invalid_injections_and_malformed_speaker_edits_are_rejected(self):
        doc = self.document(r"\n<先生>おはよう", r"\n<\N[2]の助手>次")
        line, other, simple, mixed = doc.units
        for invalid in (
            "Bad>text",
            "Bad<",
            "abc\nxyz",
            "abc\rxyz",
            "abc\u2028xyz",
            "Abc\0",
            r"\V[99]Friend",
            "abc\\",
            "[[RT0]]Name",
            "???",
            "",
            " New ",
            None,
        ):
            with self.subTest(value=invalid), self.assertRaises(ValueError):
                doc.render({simple.key: invalid})
        for invalid in ("Assistant", r"\N[3]'s aide", r"\N[2]\C[1]Assistant"):
            with self.subTest(value=invalid), self.assertRaises(ValueError):
                doc.render({mixed.key: invalid})
        for invalid in ("Hello", r"\n<New>Hello", r"\n<先生>\n<New>Hello"):
            with self.subTest(value=invalid), self.assertRaises(ValueError):
                doc.render({line.key: invalid})
        with self.assertRaises(ValueError):
            doc.render({other.key + "/@namebox/4": "New"})

    def test_expansion_preserves_other_document_metadata(self):
        self.document(r"\n<先生>はい")
        plain = modern.parse(self.path, "mv")
        plain.name_inputs = ((7, 8),)
        plain.warnings.append("Other diagnostic")
        expanded = nameboxes.expand(plain)
        self.assertEqual(expanded.name_inputs, ((7, 8),))
        self.assertEqual(expanded.warnings, plain.warnings)
        self.assertEqual(len(plain.units), 1)
        self.assertEqual(len(expanded.units), 2)

    def test_arbitrary_punctuation_remains_valid_in_names(self):
        doc = self.document(r"\NC<先生>「おや？」")
        replacement = 'Dr. "M" O’Malley ♡'
        again = self.roundtrip(doc, {doc.units[1].key: replacement})
        self.assertEqual(again.units[1].text, replacement)
