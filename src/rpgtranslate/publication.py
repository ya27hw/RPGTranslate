"""Shared export and re-verification rules for data-only translations."""

import json
import re
import unicodedata
from pathlib import PurePosixPath

from . import nameboxes, text, terminology
from .provider import Fault


def keyboard_file(engine, target, docs, edits):
    """Select the stock Latin table for translated name checks tied to prompts."""
    if engine not in ("mv", "mz") or text.language(target) != "en":
        return None
    changed = False
    needs_source = False
    for rel, u, limit in terminology.input_checks(docs):
        value = edits.get(rel, {}).get(u.key, u.text)
        if value == u.text:
            needs_source |= not value.isascii()
        else:
            if reason := text.keyboard_warning(value, limit):
                raise Fault(f"{rel} {u.key} — {reason}")
            changed = True
    if changed:
        if needs_source:
            raise Fault(
                "Finish translating the name comparisons before changing the input keyboard."
            )
        return next(
            (
                rel
                for rel in docs
                if PurePosixPath(rel).name.casefold() == "system.json"
            ),
            None,
        )


# Skip known nonprinting text styles only. A variable, icon, literal backslash
# or name placeholder can itself supply visible text or a separator.
_STYLES = re.compile(r"(?:\\(?:[cC]\[\d+\]|[{}]))*")
_SPACED = {"en", "de", "fr", "es", "it", "pt", "nl", "ru", "ar"}


def _battle_spacing(doc, changes, target):
    """Compose the visible boundary at publication without rewriting the draft."""
    if (
        not doc.name_prefixed_messages
        or not target
        or text.language(target) not in _SPACED
    ):
        return changes
    result = changes.copy()
    for unit in doc.name_prefixed_messages:
        value = changes.get(unit.key)
        if not isinstance(value, str) or value == unit.text:
            continue
        start = _STYLES.match(value).end()
        first = value[start : start + 1]
        if first.isalpha() and unicodedata.name(first, "").startswith(
            ("LATIN ", "CYRILLIC ", "ARABIC ")
        ):
            result[unit.key] = " " + value
    return result


def render(doc, changes, *, keyboard=False, target=None):
    """Keep every byte outside selected text tokens and the scoped locale edit."""
    changed = any(changes.get(u.key, u.text) != u.text for u in doc.units)
    if not changed and not keyboard:
        return None
    data = doc.render(_battle_spacing(doc, changes, target))
    if keyboard:
        from .modern import _Json

        # Both stock engines choose their name input table from the locale.
        # Never modify the engine scripts or the user's original System.json.
        source = data.decode("utf-8")
        index = _Json(source, len(source) - len(source.lstrip("\ufeff \r\n\t")))
        locale = index.root.get("locale")
        if isinstance(locale, str) and locale.lower().startswith(("ja", "ru")):
            start, end = index.spans[("locale",)]
            region = "en-US" if "-" in locale else "en_US"
            data = (source[:start] + json.dumps(region) + source[end:]).encode()
        elif not changed:
            return None
    return data


def expected(doc, changes, *, target=None):
    changes = _battle_spacing(doc, changes, target)
    if any(u.kind == "speaker" for u in doc.units):
        return nameboxes.expected(doc, changes)
    return changes
