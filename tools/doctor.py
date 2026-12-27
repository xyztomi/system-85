"""Read-only preflight and post-merge checks for the maintainer checkout."""
import argparse
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "installer"))
sys.path.insert(0, str(ROOT / "developer/gen"))
from font_paths import noto_paths
from gx80inst import package, paths

REPO = "xyztomi/system-85"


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


def check_host_run(sha):
    runs = json.loads(run("gh", "run", "list", "-R", REPO, "--workflow", "host.yml",
                          "--branch", "main", "--event", "push", "--commit", sha,
                          "--limit", "1", "--json", "headSha,status,conclusion,url"))
    require(runs, f"No Host checks push run found for main {sha}. Retry make finish.")
    latest = runs[0]
    require(latest["headSha"] == sha, f"Host checks returned a different commit than {sha}")
    status = latest["status"]
    url = latest["url"]
    require(status == "completed", f"Host checks {status} at {url}. Retry make finish when complete.")
    conclusion = latest["conclusion"]
    require(conclusion == "success", f"Host checks {conclusion} at {url}")
    print("Host checks passed:", url)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--finish", action="store_true")
    args = parser.parse_args()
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
        print("Open issues:", run("gh", "issue", "list", "-R", REPO) or "none")
        check_host_run(remote)


if __name__ == "__main__":
    main()
