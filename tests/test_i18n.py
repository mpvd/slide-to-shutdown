# SPDX-FileCopyrightText: 2026 mpvd
# SPDX-License-Identifier: GPL-3.0-or-later
import json
import tempfile
import unittest
from pathlib import Path

from slide_to_shutdown import i18n

# Languages that a speaker has reviewed. All others have to carry "(Beta)" in their name.
# When you have reviewed a translation, add its code here and remove "(Beta)" from its "_name".
REVIEWED = {"en", "de", "fr", "it", "pl", "ru"}


class TranslationFilesTest(unittest.TestCase):
    def test_all_files_have_exactly_the_english_keys(self):
        english = i18n.read("en")
        for code in i18n.available():
            with self.subTest(code):
                strings = i18n.read(code)
                self.assertEqual(set(strings), set(english))
                self.assertTrue(all(value.strip() for value in strings.values()))

    def test_beta_marking(self):
        self.assertLessEqual(REVIEWED, set(i18n.available()))
        for code in i18n.available():
            with self.subTest(code):
                self.assertEqual("(Beta)" in i18n.read(code)["_name"], code not in REVIEWED)


class SelectionTest(unittest.TestCase):
    CODES = ["de", "en", "pt", "zh_CN"]

    def test_system_language_lists(self):
        cases = {
            ("de-Latn-DE", "de-DE", "de"): "de",
            ("pt-Latn-BR", "pt-BR"): "pt",
            ("zh-Hans-CN", "zh-CN"): "zh_CN",
            ("zh-Hant-TW", "zh-TW", "zh"): "en",
            ("xx", "de"): "de",
            ("pl_PL.UTF-8",): "en",
            (): "en",
        }
        for preferred, expected in cases.items():
            with self.subTest(preferred):
                self.assertEqual(i18n.select(list(preferred), self.CODES), expected)

    def test_user_spelling(self):
        for tag in ("zh_CN", "zh-cn", "zh_CN.UTF-8"):
            self.assertEqual(i18n.match([tag], self.CODES), "zh_CN")
        self.assertIsNone(i18n.match(["xx"], self.CODES))


class LoadingTest(unittest.TestCase):
    def test_missing_and_empty_texts_come_from_english(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "en.json").write_text(json.dumps({"a": "A", "b": "B"}), encoding="utf-8")
            Path(folder, "xx.json").write_text(json.dumps({"a": "", "b": "b-xx"}), encoding="utf-8")
            self.assertEqual(i18n.load("xx", folder), {"a": "A", "b": "b-xx"})

    def test_nested_data_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "en.json").write_text(json.dumps({"a": {"b": "c"}}), encoding="utf-8")
            with self.assertRaises(ValueError):
                i18n.load("en", folder)


if __name__ == "__main__":
    unittest.main()
