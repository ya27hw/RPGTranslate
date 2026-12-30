"""RPG Maker MV/MZ. Only rewrite explicitly recognized JSON string tokens."""

from __future__ import annotations

import codecs
import json
import math
import re
from collections.abc import Callable
from pathlib import Path

from .base import SCENE_BREAKS, Document, Unit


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

_STATE_MESSAGES = {
    "message1": "Applied to actor",
    "message2": "Applied to enemy",
    "message3": "Ongoing status",
    "message4": "Status removed",
}
_PARAMETERS = (
    "max HP",
    "max MP",
    "attack",
    "defense",
    "magic attack",
    "magic defense",
    "agility",
    "luck",
)


def _state_context(record, field):
    """Describe stock MV/MZ state fields only. Never forward notes or scripts."""
    parts = [_STATE_MESSAGES[field]]
    name = record.get("name")
    if isinstance(name, str):
        # Quote the original display name as data, separate from the message.
        name = " ".join(name[:80].split())
        if name:
            parts.append("State name: " + json.dumps(name, ensure_ascii=False))

    # Trait 21 scales a base parameter. Games can rename the default slots.
    # Do not infer a net effect from contradictory rates or plugin traits.
    traits = record.get("traits")
    lower, higher = set(), set()
    if isinstance(traits, list) and len(traits) <= 128:
        for trait in traits:
            if not isinstance(trait, dict) or trait.get("code") != 21:
                continue
            slot, rate = trait.get("dataId"), trait.get("value")
            if type(slot) is not int or not 0 <= slot < len(_PARAMETERS):
                continue
            if type(rate) not in (int, float) or rate < 0 or rate == 1:
                continue
            (lower if rate < 1 else higher).add(slot)
    for label, slots in (("Reduced", lower - higher), ("Raised", higher - lower)):
        if slots:
            names = ", ".join(_PARAMETERS[i] for i in sorted(slots))
            parts.append(f"{label} (default stat names): {names}")

    timing = record.get("autoRemovalTiming")
    if type(timing) is int and timing in (1, 2):
        when = "action end" if timing == 1 else "turn end"
        lo, hi = record.get("minTurns"), record.get("maxTurns")
        if type(lo) is int and type(hi) is int and 1 <= lo <= hi <= 9999:
            duration = str(lo) if lo == hi else f"{lo}-{hi}"
            when += f" ({duration} {'turn' if hi == 1 else 'turns'})"
        parts.append("Auto-removal: " + when)
    if record.get("removeAtBattleEnd") is True:
        parts.append("Removed at battle end")
    return ". ".join(parts) + "."


