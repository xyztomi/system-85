# Virtual camera lifecycle for [#37](https://github.com/xyztomi/system-85/issues/37)

## Before implementation

Static analysis at `a071e7d` on arm64 macOS 27.2.1 with Python 3.15.3. The [film restart tests](../../developer/host/test_recent_films.py) reuse synthetic storage. [Settings](../../developer/src/feat.c) default theme to 4, accept 0 through 4 and can recover from NOVA.NEW when NOVA.CFG is damaged. A b23 comment describes lost edits at power-off and suggests saving with the menu open. The b26 guard in cfg_write_safe_now supersedes that advice after b25 freezes. [Configuration round trips](../../developer/test/boot/emu_cfgrt.py) exercise saved values. Neither establishes shutdown timing or failure behavior on the owner's GX85. [Card removal](../safety.md) leaves preparation intact.

## Bounded experiment

Use the [isolated suite](offline-isolation.md) after its probes. Supply immutable synthetic cards and ordered actions in memory only. First try to change settings while off. Expect refusal without mutation. Compare restart against literal defaults and saved values, including shutdown with a pending edit, a refused write and damaged settings without a backup. Swap storage only while off. Expect an absent or bare card to give the stock interface on a prepared body. An unknown preparation outcome must stay unknown across restart and block edits. Compare complete traces twice and interleave independent inputs. Stop on an unexpected transition, shared state, nondeterminism or a failed isolation check.

## Reproduce

