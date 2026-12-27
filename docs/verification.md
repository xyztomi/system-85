# Evidence and verification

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
- `make check-arm` compiles v1.2 objects. Track v1.3 coverage separately for the [target camera](safety.md#target-camera). For a first execution experiment, compare the ARM version of [spring_step](../developer/src/ui.c) with the [host cases](../developer/test/ui/spring.c) frame by frame. Check bounds and settling independently. [Unicorn](https://www.unicorn-engine.org/) supports ARM execution. [QEMU documents board-specific limitations](https://www.qemu.org/docs/master/system/target-arm.html). Matching arithmetic cannot establish camera timing or boot behavior.
- Add reproducible randomized failures for storage, communication, malformed input and restart state. Save failing seeds and turn minimized cases into regression tests.

Require every change to pass applicable automated checks before merge, including compilation, sanitizer runs, regressions, isolation, simulated failures and firmware invariants. Verify merge enforcement separately from workflow execution. Report unavailable optional fixtures as skipped and leave dependent claims unverified. A skipped required check blocks merge.

## Phased verification plan

Keep the core suite free and runnable locally on macOS without a camera or proprietary firmware. After initial dependency setup, it must run offline. Keep optional fixture tests separate. GitHub checks should invoke the same local commands.

Follow the [approved ticket dependencies](https://github.com/xyztomi/system-85/issues/31). Independent work can proceed once its blockers close. Before closing each ticket, record the acceptance criterion, exact commands, versions, reproducible inputs, results, failures and remaining limitations. The table describes completion criteria for future work.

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
