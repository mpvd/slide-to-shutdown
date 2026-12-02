# SPDX-FileCopyrightText: 2026 mpvd
# SPDX-License-Identifier: GPL-3.0-or-later
"""Shutting down and desktop notifications."""

import shutil
import subprocess
import sys

from PyQt6.QtDBus import QDBus, QDBusConnection, QDBusMessage

from . import APP_NAME


def notify(title, text):
    """Small desktop notification (errors, test mode)."""
    if shutil.which("notify-send"):
        subprocess.Popen(["notify-send", "-a", APP_NAME, "-i", "system-shutdown", title, text])
    else:
        print(f"{title}: {text}", file=sys.stderr)


class PowerOff:
    def __init__(self, command=()):
        self.command = tuple(command)

    def run(self):
        """Shut the computer down. Returns an error message, or None if the request was accepted."""
        return self._run_command() if self.command else self._ask_plasma()

    def _run_command(self):
        try:
            result = subprocess.run(self.command, capture_output=True, text=True, timeout=30, check=False)
        except (OSError, subprocess.SubprocessError) as error:
            return str(error)
        if result.returncode != 0:
            return result.stderr.strip() or f"exit status {result.returncode}"
        return None

    def _ask_plasma(self):
        """Regular KDE logout followed by power off, without confirmation dialog or countdown."""
        message = QDBusMessage.createMethodCall(
            "org.kde.Shutdown", "/Shutdown", "org.kde.Shutdown", "logoutAndShutdown")
        reply = QDBusConnection.sessionBus().call(message, QDBus.CallMode.Block, 3000)
        if (reply.type() == QDBusMessage.MessageType.ErrorMessage
                and reply.errorName() != "org.freedesktop.DBus.Error.NoReply"):
            return reply.errorMessage() or reply.errorName()
        return None
