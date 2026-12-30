"""Read RGSS Ruby Marshal 4.8 as data and splice approved string payloads.

Format reference: https://docs.ruby-lang.org/en/3.3/marshal_rdoc.html
Never instantiate game classes, call load hooks or rebuild object/symbol tables.
Unsupported tags fail closed. Object indices are stable through length changes.
"""

import codecs
from dataclasses import dataclass
from pathlib import Path

from .base import SCENE_BREAKS, Document, Unit

_MAX_BYTES = 64 * 1024 * 1024
_MAX_VALUES = 1_000_000
_MAX_TEXT = 1024 * 1024


@dataclass(slots=True, eq=False)
class _Object:
    tag: bytes
    index: int
    value: object = None
    name: bytes = b""
    refs: int = 1
    start: int = 0
    end: int = 0
    encoding: bytes | None = None


class _Reader:
    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0
        self.budget = _MAX_VALUES
        self.objects: list[_Object] = []
        self.symbols: list[bytes] = []

    def take(self, n):
        if n < 0 or self.pos + n > len(self.data):
            raise ValueError(f"Invalid Marshal length at {self.pos}")
        self.pos += n
        return self.data[self.pos - n : self.pos]

    def integer(self):
        n = int.from_bytes(self.take(1), "little", signed=True)
        if n == 0:
            return 0
        if abs(n) > 4:
            return n - 5 if n > 0 else n + 5
        value = int.from_bytes(self.take(abs(n)), "little")
        return value if n > 0 else value - (1 << (-8 * n))

    def count(self):
        n = self.integer()
        if n < 0 or n > min(self.budget, len(self.data) - self.pos):
            raise ValueError(f"Invalid Marshal count at {self.pos}")
        return n

    def link(self, table):
        idx = self.integer()
        if not 0 <= idx < len(table):
            raise ValueError(f"Invalid Marshal reference at {self.pos}")
        return table[idx]

    def symbol(self, depth):
        if not self.data.startswith((b":", b";", b"I:"), self.pos):
            raise ValueError(f"Expected Marshal symbol at {self.pos}")
        return self.read(depth)

    def fields(self, depth):
        result = {}
        for _ in range(self.count()):
            name = self.symbol(depth)
            if name in result:
                raise ValueError("Duplicate Marshal field")
            result[name] = self.read(depth)
        return result

    def read(self, depth=0):
        if depth > 96 or self.budget <= 0:
            raise ValueError("Marshal complexity limit exceeded")
        self.budget -= 1
        tag = self.take(1)
        depth += 1
        if tag == b"0":
            return None
        if tag in (b"T", b"F"):
            return tag == b"T"
        if tag == b"i":
            return self.integer()
        if tag == b":":
            length = self.integer()
            if not 0 < length <= 4096:
                raise ValueError("Invalid Marshal symbol length")
            self.symbols.append(self.take(length))
            return self.symbols[-1]
        if tag == b";":
            return self.link(self.symbols)
        if tag == b"@":
            obj = self.link(self.objects)
            obj.refs += 1
            return obj
        if tag == b"I":
            # Encoding metadata wraps the string or symbol without taking an index.
            if self.data[self.pos : self.pos + 1] not in (b'"', b":", b"/", b"u"):
                raise ValueError("Unsupported Marshal instance-variable wrapper")
            obj = self.read(depth)
            attrs = self.fields(depth)
            if isinstance(obj, _Object) and obj.tag == b'"':
                if b"E" in attrs and type(attrs[b"E"]) is bool:
                    obj.encoding = b"utf-8" if attrs[b"E"] else b"ascii"
                elif b"encoding" in attrs:
                    label = attrs[b"encoding"]
                    if not _is(label, b'"') or len(label.value) > 64:
                        raise ValueError("Invalid Marshal encoding label")
                    obj.encoding = label.value.lower()
                elif b"E" in attrs:
                    raise ValueError("Invalid Marshal encoding flag")
            return obj

        if len(self.objects) >= 250_000:
            raise ValueError("Too many Marshal objects")
        obj = _Object(tag, len(self.objects))
        self.objects.append(obj)
        if tag == b'"':
            obj.start = self.pos
            obj.value = self.take(self.integer())
            obj.end = self.pos
        elif tag == b"[":
            obj.value = [self.read(depth) for _ in range(self.count())]
        elif tag in (b"{", b"}"):
            # Discard edges, retaining the objects themselves and reference counts.
            for _ in range(2 * self.count() + int(tag == b"}")):
                self.read(depth)
        elif tag == b"o":
            obj.name = self.symbol(depth)
            obj.value = self.fields(depth)
        elif tag == b"u":
            obj.name = self.symbol(depth)
            self.take(self.integer())  # Table, Tone, Color, etc. stay opaque
        elif tag == b"l":
            if self.take(1) not in (b"+", b"-"):
                raise ValueError("Invalid Marshal bignum")
            self.take(2 * self.integer())
        elif tag in (b"f", b"/", b"c", b"m", b"M"):
            self.take(self.integer())
            if tag == b"/":
                self.take(1)
        else:
            raise ValueError(f"Unsupported Marshal tag {tag!r} at {self.pos - 1}")
        return obj

    def load(self):
        if self.take(2) != b"\x04\x08":
            raise ValueError("Expected Ruby Marshal 4.8")
        root = self.read()
        if self.pos != len(self.data):
            raise ValueError("Trailing data after Marshal root")
        if not isinstance(root, _Object) or root.tag not in (b"[", b"o", b"{", b"}"):
            raise ValueError("Unexpected RGSS root object")


