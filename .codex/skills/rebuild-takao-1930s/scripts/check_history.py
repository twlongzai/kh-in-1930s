#!/usr/bin/env python3
"""在批次根目錄唯讀核對史實參考文獻。來源內容與畫面仍需逐項人工比對。"""
import argparse
import ast
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from refresh_links import RELEASES, local_downloads

DOC = Path("refs/史實參考文獻.md")
PROOFS = ("九景預覽.jpg", "步行動作.jpg", "交會動作.jpg", "搬運動作.jpg")
LINK = re.compile(r"\]\(([^)]*)\)")
SECTION = re.compile(r"^### +(\d{2})\s+(.+?)\n(.*?)(?=^#{1,3} |\Z)", re.M | re.S)
NOTE = re.compile(r"^- \*\*(史料|類比|推論與場景設計|推論|場景設計|補查|本次核對)\*\*[ \t　]*(.+)$", re.M)


def timecode(seconds):
    return f"{seconds // 60:02}:{seconds % 60:02}"


def shot_table():
    # Read the project literals without importing its rendering or encoding modules.
    camera = ast.parse(Path("src/camera.py").read_text(encoding="utf-8"))
    proofs = ast.parse(Path("src/proofs.py").read_text(encoding="utf-8"))
    shots, samples = [], []
    for node in camera.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "shots" for t in node.targets):
            shots = ast.literal_eval(node.value)
    for node in ast.walk(proofs):
        if (isinstance(node, ast.Call) and getattr(node.func, "id", None) == "proof"
                and len(node.args) >= 2 and getattr(node.args[0], "value", None) == PROOFS[0]):
            samples = ast.literal_eval(node.args[1])
    if len(shots) != 9 or len(samples) != 9:
        raise ValueError("請核對 src/camera.py 與 src/proofs.py 的九鏡設定")
    rows, cuts, start = [], [], 0
    for (duration, title, *_), sample in zip(shots, samples):
        end = start + duration
        first, last = start * 24 + 1, end * 24
        if not first <= sample <= last:
            raise ValueError(f"第 {sample} 格不在 {title} 的範圍內")
        cuts.append((first, last))
        rows.append((title, f"{timecode(start)}–{timecode(end)}｜{first}–{last} 格", sample))
        start = end
    log = Path("logs/shots.txt")
    if log.exists():
        lines = log.read_text(encoding="utf-8").splitlines()
        if cuts != [tuple(map(int, line.split()[:2])) for line in lines if line.strip()]:
            raise ValueError("logs/shots.txt 與 src/camera.py 的鏡頭區間不符")
    return rows


def local_files(text):
    files = set()
    for url in LINK.findall(text):
        link = urlsplit(url)
        if link.scheme in ("http", "https") and link.hostname:
            continue
        if not link.path and link.fragment and not link.scheme and not link.netloc:
            continue
        path = Path(unquote(link.path))
        target = (DOC.parent / path).resolve()
        if (link.scheme or link.netloc or path.is_absolute()
                or not target.is_relative_to(Path.cwd()) or not target.is_file()):
            raise ValueError(f"文獻連結無效或檔案不在批次內，請核對 {url!r}")
        files.add(target.relative_to(Path.cwd()))
    return files


def has_reference(source):
    # Production files can illustrate a decision but cannot be its sole historical source.
    for url in LINK.findall(source):
        if url.startswith(RELEASES):
            continue
        link = urlsplit(url)
        if link.scheme in ("http", "https") and link.hostname:
            return True
        if link.path:
            path = (DOC.parent / unquote(link.path)).resolve().relative_to(Path.cwd())
            if path.parts[0] not in ("src", "work", "logs", "outputs", "frames", "previews", "checks"):
                return True
    return False


