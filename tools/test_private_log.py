"""Exercise the private log wrapper with inert local commands."""
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import tempfile
import time
import unittest

TEMP_ROOT = Path("/tmp").resolve()
WRAPPER = [sys.executable, "-I", str(Path(__file__).with_name("private_log.py"))]
PYTHON = [sys.executable, "-I", "-c"]


class PrivateLogTests(unittest.TestCase):
    def test_failure_returns_status_and_bounded_combined_tail(self):
        script = """
import sys
print("discard" + "x" * 20000, flush=True)
print(sys.argv[1], flush=True)
print("diagnostic", file=sys.stderr)
sys.exit(23)
"""
        result = subprocess.run([*WRAPPER, *PYTHON, script, "literal $arg"], capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 23, result.stderr)
        self.assertLessEqual(len(result.stdout), 8192)
        self.assertTrue(result.stdout.endswith(b"literal $arg\ndiagnostic\n"))
        log = Path(result.stderr.decode().strip())
        self.assertEqual(log.parent.parent, TEMP_ROOT)
        self.assertFalse(log.parent.exists())

    def test_interrupt_stops_command_and_removes_private_log(self):
        script = "import os,time; print(os.getpid(), flush=True); time.sleep(10)"
        with subprocess.Popen([*WRAPPER, *PYTHON, script], start_new_session=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
            assert process.stderr is not None
            try:
                self.assertTrue(select.select([process.stderr], [], [], 5)[0])
                log = Path(process.stderr.readline().decode().strip())
                self.assertEqual(log.parent.parent, TEMP_ROOT)
                self.assertEqual(log.parent.stat().st_mode & 0o777, 0o700)
                self.assertEqual(log.stat().st_mode & 0o777, 0o600)
                for _ in range(100):
                    if log.read_text().endswith("\n"):
                        break
                    time.sleep(0.02)
                pid = int(log.read_text())
                process.send_signal(signal.SIGTERM)
                process.communicate(timeout=5)
                self.assertEqual(process.returncode, 128 + signal.SIGTERM)
                self.assertFalse(log.parent.exists())
                with self.assertRaises(ProcessLookupError):
                    os.kill(pid, 0)
            finally:
                if process.poll() is None:
                    process.terminate()

    def test_success_uses_fresh_storage_even_with_a_tmpdir_override(self):
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as override:
            logs = []
            for _ in range(2):
                result = subprocess.run([*WRAPPER, *PYTHON, 'print("ok")'], env=dict(os.environ, TMPDIR=override),
                                        capture_output=True, timeout=10, check=True)
                self.assertEqual(result.stdout, b"ok\n")
                log = Path(result.stderr.decode().strip())
                self.assertEqual(log.parent.parent, TEMP_ROOT)
                self.assertFalse(log.parent.exists())
                logs.append(log.parent)
            self.assertNotEqual(logs[0], logs[1])

    def test_session_shares_fresh_private_storage_and_propagates_status(self):
        script = """
set -eu
printf '%s\\n' "$SYSTEM85_SESSION"
printf '%s' "$1" > "$SYSTEM85_SESSION/brief"
cat "$SYSTEM85_SESSION/brief"
exit "$2"
"""
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as override:
            sessions = set()
            for status in (0, 23):
                result = subprocess.run(
                    [*WRAPPER, "--session", "/bin/sh", "-c", script, "sh", "literal $arg", str(status)],
                    env=dict(os.environ, TMPDIR=override, SYSTEM85_SESSION=override),
                    capture_output=True, timeout=10)
                self.assertEqual(result.returncode, status, result.stderr)
                path, data = result.stdout.decode().splitlines()
                self.assertEqual(data, "literal $arg")
                directory = Path(path)
                self.assertEqual(directory.parent, TEMP_ROOT)
                self.assertFalse(directory.exists())
                sessions.add(directory)
            self.assertEqual(len(sessions), 2)

    def test_session_interrupt_removes_directory_and_stops_child(self):
        script = """
import os, time
print(os.environ["SYSTEM85_SESSION"], os.getpid(), flush=True)
time.sleep(10)
"""
        # Keep the shell alive to reap its foreground worker on group termination.
        shell = 'trap "exit 143" TERM; "$@"; exit 0'
        command = [*WRAPPER, "--session", "/bin/sh", "-c", shell, "sh", *PYTHON, script]
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
            assert process.stdout is not None
            try:
                self.assertTrue(select.select([process.stdout], [], [], 5)[0])
                path, pid = process.stdout.readline().decode().split()
                directory = Path(path)
                self.assertEqual(directory.parent, TEMP_ROOT)
                self.assertEqual(directory.stat().st_mode & 0o777, 0o700)
                process.terminate()
                self.assertEqual(process.wait(timeout=5), 128 + signal.SIGTERM)
                self.assertFalse(directory.exists())
                with self.assertRaises(ProcessLookupError):
                    os.kill(int(pid), 0)
            finally:
                if process.poll() is None:
                    process.terminate()