Run `make test-lifecycle` for the focused scenarios or `make check-offline` for the integrated checks from the repository root on macOS with the [isolation prerequisites](../verification.md#isolated-installer-checks). The command supplies every input. No device, mount, identifier or firmware file is needed. The [scenarios](../../installer/tests/offline_lifecycle.py) run after the parent and child probes. The printed trace starts with the body off and a menu card without settings. In the [model](../../installer/tests/virtual_camera.py), start loads theme 4 by default. Edit opens the menu and selects 1. Shutdown discards volatile state. Close represents a safe save opportunity. The first restart should show 4 and the second should show 1.

A Card action replaces the current card. Remove leaves the slot empty. A bare card has no menu. Corrupt means unusable settings on an otherwise usable menu card. Read-only storage rejects a save and keeps the previous value. The model has a synthetic identity and no installation operation. It accepts a known prepared body or an unknown preparation outcome as input. Interrupted installation remains separate work under [#40](https://github.com/xyztomi/system-85/issues/40).

## Observations

Simulation verified at `1e55e7b` on arm64 macOS 27.2.1 with Python 3.15.3. `make check-offline` passed four launcher checks, both probes, six lifecycle cases, 30 guided flow cases and 14 engine cases. Ten optional fixture cases skipped. The two restarts returned 4 then 1. Repeated traces matched, including refused changes, read-only rollback on restart, stock interface without menu storage, replacement values and persistent uncertainty. During development a nested sandbox refused launch before scenarios. The standalone launcher retained its default-deny policy. The reporter control in `cd tools && python3 -m unittest test_verify` rejected the old three-summary output.

This verifies an in-memory model only. Actual settings parsing, write ordering, autosave timing, boot behavior and recovery on hardware remain unverified.

## Direct invocation control

Static review at `76e2159` found that naming the lifecycle module explicitly in unittest bypassed the runner. Inside the sandbox after both probes, launch a fresh interpreter with the same environment and no in-process authorization. Require refusal before any replay or trace. The authorized suite must still pass. Stop if environment inheritance alone permits execution.

## Follow-up experiment

At `72c5901`, the [suite](../../installer/tests/offline_suite.py) checks direct unittest invocation. Its class guard fires before replay, so deleting only the replay guard could go undetected. The [launcher](../../tools/offline.py) always runs both installer suites alongside lifecycle tests. The reporter and two workflow fixtures independently encode four summaries. During #37 a stale expected total broke the reporter test.

Keep the same sandbox, probes and process cleanup. In a fresh sandbox child call replay directly and require refusal before any trace. Remove only its guard in a disposable copy to demonstrate detection. Expect the focused Make target to emit one lifecycle summary and the integrated target to include launcher and installer summaries. Keep an independent failing control for incomplete output. Stop on an unexpected grant, missing probe or false pass.

The spring cancellation control intermittently left a temporary workspace during follow-up on macOS 27.2.1. The [reporter](../../tools/verify.py) signals a Make process group. Inspect signal delivery in a disposable launcher copy to distinguish repeated termination during cleanup from a missing signal. Require both child disappearance and directory removal without relaxing the existing timeout.

Simulation verified at `928b324` on arm64 macOS 27.2.1, Python 3.15.3. `make check-offline` passed seven launcher tests, six lifecycle tests, 30 flow tests and 14 engine tests with ten optional skips. The disposable launcher checks ran `make test-lifecycle` without the installer test modules or payload and observed a single summary. Deleting the replay guard in a separate copy triggered refusal. All 12 reporter tests passed with `python3 -m unittest tools.test_verify`, including rejection of the old three-summary result.

A disposable launcher recorded SIGTERM inside its own termination handler. Injecting a second signal during teardown changed exit status from the expected 130 to 143 before the fix. With the launcher retaining the first signal, the control observed 130, child exit and workspace removal. `make test-spring-controls` passed three consecutive times on the same code. This covers catchable signals in these scenarios. The exact timing of the two earlier workspace leaks remains uncertain.

Review at `eef7d09` found that Python's subprocess.run timeout kills only the immediate process. The launcher starts a separate sandbox session and needs a catchable signal to reap it. Force a sleeping child in disposable copies through both Make and the direct launcher. Require timeout propagation, closed pipes, workspace removal and child exit. Preserve the sandbox policy and bound cleanup time.

## GX85 profile experiment for [#39](https://github.com/xyztomi/system-85/issues/39)

Static analysis at `4a8b4f8` on arm64 macOS 27.2.1 with Python 3.15.3.
The [owner report and Panasonic references](../safety.md#target-camera)
identify the target and product family. Neither establishes a region,
lens version or memory image. [Upstream NOVA](../../developer/INSTALLER.md#16-what-has-been-tested)
reports installation on a GX80 EG running 1.3 on Linux. Its calibration
read failures also caution against trusting a single read.
[MemCamera](../../installer/tests/helpers.py) constructs 1.3 RAM values
from earlier evidence. The [installer](../../installer/gx80inst/targets.py)
requires region evidence that the owner report lacks. Keep that decision
separate from selecting a model for replay.

Run `make test-lifecycle` after both isolation probes with built-in fixtures.
First pass `profile=None`. Expect refusal before any trace. Omitting the
argument selects the built-in GX85 fixture. Then compare
the identity through restart and a card swap against the literal values
in [#31](https://github.com/xyztomi/system-85/issues/31). Vary one field
at a time, including a synthetic memory marker independent of the reported
version. Stop on unexpected acceptance, inferred details, changed identity,
failed isolation or any permitted flash action. Use no real identifiers,
firmware bytes or external inputs.

### Profile results

Simulation verified at `64a7098` on arm64 macOS 27.2.1 with Python 3.15.3.
Run `make test-lifecycle` from the root. Both probes and nine cases passed.
The default trace showed virtual-001, DMC-GX85KGCS, DMC-GX85, body 1.3
and H-X015. Region and lens firmware stayed `None`. Explicit selection
matched the default through restart with replacement storage. Both flash
attempts returned `refused` without changing state.

Passing `profile=None` or any of 19 variants raised `ValueError` before
replay. Before validation, the first 18 variants had all been accepted.
The additional mutable buffer compared equal to the expected bytes but
was refused by the type check. The marker `sim-13` tests exact matching
only. Actual memory, region, lens firmware and GX85 compatibility remain
unverified. A match never authorizes installation.

## Verification follow-up after #39

Static review at `c964024` on arm64 macOS 27.2.1 with Python 3.15.3.
The [runner](../../installer/tests/offline_suite.py) checks discovered names
only for installer suites. The [launcher controls](../../tools/test_offline.py)
detect a missing engine case. Hide a profile test in a disposable checkout
while leaving the other eight cases discoverable. Predict a false pass
before the change and require a nonzero result naming the missing case
afterwards, before any trace. Keep both isolation probes.

During #39 a shell pipeline could mask typecheck failure and predictable
temporary files preceded the private review directory. The [existing
wrapper](../../tools/private_log.py) preserves one command's status and
cleans up on termination. Try a shell with two commands sharing a private
directory. Require fresh restricted storage, failure propagation, cleanup
on exit and SIGTERM, and preservation of the original log mode. Exercise
the [Makefile](../../Makefile) with inert targets in a temporary directory.
Require a failed typecheck to prevent replay even with parallel Make and
a replay failure to propagate. Stop on any unexpected grant, false pass,
leaked directory or change to installer behavior.

Simulation verified at `cd5fcbb` on the host above. The disposable checkout
returned zero with the profile evidence case hidden before the fix. The
same control now detects the named omission before any trace. Run
`python3 -I tools/test_offline.py OfflineLauncher.test_missing_profile_case_fails_before_replay OfflineLauncher.test_lifecycle_check_stops_at_first_failure`
to repeat the omission and parallel Make controls on macOS.
`make check-lifecycle` passed typechecking, both probes and nine cases.
`python3 -m unittest tools.test_private_log` passed five tests including
status 23 and cleanup on SIGTERM. `make -j2 check` passed in a private
session. This covers trusted foreground commands and synthetic inputs.
These checks provide no evidence about physical installation.
