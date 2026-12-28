"""Check missing inputs and redirected outputs on disposable ARM build trees."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ArmBuild(unittest.TestCase):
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
