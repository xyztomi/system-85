# SYSTEM 85 session handoff

Open the Git root, originally `~/code/lumix-gx85/nova`. The directory kept its original name. [SYSTEM 85](https://github.com/xyztomi/system-85) is independent. The old xyztomi/nova fork is a backup with duplicate issue numbers. The optional upstream remote points to frxncyyy/nova for comparisons.

## Pick a task

Read [spec #1](https://github.com/xyztomi/system-85/issues/1) and use the [live tracker](issue-tracker.md) to select one open child without open blockers. The [adoption review](adoption-review.md) records upstream candidates at specific commits. Follow [GitHub Flow](../../CONTRIBUTING.md#github-flow).

## Development baseline

- [PR #10](https://github.com/xyztomi/system-85/pull/10) established the documentation. The inherited v1.0.0 tag is NOVA at a9cc1b0. The [unbranded interface](../../CONTRIBUTING.md#camera-identity) remains a design goal beyond the first milestone.
- [Issue #2](https://github.com/xyztomi/system-85/issues/2) tracked six missing simulator symbols. The host build now supplies camera substitutes. See [verification](../../CONTRIBUTING.md#verification) for the clean checkout checks and [simulator commands](../../developer/DEVELOPERS.md#4-the-pc-simulator) for custom previews.
- [Issue #3](https://github.com/xyztomi/system-85/issues/3) added a shared macOS launcher for Installer and Webcam in [PR #12](https://github.com/xyztomi/system-85/pull/12). Run `make test-packaging` to check both architectures. The tests run the extracted scripts with simulated signing and quarantine tools. App launch and USB access still need real Mac testing.
- [Issue #4](https://github.com/xyztomi/system-85/issues/4) covers [installer USB selection](../../developer/INSTALLER.md#usb-library-selection). The offline tests exercise readiness and transport construction. Loading a shipped dylib and connecting a camera remain unverified. Webcam has a separate lookup.
- [Issue #5](https://github.com/xyztomi/system-85/issues/5) added `make test-display` to the host checks. macOS CI also compiles the v1.2 camera sources with `make check-arm` and runs display, spring and simulator tests with `make test-sanitize`. See the [test list](../../developer/DEVELOPERS.md#62-test-list) for the simulated release orders and remaining hardware assumptions.
- [Issue #6](https://github.com/xyztomi/system-85/issues/6) covers the shared Live LUT spring. Run `make test-spring` for jumps and reversals. Upstream #29 and #33 include an older version of this fix. Keep the local spring when adapting favourites.
- [Issue #7](https://github.com/xyztomi/system-85/issues/7) adds a separate Live LUT favourites view. See [simulated restarts and settings budget](../../developer/DEVELOPERS.md#live-lut-favourites) before extending settings for films. The host tests use synthetic packs, GX3 files and CUB replacements. Camera directory enumeration and scan time still need hardware verification.
- [Issue #8](https://github.com/xyztomi/system-85/issues/8) adds the FAV film shelf. See [film favourites](../../developer/DEVELOPERS.md#film-favourites) for card identities, the settings budget and offline label regeneration. `make check-films` verifies generated data offline. Camera button mapping, card access and save timing need hardware verification.
- [Issue #9](https://github.com/xyztomi/system-85/issues/9) persists the last eight explicit film loads. See [film state transitions](../../developer/DEVELOPERS.md#film-state-transitions) for preview behaviour, card identity and restart tests. RECENT is always visible, so press ▲ twice from Colour for FAV.
- For focused film shelf tests, run `make test-films`. For menu work, run `make check-ui` before review. See [interaction tests](../../developer/DEVELOPERS.md#simulator-interaction-tests) for reusable gestures and failure evidence, and [documentation screenshots](../../developer/DEVELOPERS.md#documentation-screenshots) for updating PNG and WebP files together.
- After merging, `make finish` checks the Host checks push run for the synchronized main commit. Retry once CI completes if the run is pending.
- The [initial website deployment](https://github.com/xyztomi/system-85/actions/runs/52039635025) failed because Pages was unavailable. Deployment is now manual. Publishing the site is outside this milestone.
