"""Host-only engine bootstrap. Keep live adapters out of demo runs."""
import sys
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gx80inst import cli
from gx80inst.camera import ScriptRunner


def refuse_camera(*args, **kwargs):
    raise SystemExit("Live camera forbidden")


def dry_runner(ui, dry_run=False):
    if dry_run is not True:
        raise SystemExit("Live scripts forbidden")
    return ScriptRunner(ui, True)


if __name__ == "__main__":
    args = cli.build_parser().parse_args()
    if args.cmd != "engine" or not args.demo:
        raise SystemExit("Live engine forbidden")
    # Readiness searches for USB libraries. Keep all three substitutes active through exit.
    with (patch.object(cli, "RealCamera", refuse_camera),
          patch.object(cli, "ScriptRunner", dry_runner),
          patch.object(cli, "selftest", return_value=0)):
        raise SystemExit(cli.main())
