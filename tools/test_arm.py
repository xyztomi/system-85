"""Check ARM build isolation and failure handling on disposable source trees."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ArmWorkspace(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        shutil.copy(ROOT / "Makefile", self.root)
        (self.root / "tools").mkdir()
        shutil.copy(ROOT / "tools/check_arm.py", self.root / "tools")
        for name in ("src", "sdk"):
            shutil.copytree(ROOT / "developer" / name, self.root / "developer" / name)
        self.src = self.root / "developer/src"
        self.out = self.root / "developer/out/arm"


class ArmBuild(ArmWorkspace):
    def test_missing_assembly_invalidates_previous_objects(self):
        self.src.joinpath("tramp.S").unlink()
        for version in ("12", "13"):
            dest = self.out / version
            dest.mkdir(parents=True)
            (dest / "tramp.o").touch()
        result = subprocess.run(["make", "check-arm"], cwd=self.root, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("tramp.S", result.stderr)
        self.assertEqual(list(self.out.rglob("*.o")), [])

    def test_redirected_developer_preserves_existing_objects(self):
        source = self.root / "developer"
        redirected = self.root / "other"
        source.rename(redirected)
        source.symlink_to(redirected, target_is_directory=True)
        (redirected / "src/tramp.S").unlink()
        sentinel = redirected / "out/arm/13/keep.o"
        sentinel.parent.mkdir(parents=True)
        sentinel.touch()
        result = subprocess.run(["make", "check-arm-13"], cwd=self.root, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(sentinel.exists())
        self.assertIn("Refusing redirected output", result.stderr)


class ArmCompilerFailure(ArmWorkspace):
    def test_version_12_error_preserves_complete_version_13_build(self):
        firmware = self.src / "fw.c"
        firmware.write_bytes(b"""#if NOVA_FW == 12
#error controlled version 12 failure
#elif NOVA_FW != 13
#error unexpected firmware version
#endif
""" + firmware.read_bytes())
        # Serial Make must reach the second build without help from an outer -j or -k.
        env = {k: v for k, v in os.environ.items() if k not in ("MAKEFLAGS", "MFLAGS", "GNUMAKEFLAGS")}
        result = subprocess.run(["make", "check-arm"], cwd=self.root, env=env,
                                capture_output=True, text=True)
        log = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0, log)
        self.assertIn("controlled version 12 failure", result.stderr, log)
        self.assertEqual(list((self.out / "12").glob("*.o")), [], log)
        expected = {path.with_suffix(".o").name for path in self.src.glob("*.c")} | {"tramp.o"}
        objects = {obj.name for obj in (self.out / "13").glob("*.o") if obj.stat().st_size}
        self.assertEqual(objects, expected, log)
