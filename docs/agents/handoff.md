# SYSTEM 85 session handoff

## Start here

Open the Git root. On the original Mac it is `~/code/lumix-gx85/nova`. The directory kept its original name. Read [AGENTS.md](../../AGENTS.md) and [GitHub Flow](../../CONTRIBUTING.md#github-flow) before making changes.

The independent repository is [xyztomi/system-85](https://github.com/xyztomi/system-85). Use it for issues, branches and PRs. The old xyztomi/nova fork is a backup with duplicate issue numbers. The optional upstream remote points to frxncyyy/nova for comparisons. Preserve the [original license](../../LICENSE) and attribution.

## First task

Start with [#2, the Apple Silicon simulator](https://github.com/xyztomi/system-85/issues/2) if it is still open. Read [parent spec #1](https://github.com/xyztomi/system-85/issues/1) and the [review evidence](adoption-review.md). Work on one ticket per branch. Check current blockers before starting.

```sh
git status --short --branch
gh issue view 1 -R xyztomi/system-85 --json title,body,comments
gh issue view 2 -R xyztomi/system-85 --json title,body,comments,blockedBy
```

Reproduce the link failure using [the documented build](../../developer/DEVELOPERS.md#4-the-pc-simulator) from `developer/`. The review lists the six missing symbols. Keep simulated camera behavior in the host build. Once the executable links, check the rendered frame and exercise both touch and button input.

```sh
out=$(mktemp -d)
host/sim "$out" "T1 M1 !video"
file "$out/video.ppm"
```

Expect a 720 × 480 PPM. A host preview does not verify physical camera behavior.

## Initial ticket map

| Ticket | Deliverable | Initial blockers |
| --- | --- | --- |
| [#2](https://github.com/xyztomi/system-85/issues/2) | Mac simulator build and screenshot | None |
| [#3](https://github.com/xyztomi/system-85/issues/3) | Installer and Webcam launchers | None |
| [#4](https://github.com/xyztomi/system-85/issues/4) | Consistent USB readiness and transport | None |
| [#5](https://github.com/xyztomi/system-85/issues/5) | Safe display handoff | None |
| [#6](https://github.com/xyztomi/system-85/issues/6) | Long Live LUT jumps | None |
| [#7](https://github.com/xyztomi/system-85/issues/7) | LUT favourites | #2 |
| [#8](https://github.com/xyztomi/system-85/issues/8) | Film favourites | #2 |
| [#9](https://github.com/xyztomi/system-85/issues/9) | Eight recent applied films | #2 |

## Baseline at the planning handoff

- [PR #10](https://github.com/xyztomi/system-85/pull/10) covers documentation only. The code and inherited v1.0.0 tag come from NOVA at a9cc1b0. No candidate PR has been adopted. Test results in the review describe individual candidate revisions.
- Keep the existing camera engine and physical controls. The [unbranded UI](../../CONTRIBUTING.md#camera-identity) is a design decision for future work. The broad redesign falls outside the first milestone.
- The [initial website deployment](https://github.com/xyztomi/system-85/actions/runs/52039635025) failed because GitHub Pages was unavailable. This does not block simulator or installer work. Website publication is outside this milestone.
