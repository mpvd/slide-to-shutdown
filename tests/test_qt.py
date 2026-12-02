# SPDX-FileCopyrightText: 2026 mpvd
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests that need PyQt6 but no screen. They are skipped if PyQt6 is not installed."""

import math
import unittest
from pathlib import Path

try:
    from PyQt6.QtCore import QCoreApplication
    from PyQt6.QtQml import QJSEngine

    from slide_to_shutdown.power import PowerOff
except ImportError:
    QJSEngine = None

SPRING = Path(__file__).resolve().parents[1] / "slide_to_shutdown" / "qml" / "Spring.js"
DAMPING, FREQUENCY = 0.36, 9.5


@unittest.skipIf(QJSEngine is None, "PyQt6 not installed")
class SpringTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QCoreApplication([])
        cls.engine = QJSEngine()
        source = SPRING.read_text(encoding="utf-8").replace(".pragma library", "")
        result = cls.engine.evaluate(source)
        if result.isError():
            raise AssertionError(result.toString())

    def call(self, expression):
        result = self.engine.evaluate(expression)
        self.assertFalse(result.isError(), result.toString())
        return result.toNumber()

    def test_starts_at_one(self):
        self.assertAlmostEqual(self.call(f"value(0, {DAMPING}, {FREQUENCY})"), 1.0)

    def test_overshoot_is_30_percent(self):
        lowest = min(self.call(f"value({step / 500}, {DAMPING}, {FREQUENCY})") for step in range(400))
        self.assertAlmostEqual(-lowest, math.exp(-math.pi * DAMPING / math.sqrt(1 - DAMPING ** 2)), places=3)

    def test_time_for_value_is_the_inverse(self):
        for target in (0.99, 0.5, 0.12, 0.01):
            seconds = self.call(f"timeForValue({target}, {DAMPING}, {FREQUENCY})")
            self.assertAlmostEqual(self.call(f"value({seconds}, {DAMPING}, {FREQUENCY})"), target, places=6)

    def test_duration(self):
        self.assertEqual(self.call(f"settleDuration({DAMPING}, {FREQUENCY})"), 1600)
        self.assertGreater(self.call(f"settleDuration(0.2, {FREQUENCY})"), 1600)


# Only own commands are run here. PowerOff() without a command would really shut the computer down.
@unittest.skipIf(QJSEngine is None, "PyQt6 not installed")
class OwnCommandTest(unittest.TestCase):
    def test_success(self):
        self.assertIsNone(PowerOff(("true",)).run())

    def test_failure(self):
        self.assertIsNotNone(PowerOff(("false",)).run())
        self.assertIsNotNone(PowerOff(("/nonexistent-program",)).run())

    def test_no_shell(self):
        self.assertIsNotNone(PowerOff(("true && true",)).run())


if __name__ == "__main__":
    unittest.main()
