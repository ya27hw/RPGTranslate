"""Small independent Marshal 4.8 fixtures. No Ruby runtime or game code needed."""

import tempfile
import unittest
from pathlib import Path

from rpgtranslate.rgss import parse


def number(n):
    if n == 0:
        return b"\0"
    if 0 < n < 123:
        return bytes([n + 5])
    size = (n.bit_length() + 7) // 8
    return bytes([size]) + n.to_bytes(size, "little")


def blob(payload):
    return number(len(payload)) + payload


def string(text):
    return b'"' + blob(text.encode() if isinstance(text, str) else text)


def symbol(name):
    return b":" + blob(name.encode())


def record(class_name, **fields):
    return (
        b"o"
        + symbol("RPG::" + class_name)
        + number(len(fields))
        + b"".join(symbol("@" + key) + value for key, value in fields.items())
    )


def array(*values):
    return b"[" + number(len(values)) + b"".join(values)


def command(code, *params):
    return record("EventCommand", code=b"i" + number(code), parameters=array(*params))


HEADER = b"\x04\x08"


class MarshalTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def load(self, body, engine="vxace", *, encoding=None, name="Actors"):
        suffix = {"xp": ".rxdata", "vx": ".rvdata", "vxace": ".rvdata2"}[engine]
        path = self.root / (name + suffix)
        path.write_bytes(HEADER + body)
        return parse(path, engine, encoding)

    def test_preserve_object_and_symbol_indices_all_engines(self):
        raw = b"u" + symbol("Table") + blob(b'\x00\xff"@;i\x00\x00')
        # Array, actor, Table and string take indices 0..3. Symbol 0 is RPG::Actor.
        actor = record("Actor", parameters=raw, name=string("Story"))
        another = b"o;\x00\x06;\x08@\x08"  # @name references the exact same string
        body = array(actor, another, b"@\x00")
        for engine in ("xp", "vx", "vxace"):
            with self.subTest(engine=engine):
                doc = self.load(body, engine)
                self.assertEqual(doc.render({}), HEADER + body)
                (unit,) = doc.units
                self.assertEqual((unit.kind, unit.text), ("name", "Story"))
                for length in (1, 122, 123, 256, 1000):
                    text = "a" * length
                    out = doc.render({unit.key: text})
                    self.assertEqual(
                        out, (HEADER + body).replace(string("Story"), string(text))
                    )
                    (fresh,) = self.load(out[2:], engine).units
                    self.assertEqual((fresh.key, fresh.text), (unit.key, text))

    def test_xp_first_line_and_vx_face_distinction(self):
        for engine in ("xp", "vx", "vxace"):
            with self.subTest(engine=engine):
                intro = (
                    command(101, string("First"))
                    if engine == "xp"
                    else command(101, string("Face.png"), b"i\0", b"i\0", b"i\0")
                )
                commands = array(
                    intro,
                    command(401, string(r"Hi \N[1]")),
                    command(102, array(string("North"), string("East")), b"i\0"),
                    command(402, b"i\0", string("North")),
                    command(402, b"i\x06", string("East")),
                    command(404),
                    command(320, b"i\x06", string("Name")),
                    command(355, string("dangerous()")),
                    command(655, string("more()")),
                    command(108, string("Comment")),
                    command(118, string("Label")),
                )
                body = record("CommonEvent", list=commands, name=string("Developer"))
                doc = self.load(body, engine, name="CommonEvents")
                expected = [
                    (r"Hi \N[1]", "dialogue"),
                    ("North", "choice"),
                    ("East", "choice"),
                    ("Name", "name"),
                ]
                if engine == "xp":
                    expected.insert(0, ("First", "dialogue"))
                self.assertEqual([(u.text, u.kind) for u in doc.units], expected)
                self.assertEqual(len(doc.warnings), 3)
                changed = doc.render({doc.units[-2].key: "Ost"})
                self.assertEqual(
                    changed, HEADER + body.replace(string("East"), string("Ost"))
                )

    def test_map_hash_scroll_and_nested_choice_branches(self):
        inner = record(
            "EventCommand",
            code=b"i" + number(102),
            indent=b"i\x06",
            parameters=array(array(string("Two"))),
        )
        branch = record(
            "EventCommand",
            code=b"i" + number(402),
            indent=b"i\x06",
            parameters=array(b"i\0", string("Two")),
        )
        commands = array(
            command(405, string("Text")),
            command(102, array(string("One"))),
            inner,
            branch,
            command(402, b"i\0", string("One")),
            command(324, b"i\x06", string("Nickname")),
        )
        page = record("Event::Page", list=commands)
        event = record("Event", name=string("Editor"), pages=array(page))
        body = record(
            "Map", display_name=string("Island"), events=b"{\x06i\x06" + event
        )
        doc = self.load(body, name="Map001")
        self.assertEqual(
            [u.text for u in doc.units], ["Island", "Text", "One", "Two", "Nickname"]
        )
        changed = doc.render({doc.units[2].key: "1", doc.units[3].key: "2"})
        self.assertEqual(
            changed,
            HEADER
            + body.replace(string("One"), string("1")).replace(
                string("Two"), string("2")
            ),
        )

    def test_database_fields_are_allowlisted(self):
        body = array(
            record(
                "Actor",
                name=string("Al"),
                nickname=string("A"),
                face_name=string("Face"),
            ),
            record("Enemy", name=string("Wolf"), battler_name=string("Asset")),
            record("Class", name=string("Mage"), skill_name=string("Spells")),
            record(
                "Item",
                name=string("Bun"),
                description=string("Food"),
                note=string("<tag>"),
            ),
            record("Weapon", name=string("Staff")),
            record("Armor", name=string("Hat")),
            record("Skill", name=string("Heal"), message1=string("casts %s")),
            record("State", name=string("Idle"), message4=string("awake")),
            record("UsableItem::Damage", formula=string("code")),
            record(
                "System",
                switches=array(string("private")),
                currency_unit=string("Coin"),
                skill_types=array(b"0", string("Magic")),
                game_title=string("Game"),
            ),
            record(
                "System::Terms", commands=array(string("Play"), b"0"), hp=string("Life")
            ),
            record("System::Words", weapon=string("Tool")),
        )
        doc = self.load(body)
        self.assertEqual(
            [u.text for u in doc.units],
            [
                "Al",
                "A",
                "Wolf",
                "Mage",
                "Spells",
                "Bun",
                "Food",
                "Staff",
                "Hat",
                "Heal",
                "casts %s",
                "Idle",
                "awake",
                "Coin",
                "Magic",
                "Game",
                "Play",
                "Life",
                "Tool",
            ],
        )
        self.assertEqual(len(doc.warnings), 1)
        self.assertEqual(doc.render({}), HEADER + body)

    def test_script_blob_and_unknown_class_opaque(self):
        body = array(array(b"i\0", string("Name"), string(b"\xff\x00\x04\x08")))
        for name, data in (
            ("Scripts", body),
            ("Custom", b"o" + symbol("Danger") + b"\0"),
        ):
            with self.subTest(name=name):
                doc = self.load(data, name=name)
                self.assertFalse(doc.units)
                self.assertTrue(doc.warnings)
                self.assertEqual(doc.render({}), HEADER + data)

    def test_alias_with_untranslated_field_fails_closed(self):
        body = record("Actor", name=string("Face"), face_name=b"@\x06")
        doc = self.load(body)
        self.assertFalse(doc.units)
        self.assertTrue(doc.warnings)
        self.assertEqual(doc.render({}), HEADER + body)
        with self.assertRaises(ValueError):
            doc.render({"s1": "Changed"})

    def test_unmatched_branch_does_not_mirror_closed_choice(self):
        body = array(
            command(102, array(string("Yes"))),
            command(404),
            command(402, b"i\0", string("Yes")),
        )
        doc = self.load(body)
        self.assertTrue(doc.warnings)
        self.assertEqual(
            doc.render({doc.units[0].key: "Go"}),
            HEADER + body.replace(string("Yes"), string("Go"), 1),
        )

    def test_alias_with_script_and_shared_parameters_never_editable(self):
        # First command owns array #2 and string #3. The second command is code.
        for script in (
            command(355, b"@\x08"),
            record("EventCommand", code=b"i" + number(355), parameters=b"@\x07"),
        ):
            body = array(command(401, string("Shared")), script)
            doc = self.load(body, name="Map001")
            self.assertEqual(doc.units, [])
            self.assertTrue(doc.warnings)
            self.assertEqual(doc.render({}), HEADER + body)

    def test_custom_rpg_class_and_binary_text_report_missing_coverage(self):
        body = array(
            record("Quest", name=string("Unknown")),
            record("Item", name=string(b"bad\0payload")),
        )
        doc = self.load(body)
        self.assertFalse(doc.units)
        self.assertEqual(len(doc.warnings), 2)

    def test_encoding_flags_and_named_encoding(self):
        def metadata(payload, name, value):
            return b"I" + string(payload) + b"\x06" + symbol(name) + value

        title = metadata("日本", "E", b"T")
        game = metadata("物語".encode("cp932"), "encoding", string("Windows-31J"))
        ascii_name = metadata("Alice", "E", b"F")
        doc = self.load(
            record("Actor", name=title, nickname=game, description=ascii_name),
            encoding="cp1252",
        )
        self.assertEqual(
            [(u.text, u.encoding) for u in doc.units],
            [("日本", "utf-8"), ("物語", "cp932"), ("Alice", "ascii")],
        )
        self.assertIn(
            metadata("話".encode("cp932"), "encoding", string("Windows-31J")),
            doc.render({doc.units[1].key: "話"}),
        )
        with self.assertRaises(UnicodeEncodeError):
            doc.render({doc.units[2].key: "É"})
        with self.assertRaises(ValueError):
            self.load(
                record("Actor", name=metadata("x", "encoding", string("zlib_codec")))
            )
        with self.assertRaises(UnicodeDecodeError):
            self.load(record("Actor", name=metadata(b"\xff", "E", b"T")))

    def test_legacy_auto_and_explicit_encoding(self):
        body = record("Actor", name=string("こんにちは".encode("cp932")))
        doc = self.load(body, "xp")
        (unit,) = doc.units
        self.assertEqual((unit.text, unit.encoding), ("こんにちは", "cp932"))
        self.assertEqual(
            doc.render({unit.key: "こんばんは"}),
            HEADER + record("Actor", name=string("こんばんは".encode("cp932"))),
        )
        with self.assertRaises(UnicodeEncodeError):
            doc.render({unit.key: "🌍"})
        with self.assertRaises(ValueError):
            doc.render({unit.key: "A\0B"})
        doc = self.load(record("Actor", name=string(b"\xe9")), "vx", encoding="cp1252")
        self.assertEqual(doc.units[0].text, "é")

    def test_malformed_lengths_links_and_tag_limits(self):
        good = record("Actor", name=string("Hello"))
        for body in (
            b"",
            b"0",
            b"@\x00",
            b"[\x06;\0",
            b"[\x06@\xff\xff",
            b'[\x06"\xfa',
            b"[\x04\xff\xff\xff\xff",
            b"[\x06" * 98 + b"0",
            b"o" + symbol("X") + b"\x06i\0T",
            b"[\x06U" + symbol("Danger") + b"0",
            good + b"0",
            b"[\x06I@\0\0",
            b"[\x06u" + symbol("Table") + b"\x0f\x01",
            *(good[:i] for i in range(1, len(good))),
        ):
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.load(body)
        invalid = self.root / "Map001.rxdata"
        invalid.write_bytes(b"\x04\x07[\0")
        with self.assertRaises(ValueError):
            parse(invalid, "xp")
