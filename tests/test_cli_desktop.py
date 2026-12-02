# SPDX-FileCopyrightText: 2026 mpvd
# SPDX-License-Identifier: GPL-3.0-or-later
import contextlib
import io
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from slide_to_shutdown import cli, desktop, i18n


class ArgumentsTest(unittest.TestCase):
    def test_known_arguments(self):
        args = cli.build_parser().parse_args(["--test", "--lang", "pl"])
        self.assertTrue(args.test)
        self.assertEqual(args.lang, "pl")
        self.assertFalse(cli.build_parser().parse_args([]).test)

    def test_typos_never_start_the_real_thing(self):
        for arguments in (["--tset"], ["--tes"], ["test"], ["-test"], ["--test=1"]):
            with self.subTest(arguments), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as stop:
                    cli.build_parser().parse_args(arguments)
                self.assertEqual(stop.exception.code, 2)


class DesktopFileTest(unittest.TestCase):
    def test_content(self):
        text = desktop.render("/home/user/.local/bin/slide-to-shutdown")
        self.assertIn("\nExec=/home/user/.local/bin/slide-to-shutdown\n", text)
        self.assertIn("\nExec=/home/user/.local/bin/slide-to-shutdown --test\n", text)
        for code in i18n.available():
            if code != "en":
                self.assertIn(f"\nComment[{code}]=", text)

    def test_quoting(self):
        self.assertEqual(desktop.quote_exec("/plain/path"), "/plain/path")
        self.assertEqual(desktop.quote_exec("/with space/x"), '"/with space/x"')
        self.assertEqual(desktop.quote_exec("/100%/x"), "/100%%/x")
        self.assertEqual(desktop.quote_exec("/a$b"), '"/a\\\\$b"')

    @unittest.skipUnless(shutil.which("desktop-file-validate"), "desktop-file-validate not installed")
    def test_valid(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "slide-to-shutdown.desktop"
            path.write_text(desktop.render("/with space/slide-to-shutdown"), encoding="utf-8")
            result = subprocess.run(["desktop-file-validate", str(path)],
                                    capture_output=True, text=True, check=False)
            self.assertEqual((result.returncode, result.stdout.strip()), (0, ""))


if __name__ == "__main__":
    unittest.main()
