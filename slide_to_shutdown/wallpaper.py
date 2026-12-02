# SPDX-FileCopyrightText: 2026 mpvd
# SPDX-License-Identifier: GPL-3.0-or-later
"""Find the picture shown on the panel (no Qt needed)."""

import os
import re
from pathlib import Path
from urllib.parse import unquote, urlparse

LOCK_SCREEN_SECTION = "[Greeter][Wallpaper][org.kde.image][General]"
# KConfig may append flags to a key; "e" means that environment variables are to be expanded
IMAGE_KEY = re.compile(r"Image(?:\[\$(?P<flags>[a-z]+)\])?")


def lock_screen_value(config_home):
    """The lock screen wallpaper as written in kscreenlockerrc, "" if there is none."""
    section, value = "", ""
    try:
        with open(Path(config_home) / "kscreenlockerrc", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line.startswith("[") and line.endswith("]"):
                    section = line
                    continue
                key, separator, rest = line.partition("=")
                found = IMAGE_KEY.fullmatch(key.strip())
                if section == LOCK_SCREEN_SECTION and separator and found:
                    value = rest.strip()
                    if "e" in (found["flags"] or ""):
                        value = os.path.expandvars(value)
    except (OSError, UnicodeError):
        return ""
    return value


def resolve(value):
    """Turn a path, file:// address or KDE wallpaper package into an image file, or None."""
    if not value:
        return None
    if value.startswith("file://"):
        value = unquote(urlparse(value).path)
    path = Path(os.path.expanduser(value))
    if path.is_dir():  # wallpaper package: take the largest picture in contents/images
        try:
            images = [entry for entry in (path / "contents" / "images").iterdir() if entry.is_file()]
        except OSError:
            return None
        return max(images, key=lambda entry: entry.stat().st_size, default=None)
    return path if path.is_file() else None


def find(setting, config_home):
    """setting: "auto", "none" or a path. None means: show the built-in gradient."""
    if setting == "none":
        return None
    if setting == "auto":
        return resolve(lock_screen_value(config_home))
    return resolve(setting)
