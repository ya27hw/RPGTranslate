#!/bin/sh
# Linux only. Supply a trusted EasyRPG Player binary and an authorized TestGame tree.
set -eu
player=$(realpath "${1:?provide EasyRPG Player}")
game=$(realpath "${2:?provide a single extracted TestGame directory}")
test -x "$player" && test -f "$game/RPG_RT.ldb"
tmp=$(mktemp -d)
trap 'rm -f "$tmp/keys" "$tmp/log" && rmdir "$tmp"' EXIT
{
  printf 'H EasyRPG Player Recording\nV 2 0.8.1.1\n'
  for n in $(seq 30 30 900); do echo "F $n,DECISION"; done
} > "$tmp/keys"
result=0
timeout 10 bwrap --unshare-all --die-with-parent --clearenv \
  --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib /lib64 \
  --proc /proc --dev /dev --tmpfs /tmp --ro-bind "$tmp/keys" /keys \
  --ro-bind "$player" /player --ro-bind "$game" /game --chdir /game \
  --setenv SDL_VIDEODRIVER dummy --setenv SDL_AUDIODRIVER dummy --setenv HOME /tmp \
  /player --project-path /game --replay-input /keys --no-pause-focus-lost \
  --no-fps-limit --no-vsync --no-rtp --no-audio --no-log-color \
  --config-path /tmp --log-file /dev/stdout --debug > "$tmp/log" 2>&1 || result=$?
case "$result" in 0|124) ;; *) tail -20 "$tmp/log"; exit "$result";; esac
grep -E 'Loaded Map|Tree:|Invalid read|Image size out of bounds|Error:' "$tmp/log" | sort -u
echo "Player exit $result (124 means the harness stopped the session at its deadline)"
grep -q 'Loaded Map' "$tmp/log" && ! grep -q 'Error:' "$tmp/log" || exit 1
