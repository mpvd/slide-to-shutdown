# SPDX-FileCopyrightText: 2026 mpvd
# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate the application launcher (.desktop file) with all translations.

Usage: python3 -m slide_to_shutdown.desktop /path/to/slide-to-shutdown
"""

import sys

from . import APP_ID, APP_NAME, i18n

RESERVED = set(" \t\n\"'\\><~|&;$*?#()`")


def _value(text):
    return text.replace("\\", "\\\\").replace("\n", "\\n")


def quote_exec(argument):
    """Quote a program path for the Exec key of a desktop entry."""
    argument = argument.replace("%", "%%")
    if RESERVED.intersection(argument):
        argument = '"' + "".join("\\" + char if char in '"`$\\' else char for char in argument) + '"'
    return argument.replace("\\", "\\\\")


def _localised(key, string_key, directory):
    english = i18n.load(i18n.FALLBACK, directory)[string_key]
    lines = [f"{key}={_value(english)}"]
    for code in i18n.available(directory):
        if code != i18n.FALLBACK:
            lines.append(f"{key}[{code}]={_value(i18n.load(code, directory)[string_key])}")
    return lines


def render(program, directory=i18n.LOCALE_DIR):
    command = quote_exec(program)
    lines = [
        "[Desktop Entry]",
        "Type=Application",
        f"Name={APP_NAME}",
        *_localised("GenericName", "desktop_generic_name", directory),
        *_localised("Comment", "desktop_comment", directory),
        f"Icon={APP_ID}",
        f"Exec={command}",
        "Terminal=false",
        "Categories=System;",
        "StartupNotify=false",
        "Actions=Test;",
        "",
        "[Desktop Action Test]",
        *_localised("Name", "desktop_test_action", directory),
        f"Icon={APP_ID}",
        f"Exec={command} --test",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(render(sys.argv[1]))
