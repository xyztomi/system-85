# Isolation evidence for [#34](https://github.com/xyztomi/system-85/issues/34)

## Before implementation

Static analysis at 0f0634c on arm64 macOS 27.2.1, Python 3.15.3. The [audit](offline-audit.md) predates 8259817 and 4b44de3. Host checks now run [make check-offline](../../Makefile) separately. The contributor supplies a trusted local checkout and dedicated interpreter. The [launcher](../../tools/offline.py) replaces the environment and starts a new process group. The [suite](../../installer/tests/offline_suite.py) probes sibling reads, append, symlink traversal and external execution before loading flow and engine tests. A previous nested sandbox failed to launch. No automated interruption evidence.

[Engine tests](../../installer/tests/test_engine.py) supply JSON answers on stdin and check stdout and exit status. Host mode bypasses readiness. Losing --demo in [CLI selection](../../installer/gx80inst/cli.py) selects RealCamera and a live script runner. [USB lookup](../../installer/gx80inst/usbshim.py) can continue past an inaccessible override to bundled or packaged libraries. [Path overrides](../../installer/gx80inst/paths.py) can redirect storage. The old profile even allowed executable mappings from installer sources.

## Bounded experiment

The installed sandbox-exec(1) documents -f and -D but marks the tool deprecated. The installed system.sb names IOKit and Mach operations. dyld-support.sb permits sandbox queries. [Chromium's implementation](https://chromium.googlesource.com/chromium/src/+/HEAD/sandbox/mac/seatbelt.cc) checks sandbox membership, which alone cannot prove individual denials. The private query ABI and operation names may vary.

First compare policy queries in a disposable Python process under the existing profile against a known allowed fork and actual forbidden sibling access. Expect denial for IOKit, service lookup and outbound networking without opening anything. Repeat in a child. Use ordinary synthetic files for storage and library candidates, an inert substitute for live installer selection and positive controls for detector sensitivity. Never enumerate devices or connect to services. Stop before scenarios on unexpected grants, missing isolation or inconclusive results. Independently check launcher status, disposable directory removal and child termination after interruption. Preserve successful demo replies and required failure propagation.

The nested launch failed with sandbox_apply: Operation not permitted. In a standalone launch the original profile returned 0 for both process-fork and iokit-open-service. This contradicted the prediction. A temporary profile with explicit denials returned 1 for iokit-open-service, iokit-open-user-client, mach-lookup and network-outbound while fork remained 0. Use those exact names and retain the checks. No device or service was contacted.

## Reproduce the controls

From the Git root on macOS with a dedicated Python 3.11 or newer, record `git rev-parse HEAD`, `sw_vers` and `python3 --version`. Run `make check-offline`. No downloads, secret inputs or firmware are needed. For just the launcher controls run `python3 -I tools/test_offline.py`. Use a normal terminal if nested sandbox creation is unavailable. Never relax system security or run discovery as a fallback.

- [Launcher tests](../../tools/test_offline.py) inject synthetic repo, data, work, backup and USB overrides. They check missing-profile refusal before a sentinel, cleanup after success, and exit status 128 plus the signal number, pipe closure, child disappearance and workspace removal after SIGTERM, SIGHUP and SIGINT.
- Both processes query policy, require a permitted local write and reject external execution and read/append via direct, parent-relative and symlink paths. The disk and volume names exist only beneath a disposable directory. The explicit absolute device and volume rules in the [profile](../../tools/offline.sb) receive static review only.
- A child substitutes library discovery and loading. A file detector must see permission failures for system, explicit override, bundled and package candidates, then accept a disposable override. The sandbox hid the override during the existence check, so the test substitutes a positive existence result while retaining the real open attempt on a synthetic file. The [demo bootstrap](../../installer/tests/offline_engine.py) rejects a missing demo flag before protocol output and substitutes live camera and script constructors. Existing demo replies still exercise the JSON protocol.

Simulation verified at `bca2fc2` with `make check-offline` on arm64 macOS 27.2.1 and Python 3.15.3. Three launcher tests passed, both process probes passed, 30 guided flow and 14 engine tests passed and ten optional fixture cases skipped. The original profile failed the new IOKit check. At the same revision, `python3 -I tools/offline.py` exited 71 before the scenario when the outer sandbox refused nested launch.

This covers trusted tests, a local runtime and checkout, and catchable interruption. The outer launcher and test harness are trusted. SIGKILL of the launcher, other OS versions, hosted CI and actual hardware behavior remain unverified. No camera, disk device, mounted card or live installation service was tested.
