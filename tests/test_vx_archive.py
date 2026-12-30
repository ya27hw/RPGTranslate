"""Synthetic RGSSAD v1 fixtures, never execute game code."""

import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from rpgtranslate import cli, editor, games, provider


ACTOR = b'\x04\x08[\x06o:\x0fRPG::Actor\x06:\x0a@name"\x0aAlice'
ENTRIES = [(r"Data\Actors.rvdata", ACTOR), (r"Graphics\Faces\春.png", b"abcdefghij")]


def archive(entries):
    result = bytearray(b"RGSSAD\0\x01")
    key = 0xDEADCAFE
    for name, data in entries:
        name = name.encode()
        result.extend((len(name) ^ key).to_bytes(4, "little"))
        for value in name:
            key = (key * 7 + 3) % (2**32)
            result.append(value ^ (key & 255))
        key = (key * 7 + 3) % (2**32)
        result.extend((len(data) ^ key).to_bytes(4, "little"))
        key = (key * 7 + 3) % (2**32)
        body_key = key
        for index, value in enumerate(data):
            result.append(value ^ body_key.to_bytes(4, "little")[index % 4])
            if index % 4 == 3:
                body_key = (body_key * 7 + 3) % (2**32)
    return bytes(result)


class VXArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(
            patch.dict(os.environ, RPGTRANSLATE_HOME=str(self.temp / "private"))
        )
        self.folder = self.temp / "game"
        self.folder.mkdir()
        self.pack = self.folder / "Game.rgss2a"
        self.pack.write_bytes(archive(ENTRIES))
        (self.folder / "Game.ini").write_bytes(b"[Game]")
        self.out = self.temp / "output"

    def test_edit_separate_export_and_readback(self):
        before = games.manifest(self.folder)
        with patch.object(provider.Profile, "request", side_effect=AssertionError):
            project = editor.Project(self.folder, "fr", source="en")
            self.addCleanup(project.close)
            self.assertEqual(project.engine, "vx")
            self.assertEqual([r.unit.text for r in project.rows], ["Alice"])
            project.edit(0, "Alicia")
            self.assertEqual(project.export(self.out)["patch"], "verified")
            self.assertEqual(project.verify(self.out)["patch"], "verified")
        self.assertEqual(before, games.manifest(self.folder))
        self.assertFalse((self.out / self.pack.name).exists())
        self.assertEqual((self.out / "Game.ini").read_bytes(), b"[Game]")
        self.assertEqual(
            (self.out / "Graphics/Faces/春.png").read_bytes(), b"abcdefghij"
        )
        info, docs = games.scan(self.out)
        self.assertEqual(info["engine"], "vx")
        self.assertEqual(docs["Data/Actors.rvdata"].units[0].text, "Alicia")

    def test_folder_discovery_recognizes_vx_header(self):
        args = cli.parser().parse_args(["find", str(self.folder)])
        self.assertEqual(
            cli.dispatch(args)["games"], [dict(path=str(self.folder), engine="vx")]
        )
        self.pack.write_bytes(b"unrecognized archive")
        self.assertFalse(cli.dispatch(args)["games"])

    def test_changed_archive_blocks_export(self):
        project = editor.Project(self.folder, "fr", source="en")
        self.addCleanup(project.close)
        self.pack.write_bytes(archive(ENTRIES[:1]))
        with self.assertRaisesRegex(provider.Fault, "changed"):
            project.export(self.out, keep_source=True)
        self.assertFalse(self.out.exists())

    @unittest.skipUnless(os.name == "posix", "POSIX directory permissions")
    def test_read_only_input_folders_stay_read_only(self):
        graphics = self.folder / "Graphics"
        graphics.mkdir()
        for path in (self.folder, graphics):
            self.addCleanup(path.chmod, 0o755)
            path.chmod(0o555)
        with games.source(self.folder) as root:
            self.assertEqual(games.scan(root)[0]["engine"], "vx")
        for path in (self.folder, graphics):
            self.assertEqual(path.stat().st_mode & 0o777, 0o555)

    def test_private_staging_wrapper_and_zip_cleanup(self):
        bundle = self.temp / "games.zip"
        with zipfile.ZipFile(bundle, "w") as z:
            z.write(self.pack, "Demo/Game.RGSS2A")
        for path, layout in ((self.folder, "."), (bundle, "Demo")):
            with games.source(path) as root:
                self.assertFalse(root.is_relative_to(self.folder))
                self.assertEqual(games.scan(root)[0]["layout"], layout)
                self.assertEqual(
                    (root / layout / "Data/Actors.rvdata").read_bytes(), ACTOR
                )
            self.assertFalse(root.exists())

    def test_reject_unsafe_and_colliding_entries(self):
        for name in (
            r"..\escape",
            "/outside",
            r"Data\..\escape",
            r"C:\file",
            "Data//foo",
            "Data/NUL",
            "Data/file.",
            "Data/\x00",
            "Data/Actors.rvdata",
            "data/ACTORS.rvdata",
            "Data/Actors.rvdata/nested",
            "Game.ini",
            "Game.exe",
        ):
            self.pack.write_bytes(archive(ENTRIES + [(name, b"other")]))
            with (
                self.subTest(name=name),
                self.assertRaises(ValueError),
                games.source(self.folder),
            ):
                pass

    def test_reject_incomplete_or_unsupported(self):
        full = archive(ENTRIES)
        for value in (
            b"",
            b"RGSSAD\0\3",
            full[:8],
            full[:9],
            full[:18],
            full[:-1],
            full + b"\0",
        ):
            self.pack.write_bytes(value)
            with (
                self.subTest(size=len(value)),
                self.assertRaises(ValueError),
                games.source(self.folder),
            ):
                pass

    def test_ambiguous_input(self):
        other = self.folder / "other.rgss2a"
        other.write_bytes(self.pack.read_bytes())
        with self.assertRaises(ValueError), games.source(self.folder):
            pass
        other.unlink()
        (self.folder / "Data").mkdir()
        (self.folder / "Data/Actors.rvdata").write_bytes(ACTOR)
        with self.assertRaises(ValueError), games.source(self.folder):
            pass

    def test_zero_length_and_word_and_chunk_boundaries(self):
        entries = [
            (f"Graphics/Test/{size}.png", b"x" * size)
            for size in (0, 1, 2, 3, 4, 5, 1024**2 + 3)
        ]
        self.pack.write_bytes(archive(entries + ENTRIES))
        with games.source(self.folder) as root:
            for path, contents in entries:
                self.assertEqual((root / path).read_bytes(), contents)
            self.assertEqual((root / "Data/Actors.rvdata").read_bytes(), ACTOR)

    def test_limits_include_loose_files_and_implicit_directories(self):
        for limit, value in (("MAX_DATA", len(ACTOR) - 1), ("MAX_FILES", 5)):
            with (
                self.subTest(limit=limit),
                patch.object(games, limit, value),
                self.assertRaises(ValueError),
                games.source(self.folder),
            ):
                pass
        with patch.object(games, "MAX_FILES", 6), games.source(self.folder) as root:
            self.assertEqual(len(list(games.inventory(root, include_dirs=True))), 6)

    def test_archive_cannot_replace_loose_asset_or_follow_links(self):
        graphics = self.folder / "Graphics"
        graphics.symlink_to(self.temp, target_is_directory=True)
        with self.assertRaises(ValueError), games.source(self.folder):
            pass
        graphics.unlink()
        (graphics / "Faces").mkdir(parents=True)
        asset = graphics / "Faces/春.png"
        asset.write_bytes(b"original")
        with self.assertRaises(ValueError), games.source(self.folder):
            pass
        self.assertEqual(asset.read_bytes(), b"original")
