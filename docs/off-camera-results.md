# What we learned from the virtual GX85

[Home](../README.md) · **Off-camera results** · [Features](features.md) · [Troubleshooting](troubleshooting.md)

**We can now test changes to SYSTEM 85 without connecting a camera.** When we deliberately made the virtual camera lose a saved setting, the tests traced the failure to three actions in the model — startup, a theme edit and closing the menu. The unmodified model saved the setting when we replayed those actions. We still have no evidence that a real GX85 would survive an interrupted firmware rewrite.

[Milestone #31](https://github.com/xyztomi/system-85/issues/31) left the installation mechanism unchanged. SYSTEM 85 remains a development preview. There is no SYSTEM 85 camera release.

## What happens if the installer loses contact?

This was the most important finding. In a simulation, the user told the installer that an update had finished. Before the installer could check the result, the simulated camera disconnected. The installer saved what the user had reported. **The actual outcome of the update was still unknown.**

The engine returned an error. Its help nevertheless said “Nothing irreversible was done” and suggested starting the installer again. We reproduced both messages after each of the two simulated updates. A progress entry alone cannot support either conclusion.

We kept these warnings visible in the test report. The test checks whether the engine stops and how the next session responds. It records misleading help separately, so both a pass and a warning can appear together. The installer wording remains unresolved. **A disconnect provides no evidence that another rewrite is safe.** The restart experiments below used disposable data throughout. They are not recovery instructions.

| What we simulated | What the next demo session did |
| --- | --- |
| The user cancelled before confirming an update | Offered the steps that still remained |
| An interruption left the result unknown, contact was lost before verification, or the checks disagreed | Refused to proceed when given contradictory camera data |
| The camera check succeeded but the computer could not save progress | Used the verified camera state and avoided repeating a completed update |

We repeated five cases at both updates. The middle row groups three cases that led to the same refusal. Six of the ten restarts refused to proceed. We supplied the contradictory readings in the model. We do not know whether a physical camera would restart, respond over USB or return a useful reading.

## What the virtual camera represents

The model uses a **Lumix DMC-GX85KGCS**, body firmware **1.3** and a **Panasonic H-X015** lens as its reference. Its identifier is synthetic. The region and lens firmware remain unknown. Selecting this profile only tells the tests which behavior to model.

The menu simulator renders the interface on a computer. The virtual camera answers a different question. When power, storage or communication changes, what state should survive?

For example, a test starts with the default theme, changes it and shuts down with the edit still pending. The next start shows the default. The test then makes the same edit, closes the menu to simulate a successful save, and restarts. This time the new theme survives. The model also checks missing, damaged, full and read-only cards. Actual card writes and power-off timing remain untested.

### Why removing the card matters

The card carries the add-on menu. Camera preparation changes the firmware inside the body. A prepared camera can show the **stock interface** without the card-loaded menu while still running modified firmware.

Returning to **stock firmware** requires a separate rewrite on a functioning camera. Removing a card cannot establish recovery from a failed rewrite. The [original NOVA installation guide](installation-first-time.md#the-risks-plainly) describes upstream work on a GX80. That experience cannot establish compatibility with this GX85.

## What passed and what it tells us

The [final milestone run](https://github.com/xyztomi/system-85/actions/runs/53054332167) passed all nine required verification stages. Here is how to read those results.

| Evidence | What we learned | Still unknown |
| --- | --- | --- |
| Isolated installer tests | The guided flow and demo engine handled scripted answers, low battery, cancellation and the restart cases above | Live USB, backups, real firmware writes and recovery |
| Repeatable fault tests | The 32 routine sequences and a separate 4,096-sequence stress run each covered all 11 tracked states and outcomes without a failure | How often faults occur in use, and faults outside the model |
| ARM compilation | The shared source compiled for firmware 1.2 and 1.3 | Whether a complete image would link, boot or run on this body |
| ARM emulation | One menu animation function matched the computer version across 1,253 frames in 26 cases | The camera’s display timing and the rest of its firmware |
| Pull request controls | GitHub blocked a deliberately failed build and a separate build that skipped a required step | Defects outside the checks we wrote |

The final report also lists **29 skipped tests**. They depend on files such as firmware images, camera memory captures or release packages that were unavailable in this run. We have no result for those cases. Passing a required stage does not fill these gaps or give a probability of installation failure.

## Where to go next

- To explore the menu without a camera, follow the [simulator quickstart](../site/simulator.md).
- To inspect the numbers, original failures and reproduction commands, read the [engineering report for #31](verification-results.md).
- To understand the decision to keep development off-camera, see the [project safety policy](https://github.com/xyztomi/system-85/blob/main/docs/safety.md).
