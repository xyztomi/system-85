# Interrupted preparation in the demo installer

## Before implementation

Static analysis at d9829b4 for [#40](https://github.com/xyztomi/system-85/issues/40) under [#31](https://github.com/xyztomi/system-85/issues/31).
The [CLI](../../installer/gx80inst/cli.py) creates a new fake camera for each demo.
[Progress](../../installer/gx80inst/state.py) describes the last step. The [flow](../../installer/gx80inst/flow.py) saves a user report before post-update verification, ignores progress save errors and chooses the remaining route from fresh facts.
The [existing restart case](../../installer/tests/test_flow.py) and [ignored cancellation control](installer-retro.md) leave cross-process uncertainty open.
The modern confirmation promises that an early stop leaves old firmware intact. This conflicts with the [safety boundary](../safety.md). Record that wording as an unsupported assurance for separate review. No hardware recovery inference or installer change.

## Bounded experiment

After both isolation probes, drive the [demo protocol](../../installer/tests/test_engine.py) using scripted answers and the synthetic GX85 1.3 profile. First report power loss at update 1. Predict verification failure and refusal on a fresh process reading contradictory facts. Compare terminal messages and exit status with a disposable camera journal independent of progress.json. Stop on isolation failure, another update after uncertainty, false success or a missing fault. Then repeat for update 2 and compare against a verified checkpoint. A verified first update should leave just the loader update. A verified second should leave no rewrite.

## Reproduction and fault map

Run `make test-interruptions` on macOS with the [offline prerequisites](../verification.md#isolated-installer-checks). The [five cases](../../installer/tests/offline_interruptions.py) each run twice, once per update, starting from stock in a fresh sandbox subdirectory. A first demo subprocess answers prompts through JSON, then a second accepts every prompt against the same files. The [bootstrap](../../installer/tests/offline_engine.py) repeats the policy probe before selecting the test workspace. Only the first process receives an injected interruption. Both run the normal installer decision logic. Check the update number on subtest failure.

| Point for each update | Injection | First exit | Restart |
| --- | --- | --- | --- |
| Before confirmation | JSON cancel | 5, stopped | Complete the two or one remaining updates |
| During the locked prompt | Record unknown power-loss outcome and report the unexpected event | 1, abnormal finish | Refuse |
| After the user reports completion | Simulate unplugged camera and decline reconnect | 2, camera missing | Refuse despite the saved user report |
| At verification | Supply contradictory firmware blocks | 1, unexpected state | Refuse |
| From the update prompt through the next step | Block progress.tmp with a directory, then cancel after the camera check succeeds | 5, stopped with stale progress | Complete only the remaining loader update or skip both |

Each refusal must exit 1 without another update or success instructions. The journal records synthetic outcomes independently of the installer's progress file. An unknown outcome reappears as contradictory fake camera facts. The experiment supplies that evidence explicitly. The stock demo alone forgets camera state between invocations. The final installed state includes a simulated passing loader test.

Run `make check-offline` for the negative control. In a disposable checkout the [launcher test](../../tools/test_offline.py) substitutes stock facts on uncertain restart and requires the power-loss case to fail on a blind retry.

The model uses the [virtual profile](../../installer/tests/virtual_camera.py) for model, version and synthetic ID. Area 0x001 is a fictional demo input. Actual region and lens firmware remain unknown. The demo substitutes readiness, card preparation, backup and camera operations and skips cosmetic delays. Storage failure here affects host progress only. Power loss models a reported interruption, without timing flash writes or killing the host. USB, physical storage, boot and recovery remain unverified.

## Observed results

Simulation verified at `1408ff3` on arm64 macOS 27.2.1 with Python 3.15.3. `make test-installer` passed 30 guided, 15 engine and five interruption tests. Ten optional fixture cases skipped. All ten interruption and restart pairs matched the table, including six refusals. The isolated negative control passed with `python3 -I tools/test_offline.py OfflineLauncher.test_blind_retry_fails_runner`. During development the child probe rejected path overrides left by guided tests. The client now passes only the original repository and data directory overrides until the child repeats the probe.

## Separate finding on disconnect

Run `make test-interruptions` and look for `Finding #40` from `test_disconnect_after_user_report`. For each update, the client reports completion and stops at the first failed reconnect. The [engine](../../installer/gx80inst/engine.py) returns exit 2 and an error result with empty next steps, but its [generic startup help](../../installer/gx80inst/cli.py) says “Nothing irreversible was done” and recommends starting the installer again. At this point the last progress entry records only the user's report and the simulated rewrite outcome is unknown. That assurance is unsupported. The second process refuses contradictory facts. This simulation cannot establish what a physical restart would do. Keep the help defect separate for review under the installation freeze.

## Follow-up experiment

At 9d975df, [verify.py](../../tools/verify.py) counts unittest summaries but drops findings in quiet mode. The [flow module](../../installer/tests/test_flow.py) sets paths during import and execution. A later child refused those overrides during #40. The [offline runner](../../installer/tests/offline_suite.py) shares the environment between modules and the installer selection runs all three suites. GitHub removed the merged branch before local cleanup, so fetching its deleted ref failed.

Use synthetic Make output to check that known findings survive without private text or changed pass counts. In a temporary checkout, leak variables at import and during a test. Require the next module to see the original environment. Compare a focused interruption run with the integrated run and force a blind retry in the disposable demo. Stop on a missed refusal, missing probes, leaked values or a changed suite inventory. For cleanup, check the already-deleted case against the local and remote refs for merged PR #56 without changing them.
