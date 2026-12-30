"""Select only standard entry points in the checked output folder."""
import os
import shutil
from pathlib import Path


def command(folder: Path):
    files = {
        path.name.casefold(): path for path in folder.iterdir()
        if not path.is_symlink() and path.is_file()
    }
    for name in ("game.x86_64", "game", "nw", "game.x86"):
        path = files.get(name)
        if path and os.access(path, os.X_OK):
            return [str(path)]
    exe = files.get("game.exe") or files.get("rpg_rt.exe")
    if not exe:
        raise OSError("No supported launcher found. Open the exported folder and choose the game manually.")
    wine = shutil.which("wine")
    if not wine:
        raise OSError("Install Wine to play Windows games, then try again.")
    return [wine, str(exe)]
