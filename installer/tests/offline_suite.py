"""Entry point for the isolated test process and its child probe."""
import ctypes
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch


def probe_library_search(work):
    """Run real lookup with synthetic candidates and a file detector instead of dlopen."""
    from unittest.mock import Mock
    import ctypes.util
    from gx80inst import paths, usbshim

    marker = work.parent / "dev/rdisk-synthetic"
    override = str(work.parent / "Volumes/Synthetic")
    fallback = Mock()
    fallback.get_library_path.return_value = str(work / "escape")
    opened = []
    denied = set()

    def detect(path):
        try:
            with open(path, "rb"):
                opened.append(path)
        except PermissionError:
            denied.add(path)
            raise
        return Mock()

    # Run in the short-lived child only. usbshim installs a process-wide resolver.
    with (patch.object(ctypes.util, "find_library", return_value=str(marker)),
          patch.object(ctypes, "CDLL", detect),
          patch.object(paths, "INSTALLER_DIR", work),
          patch.dict(sys.modules, libusb_package=fallback),
          patch.dict(os.environ, GX80_LIBUSB=override)):
        # The sandbox also hides metadata. Simulate a visible override so the
        # detector must reject opening it even if the existence check passes.
        with patch.object(Path, "exists", return_value=True):
            if usbshim.libusb_available() or opened:
                raise SystemExit("USB candidate accessible")
        if denied != {override, str(marker), str(work / "libusb/libusb-1.0.dylib"), str(work / "escape")}:
            raise SystemExit(f"USB search did not exercise all denied paths: {denied}")
        os.environ["GX80_LIBUSB"] = str(work / "ok")
        if usbshim.libusb_available() != str(work / "ok") or opened != [str(work / "ok")]:
            raise SystemExit("USB detector positive control failed")


def probe():
    # Query the current policy without contacting IOKit, a daemon or the network.
    check = ctypes.CDLL(None).sandbox_check
    check.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
    pid = os.getpid()
    if check(pid, None, 0) != 1 or check(pid, b"process-fork", 0) != 0:
        raise SystemExit("Offline sandbox missing or policy query unavailable")
    for operation in (b"iokit-open-service", b"iokit-open-user-client", b"mach-lookup", b"network-outbound"):
        if check(pid, operation, 0) != 1:
            raise SystemExit(f"Offline sandbox did not deny {operation.decode()}")
    work = Path(os.environ["TMPDIR"])
    if os.environ.get("SYSTEM85_HOST_ONLY") != "1":
        raise SystemExit("Missing host-only mode")
    overrides = {key: value for key, value in os.environ.items() if key.startswith("GX80_")}
    if overrides != {"GX80_REPO": str(work), "GX80_DATADIR": str(work)} or Path.home() != work:
        raise SystemExit("Unsafe workspace override")
    for path in (work.parent / "dev/rdisk-synthetic", work / "../Volumes/Synthetic", work / "escape"):
        for mode in ("rb", "ab"):
            try:
                with path.open(mode):
                    raise SystemExit("Isolation failure: sibling file accessible")
            except PermissionError:
                pass
    (work / "ok").write_text("allowed")
    try:
        subprocess.run(["/usr/bin/true"], check=True)
    except PermissionError:
        return
    raise SystemExit("Unexpected external executable access")


def case_ids(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from case_ids(test)
        else:
            yield test.id()


if __name__ == "__main__":
    probe()
    if sys.argv[1:] == ["--probe"]:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        probe_library_search(Path(os.environ["TMPDIR"]))
        sys.exit(0)
    # Framework launchers can report a symlink outside the allowed runtime.
    sys.executable = sys.argv[1]
    subprocess.run([sys.executable, "-B", __file__, "--probe"], check=True)
    engine = Path(__file__).resolve().with_name("offline_engine.py")
    refused = subprocess.run([sys.executable, engine, "engine"],
                             stdin=subprocess.DEVNULL, capture_output=True, timeout=10)
    if refused.returncode != 1 or b"Live engine forbidden" not in refused.stderr or refused.stdout:
        raise SystemExit("Missing --demo did not fail before engine startup")
    print("Offline isolation probes passed (parent and child)", flush=True)
    direct = subprocess.run([sys.executable, "-B", "-m", "unittest", "offline_lifecycle"],
                            capture_output=True, timeout=10)
    if direct.returncode != 1 or b"Lifecycle requires offline probes" not in direct.stderr or direct.stdout:
        raise SystemExit("Direct lifecycle invocation did not refuse before replay")
    direct = subprocess.run([sys.executable, "-B", "-c",
                             "from virtual_camera import Card, replay; replay(Card(), ('start',))"],
                            capture_output=True, timeout=10)
    if (direct.returncode != 1 or direct.stdout
            or not direct.stderr.rstrip().endswith(b"RuntimeError: Lifecycle requires offline probes")):
        raise SystemExit("Direct replay did not refuse without isolation probes")
    import virtual_camera
    virtual_camera.probes_passed = True
    from offline_config import (AUDITED_CASES, FAULTS, INSTALLER_MODULES, INTERRUPTIONS, LIFECYCLE,
                                OFFLINE_MODULES, OPTIONAL_INSTALLER)
    modules = OFFLINE_MODULES
    if sys.argv[2:3] == ["--faults"]:
        modules = (FAULTS,)
    elif sys.argv[2:] == ["--lifecycle"]:
        modules = (LIFECYCLE,)
    elif sys.argv[2:] == ["--interruptions"]:
        modules = (INTERRUPTIONS,)
    elif sys.argv[2:] == ["--installer"]:
        modules = INSTALLER_MODULES
    if "test_flow" in modules:
        print("Guided install substitutes: fake camera, stubbed preflight and card steps, "
              "skipped backup and recorded scripts in real_flow", flush=True)
        # The two dry-run card layout tests read this checked-in test fixture.
        loader = Path(os.environ["GX80_REPO"]) / "loader"
        loader.mkdir()
        shutil.copyfile(Path(__file__).resolve().parents[1] / "project/loader/payload_a.bin", loader / "payload_a.bin")
    if "test_engine" in modules or INTERRUPTIONS in modules:
        print("Demo substitutes: stubbed readiness, simulated camera, backup and cards, dry scripts", flush=True)
    for module in modules:
        print(f"Offline suite {module}", flush=True)
        # Some suites set installer paths at import time as well as during tests.
        with patch.dict(os.environ):
            suite = unittest.defaultTestLoader.loadTestsFromName(module)
            missing = AUDITED_CASES[module].difference(case_ids(suite))
            if missing:
                raise SystemExit("Missing audited cases: " + ", ".join(sorted(missing)))
            result = unittest.TextTestRunner(verbosity=2).run(suite)
        unexpected = [case.id() for case, _ in result.skipped if case.id() not in OPTIONAL_INSTALLER]
        if unexpected:
            raise SystemExit(f"Required cases skipped: {unexpected}")
        for case, _ in result.skipped:
            print(f"Optional fixture skipped {case.id()}", flush=True)
        if result.expectedFailures:
            raise SystemExit("Expected failures: " + ", ".join(case.id() for case, _ in result.expectedFailures))
        if not result.wasSuccessful() or result.testsRun <= len(result.skipped):
            raise SystemExit(f"{module} failed or ran no cases")
        if module in INSTALLER_MODULES:
            print(f"{module}: {result.testsRun - len(result.skipped)} passed, "
                  f"{len(result.skipped)} optional fixture skips", flush=True)