def notes(body):
    # Updating a heading, whitespace or an output link alone is not a review.
    body = local_downloads(body, "../")
    lines = re.sub(r"<!--takao:!?[^>\n]+-->([^\n]*?)<!--/takao-->", r"\1", body)
    lines = re.sub(r"!?\[([^\]]*)\]\(\.\./(?:outputs|frames|logs|checks|work|previews)/[^)]+\)", r"\1", lines)
    return [(label, re.sub(r"\s+", "", value)) for label, value in NOTE.findall(lines)]


def check(args, rows):
    if not DOC.is_file():
        raise ValueError(f"缺少 {DOC}，用 --outline 取得鏡頭表，再逐鏡查證撰寫")
    text = DOC.read_text(encoding="utf-8")
    readme = Path("README.md").read_text(encoding="utf-8")
    if not any(unquote(urlsplit(url).path) == str(DOC) for url in LINK.findall(readme)):
        raise ValueError(f"README.md 缺少指向 {DOC} 的連結")
    files = local_files(text)
    if args.final:
        for name in PROOFS:
            if Path("outputs", name) not in files:
                raise ValueError(f"成片文獻缺少對照圖連結 outputs/{name}")
    sections = SECTION.findall(text)
    if [number for number, _, _ in sections] != [f"{n:02}" for n in range(1, 10)]:
        raise ValueError("請按順序各列一次 ### 01 至 ### 09")
    before = {}
    if args.before:
        if args.before.samefile(DOC):
            raise ValueError("--before 必須指向修改前獨立保存的檔案")
        old = args.before.read_text(encoding="utf-8")
        before = {int(n): notes(body) for n, _, body in SECTION.findall(old)}
        if not before:
            raise ValueError("修改前的檔案沒有鏡號。首次建檔請省略 --before")
    errors, caveats = [], []
    for (number, heading, body), (_, span, sample) in zip(sections, rows):
        suffix = heading.partition("｜")[2]
        if suffix not in (f"{span}｜{kind}第 {sample} 格" for kind in ("圖中", "取樣")):
            errors.append(f"{number} 應為 {span}，取樣第 {sample} 格")
        entries = NOTE.findall(body)
        source = " ".join(value for key, value in entries if key == "史料")
        if "待查" in source or "未隨案附檔" in source:
            caveats.append(number)
        elif not has_reference(source):
            errors.append(f"{number} 缺少史料連結或待查說明")
        if not any(value.strip() for key, value in entries if key in ("推論與場景設計", "推論", "場景設計")):
            errors.append(f"{number} 缺少推論或場景設計")
        if args.before and int(number) in args.shots and notes(body) == before.get(int(number)):
            errors.append(f"{number} 未更新史料、推論、設計或本次核對")
    if errors:
        raise ValueError("\n".join(errors))
    print(f"{DOC} 通過九鏡結構與 {len(files)} 個本機檔案檢查。未連網或判讀史實與畫面。")
    if caveats:
        print("史料待查或未隨案附檔，請保留說明。鏡號", *caveats)
    if args.before:
        print("已比對修改前後的條目，鏡號", *args.shots)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outline", action="store_true", help="只列出建檔用的九鏡標題")
    parser.add_argument("--final", action="store_true", help="要求文獻連回四張成片預覽")
    parser.add_argument("--before", type=Path, help="另存的舊文獻，預設逐一檢查九鏡是否更新")
    parser.add_argument("--shots", type=int, choices=range(1, 10), nargs="+", help="只比對指定鏡號的變更")
    args = parser.parse_args()
    if args.shots and not args.before:
        parser.error("--shots 需搭配 --before")
    if args.outline and (args.before or args.final):
        parser.error("--outline 只列標題，請另行執行檢查")
    args.shots = args.shots or range(1, 10)
    try:
        rows = shot_table()
        if args.outline:
            for n, (title, span, sample) in enumerate(rows, 1):
                print(f"### {n:02}　{title}｜{span}｜取樣第 {sample} 格\n")
        else:
            check(args, rows)
    except (OSError, SyntaxError, TypeError, ValueError) as exc:
        parser.exit(1, f"史實參考文獻檢查失敗，{exc}\n")


if __name__ == "__main__":
    main()
