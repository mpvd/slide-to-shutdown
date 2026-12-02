# SPDX-FileCopyrightText: 2026 mpvd
# SPDX-License-Identifier: GPL-3.0-or-later
"""Command line arguments (no Qt needed)."""

import argparse

from . import APP_ID, __version__


def build_parser():
    # No abbreviations and no ignored arguments: a mistyped "--test" must never start the real thing.
    parser = argparse.ArgumentParser(
        prog=APP_ID,
        description="Slide down to shut down your computer (KDE Plasma, Wayland).",
        allow_abbrev=False,
    )
    parser.add_argument("--test", action="store_true",
                        help="test mode: behaves like the real thing but never shuts down")
    parser.add_argument("--lang", metavar="CODE",
                        help="interface language, for example de or zh_CN (default: system language)")
    parser.add_argument("--config", metavar="FILE", help="use this configuration file")
    parser.add_argument("--list-languages", action="store_true", help="list the available languages and exit")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser
