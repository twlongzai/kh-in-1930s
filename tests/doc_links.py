"""Check documentation targets against Git's tracked paths, even in a full render directory.

Run with python3 -B tests/doc_links.py from a checkout. Reads working copies of
tracked documents. External sites, release assets and anchors need separate checks.
"""
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
# GitHub renders Markdown links relative to their document. Absolute links to
# this project's main branch should pass the same checks as relative links.
MAIN = re.compile(r"^/twlongzai/kh-in-1930s/(?:(?:blob|raw|tree)/)?(?:refs/heads/)?main/(.*)$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
CODE = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)")
DEST = re.compile(r'(?:\]\(\s*|^ {0,3}\[[^\]]+\]:\s*)(?:<([^>]+)>|((?:[^\s()]|\([^()]*\))+))')


class HtmlLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in {"src", "href"} and value and not value.startswith("data:"):
                self.links.append((self.getpos()[0], value))


def prose(text):
    """Mask code examples without shifting line numbers."""
    fence = None
    for line in text.splitlines():
        marker = FENCE.match(line)
        if marker and not fence:
            fence = marker[1]
        elif marker and marker[1].startswith(fence) and not line[marker.end():].strip():
            fence = None
        elif not fence:
            yield CODE.sub("", line)
            continue
        yield ""


def links(doc):
    text = (ROOT / doc).read_text(encoding="utf-8")
    if doc.suffix.lower() in {".md", ".markdown"}:
        lines = list(prose(text))
        for n, line in enumerate(lines, 1):
            for match in DEST.finditer(line):
                yield n, match[1] or match[2]
        text = "\n".join(lines)
    html = HtmlLinks()
    html.feed(text)
    html.close()
    yield from html.links


def target(doc, url):
    parsed = urlsplit(url)
    path = unquote(parsed.path)
    if parsed.hostname in {"github.com", "raw.githubusercontent.com"}:
        main = MAIN.fullmatch(path)
        if not main:
            return None
        path = "/" + main[1]
    elif parsed.scheme == "file":
        raise ValueError("local file URL")
    elif parsed.scheme or parsed.netloc or not path:
        return None
    relative = path.lstrip("/") if path.startswith("/") else doc.parent / path
    return PurePosixPath(posixpath.normpath(relative))


def main():
    names = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    # Path.exists() alone accepts untracked files and case mismatches on macOS.
    files = {PurePosixPath(name) for name in names if name and (ROOT / name).is_file()}
    directories = {parent for path in files for parent in path.parents}
    docs = sorted(path for path in files if path.suffix.lower() in {".md", ".markdown", ".html", ".htm"})
    if not docs:
        raise SystemExit("No tracked documentation found")
    count = errors = 0
    for doc in docs:
        for line, url in links(doc):
            try:
                path = target(doc, url)
            except ValueError as error:
                print(f"{doc}:{line}: {url} ({error})")
                errors += 1
                continue
            if path is None:
                continue
            count += 1
            if path not in files and path not in directories:
                print(f"{doc}:{line}: {url} -> {path} (missing or untracked)")
                errors += 1
    if errors:
        raise SystemExit(f"FAIL {errors} broken targets in {len(docs)} tracked documents")
    print(f"PASS {count} project links in {len(docs)} tracked documents")


if __name__ == "__main__":
    main()
