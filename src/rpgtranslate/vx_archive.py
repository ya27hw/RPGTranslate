"""Bounded reader for standard RPG Maker VX RGSSAD v1 archives."""

import sys
from array import array

from . import games


def _read(stream, size):
    data = stream.read(size)
    if len(data) != size:
        raise ValueError("Truncated VX archive")
    return data


def _copy_member(stream, output, size, key):
    # Member data has a separate word stream. Reading it must not advance
    # the directory key used to decode the next entry.
    while size:
        length = min(size, 1024**2)
        words = array("I", _read(stream, length) + bytes(-length % 4))
        if sys.byteorder != "little":
            words.byteswap()
        for index, word in enumerate(words):
            words[index] = word ^ key
            key = (key * 7 + 3) & 0xFFFFFFFF
        if sys.byteorder != "little":
            words.byteswap()
        output.write(memoryview(words).cast("B")[:length])
        size -= length


def unpack(archive, destination, root):
    """Write only new Data and Graphics members inside the private stage."""
    paths = {}
    total = 0
    for rel, path in games.inventory(root, include_dirs=True):
        paths[rel.casefold()] = (rel, path.is_dir())
        total += path.stat().st_size

    with archive.open("rb") as stream:
        if _read(stream, 8) != b"RGSSAD\0\x01":
            raise ValueError("Expected standard RPG Maker VX RGSSAD v1 archive")
        key = 0xDEADCAFE
        while header := stream.read(4):
            length = int.from_bytes(header, "little") ^ key
            if len(header) != 4 or not 0 < length <= 4096:
                raise ValueError("Invalid VX archive name length")
            raw = bytearray(_read(stream, length))
            for i in range(length):
                key = (key * 7 + 3) & 0xFFFFFFFF
                raw[i] ^= key & 255
            key = (key * 7 + 3) & 0xFFFFFFFF
            size = int.from_bytes(_read(stream, 4), "little") ^ key
            key = (key * 7 + 3) & 0xFFFFFFFF

            name = raw.decode("utf-8").replace("\\", "/")
            parts = games.safe_name(name)
            if (
                not 2 <= len(parts) <= 32
                or parts[0].casefold() not in ("data", "graphics")
                or name.endswith("/")
                or any(
                    len(p.encode()) > 255 or any(c in p for c in '<>"|?*')
                    for p in parts
                )
            ):
                raise ValueError("Unsupported or unsafe VX archive path")
            total += size
            if total > games.MAX_BYTES or (
                name.casefold().endswith(".rvdata") and size > games.MAX_DATA
            ):
                raise ValueError("VX archive exceeds resource limits")

            path = destination
            for i, part in enumerate(parts):
                path /= part
                rel = path.relative_to(root).as_posix()
                folded = rel.casefold()
                directory = i < len(parts) - 1
                if folded in paths:
                    if directory and paths[folded] == (rel, True):
                        continue
                    raise ValueError("Duplicate or conflicting VX archive path")
                if len(paths) >= games.MAX_FILES:
                    raise ValueError("Too many VX archive entries")
                paths[folded] = (rel, directory)
                if directory:
                    path.mkdir()
            with path.open("xb") as output:
                _copy_member(stream, output, size, key)

    if games.identify(destination) != "vx":
        raise ValueError("VX archive has no recognizable Data/*.rvdata")
