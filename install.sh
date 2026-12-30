#!/bin/sh
# Install or update from a local wheel. The active link changes only after a smoke test.
set -eu
umask 077
wheel=${1:?usage: install.sh /path/to/rpgtranslate.whl [--hermes]}
case "$wheel" in /*) ;; *) wheel="$PWD/$wheel";; esac
test -f "$wheel"
base="$HOME/.local/opt/rpgtranslate"
link="$HOME/.local/bin/rpgtranslate"
mkdir -p "$base" "$HOME/.local/bin"
if [ -e "$link" ] || [ -L "$link" ]; then
  case "$(readlink "$link" || echo unmanaged)" in "$base"/*) ;; *) echo "Existing unmanaged CLI at $link" >&2; exit 2;; esac
fi
envdir=$(mktemp -d "$base/release.XXXXXXXX")
if command -v uv >/dev/null 2>&1; then
  uv venv --python ">=3.11" "$envdir"
  uv pip install --python "$envdir/bin/python" "$wheel"
else
  python3 -I -m venv "$envdir"
  "$envdir/bin/python" -I -m pip install --disable-pip-version-check "$wheel"
fi
"$envdir/bin/rpgtranslate" --version
"$envdir/bin/python" -I - "$link" "${2:-}" <<'PY'
import os,sys,tempfile
from pathlib import Path
import rpgtranslate
pkg=Path(rpgtranslate.__file__).parent
assert (pkg/'lcf'/'codec.cjs').is_file()
link=Path(sys.argv[1])
if sys.argv[2]=="--hermes":
    folder=Path(os.environ.get("HERMES_HOME",Path.home()/".hermes"))/"skills"/"rpgtranslate"
    folder.mkdir(parents=True,exist_ok=True)
    dest=folder/"SKILL.md"
    if dest.is_symlink() or (dest.exists() and not (folder/".rpgtranslate-installed").exists()):
        sys.exit("Existing unmanaged skill, refusing to overwrite")
    with tempfile.NamedTemporaryFile(dir=folder,delete=False) as f:
        f.write((pkg/"hermes"/"SKILL.md").read_bytes())
    os.replace(f.name,dest)
    (folder/".rpgtranslate-installed").touch()
with tempfile.TemporaryDirectory(dir=link.parent) as d:
    staged=Path(d)/"cli"
    staged.symlink_to(Path(sys.executable).parent/"rpgtranslate")
    os.replace(staged,link)
print(link)
PY
