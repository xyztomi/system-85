"""Required offline suites, shared with the host evidence reporter."""
LIFECYCLE = "offline_lifecycle"
OFFLINE_MODULES = (LIFECYCLE, "test_flow", "test_engine")
# make check-offline also runs the launcher tests in a separate process.
OFFLINE_SUMMARIES = 1 + len(OFFLINE_MODULES)
