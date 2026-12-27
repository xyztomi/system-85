"""Run the documentation checker on a tiny checkout, without network access."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class DocumentationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        (self.root / "Makefile").write_text("check: test\ntest:\n")
        (self.root / "guide.md").write_text("# 1. What's new?\n")

    def check_docs(self, text):
        (self.root / "README.md").write_text(text)
        return subprocess.run([sys.executable, Path(__file__).with_name("check_docs.py")],
                              cwd=self.root, capture_output=True, text=True)

    def test_local_links(self):
        result = self.check_docs("[Valid](guide.md#1-whats-new)\n[External](https://example.org)\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.check_docs("[Missing](lost.md)\n[Broken](guide.md#old)\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("README.md:1", result.stderr)
        self.assertIn("guide.md#old", result.stderr)

    def test_handbook_sources_can_link_to_repository_guides(self):
        site = self.root / "site"
        site.mkdir()
        (site / "index.md").write_text("[Guide](../guide.md#1-whats-new)")
        result = self.check_docs("")
        self.assertEqual(result.returncode, 0, result.stderr)
        (site / "index.html").write_text('<a href="../guide.md">Outside the site</a>')
        self.assertIn("missing path ../guide.md", self.check_docs("").stderr)

    def test_site_assets_and_screenshots(self):
        site = self.root / "site"
        site.mkdir()
        (site / "index.html").write_text('<a href="about.html#top">About</a>\n<img src="shot.webp">')
        (site / "about.html").write_text('<main id="top"></main>')
        (site / "style.css").write_text("body {background: url(missing.svg)}")
        result = self.check_docs('<source srcset="shot.png 1x, large.png 2x">')
        for url in ("shot.webp", "missing.svg", "shot.png", "large.png"):
            self.assertIn(url, result.stderr)
        self.assertNotIn("about.html", result.stderr)

    def test_make_commands_and_code_examples(self):
        result = self.check_docs("Use `make -C .. test` or `make -j2 check FLAG=1`.\n"
                                 "We make a release. Example syntax: `[link](example.md)`\n"
                                 "```sh\nmake test removed\n```\n`make gone`\n")
        self.assertIn("README.md:4", result.stderr)
        self.assertIn("removed", result.stderr)
        self.assertIn("gone", result.stderr)
        self.assertEqual(len(result.stderr.splitlines()), 2)

    def test_plain_language_guide_command(self):
        guide = self.root / "developer/lang/README.txt"
        guide.parent.mkdir(parents=True)
        guide.write_text("For coverage, run make test from the Git root.\nRun make retired to refresh.\n")
        result = self.check_docs("")
        self.assertIn("developer/lang/README.txt:2: unknown make target retired", result.stderr)
        self.assertEqual(len(result.stderr.splitlines()), 1)
