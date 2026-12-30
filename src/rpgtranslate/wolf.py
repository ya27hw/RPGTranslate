"""Adapter for accessible WOLF files. See WOLF-LICENSE.txt for codec attribution."""

from pathlib import Path
from collections import Counter
from tempfile import TemporaryDirectory
from copy import deepcopy
from .base import Document, Unit
from . import wolf_binary as w


def parse(path, engine, encoding=None, *, project=None):
    skipped = Counter()
    scenes = {}

    def extract(commands, prefix):
        segment = 0
        for i, cmd in enumerate(commands):
            if cmd.cid != w.CID_MESSAGE:
                segment = i + 1
            else:
                for slot in w.command_text_slots(cmd):
                    scenes[f"{prefix}/{i}/string_args/{slot}"] = f"{prefix}/{segment}"
            slots = w.command_text_slots(cmd)
            if any(s.strip() and i not in slots for i, s in enumerate(cmd.string_args)):
                skipped[cmd.cid] += 1
        return w.iter_command_texts(commands, prefix)

    entries = []
    project = project or path.with_suffix(".project")
    if path.suffix.lower() == ".mps":
        data = w.WolfMap.read(path)
        for i, event in enumerate(data.events):
            for j, page in enumerate(event.pages):
                entries.extend(extract(page.commands, f"events/{i}/pages/{j}/commands"))
    elif path.name.lower() == "commonevent.dat":
        data = w.WolfCommonEvents.read(path)
        for i, event in enumerate(data.events):
            entries.extend(extract(event.commands, f"events/{i}/commands"))
    else:
        data = w.WolfDatabase.read(project, path)
        for i, schema in enumerate(data.types):
            for j, row in enumerate(schema.data):
                for f in w.translatable_fields(schema):
                    k = f.value_index()
                    if 0 <= k < len(row.string_values):
                        entries.append(
                            (
                                f"types/{i}/data/{j}/string_values/{k}",
                                row.string_values[k],
                            )
                        )
    codec = "utf-8" if data.is_utf8 else "cp932"
    units = [
        Unit(
            k,
            v,
            "term" if k.startswith("types/") else "dialogue",
            k.rsplit("/commands", 1)[0],
            encoding=codec,
            scene=scenes.get(k, ""),
        )
        for k, v in entries
        if v.strip()
    ]

    def render(changes):
        obj = deepcopy(data)
        for unit in units:
            if unit.key in changes:
                changes[unit.key].encode(codec)
                w.locator_set(obj, unit.key, changes[unit.key])
        with TemporaryDirectory() as temp:
            out = Path(temp) / "result"
            if isinstance(obj, w.WolfDatabase):
                meta = Path(temp) / "schema"
                obj.write(meta, out)
                if meta.read_bytes() != project.read_bytes():
                    raise ValueError("WOLF schema changed")
            else:
                obj.write(out)
            return out.read_bytes()

    if render({}) != path.read_bytes():
        raise ValueError("Non-canonical WOLF layout cannot safely round trip")
    return Document(
        units,
        render,
        [
            f"WOLF command {cid} has unhandled strings ({count} occurrences)"
            for cid, count in sorted(skipped.items())
        ],
    )
