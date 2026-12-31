"""Read-only preflight and post-merge checks for the maintainer checkout."""
import argparse
import json
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

import check_safety_rules

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "installer"))
sys.path.insert(0, str(ROOT / "developer/gen"))
from font_paths import noto_paths
from gx80inst import package, paths

REPO = "xyztomi/system-85"
ISSUE_LIMIT = 500


def run(*args):
    return subprocess.check_output(args, text=True, timeout=30).strip()


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def report_fixtures():
    print("unzip:", shutil.which("unzip") or "missing (launcher execution test will skip)")
    for font in noto_paths():
        print("Optional language font", font, "found" if font.is_file() else "missing (set SYSTEM85_NOTO_DIR)")
    release = paths.bundled_nova()
    print("Optional NOVA ZIP:", "found" if release and release.is_file() else "missing (make test-release)")
    targets = json.loads(paths.targets_file().read_text())
    for profile in targets["firmware"]:
        found = any(p.is_file() for p in package.official_candidates(profile))
        print("Optional firmware", profile["id"], "candidate found" if found else "missing")


def verify_delivery(number, reviewed, sha):
    fields = "state,baseRefName,headRefName,headRefOid,mergeCommit,closingIssuesReferences"
    pr = json.loads(run("gh", "pr", "view", str(number), "-R", REPO, "--json", fields))
    require(pr["state"] == "MERGED" and pr["baseRefName"] == "main"
            and pr["mergeCommit"]["oid"] == sha, "Expected the PR merge at the tip of main")
    require(pr["headRefOid"] == reviewed and run("git", "rev-parse", "HEAD^2") == reviewed,
            "Merge does not contain the reviewed head as second parent")
    branch = pr["headRefName"]
    require(branch and branch not in run("git", "branch", "--format=%(refname:short)").splitlines()
            and not run("git", "ls-remote", "--heads", "origin", f"refs/heads/{branch}"),
            f"Check local and remote branch cleanup for {branch}")
    for issue in pr["closingIssuesReferences"]:
        repo = issue["repository"]
        require(repo["owner"]["login"] + "/" + repo["name"] == REPO, "Check external issue manually")
        ticket = str(issue["number"])
        require(run("gh", "issue", "view", ticket, "-R", REPO, "--json", "state", "--jq", ".state")
                == "CLOSED", f"Issue #{ticket} still open")
    print(f"Verified PR #{number} at {sha}")


def report_unblocked(number=31, *, tree=False):
    issues = json.loads(run("gh", "issue", "list", "-R", REPO, "--state", "all", "--limit", str(ISSUE_LIMIT + 1),
                            "--json", "id,number,title,state,parent,blockedBy"))
    require(len(issues) <= ISSUE_LIMIT, "Repository exceeds issue limit, check dependencies manually")
    parent = next((item for item in issues if item["number"] == number), None)
    if parent is None:
        raise SystemExit(f"Issue #{number} not found in {REPO}")
    children = []
    for issue in sorted(issues, key=lambda item: item["number"]):
        if not issue["parent"] or issue["parent"]["id"] != parent["id"]:
            continue
        blockers = issue["blockedBy"]
        require(len(blockers["nodes"]) == blockers["totalCount"], "Incomplete blocker list")
        pending = [f"#{item['number']}" for item in blockers["nodes"] if item["state"] != "CLOSED"]
        children.append((f"#{issue['number']} {issue['title']}", issue["state"], pending))
    if tree:
        print(f"#{number} {parent['title']} [{parent['state']}]")
        for name, state, pending in children:
            detail = " blocked by " + ", ".join(pending) if pending else ""
            print(f"  {name} [{state}]{detail}")
    print(f"Unblocked children of #{number}:")
    for name, state, pending in children:
        if state == "OPEN" and not pending:
            print(name)


