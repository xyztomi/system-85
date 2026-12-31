# Evidence and verification

Start with the [#31 results](verification-results.md) for completed work, findings and recorded counts through d3a28e8. This page retains the original plan and experiments alongside current verification procedures.

## Before implementation

Define the claim and what would disprove it. Inspect the relevant code and tests, primary documentation, prior implementations and reported failures. Check that sources apply to the exact version and environment. Record links, revisions, conflicting findings and remaining assumptions in the ticket or change notes.

When no reliable precedent turns up, record where you looked and what is unknown. Design the smallest reversible, isolated experiment with a predicted result, an independent comparison or invariant, and explicit stop conditions. Test failure cases first. Preserve inputs and results for review. If the observations disagree, stop expanding scope and investigate. Original work stays within the [safety boundaries](safety.md).

## Classify each claim

| Evidence | Required detail |
| --- | --- |
| Hardware verified | Direct observation on an identified body, firmware, build and host |
| Upstream reported | Original report, revision and tested configuration |
| Emulation verified | Executed target instructions, emulator version and modeled dependencies |
| Simulation verified | Exercised scenarios and substituted components |
| Static analysis | Inspected revision, files and reasoning |
| Unverified | Missing evidence or unresolved contradiction |

Record the expected and observed outcome, command, environment, revision, input or random seed and scope limits. Keep failures and skips visible. A claim can have several sources. Keep upstream observations distinct from local results.

## Baseline and proposed checks

Static analysis at `5493391` found the following gaps. This is a plan, not a test report.

- The [host workflow](../.github/workflows/host.yml) uses the [Makefile](../Makefile). Its installer subset omits [flow](../installer/tests/test_flow.py) and [engine](../installer/tests/test_engine.py) tests. Audit their isolation and dependencies before including them. Exercise declines, interrupted steps, restart and safe refusal.
- At baseline, `make check-arm` compiled only v1.2 objects. See the [dual configuration check](#arm-compilation-experiment-for-35) for the [target camera](safety.md#target-camera). For a first execution experiment, compare the ARM version of [spring_step](../developer/src/ui.c) with the [host cases](../developer/test/ui/spring.c) frame by frame. Check bounds and settling independently. [Unicorn](https://www.unicorn-engine.org/) supports ARM execution. [QEMU documents board-specific limitations](https://www.qemu.org/docs/master/system/target-arm.html). Matching arithmetic cannot establish camera timing or boot behavior.
- See [seeded replay](agents/seeded-faults.md) for reproducible randomized failures for storage, communication, malformed input and restart state. Save failing seeds and turn minimized cases into regression tests.

Require every change to pass applicable automated checks before merge, including compilation, sanitizer runs, regressions, isolation, simulated failures and firmware invariants. Verify merge enforcement separately from workflow execution. Report unavailable optional fixtures as skipped and leave dependent claims unverified. A skipped required check blocks merge.

## Phased verification plan

Keep the core suite free and runnable locally on macOS without a camera or proprietary firmware. After initial dependency setup, it must run offline. Keep optional fixture tests separate. GitHub checks should invoke the same local commands.

Follow the [approved ticket dependencies](https://github.com/xyztomi/system-85/issues/31). Independent work can proceed once its blockers close. Before closing each ticket, record the acceptance criterion, exact commands, versions, reproducible inputs, results, failures and remaining limitations. The table records the original completion criteria.

| Phase | Evidence required to finish |
| --- | --- |
| 1. Audit | Map each safety claim to sources, current tests, missing coverage and possible hardware access. Review the access paths before running tests. |
| 2. Isolation | Show that simulated attempts to access forbidden resources fail before device access and a missing isolation boundary stops the run. |
| 3. ARM execution | Reproduce the 26 host spring cases under ARM emulation. Compare per-frame state and check independent bounds and settling criteria. |
| 4. Virtual camera | Replay start, shutdown, storage changes and restart from known states. Preserve unknown values and reject unsupported transitions. |
| 5. Installer failures | Exercise each modeled interruption point with synthetic inputs. Demonstrate that uncertain results never trigger an automatic rewrite or a false success. |
| 6. Stress tests | Replay a seeded fault sequence and reproduce an intentionally planted test failure from saved inputs. Record counts and uncovered cases. |
| 7. Merge checks | Compare local and CI results on the same revision and verify that a failed or skipped required check prevents merging. |

See the [baseline access audit](agents/offline-audit.md) before expanding the offline suite.

## Isolated installer checks

Run `make check-offline` from a trusted local checkout with macOS and a dedicated Python installation. The [launcher](../tools/offline.py) supplies a fresh environment, temporary home, empty project workspace and a [default-deny profile](../tools/offline.sb). The profile permits Python, system runtime reads, installer source reads and temporary work. Device services, network, external programs and other file paths receive no general grant. The launcher uses the deprecated macOS sandbox-exec interface. Unsupported or nested environments must fail closed. Never disable Mac protections to make a check pass.

[Launcher checks](../tools/test_offline.py) require refusal without a profile, cleanup on success and process group teardown on SIGTERM, SIGHUP and SIGINT. The [suite](../installer/tests/offline_suite.py) checks IOKit, Mach and outbound network policy in both processes, attempts direct and redirected access to synthetic disk and volume files and requires a harmless external executable to fail. A child exercises USB lookup with a file detector. The [host engine](../installer/tests/offline_engine.py) refuses requests without demo mode. See [reproduction and limits](agents/offline-isolation.md). It exercises the guided flow and JSON demo engine. Host-only engine tests substitute the computer readiness check because it looks for USB libraries and project inputs. Card layout tests use the tracked test payload. Cases requiring candidate or restore packages, decrypted images or RAM dumps report skips. Readiness, actual USB, physical storage and recovery after power loss remain unverified.

Run `make test-interruptions` for the interruption cases alone. Each offline module gets its own environment scope from import through test completion. The runner restores the original environment before loading the next module. Modules still share an interpreter and temporary workspace.

Run `make test-installer` to select the guided flow, demo engine and [interrupted preparation](agents/interruptions.md) tests. It uses the same sandbox, parent and child policy checks, live-engine refusal and direct replay guards. Use `make check-offline` for the full suite including lifecycle and [launcher controls](agents/installer-retro.md). A skipped launcher control fails even when other controls pass.

The [installer inventory](agents/installer-coverage.md) lists required cases and optional fixture groups. Missing audited names and unexpected skips fail the run. The runner prints separate pass and skip counts for each installer suite.

After both probes, the [virtual camera scenarios](agents/virtual-camera.md) check the GX85 1.3 profile and replay power cycles with synthetic storage. Look for `Virtual camera initial` and the subsequent actions in the output. Use `make test-lifecycle` to run only those scenarios with the same probes. Use `make check-lifecycle` after spring setup to typecheck first. Both the focused and integrated runners reject missing names in the [lifecycle inventory](../installer/tests/offline_config.py) before replay. The host report uses the [required suites](../installer/tests/offline_config.py) to count summaries covering the launcher, lifecycle, [seeded faults](agents/seeded-faults.md), guided flow, demo engine and interruptions.

This boundary applies to this command. The existing host checks and manual installer commands run separately. The runner is intended for trusted tests and accidental hardware access. Synthetic probes do not certify every OS version or hardware path.

## Retrospective evidence

- Simulation on macOS 27.2.1 with Python 3.15.3 ran 54 guided flow and demo tests with 44 passes and 10 fixture skips. A deliberately failing test in a temporary checkout propagated a nonzero result. A nested launch refused before test execution. The [later hosted results](verification-results.md#final-verification-record) include the expanded suites.
- `make check-arm` compiled 38 objects per configuration with Apple Clang 21. The camera settings objects differed between configurations. A temporary copy missing tramp.S failed compilation. These are compile checks on the shared tree. The full 1.3 source rewrite still needs separate relocation inputs.
- A local read-only comparison of the owner-supplied GX85_V13.bin with the [target manifest](../installer/data/targets.json) matched the 1.3 entry named GX80_V13.bin in both size (75,681,792 bytes) and SHA-256. No package is needed for the offline suite. This observation supports package identity only.

## Maintainer verification experiment

Static review at fe6575a after [PR #45](https://github.com/xyztomi/system-85/pull/45). The [host workflow](../.github/workflows/host.yml) runs five separate local targets plus desktop, handbook and artifact steps. Local Python 3.15.3 unittest output for those targets had four host summaries, three offline summaries and one sanitizer summary. Compiler checks have no case counts. The first isolation review found a missing revision and two lookup paths sharing a marker. [Isolation evidence](agents/offline-isolation.md) describes the resulting controls. The [finish command](../tools/doctor.py) checks the main push run once. Read-only GitHub CLI inspection confirmed that PR #45 exposes the head and merge commits and closing references, but those references omit issue state.

Predict that a fake Make executable can produce an unsuccessful or incomplete suite that a host report detects without retaining its raw private output. Compare totals against known synthetic counts and the standalone commands. In the inert launcher fixture only, allow one disposable sibling marker and require the normal probe to refuse before the sentinel. Keep device and service denials intact. Use simulated GitHub responses for pending runs, mismatched commits, open issues and leftover branches. Stop on unexpected access, false success or leaked output. At that revision, virtual camera, seeded fault and ARM execution results were still missing. [#42](https://github.com/xyztomi/system-85/issues/42) later combined those inputs.

### Local host report

See [shared local and hosted verification](agents/verification-efficiency.md) for the campaign replay command, independent suite counts, optional fixture IDs and the GitHub artifact. Quiet mode includes seeded scenario totals and the first failure replay command.

Run `make verify` from a trusted local macOS checkout with the [host prerequisites](../CONTRIBUTING.md#verification) and default paths. Run `make setup-spring` once and cache the pinned type checker with `make typecheck` before going offline. The [reporter](../tools/verify.py) runs typecheck, check, check-arm-12, check-arm-13, test-arm-failure, check-offline, test-arm-spring, test-spring-controls and test-sanitize serially. The installer and ARM spring tests run in separate sandbox processes. Default output shows stage status, unittest totals and recognized [disconnect findings](agents/interruptions.md#separate-finding-on-disconnect). The `check-offline` entry in `developer/out/verification.json` records each finding by issue, update number and code. Only exact matches to the [public messages](../installer/tests/offline_config.py) qualify. A passing simulation can still expose an unsupported assurance or premature restart advice. For raw logs, redirect `make verify VERBOSE=1` to a private session file as described below. Desktop, handbook, CI artifacts and merge enforcement remain separate.

Read `developer/out/verification.json` after the command exits. Each attempt replaces the previous report. The report records the starting revision and dirty flag, host and compiler versions, commands, elapsed seconds, exit codes, evidence scope and unittest counts. A dirty run cannot identify the exact source from the revision alone. Re-run on a clean commit for review. The runner stops at the first failure or incomplete set of summaries, except that it attempts both ARM targets once it reaches that pair. Either ARM failure fails the run. Later steps have no result. A null unittest section means no summary was collected. On failure the pass count stays unknown because several subtest failure events can belong to one method. The compiler field records the default host cc banner and arm_compiler records clang, the command used by the ARM driver. Both retain only a recognized compiler name and numeric version or report unknown if the probe fails or the banner is unfamiliar. Compiled checks and simulator frame comparisons contribute command status only. Keep the expected summary counts in sync with the Make targets. The installer suite checks individual optional skips against its allowlist. The ARM spring and workflow stages each require five tests. Neither permits skips.

For one trusted noninteractive command in a private terminal, run `python3 -I tools/private_log.py make verify VERBOSE=1`. The [wrapper](../tools/private_log.py) passes arguments directly, prints the temporary path to stderr and combines both output streams in a private file. It prints the last 8 KiB to stdout and deletes the file and directory on exit. The tail can contain sensitive data. Keep it out of shared logs. The wrapper preserves command status and uses 128 plus the signal number for interruption. HUP, INT and TERM request termination of the command group, with up to three seconds for its leader to exit. Cleanup cannot cover SIGKILL of the wrapper or detached processes.

For several commands in one noninteractive session, use `--session`.
The wrapper creates a fresh mode 0700 directory under `/private/tmp` on macOS,
sets `SYSTEM85_SESSION` for the command and its children, and removes the
directory on exit. Standard streams pass through. Put temporary scripts,
raw logs and review briefs inside that directory from the first write.
Run required checks as separate foreground commands under `sh -e`.
Redirect output directly to a file when needed. Piping a check into
`tail` or `tee` can hide its failure even with `-e`.
The same cancellation limits apply. Wait for all workers before exiting.

```sh
python3 -I tools/private_log.py --session /bin/sh -ec '
    git diff --stat > "$SYSTEM85_SESSION/changes"
    make check-lifecycle
    cat "$SYSTEM85_SESSION/changes"
'
```

Keep raw output outside the report and checkout.

### Delivery verification

After an approved merge commit, sync main. Confirm the reviewed 40-character head SHA is the merge’s second parent and the task branch still points to that head. Remove only that merged local branch with `git branch -d "$branch"`, using the PR head ref name for `branch`.

Check `git ls-remote --exit-code --heads origin "refs/heads/$branch"` before remote cleanup.

- Exit 2 means GitHub already removed the branch. Skip fetching or deleting it. If a stale tracking ref remains at the reviewed head, remove just that local reference with `git branch -dr "origin/$branch"`.
- Exit 0 means the branch exists. Delete it only if its SHA still matches the reviewed head. Use `git push --force-with-lease="refs/heads/$branch:$reviewed" origin --delete "$branch"` with `reviewed` set to that SHA to protect later pushes.
- On a different SHA or any other exit status, stop and investigate before cleanup.

Run `make finish` with the PR number and reviewed SHA. For example, at the merge of PR #45 the command was `make finish PR=45 REVIEWED=eba98bd45a7dea32f8ce4636bca60553e9476aea`.

The read-only check requires that merge at the tip of main with the reviewed head as its second parent. It checks the task branch locally and on origin, verifies closing references returned by GitHub, waits up to 15 minutes for the matching main push workflow and lists open children of #31 with no open blockers. It cannot verify squash or rebase merges. Plain `make finish` retains its immediate main check. Both forms then require the [effective safety rule](agents/safety-ci.md#activate-and-verify) with no listed bypass. Missing access or unreadable rules fail delivery verification.

### ARM compilation experiment for #35

Static analysis at e575e4a. [#31 story 8](https://github.com/xyztomi/system-85/issues/31) requires independent results. The [audit](agents/offline-audit.md) describes the original 1.2 check. Commit 8259817 added both flags and 4b44de3 protected missing inputs against wildcard omission. The retrospective above records a missing assembly failure. The [Makefile](../Makefile) still reused object directories and [verify.py](../tools/verify.py) recorded one status. The [release script](../developer/build.sh) also rewrites addresses for 1.3 with private data. That step stays excluded.

In a disposable source copy, seed old objects, omit tramp.S and require failure without stale results. Restore it and introduce a 1.2-only compile error. Expect 1.3 to succeed independently and the combined command to fail. Compare clean builds against the tracked source inventory and compare g9_camset.o across versions because [the settings header](../developer/src/g9_camset.h) selects different constants. Stop on missing units, indistinguishable configurations, false success or requests for private inputs.

From the repository root, use `make check-arm` as in macOS CI, or select `make check-arm-12` and `make check-arm-13` individually. The [compiler driver](../tools/check_arm.py) clears old .o files for the selected version and stages new objects in a fresh directory. Inspect developer/out/arm/12 or developer/out/arm/13 only after the corresponding PASS. Each uses the tracked SDK, shared sources and NOVA_FW=12 or 13. [fw.c](../developer/src/fw.c) uses that flag for its version guard. No firmware image or device is required. Neither check covers relocation, release variants, linking, execution, boot or camera behavior.

Static analysis and compilation on b8a2492, macOS 27.2.1 arm64, Apple Clang 21.0.0 and Python 3.15.3. `make -j2 check-arm` passed for both versions. Each output matched all 37 tracked C units and tramp.S, including fwdisp.c. No shared units failed or were skipped. The two g9_camset.o files differed under cmp and file identified both as ARM EABI5 relocatable objects.

- Run `python3 -m unittest tools.test_arm tools.test_verify`. All eight tests passed. The missing tramp.S control originally left both stale objects in place. Both were absent after the fix. A synthetic 1.2 failure also left a separate 1.3 success in the JSON report and failed verification.
- In a disposable copy of Makefile, tools/check_arm.py, developer/src and developer/sdk, prepend three lines to developer/src/fw.c containing `#if NOVA_FW == 12`, `#error controlled failure` and `#endif`. Running `make check-arm` returned 2 with zero 1.2 objects and 38 for 1.3. Discard the copy after inspection.

### ARM verification follow-up

Static review at dd84afa. The [#35 control](#arm-compilation-experiment-for-35) exercised a real Clang failure manually. [CI](../.github/workflows/host.yml) ran clean builds and [report tests](../tools/test_verify.py) simulated a failed Make target. The [reporter](../tools/verify.py) queried cc while the [ARM driver](../tools/check_arm.py) invoked clang. Both resolved to Apple Clang 21.0.0 here, so this host alone cannot reveal a mix-up.

Repeat the controlled failure above in a temporary tree. Require the injected diagnostic, a failed aggregate, no published 1.2 objects and the complete 1.3 inventory. Remove Make's keep-going flag in a disposable negative control and require the test to catch the missing second build. Use distinct synthetic version banners with private markers. Stop if the report conflates versions or discloses a marker.

Run `make test-arm-failure` with ARM-capable Clang. [The test](../tools/test_arm.py) invokes the real combined Make target serially and discards the source copy and objects after inspection. CI runs it after the clean builds. Local verification requires its unittest summary after both compile checks pass. The ordinary host suite selects only the missing-input and redirected-output tests. The control covers compilation and build isolation only.

Compilation and report controls on f7fa706 with macOS 27.2.1 arm64, Apple Clang 21.0.0 and Python 3.15.3. `make test-arm-failure` passed with the injected error, zero published 1.2 objects and all 38 objects for 1.3. During development, removing -k from the check-arm recipe in the disposable copy made the test fail on the missing second build. All ten tests in `python3 -m unittest tools.test_verify tools.test_arm.ArmBuild` passed, including distinct sanitized compiler banners and refusal of a missing control summary.

### ARM spring experiment for #36

Static review at d7d3ff9. Commit 274c80b bounded velocity after large Live LUT jumps and 01cd7f4 corrected host parameter units. The [host cases](../developer/test/ui/spring.c) check endpoints but expose no intermediate trace. The [grain experiment](../developer/test/grain/test_g9g.py) uses Thumb with an A15 model, LLD and llvm-objcopy. This Mac lacks llvm-objcopy. [Unicorn 2.1.4](https://pypi.org/project/unicorn/2.1.4/) supplies a macOS arm64 wheel and an A7 model. Its [execution API](https://www.unicorn-engine.org/docs/tutorial.html) suits an isolated function. [Full-system QEMU](https://www.qemu.org/docs/master/system/target-arm.html) needs board selection and we have no validated GX85 board model.

No local precedent establishes that the [compiler flags](../tools/check_arm.py) produce a relocation-free spring or that Unicorn can run under [our sandbox](agents/offline-isolation.md). In disposable storage, first require a Thumb self-loop to stop without returning, then a known return. Compare the two versions' function sections. Stop on relocations, isolation failure, invalid memory, missing return or divergent state. Predict exact 1.3 matches from initial state through rest, including four reversals. Independently check direction changes, bounds and the three-second deadline. Require a one-unit trace error to fail. No firmware, credentials or device inputs.

On macOS with the host prerequisites, run `make setup-spring` once with network access. uv installs binary wheels for Unicorn 2.1.4 and pyelftools 0.32 in developer/out/spring-deps. Run `make test-arm-spring` offline. [The launcher](../tools/offline.py) builds a fresh host reference at -O2 and both ui.c objects in temporary storage before sandbox entry. It uses check_arm.FLAGS including --target=armv7a-none-eabi -mthumb -mcpu=cortex-a7 -mfloat-abi=soft -O3 and NOVA_FW=12 or 13. The spring sandbox reads the dependencies in place of installer sources and permits mapping the Unicorn library and executing the fresh reference. Both the host trace and emulation run inside this boundary after policy probes.

[The runner](../tools/arm_spring.py) loads only .text.spring_step from 1.3, requires identical 1.2 bytes and rejects relocations against the section. It maps code, state and stack separately, passes damping on the stack and checks return within 4096 instructions per frame. The host emits inputs and moving, signed Q16 position and velocity with --trace. ARM retains its own state and reconstructs the 16 ms schedule. Each 28000 px reversal must change velocity direction on the frame starting at 64 ms. Check endpoints with 2% margin for small moves or 60 px otherwise, quarter-distance small steps, the 32767 speed cap and exact rest within 3000 ms. Keep the five required tests in sync with the report.

Emulation verified at a70b1e7 on arm64 macOS 27.2.1, Apple Clang 21.0.0, Python 3.15.3 and Unicorn 2.1.4. A nested sandbox refused to start. The standalone command passed all five tests without skips. The 362 bytes matched between versions. Only the 1.3 section executed. All 1253 frames across 26 cases matched, including four reversals. A one-unit position error failed on frame one, an unmapped read faulted, a Thumb self-loop exhausted its budget and a known return succeeded. These results cover arithmetic with synthetic memory only. They establish no wall-clock timing, boot, relocation, firmware integration or hardware behavior.

### Spring verification follow-up

Static review at 2359dde after [PR #49](https://github.com/xyztomi/system-85/pull/49). The [standalone runner](../tools/arm_spring.py) rejected a forced skip manually, but [report tests](../tools/test_verify.py) only supplied synthetic summaries. [Make](../Makefile) silently omitted the runner from type checking before setup. The version pins and required count were repeated. [Launcher tests](../tools/test_offline.py) signal the installer launcher directly. The reporter streamed every output line and had no handler for a signal addressed to its PID. Compiler preparation used subprocess.run, which manages its direct child. The [Python subprocess documentation](https://docs.python.org/3/library/subprocess.html#subprocess.Popen) describes start_new_session. Local process group behavior across Make and the sandbox still needs testing.

In a disposable checkout, force a real skip and require both the skip summary and a failed command. Remove dependencies and require an actionable typecheck failure. Signal the launcher during an inert compiler's wait and the reporter during a sandboxed wait. Require disappearance of the test child and workspace, nonzero exit and no stale success report. Keep the original sandbox probes. Compare compact output with synthetic totals and a private marker. Stop on leaked children, lost failures, isolation refusal or false success.

Simulation verified at 0731963 on arm64 macOS 27.2.1 with Python 3.15.3 and Apple Clang 21. Before the fix the compiler child held the pipe open past five seconds, and signalling the reporter left the sandbox workspace present when Make exited. Run `make setup-spring` once, then `make typecheck`, `make test-spring-controls` and `python3 -m unittest tools.test_verify`. All four [workflow tests](../tools/test_spring_workflow.py) and eleven report tests passed. A missing dependency stopped type checking with setup instructions. A forced skip produced a unittest success summary with one skip and the standalone command failed as required. Both original SIGTERM tests observed child exit and workspace removal. The reporter test uses real Make at entry and at the spring step, substitutes earlier stages and Git, and waits inside the sandbox after the policy probes. It checks that an earlier successful report disappears. The output marker appeared only in verbose mode and never in JSON.

[Spring configuration](../tools/spring_config.py) supplies the setup pins, runtime version checks and expected test counts. The reporter independently checks the emitted summaries. Emulation verified by `make test-arm-spring` on the same revision with Unicorn 2.1.4. All five tests passed, with 1253 matching frames in 26 cases. These controls do not exercise uncatchable signals, arbitrary process trees or hardware.

Review identified a further cancellation path. Default SIGTERM could bypass unittest cleanup while running the workflow checks themselves. The suite now owns an enclosing temporary directory and unwinds it on interruption. A fifth control stops the reporter during a nested workflow fixture, checks removal of that fixture and waits for its compiler substitute to disappear. The compiler and sandbox controls both enter through `make verify`. The fake compiler must pass through --version so the readiness marker identifies the build rather than the banner query.
