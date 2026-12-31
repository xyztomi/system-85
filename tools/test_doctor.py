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


class TicketTests(unittest.TestCase):
    def tickets(self, issues):
        output = io.StringIO()
        with patch.object(sys, "argv", ["doctor", "--tickets", "10"]), patch("shutil.which", return_value="gh"), \
                patch.object(doctor, "run", return_value=json.dumps(issues)) as command, \
                contextlib.redirect_stdout(output):
            doctor.main()
        command.assert_called_once()
        args = command.call_args.args
        self.assertEqual(args[:5], ("gh", "issue", "list", "-R", doctor.REPO))
        self.assertEqual(args[args.index("--state") + 1], "all")
        return output.getvalue()

    def test_reports_children_and_only_open_unblocked_choices(self):
        parent = dict(number=10, id="parent", title="Spec", state="OPEN", parent=None)

        def child(number, state, *blockers):
            return dict(number=number, title=f"Child {number}", state=state, parent=parent,
                        blockedBy=dict(nodes=blockers, totalCount=len(blockers)))

        closed = child(11, "CLOSED")
        ready = child(12, "OPEN", closed)
        blocked = child(13, "OPEN", closed, ready)
        unrelated = dict(child(14, "OPEN"), parent=dict(number=10, id="another-repo"))
        report = self.tickets([parent, blocked, unrelated, ready, closed])
        tree, choices = report.split("Unblocked children of #10:")
        self.assertIn("#10 Spec", tree)
        self.assertIn("#11 Child 11", tree)
        self.assertIn("#13 Child 13", tree)
        self.assertIn("blocked by #12", tree)
        self.assertNotIn("Child 14", report)
        self.assertEqual(choices.strip(), "#12 Child 12")

    def test_incomplete_lists_cannot_claim_readiness(self):
        parent = dict(number=10, id="spec", parent=None, title="Spec", state="OPEN")
        with self.assertRaisesRegex(SystemExit, "issue limit"):
            self.tickets([parent] * (doctor.ISSUE_LIMIT + 1))
        with self.assertRaisesRegex(SystemExit, "Incomplete blocker list"):
            self.tickets([parent, dict(number=11, parent=parent, blockedBy=dict(nodes=[], totalCount=1))])
        with self.assertRaisesRegex(SystemExit, "#10 not found"):
            self.tickets([])


class FinishTests(unittest.TestCase):
    def setUp(self):
        audit = patch("check_safety_rules.enforced", return_value=True)
        self.audit = audit.start()
        self.addCleanup(audit.stop)

    def test_green_run_without_protection_blocks_both_finish_modes(self):
        self.audit.return_value = False
        with self.assertRaisesRegex(SystemExit, "safety"):
            self.invoke([dict(headSha=SHA, status="completed", conclusion="success", url=URL)], "--finish")
        with self.assertRaisesRegex(SystemExit, "safety"):
            self.delivery()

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
            ("gh", "issue", "list"): json.dumps([
                dict(number=31, id="spec", parent=None),
                dict(number=35, title="ARM", state="OPEN", parent=dict(id="spec"),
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

    def test_pending_status_only_repeats_after_a_minute(self):
        states = ["queued"] + ["in_progress"] * 6 + ["completed"]
        runs = [dict(status=s, conclusion="success", url=URL) for s in states]
        output = io.StringIO()
        with patch.object(doctor, "host_run", side_effect=runs), patch("time.sleep"), \
                patch("time.monotonic", side_effect=range(0, 180, 15)), contextlib.redirect_stdout(output):
            doctor.check_host_run(SHA, wait=True)
        self.assertEqual(output.getvalue().count("queued"), 1)
        self.assertEqual(output.getvalue().count("in_progress"), 2)
        self.assertIn("Host checks passed", output.getvalue())

    def test_pr_waits_and_lists_unblocked_children(self):
        output = self.delivery()
        self.assertIn(URL, output)
        self.assertIn("#35 ARM", output)

    def test_preflight_does_not_require_a_run(self):
        self.invoke([])
        self.audit.assert_not_called()

    def test_optional_language_fonts(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, SYSTEM85_NOTO_DIR=directory):
            medium = Path(directory) / "NotoSans-Medium.ttf"
            medium.touch()
            output = self.invoke([])
            self.assertIn(f"{medium} found", output)
            self.assertIn("NotoSansSymbols2-Regular.ttf missing", output)
            self.assertIn("SYSTEM85_NOTO_DIR", output)
