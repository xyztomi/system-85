# Troubleshooting

[Home](../README.md) · [First-time installation](installation-first-time.md) · [Card setup and updates](using-nova.md) · [Features](features.md) · [Webcam](webcam.md) · **Troubleshooting**

SYSTEM 85 is a development preview. Camera startup and firmware steps below apply to upstream NOVA.
For SYSTEM 85 Installer or Webcam on a Mac, see [launcher help](#macos-says-the-app-cannot-be-opened).

**Lost contact during preparation?** In the [SYSTEM 85 demo tests](off-camera-results.md#what-happens-if-the-installer-loses-contact), the installer suggested restarting before it had verified the update. That advice does not establish that a retry is safe. The startup checks below concern the card-loaded menu after preparation.

<a id="nova-does-not-appear-when-i-switch-on"></a>

## The menu does not appear at startup

- Is `GX80LDR.BIN` at the **top level** of the card, next to `DCIM` – not inside a folder like `NOVA-1.0.0\`?
- Is the name exactly `GX80LDR.BIN`? Some computers hide extensions, so it may really be `GX80LDR.BIN.bin`.
- Were you holding **DISP.** while switching on? That skips NOVA for one start.
- Is *Interface > Start-up indicator* set to *Off*? Then NOVA starts silently – hold MENU/SET to check.
- Run `python nova_card.py status <card>`: it reports missing or damaged files. Reinstall if it does.
- NOVA only works on a camera that was **prepared once** – see the [first-time installation](installation-first-time.md).
- NOVA must match your camera's **firmware version** (MENU > Setup > Version Disp.). A NOVA built for another version
  stays switched off on purpose.

<a id="nova-was-skipped-after-a-failed-start"></a>

## The menu was skipped after a failed start

If a start with NOVA does not finish – the camera froze, or the battery was pulled – the **next** start skips NOVA,
so the camera starts normally. This is a safety feature.

- Switch off and on again: NOVA tries again (and says so in the chip).
- If it keeps happening, reinstall with `nova_card.py install`, then reset the settings (delete `NOVA.CFG`).
- Please report it, with the NOVA version (`nova_card.py status`) and what you did just before.

<a id="nova-is-in-english-although-i-chose-another-language"></a>

## The menu is in English although I chose another language

- `NOVALANG.BIN` must be on the card (top level).
- *Interface > Language* = *Auto* follows the camera. If the camera's language is not translated yet, NOVA shows
  English. Pick a language by hand.

## A video mode will not switch on

The menu displays a short explanation. Common causes include the following.

- **Open gate** needs *Rec Quality* = 4K 24p and *Aspect Ratio* = 4:3, and does not work with 4K Photo.
- **4K 24p** needs *Rec Quality* = 4K 24p first; the full-width variants need *Aspect Ratio* 16:9.
- Open gate, 4K 24p and hidden quality cannot be combined.
- Nothing can be switched while recording, or without MP4.
- **Synchro Scan** works in Creative Video mode (S or M).

## Recording stops, or the high-bitrate modes fail

The card is probably too slow. Use a **V60 or faster** card from a reputable brand, formatted **in the camera**, not
almost full, and not a counterfeit (fake cards report more speed and space than they have).

## My own LUT is not listed

- The folder must be called `LUTS`, at the top level of the card.
- File names must be short: up to 8 characters plus `.CUB` (the camera cannot list long names).
- The file must be a standard 3D `.cube` LUT (2 to 65 points per side).

## `nova_card.py` says the folder "does not look like a camera SD card"

Point it at the card's top folder (`E:\`, `/Volumes/LUMIX`, …). On a brand-new card take one photo first so the
`DCIM` folder exists, or add `--force` if you are sure.

## I want my camera back exactly as before

To switch NOVA off for now, take the card out or delete `GX80LDR.BIN`. To put Panasonic's firmware back for good, open
the installer and choose **Remove NOVA**: see [Removing NOVA](installation-first-time.md#removing-nova).

<a id="the-installer-or-nova-webcam-cannot-find-my-camera"></a>

## The installer or webcam app cannot find my camera

These steps apply to initial connection and read-only checks before any firmware update. If an update may be running or its outcome is unclear, [leave the camera undisturbed](installation-first-time.md#if-the-update-result-is-unknown). See [why the restart message can be misleading](off-camera-results.md#what-happens-if-the-installer-loses-contact).

- On a stock (non-region-unlocked) camera, Panasonic hides the `04da:2370` USB interface on normal starts. You must
  either:
  - start the camera in **temporary service mode**: switch it **off**, turn the mode dial to **P**, hold **PLAYBACK +
    AF/AE LOCK + RIGHT arrow**, and switch it **on** while holding them; **or**
  - do the one-time **[region unlock](region-unlock.md)** *(strongly recommended)* so `04da:2370` is always available
    on normal starts – this avoids repeating the button combo during installation, troubleshooting, and **NOVA Webcam**
    sessions.
- Plug the USB cable **straight into the computer** (not a hub) with the mode dial on **P** (or any shooting mode for
  NOVA Webcam).
- **Windows:** the camera needs the **WinUSB** driver once: install [Zadig](https://zadig.akeo.ie/), pick the device
  **04DA 2370** (*Options > List All Devices*) and install **WinUSB** for it.
- **Linux:** press **Allow** when the installer asks for USB access (it installs one small udev rule). If you pressed
  *Not now*, start the installer again.
- **macOS:** no additional driver is needed for the initial connection.
- If **"The camera stopped answering"** appears during the initial read-only check, reconnect the USB cable and press *Try again*. This applies only before any update has started.

## The installer cannot find my SD card

- The card must be in the **computer** (card reader), not in the camera, at the steps that say so.
- It must have been **formatted in the camera** with one photo taken (the installer needs the `DCIM` folder).
- The installer lists only cards: volumes with a `DCIM` folder that are not ordinary disks (NTFS, ext4 and similar are
  never offered). Press **Refresh the list** after inserting the card.
- **Linux:** if your desktop does not mount cards by itself, the installer mounts it for you. If it still does not
  show, mount the card by hand once and press *Refresh the list*.

## The installer says it needs Panasonic's firmware file

It builds the update files from Panasonic's own firmware, which is not included. Download the file for
your version from [Panasonic's support page](http://panasonic.jp/support/global/cs/dsc/) (`GX80_V12.bin` for 1.2,
`GX80_V13.bin` for 1.3; the 1.3 download is a `.zip` that works as it is), save it in **Downloads** and press
*Choose the file…* (or drop it on the window). The installer checks that it is exactly Panasonic's file; a different
or damaged file is refused.

## The installer stopped at "SD loader test"

After the second update the installer checks that the camera runs a test file from the SD card. If that check fails,
the firmware is installed, but the card did not have the file in a state the camera could read (this was seen once,
when a card was taken out of the computer without being ejected). The installer now repairs it by itself: it writes
the file again, checks the card after unmounting and mounting it, ejects it and asks for one more restart. If you see
this and it does not repair, keep the full log private. Share only the relevant excerpt after removing personal details.

## I closed the installer in the middle

If you closed the installer during the initial read-only check, reopening it repeats that check. If you already confirmed an update and cannot verify its outcome, [treat the result as unknown](installation-first-time.md#if-the-update-result-is-unknown). The [disconnect experiment](off-camera-results.md#what-happens-if-the-installer-loses-contact) showed why saved progress and a restart suggestion cannot establish what happened to the firmware.

## macOS says the app cannot be opened

SYSTEM 85 Installer and SYSTEM 85 Webcam retain their original app filenames. Keep **`Fix-macOS.command`** beside the extracted app and double-click
the command once. A quarantine warning means removal could not be confirmed. The launcher still tries
to sign and verify the app locally. If either step fails, stop and save the error message and exit code.

Look for `Signed and verified NOVA Installer.app.` or `Signed and verified NOVA Webcam.app.` before opening
the app. If prompted, press Enter to close the launcher. See the [Installer](installation-first-time.md#macos)
or [Webcam](webcam.md#macos) guide. Upstream NOVA downloads may use different messages or omit verification.

## My photos have a strong green, blue or orange cast

Check the camera's **white balance**. A preset such as *Incandescent* left on from an earlier shot makes everything
under daylight or office lights look blue-green, and film looks cannot hide it. Set it to *Auto* and shoot again.

## Still stuck?

Report simulator or SYSTEM 85 package problems on [SYSTEM 85 Issues](https://github.com/xyztomi/system-85/issues).
Include your operating system, build revision and the steps to reproduce the problem.

For an upstream NOVA release, use [NOVA Issues](https://github.com/frxncyyy/nova/issues).
Include your camera model, firmware version, NOVA version and what you see.
