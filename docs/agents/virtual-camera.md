# Virtual camera lifecycle for [#37](https://github.com/xyztomi/system-85/issues/37)

## Before implementation

Static analysis at `a071e7d` on arm64 macOS 27.2.1 with Python 3.15.3. The [film restart tests](../../developer/host/test_recent_films.py) reuse synthetic storage. [Settings](../../developer/src/feat.c) default theme to 4, accept 0 through 4 and can recover from NOVA.NEW when NOVA.CFG is damaged. A b23 comment describes lost edits at power-off and suggests saving with the menu open. The b26 guard in cfg_write_safe_now supersedes that advice after b25 freezes. [Configuration round trips](../../developer/test/boot/emu_cfgrt.py) exercise saved values. Neither establishes shutdown timing or failure behavior on the owner's GX85. [Card removal](../safety.md) leaves preparation intact.

## Bounded experiment

Use the [isolated suite](offline-isolation.md) after its probes. Supply immutable synthetic cards and ordered actions in memory only. First try to change settings while off. Expect refusal without mutation. Compare restart against literal defaults and saved values, including shutdown with a pending edit, a refused write and damaged settings without a backup. Swap storage only while off. Expect an absent or bare card to give the stock interface on a prepared body. An unknown preparation outcome must stay unknown across restart and block edits. Compare complete traces twice and interleave independent inputs. Stop on an unexpected transition, shared state, nondeterminism or a failed isolation check.

## Reproduce

Run `make check-offline` from the repository root on macOS with the [isolation prerequisites](../verification.md#isolated-installer-checks). The command supplies every input. No device, mount, identifier or firmware file is needed. The [scenarios](../../installer/tests/offline_lifecycle.py) run after the parent and child probes. The printed trace starts with the body off and a menu card without settings. In the [model](../../installer/tests/virtual_camera.py), start loads theme 4 by default. Edit opens the menu and selects 1. Shutdown discards volatile state. Close represents a safe save opportunity. The first restart should show 4 and the second should show 1.

A Card action replaces the current card. Remove leaves the slot empty. A bare card has no menu. Corrupt means unusable settings on an otherwise usable menu card. Read-only storage rejects a save and keeps the previous value. The model has no device identity or installation operation. It accepts a known prepared body or an unknown preparation outcome as input. Profile compatibility and interrupted installation remain separate work under [#39](https://github.com/xyztomi/system-85/issues/39) and [#40](https://github.com/xyztomi/system-85/issues/40).

## Observations

Simulation verified at `1e55e7b` on arm64 macOS 27.2.1 with Python 3.15.3. `make check-offline` passed four launcher checks, both probes, six lifecycle cases, 30 guided flow cases and 14 engine cases. Ten optional fixture cases skipped. The two restarts returned 4 then 1. Repeated traces matched, including refused changes, read-only rollback on restart, stock interface without menu storage, replacement values and persistent uncertainty. During development a nested sandbox refused launch before scenarios. The standalone launcher retained its default-deny policy. The reporter control in `cd tools && python3 -m unittest test_verify` rejected the old three-summary output.

This verifies an in-memory model only. Actual settings parsing, write ordering, autosave timing, boot behavior and recovery on hardware remain unverified.

## Direct invocation control

Static review at `76e2159` found that naming the lifecycle module explicitly in unittest bypassed the runner. Inside the sandbox after both probes, launch a fresh interpreter with the same environment and no in-process authorization. Require refusal before any replay or trace. The authorized suite must still pass. Stop if environment inheritance alone permits execution.
