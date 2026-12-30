"""Generated examples for display text, RPG controls and multilingual UI fields."""

import unittest

from rpgtranslate import editor, provider, text
from rpgtranslate.base import Unit


class ControlReliability(unittest.TestCase):
    def test_prose_percentages_are_visible_and_accepted(self):
        unit = Unit("k", "経験値+20%", "description")
        for value in ("+20% EXP", "20% for two turns", "20%  extra", "２５% Gold"):
            with self.subTest(value=value):
                self.assertEqual(text.protect(value), (value, []))
                self.assertEqual(text.visible(value), value)
                self.assertEqual(text.validate(unit, value, "ja", "en", 52), value)
                self.assertEqual(editor.checked(unit, value, "ja", "en"), value)

    def test_controls_stay_protected_among_percentages(self):
        codes = [
            "%1",
            "%12",
            "%%",
            "%s",
            "%d",
            "% d",
            "% 9.3f",
            "%2$ 09.3f",
            "%01d",
            "%.2f",
            "%+04d",
            "%#x",
            "% E",
            "%A",
        ]
        source = "20% extra | " + " | ".join(codes)
        masked, actual = text.protect(source)
        self.assertEqual(actual, codes)
        self.assertEqual(text.protect("20% d")[1], ["% d"])
        self.assertEqual(text.protect("20% 3.2f")[1], ["% 3.2f"])
        self.assertEqual(text.protect("20%s")[1], ["%s"])
        unit = Unit("k", source, "message")
        self.assertEqual(text.validate(unit, masked, "en", "en", 120), source)
        for bad in ("20% extra", masked + " %1", masked + " % 08.2f", masked + " %s"):
            with self.subTest(bad=bad), self.assertRaises(provider.Retry):
                text.validate(unit, bad, "en", "en", 120)

    def test_percent_and_word_do_not_join_across_markers(self):
        for code in ("\n", "\r\n", r"\C[2]"):
            unit = Unit("k", "消費-10%" + code + "氷", "description")
            for word in ("Crit", "agility", "5 turns"):
                value = "-10%" + code + word
                with self.subTest(code=code, word=word):
                    self.assertEqual(
                        text.validate(unit, "-10%[[RT0]]" + word, "ja", "en", 52), value
                    )
                    self.assertEqual(editor.checked(unit, value, "ja", "en"), value)
            for bad in ("10%[[RT0]]%d", "10%[[RT0]]\\", "10%[[RT0]]%1"):
                with self.subTest(bad=bad), self.assertRaises(provider.Retry):
                    text.validate(unit, bad, "ja", "en", 52)

    def test_controls_may_not_absorb_translation_at_boundary(self):
        unit = Unit("k", "残り%1", "message")
        with self.assertRaises(provider.Retry):
            text.validate(unit, "Left [[RT0]]2", "ja", "en", 52)

    def test_alignment_tags_remain_intact(self):
        codes = [rf"\N{n}<Guide>" for n in range(1, 6)] + [r"\n2<\N[1]>"]
        self.assertEqual(text.protect(" ".join(codes))[1], codes)
        unit = Unit("k", r"\n3<案内人>こんにちは", "dialogue")
        self.assertEqual(
            text.validate(unit, "[[RT0]]Hello", "ja", "en", 52),
            r"\n3<案内人>Hello",
        )

    def test_speaker_checks_precede_export(self):
        unit = Unit("k", r"\N[1]の仲間", "speaker")
        self.assertEqual(
            text.validate(unit, "[[RT0]]'s friend", "ja", "en", 52),
            r"\N[1]'s friend",
        )
        for bad in ("[[RT0]]Name>", "Bad<[[RT0]]", "[[RT0]]???", "Friend"):
            with self.subTest(bad=bad), self.assertRaises(provider.Retry):
                text.validate(unit, bad, "ja", "en", 52)

    def test_preserve_description_and_stat_lines(self):
        unit = Unit("k", "遠い王国の薬\n体力+10%", "description")
        for first, second in (
            ("A tonic from afar.", "HP +10%"),
            ("A tonic from afar", "HP +10%"),
            ("A tonic from afar.", "Healing"),
        ):
            with self.subTest(first=first, second=second):
                answer = first + "[[RT0]]" + second
                with self.assertRaisesRegex(provider.Retry, "cells"):
                    text.validate(unit, answer, "ja", "en", 15)
                self.assertEqual(
                    text.validate(unit, answer, "ja", "en", 15, warn_width=True),
                    first + "\n" + second,
                )

    def test_safe_reflow_and_recheck(self):
        unit = Unit("k", "青い谷の\r\n向こう", "dialogue")
        saved = text.validate(unit, "Across the blue[[RT0]]valley", "ja", "en", 12)
        self.assertEqual(saved, "Across the\r\nblue valley")
        self.assertEqual(editor.checked(unit, saved, "ja", "en"), saved)

    def test_numbers_in_separate_fields_do_not_merge(self):
        unit = Unit("k", "防御10\n20ターン", "description")
        self.assertFalse(text.quality_warning(unit, "Defense 10\nLasts 20 turns"))
        self.assertIn("number", text.quality_warning(unit, "Defense 10\nLasts 2 turns"))
        self.assertFalse(
            text.quality_warning(Unit("k", "１２００枚", "dialogue"), "1,200 coins")
        )
        self.assertFalse(
            text.quality_warning(Unit("k", "第１章", "menu"), "Chapter One")
        )

    def test_long_inventory_label_is_advisory_only(self):
        unit = Unit("k", "星の石", "item", context="items /3/name")
        label = "Brilliant Celestial Pebble"
        self.assertEqual(text.validate(unit, label, "ja", "en", 52), label)
        self.assertIn("menu", text.quality_warning(unit, label))
        self.assertFalse(text.quality_warning(unit, "Star Stone"))
        self.assertFalse(
            text.quality_warning(Unit("k", "道具", "item", limit=40), label)
        )
        self.assertFalse(text.quality_warning(Unit("k", "道具", "dialogue"), label))

    def test_prompt_preserves_terminology_and_equipment(self):
        prompt = text.messages([], "ja", "en", "test", {}, {})[0]["content"]
        self.assertIn("equipment", prompt)
        self.assertIn("consistent", prompt)
        self.assertIn("weapons", prompt)
        rows = [{"kind": "skill", "context": "skills /2/name"}]
        short = text.messages(rows, "ja", "en", "test", {}, {})[0]["content"]
        self.assertIn("Aim for 22 cells", short)
        self.assertNotIn("Aim for 22 cells", prompt)
