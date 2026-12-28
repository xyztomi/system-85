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
    def invoke(self, runs, *args, responses=None):
        def command(*cmd):
            if responses and cmd[:3] in responses:
                return responses[cmd[:3]]
            if cmd[:3] == ("gh", "run", "list"):
                for flag, value in (("-R", doctor.REPO), ("--workflow", "host.yml"),
                                    ("--event", "push"), ("--branch", "main"),
                                    ("--commit", SHA), ("--limit", "1")):
                    self.assertEqual(cmd[cmd.index(flag) + 1], value)
                return json.dumps(next(runs) if hasattr(runs, "__next__") else runs)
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

    def delivery(self, issue_state="CLOSED", remote_branch="", **changes):
        head = "b" * 40
        pr = dict(state="MERGED", mergeCommit=dict(oid=SHA), headRefName="topic",
                  headRefOid=head, baseRefName="main", closingIssuesReferences=[
                      dict(number=34, repository=dict(name="system-85", owner=dict(login="xyztomi")))])
        pr.update(changes)
        responses = {
            ("gh", "pr", "view"): json.dumps(pr),
            ("git", "rev-parse", "HEAD^2"): head,
            ("gh", "issue", "view"): issue_state,
            ("git", "ls-remote", "--heads"): remote_branch,
            ("gh", "issue", "list"): json.dumps([dict(number=35, title="ARM", parent=dict(number=31),
                                                      blockedBy=dict(nodes=[], totalCount=0))]),
        }
        runs = iter([[dict(headSha=SHA, status=status, conclusion="success", url=URL)]
                     for status in ("in_progress", "completed")])
        with patch("time.sleep"):
            return self.invoke(runs, "--finish", "--pr", "45", "--reviewed", head, responses=responses)

    def test_pr_requires_reviewed_head(self):
        with self.assertRaisesRegex(SystemExit, "reviewed"):
            self.delivery(headRefOid="c" * 40)

    def test_pr_rejects_incomplete_cleanup(self):
        with self.assertRaisesRegex(SystemExit, "branch cleanup"):
            self.delivery(remote_branch="refs/heads/topic")
        with self.assertRaisesRegex(SystemExit, "still open"):
            self.delivery(issue_state="OPEN")

    def test_pr_waits_and_lists_unblocked_children(self):
        output = self.delivery()
        self.assertIn(URL, output)
        self.assertIn("#35 ARM", output)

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
