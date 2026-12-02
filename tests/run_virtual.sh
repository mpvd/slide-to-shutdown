#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 mpvd
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Runs the interface test inside throw-away virtual KWin sessions: nothing appears on your screen, real
# input cannot disturb it, and each session has its own D-Bus, so nothing can shut down the computer.
#
# Usage: tests/run_virtual.sh [WIDTHxHEIGHT ...]     (default: 1920x1200 1920x1080 1366x768)
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
sizes=("$@")
[ "${#sizes[@]}" -gt 0 ] || sizes=(1920x1200 1920x1080 1366x768)

for tool in kwin_wayland dbus-run-session; do
  command -v "$tool" >/dev/null || { echo "Missing: $tool" >&2; exit 1; }
done

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

cat > "$work/session.sh" <<'EOF'
#!/usr/bin/env bash
/usr/bin/python3 "$STS_TEST" "$STS_SCENARIO" > "$STS_OUT/log" 2>&1
echo $? > "$STS_OUT/status"
EOF
chmod +x "$work/session.sh"

# run_session WIDTH HEIGHT SCREENS SCENARIO
run_session() {
  local out
  out="$(mktemp -d -p "$work")"
  mkdir -m700 "$out/run"
  mkdir "$out/config" "$out/data" "$out/cache" "$out/state"
  env -u WAYLAND_DISPLAY -u DISPLAY \
    XDG_RUNTIME_DIR="$out/run" XDG_CONFIG_HOME="$out/config" XDG_DATA_HOME="$out/data" \
    XDG_CACHE_HOME="$out/cache" XDG_STATE_HOME="$out/state" \
    STS_TEST="$here/gui_selftest.py" STS_SCENARIO="$4" STS_OUT="$out" \
    timeout 600 dbus-run-session -- kwin_wayland --virtual --width "$1" --height "$2" --output-count "$3" \
      --socket slide-to-shutdown-test --no-lockscreen --no-global-shortcuts --no-kactivities \
      --exit-with-session "$work/session.sh" > "$out/kwin.log" 2>&1 || true
  if [ ! -f "$out/status" ]; then
    echo "The virtual session did not finish. Last lines of its log:" >&2
    tail -n 20 "$out/kwin.log" >&2
    return 1
  fi
  cat "$out/log"
  return "$(cat "$out/status")"
}

status=0
for size in "${sizes[@]}"; do
  echo "=== $size ==="
  run_session "${size%x*}" "${size#*x}" 1 all || status=1
done
echo "=== two screens ==="
run_session 1280 800 2 second-screen || status=1
exit "$status"
