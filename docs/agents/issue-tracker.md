# GitHub Issues

Use GitHub Issues on xyztomi/system-85. Check `gh repo view xyztomi/system-85 --json nameWithOwner` before publishing. Always pass `-R xyztomi/system-85` to gh issue commands because the clone also has an upstream remote.

Run `python3 tools/doctor.py --tickets 31` for the parent, direct children, open blockers and unblocked open children. Replace 31 with another parent number as needed. The read-only lookup refuses incomplete blocker lists and repositories above 500 issues. Check labels and read the selected ticket before starting.

- Fetch context with `gh issue view NUMBER -R xyztomi/system-85 --json title,body,labels,comments,parent,blockedBy`.
- Publish a spec with `gh issue create -R xyztomi/system-85 --title TITLE --body-file FILE --label ready-for-agent`.
- Create each approved ticket with the same command and add `--parent NUMBER`. Use `--blocked-by NUMBER` for actual dependencies. If the CLI lacks these options, use GitHub's sub_issues and dependencies/blocked_by REST endpoints with database IDs.
- List work with `gh issue list -R xyztomi/system-85 --label ready-for-agent --json number,title,parent,blockedBy`. Start a child only when all blockers are closed.
- Use gh issue edit for labels. When authorized to close work, comment with the outcome before closing. Leave the parent open during ticket creation.

**PRs as a request surface: no.** Treat upstream PRs as references outside issue triage.
