# SPDX-FileCopyrightText: 2026 mpvd
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from slide_to_shutdown import wallpaper


class WallpaperTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.picture = self.home / "my picture.jpg"
        self.picture.write_bytes(b"x" * 10)

    def configure(self, line, section=wallpaper.LOCK_SCREEN_SECTION):
        (self.home / "kscreenlockerrc").write_text(f"{section}\n{line}\n", encoding="utf-8")

    def find(self):
        return wallpaper.find("auto", self.home)

    def test_plain_path(self):
        self.configure(f"Image={self.picture}")
        self.assertEqual(self.find(), self.picture)

    def test_file_address_with_escapes(self):
        self.configure(f"Image={self.picture.as_uri()}")
        self.assertEqual(self.find(), self.picture)

    def test_key_with_environment_variable(self):
        self.configure("Image[$e]=file://$PICTURES/my%20picture.jpg")
        with mock.patch.dict(os.environ, {"PICTURES": str(self.home)}):
            self.assertEqual(self.find(), self.picture)

    def test_wallpaper_package_uses_the_largest_picture(self):
        images = self.home / "package" / "contents" / "images"
        images.mkdir(parents=True)
        (images / "small.png").write_bytes(b"x")
        (images / "large.png").write_bytes(b"x" * 100)
        self.configure(f"Image={self.home / 'package'}/")
        self.assertEqual(self.find(), images / "large.png")

    def test_nothing_usable(self):
        self.assertIsNone(self.find())                       # no file at all
        self.configure("Image=/nonexistent.jpg")
        self.assertIsNone(self.find())                       # picture gone
        self.configure(f"Image={self.picture}", "[Other]")
        self.assertIsNone(self.find())                       # wrong section
        (self.home / "empty").mkdir()
        self.assertIsNone(wallpaper.resolve(str(self.home / "empty")))

    def test_settings(self):
        self.configure(f"Image={self.picture}")
        self.assertIsNone(wallpaper.find("none", self.home))
        self.assertEqual(wallpaper.find(str(self.picture), Path("/nonexistent")), self.picture)


if __name__ == "__main__":
    unittest.main()
