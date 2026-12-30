"""Generate a small, original calibration fixture with no runtime or assets."""

import json
import sys
from pathlib import Path


def sample(root):
    data = root / "data"
    data.mkdir(parents=True)

    def put(name, values):
        (data / (name + ".json")).write_text(
            json.dumps(values, ensure_ascii=False), encoding="utf-8"
        )

    def cmd(n, *args):
        return dict(code=n, indent=0, parameters=args)

    put(
        "System",
        dict(advanced={}, gameTitle="星の港", terms=dict(commands=["戦う", "逃げる"])),
    )
    put("Actors", [None, dict(id=1, name="ミナ", profile="海が好きな船長。")])
    put(
        "Items",
        [None, dict(id=1, name="薬草", description="体力を少し回復する。", price=50)],
    )
    put(
        "Map001",
        dict(
            displayName="北の港",
            events=[
                None,
                dict(
                    id=1,
                    pages=[
                        dict(
                            list=[
                                cmd(101, "", 0, 0, 2, "ミナ"),
                                cmd(401, "おはよう、\\N[1]！"),
                                cmd(401, "薬草は持っている？"),
                                cmd(102, ["はい", "いいえ"], 0, 0, 2, 0),
                                cmd(402, 0, "はい"),
                                cmd(402, 1, "いいえ"),
                                cmd(404),
                                cmd(0),
                            ]
                        )
                    ],
                ),
            ],
        ),
    )


if __name__ == "__main__":
    sample(Path(sys.argv[1]))
