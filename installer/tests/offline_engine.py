"""Host-only engine bootstrap. Keep live adapters out of demo runs."""
import os
import sys
from unittest.mock import Mock, patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gx80inst import cli
from gx80inst.camera import FakeCamera, ScriptRunner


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
    camera = FakeCamera
    if args.simulate == "interrupted":
        from offline_suite import probe
        from virtual_camera import GX85
        from gx80inst import flow

        probe()
        root = Path(args.log_dir).parent
        os.environ.update(GX80_DATADIR=str(root), GX80_STATEDIR=str(root / "state"),
                          GX80_WORKDIR=str(root / "work"))
        journal = root / "camera"

        class PersistentCamera(FakeCamera):
            def __init__(self, targets, scenario):
                state = journal.read_text().splitlines()[-1]
                token = "weird" if state == "unknown" else state
                self.loading = True
                super().__init__(targets, f"{token},area=0x001,model={GX85.model},fw=v{GX85.firmware}")
                self.loading = False
                self.f.usb_strings["serial"] = GX85.device_id or ""

            def simulate_flash(self, result_state):
                if self.loading:  # FakeCamera reconstructs installed facts via this hook.
                    return super().simulate_flash(result_state)
                fault = root / "fault"
                if fault.exists():
                    if fault.read_text() == "disconnect":
                        self.unplugged = 1
                    fault.unlink()
                    self.f.blocks["hook"] = self.prof["blocks"]["hook"]["loader"]
                    state = "unknown"
                else:
                    super().simulate_flash(result_state)
                    state = result_state
                with journal.open("a") as out:
                    out.write(state + "\n")

        camera = PersistentCamera
        # Skip only the cosmetic card and backup delays.
        flow.time = Mock()

    # Readiness searches for USB libraries. Keep substitutes active through exit.
    with (patch.object(cli, "FakeCamera", camera),
          patch.object(cli, "RealCamera", refuse_camera),
          patch.object(cli, "ScriptRunner", dry_runner),
          patch.object(cli, "selftest", return_value=0)):
        raise SystemExit(cli.main())
