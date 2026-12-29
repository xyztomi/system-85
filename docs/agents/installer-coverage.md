# Installer simulation for [#38](https://github.com/xyztomi/system-85/issues/38)

## Before implementation

Static analysis at 71b0e41 on arm64 macOS with Python 3.15.3. Commit 8259817 added
[flow](../../installer/tests/test_flow.py) and [engine](../../installer/tests/test_engine.py)
to the sandbox. Commit e08a3c0 guarded demo selection after the
[isolation audit](offline-isolation.md). A nested sandbox previously refused to launch.
The [runner](../../installer/tests/offline_suite.py) rejects unexpected skips but
would accept a missing method in a nonempty suite. The baseline has 30 required
flow cases, ten fixture cases and 14 required engine cases.

The contributor supplies only a trusted checkout and dedicated Python.
The launcher sets temporary paths and host-only mode. After both probes,
the tests script answers to prompts. The engine receives JSON replies or
cancel on stdin. The [CLI](../../installer/gx80inst/cli.py) selects a fake
camera for engine --demo. The [flow](../../installer/gx80inst/flow.py) checks
battery before proceeding. The guided test simulates two failed connections
after a progress prompt and expects a cable warning, service-mode hint and
successful reconnect. This does not model losing contact during a rewrite.

In disposable checkouts remove a required engine method and separately corrupt
demo stdout. Expect the launcher to reject each and remove its workspace.
Check missing coverage by name independently of totals. For lowbatt expect
a charge warning, no update prompt and both terminal JSON and process status 3.
Expect 5 for cancellation and decline. Stop on missing isolation, unexpected
status or surviving children. Never use real adapters or private inputs.

## Reproduce on macOS

Run `make check-offline` at the Git root after reviewing the
[isolation requirements](../verification.md#isolated-installer-checks).
Use the [inventory](../../installer/tests/offline_config.py) to review
renames and additions. All discovered cases run. An audited name must
remain present even when its fixture is unavailable. New cases are
required by default.

| Suite | Required coverage | Substitutes and dependencies |
| --- | --- | --- |
| Guided flow (30) | Both versions, refusal, disconnect, lock and resume, card choice, loader repair and removal decisions | Fake cameras, scripted UI, tracked loader payload and target data. FlowBase bypasses preflight. Its real_flow helper records scripts, skips backup and stubs card preparation. |
| Demo engine (15) | JSON framing, encoding, prompts, install and remove, low battery, cancellation and decline | [Bootstrap](../../installer/tests/offline_engine.py) substitutes readiness and rejects live adapters. Demo simulates the camera, backup and cards and uses dry scripts. |

Ten optional guided cases report their reasons individually. One dry run
needs candidate packages, three RAM-key tests need decrypted 1.3 data,
four backup tests need a RAM dump, one replay needs both decrypted images
and two dumps, and one removal needs a restore package. These inputs stay
outside the disposable workspace.

The [launcher controls](../../tools/test_offline.py) reuse the sandbox and
a temporary source copy. One omits the protocol case. Another injects
extra output after the low-battery response and checks the launcher status,
child exit and workspace removal. The engine redirects normal prints to
stderr, so the injection uses the original stdout stream. Neither control
changes the shipping engine.

## Observations

Simulation verified with the test sources committed as `90cf558` on arm64
macOS 27.2.1, Python 3.15.3. Before the inventory check the modified suite
passed with only 13 engine cases. With the check, `make check-offline`
passed all ten launcher controls, including both expected failures,
six lifecycle cases, 30 guided cases and 15 engine cases. Ten optional
guided cases skipped. Low battery produced the charge warning and status 3,
cancel and decline returned 5, and the guided reconnect completed.
No production installer discrepancy was observed in those scenarios.
Readiness, physical writes, device behavior and recovery remain unverified.

Review at `64b93a4` identified two false positives. Repeated cancel messages
could mask a missed cancellation. A disposable flow test marked
`expectedFailure` failed its assertion but the command returned zero.
Require a single cancel at prompt three, the stop message and no further
question. Reject expected failures before printing a pass count. Repeat
`make check-offline` to include the extra launcher control.
