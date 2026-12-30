#!/bin/sh
# Linux per-user installation. Existing CLI environments are left in place.
set -eu
umask 077
cd "$(dirname "$0")"
base="$HOME/.local/opt/rpgtranslate-desktop"
link="$HOME/.local/bin/rpgtranslate-gui"
entry="$HOME/.local/share/applications/rpgtranslate.desktop"
mkdir -p "$base" "$(dirname "$link")" "$(dirname "$entry")"
if [ -e "$link" ] || [ -L "$link" ]; then
    case "$(readlink "$link" || true)" in
        "$base"/release.*/bin/rpgtranslate-gui) ;;
        *) echo "Existing command is unmanaged. Keeping it." >&2; exit 2 ;;
    esac
fi
if [ -L "$entry" ] || { [ -e "$entry" ] && ! grep -qx 'X-RPGTranslate-Managed=true' "$entry"; }; then
    echo "Existing menu entry is unmanaged. Keeping it." >&2
    exit 2
fi
envdir=$(mktemp -d "$base/release.XXXXXXXX")
if command -v uv >/dev/null 2>&1; then
    uv venv --python '>=3.11' "$envdir"
    uv pip install --python "$envdir/bin/python" '.[desktop]'
else
    python3 -I -m venv "$envdir"
    "$envdir/bin/python" -I -m pip install --disable-pip-version-check '.[desktop]'
fi
QT_QPA_PLATFORM=offscreen "$envdir/bin/python" -I - "$link" "$entry" <<'PY'
from pathlib import Path
import os, sys, tempfile
from rpgtranslate.gui import window
from rpgtranslate.gui.background import install_autostart

app = window.application()
view = window.Window()
view.show()
app.processEvents()
assert not view.grab().isNull()
view.close()
icon = Path(window.__file__).with_name("logo.svg")
link, entry = map(Path, sys.argv[1:])
exe = Path(sys.executable).with_name("rpgtranslate-gui")
assert icon.is_file() and os.access(exe, os.X_OK)
if any(c in str(link) for c in '\\"$\x60%\r\n'):
    raise SystemExit("Unsupported home path for desktop launcher")
install_autostart(link)
with tempfile.TemporaryDirectory(dir=link.parent) as temp:
    staged = Path(temp) / "gui"
    staged.symlink_to(exe)
    os.replace(staged, link)
with tempfile.TemporaryDirectory(dir=entry.parent) as temp:
    staged = Path(temp) / entry.name
    staged.write_text(f"""[Desktop Entry]
Type=Application
Name=RPGTranslate
Comment=Review translations and export a checked copy
Exec="{link}"
Icon={icon}
Terminal=false
Categories=Utility;Translation;
X-RPGTranslate-Managed=true
""", encoding="utf-8")
    os.replace(staged, entry)
print("Installed. Open RPGTranslate from the applications menu or run", link)
PY
