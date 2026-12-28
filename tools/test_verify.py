"""Exercise the host verification command without running any build or installer."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class HostEvidence(unittest.TestCase):
    def invoke(self, mode):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            # Synthetic Git responses keep fixture commits out of the contributor checkout.
            git = root / "git"
            git.write_text("#!/bin/sh\ncase $1 in rev-parse) echo " + "a" * 40 + " ;; status) echo dirty ;; esac\n")
            git.chmod(0o700)
            make = root / "make"
            make.write_text("""#!/bin/sh
echo private-marker
case "$1" in
check) n=4 ;;
check-offline) n=3 ;;
test-sanitize) n=1 ;;
*) exit 0 ;;
esac
if [ "$1" = check-offline ]; then
    case "$MODE" in
    fail) echo 'Ran 3 tests in 0.1s'; echo 'FAILED (failures=1, skipped=1)'; exit 2 ;;
    empty) exit 0 ;;
    skip) echo 'Ran 1 test in 0.1s'; echo 'OK (skipped=1)'; n=2 ;;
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
                                                       MODE=mode), capture_output=True, text=True)
            report = root / "developer/out/verification.json"
            self.assertNotIn("private-marker", report.read_text())
            return result.returncode, json.loads(report.read_text())

    def test_failure_is_recorded(self):
        code, report = self.invoke("fail")
        self.assertNotEqual(code, 0)
        step = report["checks"][-1]
        self.assertEqual(step["exit_code"], 2)
        self.assertEqual(step["unittest"], dict(passed=1, failed=1, skipped=1))

    def test_empty_offline_output_is_not_evidence(self):
        code, report = self.invoke("empty")
        self.assertNotEqual(code, 0)
        self.assertFalse(report["passed"])

    def test_entirely_skipped_suite_fails(self):
        code, report = self.invoke("skip")
        self.assertNotEqual(code, 0)
        self.assertFalse(report["passed"])

    def test_complete_run(self):
        code, report = self.invoke("ok")
        self.assertEqual(code, 0)
        self.assertTrue(report["dirty"])
        self.assertEqual(len(report["revision"]), 40)
        self.assertEqual(len(report["checks"]), 5)
        self.assertEqual(report["checks"][3]["unittest"], dict(passed=6, failed=0, skipped=3))
