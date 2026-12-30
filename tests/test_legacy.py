"""Synthetic data only. Pass an external EasyRPG TestGame checkout for the real-file sweep."""

import base64
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch

from rpgtranslate import legacy

# Synthetic rpgrt default records with a hero, item, skill, enemy, common and battle events.
DATABASE = zlib.decompress(
    base64.b64decode(
        "eJxF0mlPGlEUxvH/GRhEBgUBAbVlc1fEhaa7SEdL0dpIsXZJ2jTEjEirYAboXpvbD9jP1NCa6331e3NPzsnzWPvHJz"
        "uNXsNudB2rKCLequN2DLPeafYdT+DQOXadXuGi3UxTDKDfllBljxoE5wefKi3X8Zh2321n/UJQCPvFXDioVBZZIs+G"
        "wMiSiPhqnV6r0zZ8FdfpnmY9QkhIC0WhRBmbirALo+HB0IOm62TIsSQQWhAxBBMrJWKYYgCWhIKhP5f47Eavd+ZcrR"
        "YWxoSIEBViwvjvqIEXEx9D+BkmgEWQEUYJEWaMCFFijBMnQZIJJpniBjdJkSZDlhzTzDDLHPMMrlkmzwoFVlljnQ2K"
        "3OYOd7nHfR7wkE1KbFFmmx0eU+EJVXbZ4yn7PKPGc+oc8oIjXvKK17zhLe94j8MJTU5p8YGPnNHmAte0nWar3aXPJz"
        "7zha984zs/+Mklv1CgBGWgPCgvykT5UEMoP2oYFUBZqCAqgoqiYqgEKomagLhqxQ1hyhDSOqmMVlYrpzWtNaM1qzWn"
        "tXidvNayVl5rRaugtaq1prWutaFV1LqltSmUZFDMsvBIsIW6cCSQEJLCxKSIJea4hOL/OrPdOT/vtP9X5ipyb0AgJY"
        "Pchb9fQmrx"
    )
)
# One page with CP932 text, a continuation, two choices, cancel, rename, name
# comparison, comment and picture. The summary and both choices are stored separately.
MAP = bytes.fromhex(
    "0a4c63664d6170556e69740b010020084261636b2e706e6747004800518145010101075072697661"
    "746505813601050207010100070101001701021901001f010121010022010023010024010029030c"
    "000033028109348109ce7e000f82b182f182c982bf82cd5c565b315d00819d0e000548656c6c6f00"
    "cf1c00065965732f4e6f0100819d2c00035965730100819d2c00024e6f0101819d2c000643616e63"
    "656c0104819d2d000000d27200044865726f0101dd6a00044865726f03050101e07a000c50726976"
    "61746520636f646500d6660008506f7274726169740000000000000000"
)
TREE = bytes.fromhex(
    "0a4c63664d61705472656501010104486f6d650401010b01000c080105284f464629001501001f01"
    "002001002101002901003310000000000000000000000000000000000001010100"
)


