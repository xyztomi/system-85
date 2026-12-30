# Installer verification follow-up

## Before implementation

Static analysis at d0f6b4e, arm64 macOS 27.2.1 and Python 3.15.3.
The [previous experiment](installer-coverage.md) caught repeated cancellation.
The [engine](../../installer/gx80inst/engine.py) routes JSON through original stdout,
redirects ordinary prints and queues a reply matching the pending ID.
In a temporary demo bootstrap, substitute a primary reply for a single
cancel. Expect the next prompt to fail the client and the sandbox to exit.
Never change the installed engine.

The [launcher tests](../../tools/test_offline.py) use unittest.main, which
accepts partial skips. [CI](../../.github/workflows/host.yml) runs them via
Make. The [reporter](../../tools/verify.py) allows optional installer skips.
Follow the [spring controls](../../tools/test_spring_workflow.py) and
force a skipped launcher case in a temporary checkout. Require nonzero status
independently of the runner summary. Keep the named audit independent of
discovery and derive suite selections from [one inventory](../../installer/tests/offline_config.py).
A focused installer run should include both probes and the same installer
cases as the full suite. Stop on any unexpected grant or missing evidence.

Earlier shell redirections created predictable files before moving them
into private storage. Follow [private session guidance](../verification.md#local-host-report).
Use an inert command with a known failing status and separate output streams.
Check restricted access, cleanup and status on failure and interruption.
[Delivery verification](../../tools/doctor.py) already reads blockers for #31.
Reuse its GitHub response format, compare synthetic open and closed blockers,
refuse incomplete lists and cross-check the live ready set against make finish
(which reported only #39). No GitHub writes are needed.

The first ignored-cancel experiment reached the unexpected prompt but
reported PermissionError instead of the assertion. The sandbox denied
the helper's kill request. The engine reader already cancels on EOF.
Close stdin first, bound the wait for normal exit and require the original
assertion to reach the outer command. Keep the launcher process-group
timeout and all existing policy denials.

## Local observations

Simulation on arm64 macOS 27.2.1 with Python 3.15.3 reproduced a zero
exit with one of two launcher controls skipped before the change.
Run `make check-offline` to reproduce the corrected refusal and the
ignored-cancel fault. The latter now reports the extra prompt as a
test failure. The focused command ran flow and engine after both
probes and omitted lifecycle scenarios. At `4ca9bc4`, `make check-offline` passed 14 launcher controls,
six lifecycle cases, 30 guided cases and 15 engine cases. Ten optional
guided fixture cases skipped. The same test sources passed under
the [private log wrapper](../verification.md#local-host-report) and its
directory disappeared. No physical device or installation was tested.

Run `make check` for the simulated ticket and log controls. They check
incomplete blocker responses, output and status 23, fresh private storage
and cleanup on SIGTERM. Live read-only `python3 tools/doctor.py --tickets 31`
with the lookup in `4ca9bc4` after PR #52 reported #39 alone as unblocked, matching `make finish`.
