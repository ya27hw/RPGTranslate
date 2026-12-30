"""Expose literal message name boxes without giving the model tag syntax to edit."""

import re
import unicodedata
from dataclasses import replace

from . import text
from .base import Document, Unit

# Consume escaped backslash pairs before looking for a real message escape.
# Bracketed control codes inside the name, such as actor references, are allowed.
_TAG = re.compile(r"\\\\|\\N[1-5CR]?<([^<>\r\n]*)>", re.IGNORECASE | re.ASCII)


def _tags(value):
    return (m for m in _TAG.finditer(value) if m[1] is not None)


def _literal(label):
    return any(c.isalpha() for c in text.visible(label))


def speaker(unit: Unit) -> str:
    """Give context a readable name, never an unresolved actor or variable ID."""
    if unit.kind == "dialogue" and not unit.context.startswith("script "):
        for match in _tags(unit.text):
            if _literal(match[1]):
                return text.visible(match[1]).strip()
    return ""


def validate_label(original: str, replacement: str) -> None:
    """Keep the same label slot and nested controls on an export and rescan."""
    if (
        not isinstance(replacement, str)
        or replacement != replacement.strip()
        or any(
            c in "<>\u2028\u2029" or unicodedata.category(c) in ("Cc", "Cs")
            for c in replacement
        )
        or "\\" in text.visible(replacement)
        or text.CONTROL.findall(replacement) != text.CONTROL.findall(original)
        or not _literal(replacement)
    ):
        raise ValueError("Keep a literal speaker name and its original control codes.")


def _key(unit, index):
    return f"{unit.key}/@namebox/{index}"


def _compose(units, edits):
    values = {unit.key: unit.text for unit in units}
    if edits.keys() - values.keys():
        raise ValueError("Unknown translation key")
    values.update(edits)
    for unit in units:
        if unit.kind != "dialogue" or unit.context.startswith("script "):
            continue
        line = values[unit.key]
        if not isinstance(line, str) or not line.strip():
            raise ValueError("Invalid message text")
        original = [m[0] for m in _tags(unit.text)]
        tags = list(_tags(line))
        if original != [m[0] for m in tags]:
            raise ValueError("Edit the speaker separately from the message text.")
        # Work on the translated line. The position of each tag may have moved.
        parts = []
        start = 0
        for index, match in enumerate(tags):
            key = _key(unit, index)
            if key not in values:
                continue
            raw = match[1]
            if values[key] == raw.strip():
                continue
            validate_label(raw.strip(), values[key])
            left = match.start(1) + len(raw) - len(raw.lstrip())
            start_next = match.start(1) + len(raw.rstrip())
            parts.extend((line[start:left], values[key]))
            start = start_next
        if parts:
            values[unit.key] = "".join(parts) + line[start:]
    return values


def expected(doc: Document, edits: dict[str, str]) -> dict[str, str]:
    """Expected text at each location when the exported document is reopened."""
    return _compose(doc.units, edits)


def expand(doc: Document) -> Document:
    """Append one independently addressable speaker per literal name occurrence."""
    labels = []
    tagged = False
    for unit in doc.units:
        if unit.kind != "dialogue" or unit.context.startswith("script "):
            continue
        for index, match in enumerate(_tags(unit.text)):
            tagged = True
            label = match[1].strip()
            if _literal(label):
                labels.append(
                    Unit(
                        _key(unit, index),
                        label,
                        "speaker",
                        f"namebox {unit.context}",
                        encoding=unit.encoding,
                    )
                )
    if not tagged:
        return doc
    units = doc.units + labels

    def render(edits):
        values = _compose(units, edits)
        return doc.render({unit.key: values[unit.key] for unit in doc.units})

    return replace(doc, units=units, render=render)
