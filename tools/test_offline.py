"""Exercise the real launcher in a disposable checkout."""
from contextlib import suppress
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

TEMP_ROOT = "/private/tmp"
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
        checkout = tempfile.TemporaryDirectory(dir=TEMP_ROOT)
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
        self.env = {k: v for k, v in os.environ.items() if k not in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL")}
        self.env.update(GX80_REPO=str(root), GX80_LIBUSB=str(root / "usb"), GX80_WORKDIR=str(root),
                        GX80_DATADIR=str(root), GX80_BACKUPDIR=str(root))

    def run_control(self, command, timeout=30):
        with subprocess.Popen(command, cwd=self.profile.parents[1], env=self.env, start_new_session=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as process:
            try:
                stdout, stderr = process.communicate(timeout=timeout)
            except BaseException:
                # Allow the launcher to reap its separate sandbox session before escalation.
                with suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.communicate(timeout=3)
                except subprocess.TimeoutExpired:
                    with suppress(ProcessLookupError):
                        os.killpg(process.pid, signal.SIGKILL)
                raise
            return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)

    def prepare_checkout(self):
        root = self.profile.parents[1]
        shutil.copy(TOOLS.parent / "Makefile", root)
        shutil.copy(TOOLS / "offline.sb", self.profile)
        installer = TOOLS.parent / "installer"
        package = installer / "gx80inst"
        self.assertFalse(package.is_symlink())
        destination = root / "installer/gx80inst"
        destination.mkdir()
        for source in package.glob("*.py"):
            shutil.copy(source, destination, follow_symlinks=False)
        sys.path.insert(0, str(installer / "tests"))
        try:
            from offline_config import OFFLINE_MODULES
        finally:
            sys.path.pop(0)
        for name in ("offline_config", "offline_suite", "offline_engine", "virtual_camera", *OFFLINE_MODULES):
            source = installer / "tests" / f"{name}.py"
            self.assertFalse(source.is_symlink())
            shutil.copy(source, self.script.parent)

    def prepare_installer(self, *, flow="TestLock.test_second_window_blocked",
                          engine="TestEngineProtocol.test_stdout_is_only_protocol",
                          interruption="Interruptions.test_cancel_before_update"):
        self.prepare_checkout()
        source = TOOLS.parent / "installer"
        for name in ("tests/helpers.py", "data/targets.json", "project/loader/payload_a.bin"):
            target = self.script.parent.parent / name
            target.parent.mkdir(parents=True, exist_ok=True)
            self.assertFalse((source / name).is_symlink())
            shutil.copy(source / name, target)

        # Keep discovery and the full inventory audit. Only this disposable copy
        # runs one case per installer module after the audit, inside the probes.
        cases = {"test_flow": flow, "test_engine": engine, "offline_interruptions": interruption}
        script = self.script.read_text()
        marker = "            result = unittest.TextTestRunner"
        self.assertEqual(script.count(marker), 1)
        focus = f"""            selected = {cases!r}.get(module)
            if selected:
                suite = unittest.defaultTestLoader.loadTestsFromName(module + "." + selected)
"""
        self.script.write_text(script.replace(marker, focus + marker))

    def test_partial_launcher_skip_fails(self):
        runner = self.profile.with_name("test_offline.py")
        source = Path(__file__).read_text()
        marker = "\n    def test_probe_rejects_readable_synthetic_disk("
        self.assertIn(marker, source)
        runner.write_text(source.replace(marker, '\n    @unittest.skip("forced skip")' + marker, 1))
        result = self.run_control([sys.executable, "-I", str(runner),
                                   "OfflineLauncher.test_missing_profile_stops_before_scenario",
                                   "OfflineLauncher.test_probe_rejects_readable_synthetic_disk"])
        self.assertIn("OK (skipped=1)", result.stderr)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Required launcher controls skipped", result.stderr)

    def test_installer_target_runs_installer_suites_after_probes(self):
        self.prepare_installer(flow="Leak.test_execution")
        # Leak at import and execution in this disposable checkout only.
        with self.script.with_name("test_flow.py").open("a") as stream:
            stream.write("""
os.environ["GX80_IMPORT_LEAK"] = "synthetic"

class Leak(unittest.TestCase):
    def test_execution(self):
        self.assertEqual(os.environ["GX80_IMPORT_LEAK"], "synthetic")
        os.environ["EXECUTION_LEAK"] = "synthetic"
""")
        with self.script.with_name("test_engine.py").open("a") as stream:
            stream.write("""
if "GX80_IMPORT_LEAK" in os.environ or "EXECUTION_LEAK" in os.environ:
    raise RuntimeError("Leaked suite environment")
""")
        result = self.run_control(["make", "test-installer"], timeout=90)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Offline isolation probes passed (parent and child)", result.stdout)
        self.assertNotIn("Virtual camera initial", result.stdout)
        self.assertIn("test_flow.Leak.test_execution", result.stderr)
        self.assertEqual(result.stderr.count("Ran 1 test in "), 3)
        self.assertIn("test_flow:", result.stdout)
        self.assertIn("test_engine:", result.stdout)
        self.assertIn("offline_interruptions:", result.stdout)
        self.assertNotIn("offline_lifecycle.", result.stderr)

    def test_lifecycle_check_stops_at_first_failure(self):
        self.prepare_checkout()
        with (self.profile.parents[1] / "Makefile").open("a") as stream:
            stream.write("""
typecheck:
\t@echo checking
\t@exit $(TYPE_STATUS)
test-lifecycle:
\t@echo replaying
\t@exit $(REPLAY_STATUS)
""")
        for check, replay in ((1, 0), (0, 1), (0, 0)):
            with self.subTest(typecheck=check, replay=replay):
                result = self.run_control(["make", "-j2", "check-lifecycle",
                                           f"TYPE_STATUS={check}", f"REPLAY_STATUS={replay}"])
                self.assertEqual(result.returncode == 0, check == replay == 0, result.stderr)
                steps = [line for line in result.stdout.splitlines() if line in ("checking", "replaying")]
                self.assertEqual(steps, ["checking"] if check else ["checking", "replaying"])

    def test_missing_profile_case_fails_before_replay(self):
        self.prepare_checkout()
        lifecycle = self.script.with_name("offline_lifecycle.py")
        name = "test_incomplete_or_conflicting_evidence_refuses_replay"
        lifecycle.write_text(lifecycle.read_text().replace(f"def {name}(", "def omitted("))
        result = self.run_control(["make", "test-lifecycle"])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"Missing audited cases: offline_lifecycle.Lifecycle.{name}", result.stderr)
        self.assertNotIn("Virtual camera initial", result.stdout)

    def test_missing_engine_case_fails_runner(self):
        self.prepare_installer(engine="TestEngineStops.test_cancel_stops_at_the_next_question")
        engine = self.script.with_name("test_engine.py")
        engine.write_text(engine.read_text().replace("def test_stdout_is_only_protocol(", "def omitted("))
        result = self.run_control(self.command)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Missing audited cases: test_engine.TestEngineProtocol.test_stdout_is_only_protocol", result.stderr)

    def test_expected_failure_cannot_count_as_a_pass(self):
        self.prepare_installer(flow="PlantedFailure.test_failure")
        with self.script.with_name("test_flow.py").open("a") as stream:
            stream.write("""
class PlantedFailure(unittest.TestCase):
    @unittest.expectedFailure
    def test_failure(self):
        self.fail("controlled failure")
""")
        result = self.run_control(self.command, timeout=90)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Expected failures: test_flow.PlantedFailure.test_failure", result.stderr)
        self.assertNotIn("test_flow:", result.stdout)

    def test_focused_interruptions_after_probes(self):
        self.prepare_installer()
        result = self.run_control(["make", "test-interruptions"], timeout=90)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Offline isolation probes passed (parent and child)", result.stdout)
        self.assertIn("offline_interruptions:", result.stdout)
        self.assertEqual(result.stderr.count("Ran "), 1)
        self.assertIn("Ran 1 test in ", result.stderr)
        self.assertNotIn("test_flow.", result.stderr)
        self.assertNotIn("test_engine.", result.stderr)
        self.assertNotIn("offline_lifecycle.", result.stderr)

    def test_fault_replay_bounds_and_coverage(self):
        self.prepare_checkout()
        command = [*self.command, "--faults", "41"]
        result = self.run_control([*command, "FSECXDERP"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("scenarios=1 failures=0", result.stdout)
        self.assertIn("uncovered=corrupt,missing,read-only,saved,stock", result.stdout)
        for args in (["4096"], ["0", "S" * 49], ["0", "private-value"]):
            invalid = self.run_control([*self.command, "--faults", *args])
            self.assertNotEqual(invalid.returncode, 0)
            self.assertNotIn("private-value", invalid.stdout + invalid.stderr)

    def test_false_save_does_not_count_as_coverage(self):
        self.prepare_checkout()
        model = self.script.with_name("virtual_camera.py")
        source = model.read_text()
        for trace, outcome, failure in (("D", "disconnected", "connection"),
                                        ("DR", "connected", "connection"),
                                        ("M", "removed", "storage"),
                                        ("MW", "replaced", "storage")):
            with self.subTest(outcome=outcome):
                model.write_text(source.replace(f'"{outcome}"', '"saved"'))
                result = self.run_control([*self.command, "--faults", "0", trace])
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f"failure={failure}", result.stdout)
                self.assertIn(",saved,", result.stdout)

    def test_seeded_lost_save_replays(self):
        self.prepare_checkout()
        model = self.script.with_name("virtual_camera.py")
        model.write_text(model.read_text().replace("card=saved", "card=card"))
        command = [*self.command, "--faults"]
        result = self.run_control(command)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("failure=lost-save", result.stdout)
        self.assertIn("minimal=SEC", result.stdout)
        record = next(line for line in result.stdout.splitlines() if line.startswith("Fault "))
        environment = next(line for line in result.stdout.splitlines() if line.startswith("Campaign "))
        sys.path.insert(0, str(TOOLS))
        try:
            from verify import campaign_record
        finally:
            sys.path.pop(0)
        summary = next(line for line in result.stdout.splitlines() if line.startswith("Faults "))
        evidence = campaign_record([environment, record, summary])
        if evidence is None:
            self.fail("Planted failure lost its replay evidence")
        replay = evidence["replay"].split()
        self.assertEqual(replay[:4], ["python3", "-I", "tools/offline.py", "--faults"])
        for args in ([str(evidence["seed"])], replay[4:]):
            again = self.run_control([*command, *args])
            self.assertNotEqual(again.returncode, 0)
            self.assertIn(record, again.stdout)
            self.assertIn(environment, again.stdout)

    def test_blind_retry_fails_runner(self):
        self.prepare_installer(interruption="Interruptions.test_power_loss")
        bootstrap = self.script.with_name("offline_engine.py")
        marker = '"weird" if state == "unknown"'
        source = bootstrap.read_text()
        self.assertIn(marker, source)
        bootstrap.write_text(source.replace(marker, '"stock" if state == "unknown"'))
        result = self.run_control(["make", "test-interruptions"], timeout=90)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("FAIL: test_power_loss", result.stderr)
        self.assertIn("Blind retry after an uncertain rewrite", result.stderr)
        self.assertIn("offline_interruptions failed", result.stderr)

    def test_ignored_cancel_fails_on_the_next_prompt(self):
        self.prepare_installer(engine="TestEngineStops.test_cancel_stops_at_the_next_question")
        bootstrap = self.script.with_name("offline_engine.py")
        # Only in the temporary demo, treat the first cancel as Continue.
        marker = 'if __name__ == "__main__":'
        source = bootstrap.read_text()
        self.assertIn(marker, source)
        bootstrap.write_text(source.replace(marker, """
from gx80inst.engine import EngineUI

deliver = EngineUI.deliver

def ignore_once(ui, message):
    if message.get("t") == "cancel":
        EngineUI.deliver = deliver
        message = {"t": "reply", "id": ui._pending, "value": "primary"}
    deliver(ui, message)

EngineUI.deliver = ignore_once
""" + marker))
        result = self.run_control([*self.command, "--installer"], timeout=90)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("FAIL: test_cancel_stops_at_the_next_question", result.stderr)
        self.assertIn("Engine prompted again after cancellation", result.stderr)
        self.assertIn("test_engine failed", result.stderr)

    def test_trailing_engine_output_fails_runner_and_cleans_up(self):
        self.prepare_installer(engine="TestEngineStops.test_low_battery_refuses_before_update")
        bootstrap = self.script.with_name("offline_engine.py")
        # Corrupt just the low-battery reply after the terminal JSON message.
        bootstrap.write_text("""
import atexit, os, sys
if "lowbatt" in sys.argv:
    atexit.register(print, "unexpected trailer", file=sys.__stdout__, flush=True)
    from pathlib import Path
    (Path(os.environ["TMPDIR"]) / "child").write_text(str(os.getpid()))
""" + bootstrap.read_text())
        engine = self.script.with_name("test_engine.py")
        with engine.open("a") as stream:
            stream.write("""
def report_child():
    root = Path(os.environ["TMPDIR"])
    print("Engine child", (root / "child").read_text(), root.parent, flush=True)

import atexit
atexit.register(report_child)
""")
        result = self.run_control(self.command, timeout=90)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("test_engine failed", result.stderr)
        self.assertIn("FAIL: test_low_battery_refuses_before_update", result.stderr)
        self.assertIn("Unexpected engine output after done", result.stderr)
        marker = next(line for line in result.stdout.splitlines() if line.startswith("Engine child "))
        _, _, pid, workspace = marker.split()
        self.assert_child_gone(int(pid))
        self.assertEqual(Path(workspace).parent, Path("/private/tmp"))
        self.assertFalse(Path(workspace).exists())

    def test_focused_target_runs_only_lifecycle_after_probes(self):
        self.prepare_checkout()
        result = self.run_control(["make", "test-lifecycle"])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Offline isolation probes passed (parent and child)", result.stdout)
        self.assertIn("Virtual camera initial", result.stdout)
        self.assertEqual(result.stderr.count("Ran "), 1)
        self.assertNotIn("test_flow.", result.stderr)
        self.assertNotIn("test_engine.", result.stderr)

    def test_replay_guard_is_checked_independently_of_unittest(self):
        self.prepare_checkout()
        model = self.script.with_name("virtual_camera.py")
        model.write_text(model.read_text().replace("    require_isolation()\n", ""))
        result = self.run_control([*self.command, "--lifecycle"])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Direct replay did not refuse", result.stderr)
        self.assertNotIn("Virtual camera initial", result.stdout)

    def test_stalled_lifecycle_controls_reap_sandbox(self):
        self.prepare_checkout()
        self.script.write_text(SCENARIO + INTERRUPT)
        for command in (["make", "test-lifecycle"], [*self.command, "--lifecycle"]):
            with self.subTest(command=command):
                with self.assertRaises(subprocess.TimeoutExpired) as caught:
                    self.run_control(command, timeout=2)
                output = caught.exception.stdout
                assert output is not None
                workspace, pid = output.decode().splitlines()[-2:]
                self.assertEqual(Path(workspace).parent, Path("/private/tmp"))
                self.assertFalse(Path(workspace).exists())
                self.assert_child_gone(int(pid))

    def test_missing_profile_stops_before_scenario(self):
        self.script.write_text("print('started')")
        result = self.run_control(self.command, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Offline sandbox profile unavailable", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_probe_rejects_readable_synthetic_disk(self):
        # Only the inert checkout gets a grant to this single temporary marker.
        policy = (TOOLS / "offline.sb").read_text()
        self.profile.write_text(policy + '(allow file-read* (literal (param "DISK_MARKER")))\n')
        result = self.run_control(self.command, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Isolation failure: sibling file accessible", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_success_removes_workspace(self):
        shutil.copy(TOOLS / "offline.sb", self.profile)
        result = self.run_control(self.command, timeout=10)
        result.check_returncode()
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
            self.assert_child_gone(child)

    def assert_child_gone(self, child):
        # The OS may still be reaping the orphan after pipe closure.
        for _ in range(100):
            try:
                os.kill(child, 0)
            except ProcessLookupError:
                return
            time.sleep(0.01)
        self.fail("Isolated child survived interruption")


if __name__ == "__main__":
    # Unwind the disposable checkouts even if Make cancels during fixture setup.
    def cancel(signum, frame):
        for sig in signals:
            signal.signal(sig, signal.SIG_IGN)
        raise KeyboardInterrupt

    signals = (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)
    for sig in signals:
        signal.signal(sig, cancel)
    with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as session:
        TEMP_ROOT = session
        result = unittest.main(exit=False).result
    if result.skipped:
        raise SystemExit(f"Required launcher controls skipped: {[case.id() for case, _ in result.skipped]}")
    if not result.testsRun or not result.wasSuccessful() or result.expectedFailures:
        raise SystemExit("Required launcher controls failed or missing")
