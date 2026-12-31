# Contributing to SYSTEM 85

SYSTEM 85 is an independent project based on [NOVA](https://github.com/frxncyyy/nova) for the GX85. The first [development milestone](https://github.com/xyztomi/system-85/issues/1) covers menu reliability, favourites and macOS tooling.

## Camera identity

Use **SYSTEM 85** on GitHub and in the camera's About screen. Desktop windows use SYSTEM 85 Installer and SYSTEM 85 Webcam. The original filenames, user data paths and camera protocol identifiers stay compatible.

- Start directly in the camera experience. Add no project logo, branded startup message or splash screen.
- Keep the shooting display, menus and controls free of project and manufacturer branding. Name actions by what they do. For example, use “Settings” and “Reset settings” where the scope is clear.
- Show the project name, version and original NOVA credits in About. Preserve upstream attribution in documentation and retain the complete [license](LICENSE), including the Commons Clause.
- Keep existing file names, settings keys and firmware identifiers compatible. A display name change alone is no reason to rename them.

## GitHub Flow

Keep `main` ready to use. Each change goes through a short-lived branch and a pull request on [SYSTEM 85](https://github.com/xyztomi/system-85). The `upstream` remote points to the original NOVA project.

1. Pick an unblocked [ticket](https://github.com/xyztomi/system-85/issues). Read its parent spec and acceptance criteria. Run `make doctor` and preserve unrelated edits.
2. Fetch the latest main branch and branch from it. For example, for issue #2 run `git fetch origin main` followed by `git switch --no-track -c fix/2-macos-simulator origin/main`.
3. Make focused commits and run the [relevant checks](#verification). Before UI review, run `make check-ui`. For UI changes, attach before and after frames or link the corresponding CI artifacts. Identify anything that still needs hardware verification.
4. After implementing the ticket, update the affected user guides and developer instructions in the same PR. Check commands, messages and links against the implementation. Update the [session handoff](docs/agents/handoff.md) when future work depends on a new workflow or limitation. Keep issue status on GitHub.
5. Follow the [documentation review](#documentation-review) checks. Have independent reviewers check the same commit against the spec and the repository standards. Separate defects from optional refactors. For a defect, give the failing journey or documented rule and its location. Group related findings from both reviews into one fix, rerun the affected checks and review the updated range. Record why you defer a suggestion. A style preference alone need not trigger another commit.
6. Push with `git push -u origin HEAD`. Open a PR against `xyztomi/system-85:main`. With GitHub CLI, specify `gh pr create -R xyztomi/system-85 --base main` to avoid targeting the original project.
7. Link the ticket, summarize the user-visible change and record test results. Use `Closes #2` only if the PR completes that ticket. Keep the parent spec open while work remains.
8. Address review feedback and check results before merging. After merge, switch to `main` and run `git pull --ff-only origin main`. Follow [branch cleanup and delivery verification](docs/verification.md#delivery-verification) and report outstanding work.

For changes inspired by upstream PRs, consult the [adoption review](docs/agents/adoption-review.md) and recheck the exact revision before porting.

## Documentation review

- Identify which controls and downloads belong to upstream NOVA and which require a SYSTEM 85 build. Check the surrounding headings and introductory claims as well as the edited paragraph.
- Match each testing claim to the evidence. Name the simulator or stubbed tools when used. For hardware reports, identify the device, firmware or platform tested and what remains unverified.
- Follow the same task through the user guide, troubleshooting, website and packaged instructions where applicable. Check that names, success messages and recovery steps agree with the implementation.

## Verification

For the required PR result and the independent live rules audit, see [safety CI](docs/agents/safety-ci.md).

Run these commands from the Git root. For host checks use Make, a C compiler and Python 3.11 or newer. CI uses macOS and Python 3.13. For the shared [verification stages](docs/agents/verification-efficiency.md), run `make setup-spring` once and `make verify`. CI also checks the handbook and desktop separately. The extra checks require `uvx` (included in uv), Clang with ARM support and the host sanitizer runtimes. Legacy screenshot scripts additionally use Pillow.

| Command | What it checks |
| --- | --- |
| `make verify` | Runs typecheck, check, check-arm-12, check-arm-13, test-arm-failure, check-offline, test-arm-spring, test-spring-controls and test-sanitize in sequence. Use `make verify VERBOSE=1` to stream raw output. See [host evidence](docs/verification.md#local-host-report) for JSON output and limitations. |
| `make compare-verification PR=60` | Compare the [tested merge](docs/agents/safety-ci.md#reproduce-a-pr-run) with GitHub’s host-verification report. Requires GitHub access and a trusted matching tree or a saved local report. |
| `make doctor` | Read-only maintainer preflight. Reports branch, edits, compiler, Python, unzip, optional [language fonts](developer/DEVELOPERS.md#language-pack-fonts), release ZIP and firmware availability, signed-in GitHub account and permission. Fixture checks report presence only. Checks origin fetch and push URLs and the GitHub CLI target. Requires network access. |
| `make check-docs` | Checks local links, heading anchors, screenshots, website assets and documented Make targets offline. Runs in `make check`. |
| `make handbook` | Builds the searchable Pages guides with uv and Zensical. Checks rendered links, screenshots and search coverage. Runs in CI. |
| `make verify-pages` | Rebuilds the handbook and checks the live root, pages, linked assets, search workers and search index with curl. Run after deployment. Retries stale or failed responses with fresh query strings after 2, 4 and 8 seconds. |
| `make check-desktop` | Builds Installer and Webcam with the .NET 8 SDK and runs headless Avalonia layout checks in light and dark themes at minimum and default sizes. Covers welcome, firmware selection, recovery, webcam ready and error states. No device required. |
| `make visual-review` | Renders a trusted Git revision and the working tree with uv and Pillow. Open `developer/out/visual-review/index.html` for before, after and changed pixels. Leaves baselines untouched. |
| `make check-ui` | Pre-review UI checks. Compares generated film data and English strings, compiles ARM sources and runs simulator checks, including sanitized interactions, springs and display handoffs. |
| `make test-films` | Builds the simulator and runs the film favourites and RECENT interactions. |
| `make check-films` | Compares filmdb.c and filmdb.h against [offline generation](developer/DEVELOPERS.md#film-favourites) with cached ratings. Runs in `make check` and macOS CI without writing files. |
| `make check-strings` | Compares the generated English keys with the language pack reader and reports missing and stale translations without Pillow or fonts. Runs in `make check` and macOS CI. |
| `make docs-shots SHOTS=lut` | Regenerates matching documentation PNGs and website WebPs using uv, Python 3.13 and pinned Pillow. Review the resulting image diff. |
| `make simulator` | Builds the menu simulator with host substitutes. |
| `make screenshot` | Renders fifteen 720 × 480 PPMs under `developer/out/screens/` without optional firmware or packs. |
| `make visual` | Checks dimensions and RGB hashes for Home, film shelf, Live LUT, Interface, the HUD startup chip and Video reached by touch and buttons. Checks empty, populated and reordered RECENT frames. Checks the unstarred, starred and empty film shelves and exercises film and LUT favourites through simulated card restarts and a 340-entry library. |
| `make typecheck` | Requires `make setup-spring` first. Runs pinned ty on the ARM runner, release tools, maintainer checks and their tests. The first run may download ty. |
| `make check-arm` | Attempts both shared Cortex-A7 builds even if one fails. Run `make check-arm-12` or `make check-arm-13` for one version. No address relocation, linking or execution. |
| `make test-arm-failure` | Injects a 1.2 compiler error in a temporary source copy and requires a failed combined command, no 1.2 objects and complete 1.3 output. |
| `make setup-spring` | Install pinned Unicorn and pyelftools wheels with uv for offline verification and spring type checking. |
| `make test-spring-controls` | Exercise missing setup, a forced skip and cancellation during compilation and sandbox execution in disposable checkouts. |
| `make test-arm-spring` | Compare all 26 host cases with [sandboxed ARM execution](docs/verification.md#arm-spring-experiment-for-36). |
| `make test-interruptions` | Run just the [restart tests](docs/agents/interruptions.md) under the same isolation probes. |
| `make test-installer` | Run guided flow, demo engine and [restart tests](docs/agents/interruptions.md) after both isolation probes. Use `make check-offline` for launcher failure controls and lifecycle coverage. |
| `make check-lifecycle` | Runs `make typecheck` after spring setup and starts `make test-lifecycle` only on success. |
| `make test-faults` | Runs 32 [seeded virtual camera scenarios](docs/agents/seeded-faults.md) and a regression. Use `make stress-faults` for 4096. |
| `make test-lifecycle` | Runs the [virtual camera profile and lifecycle scenarios](docs/agents/virtual-camera.md) after the offline isolation probes. |
| `make check-offline` | Runs virtual camera, guided flow and demo engine tests in an isolated macOS process. See [isolation and skips](docs/verification.md#isolated-installer-checks). |
| `make test-sanitize` | Runs display handoffs, spring checks and all simulator checks with AddressSanitizer and UndefinedBehaviorSanitizer. A diagnostic fails the run. |
| `make test-packaging` | Runs offline release and archive tests without a shipped ZIP. Direct launcher tests need a POSIX shell and unzip. |
| `make test-display` | Exercises display release and reopen with controlled GUI timing on the host. |
| `make test-spring` | Checks list and highlight jumps, reversals, single rows and picker sheets on the host. |
| `make test` | Runs display, spring, maintainer preflight and finish, release tooling and installer platform, CLI and core suites. Missing optional fixtures are reported as skips. |
| `make check` | Runs host tests, visual comparisons and a working tree whitespace check. |
| `make finish` | After merge, checks for a clean main matching GitHub and leftover merged local branches. Lists local branches, open issues and PRs for review. Requires a successful Host checks push run for that exact main commit and a verified strict safety rule. For a merge commit, pass `PR` and `REVIEWED` as described under [delivery verification](docs/verification.md#delivery-verification) to wait for CI and check the reviewed head, branches and closing issues. |

Run `make check-docs` from the Git root. It scans Markdown inline links, ATX headings (starting with `#`), embedded HTML, site HTML and CSS URLs. It checks literal root Makefile targets in inline code and fenced examples, plus simple `make` commands in plain-text READMEs. External URLs and dynamically generated references need separate review.

Desktop checks and packaging look for dotnet in `DOTNET_ROOT`, in `$SYSTEM85_DOTNET_CACHE/dotnet` when configured, on PATH, in `~/.dotnet` and finally in `tools/release/.cache/dotnet`. Install the SDK first. NuGet needs network access on first restore. The repository-local SDK uses `tools/release/.cache/nuget` unless `NUGET_PACKAGES` is set.

For a disposable worktree, run `export SYSTEM85_DOTNET_CACHE="$PWD/tools/release/.cache"` from the original trusted checkout before changing directories. Run `make check-desktop` in the worktree. This shares the SDK and the nuget directory. CLI state defaults to the worktree’s own cache and builds stay in the worktree. Explicit `DOTNET_ROOT`, `NUGET_PACKAGES` and `DOTNET_CLI_HOME` retain precedence. Use only a trusted cache since it supplies executable code.

Use `make visual-review` for uncommitted edits or `make visual-review BASE=origin/main` for a branch. The command runs the selected revision's build scripts. PRs upload a `visual-review` artifact comparing the merge result to its first parent. Review changed frames before accepting a new baseline. Run `make simulator` then `python3 developer/host/screens.py --update` for intentional changes. Review the JSON diff and rerun `make check`. CI uploads PNGs even when comparisons fail. The HUD preview covers the simulated chip only. No host check verifies camera timing.

### Optional integration checks

Use `make test-release` to require the packaged NOVA ZIP. Run `make check-offline` for guided flow and demo protocol tests. Unrestricted discovery falls outside the isolated workflow. Report skips and keep private fixtures out of Git.

## Source previews

The inherited v1.0.0 belongs to NOVA. The first SYSTEM 85 [source preview](https://github.com/xyztomi/system-85/releases/tag/v1.1.0-preview.1) points to 5692c0d, verified by [Host checks](https://github.com/xyztomi/system-85/actions/runs/53056965904). The GitHub CLI lookup by workflow, main push and full commit returned success for that revision. A branch-wide green run could belong to an older commit, so require the exact SHA. The [release command](https://cli.github.com/manual/gh_release_create) accepts existing tags, so reserve a new tag first and refuse collisions.

After Host checks pass on main, open **Actions → Publish source preview → Run workflow**. Select main and enter a fresh tag such as `v1.1.0-preview.2`. The workflow publishes a source-only prerelease with generated changes. Ordinary merges do not publish. Preview numbers are chosen manually.

If publication fails after tag creation, verify the tag against the run SHA and inspect Releases for a draft before finishing the prerelease manually. Keep the safety notice and leave published tags in place.
