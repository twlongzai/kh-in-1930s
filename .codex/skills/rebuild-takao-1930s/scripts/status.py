#!/usr/bin/env python3
"""Inspect the current Takao batch without writing files or starting Blender."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
from stage import STAMP, verify_scene


def ranges(numbers):
    """Report every gap, including single frames between completed runs."""
    result = []
    for n in sorted(numbers):
        if result and n == result[-1][1] + 1:
            result[-1][1] = n
        else:
            result.append([n, n])
    return ", ".join(str(a) if a == b else f"{a}–{b}" for a, b in result) or "無"


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_devices(logs, present):
    """Match each reported save to a Metal run, even in appended worker logs."""
    saved = set()
    workers = sorted(logs.glob("cycles-*.log"))
    if not workers:
        raise SystemExit("缺少 logs/cycles-*.log，無法確認渲染裝置")
    for log in workers:
        runs = re.split(r"(?m)^(?=\d{4}-\d\d-\d\dT.* -- (?:[^ ]+/)?frames )", log.read_text())
        for run in runs:
            devices = [s for s in run.splitlines() if s.startswith("DEVICE ")]
            ids = re.findall(r"Saved: .*?/frames/(\d{4})\.png", run)
            if not ids and not devices:
                continue
            if (not any(d.endswith(" METAL True") for d in devices)
                    or not any(d.endswith(" CPU False") for d in devices)
                    or any(d.endswith(" True") and not d.endswith(" METAL True") for d in devices)):
                raise SystemExit(f"{log} 無法確認僅使用 Metal，請核對該次渲染")
            saved.update(map(int, ids))
    missing = present - saved
    if missing:
        raise SystemExit(f"缺少 Metal 寫入紀錄的影格 {ranges(missing)}")
    print(f"{len(workers)} 份裝置紀錄，涵蓋 {len(present)} 格", flush=True)


def check_png(path):
    from PIL import Image
    try:
        with Image.open(path) as im:
            im.verify()  # PNG chunk CRCs, including IDAT
        with Image.open(path) as im:
            im.load()    # also require a decodable pixel stream
    except (ValueError, SyntaxError, OSError) as exc:
        raise SystemExit(f"{path.name} 完整性檢查失敗，{exc}") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--movie", action="store_true",
                        help="also compare the existing MP4 with the last successful movie log")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check-resume", action="store_true",
                       help="verify all existing frames in an interrupted batch")
    modes.add_argument("--ready", action="store_true",
                       help="require and verify all 1440 frames before encoding")
    args = parser.parse_args()
    root = Path.cwd()
    if not (root / "src/production.py").is_file():
        parser.error("請在含 src/production.py 的批次根目錄執行")
    sys.path.insert(0, str(root / "src"))
    from production import frames, logs, missing, scene, SAMPLES

    if not scene.is_file():
        parser.error(f"尚未建立正式場景 {scene}")
    ids = set(range(1, 1441))
    pending = set(missing())
    present = ids - pending
    print(f"{len(pending)} pending, {len(present)}/1440 外觀完整，待補格號 {ranges(pending)}", flush=True)
    expected = {f"{n:04}.png" for n in ids}
    unexpected = [p.name for p in frames.glob("*.png") if p.name not in expected or p.is_symlink()]
    if frames.is_symlink() or unexpected:
        parser.error(f"影格目錄有連結或額外檔案 {unexpected[:12]}")
    try:
        digest = verify_scene(root)
    except (KeyError, ValueError, OSError) as exc:
        parser.error(str(exc))
    print("批次", root, flush=True)
    if (root / STAMP).exists():
        print("封裝來源", json.loads((root / STAMP).read_text())["source"], flush=True)
    print("場景 SHA-256", digest, flush=True)
    index = logs / "production.json"
    if not index.exists():
        if any(frames.glob("*.png")) or args.ready or args.check_resume or args.movie:
            parser.error("缺少 logs/production.json，無法確認影格來源")
        print("尚未建立渲染批次")
        return
    need = dict(scene=scene.name, sha256=digest, samples=SAMPLES,
                resolution=[3840, 2160], fps=24, frame_count=1440)
    meta = json.loads(index.read_text())
    bad = [k for k, value in need.items() if meta.get(k) != value]
    if bad:
        parser.error(f"批次不符 {bad}")
    print("清單與場景相符", flush=True)
    if args.movie:
        movie = root / "outputs/Takao-1930-4K.mp4"
        report = logs / "movie.log"
        if not movie.is_file() or not report.is_file():
            parser.error("缺少成片或 logs/movie.log，無法核對影片雜湊")
        lines = report.read_text().strip().splitlines()
        if len(lines) < 2 or lines[-1] != "PASS":
            parser.error("logs/movie.log 最後一次驗證未通過")
        actual = sha256(movie)
        if lines[-2].split() != ["sha256", actual]:
            parser.error(f"影片雜湊與 logs/movie.log 不符，實測為 {actual}")
        print("紀錄與影片相符", actual, flush=True)
    if not (args.check_resume or args.ready):
        print("僅查進度，未查影格內容與裝置")
        return
    if args.ready and pending:
        parser.error("仍有缺格或未寫完的影格，不能編碼")
    if not present:
        parser.error("沒有可驗證的完整影格")
    unfinished = sorted(n for n in pending if (frames / f"{n:04}.png").exists())
    if unfinished:
        parser.error(f"請在渲染停止後檢查未寫完的檔案 {unfinished[:12]}")
    check_devices(logs, present)
    result = subprocess.run([sys.executable, "-B", "-E", "tests/movie.py", "--partial"])
    if result.returncode:
        parser.error("影格中繼資料或裝置檢查失敗，請查閱上方訊息")
    with ThreadPoolExecutor(max_workers=4) as pool:
        checks = pool.map(check_png, (frames / f"{n:04}.png" for n in sorted(present)))
        for count, _ in enumerate(checks, 1):
            if count % 240 == 0:
                print(f"已解碼 {count}/{len(present)} 格", flush=True)
    if set(missing()) != pending:
        parser.error("檢查期間影格狀態已變，請等渲染停止後重查")
    print(f"PASS 已核對 {len(present)} 格的中繼資料、PNG 校驗碼及像素解碼")


if __name__ == "__main__":
    main()