def _is(obj, tag):
    return isinstance(obj, _Object) and obj.tag == tag


def _length(n: int) -> bytes:
    if n == 0:
        return b"\x00"
    if n < 123:
        return bytes([n + 5])
    width = (n.bit_length() + 7) // 8
    return bytes([width]) + n.to_bytes(width, "little")


_NAMES = {
    b"RPG::Actor": "name",
    b"RPG::Class": "term",
    b"RPG::Enemy": "enemy",
    b"RPG::Item": "item",
    b"RPG::Weapon": "item",
    b"RPG::Armor": "item",
    b"RPG::Skill": "skill",
    b"RPG::State": "term",
}
_SYSTEM = {
    b"@game_title",
    b"@currency_unit",
    b"@elements",
    b"@armor_types",
    b"@weapon_types",
    b"@skill_types",
    b"@equip_types",
}
_STANDARD_CLASSES = {
    b"Actor",
    b"Animation",
    b"Area",
    b"Armor",
    b"AudioFile",
    b"BaseItem",
    b"BGM",
    b"BGS",
    b"Class",
    b"CommonEvent",
    b"Enemy",
    b"Event",
    b"EventCommand",
    b"EquipItem",
    b"Item",
    b"Map",
    b"MapInfo",
    b"ME",
    b"MoveCommand",
    b"MoveRoute",
    b"SE",
    b"Skill",
    b"State",
    b"System",
    b"Tileset",
    b"Troop",
    b"UsableItem",
    b"Weapon",
}
_TERMS = {
    b"basic",
    b"etypes",
    b"params",
    b"commands",
    b"gold",
    b"hp",
    b"hp_a",
    b"sp",
    b"mp",
    b"mp_a",
    b"atk",
    b"def",
    b"pdef",
    b"mdef",
    b"str",
    b"dex",
    b"agi",
    b"int",
    b"spi",
    b"attack",
    b"skill",
    b"guard",
    b"item",
    b"equip",
    b"weapon",
    b"weapon1",
    b"weapon2",
    b"armor1",
    b"armor2",
    b"armor3",
    b"armor4",
    b"level",
    b"level_a",
    b"fight",
    b"escape",
    b"status",
    b"save",
    b"game_end",
    b"new_game",
    b"continue",
    b"shutdown",
    b"to_title",
    b"cancel",
}
_LABELS = {
    b"utf-8": "utf-8",
    b"ascii": "ascii",
    b"us-ascii": "ascii",
    b"shift_jis": "cp932",
    b"windows-31j": "cp932",
    b"cp932": "cp932",
    b"euc-jp": "euc_jp",
    b"gbk": "gbk",
    b"big5": "big5",
    b"windows-1252": "cp1252",
    b"iso-8859-1": "iso8859-1",
}


def _decode(obj, encoding):
    if obj.encoding is not None:
        encoding = _LABELS.get(obj.encoding)
        if not encoding:
            raise ValueError(f"Unsupported encoding on RGSS string {obj.index}")
    if not encoding:
        try:
            return obj.value.decode("utf-8"), "utf-8"
        except UnicodeDecodeError:
            encoding = "cp932"
    return obj.value.decode(encoding), encoding


