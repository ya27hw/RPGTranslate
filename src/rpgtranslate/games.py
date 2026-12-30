"""Inventory, bounded ZIP import, data-only dispatch and output verification."""

import hashlib
import os
import shutil
import stat
import tempfile
import zipfile
import re
from contextlib import contextmanager, ExitStack
from pathlib import Path
from importlib import import_module

MAX_FILES = 120000
MAX_BYTES = 32 * 1024**3
MAX_DATA = 64 * 1024**2
ADAPTERS = dict(
    mv="modern",
    mz="modern",
    xp="rgss",
    vx="rgss",
    vxace="rgss",
    wolf="wolf",
    **{"2000": "legacy", "2003": "legacy"},
)
RGSS = {".rxdata": "xp", ".rvdata": "vx", ".rvdata2": "vxace"}
PACKED = (
    ".rgssad",
    ".rgss2a",
    ".rgss3a",
    ".wolf",
    ".asar",
    ".nw",
    ".exe",
    ".7z",
    ".rar",
)


def children(path):
    result = {}
    if path.is_dir():
        for p in path.iterdir():
            key = p.name.casefold()
            if key in result:
                raise ValueError("Ambiguous case-insensitive paths")
            result[key] = p
    return result


def identify(root):
    files = children(root)
    data = files.get("data")
    if "rpg_rt.ldb" in files:
        from .legacy import detect

        if files["rpg_rt.ldb"].stat().st_size > MAX_DATA:
            raise ValueError("Oversized LDB")
        return detect(files["rpg_rt.ldb"])
    if data:
        content = children(data)
        if "system.json" in content:
            js = children(files.get("js", root / "js"))
            if "rmmz_core.js" in js or "game.rmmzproject" in files:
                return "mz"
            if "rpg_core.js" in js or "game.rpgproject" in files:
                return "mv"
            import json

            if content["system.json"].stat().st_size > MAX_DATA:
                raise ValueError("Oversized system data")
            system = json.loads(content["system.json"].read_text("utf-8-sig"))
            if not isinstance(system, dict):
                raise ValueError("Expected System.json object")
            return "mz" if "advanced" in system or "gameId" in system else "mv"
        for ext, engine in RGSS.items():
            if any(k + ext in content for k in ("actors", "system", "map001")):
                return engine
        if "basicdata" in content or "mapdata" in content:
            return "wolf"
    return None


def locate(root):
    matches = []
    layer = [root]
    for depth in range(4):
        nxt = []
        for p in layer:
            engine = identify(p)
            if engine:
                matches.append((p, engine))
            elif not matches:
                nxt.extend(x for x in p.iterdir() if x.is_dir() and not x.is_symlink())
        if matches:
            break
        layer = nxt
    if len(matches) != 1:
        packed = sorted(
            {x.suffix.lower() for x in root.rglob("*") if x.suffix.lower() in PACKED}
        )
        raise ValueError(
            "Multiple games, select a single directory"
            if matches
            else "No accessible supported game data. Supply an authorized unpacked copy. Packages: "
            + str(packed)
        )
    return matches[0]


def safe_name(name):
    parts = name.removesuffix("/").split("/")
    if any(
        p in ("", ".", "..")
        or ":" in p
        or "\\" in p
        or p.endswith((" ", "."))
        or re.search(r"[\x00-\x1f\x7f]", p)
        or re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?", p)
        for p in parts
    ):
        raise ValueError("Unsafe file name")
    return parts


def inventory(root, include_dirs=False):
    total = 0
    seen = set()

    def error(exc):
        raise exc

    for base, dirs, names in os.walk(root, onerror=error):
        for name in sorted(dirs + names):
            p = Path(base) / name
            rel = p.relative_to(root).as_posix()
            safe_name(rel)
            s = p.lstat()
            if not (stat.S_ISREG(s.st_mode) or stat.S_ISDIR(s.st_mode)):
                raise ValueError("Links and special files are not supported")
            if rel.casefold() in seen:
                raise ValueError("Duplicate file names")
            seen.add(rel.casefold())
            total += s.st_size
            if len(seen) > MAX_FILES or total > MAX_BYTES:
                raise ValueError("Game exceeds resource limits")
            if include_dirs or stat.S_ISREG(s.st_mode):
                yield rel, p


