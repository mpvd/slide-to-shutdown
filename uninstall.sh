#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 mpvd
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Removes Slide to Shutdown: task bar icon, program, launcher and icon.
# System packages and your configuration file stay.
set -euo pipefail

here="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
data_home="${XDG_DATA_HOME:-$HOME/.local/share}"
app_dir="$data_home/slide-to-shutdown"

"$here/scripts/plasma-panel.sh" unpin

rm -f "$HOME/.local/bin/slide-to-shutdown" \
  "$data_home/applications/slide-to-shutdown.desktop" \
  "$data_home/icons/hicolor/scalable/apps/slide-to-shutdown.svg"
rm -rf "${app_dir:?}/slide_to_shutdown"
rm -f "$app_dir/slide-to-shutdown"
if [ -d "$app_dir" ]; then rmdir --ignore-fail-on-non-empty "$app_dir"; fi
if command -v kbuildsycoca6 >/dev/null; then kbuildsycoca6 >/dev/null 2>&1 || true; fi

echo "Removed. Your configuration in ${XDG_CONFIG_HOME:-$HOME/.config}/slide-to-shutdown (if any) was kept."
