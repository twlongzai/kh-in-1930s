#!/usr/bin/env python3
"""Keep local output links readable in a working copy until its artifacts exist."""
import argparse
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

LINK = re.compile(r"(!?)\[([^\]\n]+)\]\(([^)\n]+)\)")
PENDING = re.compile(r"<!--takao:(!?)([^>\n]+)-->([^\n]*?)<!--/takao-->")
RELEASES = "https://github.com/twlongzai/kh-in-1930s/releases/"
DOWNLOAD = re.compile(r"\]\(" + re.escape(RELEASES)
                      + r"download/[^/()\s]+/(Takao-1930-4K\.mp4|Takao-1930\.blend)\)")
OUTPUTS = {"outputs", "frames", "checks", "logs", "previews", "work"}
NOTICE = ("> **工作副本**　以下畫面和檢查紀錄描述來源版本。尚未產生的成果暫以文字標示，"
          "請以本副本實際產出為準。")


def local_downloads(text, prefix):
    """Point working copies at their own deliverables, never at a previous release."""
    return DOWNLOAD.sub(r"](" + prefix + r"outputs/\1)", text)


def update(root, staging=False, complete=False):
    """Only change references to generated files, never hide missing historical sources."""
    root = root.resolve()
    docs = [root / "README.md", root / "src/README.md", *sorted((root / "refs").glob("*.md"))]
    for doc in docs:
        if doc.is_symlink() or not doc.resolve().is_relative_to(root):
            raise ValueError(f"Linked document: {doc}")
        if not doc.exists():
            continue
        def target(url):
            link = urlsplit(url)
            if link.scheme or link.netloc or not link.path or Path(link.path).is_absolute():
                return None
            path = (doc.parent / unquote(link.path)).resolve()
            if path.is_relative_to(root) and path != root and path.relative_to(root).parts[0] in OUTPUTS:
                return path
            return None

        def hold(match):
            image, label, url = match.groups()
            path = target(url)
            if path is None or path.exists() or "--" in url or ">" in url:
                return match[0]
            return f"<!--takao:{image}{url}-->{label}<!--/takao-->"

        def restore(match):
            image, url, label = match.groups()
            path = target(url)
            if path is None or not path.exists():
                return match[0]
            return f"{image}[{label}]({url})"

        original = doc.read_text(encoding="utf-8")
        text = PENDING.sub(restore, original)
        if staging:
            text = local_downloads(text, "" if doc.parent == root else "../")
            text = LINK.sub(hold, text).replace("｜圖中第 ", "｜取樣第 ")
            if doc.name in {"README.md", "史實參考文獻.md"} and NOTICE not in text:
                title, _, body = text.partition("\n")
                text = f"{title}\n\n{NOTICE}\n{body}"
        if complete:
            if PENDING.search(text):
                raise ValueError(f"Unresolved output in {doc.relative_to(root)}")
            text = text.replace("\n\n" + NOTICE + "\n", "\n", 1)
        if text != original:
            doc.write_text(text, encoding="utf-8")
        if not staging and not complete and (NOTICE in text or PENDING.search(original)):
            print(doc.relative_to(root), "尚缺", len(PENDING.findall(text)), "處，請核對圖說、狀態與來源版本註記")


if __name__ == "__main__":
    if not Path("src/production.py").is_file():
        raise SystemExit("請在工作副本根目錄執行")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--complete", action="store_true", help="finalize a checked full film and gallery")
    args = parser.parse_args()
    if args.complete:
        if not all(Path("logs", n).is_file() for n in ("gallery.json", "movie.log", "gallery-test.log")):
            parser.error("Complete the movie and gallery checks first")
        record = json.loads(Path("logs/gallery.json").read_text())
        if (record["preview"] or "Takao-1930-4K.mp4" not in record["files"]
                or not Path("logs/movie.log").read_text().rstrip().endswith("PASS")
                or not Path("logs/gallery-test.log").read_text().startswith("PASS ")):
            parser.error("Complete the movie and gallery checks first")
    update(Path.cwd(), complete=args.complete)
