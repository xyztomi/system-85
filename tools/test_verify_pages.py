from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock

import verify_pages as pages


class LivePages(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "index.html").write_bytes(b"home")

    def test_target_inventory(self):
        (self.root / "404.html").write_text(
            '<img src="./assets/home.webp?v=2"><a href="https://example.org/assets/no">link</a>')
        worker = self.root / "assets/javascripts/workers/search.js"
        worker.parent.mkdir(parents=True)
        worker.touch()
        self.assertEqual(pages.targets(self.root), {"", "index.html", "search.json", "assets/home.webp",
                                                     "assets/javascripts/workers/search.js"})

    def test_retry_unavailable_and_stale_content(self):
        fetch = Mock(side_effect=[subprocess.CalledProcessError(22, "curl"), b"old", b"home"])
        self.assertIsNone(pages.verify("", self.root, fetch, Mock()))
        self.assertEqual(fetch.call_count, 3)

    def test_real_difference_fails(self):
        fetch = Mock(return_value=b"old")
        self.assertIn("content differs", str(pages.verify("index.html", self.root, fetch, Mock())))
        self.assertEqual(fetch.call_count, 4)

    def test_search_json_ignores_object_key_order(self):
        (self.root / "search.json").write_text('{"a":1,"b":2}')
        self.assertIsNone(pages.verify("search.json", self.root, lambda _: b'{"b":2, "a":1}', Mock()))
