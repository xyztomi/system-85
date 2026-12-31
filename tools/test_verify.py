"""Exercise the host verification command without running any build or installer."""
import ast
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify import AUDITED_CASES, FAILURES, LAUNCHER_TESTS, OFFLINE_MODULES, OPTIONAL_INSTALLER, campaign_record

TOTAL = LAUNCHER_TESTS + sum(map(len, AUDITED_CASES.values()))


def offline_output(mode="ok"):
    """Synthetic successful boundaries for reporter and cancellation fixtures."""
    lines = ["Ran 1 test in 0.1s" if mode == "partial_launcher" else f"Ran {LAUNCHER_TESTS} tests in 0.1s", "OK"]
    for name in OFFLINE_MODULES:
        if name == "offline_lifecycle" and mode == "missing_lifecycle":
            continue
        lines.append(f"Offline suite {name}")
        if name == "offline_faults" and mode != "missing_campaign":
            lines.append(f"Campaign source={'a' * 64} Python 3.15.3 Darwin 27.2.0 arm64")
            if mode == "lost":
                lines.extend(["Fault 0 SEC failure=lost-save minimal=SEC",
                              "Faults scenarios=1 failures=1 uncovered=missing,saved",
                              "Ran 2 tests in 0.1s", "FAILED (failures=1)"])
                break
            lines.append("Faults scenarios=32 failures=0 uncovered=none")
            if mode == "duplicate":
                lines.append(lines[-1])
            if mode == "unsafe":
                lines[-1] = "Faults scenarios=32 failures=0 uncovered=private-marker"
        lines.append(f"Ran {len(AUDITED_CASES[name])} tests in 0.1s")
        if name == "test_flow" or mode == "required_skip":
            lines.append("OK (skipped=1)")
            if name == "test_flow":
                lines.append("Optional fixture skipped " + sorted(OPTIONAL_INSTALLER)[0])
        else:
            lines.append("OK")
    return "\n".join(lines)


class Registration(unittest.TestCase):
    def test_public_fault_vocabulary_matches_the_runner(self):
        # Inspect literals without importing or running the sandbox-only model.
        source = Path(__file__).resolve().parents[1] / "installer/tests/offline_faults.py"
        tree = ast.parse(source.read_text())
        actions = next(node.value for node in tree.body if isinstance(node, ast.AnnAssign)
                       and isinstance(node.target, ast.Name) and node.target.id == "ACTIONS")
        if not isinstance(actions, ast.Dict):
            self.fail("Missing public action dictionary")
        trace = "".join(ast.literal_eval(key) for key in actions.keys if key is not None)
        check = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "violation")
        failures = {node.value.value for node in ast.walk(check)
                    if isinstance(node, ast.Return) and isinstance(node.value, ast.Constant)
                    and isinstance(node.value.value, str)}
        self.assertEqual(failures, FAILURES)
        self.assertIsNotNone(campaign_record([
            f"Campaign source={'a' * 64} Python 3.13.0 Darwin 24.0.0 arm64",
            f"Fault 0 {trace} failure=lost-save minimal=SEC",
            "Faults scenarios=1 failures=1 uncovered=missing,saved",
        ]))

    def test_offline_inventory_and_disposable_sources(self):
        import test_offline

        root = Path(__file__).resolve().parents[1]
        tests = root / "installer/tests"
        modules = set(AUDITED_CASES)
        self.assertEqual(set(OFFLINE_MODULES), modules)
        self.assertEqual(len(OFFLINE_MODULES), len(modules))
        for path in tests.glob("offline_*.py"):
            tree = ast.parse(path.read_text())
            if any(isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
                   for node in ast.walk(tree)):
                self.assertIn(path.stem, modules)
        self.assertEqual(len(unittest.defaultTestLoader.getTestCaseNames(test_offline.OfflineLauncher)), LAUNCHER_TESTS)
        fixture = test_offline.OfflineLauncher()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        fixture.prepare_checkout()
        commands = subprocess.check_output(["make", "-n", "typecheck"], cwd=root, text=True).split()
        for module in modules:
            source = tests / f"{module}.py"
            self.assertEqual(source.read_bytes(), fixture.script.with_name(source.name).read_bytes())
            if module.startswith("offline_"):
                self.assertIn(str(source.relative_to(root)), commands)
            tree = ast.parse(source.read_text())
            cases = {f"{module}.{cls.name}.{method.name}"
                     for cls in tree.body if isinstance(cls, ast.ClassDef)
                     for method in cls.body if isinstance(method, ast.FunctionDef)
                     and method.name.startswith("test_")}
            self.assertEqual(cases, AUDITED_CASES[module])


