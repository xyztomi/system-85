# SYSTEM 85 contributor guide

Work from the SYSTEM 85 Git root. This project targets the GX85 camera UI and macOS tooling. Use terminal commands, APIs and connected services. Control the desktop or browser only on explicit request.

Follow [GitHub Flow](CONTRIBUTING.md#github-flow). Create a short-lived branch from current `origin/main` for each ticket and target the project's `main` with a pull request. Keep direct pushes off `main`.

Read the [camera identity guidelines](CONTRIBUTING.md#camera-identity) before changing the UI. Keep SYSTEM 85 branding confined to GitHub and About. Preserve upstream attribution and compatibility identifiers.

## Start a session

- Read the [session handoff](docs/agents/handoff.md) for the initial baseline and suggested first task. Use live GitHub issues for current status.
- Read the ticket, parent spec and blocking issues. Check git status and preserve unrelated work.
- origin is xyztomi/system-85. upstream is frxncyyy/nova. Qualify GitHub operations explicitly. Review the exact upstream commit before taking a change. See docs/agents/adoption-review.md for the initial comparison.
- Keep host simulations separate from camera testing. Do not install firmware, modify a camera or SD card, or change Mac security settings without an explicit request.

## Where to work

- Start with developer/DEVELOPERS.md. Camera UI and display code live in developer/src. Check developer/docs/DESIGN.md for interaction and asset conventions. Change generator inputs and regenerate derived data together.
- developer/host runs real menu code with camera substitutes. Keep substitutes host-only. See developer/TESTPLAN.md for device checks.
- app and webcam contain desktop apps. installer contains the Python engine. tools/release packages both apps.

## Verification

- For UI work, follow developer/DEVELOPERS.md section 4 from developer/. Create a temporary output directory and run the simulator with the script `T1 M1 !video`. Check the resulting PPM. The review records a known baseline link failure.
- From tools/release run `python3 -m unittest`. From installer/tests run `python3 -m unittest test_card_platform`. Record unavailable fixtures, skipped checks and hardware coverage separately.
- Keep build outputs and local camera files out of commits. Report the commands run and any outstanding verification.

## Agent skills

### Issue tracker
Use GitHub Issues on xyztomi/system-85. See docs/agents/issue-tracker.md.

### Triage labels
Use the five default triage labels. See docs/agents/triage-labels.md.

### Domain docs
Use one root glossary and shared ADRs. See docs/agents/domain.md.
