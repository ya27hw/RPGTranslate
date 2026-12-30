"""Generate one Japanese database or map name per engine. No runtimes or assets."""

import sys
from pathlib import Path
import json


def generate(root):
    # Independent byte fixtures also used in the adapter test suite.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
    import test_legacy as lcf
    import test_rgss as rgss
    from rpgtranslate import legacy

    for engine in ("mv", "mz", "xp", "vx", "vxace", "2000", "2003"):
        game = root / engine
        game.mkdir(parents=True)
        title = "海の村"
        if engine in ("mv", "mz"):
            data = game / "data"
            data.mkdir()
            obj = {"gameTitle": title}
            if engine == "mz":
                obj["advanced"] = {}
            (data / "System.json").write_text(json.dumps(obj), encoding="utf-8")
        elif engine in ("xp", "vx", "vxace"):
            data = game / "Data"
            data.mkdir()
            extension = dict(xp="rxdata", vx="rvdata", vxace="rvdata2")[engine]
            body = rgss.record("Actor", name=rgss.string("ミナ"))
            (data / ("Actors." + extension)).write_bytes(
                rgss.HEADER + rgss.array(b"0", body)
            )
        else:
            # Deliberately minimal empty DB triggers a noncanonical-data warning.
            tag = 11 if engine == "2000" else 27
            (game / "RPG_RT.ldb").write_bytes(b"\x0bLcfDataBase" + bytes([tag, 1, 0]))
            tree = game / "RPG_RT.lmt"
            tree.write_bytes(lcf.TREE)
            doc = legacy.parse(tree, engine, "cp932")
            tree.write_bytes(doc.render({doc.units[0].key: title}))


if __name__ == "__main__":
    generate(Path(sys.argv[1]))