class CandidateTests(unittest.TestCase):
    def test_stale_base_or_head_refused(self):
        from unittest.mock import patch
        import compare_verification as comparison

        pr = {"base": {"ref": "main", "sha": "base"}, "head": {"sha": "head"}}
        for parents in (["old", "head"], ["base", "old"], ["head"], ["base", "head"]):
            commit = {"parents": [{"sha": sha} for sha in parents], "tree": {"sha": "tree"}}
            with patch.object(comparison, "api", return_value=commit):
                if parents == ["base", "head"]:
                    self.assertEqual(comparison.candidate(pr, "merge"), "tree")
                else:
                    with self.assertRaisesRegex(ValueError, "base and head"):
                        comparison.candidate(pr, "merge")

    def test_historical_tree_needs_the_trusted_merge_and_both_parents(self):
        from unittest.mock import patch
        import compare_verification as comparison

        pr = dict(merged=True, merge_commit_sha="a" * 40, base={"sha": "base"}, head={"sha": "head"})
        for history in ("other base head", "tree wrong head", "tree base head"):
            with patch.object(comparison, "command", side_effect=["current", "", history]):
                if history == "tree base head":
                    comparison.require_trusted(pr, "tree")
                else:
                    with self.assertRaisesRegex(ValueError, "trusted"):
                        comparison.require_trusted(pr, "tree")

    def test_caller_git_overrides_cannot_redirect_checkout(self):
        from unittest.mock import patch
        import compare_verification as comparison

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            caller = root / "caller"
            subprocess.run(["git", "init", "-q", str(caller)], check=True, env={"PATH": os.environ["PATH"]})
            head = caller / ".git/HEAD"
            before = head.read_bytes()
            marker = caller / "marker"
            marker.write_text("untouched")
            with patch.dict(os.environ, GIT_DIR=str(caller / ".git"), GIT_WORK_TREE=str(caller)):
                with self.assertRaisesRegex(ValueError, "Git environment"):
                    comparison.replay("a" * 40, "other", root / "candidate", {})
            self.assertEqual(head.read_bytes(), before)
            self.assertEqual(marker.read_text(), "untouched")
            self.assertFalse((root / "candidate").exists())

    def test_replay_interrupt_stops_worker_and_removes_checkout(self):
        import signal
        import time
        import compare_verification as comparison

        script = """
import os, signal, sys, tempfile
from pathlib import Path
import compare_verification as c
c.install_handlers()
with tempfile.TemporaryDirectory(dir=sys.argv[1]) as folder:
    if os.environ["STALL"] == "api":
        c.api("test")
    else:
        c.replay("a"*40, "tree", Path(folder)/"candidate", {})
"""
        for stall in ("api", "checkout", "verify"):
            with self.subTest(stall=stall), tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                git = root / "git"
                git.write_text("""#!/bin/sh
case "$1" in
    rev-parse) echo tree ;;
    init) mkdir -p "$2" ;;
    api|checkout|verify) if [ "$1" = "$STALL" ]; then
        echo "$$" > "$MARKER"
        exec sleep 20
    fi ;;
esac
""")
                git.chmod(0o700)
                (root / "make").symlink_to(git)
                (root / "gh").symlink_to(git)
                marker = root / "ready"
                env = dict(os.environ, STALL=stall, MARKER=str(marker), PATH=f"{root}:/usr/bin:/bin")
                with subprocess.Popen([sys.executable, "-c", script, directory], env=env,
                                      cwd=Path(comparison.__file__).parent) as process:
                    try:
                        for _ in range(200):
                            if process.poll() is not None or (marker.exists() and marker.read_text().strip()):
                                break
                            time.sleep(0.02)
                        self.assertTrue(marker.exists())
                        pid = int(marker.read_text())
                        process.terminate()
                        self.assertEqual(process.wait(timeout=7), 128 + signal.SIGTERM)
                        with self.assertRaises(ProcessLookupError):
                            os.kill(pid, 0)
                        self.assertEqual(list(root.glob("tmp*")), [])
                    finally:
                        if process.poll() is None:
                            process.kill()


