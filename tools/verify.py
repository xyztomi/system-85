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
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spring_config import REQUIRED_TESTS, UNICORN, WORKFLOW_TESTS

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "installer/tests"))
from offline_config import (AUDITED_CASES, COVERAGE, DEFAULT, DISCONNECT_FINDINGS, FAULTS, LIMIT, OFFLINE_MODULES,
                            LAUNCHER_TESTS, OFFLINE_SUMMARIES, OPTIONAL_HOST, OPTIONAL_INSTALLER, disconnect_finding)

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


FAILURES = {
    "replay-error", "incomplete-trace", "identity", "connection", "offline-command",
    "blocked-write", "lost-save", "close", "edit", "shutdown", "restart", "storage", "unsafe-refusal",
}


def campaign_record(lines: list[str]) -> dict | None:
    """Accept only the public campaign grammar. Never copy arbitrary child output."""
    if len(lines) not in (2, 3):
        return None
    source = re.fullmatch(r"Campaign source=([0-9a-f]{64}) Python (\d+\.\d+\.\d+) Darwin (\d+\.\d+\.\d+) (arm64|x86_64)", lines[0])
    summary = re.fullmatch(r"Faults scenarios=([1-9][0-9]?) failures=([01]) uncovered=([a-z,-]+)", lines[-1])
    if not source or not summary:
        return None
    count, failures = int(summary[1]), int(summary[2])
    missing = [] if summary[3] == "none" else summary[3].split(",")
    if (count > DEFAULT or missing != sorted(set(missing)) or not set(missing) <= COVERAGE
            or failures != len(lines) - 2):
        return None
    record = dict(source=source[1], python=source[2], darwin=source[3], machine=source[4],
                  scenarios=count, seeds=[0, count - 1], failures=failures, uncovered=missing)
    if failures:
        fault = re.fullmatch(r"Fault ([0-9]{1,2}) ([SECPDRXMWFBL]+) failure=([a-z-]+) minimal=([SECPDRXMWFBL]*)", lines[1])
        if (not fault or int(fault[1]) != count - 1 or fault[3] not in FAILURES
                or not len(fault[4]) <= len(fault[2]) <= LIMIT):
            return None
        record.update(seed=int(fault[1]), trace=fault[2], failure=fault[3], minimal=fault[4],
                      replay=f"python3 -I tools/offline.py --faults {fault[1]} {fault[2]}")
    return record


class Boundary(TypedDict):
    suite: str
    ran: int
    skipped: int
    required: int
    passed: bool