def digest(path):
    with path.open("rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()


def manifest(root, *, legacy=False):
    if legacy:
        return {rel: digest(p) for rel, p in inventory(root)}
    result = {}
    for rel, p in inventory(root, True):
        if p.is_dir():
            result[rel + "/"] = "directory"
        else:
            result[rel] = digest(p)
            if os.name == "posix":
                result[rel + "//mode"] = p.stat().st_mode & 0o111
    return result


def language_sample(docs):
    from itertools import islice
    from .text import visible

    units = (u for doc in docs.values() for u in doc.units if u.kind == "dialogue")
    sample = " ".join(visible(u.text[:180]) for u in islice(units, 500))[:12000]
    if len(sample.strip()) < 40:
        sample += " " + " ".join(
            visible(u.text[:180])
            for u in islice((u for d in docs.values() for u in d.units), 240)
        )
    return sample[:12000]


def unpack(src, root):
    with zipfile.ZipFile(src) as archive:
        total = 0
        seen = set()
        for z in archive.infolist():
            parts = safe_name(z.orig_filename)
            total += z.file_size
            key = "/".join(parts).casefold()
            if (
                key in seen
                or len(seen) >= MAX_FILES
                or total > MAX_BYTES
                or z.flag_bits & 1
                or stat.S_IFMT(z.external_attr >> 16)
                not in (0, stat.S_IFDIR, stat.S_IFREG)
                or z.file_size > max(1024**2, z.compress_size * 500)
            ):
                raise ValueError("Unsafe, encrypted, duplicate or excessive ZIP entry")
            seen.add(key)
            p = root.joinpath(*parts)
            if z.is_dir():
                p.mkdir(parents=True, exist_ok=True)
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(z) as data, p.open("xb") as out:
                shutil.copyfileobj(data, out, 1024**2)
                if out.tell() != z.file_size:
                    raise ValueError("Incorrect ZIP size")
            if z.external_attr >> 16 & 0o111:
                p.chmod(0o755)


@contextmanager
def source(path):
    with ExitStack() as stack:
        root = path
        if not path.is_dir():
            if path.suffix.lower() == ".rgss2a":
                raise ValueError(
                    "Open the folder containing the VX archive so the copy includes the other game files."
                )
            if path.suffix.lower() not in (".zip", ".nw") or not zipfile.is_zipfile(
                path
            ):
                raise ValueError(
                    "Expected game directory or plain ZIP/package.nw. Protected packages require authorized unpacked data."
                )
            root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
            unpack(path, root)
        archives = [
            p
            for rel, p in inventory(root)
            if rel.count("/") <= 3 and p.suffix.lower() == ".rgss2a"
        ]
        if archives:
            from . import vx_archive

            if len(archives) != 1:
                raise ValueError("Multiple VX archives, select a single game directory")
            archive = archives[0]
            if identify(archive.parent):
                raise ValueError("Ambiguous loose game data and VX archive")
            if Path(tempfile.gettempdir()).resolve().is_relative_to(root.resolve()):
                raise ValueError("Temporary storage must be outside the game folder")
            tmp = stack.enter_context(
                tempfile.TemporaryDirectory(prefix="rpgtranslate-vx-")
            )
            stage = Path(tmp) / "copy"
            # New directories stay writable even for read-only inputs. Omit
            # the archive only in this copy so VX sees the edited loose data.
            stage.mkdir(mode=0o700)
            for rel, original in inventory(root, include_dirs=True):
                if original == archive:
                    continue
                target = stage / rel
                if original.is_dir():
                    target.mkdir()
                else:
                    shutil.copy2(original, target, follow_symlinks=False)
            game = stage / archive.parent.relative_to(root)
            vx_archive.unpack(archive, game, stage)
            list(inventory(stage))
            if locate(stage) != (game, "vx"):
                raise ValueError("Multiple games, select a single directory")
            root = stage
        yield root


def scan(root, encoding=None, inspect=True, codecs=None):
    game, engine = locate(root)
    mode = (
        "development"
        if any(
            p.suffix.lower()
            in (".rpgproject", ".rmmzproject", ".rxproj", ".rvproj", ".rvproj2")
            for p in game.iterdir()
        )
        else "deployment or unmarked project"
    )
    info = dict(
        engine=engine, layout=game.relative_to(root).as_posix(), build=mode, warnings=[]
    )
    if not inspect:
        return info, {}
    parser = import_module("." + ADAPTERS[engine], __package__).parse
    docs = {}
    warnings = info["warnings"]
    legacy = engine in ("2000", "2003")
    files = sorted(
        inventory(game), key=lambda item: (item[0].lower() != "rpg_rt.ldb", item[0])
    )
    schemas = (
        {rel.casefold(): p for rel, p in files if p.suffix.lower() == ".project"}
        if engine == "wolf"
        else {}
    )
    if engine in ("mv", "mz"):
        from . import modern, nameboxes

        plugins = {}
        for rel, path in files:
            if rel.casefold() == "js/plugins.js":
                if path.stat().st_size > MAX_DATA:
                    raise ValueError("Oversized plugin configuration")
                plugins = modern.active_plugins(path)
                break
    db_codec = None
    for rel, p in files:
        f = rel.casefold()
        n = p.name.lower()
        ext = p.suffix.lower()
        if ext in PACKED[:-4] and n != "package.nw":
            warnings.append(f"Unprocessed archive {rel}")
        if engine in ("mv", "mz"):
            if f.startswith("js/plugins/") and ext == ".js":
                warnings.append(f"Plugin source excluded {rel}")
            take = (
                f.startswith("data/") and f.count("/") == 1 and ext == ".json"
            ) or f == "js/plugins.js"
        elif engine == "wolf":
            schema = (
                schemas.get(rel[:-4].casefold() + ".project") if ext == ".dat" else None
            )
            take = f.startswith("data/") and (
                ext == ".mps"
                or n == "commonevent.dat"
                or (
                    ext == ".dat" and n != "sysdatabasebasic.dat" and schema is not None
                )
            )
            if not take and ext == ".dat":
                warnings.append(f"Unmapped WOLF file {rel}")
        elif engine in ("2000", "2003"):
            take = "/" not in f and (n in ("rpg_rt.ldb", "rpg_rt.lmt") or ext == ".lmu")
        else:
            take = (
                f.startswith("data/") and f.count("/") == 1 and RGSS.get(ext) == engine
            )
        if not take:
            continue
        if p.stat().st_size > MAX_DATA:
            raise ValueError(f"Oversized data file {rel}")
        full = p.relative_to(root).as_posix()
        hint = (codecs or {}).get(full, encoding)
        if engine == "wolf" and schema is not None and n != "commonevent.dat":
            if schema.stat().st_size > MAX_DATA:
                raise ValueError("Oversized WOLF schema")
            doc = parser(p, engine, hint, project=schema)
        elif engine in ("mv", "mz"):
            doc = parser(p, engine, hint, plugins=plugins)
            if "yep_messagecore" in plugins:
                doc = nameboxes.expand(doc)
        else:
            doc = parser(p, engine, hint)
        if legacy and not hint and doc.units:
            if ext == ".ldb":
                db_codec = doc.units[0].encoding
            elif (
                db_codec
                and all(u.text.isascii() for u in doc.units)
                and db_codec != doc.units[0].encoding
            ):
                doc = parser(p, engine, db_codec)
        if len({u.key for u in doc.units}) != len(doc.units):
            raise ValueError(f"Duplicate locator in {full}")
        warnings.extend(f"{full} {w}" for w in doc.warnings)
        docs[full] = doc
    info.update(
        files=len(docs),
        units=sum(len(d.units) for d in docs.values()),
        encodings=sorted({u.encoding for d in docs.values() for u in d.units}),
    )
    if len(info["encodings"]) > 1:
        warnings.append(
            "Mixed code pages detected. Check the per-file encodings before deployment."
        )
    return info, docs
