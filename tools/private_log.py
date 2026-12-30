"""Run a command with a disposable private log or shared session directory."""
from contextlib import nullcontext, suppress
import os
import signal
import subprocess
import sys
import tempfile

TEMP_ROOT = "/private/tmp" if sys.platform == "darwin" else "/tmp"
TAIL_BYTES = 8192


def main():
    session = sys.argv[1:2] == ["--session"]
    command = sys.argv[2:] if session else sys.argv[1:]
    if not command:
        raise SystemExit("Usage: python3 -I tools/private_log.py [--session] COMMAND [ARGS...]")
    cancelled = 0

    def cancel(signum, frame):
        # Avoid raising during process creation, repeated signals or directory cleanup.
        nonlocal cancelled
        cancelled = cancelled or signum

    for sig in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, cancel)
    with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as directory, \
            (nullcontext() if session else tempfile.NamedTemporaryFile(dir=directory)) as log:
        env = None
        if log is None:
            env = dict(os.environ, SYSTEM85_SESSION=directory)
        else:
            print(log.name, file=sys.stderr, flush=True)
        if cancelled:
            return 128 + cancelled
        with subprocess.Popen(command, env=env, stdout=log, stderr=log, start_new_session=True) as child:
            while not cancelled and child.poll() is None:
                with suppress(subprocess.TimeoutExpired):
                    child.wait(timeout=0.1)
            if cancelled:
                with suppress(ProcessLookupError):
                    os.killpg(child.pid, signal.SIGTERM)
                with suppress(subprocess.TimeoutExpired):
                    child.wait(timeout=3)
                # A grandchild can outlive the group leader.
                with suppress(ProcessLookupError):
                    os.killpg(child.pid, signal.SIGKILL)
        if log is not None:
            size = log.seek(0, os.SEEK_END)
            log.seek(max(0, size - TAIL_BYTES))
            sys.stdout.buffer.write(log.read(TAIL_BYTES))
    if cancelled:
        return 128 + cancelled
    return child.returncode if child.returncode >= 0 else 128 - child.returncode


if __name__ == "__main__":
    sys.exit(main())
