"""Compare a trusted local verification with the latest Host checks for a PR."""
import argparse
from contextlib import suppress
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import time

from verify import CHECKS, DEFAULT, REPORT

REPO = "xyztomi/system-85"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def revision(report):
    sha = report["revision"]
    require(re.fullmatch("[0-9a-f]{40}", sha), "Invalid revision")
    require(report["dirty"] is False and report["passed"] is True, "Dirty or unsuccessful report")
    require(len(report["checks"]) == len(CHECKS), "Incomplete stage inventory")
    return sha


def compare(local, hosted):
    require(revision(local) == revision(hosted), "Revision mismatch")
    require(local["inputs"] == hosted["inputs"], "Input mismatch")
    for (name, count, evidence, _), left, right in zip(CHECKS, local["checks"], hosted["checks"], strict=True):
        for step in (left, right):
            require(step["command"][:2] == ["make", name] and step["passed"] is True
                    and step["exit_code"] == 0 and step["evidence"] == evidence
                    and step["summaries"] == count, f"{name} incomplete or failed")
        for field in ("command", "scope", "unittest", "optional_skips", "findings"):
            require(left[field] == right[field], f"{name} differs in {field}")
        if name == "check-offline":
            require(left["boundaries"] == right["boundaries"], "Offline boundaries differ")
            campaign = left["campaign"]
            for field in ("source", "scenarios", "seeds", "failures", "uncovered"):
                require(campaign[field] == right["campaign"][field], f"Campaign differs in {field}")
            require(campaign["seeds"] == [0, DEFAULT - 1] and campaign["scenarios"] == DEFAULT
                    and campaign["failures"] == 0 and campaign["uncovered"] == [],
                    "Incomplete fault campaign")


def api(endpoint):
    return json.loads(command("gh", "api", f"repos/{REPO}/{endpoint}", capture=True, timeout=60))


def candidate(pr, sha):
    commit = api(f"git/commits/{sha}")
    require(pr["base"]["ref"] == "main" and
            [parent["sha"] for parent in commit["parents"]] == [pr["base"]["sha"], pr["head"]["sha"]],
            "Tested merge does not match the current PR base and head")
    return commit["tree"]["sha"]


cancelled = 0


def install_handlers():
    def cancel(signum, frame):
        global cancelled
        cancelled = cancelled or signum

    for sig in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, cancel)


def command(*args, cwd=None, env=None, capture=False, timeout=None):
    """Defer cancellation across process creation and temporary directory cleanup."""
    if cancelled:
        raise SystemExit(128 + cancelled)
    with subprocess.Popen(args, cwd=cwd, env=env, start_new_session=True, text=True,
                          stdout=subprocess.PIPE if capture else None) as child:
        deadline = time.monotonic() + timeout if timeout else None
        output = None
        while not cancelled and (deadline is None or time.monotonic() < deadline):
            try:
                output, _ = child.communicate(timeout=0.2)
                break
            except subprocess.TimeoutExpired:
                continue
        if cancelled or child.returncode is None:
            with suppress(ProcessLookupError):
                os.killpg(child.pid, signal.SIGTERM)
            with suppress(subprocess.TimeoutExpired):
                child.wait(timeout=5)
            with suppress(ProcessLookupError):
                os.killpg(child.pid, signal.SIGKILL)
            if cancelled:
                raise SystemExit(128 + cancelled)
            raise ValueError(f"Timed out running {args[0]} {args[1]}")
        require(child.returncode == 0, f"Failed {args[0]} {args[1]} during replay")
        return (output or "").strip()


def require_trusted(pr, tree):
    if command("git", "rev-parse", "HEAD^{tree}", capture=True) == tree:
        return
    message = "Candidate differs from trusted history. Supply LOCAL from a trusted verification."
    require(pr["merged"] is True and re.fullmatch("[0-9a-f]{40}", pr["merge_commit_sha"]), message)
    merge = pr["merge_commit_sha"]
    command("git", "merge-base", "--is-ancestor", merge, "HEAD")
    history = command("git", "show", "-s", "--format=%T %P", merge, capture=True)
    require(history.split() == [tree, pr["base"]["sha"], pr["head"]["sha"]], message)


def replay(sha, tree, checkout, pr):
    overrides = command("git", "rev-parse", "--local-env-vars", capture=True).splitlines()
    require(not os.environ.keys() & set(overrides), "Clear local Git environment overrides before replay")
    require_trusted(pr, tree)
    # A standalone checkout leaves no worktree registration in the caller's repository.
    command("git", "init", str(checkout))
    command("git", "fetch", "--depth=1", f"https://github.com/{REPO}.git", sha, cwd=checkout, timeout=120)
    require(command("git", "rev-parse", sha + "^{tree}", cwd=checkout, capture=True) == tree,
            "Fetched candidate tree mismatch")
    command("git", "checkout", "--detach", sha, cwd=checkout)
    env = os.environ.copy()
    for key in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL", "MAKEOVERRIDES"):
        env.pop(key, None)
    for target in ("setup-spring", "verify"):
        command("make", target, cwd=checkout, env=env)
    return json.loads((checkout / REPORT).read_text())


def latest_run(head):
    runs = api(f"actions/workflows/host.yml/runs?event=pull_request&head_sha={head}&per_page=1")
    require(runs["workflow_runs"], "No Host checks for this PR head")
    run = runs["workflow_runs"][0]
    require(run["head_sha"] == head and run["status"] == "completed" and run["conclusion"] == "success",
            "Latest Host checks have not passed for this head")
    return str(int(run["id"])), int(run["run_attempt"])


def check_pr(number, local):
    pr = api(f"pulls/{number}")
    head = pr["head"]["sha"]
    run_id, attempt = latest_run(head)
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        command("gh", "run", "download", run_id, "-R", REPO, "-n", "host-verification",
                "-D", str(root / "hosted"), timeout=120)
        hosted = json.loads((root / "hosted/verification.json").read_text())
        sha = revision(hosted)
        tree = candidate(pr, sha)
        print(f"PR #{number}, run {run_id}, tested merge {sha}", flush=True)
        report = json.loads(local.read_text()) if local else replay(sha, tree, root / "candidate", pr)
        compare(report, hosted)
        current = api(f"pulls/{number}")
        require(current["base"]["ref"] == "main" and
                all(current[key]["sha"] == pr[key]["sha"] for key in ("base", "head")),
                "PR changed during comparison")
        require(latest_run(head) == (run_id, attempt), "Host checks changed during comparison")
        if cancelled:
            raise SystemExit(128 + cancelled)
        skips = sum(len(stage["optional_skips"]) for stage in report["checks"])
        print(f"Matched {len(CHECKS)} stages and seeds 0–{DEFAULT - 1}. "
              f"{skips} optional skips. Skipped claims remain unverified.")


if __name__ == "__main__":
    install_handlers()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pr", type=int)
    parser.add_argument("--local", type=Path)
    args = parser.parse_args()
    try:
        require(args.pr > 0, "Supply a positive PR number")
        check_pr(args.pr, args.local)
    except (OSError, subprocess.SubprocessError, KeyError, TypeError, IndexError, json.JSONDecodeError):
        sys.exit("Could not verify PR evidence. Check GitHub access, artifact, report and local setup.")
    except ValueError as error:
        sys.exit(str(error))
