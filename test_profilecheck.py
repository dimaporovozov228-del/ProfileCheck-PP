import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).with_name("profilecheck.py")


class ProfileCheckTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "source"
        self.copy = self.root / "copy"
        for folder in (self.source, self.copy):
            (folder / "Empty").mkdir(parents=True)
            (folder / "Отчёт за год.txt").write_bytes(b"2025")

    def check(self, code, message, destination=None):
        result = subprocess.run(
            [sys.executable, "-X", "utf8", str(SCRIPT), str(self.source),
             str(destination or self.copy)],
            capture_output=True, text=True, encoding="utf-8"
        )
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertIn(message, result.stdout + result.stderr)

    def test_equal_with_unicode_and_spaces(self):
        self.check(0, "MATCH")

    def test_missing_empty_directory(self):
        (self.copy / "Empty").rmdir()
        self.check(1, "MISSING DIR Empty")

    def test_equal_length_replacement(self):
        (self.copy / "Отчёт за год.txt").write_bytes(b"2026")
        self.check(1, "CHANGED FILE Отчёт за год.txt")
        self.assertEqual((self.source / "Отчёт за год.txt").read_bytes(), b"2025")
        self.assertEqual((self.copy / "Отчёт за год.txt").read_bytes(), b"2026")

    def test_unexpected_file(self):
        (self.copy / "extra").touch()
        self.check(1, "EXTRA FILE extra")

    def test_missing_file(self):
        (self.copy / "Отчёт за год.txt").unlink()
        self.check(1, "MISSING FILE Отчёт за год.txt")

    def test_nonexistent_root(self):
        self.check(2, "ERROR", self.root / "nowhere")

    def test_same_root(self):
        self.check(2, "ERROR", self.source)

    def test_nested_root(self):
        self.check(2, "ERROR", self.source / "Empty")

    def test_regular_file_as_root(self):
        self.check(2, "ERROR", self.copy / "Отчёт за год.txt")

    def test_links_are_rejected(self):
        link = self.copy / "link"
        if os.name == "nt":
            subprocess.run(
                ["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(self.source)],
                check=True, capture_output=True
            )
        else:
            link.symlink_to(self.source, target_is_directory=True)
        self.check(2, "ERROR")


if __name__ == "__main__":
    unittest.main()
