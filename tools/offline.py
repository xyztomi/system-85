"""Run only synthetic installer tests under a per-process macOS sandbox."""
from pathlib import Path
import os
import signal
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
INSTALLER = HERE.parent / "installer"
SANDBOX = Path("/usr/bin/sandbox-exec")
PYTHON = Path(sys.executable).resolve()
RUNTIME = Path(sys.base_prefix).resolve()


def run():
    if sys.platform != "darwin" or not SANDBOX.is_file():
        raise SystemExit("macOS sandbox unavailable. Refusing to run.")
    if RUNTIME in (Path("/"), Path("/usr"), Path("/usr/local")):
        raise SystemExit("Use a dedicated Python installation.")
    if any(path.is_relative_to(root) for path in (INSTALLER, RUNTIME, PYTHON)
           for root in ("/Volumes", "/dev")):
        raise SystemExit("The checkout and Python runtime must be local.")
    with tempfile.TemporaryDirectory(dir="/private/tmp") as directory:
        root = Path(directory)
        work = root / "work"
        work.mkdir()
        marker = root / "forbidden"
        marker.write_text("synthetic")
        (work / "escape").symlink_to(marker)
        env = dict(SYSTEM85_HOST_ONLY="1", HOME=str(work), TMPDIR=str(work), GX80_REPO=str(work),
                   GX80_DATADIR=str(work), PYTHONDONTWRITEBYTECODE="1",
                   PYTHONNOUSERSITE="1", LANG="en_US.UTF-8", PATH="/usr/bin:/bin")
        args = [SANDBOX, "-f", HERE / "offline.sb"]
        params = dict(PYTHON=PYTHON, RUNTIME=RUNTIME, INSTALLER=INSTALLER, WORK=work,
                      APP=RUNTIME / "Resources/Python.app/Contents/MacOS/Python")
        for key, path in params.items():
            args.extend(["-D", f"{key}={path}"])
        args.extend([PYTHON, "-B", "offline_suite.py", PYTHON])
        with subprocess.Popen(args, cwd=INSTALLER / "tests", env=env,
                              start_new_session=True) as process:
            try:
                return process.wait(timeout=180)
            except (KeyboardInterrupt, subprocess.TimeoutExpired):
                # Reap the isolated group before disposing of its temporary state.
                if process.poll() is None:
                    os.killpg(process.pid, signal.SIGKILL)
                raise


if __name__ == "__main__":
    sys.exit(run())
