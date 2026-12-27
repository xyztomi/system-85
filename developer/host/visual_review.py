"""Render a trusted Git revision in isolation and compare it to the working tree."""
import html
import os
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops

import screens

OUTPUT = screens.OUT.parent / "visual-review"


def render_base(root, revision):
    archive = root / "source.tar"
    subprocess.run(["git", "archive", "-o", archive, revision, "Makefile", "developer/host", "developer/src"],
                   check=True)
    with tarfile.open(archive) as source:
        source.extractall(root, filter="data")
    subprocess.run(["make", "screenshot"], cwd=root, check=True)
    return root / "developer/out/screens"


def highlight(before, after):
    diff = ImageChops.difference(before, after)
    mask = diff.convert("RGB").point(lambda level: 255 if level else 0).convert("L")
    mask = mask.point(lambda level: 255 if level else 0)
    count = mask.histogram()[255]
    background = after.convert("L").point(lambda level: level // 3).convert("RGB")
    background.paste("#ff547d", mask=mask)
    return count, background


def compare(before, after, output, revision):
    output.mkdir(parents=True, exist_ok=True)
    names = {p.stem for d in (before, after) for p in d.glob("*.ppm")}
    if not names:
        raise ValueError("No simulator frames to compare")
    stale = {file for label in ("Before", "After", "Changed") for file in output.glob(f"*-{label}.png")}
    changes, same = [], []
    for name in sorted(names):
        images = {}
        for label, folder in (("Before", before), ("After", after)):
            path = folder / f"{name}.ppm"
            if path.exists():
                with Image.open(path) as source:
                    images[label] = source.convert("RGB")
        if len(images) == 2 and images["Before"].size != images["After"].size:
            summary = "resized"
        elif len(images) == 2:
            count, delta = highlight(images["Before"], images["After"])
            if not count:
                same.append(name)
                continue
            images["Changed pixels"] = delta
            summary = f"{count:,} pixels changed"
        else:
            summary = "added" if "After" in images else "removed"
        figures = []
        for label, image in images.items():
            file = f"{name}-{label.split()[0]}.png"
            image.save(output / file)
            stale.discard(output / file)
            figures.append(f'<figure><figcaption>{label}</figcaption><a href="{html.escape(file)}">'
                           f'<img alt="{label} {html.escape(name)}" src="{html.escape(file)}"></a></figure>')
        changes.append(f"<h2>{html.escape(name)} · {summary}</h2><section>{''.join(figures)}</section>")
    title = f"{len(changes)} changed · {len(same)} identical"
    report = output / "index.html"
    report.write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Simulator review</title>
<style>body{{background:#0d1112;color:#f6f8f9;font:16px system-ui;margin:3vw}}
h1{{color:#c3f86c}} section{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:12px}}
figure{{margin:0}}img{{width:100%}}figcaption{{padding-bottom:8px;color:#b4c2c6}}</style>
<h1>{title}</h1><p>Comparing {revision[:12]} with the working tree. Pink marks changes to any RGB channel.
Select an image for the full frame.</p>{''.join(changes)}<h2>Identical</h2>
<p>{html.escape(', '.join(same))}</p></html>""")
    for file in stale:
        file.unlink()
    print(title, report)


def main():
    ref = os.environ.get("BASE", "HEAD")
    revision = subprocess.check_output(["git", "rev-parse", "--verify", "--end-of-options", ref + "^{commit}"],
                                       text=True).strip()
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        before = render_base(root, revision)
        work = root / "empty/run"
        work.mkdir(parents=True)
        after = root / "after"
        after.mkdir()
        for name, script in screens.SCENES.items():
            screens.render(work, name, script, screens.HOST / "sim", after)
        compare(before, after, OUTPUT, revision)


if __name__ == "__main__":
    main()
