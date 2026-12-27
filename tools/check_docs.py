"""Check repository guides and static site references from the Git root."""
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.anchors = set()
        self.links = []
        self.targets = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if not value:
                continue
            if key == "id" or (tag == "a" and key == "name"):
                self.anchors.add(value)
            elif key in ("src", "href", "poster"):
                self.links.append((self.getpos()[0], value))
            elif key == "srcset" and not value.startswith("data:"):
                for image in value.split(","):
                    if image.strip():
                        self.links.append((self.getpos()[0], image.split()[0]))


def make_targets():
    # Only literal rules count. A stale .PHONY declaration cannot prove a target exists.
    targets = set()
    for line in Path("Makefile").read_text().splitlines():
        rule = re.match(r"^([\w./-]+(?: +[\w./-]+)*)\s*:(?!=)", line)
        if rule:
            targets.update(rule[1].split())
    return targets


def commands(code):
    for match in re.finditer(r"(?:^|[;&|]\s*|\$ )make\s+([^;&|#]+)", code.strip()):
        args = iter(match[1].split())
        for word in args:
            if word in ("-C", "-f", "--directory"):
                next(args, None)
            elif not word.startswith("-") and not word.isdigit() and "=" not in word:
                yield word


def markdown(text, doc):
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            doc.feed("\n")
            continue
        examples = [line] if fenced else re.findall(r"`([^`]+)`", line)
        for code in examples:
            doc.targets.extend((number, target) for target in commands(code))
        if fenced:
            doc.feed("\n")
            continue
        heading = re.match(r"^#{1,6}\s+(.+)", line)
        if heading:
            title = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", heading[1])
            slug = re.sub(r"[^\w -]", "", title.strip().lower()).replace(" ", "-")
            anchor = slug
            index = 0
            while anchor in doc.anchors:
                index += 1
                anchor = f"{slug}-{index}"
            doc.anchors.add(anchor)
        prose = re.sub(r"`[^`]*`", "", line)
        doc.feed(prose + "\n")
        for link in re.findall(r"\]\(([^)\s]+)", prose):
            doc.links.append((number, link))


def main():
    root = Path.cwd()
    listing = subprocess.check_output(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                                      text=True)
    files = {Path(name) for name in listing.split("\0") if name}
    known = files | {parent for path in files for parent in path.parents}
    documents = {}
    for path in sorted(files):
        site = path.parts[0] == "site" and path.suffix in (".html", ".css")
        if not (path.suffix == ".md" or path.name == "README.txt" or site) or not path.is_file():
            continue
        doc = References()
        documents[path] = doc
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".css":
            for number, line in enumerate(text.splitlines(), 1):
                for url in re.findall(r"url\(\s*['\"]?([^\s)'\"]+)", line):
                    doc.links.append((number, url))
        elif path.name == "README.txt":
            for number, line in enumerate(text.splitlines(), 1):
                for target in re.findall(r"(?:^\s*|\b[Rr]un )make ([\w-]+)", line):
                    doc.targets.append((number, target))
        elif path.suffix == ".md":
            markdown(text, doc)
        else:
            doc.feed(text)

    targets = make_targets()
    errors = []
    for source, doc in documents.items():
        for line, target_name in doc.targets:
            if target_name not in targets:
                errors.append(f"{source}:{line}: unknown make target {target_name}")
        for line, url in doc.links:
            parts = urlsplit(url)
            if parts.scheme or parts.netloc:
                continue
            name = unquote(parts.path)
            base = root / "site" if source.parts[0] == "site" and source.suffix != ".md" else root
            parent = base if name.startswith("/") else root / source.parent
            dest = (parent / name.lstrip("/")).resolve() if name else root / source
            if (not dest.is_relative_to(base) or not dest.exists()
                    or dest.relative_to(root) not in known):
                errors.append(f"{source}:{line}: missing path {url}")
                continue
            target = dest.relative_to(root)
            if parts.fragment and target in documents and unquote(parts.fragment) not in documents[target].anchors:
                errors.append(f"{source}:{line}: missing anchor {url}")
    if errors:
        sys.exit("\n".join(errors))
    print(f"Checked {len(documents)} documents")


if __name__ == "__main__":
    main()
