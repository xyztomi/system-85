"""Noto font locations shared by the generators and the Pillow-free preflight."""
import os
from pathlib import Path


def noto_paths() -> tuple[Path, Path]:
    override = os.environ.get("SYSTEM85_NOTO_DIR")
    folders = [Path(override).expanduser()] if override else [
        Path("/usr/share/fonts/noto"), Path.home() / "Library/Fonts", Path("/Library/Fonts"),
        Path.home() / ".local/share/fonts", Path("/usr/share/fonts/truetype/noto"),
    ]

    def locate(name: str) -> Path:
        for folder in folders:
            if (folder / name).is_file():
                return folder / name
        return folders[0] / name

    return locate("NotoSans-Medium.ttf"), locate("NotoSansSymbols2-Regular.ttf")
