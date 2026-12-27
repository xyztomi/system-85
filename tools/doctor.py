"""Read-only preflight and post-merge checks for the maintainer checkout."""
import argparse
import json
import platform
import shutil
import subprocess
import sys

REPO = "xyztomi/system-85"


def run(*args):
    return subprocess.check_output(args, text=True, timeout=30).strip()


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--finish", action="store_true")
    args = parser.parse_args()
    for tool in ("cc", "make", "git", "gh"):
        require(shutil.which(tool), f"Missing {tool}")
    require(sys.version_info >= (3, 11), "Use Python 3.11 or newer")
    print(platform.machine(), platform.python_version(), run("cc", "--version").splitlines()[0])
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


if __name__ == "__main__":
    main()