class Legacy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def fixture(self, name, data):
        path = self.root / name
        path.write_bytes(data)
        return path

    def test_detect_by_top_level_not_nested_chunks_or_version(self):
        path = self.fixture("RPG_RT.ldb", DATABASE)
        self.assertEqual(legacy.detect(path), "2003")
        # A synthetic 2k actor chunk containing a byte that looks like a 2k3 ID.
        path.write_bytes(b"\x0bLcfDataBase\x0b\x01\x1b\x1a\x01\x01")
        self.assertEqual(legacy.detect(path), "2000")
        for tail in (b"", b"\x0b\x03\x00", b"\x80" * 9, b"\x1b\x00\x80"):
            path.write_bytes(b"\x0bLcfDataBase" + tail)
            with self.assertRaises(ValueError):
                legacy.detect(path)

    def test_database_and_unknown_chunk(self):
        raw = DATABASE + b"\x7c\x03xyz"
        path = self.fixture("RPG_RT.ldb", raw)
        doc = legacy.parse(path, "2003")
        self.assertEqual(doc.render({}), raw)
        self.assertTrue(any("Unknown" in w for w in doc.warnings))
        values = {u.text: u.kind for u in doc.units}
        self.assertEqual(
            values,
            {
                "Hero": "name",
                "Rogue": "term",
                "Potion": "item",
                "Fresh!": "description",
                "Fire": "skill",
                "Burn!": "message",
                "Ogre": "enemy",
                "Begin": "menu",
                "Common": "dialogue",
                "Battle": "dialogue",
            },
        )
        out = doc.render({"actors/1/name": "Leon"})
        self.assertEqual(out, raw.replace(b"Hero", b"Leon"))
        self.assertEqual(path.read_bytes(), raw)

    def test_event_addresses_and_binary_preservation(self):
        for version in ("2000", "2003"):
            path = self.fixture("Map0001.lmu", MAP)
            doc = legacy.parse(path, version)
            self.assertEqual(
                [u.text for u in doc.units],
                [r"こんにちは\V[1]", "Hello", "Yes", "No", "Hero", "Hero"],
            )
            self.assertEqual(
                [u.kind for u in doc.units],
                ["dialogue", "dialogue", "choice", "choice", "name", "name"],
            )
            self.assertEqual(doc.units[0].encoding, "cp932")
            self.assertEqual(doc.render({}), MAP)
            # Equal-length edits prove the precise changed byte spans independently.
            prefix = "events/1/pages/5/commands/"
            out = doc.render(
                {prefix + "3": "Yup", prefix + "7": "Alex", prefix + "8": "Alex"}
            )
            self.assertEqual(out, MAP.replace(b"Yes", b"Yup").replace(b"Hero", b"Alex"))
            # Changes crossing the BER length boundary also update all enclosing sizes.
            path.write_bytes(
                doc.render({prefix + "1": "X" * 200, prefix + "4": "Never"})
            )
            self.assertIn(b"Yes/Never", path.read_bytes())
            again = legacy.parse(path, version)
            self.assertEqual([u.key for u in again.units], [u.key for u in doc.units])
            self.assertEqual(again.render({u.key: u.text for u in doc.units}), MAP)

    def test_codepage_aliases_and_halfwidth(self):
        for alias in ("Windows-31J", "windows_31j", "WINDOWS31J"):
            self.assertEqual(legacy._encoding(alias, []), "cp932")
        with self.assertRaisesRegex(ValueError, "Unknown LCF encoding"):
            legacy._encoding("Windows-31J-extra", [])
        self.assertEqual(legacy._encoding("65001", []), "utf-8")
        self.assertEqual(
            legacy._encoding(None, [("a", "name", "ｶﾀｶﾅﾃｽﾄ".encode("cp932"))]), "cp932"
        )
        self.assertEqual(legacy._encoding(None, [("a", "name", b"caf\xe9")]), "cp1252")

    def test_encoding_and_tree(self):
        path = self.fixture("RPG_RT.lmt", TREE)
        self.fixture("rpg_rt.INI", b"[EasyRPG]\r\nEncoding = 932\r\n")
        doc = legacy.parse(path, "2000")
        self.assertEqual(
            [(u.key, u.text, u.encoding) for u in doc.units],
            [("maps/1/name", "Home", "cp932")],
        )
        self.assertEqual(
            doc.render({"maps/1/name": "村内"}),
            TREE.replace(b"Home", "村内".encode("cp932")),
        )
        self.assertEqual(legacy.parse(path, "2000", "1252").units[0].encoding, "cp1252")
        with self.assertRaises(ValueError):
            legacy.parse(path, "2000", "unicode_escape")
        for bad in ("", "😀", "foo\nbar", "a\x00b", "a" * 65537):
            with self.assertRaises(ValueError):
                doc.render({"maps/1/name": bad})
        with self.assertRaises(ValueError):
            doc.render({"maps/1/filename": "unexpected"})

    def test_malformed_and_noncanonical(self):
        for data in (b"wrong", MAP[:-3], MAP + b"\x01", MAP[:12] + b"\xff" * 24):
            with self.assertRaises(ValueError):
                legacy.parse(self.fixture("Map001.lmu", data), "2000")
        # Reorder two canonical chunks without changing the logical record.
        raw = MAP.replace(b"\x47\x00\x48\x00", b"\x48\x00\x47\x00")
        doc = legacy.parse(self.fixture("Map001.lmu", raw), "2000")
        self.assertFalse(doc.units)
        self.assertTrue(any("Noncanonical" in w for w in doc.warnings))
        self.assertEqual(doc.render({}), raw)

    def test_worker_timeout_and_recovery(self):
        path = self.fixture("Map0001.lmu", MAP)
        legacy._stop()
        with (
            patch.object(legacy, "_TIMEOUT", 0.001),
            self.assertRaisesRegex(ValueError, "time"),
        ):
            legacy.parse(path, "2000")
        self.assertEqual(legacy.parse(path, "2000").render({}), MAP)

    def test_encoding_changes_and_missing_runtime(self):
        path = self.fixture(
            "RPG_RT.lmt", TREE.replace(b"Home", "café".encode("cp1252"))
        )
        doc = legacy.parse(path, "2000")
        self.assertEqual((doc.units[0].encoding, doc.units[0].text), ("cp1252", "café"))
        self.fixture("RPG_RT.ini", b"[EasyRPG]\nEncoding = 65001\n")
        with self.assertRaises(ValueError):
            legacy.parse(path, "2000")
        path.write_bytes(TREE.replace(b"Home", "家!".encode()))
        self.assertEqual(legacy.parse(path, "2000").units[0].text, "家!")
        legacy._stop()
        with (
            patch.object(legacy.shutil, "which", return_value=None),
            self.assertRaisesRegex(ValueError, "Node.js"),
        ):
            legacy.parse(path, "2000")


def verify_testgame(directory):
    """Modify a temporary copy of every editable file and verify byte-exact reversibility."""
    from rpgtranslate.games import manifest, scan

    case = unittest.TestCase()
    for version in ("2000", "2003"):
        game = directory / ("TestGame-" + version)
        before = manifest(game)
        info, docs = scan(game)
        case.assertEqual(info["engine"], version)
        case.assertGreater(info["units"], 0)
        changed = 0
        with tempfile.TemporaryDirectory() as tmp:
            for rel, doc in docs.items():
                raw = (game / rel).read_bytes()
                case.assertEqual(doc.render({}), raw, rel)
                if not doc.units:
                    continue
                path = Path(tmp) / rel
                edits = {u.key: "T" + u.text for u in doc.units}
                path.write_bytes(doc.render(edits))
                again = legacy.parse(path, version, doc.units[0].encoding)
                case.assertEqual({u.key: u.text for u in again.units}, edits, rel)
                case.assertEqual(
                    again.render({u.key: u.text for u in doc.units}), raw, rel
                )
                changed += 1
        case.assertEqual(before, manifest(game))
        print(
            version,
            len(docs),
            "unchanged round trips,",
            changed,
            "edited files,",
            info["units"],
            "edits",
        )


if __name__ == "__main__":
    if len(sys.argv) == 2 and Path(sys.argv[1]).is_dir():
        verify_testgame(Path(sys.argv[1]))
    else:
        unittest.main()