def run_check(target, expected, evidence, scope):
    command = ["make", target]
    if target == "test-sanitize":
        # Its builds have distinct outputs and a single unittest summary.
        command.append("-j2")
    print("+", *command, flush=True)
    start = time.monotonic()
    ran_total = failure_events = skipped_total = 0
    summaries = 0
    findings = []
    records: list[str] = []
    boundaries: list[Boundary] = []
    modules = ["launcher"]
    optional: list[str] = []
    total = None
    valid = True
    # Separate stdout summaries even when the outer make was invoked in parallel.
    env = {k: v for k, v in os.environ.items() if k not in ("MAKEFLAGS", "MFLAGS", "GNUMAKEFLAGS")}
    with stage(command, env) as child:
        assert child.stdout is not None
        for line in child.stdout:
            if env.get("VERBOSE") == "1":
                print(line, end="", flush=True)
            message = line.rstrip("\r\n")
            if target == "check" and message.startswith("Host fixture skipped "):
                case = message.removeprefix("Host fixture skipped ")
                if summaries == 3 and case in OPTIONAL_HOST and case not in optional:
                    optional.append(case)
                else:
                    valid = False
            if target == "check-offline":
                if message.startswith(("Campaign ", "Fault ", "Faults ")):
                    valid &= modules[-1] == FAULTS and len(modules) == summaries + 1
                    records.append(message)
                if message.startswith("Optional fixture skipped "):
                    case = message.removeprefix("Optional fixture skipped ")
                    if case in OPTIONAL_INSTALLER and case not in optional and case.startswith(modules[-1] + "."):
                        optional.append(case)
                    else:
                        valid = False
                if message.startswith("Offline suite "):
                    name = message.removeprefix("Offline suite ")
                    valid &= name in OFFLINE_MODULES and len(modules) == summaries
                    modules.append(name if name in OFFLINE_MODULES else "unknown")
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
            if target != "check-offline" and skipped:
                # Serial check runs packaging, host tools, installer fixtures, then interactions.
                valid &= target == "check" and summaries == 2
            if target == "check-offline":
                name = modules[-1]
                valid &= len(modules) == summaries + 1
                audited = AUDITED_CASES.get(name, set())
                required_count = LAUNCHER_TESTS if name == "launcher" else len(audited - OPTIONAL_INSTALLER)
                complete = (outcome[1] == "OK" and not failed and total > skipped
                            and total >= len(audited) and total - skipped >= required_count
                            and skipped <= len(audited & OPTIONAL_INSTALLER))
                valid &= complete
                boundaries.append(Boundary(suite=name, ran=total, skipped=skipped, required=required_count,
                                       passed=complete))
            ran_total += total
            failure_events += failed
            skipped_total += skipped
            summaries += 1
            total = None
    passed = child.returncode == 0 and valid and summaries == expected and total is None
    if target == "check":
        passed &= skipped_total == len(optional)
    campaign = None
    if target == "check-offline":
        campaign = campaign_record(records)
        passed &= modules == ["launcher", *OFFLINE_MODULES] and len(optional) == skipped_total
        complete = bool(campaign and campaign["scenarios"] == DEFAULT
                        and not campaign["failures"] and not campaign["uncovered"])
        passed &= complete
        if campaign is None:
            print("Missing or invalid campaign evidence")
        else:
            print(f"Seeded scenarios {campaign['scenarios']}/{DEFAULT}, failures {campaign['failures']}, "
                  f"uncovered {','.join(campaign['uncovered']) or 'none'}")
            if "replay" in campaign:
                print("Replay", campaign["replay"])
        for boundary in boundaries:
            if boundary["suite"] == FAULTS:
                boundary["passed"] &= complete
            if boundary["skipped"] != sum(case.startswith(boundary["suite"] + ".") for case in optional):
                boundary["passed"] = False
                passed = False
    required = {"test-arm-spring": REQUIRED_TESTS, "test-spring-controls": WORKFLOW_TESTS}
    if target in required:
        passed &= ran_total == required[target] and skipped_total == 0
    # Multiple failing subtests can belong to a single test method.
    counts = dict(ran=ran_total, failure_events=failure_events, skipped=skipped_total,
                  passed=ran_total - skipped_total if passed else None)
    summary = f" ({ran_total} tests, {skipped_total} skipped)" if summaries else ""
    print(target, ("PASS" if passed else "FAIL") + summary, flush=True)
    return dict(command=command, expected_summaries=expected, exit_code=child.returncode,
                seconds=round(time.monotonic() - start, 3),
                findings=findings, scope=scope, evidence=evidence if passed else "unverified", passed=passed,
                unittest=counts if summaries else None, summaries=summaries,
                optional_skips=optional, **(dict(campaign=campaign, boundaries=boundaries)
                   if target == "check-offline" else {}))


def main():
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.unlink(missing_ok=True)
    checks = []
    report = dict(revision=output("git", "rev-parse", "HEAD"),
                  dirty=bool(output("git", "status", "--porcelain")),
                  system=platform.system(), version=platform.mac_ver()[0] or platform.release(),
                  machine=platform.machine(), python=platform.python_version(),
                  compiler=compiler_version("cc"), arm_compiler=compiler_version("clang"),
                  inputs=dict(camera="synthetic DMC-GX85KGCS 1.3, H-X015, unknown region and lens firmware",
                              installer="guided fake and demo JSON with disposable state",
                              arm="shared sources 1.2/1.3, Thumb spring against host",
                              default_seeds=[0, DEFAULT - 1]),
                  expected="All stages exit zero with complete required suites and confirmed campaign outcomes.",
                  limits="Simulation and isolated instruction checks only. No physical installation or recovery evidence.",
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
