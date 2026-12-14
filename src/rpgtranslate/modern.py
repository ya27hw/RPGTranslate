"""RPG Maker MV/MZ. Only rewrite explicitly recognized JSON string tokens."""

from __future__ import annotations

import codecs
import json
import math
import re
from collections.abc import Callable
from pathlib import Path

from .base import Document, Unit


def _require(condition, msg="malformed RPG Maker data"):
    if not condition:
        raise ValueError(msg)


def _object(pairs):
    obj = dict(pairs)
    _require(len(pairs) == len(obj), "duplicate JSON key")
    _require(all(len(k) <= 1024 for k in obj), "oversized JSON key")
    return obj


def _pointer(path):
    return "/" + "/".join(str(k).replace("~", "~0").replace("/", "~1") for k in path)


class _Json:
    """Index the validated document's strings in JSON traversal order.

    Operating on source spans preserves all other bytes, including whitespace,
    number spelling, escapes and plugin wrappers. Nested JSON gets its own index.
    """

    def __init__(self, source: str, start=0, *, plugin=False):
        self.source = source
        decoder = json.JSONDecoder(object_pairs_hook=_object)
        self.root, end = decoder.raw_decode(source, start)
        tail = source[end:].strip(" \t\r\n")
        _require(not tail or (plugin and tail == ";"), "unexpected text after JSON")
        self.spans = {}
        self.edits: dict[tuple, Callable[[dict[str, str]], str | None]] = {}
        pos = start

        def token():
            nonlocal pos
            left = source.index('"', pos)
            value, pos = decoder.raw_decode(source, left)
            value.encode("utf-8")  # reject lone surrogates, including escaped ones
            return left, pos

        def index(node, path):
            _require(len(path) <= 96, "JSON too deeply nested")
            if isinstance(node, dict):
                for k, v in node.items():
                    token()  # consume the key
                    index(v, path + (k,))
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    index(v, path + (i,))
            elif isinstance(node, str):
                _require(len(self.spans) < 250_000, "too many JSON string values")
                self.spans[path] = token()
            elif isinstance(node, float):
                _require(math.isfinite(node), "non-finite JSON number")

        index(self.root, ())

    def render(self, values):
        output = []
        pos = 0
        for path, (left, right) in self.spans.items():
            if path in self.edits and (value := self.edits[path](values)) is not None:
                output.extend((self.source[pos:left], json.dumps(value)))
                pos = right
        output.append(self.source[pos:])
        return "".join(output)


_DATABASE = {
    "actors": "name",
    "classes": "term",
    "skills": "skill",
    "items": "item",
    "weapons": "item",
    "armors": "item",
    "enemies": "enemy",
    "states": "term",
}

_PLUGIN_COMMENT = re.compile(r"\s+|//[^\r\n\u2028\u2029]*|/\*.*?\*/", re.DOTALL)
_PLUGIN_HEADER = re.compile(r"(?:var|let|const)\s+\$plugins\s*=\s*")
_PLUGIN_TEXT = re.compile(
    r"(?:[a-z0-9]*?(?:text|title|label|description|message|caption|help|"
    r"objective|summary|prompt|commandname|displayname|questname|menuname|"
    r"dialogue|greeting|hint|choice)s?[0-9]*)"
)
_PLUGIN_CONTAINER = {
    "quest",
    "quests",
    "questlist",
    "questdata",
    "questdefinitions",
    "steps",
    "choicecommands",
    "commands",
    "menucommands",
    "options",
    "entries",
    "rewards",
}
_SCRIPT_CALL = re.compile(
    r"""[ \t]*(?P<call>\$gameMessage\.(?:add|setSpeakerName)|(?:window\.)?alert)"""
    r"""[ \t]*\([ \t]*(?P<literal>"(?:[^"\\\r\n]|\\.)*"|'(?:[^'\\\r\n]|\\.)*')"""
    r"""[ \t]*\)[ \t]*;?[ \t]*"""
)


