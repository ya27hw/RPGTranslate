"""Offline end-to-end structural benchmark. Substitutes a short label for each line."""

from pathlib import Path
from unittest.mock import patch
import hashlib
import time
import json
import sys
import os
from tempfile import TemporaryDirectory
from rpgtranslate import games, jobs, provider, text


def fake(self, messages, account):
    rows = json.loads(messages[1]["content"])["lines"]
    reply = json.dumps(
        [
            {
                "id": r["id"],
                "text": (
                    "N" + hashlib.sha256(r["text"].encode()).hexdigest()[:7]
                    if r["kind"] == "name"
                    else "Test"
                )
                + "".join(text.MARK.findall(r["text"])),
            }
            for r in rows
        ]
    )
    account(None, messages, reply)
    return reply


def run(root, out):
    before = games.manifest(root)
    t = time.monotonic()
    provider.configure(
        "offline",
        dict(
            model="mock",
            batch=50,
            context=65536,
            max_tokens=8192,
            concurrency=2,
            retries=0,
        ),
    )
    jid = jobs.create(
        root,
        out,
        "offline",
        target="en",
        source="ja",
        encoding=None,
        style="test",
        fresh=True,
    )
    with (
        patch.object(provider.Profile, "complete", fake),
        patch.object(provider.Profile, "check_model", lambda p: p.resolve()),
    ):
        result = jobs.Job(jid).run(True)
    state = jobs.get(jid)
    assert before == games.manifest(root)
    if result["status"] == "complete":
        jobs.validate(jid)
    print(
        json.dumps(
            dict(
                engine=state.get("engine"),
                seconds=round(time.monotonic() - t, 2),
                units=state.get("units"),
                status=result["status"],
                original_intact=True,
                reason=state.get("error"),
                errors=state.get("errors", [])[:3],
            )
        ),
        flush=True,
    )
    return result["status"] == "complete"


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as d:
        os.environ["RPGTRANSLATE_HOME"] = d
        success = [run(Path(path), out / Path(path).name) for path in sys.argv[2:]]
        sys.exit(0 if all(success) else 1)