class HostEvidence(unittest.TestCase):
    def invoke(self, mode, verbose=False):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            # Synthetic Git responses keep fixture commits out of the contributor checkout.
            git = root / "git"
            git.write_text("#!/bin/sh\ncase $1 in rev-parse) echo " + "a" * 40 + " ;; status) echo dirty ;; esac\n")
            git.chmod(0o700)
            cc = root / "cc"
            cc.write_text("#!/bin/sh\necho 'Apple clang version 21.0.0 /private-marker/compiler'\n")
            cc.chmod(0o700)
            clang = root / "clang"
            clang.write_text("#!/bin/sh\necho 'clang version 19.1.2 /private-marker/arm'\n")
            clang.chmod(0o700)
            make = root / "make"
            make.write_text("""#!/bin/sh
echo private-marker
case "$1" in
check-arm-12) if [ "$MODE" = arm12 ]; then exit 2; fi; exit 0 ;;
test-arm-failure) if [ "$MODE" = missing_control ]; then exit 0; fi; n=1 ;;
check) n=4 ;;
check-offline) ;;
test-spring-controls)
    echo 'Ran 5 tests in 0.1s'
    echo OK
    exit 0 ;;
test-arm-spring)
    if [ "$MODE" = missing_spring ]; then exit 0; fi
    echo 'Ran 5 tests in 0.1s'
    if [ "$MODE" = skip_spring ]; then echo 'OK (skipped=1)'; else echo 'OK'; fi
    exit 0 ;;
test-sanitize) n=1 ;;
*) exit 0 ;;
esac
if [ "$1" = check-offline ]; then
    case "$MODE" in
    findings)
        echo "Finding #40, disconnect after update 1: unknown outcome conflicts with 'Nothing irreversible was done'."
        echo 'Finding #40, disconnect after update 2: help recommends restarting before verification.'
        echo 'Finding #40, disconnect after update 2: private-marker'
        echo 'Finding #40, disconnect after update 2: help recommends restarting before verification. private-marker' ;;
    lost) echo "$EVIDENCE"; exit 2 ;;
    fail) echo 'Ran 3 tests in 0.1s'; echo 'FAILED (failures=1, skipped=1)'; exit 2 ;;
    empty) exit 0 ;;

    truncated) echo 'Ran 1 test in 0.1s' ;;
    subtests) echo 'Ran 2 tests in 0.1s'; echo 'FAILED (failures=3)'; exit 2 ;;
    skip) echo 'Ran 1 test in 0.1s'; echo 'OK (skipped=1)'; exit 0 ;;
    esac
    echo "$EVIDENCE"
    exit 0
fi
while [ "$n" -gt 0 ]; do
    echo 'Ran 3 tests in 0.1s'
    if [ "$MODE" = host_skip ] && [ "$1" = check ] && [ "$n" = 3 ]; then
        echo 'OK (skipped=1)'
    elif [ "$1" = check ] && [ "$n" = 2 ]; then
        echo 'OK (skipped=1)'
        echo 'Host fixture skipped test_cli.TestCLI.test_selftest_command'
    else
        echo OK
    fi
    n=$((n-1))
done
""")
            make.chmod(0o700)
            result = subprocess.run([sys.executable, str(Path(__file__).with_name("verify.py").resolve())],
                                    cwd=root, env=dict(os.environ, PATH=temp + os.pathsep + os.environ["PATH"],
                                                       EVIDENCE=offline_output(mode), MODE=mode, VERBOSE=str(int(verbose))), capture_output=True, text=True)
            report = root / "developer/out/verification.json"
            self.assertNotIn("private-marker", report.read_text())
            self.assertEqual("private-marker" in result.stdout + result.stderr, verbose)
            self.assertIn("typecheck PASS", result.stdout)
            if mode == "findings":
                self.assertIn("help recommends restarting before verification", result.stdout)
            if mode == "lost":
                self.assertIn("Replay python3 -I tools/offline.py --faults 0 SEC", result.stdout)
            if mode == "ok":
                self.assertIn(f"check-offline PASS ({TOTAL} tests, 1 skipped)",
                              result.stdout)
            return result.returncode, json.loads(report.read_text())

    def test_comparison_checks_same_revision_and_all_evidence(self):
        from copy import deepcopy
        from compare_verification import compare

        _, local = self.invoke("ok")
        local["dirty"] = False
        hosted = deepcopy(local)
        hosted["compiler"] = "another compiler"
        hosted["checks"][0]["seconds"] = 100
        campaign = next(stage["campaign"] for stage in hosted["checks"] if "campaign" in stage)
        campaign["python"] = "another runtime"
        compare(local, hosted)
        for record, field, value in (
            (hosted, "revision", "b" * 40), (hosted, "dirty", True), (hosted, "passed", False),
            (hosted, "checks", hosted["checks"][:-1]), (campaign, "seeds", [1, 32]),
            (campaign, "source", "private-marker"), (campaign, "failures", 1),
            (hosted["checks"][1], "optional_skips", ["private-marker"]),
            (hosted["checks"][0], "evidence", "private-marker"),
            (hosted["checks"][0], "exit_code", 1),
        ):
            with self.subTest(field=field):
                previous = record[field]
                record[field] = value
                with self.assertRaises(ValueError) as error:
                    compare(local, hosted)
                self.assertNotIn("private-marker", str(error.exception))
                record[field] = previous

    def test_saved_report_rejects_a_new_run_attempt(self):
        from unittest.mock import patch
        import compare_verification as comparison

        _, report = self.invoke("ok")
        report["dirty"] = False
        pr = {"base": {"ref": "main", "sha": "base"}, "head": {"sha": "head"}}
        commit = {"parents": [pr["base"], pr["head"]], "tree": {"sha": "tree"}}

        def runs(attempt):
            return {"workflow_runs": [dict(id=100, head_sha="head", status="completed",
                                           conclusion="success", run_attempt=attempt)]}

        def download(*args, **kwargs):
            self.assertEqual(args[:4], ("gh", "run", "download", "100"))
            folder = Path(args[-1])
            folder.mkdir()
            (folder / "verification.json").write_text(json.dumps(report))

        with tempfile.TemporaryDirectory() as temp:
            local = Path(temp) / "local.json"
            local.write_text(json.dumps(report))
            with patch.object(comparison, "api", side_effect=[pr, runs(1), commit, pr, runs(2)]), \
                    patch.object(comparison, "command", download), self.assertRaisesRegex(ValueError, "checks changed"):
                comparison.check_pr(60, local)

    def test_ci_summary_requires_clean_matching_complete_results(self):
        import ci_summary
        from contextlib import redirect_stdout
        from io import StringIO

        _, report = self.invoke("ok")
        clean = dict(report, dirty=False)
        with redirect_stdout(output := StringIO()):
            for invalid in (report, dict(clean, revision="private-marker"), dict(clean, passed=False),
                            dict(clean, checks=report["checks"][:-1])):
                self.assertFalse(ci_summary.publish(invalid, "a" * 40))
            self.assertTrue(ci_summary.publish(clean, "a" * 40))
        self.assertNotIn("private-marker", output.getvalue())
        self.assertIn("check-offline", output.getvalue())
        self.assertIn("1 optional", output.getvalue())
        self.assertIn("unverified", output.getvalue())

    def test_replay_survives_quiet_failure(self):
        code, report = self.invoke("lost")
        self.assertNotEqual(code, 0)
        campaign = report["checks"][-1]["campaign"]
        self.assertEqual(campaign["replay"], "python3 -I tools/offline.py --faults 0 SEC")
        self.assertEqual(campaign["failure"], "lost-save")
        self.assertEqual(campaign["uncovered"], ["missing", "saved"])

    def test_partial_launcher_and_host_skip_fail(self):
        for mode in ("partial_launcher", "host_skip"):
            with self.subTest(mode=mode):
                code, report = self.invoke(mode)
                self.assertNotEqual(code, 0)
                self.assertFalse(report["passed"])

    def test_invalid_campaign_or_required_skip_fails(self):
        for mode in ("duplicate", "unsafe", "missing_campaign", "required_skip"):
            with self.subTest(mode=mode):
                code, report = self.invoke(mode)
                self.assertNotEqual(code, 0)
                self.assertFalse(report["passed"])

    def test_known_findings_survive_quiet_verification(self):
        code, report = self.invoke("findings")
        self.assertEqual(code, 0)
        self.assertTrue(report["passed"])
        step = next(c for c in report["checks"] if c["command"] == ["make", "check-offline"])
        self.assertEqual(step["unittest"]["passed"], TOTAL - 1)
        self.assertEqual(step["findings"], [
            {"issue": 40, "update": 1, "code": "irreversible-assurance"},
            {"issue": 40, "update": 2, "code": "restart-before-verification"},
        ])

    def test_failure_is_recorded(self):
        code, report = self.invoke("fail")
        self.assertNotEqual(code, 0)
        step = report["checks"][-1]
        self.assertEqual(step["exit_code"], 2)
        self.assertEqual(step["unittest"], dict(ran=3, passed=None, failure_events=1, skipped=1))

    def test_subtest_events_do_not_imply_failed_case_count(self):
        code, report = self.invoke("subtests")
        self.assertNotEqual(code, 0)
        self.assertEqual(report["checks"][-1]["unittest"],
                         dict(ran=2, passed=None, failure_events=3, skipped=0))

    def test_truncated_summary_invalidates_the_run(self):
        code, report = self.invoke("truncated")
        self.assertNotEqual(code, 0)
        self.assertFalse(report["passed"])

    def test_missing_lifecycle_summary_fails_verification(self):
        code, report = self.invoke("missing_lifecycle")
        self.assertNotEqual(code, 0)
        self.assertFalse(report["passed"])
        self.assertEqual(report["checks"][-1]["command"], ["make", "check-offline"])

    def test_empty_offline_output_is_not_evidence(self):
        code, report = self.invoke("empty")
        self.assertNotEqual(code, 0)
        self.assertFalse(report["passed"])

    def test_entirely_skipped_suite_fails(self):
        code, report = self.invoke("skip")
        self.assertNotEqual(code, 0)
        self.assertFalse(report["passed"])

    def test_arm_failure_keeps_independent_result(self):
        code, report = self.invoke("arm12")
        self.assertNotEqual(code, 0)
        self.assertFalse(report["passed"])
        self.assertEqual([(step["command"], step["passed"]) for step in report["checks"][2:]],
                         [(["make", "check-arm-12"], False), (["make", "check-arm-13"], True)])

    def test_missing_arm_control_summary_fails_verification(self):
        code, report = self.invoke("missing_control")
        self.assertNotEqual(code, 0)
        self.assertEqual(report["checks"][-1]["command"], ["make", "test-arm-failure"])
        self.assertFalse(report["passed"])

    def test_missing_emulation_summary_fails_verification(self):
        code, report = self.invoke("missing_spring")
        self.assertNotEqual(code, 0)
        self.assertEqual(report["checks"][-1]["command"], ["make", "test-arm-spring"])

    def test_skipped_spring_control_fails_verification(self):
        code, report = self.invoke("skip_spring")
        self.assertNotEqual(code, 0)
        self.assertEqual(report["checks"][-1]["evidence"], "unverified")

    def test_verbose_output_stays_out_of_report(self):
        code, report = self.invoke("ok", verbose=True)
        self.assertEqual(code, 0)
        self.assertTrue(report["passed"])

    def test_complete_run(self):
        code, report = self.invoke("ok")
        self.assertEqual(code, 0)
        self.assertEqual(report["compiler"], "Apple clang 21.0.0")
        self.assertEqual(report["arm_compiler"], "clang 19.1.2")
        self.assertTrue(report["dirty"])
        self.assertEqual(len(report["revision"]), 40)
        self.assertEqual(len(report["checks"]), 9)
        step = report["checks"][5]
        self.assertEqual(step["campaign"]["seeds"], [0, 31])
        self.assertEqual([b["suite"] for b in step["boundaries"] if b["skipped"]], ["test_flow"])
        self.assertEqual(report["checks"][5]["unittest"],
                         dict(ran=TOTAL, passed=TOTAL - 1,
                              failure_events=0, skipped=1))
