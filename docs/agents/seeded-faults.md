# Seeded virtual camera faults

## Before implementation

Static analysis for [#41](https://github.com/xyztomi/system-85/issues/41) under [#31](https://github.com/xyztomi/system-85/issues/31) at ba930bd on macOS 27.2.1 arm64 with Python 3.15.3.
The [model](../../installer/tests/virtual_camera.py) saves on close and discards pending edits on shutdown. [Fixed traces](../../installer/tests/offline_lifecycle.py) cover storage and unknown preparation. The [disconnect finding](interruptions.md) shows why losing communication must not imply success. The [sandbox](offline-isolation.md) removes temporary files and replaces the environment. There is no existing seeded replay protocol or capacity model here.

After both probes, first plant a lost save in a disposable model. Predict a nonzero run on a generated close, then the same failure on replay of the printed seed and actions. Independently require theme 1 on writable storage after a valid close and unchanged storage on refusal. Delete actions while the same violation survives. Stop on lost isolation, missed detection, mismatched replay or unexpected persistence. Only then expand to bounded mixes of card faults, communication loss, malformed commands, exhausted space and power cycles. Use synthetic tokens throughout.

## Run and replay

Use the [offline prerequisites](../verification.md#isolated-installer-checks) and record `git rev-parse HEAD` and `sw_vers` with the campaign line. It identifies Python, Darwin, architecture and a SHA-256 digest of the [runner](../../installer/tests/offline_faults.py) and [model](../../installer/tests/virtual_camera.py), including disposable edits. Keep the same checkout, interpreter and host configuration for seed replay.

- `make test-faults` runs seeds 0 through 31. This budget also runs in `make check-offline`. Use `make stress-faults` for seeds 0 through 4095. Each independent seed selects 16 chunks of one to three actions, starting powered off with a writable card. The launcher retains its 180-second timeout.
- On the first failure, save the public `Fault` line before closing the terminal. It gives the seed, trace, failure category and a reduced trace. The reducer removes one action at a time until no single deletion retains that category. It does not guarantee a globally shortest trace.
- For example, run `python3 -I tools/offline.py --faults 0` to regenerate seed 0 or `python3 -I tools/offline.py --faults 0 RCPWRCSECCPBXRCPWCXDECPFEPBPS` to use its exact actions. Explicit actions override generation. Supply only a seed in range and 1 to 48 public tokens. Each focused run also checks the saved regression separately.
- S starts, P shuts down, E edits and C closes. D disconnects and R reconnects the synthetic edit and close channel. Power and storage remain local. X is a NUL-suffixed close. M removes storage. W, F, B and L insert writable, full, corrupt and read-only cards respectively. Full models zero remaining save capacity.
- The summary counts campaign scenarios attempted and failures. Uncovered lists missing interface states (off, shooting, menu, stock) and outcomes (offline, refused, saved, full, read-only, corrupt, missing). Both budgets require all eleven. One-trace runs can leave gaps. Unknown preparation remains in the fixed lifecycle tests.

## Observed results

Simulation verified at `53894f6` on arm64 macOS 27.2.1, Darwin 27.2.0, Python 3.15.3. Both Make budgets passed with 32 and 4096 scenarios respectively, zero failures and no missing tracked states or outcomes. Static analysis passed with `make typecheck`.

Run `python3 -I tools/test_offline.py OfflineLauncher.test_seeded_lost_save_replays OfflineLauncher.test_fault_replay_bounds_and_coverage` to repeat the [controls](../../tools/test_offline.py). Both passed. The first discards the saved card in a temporary checkout. Seed 0 above failed with lost-save, repeated with identical source and environment on seed and trace replay, and reduced to SEC. The unmodified model passes SEC. The second checks a partial trace, invalid input privacy and budget limits.

These results cover synthetic state transitions only. They leave real transport, timing, filesystem capacity, physical restart and firmware recovery unverified. The installer is unchanged.
