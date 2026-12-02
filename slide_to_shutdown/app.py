# SPDX-FileCopyrightText: 2026 mpvd
# SPDX-License-Identifier: GPL-3.0-or-later
"""Program start."""

import fcntl
import os
import sys
from pathlib import Path

from PyQt6.QtCore import QLocale, QUrl
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQml import QQmlApplicationEngine

from . import APP_ID, APP_NAME, cli, config, i18n, wallpaper
from .backend import Backend
from .power import PowerOff, notify

QML_MAIN = Path(__file__).with_name("qml") / "Main.qml"


def warn(text):
    print(f"{APP_ID}: {text}", file=sys.stderr)


def use_layer_shell():
    """All windows of this program are layer shell surfaces. Must run before QGuiApplication exists."""
    os.environ["QT_WAYLAND_SHELL_INTEGRATION"] = "layer-shell"


def create_engine(backend):
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QUrl.fromLocalFile(str(QML_MAIN)))
    return engine


def acquire_instance_lock(runtime_dir):
    """Open lock file, or None if the program is already running."""
    handle = open(os.path.join(runtime_dir, f"{APP_ID}.lock"), "w")  # noqa: SIM115 (held until exit)
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle


def pick_language(requested):
    codes = i18n.available()
    preferred = list(QLocale.system().uiLanguages())
    if requested and requested != "auto":
        if i18n.match([requested], codes) is None:
            warn(f"unknown language '{requested}', using the system language")
        preferred.insert(0, requested)
    return i18n.select(preferred, codes)


def main(argv=None):
    parser = cli.build_parser()
    args = parser.parse_args(argv)

    if args.list_languages:
        for code in i18n.available():
            print(f"{code:8}{i18n.read(code)['_name']}")
        return 0

    if args.config and not Path(args.config).is_file():
        parser.error(f"configuration file not found: {args.config}")
    settings, warnings = config.load(args.config or config.default_path())
    for text in warnings:
        warn(text)
    strings = i18n.load(pick_language(args.lang or settings.language))

    runtime_dir = os.environ.get("XDG_RUNTIME_DIR")
    if not runtime_dir:
        warn("XDG_RUNTIME_DIR is not set; is this a desktop session?")
        return 1
    lock = acquire_instance_lock(runtime_dir)
    if lock is None:
        return 0  # already running

    use_layer_shell()
    app = QGuiApplication([APP_ID])
    app.setApplicationName(APP_ID)
    app.setDesktopFileName(APP_ID)
    app.setQuitOnLastWindowClosed(False)
    if app.platformName() != "wayland":
        notify(APP_NAME, strings["error_wayland"])
        return 1
    if "GNOME" in os.environ.get("XDG_CURRENT_DESKTOP", "").upper().split(":"):
        notify(APP_NAME, strings["error_unsupported_desktop"])  # GNOME has no layer shell
        return 1

    picture = wallpaper.find(settings.wallpaper, config.config_home())
    if picture is None and settings.wallpaper not in ("auto", "none"):
        warn(f"wallpaper not found: {settings.wallpaper}")
    wallpaper_url = QUrl.fromLocalFile(str(picture.resolve())).toString() if picture else ""

    backend = Backend(settings, strings, wallpaper_url, args.test, PowerOff(settings.shutdown_command), notify)
    engine = create_engine(backend)
    if not engine.rootObjects():
        notify(APP_NAME, strings["error_interface"])
        return 1
    status = app.exec()
    del engine  # tear down the interface before the backend it refers to
    lock.close()
    return status