def _script_text(literal):
    # Only the JSON-compatible subset of JS escapes, plus \' in single quotes.
    if literal[0] == "'":
        escapes = {"\\'": "'", '"': '\\"'}
        body = re.sub(r'\\.|"', lambda m: escapes.get(m[0], m[0]), literal[1:-1])
        literal = '"' + body + '"'
    text = json.loads(literal)
    text.encode("utf-8")
    return text


def _records(items):
    _require(isinstance(items, list), "expected record array")
    for index, record in enumerate(items):
        if record is not None:
            _require(isinstance(record, dict), "expected record object")
            yield index, record


class _Extractor:
    def __init__(self, data, stem):
        self.data = data
        self.stem = stem
        self.units = []
        self.warnings = []

    def warn(self, path, reason):
        if len(self.warnings) < 100:
            self.warnings.append(f"{_pointer(path)} {reason}")
        elif len(self.warnings) == 100:
            self.warnings.append("Additional warnings suppressed for this file")

    def add(self, path, text, kind, *, speaker="", target=None, prefix=(), encode=None):
        _require(isinstance(text, str), f"expected text at {_pointer(path)}")
        if not text.strip():
            return None
        key = _pointer(prefix + path)
        self.units.append(
            Unit(
                key,
                text,
                kind,
                ("script " if encode else "") + f"{self.stem} {key}",
                speaker,
            )
        )
        target = target or self.data

        def replacement(values):
            if key not in values:
                return None
            return encode(values[key]) if encode else values[key]

        target.edits[path] = replacement
        return key

    def extract(self):
        root = self.data.root
        if self.stem in _DATABASE:
            fields = {
                "name": _DATABASE[self.stem],
                "nickname": "name",
                "description": "description",
                "profile": "profile",
                **{f"message{n}": "message" for n in range(1, 5)},
            }
            for i, record in _records(root):
                for field, kind in fields.items():
                    if field in record:
                        self.add((i, field), record[field], kind)
                if record.get("note"):
                    self.warn((i, "note"), "custom note metadata left intact")
        elif self.stem == "system":
            _require(isinstance(root, dict))
            for key in (
                "gameTitle",
                "currencyUnit",
                "elements",
                "skillTypes",
                "weaponTypes",
                "armorTypes",
                "equipTypes",
                "terms",
            ):
                if key in root:
                    self.terms(root[key], (key,))
        elif self.stem == "commonevents":
            for i, event in _records(root):
                self.commands(event.get("list"), (i, "list"))
        elif self.stem == "troops":
            self.pages(root, ())
        elif re.fullmatch(r"map\d+", self.stem):
            _require(isinstance(root, dict))
            if "displayName" in root:
                self.add(("displayName",), root["displayName"], "name")
            if root.get("note"):
                self.warn(("note",), "custom note metadata left intact")
            self.pages(root.get("events", []), ("events",))
        elif self.stem == "plugins":
            for i, plugin in _records(root):
                if plugin.get("status") is False:
                    self.warn((i,), "disabled plugin left intact")
                    continue
                params = plugin.get("parameters")
                _require(isinstance(params, dict), "expected plugin parameters")
                self.plugin(params, (i, "parameters"), self.data)
        elif "quest" in self.stem:
            self.plugin(root, (), self.data, quest=True)
        elif self.stem in {"mapinfos", "animations", "tilesets"}:
            _require(isinstance(root, list))
            if any(item.get("note") for _, item in _records(root)):
                self.warn((), "custom note metadata left intact")
        else:
            self.warn((), "unsupported database")
        return self.units

    def terms(self, value, path):
        if isinstance(value, list):
            for i, item in enumerate(value):
                self.terms(item, path + (i,))
        elif isinstance(value, dict):
            for k, item in value.items():
                self.terms(item, path + (k,))
        elif value is not None:
            kind = (
                "message"
                if "messages" in path
                else "menu"
                if "commands" in path
                else "term"
            )
            self.add(path, value, kind)

    def pages(self, records, path):
        for i, record in _records(records):
            if record.get("note"):
                self.warn(path + (i, "note"), "custom note metadata left intact")
            for j, page in _records(record.get("pages")):
                self.commands(page.get("list"), path + (i, "pages", j, "list"))

    def commands(self, commands, path):
        _require(isinstance(commands, list), "expected command array")
        choices = {}
        speaker = ""
        for i, command in enumerate(commands):
            _require(isinstance(command, dict), "expected command object")
            code, params = command.get("code"), command.get("parameters", [])
            indent = command.get("indent", 0)
            _require(
                type(code) is int
                and isinstance(params, list)
                and type(indent) is int
                and indent >= 0,
                "invalid event command",
            )
            here = path + (i, "parameters")
            if code != 401:
                speaker = ""
            if code == 101 and len(params) >= 5 and params[4] is not None:
                speaker = params[4]
                self.add(here + (4,), speaker, "name")
            elif code in {401, 405}:
                _require(params)
                self.add(here + (0,), params[0], "dialogue", speaker=speaker)
            elif code == 111 and len(params) >= 4 and params[0] == 4 and params[2] == 1:
                self.warn(here, "Actor names are compared in event conditions")
                self.add(here + (3,), params[3], "name")
            elif code in {320, 324, 325}:
                _require(len(params) > 1)
                self.add(here + (1,), params[1], "profile" if code == 325 else "name")
            elif code == 102:
                _require(params and isinstance(params[0], list))
                choices[indent] = [
                    (text, self.add(here + (0, n), text, "choice"))
                    for n, text in enumerate(params[0])
                ]
            elif code == 402:
                options = choices.get(indent, [])
                _require(
                    params and type(params[0]) is int and 0 <= params[0] < len(options),
                    "unmatched choice branch",
                )
                text, key = options[params[0]]
                if len(params) > 1:
                    _require(params[1] == text, "choice branch disagrees with prompt")
                    if key is not None:
                        self.data.edits[here + (1,)] = lambda values, k=key: values.get(
                            k
                        )
            elif code == 404:
                choices.pop(indent, None)
            elif code == 357:
                _require(len(params) >= 4 and isinstance(params[3], dict))
                self.plugin(params[3], here + (3,), self.data)
            elif code == 356:
                _require(params and isinstance(params[0], str))
                self.mv_command(params[0], here + (0,))
            elif code == 355:
                _require(params and isinstance(params[0], str))
                following = commands[i + 1] if i + 1 < len(commands) else None
                if isinstance(following, dict) and following.get("code") == 655:
                    self.warn(here, "multiline script left intact")
                else:
                    self.script(params[0], here + (0,))
            elif (
                code in {108, 408, 655}
                or (code == 122 and len(params) > 4 and params[3] == 4)
                or (code == 111 and params and params[0] == 12)
            ):
                self.warn(here, "custom command, comment or script left intact")

    def mv_command(self, source, path):
        # DrawTextPicture's text and final font size. Avoid guessing at other
        # positional formats where an extra word could become an argument.
        match = re.fullmatch(r"(D_TEXT +)(\S(?:[^\r\n]*\S)?)( +[0-9]+ *)", source)
        if not match:
            self.warn(path, "unrecognized MV plugin command left intact")
            return

        def encode(text):
            _require(
                len(text.splitlines()) == 1 and text == text.strip(),
                "invalid D_TEXT argument",
            )
            return match[1] + text + match[3]

        self.add(path, match[2], "plugin", encode=encode)

    def script(self, source, path):
        match = _SCRIPT_CALL.fullmatch(source)
        if not match:
            self.warn(path, "unrecognized script left intact")
            return
        try:
            text = _script_text(match["literal"])
        except ValueError:
            self.warn(path, "unsupported script escape left intact")
            return

        def encode(value):
            body = json.dumps(value)[1:-1].replace("'", r"\u0027")
            return (
                source[: match.start("literal") + 1]
                + body
                + source[match.end("literal") - 1 :]
            )

        kind = "name" if match["call"].endswith("setSpeakerName") else "dialogue"
        self.add(path, text, kind, encode=encode)

    def plugin(self, node, path, target, *, prefix=(), field="", quest=False, depth=0):
        """Handle named display fields, including RPG Maker's JSON-in-JSON structs."""
        location = prefix + path
        if depth >= 16:
            self.warn(location, "plugin nesting limit reached")
            return
        if field.endswith("context") or re.search(
            r"script|formula|eval|filename|filepath|code|url",
            field.replace("description", ""),
        ):
            self.warn(location, "possible script or asset left intact")
            return
        if isinstance(node, (list, dict)):
            entries = node.items() if isinstance(node, dict) else enumerate(node)
            for key, child in entries:
                name = (
                    re.sub(r"[\s_-]", "", key.lower())
                    if isinstance(key, str)
                    else field
                )
                self.plugin(
                    child,
                    path + (key,),
                    target,
                    prefix=prefix,
                    field=name,
                    quest=quest or "quest" in name,
                    depth=depth + 1,
                )
            return
        if not isinstance(node, str) or not node.strip():
            return
        value = node.strip()
        if value.lower() in {"true", "false", "null"} or re.fullmatch(
            r"-?[\d.]+", value
        ):
            return
        display = _PLUGIN_TEXT.fullmatch(field) or (
            quest and field in {"name", "detail", "details"}
        )
        if value.startswith(("[", "{", '"')) and (
            display or field in _PLUGIN_CONTAINER
        ):
            try:
                nested = _Json(node, len(node) - len(node.lstrip()))
            except ValueError:
                self.warn(location, "invalid nested JSON left intact")
                return
            self.plugin(
                nested.root,
                (),
                nested,
                prefix=location + ("@json",),
                field=field,
                quest=quest,
                depth=depth + 1,
            )
            if nested.edits:

                def write_nested(values):
                    edited = nested.render(values)
                    return edited if edited != node else None

                target.edits[path] = write_nested
            return
        if not display or re.match(r"(?i)(?:https?://|(?:img|audio|js|data)/)", value):
            self.warn(location, "unrecognized plugin value left intact")
            return
        kind = (
            "quest"
            if quest
            else "menu"
            if field.endswith(("label", "name", "title", "caption"))
            else "plugin"
        )
        self.add(path, node, kind, target=target, prefix=prefix)


