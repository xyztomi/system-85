# Contributing to SYSTEM 85

SYSTEM 85 is an independent project based on [NOVA](https://github.com/frxncyyy/nova) for the GX85. The first [development milestone](https://github.com/xyztomi/system-85/issues/1) covers menu reliability, favourites and macOS tooling.

## Camera identity

Use **SYSTEM 85** on GitHub and in the camera's About screen. These guidelines describe the intended interface. The project still contains the upstream UI.

- Start directly in the camera experience. Add no project logo, branded startup message or splash screen.
- Keep the shooting display, menus and controls free of project and manufacturer branding. Name actions by what they do. For example, use “Settings” and “Reset settings” where the scope is clear.
- Show the project name, version and original NOVA credits in About. Preserve upstream attribution in documentation and retain the complete [license](LICENSE), including the Commons Clause.
- Keep existing file names, settings keys and firmware identifiers compatible. A display name change alone is no reason to rename them.

## GitHub Flow

Keep `main` ready to use. Each change goes through a short-lived branch and a pull request on [SYSTEM 85](https://github.com/xyztomi/system-85). The `upstream` remote points to the original NOVA project.

1. Pick an unblocked [ticket](https://github.com/xyztomi/system-85/issues). Read its parent spec and acceptance criteria. Check the working tree for unrelated edits.
2. Fetch the latest main branch and branch from it. For example, for issue #2 run `git fetch origin main` followed by `git switch --no-track -c fix/2-macos-simulator origin/main`.
3. Make focused commits and run the [relevant checks](AGENTS.md#verification). For camera UI changes, include before and after simulator frames when available. Identify anything that still needs hardware verification.
4. Push with `git push -u origin HEAD`. Open a PR against `xyztomi/system-85:main`. With GitHub CLI, specify `gh pr create -R xyztomi/system-85 --base main` to avoid targeting the original project.
5. Link the ticket, summarize the user-visible change and record test results. Use `Closes #2` only if the PR completes that ticket. Keep the parent spec open while work remains.
6. Address review feedback and check results before merging. After merge, delete the merged branch and update local `main` with `git pull --ff-only origin main` while on `main`.

For changes inspired by upstream PRs, consult the [adoption review](docs/agents/adoption-review.md) and recheck the exact revision before porting.
