"""Exercise the host verification command without running any build or installer."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify import OFFLINE_SUMMARIES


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
check-offline) n=$OFFLINE_SUMMARIES ;;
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
    fail) echo 'Ran 3 tests in 0.1s'; echo 'FAILED (failures=1, skipped=1)'; exit 2 ;;
    empty) exit 0 ;;
    missing_lifecycle) n=$((OFFLINE_SUMMARIES - 1)) ;;
    truncated) echo 'Ran 1 test in 0.1s' ;;
    subtests) echo 'Ran 2 tests in 0.1s'; echo 'FAILED (failures=3)'; exit 2 ;;
    skip) echo 'Ran 1 test in 0.1s'; echo 'OK (skipped=1)'; n=$((n-1)) ;;
    esac
fi
while [ "$n" -gt 0 ]; do
    echo 'Ran 3 tests in 0.1s'
    echo 'OK (skipped=1)'
    n=$((n-1))
done
""")
            make.chmod(0o700)
            result = subprocess.run([sys.executable, str(Path(__file__).with_name("verify.py").resolve())],
                                    cwd=root, env=dict(os.environ, PATH=temp + os.pathsep + os.environ["PATH"],
                                                       OFFLINE_SUMMARIES=str(OFFLINE_SUMMARIES),
                                                       MODE=mode, VERBOSE=str(int(verbose))), capture_output=True, text=True)
            report = root / "developer/out/verification.json"
            self.assertNotIn("private-marker", report.read_text())
            self.assertEqual("private-marker" in result.stdout + result.stderr, verbose)
            self.assertIn("typecheck PASS", result.stdout)
            if mode == "findings":
                self.assertIn("help recommends restarting before verification", result.stdout)
            if mode == "ok":
                self.assertIn(f"check-offline PASS ({3 * OFFLINE_SUMMARIES} tests, {OFFLINE_SUMMARIES} skipped)",
                              result.stdout)
            return result.returncode, json.loads(report.read_text())

    def test_known_findings_survive_quiet_verification(self):
        code, report = self.invoke("findings")
        self.assertEqual(code, 0)
        self.assertTrue(report["passed"])
        step = next(c for c in report["checks"] if c["command"] == ["make", "check-offline"])
        self.assertEqual(step["unittest"]["passed"], 2 * OFFLINE_SUMMARIES)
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
        self.assertEqual(report["checks"][5]["unittest"],
                         dict(ran=3 * OFFLINE_SUMMARIES, passed=2 * OFFLINE_SUMMARIES,
                              failure_events=0, skipped=OFFLINE_SUMMARIES))