def parse(path: Path, engine: str, encoding: str | None = None) -> Document:
    """Read UTF-8 game data. Never evaluate JavaScript or change the source file."""
    _require(engine in {"mv", "mz"}, "expected mv or mz")
    _require(path.stat().st_size <= 64 * 1024 * 1024, "MV/MZ file exceeds 64 MiB")
    raw = path.read_bytes()
    codec = "utf-8-sig" if raw.startswith(codecs.BOM_UTF8) else "utf-8"
    source = raw.decode(codec)
    start = re.match(r"[ \t\r\n]*", source).end()
    plugin = path.name.lower() == "plugins.js"
    if plugin:
        while comment := _PLUGIN_COMMENT.match(source, start):
            start = comment.end()
        header = _PLUGIN_HEADER.match(source, start)
        _require(header, "expected static $plugins assignment")
        start = header.end()
    try:
        data = _Json(source, start, plugin=plugin)
        adapter = _Extractor(data, path.stem.lower())
        units = adapter.extract()
        # The token index suffices for rendering. Release large numeric map arrays.
        del data.root
    except RecursionError as exc:
        raise ValueError("JSON too deeply nested") from exc

    original = {u.key: u.text for u in units}

    def render(values):
        changes = {}
        for key, value in values.items():
            _require(key in original, "unknown translation key")
            _require(
                isinstance(value, str) and value.strip() and "\0" not in value,
                "invalid translated string",
            )
            value.encode("utf-8")
            if original[key] != value:
                changes[key] = value
        return data.render(changes).encode(codec) if changes else raw

    return Document(units, render, adapter.warnings)
