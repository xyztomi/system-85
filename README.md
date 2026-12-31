# SYSTEM 85

[Handbook](https://xyztomi.github.io/system-85/) · [Simulator quickstart](site/simulator.md) · [Features](docs/features.md) · [Developer guide](developer/DEVELOPERS.md) · [Contributing](CONTRIBUTING.md)

SYSTEM 85 is an independent camera interface and desktop toolset for the Lumix GX85, based on [NOVA by frxncyyy](https://github.com/frxncyyy/nova).

**Development preview.** There is no SYSTEM 85 camera release yet. The simulator runs the menu code on your computer. Camera behaviour, USB access and desktop app launches still need hardware testing.

Read [what we learned from the virtual GX85](docs/off-camera-results.md) for the installer disconnect finding and the limits of the tests. The [engineering report](docs/verification-results.md) records all twelve parts of the milestone and how to reproduce the results.

## Getting started

With Make, a C compiler and Python 3.11 or newer, run these commands from the repository root.

```sh
make screenshot
make test-films
```

Open the frames in `developer/out/screens/`. See the [simulator guide](developer/DEVELOPERS.md#4-the-pc-simulator) for scripted controls and the [session handoff](docs/agents/handoff.md) for project history.

## What you get

- **Film shelf** — Press Fn1 or tap the star to keep up to 48 favourites in FAV. RECENT remembers the last eight distinct films loaded. Live previews leave the order unchanged.
- **Live LUTs** — Press PLAY or tap the star to save a LUT. Favourites appear in a separate view.
- **Menus** — The new classic grid shows settings on nine tiles. Choose Classic or S9 in Interface. The S9 view groups additional controls in Extras. About shows the SYSTEM 85 build and original project credit.
- **Desktop tools** — [SYSTEM 85 Installer](developer/INSTALLER.md) and [SYSTEM 85 Webcam](docs/webcam.md) retain the original executable and archive filenames. The macOS [launcher checks](docs/troubleshooting.md#macos-says-the-app-cannot-be-opened) use simulated signing tools.

## A look inside

<table>
  <tr>
    <td width="33%"><img src="docs/images/screens/home.png" alt="Home screen with large touch tiles"><br><sub><b>Home</b>: big touch tiles</sub></td>
    <td width="33%"><img src="docs/images/screens/film-shelf.png" alt="Film cards with punch, colour and grain ratings"><br><sub><b>Film shelf</b>: compare stock ratings</sub></td>
    <td width="33%"><img src="docs/images/screens/film-detail.png" alt="Film detail with tone curve and colour chart"><br><sub><b>Film detail</b>: curve and colour chart</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/screens/lut-vlog.png" alt="Real-Time LUT list with live colour preview"><br><sub><b>Real-Time LUTs</b> with preview</sub></td>
    <td><img src="docs/images/screens/video.png" alt="Video page with 29:59 limit, hidden quality, 4K bitrate and open gate"><br><sub><b>Video</b>: open gate, 4K 24p, bitrate</sub></td>
    <td><img src="docs/images/screens/adjust-sheet.png" alt="Touch adjust sheet with large minus and plus buttons"><br><sub><b>Touch sheets</b>: large − / + and slider</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/screens/s9-photo.png" alt="Lumix S9-style menu, Photo tab"><br><sub><b>S9-style menu</b> for all camera settings</sub></td>
    <td><img src="docs/images/screens/s9-mymenu.png" alt="My Menu in the S9-style menu"><br><sub><b>My Menu</b>: your favourite settings</sub></td>
    <td><img src="docs/images/screens/s9-nova.png" alt="Extras tab inside the S9-style menu"><br><sub><b>Extras tab</b> inside the S9 menu</sub></td>
  </tr>
</table>

More screens: [docs/features.md](docs/features.md) and [docs/images/screens](docs/images/screens).

## Download

Find [SYSTEM 85 source previews](https://github.com/xyztomi/system-85/releases) for off-camera development. Do not install these on a camera.

The inherited v1.0.0 tag and [original downloads](https://github.com/frxncyyy/nova/releases/tag/v1.0.0) belong to upstream NOVA.
The upstream author reported hardware tests on a GX80 (EG) with firmware 1.2 and 1.3. Those reports do not cover SYSTEM 85.

## Safety and limitations

Initial camera preparation changes firmware. Read the [risks](docs/installation-first-time.md#the-risks-plainly) and [security notes](docs/installation-first-time.md#security-please-read) before considering an installation. Removing the card disables the add-on. Restoring stock firmware is a [separate operation](docs/installation-first-time.md#removing-nova).

## Updating

For the original release, see [card setup and updates](docs/using-nova.md#updating), [languages](docs/languages.md) and [troubleshooting](docs/troubleshooting.md).
Keep compatibility names such as `NOVA.CFG`, `NOVALANG.BIN`, `NOVA12.BIN` and `NOVA13.BIN` unchanged.

## Credits and licences

- **SYSTEM 85 and its installer**, derived from NOVA (camera code, installer, tools, documentation, website):
  [MIT + Commons Clause](LICENSE) – free to use and share, not for sale.
- **SYSTEM 85 Webcam** (`webcam/`, `tools/release/build_webcam.py`): [GNU General Public License v2.0](webcam/licenses/LICENSE.txt)
  (because the Windows and macOS packages bundle `pyvirtualcam`). The menu and installer keep their own
  licence above.
- **Lumix G9**: several NOVA features – the fine film grain, the L.Monochrome D curve and the exposure and handling
  tools – were studied from the Lumix G9 firmware and ported to the GX80. Many thanks to the
  [lumix-g9-firmware](https://github.com/flwrgirl/lumix-g9-firmware) project, whose work made this possible.
- **Film emulation LUTs**: the [Film-Luts](https://github.com/YahiaAngelo/Film-Luts) collection (MIT, Yahia 2024), derived from Pat David's
  film HaldCLUTs (CC BY-SA) as distributed with G'MIC / RawTherapee.
- **Kodak Gold 200, UltraMax 400, CineStill 800T / 50D looks**: [t3mujinpack](https://github.com/t3mujinpack/t3mujinpack)
  (MIT, © 2017 João Almeida); the licence travels with the data in `developer/gen/films_src/t3mujinpack/`.
- **Look recipes**: [caduceus-ep7](https://cakelesscoder.github.io/caduceus-ep7/) (Apache-2.0),
  [mfilm-canon-film-simulation](https://github.com/HNGSeries/mfilm-canon-film-simulation) (see its repository).
- **Fonts**: Barlow (SIL OFL 1.1), Noto Sans (SIL OFL), Material Symbols (Apache-2.0).
- Film and brand names only identify the stock a look approximates. SYSTEM 85 is not affiliated with or endorsed by Kodak,
  Fujifilm, CineStill or other trademark owners.
- Details: [developer/DEVELOPERS.md#12-licences-of-bundled-data](developer/DEVELOPERS.md#12-licences-of-bundled-data).

<p align="center"><sub>SYSTEM 85 is an unofficial community project. Not affiliated with Panasonic. No warranty.</sub></p>
