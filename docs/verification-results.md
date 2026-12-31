# Off-camera safety and virtual GX85 verification

**Milestone [#31](https://github.com/xyztomi/system-85/issues/31) · Evidence through [d3a28e8](https://github.com/xyztomi/system-85/commit/d3a28e80296721b0aa25352233f1500771f769d0) · 1 January 2027**

[Handbook summary](off-camera-results.md) · [Recorded results](evidence/31-d3a28e8.json) · [Run the checks](#reproduce-the-evidence) · [Safety decision](adr/0001-off-camera-development.md)

We set out to make changes testable without risking the only available GX85. All twelve child issues have closed. The project now has one offline verification command after setup, an isolated installer test environment, a deterministic camera model, a narrow ARM execution test and a required GitHub check. The installation mechanism stayed frozen.

**The most consequential result is still an open finding.** After a simulated disconnect, the installer can offer reassurance and restart advice before it has verified the reported update. The engine returns an error, but the advice overstates what it knows. [The restart evidence](#what-the-installer-knew-after-a-disconnect) explains why a passing test still reports four warnings.

## How the evidence changed

At [5493391](https://github.com/xyztomi/system-85/tree/5493391), host tests covered parts of the installer. CI omitted guided flow and demo engine cases, compiled only the 1.2 ARM configuration and could pass without enforcing a merge check. Expanding test discovery directly could have reached live camera or volume handling. We audited those paths first, then added isolation, models and failure controls.

| Work | Principal change and evidence |
| --- | --- |
| [#32](https://github.com/xyztomi/system-85/issues/32) and [#33](https://github.com/xyztomi/system-85/issues/33) | [Safety decision](adr/0001-off-camera-development.md), [evidence classes](verification.md#classify-each-claim) and [hardware access audit](agents/offline-audit.md) established what could run and what had to stay out. |
| [#34](https://github.com/xyztomi/system-85/issues/34) | [Isolation experiments](agents/offline-isolation.md) tested denied access in the launcher and child, including missing policy and cancellation. |
| [#35](https://github.com/xyztomi/system-85/issues/35) and [#36](https://github.com/xyztomi/system-85/issues/36) | [Separate ARM builds](verification.md#arm-compilation-experiment-for-35) exposed independent failures. [Spring emulation](verification.md#arm-spring-experiment-for-36) compared executed target instructions with host results. |
| [#37](https://github.com/xyztomi/system-85/issues/37) and [#39](https://github.com/xyztomi/system-85/issues/39) | [Lifecycle and profile tests](agents/virtual-camera.md) covered restart, persistence, card swaps, missing facts and unsupported inputs. |
| [#38](https://github.com/xyztomi/system-85/issues/38) and [#40](https://github.com/xyztomi/system-85/issues/40) | [Audited installer suites](agents/installer-coverage.md) and [two-process interruption tests](agents/interruptions.md) exercised the existing decision logic with simulated devices. |
| [#41](https://github.com/xyztomi/system-85/issues/41) | [Seeded fault tests](agents/seeded-faults.md) reproduced a planted lost save, reduced its trace and retained a regression. |
| [#42](https://github.com/xyztomi/system-85/issues/42) and [#43](https://github.com/xyztomi/system-85/issues/43) | [Shared evidence reporting](agents/verification-efficiency.md) and [live merge controls](agents/safety-ci.md) distinguished passing, failed, missing and optional evidence. |

## What the installer knew after a disconnect

**Simulation verified.** The guided tests used a fake camera, scripted answers and substitutes for readiness, backup and card preparation. The demo engine exercised the actual JSON conversation in a subprocess. Low battery produced a charge warning and exit 3. Decline and cancellation returned 5. A guided reconnect succeeded after two failed connections. That last case did not interrupt a rewrite.

The initial preparation described by upstream NOVA has two firmware updates. For each case, one demo process accepted scripted JSON replies and another started with the same disposable files. We kept three records separate.

1. The installer’s progress file described the last recorded step, including a user’s answer.
2. A test-only journal retained the simulated camera outcome independently of whether the installer saved progress.
3. The next process received fresh synthetic readings. For an unknown outcome we supplied contradictory readings so we could test refusal.

| Interruption, repeated for each update | First process | Second process with all prompts accepted |
| --- | --- | --- |
| Cancel before confirmation | Exit 5, stopped | Completed two remaining updates or one, depending on the checkpoint |
| Simulated power loss during the locked prompt | Exit 1, outcome unknown | Refused |
| User reported completion, then reconnect failed | Exit 2, camera missing | Refused despite the saved report |
| Firmware blocks disagreed at verification | Exit 1, unexpected state | Refused |
| Progress write failed, camera verification succeeded, then user cancelled | Exit 5, stale progress | Performed only the loader update after the first checkpoint, or neither update after the second |

Five tests covered ten interruption and restart pairs. The six refusals exited 1 without another update or success instructions. Replacing the contradictory evidence with stock readings in a disposable control exposed a blind retry and failed the test. **The refusal depends on the evidence supplied at restart.** A real interrupted device may return different data or never respond.

After a failed reconnect, the [demo engine](../installer/gx80inst/engine.py) returned an error with empty next steps. The [generic help](../installer/gx80inst/cli.py) still said “Nothing irreversible was done” and recommended restarting. The report records `irreversible-assurance` and `restart-before-verification` for updates 1 and 2. These are two distinct problems repeated twice. The [interruption investigation](agents/interruptions.md#before-implementation) also flags an unsupported assurance about stopping early. The installer text and recovery behavior remain for separate review. No physical power loss, restart or recovery occurred.

## What we learned from the controls

### Isolation had to be demonstrated in both processes

The original macOS sandbox allowed a device-service operation in a policy query. The revised policy denied it while retaining a permitted process operation. Parent and child probes also tested temporary writes, sibling paths, symlinks, service lookups and network policy. Synthetic paths and an inert USB library detector allowed negative tests without enumerating devices. A missing profile, failed probe or unsupported nested launch stops the scenarios.

The runner rejects live-engine selection and direct replay outside the authorized process. Each suite restores its environment after import and execution. This matters because guided tests once left path overrides that a later child correctly rejected. The [sandbox](../tools/offline.sb) uses the deprecated macOS sandbox-exec interface. It protects the selected suites against accidental access in a trusted checkout. Other host commands and arbitrary installer invocations have different boundaries.

### The model distinguishes saved state from visible state

The [synthetic profile](agents/virtual-camera.md#profile-results) represents DMC-GX85KGCS, DMC-GX85 family, body 1.3 and H-X015. Region and lens firmware stayed unknown. The fixture uses a synthetic identifier and memory marker. Before validation, 18 altered profiles were accepted. Validation rejected a missing profile and 19 variants before replay, including mutable data that compared equal to the expected bytes. Flash requests left state unchanged.

In the [restart trace](agents/virtual-camera.md#reproduce), the first shutdown discarded an unsaved edit and returned theme 4. Closing before the next shutdown saved theme 1. Tests also covered replacement storage, read-only rollback, damaged settings, missing menu files and an unknown preparation outcome that stayed unknown. A stock interface without the menu card says nothing about restoration of stock firmware.

[Seeded replay](agents/seeded-faults.md#observed-results) mixed power cycles, communication loss, malformed commands and card faults. A deliberately discarded save failed at seed 0. Replay reproduced it and reduced the trace to `SEC` (start, edit, close). The unmodified model passes that trace. A later [coverage correction](https://github.com/xyztomi/system-85/commit/fb2cadf) required both the expected result and the expected state before counting an outcome. This caught false save reports on disconnect, reconnect, removal and replacement.

The original 4,096-sequence experiment at `53894f6` preceded that correction. We repeated `make stress-faults` on a clean `d3a28e8` checkout with Python 3.15.3 on Darwin 27.2.0 arm64. Both isolation probes passed. The campaign reported `scenarios=4096 failures=0 uncovered=none` and the saved regression passed. Its source digest matched the archived 32-sequence run below. Seeds 0–31 are part of 0–4095, so the two budgets overlap.

Both runs covered four interface states (off, shooting, menu, stock) and seven outcomes (offline, refused, saved, full, read-only, corrupt, missing). This checklist does not enumerate every order of events or measure real-world failure rates.

### Compilation and execution answer different questions

The shared source produced 38 Cortex-A7 objects per firmware configuration in the [build experiments](verification.md#arm-compilation-experiment-for-35). A forced 1.2 compiler error left no usable 1.2 output and still allowed all 38 objects for 1.3. The shared 1.3 configuration leaves addresses unrelocated. Neither build demonstrates a linked, bootable image.

At `a70b1e7`, the [spring experiment](verification.md#arm-spring-experiment-for-36) found identical 362-byte function sections. Unicorn 2.1.4 executed only the 1.3 Thumb implementation of `spring_step` in synthetic memory. All 1,253 frames across 26 cases matched the host, including four reversals. Separate checks covered bounds and settling. A one-unit error failed immediately, an unmapped read faulted and a self-loop exhausted its budget. This establishes arithmetic agreement for that function. It cannot establish real frame timing or display behavior.

## Final verification record

The [main run](https://github.com/xyztomi/system-85/actions/runs/53054332167) used a clean checkout of `d3a28e8` on arm64 macOS 15.8.3, Python 3.13.17 and Apple Clang 17.0.0. The [archived host-verification JSON](evidence/31-d3a28e8.json) preserves the full revision, inputs, stage commands, elapsed times, fault source digest, named skips and findings. All nine stages passed.

| Stage | Observed result | Evidence class |
| --- | --- | --- |
| `make typecheck` | Pinned tool checks passed | Static analysis |
| `make check` | 207 unittest passes and 19 optional skips, plus host and simulator checks | Simulation verified |
| `make check-arm-12` | Shared 1.2 source compiled | Static analysis |
| `make check-arm-13` | Shared 1.3 source compiled | Static analysis |
| `make test-arm-failure` | 1 controlled failure test passed | Static analysis |
| `make check-offline` | 82 passes and 10 optional skips, with four recorded findings | Simulation verified |
| `make test-arm-spring` | 5 tests passed | Emulation verified |
| `make test-spring-controls` | 5 tests passed, including interruption and skip handling | Simulation verified |
| `make test-sanitize -j2` | 36 unittest passes plus sanitized host checks | Simulation verified |

The 82 offline passes comprise 21 launcher controls, 9 lifecycle tests, 2 fault tests, 30 guided flow tests, 15 engine tests and 5 interruption tests. The 32 generated sequences and ten restart pairs run **inside** these tests. Adding them to the unittest totals would count the same work twice.

The 19 host skips covered release archives, firmware and package checks, build comparisons and camera data replays. The ten guided skips covered dry runs, install and removal replays, backup and memory checks. The [inventory](../installer/tests/offline_config.py) names the allowed omissions. Missing files leave those claims unverified. Unexpected skips and incomplete stage reports fail verification. For the audited offline suites, a missing required name also fails even when the suite still contains other tests.

### How tests could pass for the wrong reason

- Removing a required engine test once left a smaller suite that still passed. A hidden profile test had the same effect. The runner now compares discovered names with an independent inventory before executing scenarios.
- Repeated cancellation could hide an ignored first request. The [installer controls](agents/installer-retro.md) now require a single cancel and reject another question after it.
- A partial launcher summary or a required host skip could once produce a successful report. The [reporter controls](agents/verification-efficiency.md) check totals, named optional cases and campaign completeness. Quiet reports retain recognized findings and replay inputs without copying arbitrary child output.

### What changed the running time

The [verification follow-up](agents/verification-efficiency.md) narrowed repeated runs in disposable failure controls while preserving the full integrated suite. It also batched ARM compilation and checked all 76 objects against a serial build. On one local comparison from `fb2cadf` to `a76a598`, the offline stage went from 82.1 to 44.2 seconds and total stage time went from 172.3 to 135.4 seconds. The build states differed. These observations explain the change in workflow, but cannot predict the runtime of another checkout or CI runner.

## Why a green workflow was insufficient

At the initial audit, GitHub had no effective merge protection on main. In [PR #61](https://github.com/xyztomi/system-85/pull/61), a [deliberate desktop failure](https://github.com/xyztomi/system-85/actions/runs/52955572977) failed both desktop and safety. On a [second revision](https://github.com/xyztomi/system-85/actions/runs/52956098994), skipping the required build left both parent jobs green. The final safety job still failed because it checked the actual step outcome. GitHub returned `BLOCKED` for both revisions while [PR #60](https://github.com/xyztomi/system-85/pull/60) was `CLEAN` on the same base. We closed the control PR without merging.

[PR #62](https://github.com/xyztomi/system-85/pull/62) added tests for the workflow wiring, a live rule audit during delivery, automated comparison and shared desktop dependency caches. It also fixed a verbose cancellation test that could block on its own unread output. The final audit confirmed the strict GitHub Actions `safety` requirement on main with no listed bypass actors. This is a point-in-time observation. Recheck it when verifying delivery.

The [PR #62 comparison](https://github.com/xyztomi/system-85/pull/62#issuecomment-8267831875) used test merge `fbdbfa27e4b76643c8f7c8d26a9fc40cd7ed8286` locally and in [CI](https://github.com/xyztomi/system-85/actions/runs/53053871841). Local arm64 macOS 27.2.1, Python 3.15.3 and Apple Clang 21.0.0 reproduced all nine stages, seeds 0–31 and 29 skipped IDs. The final main commit has a different SHA and its own run above. Desktop layout, handbook generation and PR visual comparisons ran separately from the nine stages.

## Reproduce the evidence

Use a trusted macOS checkout and the [host prerequisites](../CONTRIBUTING.md#verification). Record `git rev-parse HEAD` and `git status --short`. Keep devices disconnected. No private firmware, card or real device identifier is required.

1. With network access for initial dependencies, run `make setup-spring` and `make typecheck`. Cache the dependencies before going offline.
2. Run `make verify` locally. Read `developer/out/verification.json` after it exits. Check the SHA, clean status, stage results, named skips and findings. Each run replaces the previous report. Preserve a copy before retrying.
3. For a focused check, use `make test-interruptions`, `make test-lifecycle` or `make test-faults`. Replay the saved three-step regression with `python3 -I tools/offline.py --faults 0 SEC`. A focused replay covers only that trace and the saved regression. See [failure replay](agents/seeded-faults.md#run-and-replay) for the original seeded sequence.
4. For the hosted comparison, run `make compare-verification PR=62` with GitHub access while the artifact is available. Follow [revision and trust checks](agents/safety-ci.md#reproduce-a-pr-run) for another PR. A branch head or final main report cannot stand in for the tested merge. Run `python3 tools/check_safety_rules.py` to check enforcement separately.
5. If isolation fails, stop before replay. Follow the [isolation guide](verification.md#isolated-installer-checks). Keep raw logs, private packages and personal paths out of shared evidence.

The [safety decision](safety.md#decision-boundary) still applies. The project has no hardware verification from this milestone for real USB access, card writes, calibration backup, firmware relocation, boot, power loss or recovery. The [upstream report](../developer/INSTALLER.md#16-what-has-been-tested) concerns a GX80. The [earlier file comparison](verification.md#retrospective-evidence) establishes package identity only. Neither establishes safe installation on a GX85.
