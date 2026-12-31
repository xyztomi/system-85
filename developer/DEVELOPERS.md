# SYSTEM 85 for developers

SYSTEM 85 builds on [NOVA](https://github.com/frxncyyy/nova). Start with the [simulator](#4-the-pc-simulator) for a camera-free preview. The original filenames, settings keys, binary identifiers and loader API remain compatible.

> The menu runs code inside someone's camera. Keep the project's rules: **never write flash or EEPROM, check the original
> bytes before every patch, refuse rather than guess**, and keep the user able to use the stock interface without the card.
> [Removing the card leaves firmware changes in place](../docs/safety.md).

---

## Contents

**Installer:** see [INSTALLER.md](INSTALLER.md) (architecture, protocol, safety rules, build, tests).

1. [Repository map](#1-repository-map)
2. [Requirements](#2-requirements)
3. [Building SYSTEM 85](#3-building-system-85)
4. [The PC simulator](#4-the-pc-simulator)
5. [Architecture](#5-architecture)
6. [Tests](#6-tests)
7. [Card data files](#7-card-data-files)
8. [Adding or improving a language](#8-adding-or-improving-a-language)
9. [Making a release](#9-making-a-release)
10. [Firmware versions and the v1.3 address map](#10-firmware-versions-and-the-v13-address-map)
11. [Publishing the website](#11-publishing-the-website)
12. [Licences of bundled data](#12-licences-of-bundled-data)
13. [What is not in this repository](#13-what-is-not-in-this-repository)

---

## 1. Repository map

```
developer/
  build.sh            builds SYSTEM 85 (release + test flavour; FW=13 for firmware v1.3; CARD=1 for the dual-firmware card)
  nova.ld             linker script: NOVA.BIN at 0x80c000 (PC-loaded development build)
  nova_payload.ld     linker script: GX80LDR_nova.BIN at 0x800000 (the SD-boot payload users get)
  fwdisp.ld           linker script of the tiny card dispatcher (src/fwdisp.c)
  sdk/gx80.h          firmware entry points and kernel API used by the menu (v1.2 addresses)
  src/                camera sources (C + one assembly file); some files are generated, see below
  gen/                generators for fonts/icons, looks, films, LUT pack, strings, languages, S9 data
  lang/               translations (one text file per language) -> NOVALANG.BIN
  host/               PC simulator (sim.c + mocks) and screenshot scripts
  test/               emulator and host tests
  tools/              cube2gx3.py (.cube -> 9x9x9 table), mklook.py (card looks), port13/ (v1.3 port tools)
  emu.py              the big Unicorn scenario test: the built camera binary against the real firmware
  TESTPLAN.md         hardware test plan (safest steps first)
  docs/DESIGN.md      design notes of the classic menu (M-Film style)
  docs/ENGINEERING-NOTES.md   my build-by-build engineering notebook (memory maps, hook sites, decisions)
installer/            installer engine (Python, standard library only), project files, tests: see INSTALLER.md
app/                  native installer app (C# / Avalonia 11, .NET 8; Windows, macOS, Linux)
tools/release/        make_release.py, build_installers.py, nova_card.py, test_dist.py, RELEASING.md, CHANGELOG.md
tools/webcam/         gx80cam.py: PC side of the USB webcam
docs/                 user guide and images
site/                 handbook sources, theme and WebP screenshots
```

Everything in `developer/` is run **from `developer/`**.

## 2. Requirements

| For | You need |
|---|---|
| building SYSTEM 85 | `clang`, `ld.lld`, `llvm-objcopy`, `llvm-nm` (LLVM 15 or newer; target `armv7a-none-eabi`), `sh` |
| the PC simulator | a C compiler (`cc`), Python 3 with **Pillow** for the screenshot scripts |
| generators | Python 3 with **Pillow** and **numpy**; [Noto fonts](#language-pack-fonts) for language packs and assets, plus Material Symbols for `gen/mkassets.py` |
| emulator tests | Python 3 with **unicorn** (2.x), **capstone**, **numpy**, **Pillow**, and a [firmware workspace](#61-the-firmware-workspace-bring-your-own) |
| installer engine / release tools | Python 3.8+, standard library only (the packages bundle their own Python 3.12 and libusb) |
| building the installer packages | Python 3.12+, the **.NET 8 SDK**, internet (NuGet, python-build-standalone, libusb wheels): `tools/release/build_installers.py`, all four targets from Linux |

On Arch Linux: `pacman -S clang lld llvm python-pillow python-numpy`, then `pip install unicorn capstone` in a venv.

<a id="3-building-nova"></a>

## 3. Building SYSTEM 85

```sh
cd developer
./build.sh
```

Output (`developer/out/`, ignored by git):

| File | What |
|---|---|
| `GX80LDR_nova.BIN` | **the SD-boot payload** – users copy it to the card as `GX80LDR.BIN` |
| `NOVA.BIN` | development build, loaded from a PC through the SD monitor (linked at 0x80c000) |
| `nova.sym`, `nova_payload.sym` | symbol tables |
| `test/…` | the same with `-DNOVA_TEST`: emulator entry points kept, screenshot tool in the menu |

The build prints the image end (`_end`); it **must stay below `0x910000`**. Options:

| Variable | Effect |
|---|---|
| `FLAVOUR=release` / `FLAVOUR=test` | build only one flavour |
| `FW=13` | build for firmware **v1.3** into `out/v13/` (see [section 10](#10-firmware-versions-and-the-v13-address-map)) |
| `CARD=1` | also build the dual-firmware card: `out/card/GX80LDR.BIN` (dispatcher) + `NOVA12.BIN` + `NOVA13.BIN` |
| `KEEP=1` | keep the `.elf` files |
| `S9=0` | build without the S9-style menu (comparison only) |
| `SDK=…` | another SDK header directory (default `sdk`) |

The build compiles only `src/`; the generated sources (`assets.c`, `looks.c`, `filmdb.c`, `lutgroups.h`,
`vlogluts.h`, `s9names.inc`, `natmenu_table.inc`, …) are committed, so you do not need the generators' inputs to
build.

## 4. The PC simulator

`host/sim.c` runs the SYSTEM 85 menu code (menu, pages, features, S9 menu, renderer, films, LUT maths, i18n) on the PC
with the camera side stubbed (`host/nm_mock.c` stands in for the camera's native menu). It writes PPM screenshots.

From the repository root, run `make simulator`. The root Makefile owns the source list shared with the four screenshot tools. Use `make screenshot` for the standard previews or run a custom script from `developer/` after creating the output directory.

Run: `host/sim <outdir> "<script>"`. The script is a list of tokens, for example
`host/sim out/sim "T1 M1 !video"` (Video page, touch mode, save `video.ppm`). The most useful tokens
(full list at the top of `host/sim.c`):

| Token | Meaning |
|---|---|
| `U D L R S B` | up, down, left, right, SET, back |
| `H` / `O` | half-press (close) / short MENU press |
| `P` | DISP. (peek) |
| `T<n>` | jump to tab *n* of the classic menu (1 Video, 2 Exposure, 4 Overlays, 5 Interface, 6 Tools) |
| `?` / `?visible` / `?s9` | Classic row or destination, centred shelf film or S9 row. All print immediately. See [film state transitions](#film-state-transitions). |
| `b<n>` / `Q` | run *n* frames / until nothing moves |
| `!name` / `@name` | save a screenshot after 12 frames / now |
| `M1` / `M0` | touch / key input mode |
| `t<x>,<y>`, `d<x0>,<y0>,<x1>,<y1>[,<ms>]`, `h<x>,<y>,<ms>` | tap, drag, press and hold |
| `E1` / `E0` | S9-style menu option on / off |
| `Z<tab>,<sub>,<row>,<focus>` | jump inside the S9 menu |
| `Y<key>` | add an item to My Menu |
| `Zl<n>` | menu language (2 Italian, 3 German, 4 French, 5 Spanish, …) |
| `Zi`, `Zp<n>`, `Zr` | start-up indicator stages |
| `#1` | draw the touch targets on screenshots |

### Simulator interaction tests

Run `make check-ui` from the Git root before review. Add a `host/test_*.py` file with an `InteractionCase` subclass. Set `entry` to the keys that open the screen. Each `play(script)` starts a fresh process with the same temporary card and returns labels printed by `?`. See [test_favourites.py](host/test_favourites.py) for double taps, drags in both directions, hint presses, empty lists and preview comparisons. Use `assert_same_region` for stable screen areas and `assert_double_tap` or `assert_drag_cancelled` to check the resulting selection.

Run `make test-films` from the Git root to build the simulator and run just film favourites and RECENT.
Failures return a nonzero status and save frames under `developer/out/interaction-failures/normal-films/`.
For shelf tests, inherit `FilmShelfCase` and use `self.play(f"{self.to_fav} ?")` when starting on Colour.
The shortcuts `to_recent`, `to_card` and `to_lumix` also send real keys from Colour.
Keep explicit inputs when testing navigation or starting on another shelf after a restart.

For mixed input, use `held_touch((654, 336), "b6")` inside a script to hold the star for six extra frames. Use `assert_interrupted_touch(setup, point, key, inspect, expected, move_to=...)` to press a physical key before releasing a touch. Omit `move_to` for a stationary press. See the [shelf tests](host/test_film_favourites.py) for a held hint, a drag interrupted by Fn1 and rapid taps after removal.

The runner saves named frames and each launch’s last frame for failed cases under `out/interaction-failures/`. Normal and sanitized runs replace only their own evidence. A crash can leave only the frames captured before it. Failed macOS jobs upload the available PPMs as `failed-interactions`. Temporary card files stay local.

### Film state transitions

Trace the classic shelf in [menu.c](src/menu.c). From `developer/`, run
`host/sim out "S Q d650,180,60,180,100 @moving ?visible ? Q ?visible ?"`.
During the swipe the centred film is Portra 400 and the destination is Portra 400VC.
After settling, both report Portra 400VC. The host query `?visible` uses the renderer’s
nearest slot. It returns the empty message on empty FAV or RECENT and `-` outside the shelf, during
loading or in live preview. Use a frame for actual text visibility during fades.

| Action | Current effect |
|---|---|
| Browse with arrows, swipes or detail navigation | `sh_target` selects the destination. `visible_slot()` follows the carousel. Browsing leaves the applied film and history alone. |
| Fn1 or star | `stop_on_visible_film()` stops the carousel on the centred film. `toggle_film_star()` changes favourites independently of film application. |
| SET or centre tap on the shelf, or Load in detail | `shelf_load()` or `key_detail()` calls `load_film()`. It updates `cfg.look`, calls `feat_apply_look()` and moves positive film IDs to the front of the eight-entry history. Unload and Camera style use zero. |
| DISP or Try live, then step | `peek_film_step()` calls `preview_film()`. Exiting with DISP, Fn2 or SET leaves the previewed look in place. History stays unchanged. |
| Reopen the shelf | `shelf_enter()` prefers RECENT when it contains the applied film. |

From `developer/`, run `host/sim out "S U !empty D S b60 R S b60 U !loaded R S b60 !reordered"`.
Elite Color 200 leads the populated shelf. Reloading Ektar 100 moves it to the front.
See [restart and preview tests](host/test_recent_films.py).

The v2 file stores up to eight optional `recent=x` lines (200 bytes) in display order and a
`lookid=x` line (25 bytes) for the active film, using the same identities as film stars.
Missing records stay in history until displaced. A missing active film falls back to Camera style.
Older files start with empty history and use the existing numeric look index.
Keep `test_full_settings_round_trip` in [the shelf suite](host/test_film_favourites.py)
covering all eight entries, both sets of 48 stars and all 32 LUT bases.

### Film favourites

From `developer/`, try `host/sim out "S !plain K80000 U U !starred t654,336 !empty"`. Fn1 is `K80000`.
The simulator prints the selected film or empty message with `?`. The [shelf tests](host/test_film_favourites.py)
exercise button and touch input, settings restarts, a full shelf and temporary LOOK01.GXL through LOOK12.GXL files.
Run `make docs-shots SHOTS=shelf` from the Git root to refresh the English and German examples.

Film stars use up to 48 optional `filmstar=x` lines (1,296 bytes) in v2 settings. Together with LUT stars
they reserve 2,544 bytes of the 6,144-byte scratch buffer. Built-in films use the unique look name.
A card film uses the entire 64-byte GXL record, so identical copies share a star. Missing records stay
saved. Keep Camera style (index zero) out of look record lookups. FAV follows the normal shelf sort order.

For shelf labels run `python3 gen/mkfilms.py --cached-ratings` from `developer/`. Review the diff
and run `make check-films` from the Git root to compare a second generation without editing files. This rebuilds the catalogue,
tabs and shading from `src/looks.c`, the shelf definitions and `gen/film_ratings.csv`. The initial
punch, colour and warmth values come from the checked-in film database. After changes to tone curves,
pack data or looks, run the full `python3 gen/mkfilms.py` with the v1.2 firmware input for mklooks
and matching `out/NOVALUTS.BIN` to recompute the ratings and commit the updated CSV and generated sources.

### Live LUT favourites

From the repository root, `make visual` runs `developer/host/interactions.py` and compares fifteen rendered frames. To preview a favourite from `developer/`, run `host/sim out "R S R K100 B S D S ? !starred"`. `K100` presses PLAY and `?` prints the selected row label.

The tests use `SIM_CARD=1` in a temporary working directory. This enables GX3 reads and real autosaves to `out/NOVA.NEW` and `out/NOVA.CFG` on menu close. Leave it unset for ordinary screenshots. The host directory stub lists uppercase short `.CUB` names in `out/LUTS/`.

Stars use optional `lutstar=x` lines with two eight-digit hex words in the existing v2 settings. The maximum is 48 lines (1,248 bytes). Pack and GX3 identities include record bytes, built-in V-Log identities use table bytes and CUB identities pair the short filename fingerprint with a content checksum. Only matching filenames need a full read at restart or card rescan. First starring a new cube also reads the file. Identical records share a star. The displayed count includes only visible rows. See [film state transitions](#film-state-transitions) for the space used by film history.

### Documentation screenshots

Use `make docs-shots SHOTS=all` for every pair, including About. This needs the language fonts and the film preview pack described below.
From the Git root, `make docs-shots SHOTS=lut` updates both Live LUT screenshots in `docs/images/screens/` and `site/assets/screens/`. The filter matches shot names by substring. Use `SHOTS=startup` for the startup sequence. The command uses uv to provide Python 3.13 and Pillow 13.0.0. Check the diff before committing. For film detail provide `developer/out/NOVALUTS.BIN`. The command builds the requested Italian and German translations in its own output directory and checks that the simulator loaded the requested language and film preview.

Screenshot scripts:

| Script | Writes |
|---|---|
| `python3 host/readme_shots.py` | every screenshot of the README, user guide and website (`../docs/images/screens/`) |
| `python3 host/langshots.py it de` | contact sheets per language (`out/s4/shots/`) |
| `python3 host/bootshots.py` | the start-up indicator sequence |
| `python3 host/s9shots.py [filter]` | ~120 S9-menu scenarios (`out/b3_shots/`; comparisons need S9 reference images that are not included) |

Film and LUT previews need `out/NOVALUTS.BIN`, other languages need `out/NOVALANG.BIN` (see
[section 7](#7-card-data-files)). `sim` also reads `../decrypted_v12/program.plaintext.bin` if present (a few
values of camera settings); without it those show defaults.

## 5. Architecture

### 5.1 Start-up: loader → payload → task

```
camera power-on
  └─ camera firmware (prepared once: accepts project-signed firmware + SD loader v6)
       └─ at every card mount: loads a:\GX80LDR.BIN to 0x800000, checks the 'GXLD' header, jumps to +8
            └─ nova_entry()                       src/fw.c   (loader context: tiny and fast)
                 · firmware check (src/fwid.h)    wrong firmware -> stay inert (stage NB_WRONGFW)
                 · safe start: DISP. held?        -> skip the menu
                 · crash-loop breaker (a:\NOVA.RUN = starting / ready / skipped)
                 · clear BSS, copy .data, create the menu task (priority 150, 32 KiB stack)
            └─ nova_task()
                 · waits for the camera: UI app 1, live-view memory mode 0x18, postboot1 present, stable 0.6 s
                 · loads NOVA.CFG, installs the key hook (original bytes checked), applies features
                 · start-up indicator, then the main loop: menu, timers, HUD, autosave, webcam
```

With `CARD=1` the card's `GX80LDR.BIN` is a 568-byte **dispatcher** (`src/fwdisp.c`): it reads four program words to
tell v1.2 from v1.3 and loads `NOVA12.BIN` or `NOVA13.BIN`.

Everything the running menu changes is in RAM. Code patches stay inside one cache line, check their original bytes first
(refuse otherwise) and invalidate the instruction caches of all four cores. Hooks are installed only when a feature
needs them; the table of hook sites is in [docs/ENGINEERING-NOTES.md](docs/ENGINEERING-NOTES.md) ("How it runs on the
camera").

### 5.2 Modules

| Area | Files |
|---|---|
| platform layer, hooks, task, entry | `fw.c`, `tramp.S`, `plat.h`, `fwid.h`, `boot.h` |
| display ownership (who presents frames while the classic menu is open) | `disp.c` |
| HUD compositor (status chip, frame guides, recording frame) | `hud.c`, `ovl.c` |
| renderer and design system | `gfx.c`, `ui.c`, `assets.c` (generated fonts/icons) |
| the classic menu | `menu.c` (engine), `pages.c` (content), `can.c` (film canisters), `filmdb.c` (shelf data) |
| S9-style menu and native settings bridge | `s9menu.c`, `natmenu.c`, `natmenu_table.inc`, `s9place.inc`, `s9names.inc` |
| features | `feat.c` (looks, Live LUT, video options, autosave), `expo.c` (4K 24p, Synchro Scan, EC in M), `opengate.c`, `usbcam.c` |
| colour | `looks.c`, `pstyle.c` (photo-style rows), `lut3d.c` (register encoders), `lutc.c` (LUT maths), `cube.c` (.cube), `vlogluts.h`, `lmonod.inc`, `monograin.c` |
| grain | `grain.c` (camera's Rough stage), `g9grain.c` (fine film grain) |
| exposure and handling tools | `g9_ae.c`, `g9_night.c`, `g9_afscope.c`, `g9_fnx.c`, `g9_camset.c`, `g9_folder.c`, `g9_rating.c`, `g9menu.c` |
| camera-menu theme | `theme2.c`, `theme2_layout.inc` |
| translations | `i18n.c` |

### 5.3 Display ownership and the HUD

SYSTEM 85 draws its menu with the CPU into the camera's on-screen-display buffers, band by band (138 KiB band buffer).
While the menu is open SYSTEM 85 **owns the screen**: the firmware's buffer-swap funnel is frozen and its visibility
applier is forced, so no half-drawn or firmware frame can appear; closing hands the screen back on one complete
firmware frame (`disp.c`). Every render is gated against the firmware's present path.

With the menu closed, overlays (status chip, frame guides, darkening tiles, safe area, red recording frame,
start-up indicator) are **HUD elements** composited by a hook in the firmware's own present path, only into areas
where the firmware shows nothing (`hud.c`, `ovl.c`). The menu never overwrites firmware pixels.

### 5.4 Native menu bridge (S9-style menu)

The S9 menu (`s9menu.c`) shows all 145 native camera settings (158 placements). 84 are set directly in the S9 pop-up
through the firmware's level-2 commit, run in the UI task (`natmenu.c`); 61 are handed over to the firmware's own
screens and come back to the same row. Only invariant bytes of the firmware's page tables are compared before a
commit; failures carry a code (E10–E24) logged in `nm_diag`. The menu-exit re-apply path runs on close after changes.
My Menu persists in `NOVA.CFG` (`s9.*` lines). The saved key depends on the original label.
When renaming a row, map its new label to the original in [s9keys.inc](src/s9keys.inc) and update
[s9place.inc](src/s9place.inc) if it also appears in a camera tab. The [restart test](host/test_identity.py)
loads existing shortcut IDs and verifies their labels before and after saving.

### 5.5 Film and LUT pipeline

For group label changes only, run `python3 gen/mkluts.py --groups-only` from `developer/` with NumPy installed. This regenerates `src/lutgroups.h` without rebuilding or reordering the LUT records.

The camera has **one hardware 3D LUT** (9×9×9, YCbCr) in its colour stage. SYSTEM 85 edits the register image in the
image-engine hook before every hardware push (mode 7, flags 0x07 absolute). At load time it composes:

```
T = LiveLUT( film(x) )            film = the look; a Live LUT with base "camera style" goes on top
T = LiveLUT( lift(x) )            Live LUT with base "V-Log L": V-Log L record on every style row + lift
```

Strength / opacity blend towards the identity first. Composition, blending, luma curves and pixel apply are
integer routines in `lutc.c`, tested against a float reference (`test/lut/compose_check.py`). Films come from
`NOVALUTS.BIN` (326 tables), read with one seek; `.cube` files from `a:\LUTS\` are converted on the camera
(`cube.c`, 2..65 nodes, trilinear).

**Film WB (`wb_scale3` in `lut3d.c`, `film_wb_of` in `feat.c`):** before applying the 3D LUT, the menu optionally scales
the camera's linear RGB white-balance gains in the register image (`+0x10`, `+0x2e`, `+0x44`, hardware Bayer channel
order `B, Gb, Gr, R`) from the untouched builder copy at `+0x4c..+0x52` (idempotent across cached re-pushes such as
half-shutter AF). Each characteristic stock has a warm/cool + tint offset (`Film WB`, on by default) plus manual
`WB warmth` (`-12..+12`) and `WB tint` (`-12..+12`) controls saved in `NOVA.CFG`.

### 5.6 Video: open gate, 4K 24p, bitrate

- **Open gate** (`opengate.c`): all-or-nothing set of original-byte-checked patches: camera id / engine key 0x94,
  AAC, aspect, window, the 24p full-height sensor set (sensor mode 1, timing row 21) and the case-5 sensor window;
  capture request = `og_win_w × og_win_h` (default **4128×3096**, the largest clean window: 307 Mpx/s, crop 1.11;
  larger windows showed a bottom band from pipeline throughput). Needs Rec Quality 4K 24p + Aspect 4:3, refused while
  recording, without MP4 or with 4K Photo.
- **4K 24p** (`expo.c`): 24.00p crop, 23.98p / 24.00p full width; the quality change is queued to the UI task;
  includes the in-camera playback fix for 24.00p files.
- **4K bitrate** (`feat.c br_apply`): raises entry words w5 / w15 and the cap word **w17** (the firmware caps the
  target at `w17 × 48 Mbps`; leaving w17 = 2 halved every rate-control value, which explained an earlier 54 Mbps
  result), and scales the per-mode rate records. Only applied when the entry holds the expected stock values; "Camera"
  restores them byte for byte.

### 5.7 Translations (i18n)

Every text primitive translates through `tr()` (`i18n.c`). A string's id is the **FNV-1a hash of its English text**,
so there are no id constants and a changed English text falls back to English instead of a stale translation.
`NOVALANG.BIN` holds one block per language; only the current one is read, into free RAM above The program image.
Latin-1, Latin Extended-A and Romanian are drawn by the built-in fonts (accents composed); Cyrillic / Greek glyphs
come with the language block (Russian: 74 KB, fits the SD-boot payload, not the PC-loaded `NOVA.BIN`).

### 5.8 Settings and autosave

`NOVA.CFG` is human-readable `key=value`, first line `# NOVA settings v2 …`, last line `end`. NOVA's task writes it
2 s after the last change has settled – only with the menus closed, not while recording, not within 4 s of a shutter
press, on the shooting screen, never in a skipped or safe start. It writes `NOVA.NEW`, reads it back, then `NOVA.CFG`,
then removes `NOVA.NEW`. Unknown keys are ignored, out-of-range values fall back to defaults, a damaged file means
defaults. Video modes are re-applied through the same precondition checks as a manual switch-on.

### 5.9 Memory

The program image and BSS live between 0x80c000 (payload: 0x800000) and **0x910000**; a NOLOAD `FAR` region
0x7dd300..0x800000 (free tail of the firmware image) holds the theme pool and LUT work tables. The 4 extra film-label
slots are leased from a firmware memory pool only while the menu is open; the webcam ring lives in the R1 arena.
Details and history: [docs/ENGINEERING-NOTES.md](docs/ENGINEERING-NOTES.md).

## 6. Tests

### 6.1 The firmware workspace (bring your own)

The emulator tests run SYSTEM 85 against the **real camera firmware and RAM dumps**. These are Panasonic's code and a
specific camera's memory, so **they are not in this repository**. Provide your own decrypted firmware images and RAM
dumps arranged like this:

```
<workspace>/
  decrypted_v12/          program, postboot1, postboot2, osdover (.plaintext.bin) of firmware 1.2
  decrypted_v12loader/    program.plaintext.bin with the SD loader
  decrypted_v13/          the same for firmware 1.3 (port13 tools only)
  dumps/                  live_data_1d00000.bin, live_heap_2100000.bin, live_3a00000.bin, gx80_mem_22m.bin,
                          shots/… (a few MP4 headers for test/video)
  tmp/dayVLOG/out/        VLOGL_LIFT.GX3, VLOGL_VGO.GX3, records.json   (V-Log tables measured on the camera)
  tmp/eveMENU/            natmenu_index.json, menu_model.json, strings_en_it.json, avail.json   (native menu model)
  .venv/                  optional: Python with unicorn, capstone, numpy, Pillow
```

Then either **set `GX80_ROOT=<workspace>`**, or put (or symlink) these folders **into the repository root** – they
are git-ignored there. `emu.py` and the tests look in `GX80_ROOT` first, then walk up from `developer/`.

### 6.2 Test list

For [ARM spring verification](../docs/verification.md#arm-spring-experiment-for-36), run `make setup-spring` once on macOS and `make test-arm-spring` offline from the Git root. This test needs no firmware workspace.

Run `make test-spring` from the Git root with a host C compiler. The check calls
`spring_step` from `src/ui.c` at the list and highlight settings. It allows 60 px of
overshoot on jumps of 300, 2,049, 28,000 and 32,000 px in either direction and
reverses a 28,000 px jump after 64 ms. Each run must stop exactly at the latest
target within three seconds. Single rows and picker sheets also have a per-frame
travel limit of one quarter of the move. This checks simulated time, not camera frame rates.

Run `make test-display` from the Git root to check menu close and reopen without firmware.
The host drives the LCD swap hooks and timeout poll in five orders. A present can finish between
the timeout decision and the state write, during the wait or after its 300 one-tick sleeps.
The first case leaves the task with an empty buffer and checks that it skips clearing and counting it. If no present arrives, the task clears its frame after 1.5 s.
A suppressed swap has no completion callback, so a later poll finishes the timeout once the GUI exits.
This assumes the GUI eventually exits and polling continues. The host substitutes the clock, memory,
cache and display hardware. Actual tick duration, GPU completion, memory ordering and visibility at
vsync still need hardware verification.

| Command (from `developer/`) | What | Needs | Time |
|---|---|---|---|
| `make -C .. test-arm-failure` | verify that a controlled 1.2 error leaves only the complete 1.3 object set in a disposable tree | Clang with ARM support | seconds |
| `make -C .. check-arm` | compile both firmware configurations independently under `out/arm/12` and `out/arm/13` without linking or generating relocated sources | Clang with ARM support | seconds |
| `make -C .. test-sanitize` | run display and spring cases and compare simulator frames under ASan and UBSan, writing to `out/screens-sanitized` | host sanitizer runtimes | seconds |
| `python3 test/lut/compose_check.py` | LUT maths of `lutc.c` against a float reference | numpy, `out/NOVALUTS.BIN` | seconds |
| `python3 test/lut/vlog_check.py` | V-Log base composition of `cube.c` | numpy | seconds |
| `cd ../tools/release && python3 -m unittest` | release archive and card helper | – | seconds |
| `make -C .. test-lifecycle` | isolated GX85 profile checks, power cycles and synthetic storage | macOS sandbox and Python | seconds |
| `make -C .. check-offline` | isolated [virtual camera lifecycle](../docs/agents/virtual-camera.md), guided flow and demo protocol tests | macOS sandbox and Python | seconds |
| `sh test/hud/build.sh && python3 test/hud/emu_hud.py` | the HUD compositor alone | workspace | minutes |
| `python3 test/boot/emu_boot.py [--bin]` | SD-boot start-up, crash-loop breaker, safe start, autosave, indicator, languages | workspace | minutes |
| `python3 test/natm/test_natcommit.py`, `test_s9handover.py` | native settings commit / hand-over | workspace | minutes |
| `python3 test/video/emu_video.py` | open gate, 4K 24p, bitrate | workspace | minutes |
| `sh test/disp/build.sh && python3 test/disp/emu_disp.py new 300 160 11` | display-ownership race test (`old` needs the pre-fix sources) | workspace | long |
| `python3 test/fw/emu_fwcheck.py` | firmware check of every build/firmware combination + dispatcher (after `CARD=1 ./build.sh`) | workspace with v1.3 | minutes |
| `python3 emu.py [outdir]` (`--payload`, `--s9`, `--g9p`, …) | the full scenario test of the whole binary | workspace | ~1 hour, CPU-heavy |
| `python3 test/film/verify.py`, `test/grain/test_g9g.py` | film accuracy (ΔE) and grain equivalence against its reference | Film-Luts clone, test photos, G9 reference code | long |

Results of the last full run (21 November 2026, slim build s4): `emu.py` 189/189, `emu.py --payload` 189/189,
`emu_boot.py` 39/39, `emu_video.py` 47/47, `emu_hud.py` 42/42, `test_natcommit.py` 19/19, `test_s9handover.py` 7/7,
`emu_disp.py` 0/300 violations.

Before any change goes to a camera, follow [TESTPLAN.md](TESTPLAN.md) (safest steps first).

## 7. Card data files

| File | Made by | Notes |
|---|---|---|
| `GX80LDR.BIN` | `./build.sh` (`out/GX80LDR_nova.BIN`) | or the dispatcher from `CARD=1` |
| `NOVALANG.BIN` | `python3 gen/mklang.py` | from `lang/*.txt`; self-contained |
| `NOVALUTS.BIN` | `python3 gen/mkluts.py` | needs a clone of [Film-Luts](https://github.com/YahiaAngelo/Film-Luts), the Panasonic V-Log→V709 LUT and (optionally) test photos for the fit weighting, paths at the top of the script (ready-made file is shipped in every release archive) |
| `THEME2UI.BIN`, `THEMEDCW.BIN` | – | camera-menu theme images and typeface (ready-made files are shipped in every release archive; the generator is not in this repository) |

Other generators (all write into `src/`; their outputs are committed): `gen/mkassets.py` (fonts, icons;
`resident.json`), `gen/mklooks.py` (looks; reads the firmware image), `gen/mkfilms.py` (shelf), `gen/mkvlog.py`,
`gen/mks9data.py` (S9 names, simulator mock data; reads `tmp/eveMENU`), `gen/mks9picto.py` / `gen/s9icons.py` (S9
pictograms), `gen/mkstrings.py` (refreshes `lang/en.txt` from the sources), `gen/t3mujin.py` (evaluates the
t3mujinpack styles in `gen/films_src/`).

## 8. Adding or improving a language

Run the following steps from `developer/`.

1. Copy `lang/it.txt` to `lang/<code>.txt` (codes: `it de fr es pt nl sv da nb fi pl cs hu ro tr ru uk el`, see
   `LANGS[]` in `src/i18n.c`) and set `@code`, `@name`, `@status`.
2. Translate: each English line is followed by `= translation`. Keep the camera's own terms, keep it short.
3. `python3 gen/mklang.py` → `out/NOVALANG.BIN`. Check the translated string counts and stale entries.
   Missing translations fall back to English. See [language pack fonts](#language-pack-fonts) for the full build.
4. Look at it: `python3 host/langshots.py <code>` → contact sheets in `out/s4/shots/`.
5. If a letter is missing from the fonts: `python3 gen/mkassets.py` (Latin) – Cyrillic/Greek packs are generated
   automatically.

From the Git root run `make check-strings` for coverage without Pillow or fonts. Use
`python3 developer/gen/mkstrings.py --check --details` to list missing keys. Stale translations
are ignored and missing text stays English. A stale template or a mismatch between the keys
generated and the keys read by the language builder fails the check.

After changing UI strings in `developer/src/`, run `python3 developer/gen/mkstrings.py` from the Git root to refresh `developer/lang/en.txt`. Each comment identifies the first source file. Search that file for the English text to find its current line. Full rules:
[lang/README.txt](lang/README.txt).

### Language pack fonts

For the full pack, put `NotoSans-Medium.ttf` and `NotoSansSymbols2-Regular.ttf` in one directory.
Use the static TrueType files from [Noto Sans](https://github.com/notofonts/noto-fonts/tree/main/hinted/ttf/NotoSans)
and [Noto Sans Symbols 2](https://github.com/notofonts/noto-fonts/tree/main/hinted/ttf/NotoSansSymbols2).
From the Git root, replace the example path with that directory and run

```sh
export SYSTEM85_NOTO_DIR="/path/to/noto"
make doctor
mkdir -p developer/out
uv run --no-project --python 3.13 --with pillow==13.0.0 developer/gen/mklang.py developer/out/NOVALANG.BIN
```

The override applies to both files. Without it, [font_paths.py](gen/font_paths.py) searches common
Linux and macOS font directories. `make doctor` reports file presence only. The builder loads fonts
when a glyph needs them, so missing Noto fonts do not block coverage checks or English screenshots.
The asset generator shares this lookup and also needs the Material Symbols file specified in `gen/mkassets.py`.

## 9. Making a release

The checklist is [tools/release/RELEASING.md](../tools/release/RELEASING.md); in short:

```sh
cd developer && ./build.sh && python3 gen/mklang.py
# collect GX80LDR_nova.BIN, NOVALUTS.BIN, NOVALANG.BIN, THEME2UI.BIN, THEMEDCW.BIN in one or more build folders
cd ../tools/release
python3 make_release.py ../../developer/out <folder with the data files> \
    --version X.Y.Z --api-level 1 --build-date YYYY-MM-DDTHH:MM:SSZ --out out
python3 nova_card.py verify out/NOVA-X.Y.Z.zip
```

The archive is reproducible (fixed timestamps; same inputs → same SHA-256) and supports both the dual-firmware card
dispatcher (`CARD=1`: `GX80LDR.BIN` + `NOVA12.BIN` + `NOVA13.BIN`) and legacy single-payload builds. Then build the
installers that carry it (`python3 tools/release/build_installers.py`; see
[INSTALLER.md §13–15](INSTALLER.md#13-building-the-installers)) and the standalone **SYSTEM 85 Webcam** packages
(`python3 tools/release/build_webcam.py`, GPL-2.0 because of `pyvirtualcam`). Update
[CHANGELOG.md](../tools/release/CHANGELOG.md), tag `vX.Y.Z`, upload the archives and their checksum files.

## 10. Firmware versions and the v1.3 address map

SYSTEM 85 is built per firmware version from the same sources. Firmware v1.3 is v1.2 recompiled with about a dozen small
edits: the program is shifted in about 20 piecewise-constant steps; postboot modules and resources are unmoved; RAM
is unmoved except the program's `.data` (+4…+0x10). So the v1.3 build is a **mechanical, verified rewrite of every
firmware address**:

```sh
FW=13 ./build.sh          # -> out/v13/ ; stops on any unverified address ("0 unresolved" required)
CARD=1 ./build.sh         # -> out/card/: dispatcher + NOVA12.BIN + NOVA13.BIN
```

`FW=13` runs `tools/port13/mkv13.py`, which inventories every firmware literal (`extract_addrs.py`), relocates it
(`fwreloc.py`: shift segment, function-hash match, unchanged context, literal pairs; classes high / medium /
REFUSE – it never guesses), re-takes the original-byte checks from the v1.3 image, writes the v1.3 tree to
`out/v13/tree` and logs every change in `V13_REWRITE.tsv`. Hand-verified exceptions are in
`tools/port13/manual_v13.tsv`; the full address map is `tools/port13/addrmap_v12_v13.tsv`. Each binary refuses to
install anything on a firmware it was not built for (`src/fwid.h`).

`FW=13` needs `decrypted_v12/` and `decrypted_v13/` in the [firmware workspace](#61-the-firmware-workspace-bring-your-own)
and builds a model cache (`tools/port13/cache/`, git-ignored) on first use. The NOVA author reported static, emulator and GX80 (EG) testing on firmware 1.3, including the installer, removal and webcam. SYSTEM 85 changes remain unverified on hardware.
Details and the checklist after a source change: [tools/port13/README.md](tools/port13/README.md).

## 11. Publishing the website

The [SYSTEM 85 handbook](https://xyztomi.github.io/system-85/) uses Zensical.
Edit the [start page](../site/index.md), [simulator quickstart](../site/simulator.md)
or the original Markdown guides in [docs](../docs/). The [builder](../tools/build_handbook.py)
stages only the listed guides, adjusts GitHub links for Pages and uses the matching WebP screenshots.
The [off-camera results](../docs/off-camera-results.md) are shared by GitHub and the handbook.
Keep the [engineering record](../docs/verification-results.md) and its archived evidence tied to the tested revision.
Keep the public filenames stable when adding pages to the builder and [sidebar](../site/mkdocs.yml).

From the root, run `make handbook` with uv installed. The first run downloads the pinned generator.
The build checks internal links, screenshots and search coverage. Preview with
`python3 -m http.server --bind 127.0.0.1 -d developer/out/pages 8000` and open
[the local handbook](http://127.0.0.1:8000/). Generated HTML stays out of Git.

Host checks build the handbook. After merging, publish from synchronized main with
`gh workflow run pages.yml -R xyztomi/system-85 --ref main`. The [manual Pages workflow](../.github/workflows/pages.yml)
builds and publishes only `developer/out/pages/`. Verify the live guides and search index under `/system-85/`.

## 12. Licences of bundled data

- **Film emulation LUTs** (in `NOVALUTS.BIN`): Film-Luts collection (MIT, Yahia 2024), derived from Pat David's film
  HaldCLUTs (CC BY-SA) as distributed with G'MIC / RawTherapee.
- **t3mujinpack** (Kodak Gold 200, Kodak Ultra Max 400, CineStill 800T, CineStill 50D; shelf names Golden 200,
  Max 400, Tungsten 800, Daylight 50; pack records 311, 312, 314, 315): film emulation styles for darktable, MIT
  License, © 2017 João Almeida, https://github.com/t3mujinpack/t3mujinpack (downloaded 2026-11-19). The unmodified
  style files, LICENSE.txt and SOURCES.txt are in `gen/films_src/t3mujinpack/`; `gen/t3mujin.py` evaluates them and is
  checked against the pack's own HaldCLUTs (ΔE00 0.06 mean). The MIT notice must stay with the data.
- Stocks without a redistributable source are **NOVA recipe LUTs**, labelled "recipe": Fuji Classic Neg, Kodak
  Vision3 250D / 500T, Fuji Eterna, bleach bypass, Aerochrome (Faux IR), Linear, Night.
- **Look recipes**: caduceus-ep7 (Apache-2.0), mfilm-canon-film-simulation (see its repository).
- **Fonts**: Barlow / Barlow Condensed (SIL OFL 1.1, `gen/fonts/OFL.txt`), Noto Sans (OFL), Material Symbols
  (Apache-2.0). The S9 menu pictograms are decoded from the camera's firmware at build time (see `gen/s9picto.png`);
  the tab icons are redrawn.
- Film and brand names identify the stock a look approximates; SYSTEM 85 and these packs are not affiliated with or
  endorsed by Kodak, Fujifilm, CineStill or other trademark owners.
- Checked and **not** used: G'MIC film CLUTs, G'MIC "Creative" bleach-bypass CLUTs, Juan Melara's Kodak 5207 / 5219
  LUTs, agx-emulsion / spektrafilm, commercial Vision3 / Gold packs (see ENGINEERING-NOTES for the reasons).

## 13. What is not in this repository

| Not included | Why |
|---|---|
| Firmware images, decrypted firmware, RAM dumps | Panasonic's code / one camera's memory: bring your own ([6.1](#61-the-firmware-workspace-bring-your-own)) |
| Signed firmware packages | never distributed: the installer builds them on the user's computer from Panasonic's own file |
| The SD loader *sources* | the compiled loader blob is in `installer/project/loader/`; sources are not published in this repository |
| (Included on purpose) the project signing key, `installer/project/keys/gx80_custom_p256.json` | one shared key means one set of packages for everyone; the project is open source. Cameras with NOVA installed accept anything signed with it (see the user guide's security note) |
| Research notes (`map/*.md`, referred to in code comments) | internal reverse-engineering notes, not published in this repository |
| PC development tools over USB (`live/nova.py` loader, diagnostics) | developer-only, depend on the research tree |
| Build outputs (`out/`), emulator logs and snapshots | generated |

### Changes made when this repository was assembled

The sources come from the project's working tree; only paths changed:

- `build.sh`: `SDK` defaults to `sdk` (was `../loader/sdk`), the v1.3 rewriter is `tools/port13/mkv13.py` (was
  `../port13/mkv13.py`), Python is `$PY` or `python3`.
- `test/hud/build.sh`, `test/disp/build.sh`: `SDK` defaults to `../../sdk`.
- `tools/port13/*.py`: the workspace root comes from `GX80_ROOT` (default: the repository root) instead of an absolute
  path; `extract_addrs.py` reads `sdk/gx80.h` and skips `tools/port13/` itself; `matrix.py`'s v1.2 tree is this
  `developer/` folder.
- Tests and generators that had an absolute path now use `GX80_ROOT` (default: the repository root).
- `host/*shots.py`: scratch output under `out/sim/` (was `../tmp/…`).
- `installer/gx80inst/paths.py`: the repository root is the installer's parent; `nova_card.py` is found in
  `tools/release/`; one test (`test_flow.py`) takes the v1.3 image from the workspace root.
- `host/readme_shots.py` is new (renders the documentation screenshots).
