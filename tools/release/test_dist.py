#!/usr/bin/env python3
"""Offline tests for release and packaging tools.  Run from this folder:  python -m unittest -v"""
import contextlib
import hashlib
import io
import itertools
import json
import os
import plistlib
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_release as mr  # noqa: E402
import nova_card as nc  # noqa: E402


def make_build(root: Path) -> tuple[Path, Path]:
    """Mimic mod/out/b16 (payload) + mod/out/card_b16 (data files)."""
    b, c = root / "b16", root / "card_b16"
    b.mkdir(parents=True)
    c.mkdir(parents=True)
    (b / "GX80LDR_nova.BIN").write_bytes(b"NOVA-PAYLOAD" + bytes(range(256)) * 8)
    (b / "nova.sym").write_text("ignored")
    (c / "NOVALUTS.BIN").write_bytes(os.urandom(4096))
    (c / "THEME2UI.BIN").write_bytes(b"theme2ui" * 50)
    (c / "THEMEDCW.BIN").write_bytes(b"themedcw" * 70)
    (c / "LUTS").mkdir()
    (c / "LUTS" / "V709.CUB").write_bytes(b"LUT_3D_SIZE 2\n")
    return b, c


def run(fn, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = fn(argv)
    return rc, out.getvalue(), err.getvalue()


def rewrite_zip(src: Path, dst: Path, change=None, drop=None):
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w") as zo:
        for info in zi.infolist():
            if info.filename == drop:
                continue
            data = zi.read(info.filename)
            if info.filename == change:
                data = bytes([data[0] ^ 0xFF]) + data[1:]
            zo.writestr(info, data)


class Base(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = Path(self._td.name)
        self.b, self.c = make_build(self.tmp / "build")
        self.out = self.tmp / "out"
        self.zip, self.digest, self.manifest = mr.make_release(
            [self.b, self.c], "1.2.3-dev", self.out, api_level=3, build_date="2026-11-20T20:55:00Z")
        self.card = self.tmp / "card"
        (self.card / "DCIM" / "100_PANA").mkdir(parents=True)
        (self.card / "DCIM" / "100_PANA" / "P1000001.JPG").write_bytes(b"photo")

    def tearDown(self):
        self._td.cleanup()


class TestDispatcherLayout(unittest.TestCase):
    """CARD=1 builds (mod/out/card_<build>/): dispatcher GX80LDR.BIN + NOVA12.BIN + NOVA13.BIN."""
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = Path(self._td.name)
        self.b, self.c = make_build(self.tmp / "build")
        (self.c / "GX80LDR.BIN").write_bytes(b"DISP" * 500)          # 2000 B dispatcher
        (self.c / "NOVA12.BIN").write_bytes(b"N12" + os.urandom(3000))
        (self.c / "NOVA13.BIN").write_bytes(b"N13" + os.urandom(3000))

    def tearDown(self):
        self._td.cleanup()

    def test_card_layout(self):
        z, _, m = mr.make_release([self.c, self.b], "1.0.0-rc.1", self.tmp / "out", build_date="2026-11-22T12:00:00Z")
        with zipfile.ZipFile(z) as zf:
            names = set(zf.namelist())
            self.assertTrue({"GX80LDR.BIN", "NOVA12.BIN", "NOVA13.BIN"} <= names)
            self.assertEqual(zf.read("GX80LDR.BIN"), (self.c / "GX80LDR.BIN").read_bytes())   # the dispatcher, not the payload
        self.assertEqual(m["firmware"], ["1.2", "1.3"])

    def test_payload_as_dispatcher_refused(self):
        (self.c / "GX80LDR.BIN").write_bytes(b"x" * 5000)
        with self.assertRaises(mr.ReleaseError):
            mr.make_release([self.c], "1.0.0-rc.1", self.tmp / "out", build_date="2026-11-22T12:00:00Z")

    def test_missing_nova13_refused(self):
        (self.c / "NOVA13.BIN").unlink()
        with self.assertRaises(mr.ReleaseError):
            mr.make_release([self.c], "1.0.0-rc.1", self.tmp / "out", build_date="2026-11-22T12:00:00Z")

    def test_install_on_card(self):
        z, _, _ = mr.make_release([self.c], "1.0.0-rc.1", self.tmp / "out", build_date="2026-11-22T12:00:00Z")
        card = self.tmp / "card"; (card / "DCIM").mkdir(parents=True)
        rc, out, err = run(nc.main, ["install", str(z), str(card)])
        self.assertEqual(rc, 0, out + err)
        for n in ("GX80LDR.BIN", "NOVA12.BIN", "NOVA13.BIN"):
            self.assertEqual((card / n).read_bytes(), (self.c / n).read_bytes())


class TestManifest(Base):
    def test_layout_and_manifest(self):
        with zipfile.ZipFile(self.zip) as zf:
            names = zf.namelist()
            self.assertEqual(names, sorted(names))
            self.assertEqual(set(names), {"GX80LDR.BIN", "NOVALUTS.BIN", "THEME2UI.BIN", "THEMEDCW.BIN",
                                          "README.txt", "NOVA-MANIFEST.json"})
            m = json.loads(zf.read("NOVA-MANIFEST.json"))
            for f in m["files"]:
                data = zf.read(f["path"])
                self.assertEqual(f["size"], len(data))
                self.assertEqual(f["sha256"], hashlib.sha256(data).hexdigest())
            self.assertEqual(zf.read("GX80LDR.BIN"), (self.b / "GX80LDR_nova.BIN").read_bytes())
            self.assertTrue(all(i.date_time == mr.ZIP_DATE_TIME for i in zf.infolist()))
        self.assertEqual(m["name"], "NOVA")
        self.assertEqual(nc.project_name(m), "SYSTEM 85")
        del m["project"]
        self.assertEqual(nc.project_name(m), "NOVA")
        self.assertEqual(m["version"], "1.2.3-dev")
        self.assertEqual(m["loader_api_level"], 3)
        self.assertIsInstance(m["loader_api_level"], int)
        self.assertEqual(m["build_date"], "2026-11-20T20:55:00Z")
        self.assertEqual(self.digest, hashlib.sha256(self.zip.read_bytes()).hexdigest())
        self.assertIn(self.digest, (self.out / (self.zip.name + ".sha256")).read_text())

    def test_deterministic(self):
        os.utime(self.c / "NOVALUTS.BIN", (1, 1))  # mtimes must not matter when a date is given
        _, d2, _ = mr.make_release([self.b, self.c], "1.2.3-dev", self.tmp / "out2", api_level=3,
                                   build_date="2026-11-20T20:55:00Z")
        self.assertEqual(self.digest, d2)

    def test_luts_only_on_request(self):
        z, _, m = mr.make_release([self.b, self.c], "1.0.0", self.tmp / "o3", include_luts=True,
                                  build_date="2026-01-01T00:00:00Z")
        self.assertIn("LUTS/V709.CUB", [f["path"] for f in m["files"]])

    def test_bad_version_and_missing_required(self):
        with self.assertRaises(mr.ReleaseError):
            mr.make_release([self.b, self.c], "0.9", self.tmp / "o4")
        (self.c / "THEMEDCW.BIN").unlink()
        with self.assertRaises(mr.ReleaseError):
            mr.make_release([self.b, self.c], "0.9.0", self.tmp / "o4")

    def test_conflicting_copies_rejected(self):
        (self.b / "NOVALUTS.BIN").write_bytes(b"other")
        with self.assertRaises(mr.ReleaseError):
            mr.make_release([self.b, self.c], "0.9.0", self.tmp / "o5")

    def test_user_state_never_shipped(self):
        cfg = self.tmp / "NOVA.CFG"
        cfg.write_bytes(b"x")
        with self.assertRaises(mr.ReleaseError):
            mr.make_release([self.b, self.c], "0.9.0", self.tmp / "o6", extras=[cfg])

    def test_cli_prints_hash(self):
        rc, out, _ = run(mr.main, [str(self.b), str(self.c), "--version", "1.2.3-dev", "--api-level", "3",
                                   "--build-date", "2026-11-20T20:55:00Z", "--out", str(self.tmp / "o7")])
        self.assertEqual(rc, 0)
        self.assertIn(f"SHA-256 {self.digest}", out)


class TestVerify(Base):
    def test_ok(self):
        rc, out, _ = run(nc.main, ["verify", str(self.zip)])
        self.assertEqual(rc, 0, out)
        self.assertIn("1.2.3-dev", out)

    def test_corrupted_file(self):
        bad = self.tmp / "bad.zip"
        rewrite_zip(self.zip, bad, change="NOVALUTS.BIN")
        rc, _, err = run(nc.main, ["verify", str(bad)])
        self.assertEqual(rc, nc.EXIT_MISMATCH)
        self.assertIn("NOVALUTS.BIN", err)
        self.assertIn("corrupted", err)

    def test_missing_file(self):
        bad = self.tmp / "bad.zip"
        rewrite_zip(self.zip, bad, drop="THEME2UI.BIN")
        rc, _, err = run(nc.main, ["verify", str(bad)])
        self.assertEqual(rc, nc.EXIT_MISMATCH)
        self.assertIn("THEME2UI.BIN: MISSING", err)

    def test_missing_manifest_and_not_a_zip(self):
        bad = self.tmp / "bad.zip"
        rewrite_zip(self.zip, bad, drop="NOVA-MANIFEST.json")
        self.assertEqual(run(nc.main, ["verify", str(bad)])[0], nc.EXIT_MISMATCH)
        junk = self.tmp / "junk.zip"
        junk.write_bytes(b"not a zip")
        self.assertEqual(run(nc.main, ["verify", str(junk)])[0], nc.EXIT_MISMATCH)
        self.assertEqual(run(nc.main, ["verify", str(self.tmp / "nope.zip")])[0], nc.EXIT_USAGE)

    def test_unsafe_path_rejected(self):
        with self.assertRaises(nc.NovaError):
            nc.check_member_path("../GX80LDR.BIN")
        with self.assertRaises(nc.NovaError):
            nc.check_member_path("NOVA.CFG")


class TestCard(Base):
    def install(self, *extra):
        return run(nc.main, ["install", str(self.zip), str(self.card), *extra])

    def test_install_fresh(self):
        rc, out, err = self.install()
        self.assertEqual(rc, 0, err)
        for f in self.manifest["files"]:
            self.assertEqual(hashlib.sha256((self.card / f["path"]).read_bytes()).hexdigest(), f["sha256"])
        self.assertTrue((self.card / "NOVA-MANIFEST.json").is_file())
        self.assertFalse((self.card / "NOVA-backup").exists())  # nothing to back up
        self.assertFalse(list(self.card.glob("*.novatmp")))
        rc, out, _ = run(nc.main, ["status", str(self.card)])
        self.assertEqual(rc, 0, out)
        self.assertIn("SYSTEM 85 1.2.3-dev", out)

    def test_backup_and_user_files_kept(self):
        (self.card / "GX80LDR.BIN").write_bytes(b"old payload")
        (self.card / "NOVA.CFG").write_bytes(b"my settings")
        (self.card / "LUTS").mkdir()
        (self.card / "LUTS" / "MINE.CUB").write_bytes(b"my lut")
        rc, out, err = self.install()
        self.assertEqual(rc, 0, err)
        backups = list((self.card / "NOVA-backup").iterdir())
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / "GX80LDR.BIN").read_bytes(), b"old payload")
        self.assertEqual((backups[0] / "NOVA.CFG").read_bytes(), b"my settings")
        self.assertEqual((self.card / "NOVA.CFG").read_bytes(), b"my settings")
        self.assertEqual((self.card / "LUTS" / "MINE.CUB").read_bytes(), b"my lut")
        self.assertEqual((self.card / "GX80LDR.BIN").read_bytes(), (self.b / "GX80LDR_nova.BIN").read_bytes())
        # second install: a new backup folder, the first one is not overwritten
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(len(list((self.card / "NOVA-backup").iterdir())), 2)

    def test_sample_lut_does_not_overwrite_user_lut(self):
        z, _, _ = mr.make_release([self.b, self.c], "1.0.0", self.tmp / "o", include_luts=True,
                                  build_date="2026-01-01T00:00:00Z")
        (self.card / "LUTS").mkdir()
        (self.card / "LUTS" / "V709.CUB").write_bytes(b"user edited")
        rc, out, err = run(nc.main, ["install", str(z), str(self.card)])
        self.assertEqual(rc, 0, err)
        self.assertEqual((self.card / "LUTS" / "V709.CUB").read_bytes(), b"user edited")
        self.assertIn("kept your existing LUTS/V709.CUB", out)

    def test_install_refuses_corrupt_archive(self):
        bad = self.tmp / "bad.zip"
        rewrite_zip(self.zip, bad, change="GX80LDR.BIN")
        rc, _, _ = run(nc.main, ["install", str(bad), str(self.card)])
        self.assertEqual(rc, nc.EXIT_MISMATCH)
        self.assertFalse((self.card / "GX80LDR.BIN").exists())

    def test_dcim_check(self):
        plain = self.tmp / "plain"
        plain.mkdir()
        rc, _, err = run(nc.main, ["install", str(self.zip), str(plain)])
        self.assertEqual(rc, nc.EXIT_USAGE)
        self.assertIn("DCIM", err)
        self.assertEqual(list(plain.iterdir()), [])
        rc, _, _ = run(nc.main, ["remove", str(plain)])
        self.assertEqual(rc, nc.EXIT_USAGE)
        rc, _, err = run(nc.main, ["install", str(self.zip), str(plain), "--force"])
        self.assertEqual(rc, 0, err)
        self.assertTrue((plain / "GX80LDR.BIN").is_file())

    def test_dcim_lowercase_accepted(self):
        card2 = self.tmp / "card2"
        (card2 / "dcim").mkdir(parents=True)
        self.assertEqual(run(nc.main, ["install", str(self.zip), str(card2)])[0], 0)

    def test_status_detects_change_and_absence(self):
        rc, out, _ = run(nc.main, ["status", str(self.card)])
        self.assertEqual(rc, nc.EXIT_MISMATCH)
        self.assertIn("not installed", out)
        self.install()
        (self.card / "THEMEDCW.BIN").write_bytes(b"tampered")
        rc, out, _ = run(nc.main, ["status", str(self.card)])
        self.assertEqual(rc, nc.EXIT_MISMATCH)
        self.assertIn("CHANGED  THEMEDCW.BIN", out)

    def test_remove(self):
        self.install()
        (self.card / "NOVA.CFG").write_bytes(b"settings")
        (self.card / "NOVACS01.BIN").write_bytes(b"custom set")
        (self.card / "LUTS").mkdir()
        (self.card / "LUTS" / "MINE.CUB").write_bytes(b"lut")
        rc, out, err = run(nc.main, ["remove", str(self.card)])
        self.assertEqual(rc, 0, err)
        left = sorted(p.name for p in self.card.iterdir())
        self.assertEqual(left, ["DCIM", "LUTS", "NOVA-removed"])
        self.assertEqual((self.card / "DCIM" / "100_PANA" / "P1000001.JPG").read_bytes(), b"photo")
        self.assertEqual((self.card / "LUTS" / "MINE.CUB").read_bytes(), b"lut")
        moved = sorted(p.name for p in next((self.card / "NOVA-removed").iterdir()).iterdir())
        self.assertEqual(moved, sorted(["GX80LDR.BIN", "NOVALUTS.BIN", "THEME2UI.BIN", "THEMEDCW.BIN",
                                        "README.txt", "NOVA-MANIFEST.json", "NOVA.CFG", "NOVACS01.BIN"]))
        self.assertEqual(run(nc.main, ["remove", str(self.card)])[0], 0)  # nothing left: still fine

    def test_remove_keep_settings(self):
        self.install()
        (self.card / "NOVA.CFG").write_bytes(b"settings")
        self.assertEqual(run(nc.main, ["remove", str(self.card), "--keep-settings"])[0], 0)
        self.assertTrue((self.card / "NOVA.CFG").is_file())
        self.assertFalse((self.card / "GX80LDR.BIN").exists())


