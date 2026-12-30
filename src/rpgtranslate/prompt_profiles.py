"""Local translation prompts, separate from provider credentials."""

import json

from . import provider


def validate(name, prompt):
    if not isinstance(name, str) or not isinstance(prompt, str):
        raise ValueError("Expected a profile name and prompt.")
    name, prompt = name.strip(), prompt.strip()
    if not name or not name.isprintable() or len(name) > 80:
        raise ValueError("Use a profile name of 1–80 printable characters.")
    if not prompt or len(prompt) > 4096 or "\0" in prompt:
        raise ValueError("Use a prompt of 1–4096 characters.")
    (name + prompt).encode()
    return name, prompt


def read_prompt(path):
    with path.open("rb") as stream:
        raw = stream.read(65537)
    if len(raw) > 65536:
        raise ValueError("Profile exceeds 64 KiB.")
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict) or set(data) != {"name", "prompt"}:
        raise ValueError("Expected a JSON object with name and prompt.")
    return validate(data["name"], data["prompt"])


def export_prompt(path, name, prompt):
    name, prompt = validate(name, prompt)
    data = json.dumps({"name": name, "prompt": prompt}, ensure_ascii=False, indent=2)
    provider.atomic(path, data.encode())


def _store():
    path = provider.home() / "prompt-profiles.json"
    if path.exists():
        return path, json.loads(path.read_text(encoding="utf-8"))
    return path, {"profiles": {"Default": "natural, faithful"}, "selected": {}}


def load(game):
    _, data = _store()
    selected = data["selected"]
    return data["profiles"], selected.get(game, selected.get("", "Default"))


def save(game, name, prompt):
    name, prompt = validate(name, prompt)
    path, data = _store()
    data["profiles"][name] = prompt
    data["selected"][game] = name
    provider.atomic(path, json.dumps(data, ensure_ascii=False).encode())


def selected_prompt(game):
    prompts, name = load(game)
    return prompts[name]
