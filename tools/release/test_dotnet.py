import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import build_installers as build


class DotnetSelection(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        for mock in (patch.dict(os.environ, {}, clear=True),
                     patch.object(build, "CACHE", self.root),
                     patch.object(Path, "home", return_value=self.root),
                     patch.object(build.shutil, "which", return_value=None)):
            mock.start()
            self.addCleanup(mock.stop)

    def install(self, folder):
        exe = self.root / folder / ("dotnet.exe" if os.name == "nt" else "dotnet")
        exe.parent.mkdir()
        exe.touch(mode=0o755)
        return exe

    def test_explicit_root_wins_over_path(self):
        sdk = self.install("selected")
        os.environ["DOTNET_ROOT"] = str(sdk.parent)
        with patch.object(build.shutil, "which", return_value=str(self.install("other"))):
            self.assertEqual(build.dotnet_sdk()[0], str(sdk))

    def test_cached_sdk_respects_package_override(self):
        sdk = self.install("dotnet")
        exe, env = build.dotnet_sdk()
        self.assertEqual(exe, str(sdk))
        self.assertEqual(env["NUGET_PACKAGES"], str(self.root / "nuget"))
        os.environ["NUGET_PACKAGES"] = "custom"
        self.assertEqual(build.dotnet_sdk()[1]["NUGET_PACKAGES"], "custom")

    def test_shared_cache_keeps_cli_state_local(self):
        shared = self.root / "shared"
        shared.mkdir()
        sdk = self.install("shared/dotnet")
        os.environ["SYSTEM85_DOTNET_CACHE"] = str(shared)
        exe, env = build.dotnet_sdk()
        self.assertEqual(exe, str(sdk))
        self.assertEqual(env["NUGET_PACKAGES"], str(shared / "nuget"))
        self.assertEqual(env["DOTNET_CLI_HOME"], str(self.root / "cli"))
        os.environ["NUGET_PACKAGES"] = "custom"
        os.environ["DOTNET_ROOT"] = str(self.install("explicit").parent)
        other, env = build.dotnet_sdk()
        self.assertEqual(Path(other).parent.name, "explicit")
        self.assertEqual(env["NUGET_PACKAGES"], "custom")

    def test_missing_sdk(self):
        with self.assertRaisesRegex(SystemExit, "DOTNET_ROOT"):
            build.dotnet_sdk()
