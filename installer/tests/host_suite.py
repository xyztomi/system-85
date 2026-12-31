"""Run only the existing host subset and identify allowed fixture skips."""
import os
import unittest

from offline_config import OPTIONAL_HOST


if __name__ == "__main__":
    if os.environ.get("SYSTEM85_HOST_ONLY") != "1":
        raise SystemExit("Use make test for host-only checks")
    suite = unittest.defaultTestLoader.loadTestsFromNames(["test_card_platform", "test_cli", "test_core"])
    result = unittest.TextTestRunner().run(suite)
    # Portability diagnostics can end without a newline on buffered stdout.
    print(flush=True)
    for case, _ in result.skipped:
        if case.id() not in OPTIONAL_HOST:
            raise SystemExit(f"Required host case skipped: {case.id()}")
        print(f"Host fixture skipped {case.id()}", flush=True)
    if not result.wasSuccessful() or result.expectedFailures or result.testsRun <= len(result.skipped):
        raise SystemExit("Host installer checks incomplete")
