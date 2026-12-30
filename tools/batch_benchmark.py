"""Measure requests and local overhead on a generated MV game, with no network."""

import argparse
import json
import os
import tempfile
import time
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from rpgtranslate import games, jobs, provider


def benchmark(size, concurrency):
    batches = Counter()

    def respond(profile, messages, account):
        lines = json.loads(messages[1]["content"])["lines"]
        batches[len(lines)] += 1
        reply = json.dumps([dict(id=r["id"], text="Hello there") for r in lines])
        account(None, messages, reply)
        return reply

    with (
        tempfile.TemporaryDirectory() as root,
        patch.dict(os.environ, RPGTRANSLATE_HOME=str(Path(root) / "store")),
    ):
        game = Path(root) / "sample"
        data = game / "data"
        data.mkdir(parents=True)
        (data / "System.json").write_text("{}")
        commands = [
            dict(code=401, parameters=[f"旅人さん、港までの道をご存じですか？ {i}"])
            for i in range(size)
        ]
        (data / "Map001.json").write_text(
            json.dumps(dict(events=[None, dict(pages=[dict(list=commands)])]))
        )
        before = games.manifest(game)
        provider.configure(
            "benchmark",
            dict(
                model="mock",
                batch=12,
                max_tokens=384,
                retries=1,
                context=16384,
                concurrency=concurrency,
            ),
        )
        jid = jobs.create(
            game,
            None,
            "benchmark",
            source="ja",
            target="en",
            style="natural",
            encoding=None,
            fresh=True,
        )
        with (
            patch.object(provider.Profile, "check_model", lambda p: p.resolve()),
            patch.object(provider.Profile, "complete", respond),
        ):
            start = time.monotonic()
            result = jobs.Job(jid).run(True)
            elapsed = time.monotonic() - start
        assert result["status"] == "complete" and result["completed"] == size, result
        assert jobs.validate(jid)["validated"] and games.manifest(game) == before
        return dict(
            units=size,
            concurrency=concurrency,
            requests=result["requests"],
            batches=dict(batches),
            local_seconds=round(elapsed, 3),
            provider="mock",
            verified=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=5240)
    parser.add_argument("--concurrency", type=int, default=1)
    args = parser.parse_args()
    print(json.dumps(benchmark(args.size, args.concurrency)))
