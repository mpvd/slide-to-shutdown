#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 mpvd
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Pins or unpins the launcher in the KDE Plasma task bar through the Plasma scripting interface,
# without restarting the panel. The panel configuration is backed up first.
#
# Usage: scripts/plasma-panel.sh pin|unpin
set -euo pipefail

action="${1:-}"
case "$action" in
  pin) pin=true ;;
  unpin) pin=false ;;
  *) echo "Usage: $0 pin|unpin" >&2; exit 2 ;;
esac

if ! command -v qdbus6 >/dev/null || ! qdbus6 org.kde.plasmashell /PlasmaShell >/dev/null 2>&1; then
  echo "Plasma shell not reachable: task bar left unchanged (you can ${action} the icon by hand)."
  exit 0
fi

panel_config="${XDG_CONFIG_HOME:-$HOME/.config}/plasma-org.kde.plasma.desktop-appletsrc"
backup_dir="${XDG_STATE_HOME:-$HOME/.local/state}/slide-to-shutdown"
if [ -f "$panel_config" ]; then
  mkdir -p "$backup_dir"
  cp -p "$panel_config" "$backup_dir/panel-before-$action-$(date +%Y%m%d-%H%M%S)"
  echo "Panel configuration backed up to $backup_dir"
fi

read -r -d '' script <<'EOF' || true
var entry = "applications:slide-to-shutdown.desktop";
var report = [];
var all = panels();
for (var i = 0; i < all.length; i++) {
  if (pin && all[i].screen < 0) continue;            // panel without a connected screen
  var widgets = all[i].widgets();
  for (var j = 0; j < widgets.length; j++) {
    var w = widgets[j];
    if (w.type != "org.kde.plasma.icontasks" && w.type != "org.kde.plasma.taskmanager") continue;
    w.currentConfigGroup = ["General"];
    var list = String(w.readConfig("launchers", "")).split(",").filter(function (x) { return x.length > 0; });
    var present = list.indexOf(entry) >= 0;
    if (pin) {
      if (list.length == 0) { report.push("Panel " + all[i].id + ": launcher list is empty, left unchanged - please pin by hand"); continue; }
      if (present) { report.push("Panel " + all[i].id + ": already pinned"); continue; }
      list.push(entry);
    } else {
      if (!present) continue;
      list = list.filter(function (x) { return x != entry; });
    }
    // Write a real list, NOT a comma separated string: the file looks the same either way, but the running
    // panel reads a string as one single entry, and all pinned applications disappear.
    w.writeConfig("launchers", list);
    w.reloadConfig();
    report.push("Panel " + all[i].id + (pin ? ": pinned" : ": unpinned"));
  }
}
print(report.join("\n"));
EOF

qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "var pin = $pin;
$script"