class _Extractor:
    def __init__(self, engine, encoding):
        self.engine = engine
        self.encoding = encoding
        self.warnings = []
        self.fields = {}
        self.uses = {}
        self.mirrors = {}
        self.choices = {}
        self.scenes = {}
        self.segments = {}

    def warn(self, message):
        if len(self.warnings) < 100:
            self.warnings.append(message)
        elif len(self.warnings) == 100:
            self.warnings.append("Additional warnings suppressed for this file")

    def add(self, obj, kind, context):
        if obj is None:
            return
        if not _is(obj, b'"'):
            raise ValueError(f"Expected RGSS string in {context}")
        self.fields.setdefault(obj, (kind, context))
        self.uses[obj] = self.uses.get(obj, 0) + 1

    def array(self, obj, context):
        if not _is(obj, b"["):
            raise ValueError(f"Expected RGSS array in {context}")
        if obj.refs > 1:
            self.warn(f"{context} shared array left unchanged")
            return []
        return obj.value

    def command(self, obj, group):
        code = obj.value.get(b"@code")
        indent = obj.value.get(b"@indent", 0)
        if type(code) is not int or type(indent) is not int:
            raise ValueError("Invalid RGSS event command")
        context = f"Event {group} command {obj.index} code {code}"
        params = self.array(obj.value.get(b"@parameters"), context)
        segment, level = self.segments.get(group, (0, 0))
        if level != indent or code in SCENE_BREAKS:
            segment = obj.index
        self.segments[group] = segment, indent
        key = group, indent
        if code == 404:
            self.choices.pop(key, None)
            return
        if not params:
            if code in (102, 401, 405, 320, 324) or (
                code == 101 and self.engine == "xp"
            ):
                self.warn(f"{context} missing text parameters")
            return
        if code in (401, 405) or (code == 101 and self.engine == "xp"):
            self.add(params[0], "dialogue", context)
            self.scenes[context] = f"{group}:{segment}"
        elif code == 102:
            options = self.array(params[0], context)
            self.choices[key] = options
            for i, option in enumerate(options):
                self.add(option, "choice", f"{context} choice {i}")
        elif code == 402 and len(params) > 1:
            options = self.choices.get(key, [])
            index, label = params[:2]
            if type(index) is not int or not 0 <= index < len(options):
                self.warn(f"{context} unmatched branch label left intact")
                return
            source = options[index]
            if _is(source, b'"') and source is label:
                self.uses[source] += 1
            elif _is(label, b'"') and label.refs > 1:
                self.warn(f"{context} shared branch label left intact")
            elif (
                _is(source, b'"')
                and _is(label, b'"')
                and label.value == source.value
                and label.encoding == source.encoding
            ):
                self.mirrors.setdefault(source, []).append((label.start, label.end))
            else:
                self.warn(f"{context} inconsistent branch label left intact")
        elif code == 111 and len(params) >= 4 and params[0] == 4 and params[2] == 1:
            self.warn("Actor names are compared in event conditions")
            self.add(params[3], "name", context)
        elif code in (320, 324) and len(params) > 1:
            self.add(params[1], "name", context)
        elif (
            code in (108, 408, 355, 655, 356)
            or (code == 111 and params[0] == 12)
            or (code == 122 and len(params) > 3 and params[3] == 4)
        ):
            self.warn(f"{context} script, comment or plugin command left intact")

    def database(self, obj):
        name = obj.name
        record = f"{name.decode('ascii', 'replace')[:64]} {obj.index}"
        for field, value in obj.value.items():
            context = f"{record} {field.decode('ascii', 'replace')[:64]}"
            if field == b"@note" and _is(value, b'"') and value.value:
                self.warn(f"{context} custom metadata left intact")
            elif name in _NAMES:
                if field == b"@name":
                    self.add(value, _NAMES[name], context)
                elif field == b"@description":
                    self.add(value, "description", context)
                elif field == b"@nickname" and name == b"RPG::Actor":
                    self.add(value, "name", context)
                elif field == b"@skill_name" and name == b"RPG::Class":
                    self.add(value, "skill", context)
                elif field in (b"@message1", b"@message2", b"@message3", b"@message4"):
                    self.add(value, "message", context)
            elif name == b"RPG::Map" and field == b"@display_name":
                self.add(value, "name", context)
            elif (name == b"RPG::System" and field in _SYSTEM) or (
                name in (b"RPG::System::Words", b"RPG::System::Terms")
                and field.startswith(b"@")
                and field[1:] in _TERMS
            ):
                kind = "term" if name == b"RPG::System" else "menu"
                if _is(value, b"["):
                    for i, item in enumerate(self.array(value, context)):
                        self.add(item, kind, f"{context}[{i}]")
                else:
                    self.add(value, kind, context)

    def extract(self, objects):
        # A command list is an array; use its object index to scope choice mirrors.
        groups = {
            child: obj.index
            for obj in objects
            if obj.tag == b"["
            for child in obj.value
            if _is(child, b"o") and child.name == b"RPG::EventCommand"
        }
        for obj in objects:
            if obj.tag == b"u" and obj.name not in (
                b"Table",
                b"Tone",
                b"Color",
                b"Rect",
            ):
                self.warn(f"Custom binary object {obj.index} left intact")
            if obj.tag != b"o":
                continue
            if obj.name == b"RPG::EventCommand":
                self.command(obj, groups.get(obj, obj.index))
            elif obj.name == b"RPG::MoveCommand" and obj.value.get(b"@code") == 45:
                self.warn(f"Movement script {obj.index} left intact")
            elif (
                obj.name.startswith(b"RPG::")
                and obj.name[5:].partition(b"::")[0] in _STANDARD_CLASSES
            ):
                self.database(obj)
            else:
                self.warn(f"Custom class at object {obj.index} left intact")

        spans = {}
        for obj, (kind, context) in self.fields.items():
            if not obj.value:
                continue
            # One editable string may alias a protected script, asset, hash key, etc.
            if obj.refs != self.uses[obj]:
                self.warn(f"{context} shared with an unrecognized field, left intact")
                continue
            if len(obj.value) > _MAX_TEXT or b"\0" in obj.value:
                self.warn(f"{context} oversized or binary string left intact")
                continue
            text, encoding = _decode(obj, self.encoding)
            if not text.strip():
                continue
            key = f"s{obj.index}"
            unit = Unit(
                key,
                text,
                kind,
                context,
                encoding=encoding,
                scene=self.scenes.get(context, "") if obj.refs == 1 else "",
            )
            spans[key] = (unit, [(obj.start, obj.end), *self.mirrors.get(obj, [])])
        return spans


