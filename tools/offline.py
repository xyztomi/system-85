"""Run synthetic tests under a per-process macOS sandbox."""
from contextlib import suppress
from pathlib import Path
import os
import shutil
import signal
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
INSTALLER = (HERE.parent / "installer").resolve()
SANDBOX = Path("/usr/bin/sandbox-exec")
PYTHON = Path(sys.executable).resolve()
RUNTIME = Path(sys.base_prefix).resolve()


def run_group(command, **kwargs):
    with subprocess.Popen(command, start_new_session=True, **kwargs) as process:
        try:
            return process.wait(timeout=180)
        finally:
            # Compiler helpers and sandbox children may outlive their parent.
            with suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)


def compile_spring(command):
    status = run_group(command)
    if status:
        raise subprocess.CalledProcessError(status, command)


def prepare_spring(root, work, profile):
    # Keep the installer policy unchanged. Only this run can load Unicorn
    # and execute the freshly built host reference.
    deps = HERE.parent / "developer/out/spring-deps"
    if deps.resolve() != deps or not (deps / "unicorn/lib/libunicorn.2.dylib").is_file():
        raise SystemExit("Missing local dependencies. Run make setup-spring first.")
    sys.path.insert(0, str(HERE))
    from check_arm import FLAGS

    dev = HERE.parent / "developer"
    host = root / "spring"
    compile_spring(["cc", "-O2", "-ffunction-sections", "-fdata-sections", "-Wl,-dead_strip",
                    f"-I{dev}/src", dev / "test/ui/spring.c", dev / "src/ui.c", "-o", host])
    for version in (12, 13):
        compile_spring(["clang", *FLAGS, f"-DNOVA_FW={version}", f"-I{dev}/sdk", f"-I{dev}/src",
                        "-c", dev / "src/ui.c", "-o", work / f"ui{version}.o"])
    shutil.copy(HERE / "arm_spring.py", work)
    shutil.copy(HERE / "spring_config.py", work)
    shutil.copy(INSTALLER / "tests/offline_suite.py", work)
    policy = root / "spring.sb"
    policy.write_text(profile.read_text() + """
(allow file-read* file-map-executable process-exec (literal (param "HOST")))
(allow file-map-executable (literal (param "UNICORN")))
""")
    return policy, dict(SOURCE=deps, HOST=host, UNICORN=deps / "unicorn/lib/libunicorn.2.dylib")


def run():
    if sys.argv[1:2] != ["--faults"] and sys.argv[1:] not in ([], ["--spring"], ["--lifecycle"], ["--interruptions"], ["--installer"]):
        raise SystemExit("Expected no arguments, --installer, --interruptions, --lifecycle, --faults or --spring")
    if sys.platform != "darwin" or not SANDBOX.is_file():
        raise SystemExit("macOS sandbox unavailable. Refusing to run.")
    profile = HERE / "offline.sb"
    if not profile.is_file():
        raise SystemExit("Offline sandbox profile unavailable. Refusing to run.")
    if RUNTIME in (Path("/"), Path("/usr"), Path("/usr/local")):
        raise SystemExit("Use a dedicated Python installation.")
    if any(path.is_relative_to(root) for path in (INSTALLER, RUNTIME, PYTHON)
           for root in ("/Volumes", "/dev")):
        raise SystemExit("The checkout and Python runtime must be local.")
    with tempfile.TemporaryDirectory(dir="/private/tmp") as directory:
        root = Path(directory)
        work = root / "work"
        work.mkdir()
        disk = root / "dev/rdisk-synthetic"
        card = root / "Volumes/Synthetic"
        for marker in (disk, card):
            marker.parent.mkdir()
            marker.write_text("synthetic")
        (work / "escape").symlink_to(card)
        (work / "libusb").mkdir()
        (work / "libusb/libusb-1.0.dylib").symlink_to(disk)
        env = dict(SYSTEM85_HOST_ONLY="1", HOME=str(work), TMPDIR=str(work), GX80_REPO=str(work),
                   GX80_DATADIR=str(work), PYTHONDONTWRITEBYTECODE="1",
                   PYTHONNOUSERSITE="1", LANG="en_US.UTF-8", PATH="/usr/bin:/bin")

        params = dict(PYTHON=PYTHON, RUNTIME=RUNTIME, SOURCE=INSTALLER, WORK=work, DISK_MARKER=disk,
                      APP=RUNTIME / "Resources/Python.app/Contents/MacOS/Python")
        cwd = INSTALLER / "tests"
        command = ["offline_suite.py", PYTHON, *sys.argv[1:]]
        if sys.argv[1:] == ["--spring"]:
            profile, extra = prepare_spring(root, work, profile)
            params.update(extra)
            cwd = work
            command = ["arm_spring.py", params["SOURCE"]]
        args = [SANDBOX, "-f", profile]
        for key, path in params.items():
            args.extend(["-D", f"{key}={path}"])
        args.extend([PYTHON, "-B", *command])
        return run_group(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL)


if __name__ == "__main__":
    terminating = False

    def terminate(signum, frame):
        # Make can forward a group signal again while we reap children.
        global terminating
        if terminating:
            return
        terminating = True
        raise SystemExit(128 + signum)

    for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(sig, terminate)
    sys.exit(run())
