# Verification efficiency and evidence

## Before implementation

Static analysis at a84006a for [#42](https://github.com/xyztomi/system-85/issues/42) under [#31](https://github.com/xyztomi/system-85/issues/31). The [local reporter](../../tools/verify.py) combines output streams and recognizes unittest totals and two exact disconnect messages. The [host workflow](../../.github/workflows/host.yml) repeats the Make list independently. [Seeded faults](seeded-faults.md) print replay tokens inside the sandbox but quiet verification discards them. The false save fixed in fb2cadf exposed the need for independent result checks on all four transitions.

The clean fb2cadf report on macOS 27.2.1 arm64, Python 3.15.3, took 82.071 seconds for check-offline. [Launcher controls](../../tools/test_offline.py) reran full suites to prove selection, cancellation, malformed output and blind retry before the integrated run. [Delivery](../../tools/doctor.py) printed identical pending status every 15 seconds. The [prior interruption controls](interruptions.md) require real parent and child probes and separate import and execution environments. Keep them. Never reuse a prior pass or allow arbitrary selection in the integrated runner.

## Bounded experiment

First feed synthetic Make output with a planted lost save and private marker through the reporter. Expect a failing exit, a replayable public command and no private marker. Compare with direct isolated replay. Require the exact module sequence, validated campaign budget and outcomes. Try missing, skipped, duplicated and malformed evidence. Narrow repeated scenarios only inside disposable launcher controls. Require the same planted failures, cleanup and independent full integrated inventory. Compare stage times on the same host, accounting for build state. Stop on a lost diagnostic, absent probe, incomplete required suite or unexpected access. Use fake clock and GitHub results to check progress output without delaying failure or timeout. Keep the installation freeze.

[ARM compilation](../../tools/check_arm.py) currently passes all sources to one driver. Try four disjoint batches in the existing private staging directory, preserving flags, required inputs, and the exact object inventory before publication. Compare with serial object bytes and run the controlled 1.2 failure before accepting the change. For hosted runs keep desktop, handbook, merge whitespace and visual comparison separate. Cancel superseded PR runs only.

## Local and hosted runs

After setup, use `make verify` from the repository root. The [host workflow](../../.github/workflows/host.yml) runs the same command with verbose output and uploads `developer/out/verification.json` as `host-verification`. Only a newer run on the same PR cancels a previous run. Each main push keeps its own delivery evidence. Desktop and handbook checks, PR whitespace checks and visual evidence remain separate.

The report names the revision, checkout status, tools, target inputs and expected behavior. Check the top-level result and each stage's command, scope, exit code and evidence class. A failed stage stops later work except for the independent ARM pair. Missing stages have no result. Within check-offline, boundaries list the launcher and each started suite with a unittest summary. The sandbox still checks audited names and rejects unexpected skips. Optional skips list only known fixture-dependent case IDs. See [fixture groups](installer-coverage.md). Counts of tests and generated scenarios are separate.

The campaign records the inclusive seed range, scenarios attempted, uncovered outcomes, model and runner digest, runtime and any first failure. At the same clean revision with the recorded Python and architecture, run the printed Replay command from the root. Compare the digest before attributing a different outcome to the same source. A dirty checkout needs its original changes. For a planted failure in a temporary copy run `python3 -I tools/test_offline.py OfflineLauncher.test_seeded_lost_save_replays` to recreate it. It uses the public report parser to recover the replay arguments. Replaying SEC in an unmodified checkout should pass. Never substitute real devices or firmware.

## Controls

- `python3 -m unittest tools.test_verify tools.test_doctor` exercises synthetic reports, fixture omissions, required skips, malformed and duplicate evidence, privacy and status changes. The registration test compares offline test methods with the inventory, disposable copies and offline module typecheck inputs without executing camera scenarios. Keep new isolated suites under the offline_ prefix and register their cases in [offline_config.py](../../installer/tests/offline_config.py).
- `make check-offline` injects false save results on disconnect, reconnect, removal and replacement. Disposable installer controls discover and audit all cases, then run one relevant case per selected installer suite. The real integrated command still runs every discovered case. Both probes remain mandatory.
- ARM sources compile in four batches per configuration, staging all objects before publication. `make test-arm-failure` checks independent results. Sanitizer builds have two Make jobs with distinct output paths. Verification never reuses previous test results.
- Delivery checks still poll every 15 seconds. They print changes immediately on observation and repeat unchanged status once a minute.
