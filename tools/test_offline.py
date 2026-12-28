"""Exercise the real launcher in a disposable checkout."""
import os
from pathlib import Path
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

TOOLS = Path(__file__).resolve().parent
SCENARIO = """
import os, subprocess, sys
from pathlib import Path
from probes import probe
probe()
print(Path(os.environ['TMPDIR']).parent, flush=True)
"""
INTERRUPT = """
subprocess.run([sys.argv[1], '-c', 'import os,time; print(os.getpid(), flush=True); time.sleep(30)'])
"""


class OfflineLauncher(unittest.TestCase):
    def setUp(self):
        checkout = tempfile.TemporaryDirectory(dir="/private/tmp")
        self.addCleanup(checkout.cleanup)
        root = Path(checkout.name)
        tools = root / "tools"
        tools.mkdir()
        tests = root / "installer/tests"
        tests.mkdir(parents=True)
        shutil.copy(TOOLS / "offline.py", tools)
        shutil.copy(TOOLS.parent / "installer/tests/offline_suite.py", tests / "probes.py")
        self.profile = tools / "offline.sb"
        self.script = tests / "offline_suite.py"
        self.script.write_text(SCENARIO)
        self.command = [sys.executable, "-I", str(tools / "offline.py")]
        self.env = dict(os.environ, GX80_REPO=str(root), GX80_LIBUSB=str(root / "usb"),
                        GX80_WORKDIR=str(root), GX80_DATADIR=str(root), GX80_BACKUPDIR=str(root))

    def prepare_lifecycle(self):
        root = self.profile.parents[1]
        shutil.copy(TOOLS.parent / "Makefile", root)
        shutil.copy(TOOLS / "offline.sb", self.profile)
        installer = TOOLS.parent / "installer"
        shutil.copytree(installer / "gx80inst", root / "installer/gx80inst",
                        ignore=shutil.ignore_patterns("__pycache__"))
        for name in ("offline_config", "offline_suite", "offline_engine", "offline_lifecycle", "virtual_camera"):
            shutil.copy(installer / "tests" / f"{name}.py", self.script.parent)

    def test_focused_target_runs_only_lifecycle_after_probes(self):
        self.prepare_lifecycle()
        result = subprocess.run(["make", "test-lifecycle"], cwd=self.profile.parents[1],
                                env={k: v for k, v in self.env.items()
                                     if k not in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL")},
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Offline isolation probes passed (parent and child)", result.stdout)
        self.assertIn("Virtual camera initial", result.stdout)
        self.assertEqual(result.stderr.count("Ran "), 1)
        self.assertNotIn("test_flow.", result.stderr)
        self.assertNotIn("test_engine.", result.stderr)

    def test_replay_guard_is_checked_independently_of_unittest(self):
        self.prepare_lifecycle()
        model = self.script.with_name("virtual_camera.py")
        model.write_text(model.read_text().replace("    require_isolation()\n", ""))
        result = subprocess.run([*self.command, "--lifecycle"], env=self.env,
                                capture_output=True, text=True, timeout=30)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Direct replay did not refuse", result.stderr)
        self.assertNotIn("Virtual camera initial", result.stdout)

    def test_missing_profile_stops_before_scenario(self):
        self.script.write_text("print('started')")
        result = subprocess.run(self.command, env=self.env, capture_output=True, text=True, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Offline sandbox profile unavailable", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_probe_rejects_readable_synthetic_disk(self):
        # Only the inert checkout gets a grant to this single temporary marker.
        policy = (TOOLS / "offline.sb").read_text()
        self.profile.write_text(policy + '(allow file-read* (literal (param "DISK_MARKER")))\n')
        result = subprocess.run(self.command, env=self.env, capture_output=True, text=True, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Isolation failure: sibling file accessible", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_success_removes_workspace(self):
        shutil.copy(TOOLS / "offline.sb", self.profile)
        result = subprocess.run(self.command, env=self.env, check=True, stdout=subprocess.PIPE,
                                text=True, timeout=10)
        root = Path(result.stdout.strip())
        self.assertEqual(root.parent, Path("/private/tmp"))
        self.assertFalse(root.exists())

    def test_interrupt_removes_workspace_and_stops_child(self):
        for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
            with self.subTest(signal=sig):
                self.check_interrupt(sig)

    def test_repeated_signal_does_not_interrupt_cleanup(self):
        # Make may forward a signal already delivered to the process group.
        launcher = self.profile.with_name("offline.py")
        kill = "os.killpg(process.pid, signal.SIGKILL)"
        source = launcher.read_text()
        self.assertIn(kill, source)
        launcher.write_text(source.replace(kill, kill + "\n            os.kill(os.getpid(), signal.SIGTERM)"))
        self.check_interrupt(signal.SIGINT)

    def check_interrupt(self, sig):
        shutil.copy(TOOLS / "offline.sb", self.profile)
        self.script.write_text(SCENARIO + INTERRUPT)
        with subprocess.Popen(self.command, env=self.env, stdout=subprocess.PIPE, bufsize=0) as process:
            assert process.stdout is not None
            try:
                self.assertTrue(select.select([process.stdout], [], [], 10)[0])
                root = Path(process.stdout.readline().decode().strip())
                self.assertTrue(root.is_dir())
                self.assertTrue(select.select([process.stdout], [], [], 10)[0])
                child = int(process.stdout.readline())
            finally:
                process.send_signal(sig)
            # EOF also requires the child to close its inherited pipe.
            process.communicate(timeout=10)
            self.assertEqual(process.returncode, 128 + sig)
            self.assertFalse(root.exists())
            # The OS may still be reaping the orphan after pipe closure.
            for _ in range(100):
                try:
                    os.kill(child, 0)
                except ProcessLookupError:
                    return
                time.sleep(0.01)
            self.fail("Isolated child survived interruption")


if __name__ == "__main__":
    unittest.main()
