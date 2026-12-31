"""Compile one shared camera configuration without invoking the release build."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import tempfile

REQUIRED = """
assets can cube disp expo feat filmdb fw fwdisp g9_ae g9_afscope g9_camset g9_fnx
g9_folder g9_night g9_rating g9grain g9menu gfx grain hud i18n looks lut3d lutc menu monograin
native natmenu opengate ovl pages pstyle s9menu theme2 ui usbcam
""".split()
FLAGS = """
--target=armv7a-none-eabi -mthumb -mcpu=cortex-a7 -mfloat-abi=soft
-O3 -ffreestanding -fno-builtin -nostdlib -fno-unwind-tables -fno-asynchronous-unwind-tables
-fno-pic -mno-unaligned-access -ffunction-sections -fdata-sections
""".split()


def compile_arm(version):
    root = Path.cwd() / "developer"
    src = root / "src"
    dest = root / "out/arm" / version
    if dest.resolve() != dest:
        raise SystemExit(f"Refusing redirected output: {dest}")
    dest.mkdir(parents=True, exist_ok=True)
    for old in dest.glob("*.o"):
        old.unlink()

    sources = set(src.glob("*.c")) | {src / f"{name}.c" for name in REQUIRED} | {src / "tramp.S"}
    expected = {source.with_suffix(".o").name for source in sources}
    if len(expected) != len(sources):
        raise SystemExit("Conflicting ARM object names")
    for source in sorted(sources):
        if not source.is_file():
            raise SystemExit(f"Missing required source: {source.name}")

    with tempfile.TemporaryDirectory(dir=dest) as temp:
        # Disjoint object names allow bounded parallel builds within one configuration.
        def compile_batch(batch):
            subprocess.run(["clang", *FLAGS, f"-I{root / 'sdk'}", f"-I{src}",
                            f"-DNOVA_FW={version}", "-c", *batch], cwd=temp, check=True)

        ordered = sorted(sources)
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(compile_batch, (ordered[i::4] for i in range(4))))
        objects = {obj.name for obj in Path(temp).glob("*.o") if obj.stat().st_size}
        if objects != expected:
            raise SystemExit(f"Unexpected ARM object set: {sorted(objects ^ expected)}")
        for name in objects:
            (Path(temp) / name).replace(dest / name)
    return len(objects)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", choices=("12", "13"))
    version = parser.parse_args().version
    label = f"Cortex-A7 NOVA_FW={version} (compile only, unrelocated)"
    print(label, flush=True)
    try:
        count = compile_arm(version)
    except subprocess.CalledProcessError:
        raise SystemExit(f"{label} FAILED") from None
    print(f"{label} PASS ({count} objects)")
