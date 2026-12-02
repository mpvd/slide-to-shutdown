# SPDX-FileCopyrightText: 2026 mpvd
# SPDX-License-Identifier: GPL-3.0-or-later
"""Translations (no Qt needed).

Every language is one file locales/<code>.json. Adding a file is all it takes to add a language.
Translations that no native speaker has reviewed yet carry "(Beta)" in their "_name".
"""

import json
from pathlib import Path

LOCALE_DIR = Path(__file__).with_name("locales")
FALLBACK = "en"


def available(directory=LOCALE_DIR):
    """Language codes with a translation file, for example ["de", "en", "zh_CN"]."""
    return sorted(path.stem for path in Path(directory).glob("*.json"))


def read(code, directory=LOCALE_DIR):
    with open(Path(directory) / f"{code}.json", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict) or not all(isinstance(value, str) for value in data.values()):
        raise ValueError(f"{code}.json must be a flat object with text values")
    return data


def load(code, directory=LOCALE_DIR):
    """All texts of a language. Whatever is missing or empty is taken from English."""
    strings = read(FALLBACK, directory)
    if code != FALLBACK:
        strings.update({key: value for key, value in read(code, directory).items() if value})
    return strings


def _candidates(tag):
    """"pt_BR.UTF-8" -> ["pt-br", "pt"]"""
    parts = tag.split(".")[0].split("@")[0].replace("_", "-").lower().split("-")
    return ["-".join(parts[:length]) for length in range(len(parts), 0, -1)]


def match(preferred, codes):
    """First available code for a list of language tags in order of preference, or None."""
    index = {code.replace("_", "-").lower(): code for code in codes}
    for tag in preferred:
        for candidate in _candidates(tag):
            if candidate in index:
                return index[candidate]
    return None


def select(preferred, codes):
    return match(preferred, codes) or FALLBACK
