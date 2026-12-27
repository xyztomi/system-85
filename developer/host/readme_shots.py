#!/usr/bin/env python3
"""Renders the screenshots used by the README, the user guide and the website with the PC simulator.

    python3 host/readme_shots.py [outdir] [name-filter]      (run from developer/; default outdir ../docs/images/screens)

    make docs-shots SHOTS=lut     (from the Git root, PNG and WebP)

Builds host/sim first. Needs out/NOVALUTS.BIN (film and LUT pack: films, LUT previews) and out/NOVALANG.BIN
(python3 gen/mklang.py) for the language shots. Without them the screens still render, with empty previews / in English.
Script syntax of the simulator: see the comment at the top of host/sim.c."""
import argparse, os, subprocess
from pathlib import Path
from PIL import Image

MOD = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/..'); os.chdir(MOD)
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--both", metavar="FILTER", help="update matching documentation PNG and website WebP files")
parser.add_argument("outdir", nargs="?", default="../docs/images/screens")
parser.add_argument("filter", nargs="?", default="")
args = parser.parse_args()
OUT = Path(args.outdir).resolve()
SITE = Path("../site/assets/screens")
FILT = args.both if args.both is not None else args.filter
if args.both is not None and not FILT:
    parser.error("choose a screenshot filter")
os.environ["SIM_CARD"] = "0"
if args.both:
    os.environ["NOVALANG"] = "out/NOVALANG.BIN"
PPM = 'out/sim/readme'; os.makedirs(PPM, exist_ok=True); os.makedirs(OUT, exist_ok=True)
subprocess.run(['make', '-C', os.path.join(MOD, '..'), 'simulator'], check=True)

S9 = 'E1 H O '                      # S9 menu option on, leave NOVA's own menu (open at start), short MENU press
FT = 'S b30 K100 b10 D S'           # film shelf -> film detail -> Fine-tune
MY = 'Y3 Y12 Y10 Y50 Y221 Y223 Y277 Y187 Y231 Y35 '   # a few items added to My Menu
SHOTS = [
    # NOVA's own menu
    ('home',            'M1 b2'),
    ('film-shelf',      'S b30'),
    ('film-detail',     'S b30 K100 b10'),
    ('film-finetune',   FT),
    ('tone-tuner',      FT + ' D D S'),
    ('colour-mixer',    FT + ' D D D S'),
    ('adjust-sheet',    'D S M1 b2 t240,129 b10'),
    ('lut',             'R S b20'),
    ('lut-vlog',        'R S R K100 S b60'),
    ('video',           'T1 M1'),
    ('video-more',      'T1 M1 b2 d240,420,240,150,400 b40'),
    ('video-4k24p',     'T1 D D D D S'),
    ('video-bitrate',   'T1 D D S'),
    ('video-hidden-quality', 'T1 D S'),
    ('exposure',        'T2 M1'),
    ('exposure-picker', 'T2 M1 b2 t240,215 b10'),
    ('overlays',        'T4 M1'),
    ('frame-guides',    'T4 M1 S b10'),
    ('interface',       'T5 M1 b2 d240,420,240,150,400 b40'),
    ('tools',           'T6 M1'),
    # Lumix S9-style menu (short MENU press when enabled)
    ('s9-photo',        S9 + 'V1 Z0,0,3,2'),
    ('s9-popup',        S9 + 'V0 Z0,0,3,2 S'),
    ('s9-mymenu',       S9 + MY + 'Z5,0,0,2'),
    ('s9-video',        S9 + 'V0 Z1,0,0,2'),
    ('s9-nova',         S9 + 'Z4,0,0,2'),
    ('s9-nova-popup',   S9 + 'Z4,2,1,2 S'),
    ('s9-interface',    S9 + 'Z4,5,0,2'),
    # languages (Interface > Language; needs out/NOVALANG.BIN)
    ('it-home',         'Zl2 b20 M1'),
    ('it-s9-nova',      'Zl2 b20 E1 H O b6 Z4,0,0,2 b6'),
    ('de-video',        'Zl3 b20 M1 T1'),
    ('de-shelf',        'Zl3 b20 S b30'),
]
STARTUP = 'H b3 Zi Zp1 b2 !p1 Zp2 b1 !p2 Zp3 b1 !p3 Zr b30 @r1'   # start-up indicator stages (live view, menu closed)


def save(im, name):
    im.save(OUT / (name + ".png"), optimize=True)
    if args.both:
        SITE.mkdir(parents=True, exist_ok=True)
        im.save(SITE / (name + ".webp"), quality=92)


startup = {name for name in ("startup-starting", "startup-ready", "startup-sequence") if FILT in name}
if args.both and FILT in "film-detail" and not Path("out/NOVALUTS.BIN").is_file():
    parser.error("film-detail needs developer/out/NOVALUTS.BIN for the film preview")
if args.both and any(name.startswith(("it-", "de-")) and FILT in name for name, _ in SHOTS):
    if not Path("out/NOVALANG.BIN").is_file():
        parser.error("run python3 gen/mklang.py from developer/ for language shots")
if not startup and not any(FILT in name for name, _ in SHOTS):
    parser.error(f"no screenshot matches {FILT!r}")


for name, script in SHOTS:
    if FILT and FILT not in name: continue
    subprocess.run(['host/sim', PPM, script + ' !' + name], check=True, stdout=subprocess.DEVNULL)
    p = os.path.join(PPM, name + '.ppm')
    save(Image.open(p).convert("RGB"), name); print('ok', name)

if startup:
    subprocess.run(['host/sim', PPM, STARTUP], check=True, stdout=subprocess.DEVNULL)
    frames = [Image.open('%s/%s.ppm' % (PPM, n)).convert('RGB') for n in ('p1', 'p2', 'p3', 'r1')]
    if "startup-starting" in startup:
        save(frames[1], "startup-starting")
    if "startup-ready" in startup:
        save(frames[3], "startup-ready")
if "startup-sequence" in startup:
    # the chip only: a strip of the four stages, 2x nearest neighbour
    crops = [f.crop((200, 112, 392, 156)).resize((384, 88), Image.NEAREST) for f in frames]
    strip = Image.new('RGB', (384, 4 * 88 + 3 * 8), (18, 18, 18))
    for i, c in enumerate(crops): strip.paste(c, (0, i * 96))
    save(strip, 'startup-sequence'); print('ok startup')
