"""Render isolated host frames. Compare raw RGB so file encoders do not affect results."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

HOST = Path(__file__).resolve().parent
OUT = HOST.parent / "out" / "screens"
BASELINE = HOST / "screens.json"
SCENES = {
    "home": "M1 b2",
    "film-shelf": "S b30",
    "film-favourites": "S K80000 U U b30",
    "film-empty": "S U U b30",
    "recent-empty": "S U b30",
    "recent-loaded": "S S b60 R S b60 U b30",
    "recent-reordered": "S S b60 R S b60 U R S b60",
    "live-lut": "R S b20",
    "lut-star": "R S R K100 b30",
    "lut-favourites": "R S R K100 B S D S b30",
    "lut-empty": "R S R K100 B S D S t448,210 b30",
    "interface": "T5 M1",
    "video-touch": "M1 b4 t460,115 b30",
    "video-keys": "M0 R R S b30",
    "hud-preview": "H b3 Zi Zp1 b2",
}


def render(work, name, script, simulator, output):
    subprocess.run([simulator, work, script + " !" + name], cwd=work,
                   env={**os.environ, "SIM_CARD": "0", "NOVALANG": "absent"}, check=True, timeout=20,
                   stdout=subprocess.DEVNULL)
    frame = (work / (name + ".ppm")).read_bytes()
    header, pixels = frame.split(b"\n", 1)
    if header != b"P6 720 480 255" or len(pixels) != 720 * 480 * 3 or len(set(pixels)) < 16:
        raise SystemExit(f"Invalid or blank frame: {name}")
    (output / (name + ".ppm")).write_bytes(frame)
    return hashlib.sha256(pixels).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--update", action="store_true")
    parser.add_argument("--sanitized", action="store_true", help="use the instrumented simulator and separate output")
    args = parser.parse_args()
    simulator = OUT.parent / "sim-sanitized" if args.sanitized else HOST / "sim"
    output = OUT.parent / "screens-sanitized" if args.sanitized else OUT
    output.mkdir(parents=True, exist_ok=True)
    # Keep optional firmware and card data out of both parent directories searched by sim.
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "empty" / "run"
        work.mkdir(parents=True)
        actual = {name: render(work, name, script, simulator, output) for name, script in SCENES.items()}
    print(f"Rendered {len(actual)} frames in {output}")
    if args.update:
        BASELINE.write_text(json.dumps(actual, indent=2, sort_keys=True) + "\n")
    if args.check:
        expected = json.loads(BASELINE.read_text())
        changed = sorted(k for k in actual.keys() | expected.keys() if actual.get(k) != expected.get(k))
        if changed:
            raise SystemExit("Review changed frames: " + ", ".join(changed))


if __name__ == "__main__":
    main()
