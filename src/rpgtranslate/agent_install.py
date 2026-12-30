"""Install only the two bundled agent skills in a user-selected skills directory."""

from contextlib import ExitStack
from hashlib import sha256
from importlib.resources import files
import json
from pathlib import Path
import stat
from tempfile import TemporaryDirectory

from .provider import Fault


_SKILLS = ("rpgtranslate", "rpgtranslate-review")
_FILES = ("SKILL.md", "agents/openai.yaml")
_RECEIPT = ".rpgtranslate.json"


def _bundle(name):
    folder = files("rpgtranslate").joinpath("agent_skills", name)
    try:
        result = {rel: folder.joinpath(*rel.split("/")).read_bytes() for rel in _FILES}
    except OSError:
        raise Fault(
            f"Missing packaged files for {name}. Reinstall RPGTranslate."
        ) from None
    if not all(data.strip() for data in result.values()):
        raise Fault(f"Empty packaged files for {name}. Reinstall RPGTranslate.")
    return result


def _receipt(name, data):
    hashes = {rel: sha256(data[rel]).hexdigest() for rel in _FILES}
    return json.dumps(
        dict(version=1, skill=name, files=hashes), sort_keys=True
    ).encode()


def _check(path, *, directory=False):
    """Never follow a redirected directory or read a special file as a receipt."""
    try:
        item = path.lstat()
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(item.st_mode) or (
        getattr(item, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise Fault("Choose a skills location without symbolic links or junctions.")
    if directory:
        if not stat.S_ISDIR(item.st_mode):
            raise Fault("An existing file blocks the skills directory.")
    elif not stat.S_ISREG(item.st_mode) or item.st_size > 1024 * 1024:
        raise Fault("Unexpected file in an existing skill. No replacement allowed.")
    return True


def _current(folder):
    if not _check(folder, directory=True):
        return None
    # A receipt alone cannot authorize replacing locally customized content.
    if (
        {p.name for p in folder.iterdir()} == {"agents", "SKILL.md", _RECEIPT}
        and _check(folder / "agents", directory=True)
        and {p.name for p in (folder / "agents").iterdir()} == {"openai.yaml"}
        and all(_check(folder / rel) for rel in (*_FILES, _RECEIPT))
    ):
        data = {rel: (folder / rel).read_bytes() for rel in _FILES}
        if (folder / _RECEIPT).read_bytes() == _receipt(folder.name, data):
            return data
    raise Fault(
        f"Keeping unmanaged or modified skill {folder.name}. Choose another directory."
    )


def _publish(root, changes):
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Stage complete directories on the same filesystem. If the second move
    # fails, return the first skill to its original state too.
    with TemporaryDirectory(dir=root, prefix=".rpgtranslate-") as tmp:
        stage = Path(tmp)
        for name, (_, data) in changes.items():
            fresh = stage / name
            (fresh / "agents").mkdir(parents=True)
            for rel, content in data.items():
                (fresh / rel).write_bytes(content)
            (fresh / _RECEIPT).write_bytes(_receipt(name, data))
        with ExitStack() as rollback:
            for name, (previous, _) in changes.items():
                target = root / name
                if _current(target) != previous:
                    raise Fault(f"Skill {name} changed during installation. Try again.")
                if previous is not None:
                    backup = stage / ("old-" + name)
                    target.rename(backup)
                    rollback.callback(backup.rename, target)
                (stage / name).rename(target)
                rollback.callback(target.rename, stage / name)
            rollback.pop_all()


def install(destination: Path, *, replace=False, dry_run=False):
    """Preview, install or upgrade unmodified copies of the bundled skills."""
    root = Path(destination).expanduser().absolute()
    for path in (*reversed(root.parents), root):
        _check(path, directory=True)
    root = root.resolve()
    if root.parent == root:
        raise Fault("Choose a skills directory below the filesystem root.")

    changes = {}
    installed, updated, unchanged = [], [], []
    for name in _SKILLS:
        data = _bundle(name)
        previous = _current(root / name)
        if previous == data:
            unchanged.append(name)
            continue
        if previous is not None and not replace:
            raise Fault(f"Use --replace to update the managed skill {name}.")
        changes[name] = (previous, data)
        (installed if previous is None else updated).append(name)

    result = dict(destination=str(root), dry_run=dry_run, unchanged=unchanged)
    if dry_run:
        return dict(result, would_install=installed, would_update=updated)
    if changes:
        _publish(root, changes)
    return dict(result, installed=installed, updated=updated)