class TestAppPackaging(unittest.TestCase):
    def setUp(self):
        import build_installers as bi
        import build_webcam as bw
        self.builders = ((bi, "NOVA Installer"), (bw, "NOVA Webcam"))

    def test_archive_permissions_with_both_builders_loaded(self):
        import build_installers as bi
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            stage = root / "stage"
            stage.mkdir()
            modes = {"NOVA-Installer": 0o755, "NOVA-Webcam": 0o755, "README.txt": 0o644}
            for name in modes:
                (stage / name).touch()
            bi.write_zip(stage, root / "apps.zip")
            bi.write_targz(stage, root / "apps.tar.gz", "apps")
            with zipfile.ZipFile(root / "apps.zip") as z, tarfile.open(root / "apps.tar.gz") as t:
                for name, mode in modes.items():
                    with self.subTest(name=name):
                        self.assertEqual((z.getinfo(name).external_attr >> 16) & 0o777, mode)
                        self.assertEqual(t.getmember("apps/" + name).mode, mode)

    def package(self, builder, target, root):
        # Stub the two toolchains but exercise the real staging and ZIP writers.
        def engine(key, stage):
            folder = stage / "engine"
            (folder / "docs").mkdir(parents=True)
            for filename, source in builder.DOC_SOURCES.items():
                shutil.copy2(source, folder / "docs" / filename)
            return folder

        # Reproduce the Windows default for text output even on a POSIX test host.
        write_text = Path.write_text

        def windows_text(path, text, **kwargs):
            if path.suffix == ".command" and kwargs.get("newline") is None:
                text = text.replace("\n", "\r\n")
            return write_text(path, text, **kwargs)

        with mock.patch.multiple(builder, WORK=root / "work", OUT=root / "out",
                                 dotnet_publish=lambda rid, dst: dst.mkdir(parents=True),
                                 build_engine=engine, log=mock.Mock()):
            with mock.patch.object(Path, "write_text", windows_text):
                return builder.package(target, "1.0.0")

    def test_packaged_commands(self):
        for builder, name in self.builders:
            for target in ("osx-arm64", "osx-x64"):
                with self.subTest(app=name, target=target), tempfile.TemporaryDirectory() as td:
                    root = Path(td)
                    archive = self.package(builder, target, root)
                    with zipfile.ZipFile(archive) as z:
                        plist = plistlib.loads(z.read(f"{name}.app/Contents/Info.plist"))
                        self.assertEqual(plist["CFBundleDisplayName"], name.replace("NOVA", "SYSTEM 85"))
                        self.assertEqual(plist["CFBundleExecutable"], name.replace(" ", "-"))
                        info = z.getinfo("Fix-macOS.command")
                        self.assertEqual((info.external_attr >> 16) & 0o777, 0o755)
                        script = z.read(info)
                        readme = z.read("README.txt").decode()
                        guide = readme.split("Full guide: ")[1].splitlines()[0]
                        self.assertIn(guide, z.namelist())
                    self.assertIn("Fix-macOS.command", readme)
                    self.assertIn(name.replace("NOVA", "SYSTEM 85"), readme)
                    self.assertIn(f"Signed and verified {name}.app.", readme)
                    self.assertIn("could not confirm removal of the download quarantine", readme)
                    self.assertIn("If signing or verification fails, stop and save the error message and exit code.", readme)
                    self.assertEqual(info.create_system, 3)  # Unix permissions
                    self.assertTrue(script.startswith(b"#!/bin/sh\n"))
                    self.assertNotIn(b"\r", script)
                    self.assertIn(f'APP="{name}.app"'.encode(), script)
                    if name == "NOVA Webcam":
                        self.assertNotIn(b"NOVA Installer", script)

    @unittest.skipUnless(os.path.isfile("/bin/sh") and shutil.which("unzip"), "POSIX shell and unzip required")
    def test_signing_status_and_noninteractive_input(self):
        for (builder, name), target in itertools.product(self.builders, ("osx-arm64", "osx-x64")):
            with self.subTest(app=name, target=target), tempfile.TemporaryDirectory() as td:
                root = Path(td) / "path with spaces"
                app = name + ".app"
                archive = self.package(builder, target, Path(td))
                # Python extractall discards the executable bit.
                subprocess.run(["unzip", "-q", archive, "-d", root], check=True)
                readme = (root / "README.txt").read_text()
                cmd = root / "Fix-macOS.command"
                self.assertTrue(os.access(cmd, os.X_OK))
                (root / "xattr").write_bytes(b'#!/bin/sh\nexit "$ATTR_RC"\n')
                (root / "codesign").write_bytes(
                    b'#!/bin/sh\nprintf "[%s]" "$@"\necho\n'
                    b'case "$1" in\n'
                    b'  --force) exit "$SIGN_RC" ;;\n'
                    b'  --verify) exit "$VERIFY_RC" ;;\n'
                    b'  *) exit 99 ;;\nesac\n')
                for tool in ("codesign", "xattr"):
                    (root / tool).chmod(0o755)
                env = {"PATH": str(root) + os.pathsep + os.defpath}
                for sign, verify, attr in ((0, 0, 0), (37, 0, 0), (0, 23, 0), (0, 0, 1)):
                    env.update(SIGN_RC=str(sign), VERIFY_RC=str(verify), ATTR_RC=str(attr))
                    # Keep the writer open so a stray read blocks until timeout.
                    reader, writer = os.pipe()
                    with os.fdopen(reader, "rb") as pipe, os.fdopen(writer, "wb"):
                        result = subprocess.run([cmd], stdin=pipe, env=env,
                                                capture_output=True, text=True, timeout=5)
                    self.assertEqual(result.returncode, sign or verify, result.stderr)
                    calls = [line for line in result.stdout.splitlines() if line.startswith("[")]
                    expected = [f"[--force][--deep][--sign][-][{app}]"]
                    if not sign:
                        expected.append(f"[--verify][--deep][--strict][{app}]")
                    self.assertEqual(calls, expected)
                    if sign or verify:
                        self.assertIn(f"failed for {app} (exit {sign or verify})", result.stderr)
                    else:
                        self.assertIn(f"Signed and verified {app}.", result.stdout)
                    if attr:
                        self.assertIn(result.stderr.strip(), readme)
                    self.assertEqual("Signed and verified" in result.stdout, not (sign or verify))
                    self.assertEqual("Warning" in result.stderr, bool(attr))
                    self.assertNotIn("Press Enter", result.stdout)


if __name__ == "__main__":
    unittest.main()
