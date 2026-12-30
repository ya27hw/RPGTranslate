"""Local cast metadata and event-local dialogue windows."""

import hashlib
import json
import re
from pathlib import Path

from . import nameboxes, provider

FIELDS = ("name", "aliases", "gender", "pronouns", "relationships")


def cast_path(game):
    digest = hashlib.sha256(str(Path(game).resolve()).encode()).hexdigest()
    return provider.home() / f"cast-{digest}.json"


def validate(records):
    if not isinstance(records, list):
        raise ValueError("Expected character records.")
    seen = set()
    for row in records:
        if (
            not isinstance(row, dict)
            or set(row) != set(FIELDS)
            or not all(isinstance(v, str) and len(v) <= 512 for v in row.values())
        ):
            raise ValueError(
                "Each character field must be text of at most 512 characters."
            )
        if not row["name"].strip():
            raise ValueError("Enter a name for each character.")
        for alias in names(row):
            if alias in seen:
                raise ValueError("Names and aliases must be unique.")
            seen.add(alias)
    return records


def names(row):
    return {
        s.strip().casefold()
        for s in [row["name"], *row["aliases"].split(",")]
        if s.strip()
    }


def load(game):
    path = cast_path(game)
    return (
        validate(json.loads(path.read_text(encoding="utf8"))) if path.exists() else []
    )


def save(game, records):
    provider.atomic(
        cast_path(game), json.dumps(validate(records), ensure_ascii=False).encode()
    )


def speaker_label(unit):
    if unit.speaker:
        return unit.speaker[:120]
    label = nameboxes.speaker(unit)
    if label:
        return label[:120]
    match = re.match(r"^\s*(?:【([^【】\n]{1,32})】|([^「」\n]{1,24})「)", unit.text)
    return (match[1] or match[2]).strip() if match else ""


class Scenes:
    def __init__(self, docs, mapped, records):
        self.positions = {}
        self.cast = {alias: row for row in records for alias in names(row)}
        for path, doc in docs.items():
            groups = {}
            for u in doc.units:
                if u.kind != "dialogue" or not u.scene:
                    continue
                group = groups.setdefault(u.scene, [])
                k = mapped[path, u.key]
                self.positions[k] = (group, len(group))
                group.append((k, u))

    def window(self, k, depth, translation):
        if not depth or k not in self.positions:
            return [], []
        group, i = self.positions[k]

        def line(pair):
            other, u = pair
            result = {"source": u.text[:512], "speaker": speaker_label(u)}
            value = translation(other)
            if value:
                result["translation"] = value[:512]
            return result

        return (
            [line(x) for x in group[max(0, i - depth) : i]],
            [line(x) for x in group[i + 1 : i + 1 + min(4, depth)]],
        )

    def describe(self, speakers, items):
        if not self.cast:
            return
        for item in items:
            if item["kind"] != "dialogue":
                continue
            for line in [item, *item["before"], *item["after"]]:
                speaker = line["speaker"]
                card = self.cast.get(speaker.strip().casefold())
                if card:
                    speakers[speaker] = card
                if not speaker:
                    content = line.get("source", line.get("text", "")).casefold()
                    for alias, record in self.cast.items():
                        if content.startswith(
                            (
                                alias + "：",
                                alias + ":",
                                "【" + alias + "】",
                                alias + "「",
                            )
                        ):
                            line["speaker"] = record["name"]
                            speakers[record["name"]] = record
                            break

    def groups(self, keys):
        """Local identities used only for dependencies during this run."""
        return {id(self.positions[k][0]) for k in keys if k in self.positions}

    def scene_ids(self, keys):
        # Groups are lists owned by this index. Only send request-local numbers.
        numbers = {}
        return [
            numbers.setdefault(id(self.positions[k][0]), len(numbers))
            for k in keys
            if k in self.positions
        ]

    def chunks(self, pending, size, *, pack=False):
        buffered = []
        for group in self._groups(pending, size):
            if not pack or group[0] not in self.positions:
                if buffered:
                    yield buffered
                    buffered = []
                yield group
                continue
            if len(buffered) + len(group) > size:
                yield buffered
                buffered = []
            buffered.extend(group)
            if len(buffered) == size:
                yield buffered
                buffered = []
        if buffered:
            yield buffered

    def _groups(self, pending, size):
        chunk = []
        last = None
        for k in pending:
            scene = self.positions.get(k, (None,))[0]
            if chunk and (scene is not last or len(chunk) >= size):
                yield chunk
                chunk = []
            last = scene
            chunk.append(k)
        if chunk:
            yield chunk