_PLUGIN_COMMENT = re.compile(r"\s+|//[^\r\n\u2028\u2029]*|/\*.*?\*/", re.DOTALL)
_PLUGIN_HEADER = re.compile(r"(?:var|let|const)\s+\$plugins\s*=\s*")
_CONFIG_GROUPS = (
    ("NumberOptions", "数値項目"),
    ("StringOptions", "文字項目"),
    ("SwitchOptions", "スイッチ項目"),
    ("VolumeOptions", "音量項目"),
)
_INPUT_CAPTIONS = {
    "text" + suffix
    for suffix in (
        "Apply",
        "Rollback",
        "Default",
        "ChangeLayout",
        "Exit",
        "Empty",
        "OK",
        "Cancel",
        "Shift",
        "Menu",
        "Pageup",
        "Pagedown",
        "Escape",
        "Symbol6",
        "Symbol7",
        "Symbol8",
        "Up",
        "Down",
        "Left",
        "Right",
        "KeyUp",
        "KeyDown",
        "KeyLeft",
        "KeyRight",
    )
}
_PLUGIN_TEXT = re.compile(
    r"(?:[a-z0-9]*?(?:text|title|label|description|message|caption|help|"
    r"objective|summary|prompt|commandname|displayname|questname|menuname|"
    r"dialogue|greeting|hint|tooltip|choice)s?[0-9]*)"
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
    r"""[ \t]*(?P<call>\$gameMessage\.(?:add|addText|setSpeakerName)|(?:window\.)?(?:alert|confirm))"""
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


def _plain_caption(value):
    """Only simple display literals from the plugin's known parameter schema."""
    return (
        isinstance(value, str)
        and value == value.strip()
        and any(c.isalpha() for c in value)
        and len(value.splitlines()) == 1
        and not re.search(
            r"\\|[{}<>]|\$\w|(?:^|\s)(?:https?://|(?:img|audio|js|data)/)"
            r"|\.(?:png|jpe?g|webp|ogg|m4a|wav|webm|mp4|js|json)$",
            value,
            re.IGNORECASE,
        )
        and not value.startswith(("[", '"'))
    )


def _option_lists(params):
    """CustomizeConfigItem reads arrays of JSON-encoded structs, in alias order."""
    for aliases in _CONFIG_GROUPS:
        field = next((name for name in aliases if params.get(name)), None)
        if not field:
            continue
        try:
            raw = params[field]
            _require(isinstance(raw, str))
            options = _Json(raw, len(raw) - len(raw.lstrip()))
            _require(isinstance(options.root, list))
            structs = []
            for entry in options.root:
                _require(isinstance(entry, str))
                item = _Json(entry, len(entry) - len(entry.lstrip()))
                _require(isinstance(item.root, dict))
                structs.append(item)
        except (ValueError, RecursionError):
            yield field, None, []
        else:
            yield field, options, structs


def _command_word(value):
    # MV's command356 splits on ASCII spaces, and both plugins use args[0].
    # Use a visible nonbreaking space in the command and its matching key.
    _require(
        _plain_caption(value) and "\t" not in value,
        "invalid plugin argument",
    )
    return value.replace(" ", "\u00a0")


def _write_child(child):
    def render(values):
        edited = child.render(values)
        return edited if edited != child.source else None

    return render


class _Extractor:
    def __init__(self, data, stem, plugins):
        self.data = data
        self.stem = stem
        self.plugins = plugins
        self.units = []
        self.extra = []
        self.option_keys = {}
        self.name_inputs = []
        self.warnings = []

    def warn(self, path, reason):
        if len(self.warnings) < 100:
            self.warnings.append(f"{_pointer(path)} {reason}")
        elif len(self.warnings) == 100:
            self.warnings.append("Additional warnings suppressed for this file")

    def add(
        self,
        path,
        text,
        kind,
        *,
        speaker="",
        scene="",
        target=None,
        prefix=(),
        encode=None,
        plugin_field="",
        actor_id=0,
        compares_name=False,
        state_context="",
    ):
        _require(isinstance(text, str), f"expected text at {_pointer(path)}")
        if not text.strip():
            return None
        key = _pointer(prefix + path)
        destination = self.extra if plugin_field else self.units
        label = "script " if encode else ""
        if plugin_field:
            label = f"plugin field {plugin_field} "
        destination.append(
            Unit(
                key,
                text,
                kind,
                f"{label}{self.stem} {key}",
                speaker,
                scene=scene,
                actor_id=actor_id if type(actor_id) is int and actor_id > 0 else 0,
                compares_name=compares_name,
                state_context=state_context,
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
                        actor = (
                            record.get("id", i)
                            if self.stem == "actors" and field == "name"
                            else 0
                        )
                        state_context = ""
                        if (
                            self.stem == "states"
                            and field in _STATE_MESSAGES
                            and record[field]
                        ):
                            state_context = _state_context(record, field)
                        self.add(
                            (i, field),
                            record[field],
                            kind,
                            actor_id=actor,
                            state_context=state_context,
                        )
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
                keys = self.plugin_fields(plugin, params, (i, "parameters"))
                self.plugin(
                    {k: v for k, v in params.items() if k not in keys},
                    (i, "parameters"),
                    self.data,
                )
        elif "quest" in self.stem:
            self.plugin(root, (), self.data, quest=True)
        elif self.stem in {"mapinfos", "animations", "tilesets"}:
            _require(isinstance(root, list))
            if any(item.get("note") for _, item in _records(root)):
                self.warn((), "custom note metadata left intact")
        else:
            self.warn((), "unsupported database")
        return self.units + self.extra

    def plugin_fields(self, plugin, params, prefix):
        """Avoid interpreting IDs, scripts, file paths, or generic 'Name' keys."""
        name = plugin.get("name")
        if not isinstance(name, str) or plugin.get("status") is not True:
            return set()
        name = name.casefold()
        if name == "customizeconfigitem":
            for field, options, structs in _option_lists(params):
                location = prefix + (field,)
                if options is None:
                    self.warn(location, "invalid option list left intact")
                    continue
                for j, item in enumerate(structs):
                    value = item.root.get("Name")
                    if not _plain_caption(value):
                        self.warn(
                            location + (j,), "unsupported option label left intact"
                        )
                        continue
                    key = self.add(
                        ("Name",),
                        value.replace("\u00a0", " "),
                        "config_option",
                        target=item,
                        prefix=location + ("@json", j, "@json"),
                        encode=_command_word,
                        plugin_field="config",
                    )
                    self.option_keys[key] = value
                    options.edits[(j,)] = _write_child(item)
                if options.edits:
                    self.data.edits[location] = _write_child(options)
            return {key for aliases in _CONFIG_GROUPS for key in aliases}
        keys = {
            "mano_inputconfig": _INPUT_CAPTIONS,
            "tmgreedshop": {"greedCommand"},
        }.get(name, set())
        for key, value in params.items():
            if key in keys and _plain_caption(value):
                self.add(
                    prefix + (key,),
                    value,
                    "menu",
                    plugin_field="shop" if name == "tmgreedshop" else "input",
                )
            elif key in keys and value:
                self.warn(prefix + (key,), "unsupported caption left intact")
        return keys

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
        segment = 0
        level = 0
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
            if indent != level or code in SCENE_BREAKS:
                segment = i
                level = indent
                speaker = ""
            here = path + (i, "parameters")
            if code != 401:
                speaker = ""
            if code == 101 and len(params) >= 5 and params[4] is not None:
                speaker = params[4]
                self.add(here + (4,), speaker, "name")
            elif code in {401, 405}:
                _require(params)
                self.add(
                    here + (0,),
                    params[0],
                    "dialogue",
                    speaker=speaker,
                    scene=f"{_pointer(path)}:{segment}",
                )
            elif code == 303 and len(params) >= 2:
                if all(type(p) is int and p > 0 for p in params[:2]):
                    self.name_inputs.append((params[0], params[1]))
            elif code == 111 and len(params) >= 4 and params[0] == 4 and params[2] == 1:
                self.warn(here, "Actor names are compared in event conditions")
                self.add(
                    here + (3,),
                    params[3],
                    "name",
                    actor_id=params[1],
                    compares_name=True,
                )
            elif code in {320, 324, 325}:
                _require(len(params) > 1)
                self.add(
                    here + (1,),
                    params[1],
                    "profile" if code == 325 else "name",
                    actor_id=params[0] if code == 320 else 0,
                )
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
        command, space, rest = source.partition(" ")
        arg, sep, tail = rest.partition(" ")
        if space and _plain_caption(arg):
            kind = None
            if command == "greedCommand" and "tmgreedshop" in self.plugins:
                kind = "menu"
            elif (
                command.upper() in ("CC_UNLOCK", "オプション任意項目の隠し解除")
                and isinstance(self.plugins, dict)
                and arg in self.plugins.get("customizeconfigitem", ())
            ):
                kind = "config_option"
            if kind:

                def encode(value):
                    return command + space + _command_word(value) + sep + tail

                self.add(
                    path,
                    arg.replace("\u00a0", " "),
                    kind,
                    encode=encode,
                    plugin_field="shop" if kind == "menu" else "config",
                )
                return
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
                target.edits[path] = _write_child(nested)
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


def _read(path):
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
    except RecursionError as exc:
        raise ValueError("JSON too deeply nested") from exc
    return data, raw, codec


def active_plugins(path: Path) -> dict[str, frozenset[str]]:
    """Read enabled plugin IDs and known literal configuration lookup keys."""
    data, _, _ = _read(path)
    enabled = {}
    for _, record in _records(data.root):
        name = record.get("name")
        if record.get("status") is not True or not isinstance(name, str):
            continue
        name = name.casefold()
        keys = set()
        if name == "customizeconfigitem":
            params = record.get("parameters")
            _require(isinstance(params, dict), "expected plugin parameters")
            for _, _, structs in _option_lists(params):
                for item in structs:
                    value = item.root.get("Name")
                    if _plain_caption(value):
                        keys.add(value)
        enabled[name] = frozenset(keys)
    return enabled


def parse(
    path: Path, engine: str, encoding: str | None = None, *, plugins=frozenset()
) -> Document:
    """Read UTF-8 game data. Never evaluate JavaScript or change the source file."""
    _require(engine in {"mv", "mz"}, "expected mv or mz")
    data, raw, codec = _read(path)
    try:
        adapter = _Extractor(data, path.stem.lower(), plugins)
        units = adapter.extract()
        # The token index suffices for rendering. Release large numeric map arrays.
        del data.root
    except RecursionError as exc:
        raise ValueError("JSON too deeply nested") from exc

    original = {u.key: u.text for u in units}
    option_keys = adapter.option_keys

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
        # Compare actual command arguments, including the unchanged keys of a
        # partial export. A visible space and a nonbreaking space may collapse.
        seen = {}
        for key, old in option_keys.items():
            word = _command_word(changes[key]) if key in changes else old
            _require(seen.setdefault(word, old) == old, "ambiguous option name")
        return data.render(changes).encode(codec) if changes else raw

    # Stock MV prepends a battler name directly to these fragments. Its second
    # skill line stands alone. MZ formats complete templates with name slots.
    prefixed = ()
    if engine == "mv" and adapter.stem in ("skills", "states"):
        prefixed = tuple(
            u
            for u in units
            if u.kind == "message"
            and (adapter.stem == "states" or u.key.endswith("/message1"))
        )
    return Document(
        units,
        render,
        adapter.warnings,
        name_inputs=tuple(adapter.name_inputs),
        name_prefixed_messages=prefixed,
    )
