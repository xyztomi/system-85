# SYSTEM 85 menu design

## UI development map

The camera and simulator share the same 720 × 480 menu. Start with the [A+C study in Figma](https://www.figma.com/design/EtXHsPR3GfXSaX2VwuzSIm?node-id=9-38) for the visual direction. The grid below records the shipped order so the shortcuts work even if the study changes. Keep page titles unbranded. About shows SYSTEM 85, the version and the NOVA credit.

| Home (9:38) | Centre | Right |
| --- | --- | --- |
| Film | Live LUT | Video |
| Fine-tune | Exposure & Focus | Overlays |
| Interface | Tools | About |

- **Home.** In [menu.c](../src/menu.c), `home_rect` places 224 × 112 tiles with 8 px gaps for drawing, touch and arrow navigation. Change `draw_home` and `home_value` for presentation. Check `home_move`, `key_home` and `fire` for input. From Film, Right then SET opens Live LUT and Down then SET opens Fine-tune. The dial follows the original section order. Exercise both paths in [test_grid.py](../host/test_grid.py).
- **Film shelf (9:119).** Edit `draw_stock_cards` and `menu_touch` together. Keep the spring and swipe sensitivity. Tap a side card to move, the centre to load or unload, or the description for details. During motion, `visible_slot()` can differ from the destination `sh_target`. Fn1 stars the visible film via `stop_on_visible_film`. Check SET to load, PLAY for details, DISP for live view and Fn2 to return. Keep the canister in loading and detail views. Regenerate ratings with [mkfilms.py](../gen/mkfilms.py) and run [film favourites tests](../host/test_film_favourites.py).
- **Interface (9:224).** Define settings in [pages.c](../src/pages.c). In `menu.c`, trace `build_view` through `draw_page`, `draw_list_rows` and `prow`. Keep help in the full-width row and retain the preview column for diagrams. Regenerate English strings with [mkstrings.py](../gen/mkstrings.py). Preserve [My Menu shortcut keys](../DEVELOPERS.md#54-native-menu-bridge-s9-style-menu).

### Colour and type

[ui.c](../src/ui.c) owns shared controls and colours. In `ui_init`, the background is `#0D1112`, panels `#151D1F`, cards `#1D2426`, lines `#334042`, primary text `#F6F8F9` and secondary text `#B4C2C6`. Trace accent changes through `theme_changed` in `pages.c` and defaults in [feat.c](../src/feat.c). Lime (`#C3F86C`) uses index 4. Keep saved indices 0–3 for Yellow, Red, Teal and Mono. The S9 menu has its own selection colour. Generate Barlow and Barlow Condensed with [mkassets.py](../gen/mkassets.py) when updating `assets.c`.

### Review and related surfaces

- Add simulator scenes to [screens.py](../host/screens.py). Follow [verification](../../CONTRIBUTING.md#verification) to compare frames before changing `screens.json`. Refresh guide PNGs and site WebPs together using `make docs-shots SHOTS=lut` with the relevant filter.
- For [Installer](../../app/MainWindow.axaml) and [Webcam](../../webcam/app/MainWindow.axaml), edit each app's `App.axaml` for shared styles and `MainWindow.axaml` for layout. Check both light and dark themes. Update the [headless scenarios](../../tools/layout/Program.cs) when actions change and run `make check-desktop`.
- For the handbook, edit [the landing page](../../site/index.md) and [handbook.css](../../site/assets/handbook.css). [build_handbook.py](../../tools/build_handbook.py) assembles the guides. Run `make handbook` locally and `make verify-pages` after deployment.

## Historical design notes

The following notes document the original M-Film port from 19 November 2026.

Screenshots: `tmp/dayUI/shots/` (47 PNGs, including side-by-side comparisons `compare_*_mfilm_vs_nova.png`).
Tested in the simulator only. Nothing has run on the camera yet.

## What was ported from M-Film (ml-dev/filmos)
| M-Film | NOVA | Faithfulness |
|---|---|---|
| Colour tokens (fos_ui.h) and palette ramps (fos_gfx.c) | `ui.c` tokens, `can.c` ramp tables | Same values. 32-bit colour, so no Bayer dither |
| Barlow / Barlow Condensed scale xs13 sm16 md20 mdb20 lg27 xl50 num84, label art lbig54 lname25 lsm13 | `gen/mkassets.py` → `assets.c` | Same faces and sizes. Same 4-bit RLE format. Kerning and advances in 1/16 px. The old names F_SMALL/F_BODY/F_BOLD/F_TITLE now point to Barlow sm/md/mdb/lg |
| Status bar: page title, battery, clock, roll pill | `ui_status_bar` | SYSTEM 85 removes the wordmark and keeps the page title. The pill shows the loaded film and "+ LUT". Added a back button (left) and a close button (right) |
| Keycap hint row (fos_ui.c) | `ui_hints` | Same. Each hint can also be tapped |
| Settings page: title + subtitle, rows, gliding highlight with amber bar, toggle, ◂choice▸, ▸, slider, preview card, caption, help line | `menu.c` SC_PAGE | Same geometry, except rows are 56 px (M-Film: 46) for touch, so 5 rows show instead of 6. Section headers as letter-spaced caps |
| Preview card | per item: icon, value, the choices around the current one / the range / the sub-page contents / the help text, plus a caption. A page's own `side` panel draws inside the card | M-Film draws a custom preview for each setting; NOVA builds one from the item data |
| Home: left card with the turning canister, frame strip, list of big rows | SC_HOME | Same layout. The strip shows the film's strength (20 segments). 8 rows, so the list scrolls (5 visible) |
| Film shelf: stage spotlight, floor pool, canisters (lit cylinder, steel caps, felt lip, perforated leader, floor reflection, contact shadow), spring carousel, shelf tabs, drop-in when the shelf changes, dots + marker, brand/name/description crossfade, chips, loading animation (leader pulled, others step aside, "Loaded") | `can.c` + SC_SHELF | Geometry, lighting profiles, label painting and the eight hand-painted labels are verbatim. Approximations: texture is 4-bit with a 16-ink palette per canister (anti-aliased text uses 3 blend steps; M-Film uses 16-bit). The reflection is recomputed from the canister model, not read back from the screen. Loading takes 1.15 s (M-Film 1.9 s) and returns to the shelf instead of leaving. The EXP chip became TYPE (Recipe / Model / Scan / Camera / Formula / LUT) |
| Film catalogue labels (tools/catalog.py) | `gen/mkfilms.py` → `filmdb.c` | 116 looks mapped. M-Film's labels and descriptions are used for every film M-Film knows (≈80). New labels in the same style for Lumix styles, Vision3, Eterna, CineStill 50D, Classic Chrome/Neg, Aerochrome, recipes. "Off" is a plain steel CAMERA/OFF canister on the CAMERA shelf |
| Ratings grain/punch/colour/warmth | from data | M-Film's own numbers for its 8 built-in films. Otherwise: grain from ISO (M-Film rule), punch from the tone curve, colour from saturation, warmth from the sector gains |
| Toast, bottom sheet, iris shutter on open, springs, ease | `ui.c` | Same timings, in fixed point. Screen change: a 220 ms fade-in of the new screen (M-Film: instant, or a 320 ms fade through black). A band renderer cannot keep a snapshot of the old screen |
| Film detail (not a separate screen in M-Film) | SC_DETAIL | Built from M-Film parts (roll screen layout, ui_dots, cards): canister, tone curve against the camera's, ratings, Load / Fine-tune buttons |

Not ported: darkroom, prints, roll counter dial, HUD, sample viewer. These have no NOVA equivalent.

## Navigation
Home (Fn2 on Home closes the menu)
- **Film Simulation**: shelf. ◂▸ film, ▴▾ shelf, Fn1 or the star toggles a favourite on any film except Camera style, SET load / unload, PLAY or a tap on the name block opens detail, DISP = peek where ◂▸ loads films live. From detail: Fine-tune, which shows the Looks tab items except the browsers and the LUT items
- **Live LUT**: Off, Favourites, Opacity, Input base and the available output control, then card files and built-in packs. ◂▸ jumps between packs. PLAY or the star toggles a favourite. SET or a tap on the name applies or switches off. The filtered list keeps pack order and starts with All LUTs.
- **Video**, **Exposure & Focus** (two tabs joined, with a "Focus" header), **Overlays**, **Interface**, **Tools**, **About**. Any other tab added in pages.c gets its own row automatically

Back: Fn2, the back button, or swiping right on a list. One press always goes up one level. The ✕ button closes from anywhere.

Touch:
- Rows are at least 56 px high. A Live LUT row reserves the rightmost 64 px for its star. A tap selects and activates it.
- Choices: tap the left or right half of the value to step; tap the label to open the picker sheet.
- Sliders follow the finger.
- Lists scroll with a short glide after release.
- The shelf follows horizontal swipes. A tap on a side canister selects it; a tap on the centre canister loads it.
- Shelf names and hint keycaps can be tapped. FAV stays visible when empty. Its empty state offers shelf navigation and Back. Removing a favourite keeps the same position or moves to the new last film.

## Options to remove: they duplicate the camera's own (I did not delete them; prune pages.c)
- Overlays > **Rule of thirds** (camera Guide Line)
- Overlays > **Zebra** pattern choice. Keep **Zebra level** only for 0–49 % and 106–109 %, which the camera cannot set
- Overlays > **Peaking colour** (camera has its own peaking colours; keep only if the extra colours really matter)
- Overlays > **Line colour**, **Safe area**, **Centre mark**. These are marginal: the camera has a centre marker and guide lines. Keep **Frame guide** (2.39/2:1/1.85/4:5/9:16) and **Outside the frame**
- Looks > **WB shift** (camera WB adjust ±9 A/B, G/M)
- Looks > **Saturation** (camera Photo Style saturation). Keep the colour mixer and tone tuner
- Video > **Audio meters** (camera mic level display)
- Exposure > **Bracketing+** only for 3–7 frames at ≤1 EV (camera AEB). Keep >7 frames and steps >1 EV
- Interface > **Keep camera awake**: borderline (camera Sleep Mode can be Off)

## Integration notes (fw.c / feat.c)
- New sources: `src/ui.c`, `src/can.c`, `src/filmdb.c` (generated by `gen/mkfilms.py`), and Barlow TTFs in `gen/fonts/`.
  - Build the simulator with `make simulator` at the repository root.
  - build.sh adds `ui can filmdb` and accepts `SDK=` from the environment.
- `filmdb.c` must be regenerated (`gen/mkfilms.py`) whenever looks.c changes. Use [cached ratings](../DEVELOPERS.md#film-favourites) for label-only changes. If the names do not match, the shelf falls back to plain labels.
- `ui_lut_strength` (0..100, menu.h) is shown and previewed, but feat.c does not use it yet. In feat_apply_engine, blend `lut_tab` towards identity by it before `lut3d_pack`, and call feat_apply_engine when it changes.
- The Live LUT preview reads LUT tables itself: the pack via `p_fopen("a:\\NOVALUTS.BIN")`, card files as LUT01..16.GX3. It reads 220 ms after the selection settles, only on that screen. If feat.c exported something like `feat_lut_table(idx, dst)` this would be cleaner.
- RECENT stays visible when empty. Only explicit film loads move a film to the front. The last eight distinct films survive restart in NOVA.CFG.
- New key used: K_PLAY opens film detail (touch works without it).
- page struct gained an optional `sub` (subtitle) field at the end. Existing initialisers still compile.
- "Restore defaults" (and any FL_DANGER action) asks for confirmation. Marking dangerous items FL_DANGER in pages.c is recommended.

## Size and cost
- NOVA.BIN: 264,828 → 360,352 B (+95.5 KB).
- BSS grew by +158 KB: 5 canister label textures × 24 KB, plus lists. `_end` = 0x8ec558, which is 15 KB below the 0x8f0000 assert.
- **GX80LDR_nova.BIN no longer links.** Base 0x800000, limit 0x8b0000; it was only 55 KB under the limit before. Its link address or limit must change, or the cache must shrink to 3 textures (saves 48 KB, but side canisters will drop out).
- Simulator time per full frame, average of 5×400 frames, old menu in brackets:

| Screen | Time | Ratio to old |
|---|---|---|
| Settings pages | 0.61 ms (0.61) | 1.0× |
| Fine-tune with curve panel | 0.76 ms (Looks tab 0.76) | 1.0× |
| Live LUT | 0.60 ms | 1.0× |
| Home | 0.82 ms | 1.1–1.35× |
| Film detail | 0.85 ms | 1.1–1.4× |
| Shelf | 1.05 ms | 1.4–1.7× |

  At ~25 ms per frame on the camera today, the shelf should cost ~35–43 ms per frame while gliding. Painting a new label costs extra once, about 50 k texel writes.
