"""Exercise spring entry points in a disposable local checkout."""
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spring_config import WORKFLOW_TESTS
from test_verify import offline_output

TEMP_ROOT = "/private/tmp"
ROOT = Path(__file__).resolve().parents[1]


class SpringWorkflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=TEMP_ROOT)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.env = {k: v for k, v in os.environ.items() if k not in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL")}
        shutil.copy(ROOT / "Makefile", self.root)

    def test_missing_dependencies_stop_typecheck(self):
        result = subprocess.run(["make", "typecheck"], cwd=self.root, env=self.env,
                                capture_output=True, text=True, timeout=20)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("make setup-spring", result.stdout + result.stderr)

    def prepare(self):
        for name in ("tools/offline.py", "tools/offline.sb", "tools/check_arm.py",
                     "tools/arm_spring.py", "tools/spring_config.py", "tools/verify.py",
                     "tools/test_spring_workflow.py", "tools/test_verify.py",
                     "installer/tests/offline_config.py", "installer/tests/offline_suite.py", "developer/test/ui/spring.c"):
            dest = self.root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / name, dest)
        for name in ("developer/src", "developer/sdk", "developer/out/spring-deps"):
            shutil.copytree(ROOT / name, self.root / name, ignore=shutil.ignore_patterns("*.a", "__pycache__"))

    def test_standalone_rejects_skipped_control(self):
        self.prepare()
        script = self.root / "tools/arm_spring.py"
        source = script.read_text()
        script.write_text(source.replace("    def test_return(",
                                         '    @unittest.skip("forced skip")\n    def test_return('))
        result = subprocess.run(["make", "test-arm-spring"], cwd=self.root, env=self.env,
                                capture_output=True, text=True, timeout=30)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("OK (skipped=1)", result.stderr)
        self.assertIn("without skips", result.stderr)

    def executable(self, name, body):
        path = self.root / name
        path.write_text("#!/bin/sh\n" + body)
        path.chmod(0o700)

    def test_interrupt_compiler_tree(self):
        self.prepare_reporter()
        self.executable("clang", """
if [ "$1" = --version ]; then exec /usr/bin/clang "$@"; fi
for output do :; done
sleep 15 &
echo "$! ${output%/work/*}" > ready
wait
""")
        self.interrupt_reporter()

    def test_interrupt_workflow_runner(self):
        self.prepare_reporter()
        # Stop the outer reporter while a nested fixture is preparing its host build.
        self.env["WORKFLOW_CONTROL"] = str(self.root)
        self.executable("cc", """
if [ "$1" = --version ]; then exec /usr/bin/cc "$@"; fi
echo "$$ $PWD" > "$WORKFLOW_CONTROL/ready"
exec sleep 15
""")
        self.interrupt_reporter()

    def prepare_reporter(self):
        self.prepare()
        self.env["PATH"] = str(self.root) + os.pathsep + self.env["PATH"]
        self.executable("git", "echo fixture\n")
        self.env["EVIDENCE"] = offline_output()
        # Use real Make at the outer and spring boundaries. Stand in for earlier checks.
        self.executable("make", """
case "$1" in
    test-arm-spring)
        if [ "$WORKFLOW_CONTROL" = "$PWD" ]; then
            echo 'Ran 5 tests in 0.1s'
            echo OK
            exit 0
        fi
        echo "$PPID" > reporter
        exec /usr/bin/make "$@" ;;
    test-spring-controls)
        echo "$PPID" > reporter
        exec python3 -I tools/test_spring_workflow.py SpringWorkflow.test_interrupt_compiler_tree ;;
    check) n=4 ;;
    check-offline) echo "$EVIDENCE"; exit 0 ;;
    test-arm-failure) n=1 ;;
    *) exit 0 ;;
esac
while [ "$n" -gt 0 ]; do
    echo 'Ran 1 test in 0.1s'
    echo OK
    n=$((n-1))
done
""")

    def test_interrupt_reporter_during_sandbox(self):
        self.prepare_reporter()
        self.executable("clang", """
if [ "$1" = --version ]; then exec /usr/bin/clang "$@"; fi
for output do :; done
case "$output" in
    */work/ui13.o) echo "${output%/work/*}" > workspace ;;
esac
exec /usr/bin/clang "$@"
""")
        (self.root / "tools/arm_spring.py").write_text("""
from offline_suite import probe
from pathlib import Path
import os, time
probe()
Path("ready").write_text(f"{os.getpid()} {Path.cwd().parent}\\n")
time.sleep(15)
""")
        self.interrupt_reporter()

    def interrupt_reporter(self):
        report = self.root / "developer/out/verification.json"
        report.write_text('{"passed":true}')
        # Waiting for readiness must not block a verbose child on an undrained pipe.
        with tempfile.TemporaryFile(dir=self.root) as log, subprocess.Popen(
                ["/usr/bin/make", "verify"], cwd=self.root, env=self.env,
                start_new_session=True, stdout=log, stderr=subprocess.STDOUT) as process:
            marker = self.root / "ready"
            try:
                for _ in range(200):
                    if (self.root / "workspace").exists():
                        marker = Path((self.root / "workspace").read_text().strip()) / "work/ready"
                    if marker.exists() and marker.read_text().endswith("\n"):
                        break
                    if process.poll() is not None:
                        log.seek(max(0, log.tell() - 500))
                        self.fail(log.read())
                    time.sleep(0.05)
                child, workspace = marker.read_text().split()
                self.assertTrue(Path(workspace).is_dir())
            finally:
                if (self.root / "reporter").exists() and process.poll() is None:
                    os.kill(int((self.root / "reporter").read_text()), signal.SIGTERM)
                else:
                    process.send_signal(signal.SIGTERM)
            process.wait(timeout=5)
            self.assertNotEqual(process.returncode, 0)
            self.assertFalse(report.exists())
            self.assertFalse(Path(workspace).exists(), workspace)
            for _ in range(100):
                try:
                    os.kill(int(child), 0)
                except ProcessLookupError:
                    return
                time.sleep(0.01)
            self.fail("Child survived cancellation")


if __name__ == "__main__":
    # SIGTERM normally skips unittest cleanup. Unwind the suite-owned directory
    # even if the signal arrives during setUp or while copying the dependencies.
    for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(sig, signal.default_int_handler)
    with tempfile.TemporaryDirectory(dir="/private/tmp") as session:
        TEMP_ROOT = session
        result = unittest.main(exit=False).result
    if not result.wasSuccessful() or result.testsRun != WORKFLOW_TESTS or result.skipped:
        raise SystemExit(f"Expected {WORKFLOW_TESTS} passing workflow tests without skips")
