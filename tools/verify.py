"""Run the local host checks serially and save sanitized, revision-specific evidence."""
from contextlib import contextmanager, suppress
import json
import os
from pathlib import Path
import platform
import re
import signal
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spring_config import REQUIRED_TESTS, UNICORN, WORKFLOW_TESTS

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "installer/tests"))
from offline_config import DISCONNECT_FINDINGS, OFFLINE_SUMMARIES, disconnect_finding

KNOWN_FINDINGS = {
    disconnect_finding(update, code): dict(issue=40, update=update, code=code)
    for update in (1, 2) for code in DISCONNECT_FINDINGS
}

REPORT = Path("developer/out/verification.json")
# Required unittest summaries per target. C checks report only command status.
CHECKS = (
    ("typecheck", 0, "static analysis", "Pinned ty checks on selected tools"),
    ("check", 4, "simulation verified", "Host suites, packaging substitutes and simulator"),
    ("check-arm-12", 0, "static analysis", "1.2 shared tree compilation only"),
    ("check-arm-13", 0, "static analysis", "1.3 shared tree compilation only, unrelocated"),
    ("test-arm-failure", 1, "static analysis", "Controlled 1.2 compile failure and independent 1.3 output"),
    ("check-offline", OFFLINE_SUMMARIES, "simulation verified", "Sandbox controls, virtual camera lifecycle and seeded faults, guided flow, demo engine and interrupted preparation"),
    ("test-arm-spring", 1, "emulation verified", f"Unicorn {UNICORN} Cortex-A7 Thumb, NOVA_FW=13, 26 spring cases"),
    ("test-spring-controls", 1, "simulation verified", "Spring entry points, skip refusal and cancellation"),
    ("test-sanitize", 1, "simulation verified", "Sanitized host display, spring and simulator"),
)


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def compiler_version(command):
    try:
        banner = subprocess.check_output([command, "--version"], text=True, errors="replace",
                                         stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    match = re.match(r"((?:Apple )?clang|gcc|cc) (?:version )?(\d+(?:\.\d+){1,3})\b", banner)
    return f"{match[1]} {match[2]}" if match else "unknown"


@contextmanager
def stage(command, env):
    # Signal the Make group together. Give the launcher time to reap its own
    # session and dispose of the workspace before escalating.
    with subprocess.Popen(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, errors="replace", start_new_session=True) as child:
        try:
            yield child
            child.wait()
        except BaseException:
            with suppress(ProcessLookupError):
                os.killpg(child.pid, signal.SIGTERM)
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                with suppress(ProcessLookupError):
                    os.killpg(child.pid, signal.SIGKILL)
            raise


def run_check(target, expected, evidence, scope):
    command = ["make", target]
    print("+", *command, flush=True)
    start = time.monotonic()
    ran_total = failure_events = skipped_total = 0
    summaries = 0
    findings = []
    total = None
    valid = True
    # Separate stdout summaries even when the outer make was invoked in parallel.
    env = {k: v for k, v in os.environ.items() if k not in ("MAKEFLAGS", "MFLAGS", "GNUMAKEFLAGS")}
    with stage(command, env) as child:
        assert child.stdout is not None
        for line in child.stdout:
            if env.get("VERBOSE") == "1":
                print(line, end="", flush=True)
            if target == "check-offline":
                message = line.rstrip("\r\n")
                if message in KNOWN_FINDINGS:
                    findings.append(KNOWN_FINDINGS[message])
                    if env.get("VERBOSE") != "1":
                        print(message, flush=True)
            ran = re.fullmatch(r"Ran (\d+) tests? in .*", line.strip())
            if ran:
                if total is not None:
                    valid = False
                total = int(ran[1])
            outcome = re.fullmatch(r"(OK|FAILED)(?: \((.*)\))?", line.strip())
            if total is None or not outcome:
                continue
            details = {k.strip(): int(v) for k, v in re.findall(r"([a-z ]+?)=(\d+)", outcome[2] or "")}
            skipped = details.pop("skipped", 0)
            failed = sum(details.values())
            valid &= outcome[1] == "OK" and total > skipped and not failed
            ran_total += total
            failure_events += failed
            skipped_total += skipped
            summaries += 1
            total = None
    passed = child.returncode == 0 and valid and summaries == expected and total is None
    required = {"test-arm-spring": REQUIRED_TESTS, "test-spring-controls": WORKFLOW_TESTS}
    if target in required:
        passed &= ran_total == required[target] and skipped_total == 0
    # Multiple failing subtests can belong to a single test method.
    counts = dict(ran=ran_total, failure_events=failure_events, skipped=skipped_total,
                  passed=ran_total - skipped_total if passed else None)
    summary = f" ({ran_total} tests, {skipped_total} skipped)" if summaries else ""
    print(target, ("PASS" if passed else "FAIL") + summary, flush=True)
    return dict(command=command, exit_code=child.returncode, seconds=round(time.monotonic() - start, 3),
                findings=findings, scope=scope, evidence=evidence if passed else "unverified", passed=passed,
                unittest=counts if summaries else None, summaries=summaries, expected_summaries=expected)


def main():
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.unlink(missing_ok=True)
    checks = []
    report = dict(revision=output("git", "rev-parse", "HEAD"),
                  dirty=bool(output("git", "status", "--porcelain")),
                  system=platform.system(), version=platform.mac_ver()[0] or platform.release(),
                  machine=platform.machine(), python=platform.python_version(),
                  compiler=compiler_version("cc"), arm_compiler=compiler_version("clang"),
                  limits="Counts cover unittest summaries only. No hardware, firmware execution or recovery evidence.",
                  passed=False, checks=checks)
    for check in CHECKS:
        result = run_check(*check)
        checks.append(result)
        if not result["passed"]:
            print(f"Failed or incomplete evidence. Rerun make {check[0]} for details.", file=sys.stderr)
        # Finish the ARM pair even when the first configuration fails.
        if check[0] != "check-arm-12" and not all(step["passed"] for step in checks):
            break
    else:
        report["passed"] = (report["revision"] == output("git", "rev-parse", "HEAD")
                            and report["dirty"] == bool(output("git", "status", "--porcelain")))
        if not report["passed"]:
            print("Revision or working tree status changed during verification", file=sys.stderr)
    with tempfile.TemporaryDirectory(dir=REPORT.parent) as temp:
        draft = Path(temp) / REPORT.name
        draft.write_text(json.dumps(report, indent=2) + "\n")
        draft.replace(REPORT)
    print("Host evidence:", REPORT)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    def terminate(signum, frame):
        raise SystemExit(128 + signum)

    for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(sig, terminate)
    sys.exit(main())
