# Required safety checks

## Before implementation

Static analysis for [#43](https://github.com/xyztomi/system-85/issues/43) at eeb1e90. The [workflow](../../.github/workflows/host.yml) runs desktop and macos independently. Since a76a598 the latter invokes [the local reporter](../../tools/verify.py). [Earlier controls](verification-efficiency.md) caught partial launcher and required skip false passes. The [main run](https://github.com/xyztomi/system-85/actions/runs/52951717739) passed both jobs from GitHub Actions app 15368, yet the effective branch rules and rulesets were empty and classic protection returned 404. Admin access was available. No merge enforcement.

[GitHub's troubleshooting guide](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks) warns that a dependent job may skip on failure. Use an unconditional final job with needs and always(). First run its shell decision locally with synthetic failure and skip results. Expect only two successful jobs with positive evidence of required steps on the current SHA to pass. Stop if missing evidence passes or private output enters the summary. Independently check live rules and blocked PRs before closing. No installation or hardware changes.

## Reproduce a PR run

Run `make compare-verification PR=60` with the desired PR number and an
authenticated GitHub CLI. The [comparison](../../tools/compare_verification.py)
downloads the host-verification artifact only if the latest PR run for that
head passed. It checks the tested commit’s parents against
the PR base and head. Automatic replay requires the tree of local HEAD or a merged PR whose
GitHub merge commit is an ancestor of HEAD with exactly the tested parents
and tree. It runs `make setup-spring` and `make verify` in a temporary standalone
checkout, excluding uncommitted changes. Clear repository-specific Git environment
overrides such as `GIT_DIR` and `GIT_WORK_TREE` before replay. The PR and run attempt must remain
current through comparison.
It checks the nine stage results, test counts, skipped IDs, findings, offline
boundaries, fault source and seeds. Tool versions and timings may differ.

For other trees or a previously verified revision, use
`make compare-verification PR=60 LOCAL=/path/to/verification.json` with a
trusted clean report for that exact test merge. This skips checkout and execution.
Missing or expired artifacts cannot establish a match. Desktop, handbook,
whitespace and visual comparisons remain separate.

To run all steps manually, use a trusted clean checkout of the tested commit. For a PR, fetch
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

Both forms of `make finish` audit live rules after a successful main push run.
Run `python3 tools/check_safety_rules.py` for just the audit with maintainer access.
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

To repeat the [#43 controls](https://github.com/xyztomi/system-85/pull/61), use a disposable unmerged PR against main. First force
the desktop build step to exit 1, then on a separate revision set that step's
condition to false. For each revision require the expected step outcome,
a failed safety job and BLOCKED from
`gh pr view NUMBER -R xyztomi/system-85 --json headRefOid,mergeStateStatus,statusCheckRollup`.
Compare with a clean control on the same base and inspect any other blockers.
Do not attempt a merge. Close the temporary PR and record run links, tested
SHAs, audit result, tool versions and limitations. Keep the issue open if
permissions, shared-revision evidence or enforcement remain unresolved.

## Follow-up experiments at 4ccc027

Static analysis under [#31](https://github.com/xyztomi/system-85/issues/31).
The shell tests passed after replacing the build output with the desktop job
result and after removing the final always condition in temporary copies.
[The live skip control](https://github.com/xyztomi/system-85/actions/runs/52956098994)
shows why the step matters. Require both mutations to fail offline. Simulate a
green push with absent rules in both finish modes. Keep offline tests independent
of GitHub access.

[PR #60](https://github.com/xyztomi/system-85/pull/60) tested 0531b4a, then merged
as 4ccc027 with the same tree. The Actions run lists the PR head and an empty
pull_requests array. Check both parents of the reported candidate against the
PR before replay. Compare the two clean reports, changing one field at a time.
Allow tool version and timing differences. Stop on an unexpected tree before
checkout, on mismatched evidence or if diagnostics expose private values.
The desktop SDK selector checks DOTNET_ROOT and a checkout-local cache. Try
sharing only SDK and NuGet inputs with a disposable checkout. Keep CLI state
and build outputs local.

Simulation and isolated ARM emulation on arm64 macOS 27.2.1, Python 3.15.3
matched [the hosted run](https://github.com/xyztomi/system-85/actions/runs/52955466134)
for 0531b4a across nine stages and seeds 0–31. Both automatic replay and
a saved report matched. A saved 9fffba1 report failed the revision check.
The 29 optional skips and known disconnect findings remain. The offline
workflow tests now reject both wiring mutations and cover both finish modes
with missing rules.

Review at 406c7b8 reproduced a refusal for #60 once the new command itself
changed HEAD. Try a local ancestor with the exact GitHub merge SHA, parents
and tree as a second trust source. Reject a different history or tree. A
signal during worktree registration could also leave administrative state
behind. Use a standalone temporary repository and stop a waiting substitute
during checkout and verification. Require child exit, temporary cleanup and
no comparison success.

At d4698fe, `make test-spring-controls VERBOSE=1` timed out waiting for all
three readiness markers. The quiet command passed. A disposable probe read
the undrained output only through the offline_faults heading. Redirecting
output let the compiler control reach readiness in under a second. Capture
the reporter in a private temporary file and require all five controls to
pass with verbose output, unchanged deadlines and the same cleanup checks.
