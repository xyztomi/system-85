"""Run simulator interactions and retain only failed cases' frames."""
import argparse
import os
from pathlib import Path
import shutil
import sys
import unittest

HOST = Path(__file__).resolve().parent
FAILURES = HOST.parent / "out/interaction-failures"


class EvidenceResult(unittest.TextTestResult):
    def save_frames(self, test):
        if not hasattr(test, "work"):
            return
        output = FAILURES / test.id()
        for frame in test.work.glob("*.ppm"):
            output.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(frame, output / frame.name)
        if output.exists():
            print(f"Interaction frames saved in {output}", file=sys.stderr)

    def addFailure(self, test, err):
        self.save_frames(test)
        super().addFailure(test, err)

    def addError(self, test, err):
        self.save_frames(test)
        super().addError(test, err)

    def addSubTest(self, test, subtest, err):
        if err:
            self.save_frames(test)
        super().addSubTest(test, subtest, err)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--films", action="store_true", help="run film favourites and recent films only")
    args = parser.parse_args()
    mode = "sanitized" if os.getenv("SANITIZED") else "normal"
    FAILURES = FAILURES / (mode + "-films" if args.films else mode)
    if FAILURES.exists():
        shutil.rmtree(FAILURES)
    loader = unittest.defaultTestLoader
    if args.films:
        suite = loader.loadTestsFromNames(["test_film_favourites", "test_recent_films"])
    else:
        suite = loader.discover(str(HOST))
    if not suite.countTestCases():
        sys.exit("No interaction tests found")
    result = unittest.TextTestRunner(resultclass=EvidenceResult).run(suite)
    sys.exit(not result.wasSuccessful())
