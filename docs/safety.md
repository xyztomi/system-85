# Camera safety

**Keep the personal GX85 out of development.** No USB probes, RAM experiments, physical card preparation or firmware updates. No additional camera purchase is required. Keep the installation mechanism frozen, including changes intended to improve it. Stop and document defects for separate review.

See the [off-camera results](off-camera-results.md) and [engineering evidence](verification-results.md) for the completed tests and unresolved installer advice.

## What removing the card changes

The [installation guide](installation-first-time.md#the-risks-plainly) describes two firmware rewrites for initial preparation. Booting without the card disables the add-on while leaving the firmware changes in place. Restoring stock firmware requires another rewrite on a functioning camera. That procedure offers no demonstrated recovery for a camera that cannot boot.

Never interrupt a firmware update or remove power during one. See [Panasonic's update precautions](https://av.jpn.support.panasonic.com/support/global/cs/dsc/download/ff/step1.html). The [installer report](../developer/INSTALLER.md) describes upstream GX80 results. Recovery after power loss on this GX85 remains unverified.

## Isolation requirements for new tests

- Run virtual camera tests in an environment denied access to USB devices, raw disks, removable volumes and live installer services. Use synthetic transports and disposable storage. Refuse to start if isolation cannot be established.
- Test that attempts to select a real transport, escape temporary storage or invoke a physical update fail before any device access. Use substitutes to detect attempts without probing real devices.
- Model interrupted operations, including unknown outcomes. If the model loses contact during a rewrite, preserve that uncertainty. Never assume a reboot succeeded or automatically retry a write.
- Treat unknown firmware, unexpected memory contents, missing required evidence and unsupported configurations as reasons to refuse installation. Record any gaps in existing behavior. These requirements describe the target design.

## Decision boundary

Passing [software checks](verification.md) never authorizes hardware use. Any future change to this boundary requires a separate explicit decision by the owner. Development can continue indefinitely without installation.

## Target camera

The owner reports a **Lumix DMC-GX85KGCS** with body firmware **1.3** and a **Panasonic H-X015** lens. Use the DMC-GX85 family and version 1.3 for the primary offline test profile. Leave the region and lens firmware unknown. Use synthetic device identifiers.

[Panasonic's firmware list](https://av.jpn.support.panasonic.com/support/global/cs/dsc/download/index.html) groups the GX80 and GX85 under 1.3. The [H-X015 specifications](https://help.na.panasonic.com/answers/features-and-specifications-lumix-lens-model-h-x015/) identify a 15 mm lens. The [upstream installation report](installation-first-time.md) covers the GX80 EG. Compatibility with this GX85 configuration remains unverified.

Report test counts, failures and coverage with their scope. Never convert them into an installation safety percentage or a probability of bricking the camera.