def check_host_run(sha, wait=False):
    deadline = time.monotonic() + 900
    previous = None
    heartbeat = 0.0
    while True:
        latest = host_run(sha)
        if latest and latest["status"] == "completed":
            require(latest["conclusion"] == "success", f"Host checks {latest['conclusion']} at {latest['url']}")
            print("Host checks passed:", latest["url"])
            return
        status = f"{latest['status']} at {latest['url']}" if latest else f"No Host checks push run for {sha}"
        now = time.monotonic()
        require(wait and now < deadline, f"{status}. Retry make finish when complete.")
        if status != previous or now >= heartbeat:
            print(status, flush=True)
            previous, heartbeat = status, now + 60
        time.sleep(15)


def host_run(sha):
    runs = json.loads(run("gh", "run", "list", "-R", REPO, "--workflow", "host.yml",
                          "--branch", "main", "--event", "push", "--commit", sha,
                          "--limit", "1", "--json", "headSha,status,conclusion,url"))
    if not runs:
        return None
    latest = runs[0]
    require(latest["headSha"] == sha, f"Host checks returned a different commit than {sha}")
    return latest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--finish", action="store_true")
    mode.add_argument("--tickets", type=int, metavar="NUMBER", help="List child issues and outstanding blockers")
    parser.add_argument("--pr", type=int)
    parser.add_argument("--reviewed")
    args = parser.parse_args()
    if args.pr is not None or args.reviewed is not None:
        require(args.finish and args.pr and args.pr > 0 and args.reviewed,
                "Use --finish --pr NUMBER --reviewed FULL_SHA together")
    if args.tickets is not None:
        require(args.tickets > 0, "Expected a positive issue number")
        require(shutil.which("gh"), "Missing gh")
        report_unblocked(args.tickets, tree=True)
        return
    for tool in ("cc", "make", "git", "gh"):
        require(shutil.which(tool), f"Missing {tool}")
    require(sys.version_info >= (3, 11), "Use Python 3.11 or newer")
    print(platform.machine(), platform.python_version(), run("cc", "--version").splitlines()[0])
    report_fixtures()
    branch = run("git", "branch", "--show-current")
    status = run("git", "status", "--short")
    print(branch or "Detached HEAD", status or "clean", sep="\n")
    for option in ([], ["--push"]):
        urls = run("git", "remote", "get-url", *option, "--all", "origin").splitlines()
        allowed = [prefix + REPO for prefix in ("https://github.com/", "git@github.com:", "ssh://git@github.com/")]
        require(len(urls) == 1 and urls[0].removesuffix(".git") in allowed,
                f"Check origin fetch and push URLs. Expected {REPO}")
    repo = json.loads(run("gh", "repo", "view", "--json", "nameWithOwner,viewerPermission"))
    user = run("gh", "api", "user", "--jq", ".login")
    print(user, repo["nameWithOwner"], repo["viewerPermission"])
    require(repo["nameWithOwner"] == REPO, f"Run gh repo set-default {REPO}")
    require(repo["viewerPermission"] in ("ADMIN", "MAINTAIN", "WRITE"), "Check active GitHub account")
    if args.finish:
        require(branch == "main" and not status, "Expected clean main after merge")
        remote = run("git", "ls-remote", "--exit-code", "origin", "refs/heads/main").split()[0]
        require(run("git", "rev-parse", "HEAD") == remote, "Local main differs from GitHub")
        merged = run("git", "branch", "--merged", "main", "--format=%(refname:short)")
        leftover = set(merged.splitlines()) - {"main"}
        require(not leftover, f"Review merged local branches: {sorted(leftover)}")
        print("Remaining local branches:", run("git", "branch", "--format=%(refname:short)"))
        print("Open pull requests:", run("gh", "pr", "list", "-R", REPO) or "none")
        if args.pr:
            verify_delivery(args.pr, args.reviewed, remote)
        else:
            print("Open issues:", run("gh", "issue", "list", "-R", REPO) or "none")
        check_host_run(remote, wait=bool(args.pr))
        check_safety_rules.require_enforced()
        if args.pr:
            require(run("git", "ls-remote", "--exit-code", "origin", "refs/heads/main").split()[0] == remote,
                    "GitHub main moved during verification")
            report_unblocked()


if __name__ == "__main__":
    main()
