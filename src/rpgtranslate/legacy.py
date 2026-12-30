"""Lossless RPG Maker 2000/2003 LCF adapter. No game scripts or plugins run."""

import atexit
import base64
import codecs
import json
import os
import re
import shutil
import subprocess
import threading
from functools import lru_cache
from pathlib import Path

from .base import Document, Unit

_LIMIT = 32 * 1024 * 1024
_WIRE_LIMIT = 64 * 1024 * 1024
_TIMEOUT = 30
_HEADERS = {
    "ldb": b"\x0bLcfDataBase",
    "lmu": b"\x0aLcfMapUnit",
    "lmt": b"\x0aLcfMapTree",
}
_ENGINES = {"2000": "2k", "2003": "2k3"}
_BRIDGE = Path(__file__).resolve().parent / "lcf" / "codec.cjs"
_LOCK = threading.Lock()
_worker: subprocess.Popen | None = None


def _stop():
    global _worker
    if _worker is not None:
        _worker.kill()
        _worker.wait(timeout=5)
        _worker.stdin.close()
        _worker.stdout.close()
        _worker = None


atexit.register(_stop)


def _request(payload):
    """Amortize Node startup across maps. Only immutable bytes and text cross the pipe."""
    global _worker
    packet = (
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode() + b"\n"
    )
    if len(packet) > _WIRE_LIMIT:
        raise ValueError("LCF request too large")
    with _LOCK:
        if _worker is None or _worker.poll() is not None:
            _stop()
            node = shutil.which("node")
            if not node or not _BRIDGE.is_file():
                raise ValueError("LCF requires Node.js 18+ and the bundled codec.cjs")
            # No inherited NODE_OPTIONS, NODE_PATH, credentials or game working directory.
            _worker = subprocess.Popen(
                [str(Path(node).resolve()), "--max-old-space-size=384", str(_BRIDGE)],
                cwd=_BRIDGE.parent,
                env={
                    k: os.environ[k]
                    for k in ("SystemRoot", "WINDIR")
                    if k in os.environ
                },
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
        timer = threading.Timer(_TIMEOUT, _worker.kill)
        timer.daemon = True
        timer.start()
        try:
            _worker.stdin.write(packet)
            _worker.stdin.flush()
            result = _worker.stdout.readline(_WIRE_LIMIT + 1)
            if not result.endswith(b"\n"):
                raise ValueError("Invalid LCF response")
            reply = json.loads(result)
        except (OSError, ValueError) as exc:
            _stop()
            raise ValueError(
                "LCF codec failed or exceeded its time, size or memory limit"
            ) from exc
        except BaseException:
            # Do not let a cancelled request's reply reach the next document.
            _stop()
            raise
        finally:
            timer.cancel()
            timer.join()
    if "error" in reply:
        raise ValueError("LCF: " + reply["error"])
    return reply


def _read(path: Path, fmt: str) -> bytes:
    if fmt not in _HEADERS or path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular LDB, LMT or LMU file")
    with path.open("rb") as stream:
        data = stream.read(_LIMIT + 1)
    if (
        len(data) > _LIMIT
        or not data.startswith(_HEADERS[fmt])
        or len(data) == len(_HEADERS[fmt])
    ):
        raise ValueError("Invalid or oversized LCF file")
    return data


def detect(path: Path) -> str:
    """Check top-level 2003-only chunks. The database version field alone is ambiguous."""
    data = _read(path, "ldb")
    pos = len(_HEADERS["ldb"])

    def integer():
        nonlocal pos
        value = 0
        for _ in range(5):
            if pos >= len(data):
                break
            byte = data[pos]
            pos += 1
            value = (value << 7) | (byte & 127)
            if byte < 128 and value <= 0xFFFFFFFF:
                return value
        raise ValueError("Invalid LDB chunk header")

    version = "2000"
    for _ in range(65536):
        chunk, size = integer(), integer()
        pos += size
        if not chunk or pos > len(data):
            raise ValueError("Invalid LDB chunk length")
        if 0x1B <= chunk <= 0x20:
            version = "2003"
        if pos == len(data):
            return version
    raise ValueError("LCF chunk count exceeded")


@lru_cache(maxsize=16)
def _ini_path(directory: Path, _mtime_ns: int) -> Path | None:
    # A directory scan per map would be quadratic on large games.
    return next(
        (p for p in directory.iterdir() if p.name.casefold() == "rpg_rt.ini"), None
    )


def _ini_hint(directory: Path) -> str | None:
    path = _ini_path(directory.resolve(), directory.stat().st_mtime_ns)
    if path is None:
        return None
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
        raise ValueError("Invalid RPG_RT.ini")
    section = b""
    for line in path.read_bytes().removeprefix(codecs.BOM_UTF8).splitlines():
        line = line.strip().lower()
        if line.startswith(b"["):
            section = line
        elif section == b"[easyrpg]":
            key, _, value = line.partition(b"=")
            if key.strip() == b"encoding" and value.strip():
                return value.strip().decode("ascii")
    return None


def _encoding(hint, rows):
    if hint:
        # Python 3.11 does not register the Windows-31J alias for CP932.
        if re.fullmatch(r"windows[-_ ]?31j", hint, re.IGNORECASE | re.ASCII):
            return "cp932"
        if hint.isdecimal():
            hint = "cp" + hint
        try:
            name = codecs.lookup(hint).name
        except LookupError as exc:
            raise ValueError("Unknown LCF encoding") from exc
        if name == "shift_jis":
            return "cp932"
        if not re.fullmatch(
            r"cp(?:874|932|949|950|125[0-8])|utf-8|gbk|gb18030|big5|iso8859-1|ascii",
            name,
        ):
            raise ValueError("Unsupported LCF code page")
        return name
    # Separate strings so incomplete multi-byte sequences cannot join across fields.
    sample = b"\n".join(text for _, _, text in rows if not text.isascii())
    if sample:
        try:
            sample.decode("utf-8")
            return "utf-8"
        except UnicodeDecodeError:
            pass
        try:
            decoded = sample.decode("cp932")
            if re.search(r"[\u3000-\u30ff\u3400-\u9fff]|[ｦ-ﾟ]{4,}", decoded):
                return "cp932"
        except UnicodeDecodeError:
            pass
    return "cp1252"


def parse(path: Path, engine: str, encoding: str | None = None) -> Document:
    """Extract editable database, event and map strings. Never write to the source."""
    fmt = path.suffix.lower().lstrip(".")
    if engine not in _ENGINES:
        raise ValueError("Expected RPG Maker 2000 or 2003")
    raw = _read(path, fmt)
    request = {
        "format": fmt,
        "engine": _ENGINES[engine],
        "bytes": base64.b64encode(raw).decode("ascii"),
    }
    reply = _request(request)
    warnings = reply["warnings"]
    rows = [(k, kind, s.encode("latin1")) for k, kind, s in reply["rows"]]
    hint = encoding or _ini_hint(path.parent)
    codec = _encoding(hint, rows)
    if not hint and fmt == "ldb":
        warnings.append(
            "LCF code pages inferred per file. Set the encoding for ambiguous games."
        )
    units = []
    by_key = {}
    last = None
    scene = ""
    for key, kind, data in rows:
        prefix, sep, index = key.rpartition("/commands/")
        if kind == "dialogue" and sep and index.isdecimal():
            if last != (prefix, int(index) - 1):
                scene = key
            last = (prefix, int(index))
        else:
            scene, last = "", None
        try:
            text = data.decode(codec)
        except UnicodeDecodeError as exc:
            raise ValueError(
                f"Invalid {codec} at {key}. Specify the game's encoding."
            ) from exc
        if not text.strip():
            continue
        unit = Unit(
            key,
            text,
            kind,
            context=key,
            scene=scene,
            encoding=codec,
            limit={"dialogue": 48, "choice": 32}.get(kind, 0),
        )
        by_key[key] = unit
        units.append(unit)

    def render(replacements: dict[str, str]) -> bytes:
        edits = {}
        total = 0
        for key, text in replacements.items():
            if key not in by_key:
                raise ValueError("Unknown LCF text address")
            if by_key[key].text == text:
                continue
            if (
                not isinstance(text, str)
                or not text.strip()
                or len(text) > 65536
                or re.search(r"[\x00-\x1f\x7f]", text)
            ):
                raise ValueError(f"Expected one nonempty LCF line at {key}")
            data = text.encode(codec)
            if data.decode(codec) != text:
                raise ValueError(f"Lossy {codec} replacement at {key}")
            total += len(data)
            if total > _LIMIT or len(data) > 65536:
                raise ValueError("LCF text limit exceeded")
            edits[key] = data.decode("latin1")
        if not edits:
            return raw
        return base64.b64decode(
            _request({**request, "edits": edits})["bytes"], validate=True
        )

    return Document(units, render, warnings)
