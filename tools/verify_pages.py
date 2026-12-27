"""Compare the public Pages responses with the local handbook build."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import time
from urllib.parse import quote, unquote, urlsplit

from build_handbook import OUTPUT
from check_docs import References

BASE = "https://xyztomi.github.io/system-85/"


def targets(root: Path) -> set[str]:
    paths = {"", "index.html", "search.json"}
    for page in root.glob("*.html"):
        if page.name != "404.html":
            paths.add(page.name)
        refs = References()
        refs.feed(page.read_text())
        for _, link in refs.links:
            url = urlsplit(link)
            path = Path(unquote(url.path))
            if not url.scheme and not url.netloc and path.parts[:1] == ("assets",) and ".." not in path.parts:
                paths.add(path.as_posix())
    # Search workers are loaded from JavaScript rather than the HTML.
    for worker in (root / "assets/javascripts/workers").glob("*.js"):
        paths.add(worker.relative_to(root).as_posix())
    return paths


def download(url: str) -> bytes:
    return subprocess.check_output(["curl", "-fsSL", "--max-time", "20", "--proto", "=https", url],
                                   stderr=subprocess.PIPE)


def verify(path: str, root: Path = OUTPUT, fetch=download, pause=time.sleep) -> str | None:
    expected = (root / (path or "index.html")).read_bytes()
    url = BASE + quote(path)
    digest = hashlib.sha256(expected).hexdigest()[:12]
    reason = ""
    for attempt in range(4):
        if attempt:
            pause(2 ** attempt)
        try:
            data = fetch(url if not attempt else f"{url}?build={digest}&retry={attempt}")
            if data == expected or (path == "search.json" and json.loads(data) == json.loads(expected)):
                return None
            reason = f"content differs (expected {digest}, got {hashlib.sha256(data).hexdigest()[:12]})"
        except subprocess.CalledProcessError as exc:
            reason = exc.stderr.decode(errors="replace").strip() if exc.stderr else str(exc)
        except (ValueError, OSError) as exc:
            reason = str(exc)
    return f"{url} — {reason}"


def main():
    paths = sorted(targets(OUTPUT))
    with ThreadPoolExecutor(max_workers=3) as pool:
        failures = [error for error in pool.map(verify, paths) if error]
    print(f"Live Pages checks: {len(paths)} URLs, {len(failures)} failures")
    if failures:
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main()
