# SPDX-FileCopyrightText: 2026 mpvd
# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional user settings from ~/.config/slide-to-shutdown/config.ini (no Qt needed)."""

import configparser
import os
import shlex
from dataclasses import dataclass, fields
from pathlib import Path

from . import APP_ID

SECTION = "general"


@dataclass(frozen=True)
class Settings:
    language: str = "auto"
    wallpaper: str = "auto"            # "auto" (lock screen picture), "none" (gradient) or a path
    shutdown_threshold: float = 0.85   # lower edge of the picture, as a fraction of the screen height
    cancel_threshold: float = 0.15
    idle_timeout: int = 60             # seconds until a forgotten panel closes itself
    enter_delay_ms: int = 500          # Enter and double click are ignored this long after the panel appeared
    spring_damping: float = 0.36       # smaller = bounces more
    shutdown_command: tuple = ()       # empty = regular KDE Plasma shutdown


# Allowed ranges of the numeric settings
LIMITS = {
    "shutdown_threshold": (0.55, 1.0),
    "cancel_threshold": (0.0, 0.45),
    "idle_timeout": (5, 3600),
    "enter_delay_ms": (200, 5000),
    "spring_damping": (0.2, 0.9),
}


def config_home(environ=os.environ):
    return Path(environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


def default_path(environ=os.environ):
    return config_home(environ) / APP_ID / "config.ini"


def _convert(key, raw):
    if key == "shutdown_command":
        return tuple(shlex.split(raw))
    if key not in LIMITS:
        return raw
    number_type = type(getattr(Settings, key))
    value = number_type(raw)
    low, high = LIMITS[key]
    if not low <= value <= high:
        raise ValueError(f"{raw} is outside {low} to {high}")
    return value


def load(path):
    """Return (settings, warnings). A missing file gives the defaults, an invalid value its default."""
    parser = configparser.ConfigParser(interpolation=None)
    try:
        with open(path, encoding="utf-8") as handle:
            parser.read_file(handle)
    except FileNotFoundError:
        return Settings(), []
    except (OSError, UnicodeError, configparser.Error) as error:
        return Settings(), [f"cannot read {path}: {error}"]

    warnings = [f"unknown section [{name}] ignored" for name in parser.sections() if name != SECTION]
    if not parser.has_section(SECTION):
        return Settings(), warnings

    known = {field.name for field in fields(Settings)}
    values = {}
    for key, raw in parser.items(SECTION):
        raw = raw.strip()
        if key not in known:
            warnings.append(f"unknown setting '{key}' ignored")
        elif raw:
            try:
                values[key] = _convert(key, raw)
            except ValueError as error:
                warnings.append(f"invalid value for '{key}' ({error}), using the default")
    return Settings(**values), warnings
