"""Exercise the maintainer command offline with simulated Git and GitHub responses."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import doctor

SHA = "a" * 40
URL = "https://github.com/xyztomi/system-85/actions/runs/123"


class FinishTests(unittest.TestCase):
    def invoke(self, runs, *args):
        def command(*cmd):
            if cmd[:3] == ("gh", "run", "list"):
                for flag, value in (("-R", doctor.REPO), ("--workflow", "host.yml"),
                                    ("--event", "push"), ("--branch", "main"),
                                    ("--commit", SHA), ("--limit", "1")):
                    self.assertEqual(cmd[cmd.index(flag) + 1], value)
                return json.dumps(runs)
            return {
                ("cc", "--version"): "cc",
                ("git", "branch", "--show-current"): "main",
                ("git", "remote", "get-url"): "https://github.com/xyztomi/system-85.git",
                ("gh", "repo", "view"): '{"nameWithOwner":"xyztomi/system-85","viewerPermission":"WRITE"}',
                ("git", "ls-remote", "--exit-code"): SHA + " refs/heads/main",
                ("git", "rev-parse", "HEAD"): SHA,
                ("git", "branch", "--merged"): "main",
            }.get(cmd[:3], "")

        output = io.StringIO()
        with patch.object(sys, "argv", ["doctor", *args]), patch.object(doctor, "run", command), \
                patch("shutil.which", return_value="/bin/tool"), contextlib.redirect_stdout(output):
            doctor.main()
        return output.getvalue()

    def test_pending_run_blocks_finish(self):
        with self.assertRaisesRegex(SystemExit, "in_progress.*" + URL):
            self.invoke([dict(headSha=SHA, status="in_progress", conclusion="", url=URL)], "--finish")

    def test_unsuccessful_conclusions_block_finish(self):
        for conclusion in ("failure", "cancelled", "skipped", "timed_out"):
            with self.subTest(conclusion=conclusion), self.assertRaisesRegex(SystemExit, conclusion + ".*" + URL):
                self.invoke([dict(headSha=SHA, status="completed", conclusion=conclusion, url=URL)], "--finish")

    def test_missing_or_wrong_commit_blocks_finish(self):
        with self.assertRaisesRegex(SystemExit, "No Host checks.*" + SHA):
            self.invoke([], "--finish")
        with self.assertRaisesRegex(SystemExit, "different commit"):
            self.invoke([dict(headSha="b" * 40, status="completed", conclusion="success", url=URL)], "--finish")

    def test_success_reports_evidence(self):
        output = self.invoke([dict(headSha=SHA, status="completed", conclusion="success", url=URL)], "--finish")
        self.assertIn(URL, output)

    def test_preflight_does_not_require_a_run(self):
        self.invoke([])

    def test_optional_language_fonts(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, SYSTEM85_NOTO_DIR=directory):
            medium = Path(directory) / "NotoSans-Medium.ttf"
            medium.touch()
            output = self.invoke([])
            self.assertIn(f"{medium} found", output)
            self.assertIn("NotoSansSymbols2-Regular.ttf missing", output)
            self.assertIn("SYSTEM85_NOTO_DIR", output)
