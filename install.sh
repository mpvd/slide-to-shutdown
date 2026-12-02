#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 mpvd
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Installs Slide to Shutdown for the current user (no root needed). Running it again updates the installation.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: ./install.sh [--pin]
  --pin    also pin the icon to the KDE Plasma task bar
EOF
}

pin=0
for argument in "$@"; do
  case "$argument" in
    --pin) pin=1 ;;
    -h | --help) usage; exit 0 ;;
    *) echo "Unknown option: $argument" >&2; usage >&2; exit 2 ;;
  esac
done

here="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
data_home="${XDG_DATA_HOME:-$HOME/.local/share}"
app_dir="$data_home/slide-to-shutdown"
program="$HOME/.local/bin/slide-to-shutdown"
desktop_file="$data_home/applications/slide-to-shutdown.desktop"
icon="$data_home/icons/hicolor/scalable/apps/slide-to-shutdown.svg"
python=/usr/bin/python3   # the system Python: it has to match the system's Qt and QML modules

# --- requirements (checked by really loading them, so it works whatever the distribution calls the folders)
if ! "$python" -I -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
  echo "Missing: Python 3.10 or newer as $python" >&2
  exit 1
fi
if ! "$python" -I -c 'from PyQt6 import QtDBus, QtGui, QtQml, QtQuick' 2>/dev/null; then
  echo "Missing: PyQt6 with QtQml, QtQuick and QtDBus (Debian/Ubuntu: sudo apt install python3-pyqt6.qtquick)" >&2
  exit 1
fi
if ! QT_QPA_PLATFORM=offscreen "$python" -I - 2>/dev/null <<'EOF'; then
import sys
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQml import QQmlComponent, QQmlEngine

app = QGuiApplication(sys.argv[:1])
engine = QQmlEngine()
component = QQmlComponent(engine)
component.setData(b"import QtQuick\nimport QtQuick.Window\nimport QtQml\nimport org.kde.layershell\nItem {}\n", QUrl())
sys.exit(1 if component.isError() else 0)
EOF
  echo "Missing: QML modules QtQuick and org.kde.layershell" >&2
  echo "         (Debian/Ubuntu: sudo apt install qml6-module-qtquick qml6-module-org-kde-layershell)" >&2
  exit 1
fi

# --- files
mkdir -p "$app_dir" "$(dirname "$program")" "$(dirname "$desktop_file")"
rm -rf "${app_dir:?}/slide_to_shutdown"
cp -r "$here/slide_to_shutdown" "$app_dir/"
find "$app_dir/slide_to_shutdown" -name '__pycache__' -type d -prune -exec rm -rf {} +
install -m755 "$here/slide-to-shutdown" "$app_dir/slide-to-shutdown"
ln -sfn "$app_dir/slide-to-shutdown" "$program"
install -Dm644 "$here/data/slide-to-shutdown.svg" "$icon"
(cd "$app_dir" && PYTHONDONTWRITEBYTECODE=1 "$python" -m slide_to_shutdown.desktop "$program") > "$desktop_file.new"
mv "$desktop_file.new" "$desktop_file"

# --- let the desktop know
if command -v desktop-file-validate >/dev/null; then desktop-file-validate "$desktop_file" || true; fi
if command -v kbuildsycoca6 >/dev/null; then kbuildsycoca6 >/dev/null 2>&1 || true; fi
# Plasma reloads its icons, otherwise the task bar may show an old or empty one until the next start
if command -v dbus-send >/dev/null; then
  dbus-send --session --type=signal /KIconLoader org.kde.KIconLoader.iconChanged int32:0 2>/dev/null || true
fi

echo "Installed: $program"
echo "Try it without shutting down: $program --test"
if [ "$pin" = 1 ]; then
  "$here/scripts/plasma-panel.sh" pin
else
  echo "To pin it to the task bar, run ./install.sh --pin (or right-click it in the application menu)."
fi
