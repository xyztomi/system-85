# SYSTEM 85 contributor guide

Use terminal commands, APIs and connected services. Control the desktop or browser only on explicit request. Ask before operating a camera, writing to an SD card or changing Mac security settings.

- Follow [camera safety](docs/safety.md) and [ADR 0001](docs/adr/0001-off-camera-development.md). Keep the personal GX85 off-limits, freeze firmware installation changes and prioritize isolated virtual camera testing over new features.
- Before every implementation, [research and record evidence](docs/verification.md). When reliable precedent is missing, start with a small isolated experiment. Require applicable automated safety checks before merge.
- Start with [the handoff](docs/agents/handoff.md) for repository history and [GitHub Flow](CONTRIBUTING.md#github-flow) for branches, documentation updates, PRs and cleanup. Read the live ticket, parent and blockers. Run `make doctor` before publishing.
- Before porting upstream work, read the [adoption review](docs/agents/adoption-review.md) and check the current revision.
- For camera, simulator, desktop or handbook UI changes, read the [identity guidelines](CONTRIBUTING.md#camera-identity) and [UI development map](developer/docs/DESIGN.md#ui-development-map). Regenerate derived assets with their inputs.
- For builds, mocks and camera modules, start at [DEVELOPERS.md](developer/DEVELOPERS.md). See [TESTPLAN.md](developer/TESTPLAN.md) for hardware coverage.
- Run `make check` before opening a PR. Follow [verification](CONTRIBUTING.md#verification) for screenshot evidence, optional fixtures and post-merge checks.

## Agent skills

### Issue tracker
Use [GitHub Issues](docs/agents/issue-tracker.md) on xyztomi/system-85.

### Triage labels
Use the [five default labels](docs/agents/triage-labels.md).

### Domain docs
Use the [shared glossary and ADR conventions](docs/agents/domain.md).
