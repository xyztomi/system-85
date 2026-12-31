"""Stage the public guides only, preserving the original Pages URLs."""
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit, unquote

from check_docs import References

SITE = Path("site")
OUTPUT = Path("developer/out/pages")
REPO = "https://github.com/xyztomi/system-85"
GUIDES = {
    "features.md": "features.md",
    "off-camera-results.md": "off-camera-results.md",
    "languages.md": "languages.md",
    "installation-first-time.md": "install.md",
    "using-nova.md": "update.md",
    "region-unlock.md": "region-unlock.md",
    "webcam.md": "webcam.md",
    "troubleshooting.md": "faq.md",
}


def prepare(text):
    # The GitHub guides carry their own navigation row. Pages has a sidebar.
    text = re.sub(r"^\[Home\]\(\.\./README.md\).*?$", "", text, flags=re.M)
    text = text.replace("](../docs/", "](")
    text = text.replace("](../site/simulator.md)", "](simulator.md)")
    text = text.replace("](verification-results.md)", f"]({REPO}/blob/main/docs/verification-results.md)")
    for source, target in GUIDES.items():
        text = text.replace("](" + source, "](" + target)
    text = text.replace("](../developer/lang/)", f"]({REPO}/tree/main/developer/lang/)")
    text = text.replace("](../", f"]({REPO}/blob/main/")
    return re.sub(r'src="images/screens/([\w-]+)\.png"', r'src="assets/screens/\1.webp"', text)


def build():
    with TemporaryDirectory() as temp:
        config = Path(temp) / "mkdocs.yml"
        shutil.copyfile(SITE / config.name, config)
        docs = config.parent / "docs"
        docs.mkdir()
        (docs / "assets").mkdir()
        for name in ("icon.svg", "handbook.css"):
            shutil.copyfile(SITE / "assets" / name, docs / "assets" / name)
        shutil.copytree(SITE / "assets/screens", docs / "assets/screens")
        for name in ("index.md", "simulator.md"):
            (docs / name).write_text(prepare((SITE / name).read_text()))
        for source, target in GUIDES.items():
            text = prepare((Path("docs") / source).read_text())
            heading, body = text.split("\n", 1)
            (docs / target).write_text(f"{heading}\n\n{body.lstrip()}")
        subprocess.run(["zensical", "build", "--clean", "--strict"], cwd=temp, check=True)
        if OUTPUT.exists():
            shutil.rmtree(OUTPUT)
        shutil.copytree(config.parent / "site", OUTPUT)

    index = json.loads((OUTPUT / "search.json").read_text())
    indexed = {entry["location"].split("#")[0] for entry in index["items"]}
    pages = {}
    for name in ("index.md", "simulator.md", *GUIDES.values()):
        page = Path(name).with_suffix(".html")
        if page.name not in indexed:
            raise ValueError(f"Missing search results for {page}")
        pages[page] = References()
        pages[page].feed((OUTPUT / page).read_text())

    for page, refs in pages.items():
        for line, link in refs.links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            target = Path(unquote(url.path)) if url.path else page
            if not (OUTPUT / target).is_file() or (
                url.fragment and target in pages and unquote(url.fragment) not in pages[target].anchors
            ):
                raise ValueError(f"{page}:{line}: broken link {link}")
    print(f"Verified links and search coverage for {len(pages)} handbook pages")


if __name__ == "__main__":
    build()
