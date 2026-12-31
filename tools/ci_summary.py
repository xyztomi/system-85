"""Publish fixed labels and counts from the shared verifier to Actions."""
import json
import sys

from verify import CHECKS, REPORT


def publish(report, revision):
    print(f"## Host safety results for `{revision}`")
    if report["revision"] != revision or report["dirty"] is not False:
        print("Revision mismatch or dirty checkout. Rerun on a clean checkout.")
        return False

    print("Fixture-dependent claims remain unverified for skipped cases. "
          "See `host-verification` for case IDs and replay inputs. No hardware or recovery evidence.\n")
    results = report["checks"]
    complete = report["passed"] is True and len(results) == len(CHECKS)
    for index, (target, _, evidence, scope) in enumerate(CHECKS):
        command = ["make", target] + (["-j2"] if target == "test-sanitize" else [])
        if index >= len(results) or results[index]["command"] != command:
            print(f"- MISSING `make {target}`")
            complete = False
            continue
        step = results[index]
        passed = step["passed"] is True and step["exit_code"] == 0
        complete &= passed
        status = evidence if passed else "FAILED or incomplete"
        print(f"- `make {target}` — {status}, {len(step['optional_skips'])} optional skips. {scope}")
    return complete


if __name__ == "__main__":
    try:
        success = publish(json.loads(REPORT.read_text()), sys.argv[1])
    except (OSError, ValueError, TypeError, KeyError):
        print("Missing or invalid host evidence. Rerun `make verify`.")
        success = False
    sys.exit(0 if success else 1)
