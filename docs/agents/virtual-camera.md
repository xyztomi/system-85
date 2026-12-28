# Virtual camera lifecycle for [#37](https://github.com/xyztomi/system-85/issues/37)

## Before implementation

Static analysis at `a071e7d` on arm64 macOS 27.2.1 with Python 3.15.3. The [film restart tests](../../developer/host/test_recent_films.py) reuse synthetic storage. [Settings](../../developer/src/feat.c) default theme to 4, accept 0 through 4 and can recover from NOVA.NEW when NOVA.CFG is damaged. A b23 comment describes lost edits at power-off and suggests saving with the menu open. The b26 guard in cfg_write_safe_now supersedes that advice after b25 freezes. [Configuration round trips](../../developer/test/boot/emu_cfgrt.py) exercise saved values. Neither establishes shutdown timing or failure behavior on the owner's GX85. [Card removal](../safety.md) leaves preparation intact.

## Bounded experiment

Use the [isolated suite](offline-isolation.md) after its probes. Supply immutable synthetic cards and ordered actions in memory only. First try to change settings while off. Expect refusal without mutation. Compare restart against literal defaults and saved values, including shutdown with a pending edit, a refused write and damaged settings without a backup. Swap storage only while off. Expect an absent or bare card to give the stock interface on a prepared body. An unknown preparation outcome must stay unknown across restart and block edits. Compare complete traces twice and interleave independent inputs. Stop on an unexpected transition, shared state, nondeterminism or a failed isolation check.
