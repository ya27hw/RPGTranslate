import unittest
from rpgtranslate.base import Unit
from rpgtranslate.text import protect, validate, parse_reply, detect, width
from rpgtranslate.provider import Retry, Profile


class Text(unittest.TestCase):
    def test_escapes(self):
        u = Unit("k", r"こんにちは\V[1] %1 {x}", "dialogue")
        self.assertEqual(protect(u.text)[1], ["\\V[1]", "%1", "{x}"])
        self.assertEqual(
            validate(u, "Hi[[RT0]] [[RT1]] [[RT2]]", "ja", "en", 30), r"Hi\V[1] %1 {x}"
        )
        for a in [
            "Hi",
            "[[RT1]][[RT0]][[RT2]]",
            "Hi[[RT0]][[RT1]][[RT2]]\\V[99]",
            "あ[[RT0]][[RT1]][[RT2]]",
        ]:
            with self.assertRaises(Retry):
                validate(u, a, "ja", "en", 30)

    def test_codec_width(self):
        u = Unit("k", "text", "dialogue", encoding="cp1252")
        for bad in ["🌼", "123456789", "x\n", "\x00"]:
            with self.assertRaises(Retry):
                validate(u, bad, "ja", "en", 8)
        self.assertEqual(width("広い"), 4)
        self.assertEqual(detect("ようこそ！"), "ja")

    def test_malformed(self):
        for r in ["[]", "{}", "bad", '[{"id":4,"text":"hi"}]']:
            with self.assertRaises(Retry):
                parse_reply(r, 1)
        with self.assertRaises(ValueError):
            Profile(url="https://example.org/v1", strata_profile="private").validate()

    def test_halfwidth_japanese_and_chinese_punctuation(self):
        self.assertEqual(detect("ｺﾝﾆﾁﾊ"), "ja")
        self.assertEqual(detect("你好・世界"), "zh")