def _render(data, spans, changes):
    if not changes:
        return data
    edits = []
    size = len(data)
    for key, text in changes.items():
        if key not in spans:
            raise ValueError(f"Unknown RGSS locator {key}")
        unit, locations = spans[key]
        if text == unit.text:
            continue
        if not isinstance(text, str) or "\x00" in text or len(text) > _MAX_TEXT:
            raise ValueError(f"Invalid RGSS replacement for {key}")
        raw = text.encode(unit.encoding)
        if len(raw) > _MAX_TEXT or raw.decode(unit.encoding) != text:
            raise ValueError(f"Lossy or oversized RGSS replacement for {key}")
        replacement = _length(len(raw)) + raw
        for start, end in locations:
            size += len(replacement) - (end - start)
            if size > _MAX_BYTES:
                raise ValueError("RGSS output exceeds size limit")
            edits.append((start, end, replacement))
    out = bytearray()
    pos = 0
    for start, end, replacement in sorted(edits):
        out.extend(data[pos:start])
        out.extend(replacement)
        pos = end
    out.extend(data[pos:])
    return bytes(out)


def parse(path: Path, engine: str, encoding: str | None = None) -> Document:
    if engine not in ("xp", "vx", "vxace"):
        raise ValueError("Expected RGSS engine")
    with path.open("rb") as stream:
        data = stream.read(_MAX_BYTES + 1)
    if len(data) > _MAX_BYTES:
        raise ValueError("RGSS input exceeds size limit")
    reader = _Reader(data)
    reader.load()
    if encoding:
        try:
            encoding = codecs.lookup(encoding).name
            if "A".encode(encoding) != b"A":
                raise ValueError("RGSS requires an ASCII-compatible encoding")
        except LookupError as exc:
            raise ValueError("Invalid RGSS text encoding") from exc
    extractor = _Extractor(engine, encoding)
    if path.stem.casefold() == "scripts":
        extractor.warn("Compressed RGSS scripts left intact")
        spans = {}
    else:
        spans = extractor.extract(reader.objects)
        if (
            not spans
            and not extractor.warnings
            and not any(o.name.startswith(b"RPG::") for o in reader.objects)
        ):
            extractor.warn("No recognized RGSS records")
    units = [unit for unit, _ in spans.values()]
    return Document(
        units, lambda changes: _render(data, spans, changes), extractor.warnings
    )
