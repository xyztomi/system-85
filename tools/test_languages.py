"""Exercise the generator commands on a miniature source tree with no site packages."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

GEN = Path(__file__).resolve().parents[1] / "developer/gen"


class LanguageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for folder in ("gen", "src", "lang"):
            (self.root / folder).mkdir()
        for name in ("mkstrings.py", "mklang.py"):
            shutil.copy(GEN / name, self.root / "gen")
        (self.root / "src/s9names.inc").write_text("")
        (self.root / "src/feat.c").write_text(
            'const char *header = "# NOVA settings v2: file metadata";\n'
            'const char *key = "lutname=";\n'
            'const char *end = "end\\n";\n'
            'const char *title = "Film shelf";\n')
        self.template = self.root / "lang/en.txt"

    def generate(self, *args):
        return subprocess.run([sys.executable, "-S", "gen/mkstrings.py", *args],
                              cwd=self.root, capture_output=True, text=True)

    def test_settings_header_is_not_a_label(self):
        result = self.generate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("file metadata", self.template.read_text())
        self.assertNotIn("lutname=", self.template.read_text())
        self.assertNotIn(r"end\n", self.template.read_text())
        self.assertIn("Film shelf", self.template.read_text())

    def test_check_reports_missing_and_stale_without_rendering(self):
        (self.root / "lang/de.txt").write_text("@code de\nFilm shelf\n= Filme\nRetired\n= Alt\n")
        self.generate()
        before = self.template.read_bytes()
        result = self.generate("--check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("de: 1/2 translated, 1 missing, 1 stale", result.stdout)
        self.assertIn("Retired", result.stdout)
        self.assertEqual(self.template.read_bytes(), before)

    def test_check_rejects_a_key_lost_by_the_language_reader(self):
        (self.root / "src/pages.c").write_text('const char *title = "# Hidden text";\n')
        self.generate()
        result = self.generate("--check")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Hidden text", result.stderr)
