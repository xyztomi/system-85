# Seeded virtual camera faults

## Before implementation

Static analysis for [#41](https://github.com/xyztomi/system-85/issues/41) under [#31](https://github.com/xyztomi/system-85/issues/31) at ba930bd on macOS 27.2.1 arm64 with Python 3.15.3.
The [model](../../installer/tests/virtual_camera.py) saves on close and discards pending edits on shutdown. [Fixed traces](../../installer/tests/offline_lifecycle.py) cover storage and unknown preparation. The [disconnect finding](interruptions.md) shows why losing communication must not imply success. The [sandbox](offline-isolation.md) removes temporary files and replaces the environment. There is no existing seeded replay protocol or capacity model here.

After both probes, first plant a lost save in a disposable model. Predict a nonzero run on a generated close, then the same failure on replay of the printed seed and actions. Independently require theme 1 on writable storage after a valid close and unchanged storage on refusal. Delete actions while the same violation survives. Stop on lost isolation, missed detection, mismatched replay or unexpected persistence. Only then expand to bounded mixes of card faults, communication loss, malformed commands, exhausted space and power cycles. Use synthetic tokens throughout.
