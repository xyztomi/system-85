"""Entry point for the isolated test process and its child probe."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest


def probe():
    work = Path(os.environ["TMPDIR"])
    if Path(os.environ["GX80_REPO"]) != work or Path.home() != work:
        raise SystemExit("Unsafe workspace override")
    for path in (work.parent / "forbidden", work / "escape"):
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


if __name__ == "__main__":
    probe()
    if sys.argv[1:] == ["--probe"]:
        sys.exit(0)
    # Framework launchers can report a symlink outside the allowed runtime.
    sys.executable = sys.argv[1]
    subprocess.run([sys.executable, "-B", __file__, "--probe"], check=True)
    print("Offline isolation probes passed (parent and child)", flush=True)
    # The two dry-run card layout tests read this checked-in test fixture.
    loader = Path(os.environ["GX80_REPO"]) / "loader"
    loader.mkdir()
    shutil.copyfile(Path(__file__).resolve().parents[1] / "project/loader/payload_a.bin", loader / "payload_a.bin")
    optional = {
        "test_flow.TestDryRun.test_dry_run_both_versions_write_nothing",
        "test_flow.TestEndToEndReplay.test_replayed_install_both_versions",
        "test_flow.TestQuickBackup.test_falls_back_to_the_slow_copy_when_the_read_fails",
        "test_flow.TestQuickBackup.test_falls_back_when_the_data_is_not_a_calibration",
        "test_flow.TestQuickBackup.test_quick_copy_matches_the_word_by_word_copy",
        "test_flow.TestQuickBackup.test_v13_uses_the_same_address_and_is_guarded_by_the_identity_check",
        "test_flow.TestRamKeyBuiltin.test_already_custom_writes_nothing",
        "test_flow.TestRamKeyBuiltin.test_official_block_patched_and_verified",
        "test_flow.TestRamKeyBuiltin.test_unexpected_block_writes_nothing",
        "test_flow.TestUninstall.test_removes_nova_from_an_installed_camera",
    }
    for module in ("test_flow", "test_engine"):
        suite = unittest.defaultTestLoader.loadTestsFromName(module)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        unexpected = [case.id() for case, _ in result.skipped if case.id() not in optional]
        if unexpected:
            raise SystemExit(f"Required cases skipped: {unexpected}")
        if not result.wasSuccessful() or result.testsRun <= len(result.skipped):
            raise SystemExit(f"{module} failed or ran no cases")
