import os
from pathlib import Path
import subprocess
import tempfile
import unittest

HOST = Path(__file__).resolve().parent
SIM = HOST.parent / "out/sim-sanitized" if os.getenv("SANITIZED") else HOST / "sim"


class InteractionCase(unittest.TestCase):
    """Each play starts a fresh simulator using the same temporary card."""
    entry = ""

    def setUp(self):
        self.launches = 0
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name) / "empty" / "run"
        (self.work / "out").mkdir(parents=True)

    def play(self, script):
        # Capture the final frame without advancing time, even in label-only tests.
        self.launches += 1
        script = f"{self.entry} {script} @last-{self.launches}"
        result = subprocess.run(
            [SIM, ".", script], cwd=self.work, check=True, timeout=60,
            env={**os.environ, "SIM_CARD": "1", "NOVALANG": "absent"},
            stdout=subprocess.PIPE, text=True,
        )
        return [line[5:] for line in result.stdout.splitlines() if line.startswith("row: ")]

    def crop(self, name, x, y, width, height):
        data = (self.work / (name + ".ppm")).read_bytes().split(b"\n", 1)[1]
        return b"".join(data[i:i + width * 3] for row in range(y, y + height)
                        for i in [(row * 720 + x) * 3])

    @staticmethod
    def held_touch(point, during, *, move_to=None):
        """Press, optionally drag, run simulator commands while held, then release."""
        x, y = point
        u, v = move_to or point
        move = f"v{u},{v} " if move_to else ""
        return f"p{x},{y} {move}{during} u{u},{v}"

    def assert_interrupted_touch(self, setup, point, key, inspect, expected, *, move_to=None):
        gesture = self.held_touch(point, key, move_to=move_to)
        self.assertEqual(self.play(f"{setup} Q {gesture} {inspect}"), expected)

    def assert_double_tap(self, setup, point, inspect, expected):
        x, y = point
        self.assertEqual(self.play(f"{setup} Q t{x},{y} t{x},{y} {inspect}"), expected)

    def assert_drag_cancelled(self, setup, start, end, inspect, expected):
        for (x, y), (u, v) in ((start, end), (end, start)):
            self.assertEqual(self.play(f"{setup} Q d{x},{y},{u},{v} {inspect}"), expected)

    def assert_same_region(self, before, after, region):
        self.assertTrue(self.crop(before, *region) == self.crop(after, *region),
                        f"{region} changed between {before} and {after}")


class FilmShelfCase(InteractionCase):
    """Open Film Simulation. Use these key sequences only when starting on Colour."""
    entry = "S"
    to_recent = "U"
    to_fav = to_recent + " U"
    to_card = to_fav + " U"  # Requires a card look.
    to_lumix = "D D D D"
