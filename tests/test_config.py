# SPDX-FileCopyrightText: 2026 mpvd
# SPDX-License-Identifier: GPL-3.0-or-later
import tempfile
import unittest
from dataclasses import fields
from pathlib import Path

from slide_to_shutdown import config

EXAMPLE = Path(__file__).resolve().parents[1] / "data" / "config.example.ini"


class ConfigTest(unittest.TestCase):
    def load(self, text):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "config.ini"
            path.write_text(text, encoding="utf-8")
            return config.load(path)

    def test_missing_file_gives_defaults(self):
        self.assertEqual(config.load("/nonexistent/config.ini"), (config.Settings(), []))

    def test_values_are_read(self):
        settings, warnings = self.load(
            "[general]\nlanguage = de\nshutdown_threshold = 0.9\nidle_timeout = 30\n"
            "shutdown_command = systemctl poweroff\n")
        self.assertEqual(warnings, [])
        self.assertEqual(settings.language, "de")
        self.assertEqual(settings.shutdown_threshold, 0.9)
        self.assertEqual(settings.idle_timeout, 30)
        self.assertEqual(settings.shutdown_command, ("systemctl", "poweroff"))

    def test_invalid_values_fall_back_to_the_default(self):
        for line in ("shutdown_threshold = 0.2", "cancel_threshold = nan", "idle_timeout = soon",
                     "enter_delay_ms = 0", "spring_damping = 1", 'shutdown_command = "unbalanced'):
            with self.subTest(line):
                settings, warnings = self.load(f"[general]\n{line}\n")
                self.assertEqual(settings, config.Settings())
                self.assertEqual(len(warnings), 1)

    def test_typos_are_reported(self):
        _, warnings = self.load("[general]\nlangauge = de\n[genral]\n")
        self.assertEqual(len(warnings), 2)

    def test_broken_file_gives_defaults(self):
        settings, warnings = self.load("no section here\n")
        self.assertEqual(settings, config.Settings())
        self.assertEqual(len(warnings), 1)

    def test_config_location(self):
        self.assertEqual(config.default_path({"XDG_CONFIG_HOME": "/x"}),
                         Path("/x/slide-to-shutdown/config.ini"))

    def test_example_file_documents_every_setting(self):
        text = EXAMPLE.read_text(encoding="utf-8")
        self.assertEqual(config.load(EXAMPLE), (config.Settings(), []))
        for field in fields(config.Settings):
            self.assertIn(f"# {field.name} =", text)

    def test_example_values_are_valid_when_enabled(self):
        text = EXAMPLE.read_text(encoding="utf-8")
        for field in fields(config.Settings):
            text = text.replace(f"# {field.name} =", f"{field.name} =")
        settings, warnings = self.load(text)
        self.assertEqual(warnings, [])
        self.assertEqual(settings, config.Settings())


if __name__ == "__main__":
    unittest.main()
