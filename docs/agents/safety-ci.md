# Required safety checks

## Before implementation

Static analysis for [#43](https://github.com/xyztomi/system-85/issues/43) at eeb1e90. The [workflow](../../.github/workflows/host.yml) runs desktop and macos independently. Since a76a598 the latter invokes [the local reporter](../../tools/verify.py). [Earlier controls](verification-efficiency.md) caught partial launcher and required skip false passes. The [main run](https://github.com/xyztomi/system-85/actions/runs/52951717739) passed both jobs from GitHub Actions app 15368, yet the effective branch rules and rulesets were empty and classic protection returned 404. Admin access was available. No merge enforcement.

[GitHub's troubleshooting guide](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks) warns that a dependent job may skip on failure. Use an unconditional final job with needs and always(). First run its shell decision locally with synthetic failure and skip results. Expect only two successful jobs with positive evidence of required steps on the current SHA to pass. Stop if missing evidence passes or private output enters the summary. Independently check live rules and blocked PRs before closing. No installation or hardware changes.

## Reproduce a PR run

Use a trusted clean checkout of the tested commit. For a PR, fetch
`refs/pull/NUMBER/merge` from origin and compare its SHA with the summary before
using it. The merge commit can change as either branch advances. Use the
[host setup](../../CONTRIBUTING.md#verification), then run

```sh
make check-desktop
make handbook
make setup-spring
make verify VERBOSE=1
python3 tools/ci_summary.py "$(git rev-parse HEAD)"
git diff --check HEAD^1 HEAD
make visual-review BASE=HEAD^1
```

The last two commands are PR comparisons. Compare the nine results and fault
seeds against the same revision's host-verification artifact. The
[host suite](../../installer/tests/host_suite.py) includes synthetic firmware
profile, branch relocation and version mismatch checks in
[test_core](../../installer/tests/test_core.py). Missing image, package and key
fixtures leave their claims unverified. Never upload private inputs or raw local
logs. The hosted run uses the public checkout. The summary prints fixed stage
labels and counts, with skipped case IDs in the sanitized report.

Run `python3 -m unittest tools.test_safety_ci tools.test_verify` for simulated
outcomes including a compiler failure, skipped required spring test, partial
report and optional fixture omissions. The final safety job checks desktop and
macos conclusions plus the build, verifier, summary and upload outcomes. A
cancelled workflow may leave no result. Require a fresh successful run.
Review changes to workflow and verifier code since an Actions app restriction
alone cannot distinguish workflows with identical job names.

## Activate and verify

Run `python3 tools/check_safety_rules.py` separately with maintainer access.
It reads [effective rules and ruleset details](https://docs.github.com/en/rest/repos/rules)
and exits nonzero for missing or unreadable evidence. It checks this project's
strict ruleset configuration only. Inspect classic protection separately with
`gh api repos/xyztomi/system-85/branches/main/protection`.

After the safety job has run on a PR and the owner approves activation,
review the [ruleset](../../.github/safety-ruleset.json). If the rule is still
absent, create it once with
`gh api --method POST repos/xyztomi/system-85/rulesets --input .github/safety-ruleset.json`.
This requires an up-to-date branch and the GitHub Actions safety check on main
without listed bypass actors. Repeat the read-only audit.

Before closing #43, use a disposable unmerged PR against main. First force
the desktop build step to exit 1, then on a separate revision set that step's
condition to false. For each revision require the expected step outcome,
a failed safety job and BLOCKED from
`gh pr view NUMBER -R xyztomi/system-85 --json headRefOid,mergeStateStatus,statusCheckRollup`.
Compare with a clean control on the same base and inspect any other blockers.
Do not attempt a merge. Close the temporary PR and record run links, tested
SHAs, audit result, tool versions and limitations. Keep the issue open if
permissions, shared-revision evidence or enforcement remain unresolved.
