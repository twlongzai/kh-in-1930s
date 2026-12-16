#!/usr/bin/env python3
"""Survey possible one-frame flashes in consecutive UHD PNG frames as JSON.
Raw frames remain unchanged. Requires ffmpeg on PATH and numpy. Coordinates start at the upper left.
Candidates require visual review, especially at occlusions or rapid motion.
First/last two frames of each scanned range are not scored.
"""
import argparse
from tempfile import TemporaryDirectory
from PIL import Image, ImageDraw
from types import SimpleNamespace
import json
from pathlib import Path
import subprocess

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
CUTS=(193,385,553,745,865,985,1129,1273)
WIDTH, HEIGHT = 1920, 1080  # 3840 by 2160 downsampled by two
CELL = 4  # each value describes 8 by 8 original pixels
RADIUS = 5  # compare peak changes up to 40 original pixels away
HALF_PATCH = 7  # patch width 28 original pixels
SEARCH = 21  # allow 42 original pixels of motion per frame
NEAR = 45
windows = np.lib.stride_tricks.sliding_window_view


def peak_map(a, b, c):
    # Retain the part of B brighter (or darker) than both neighbors.
    d = np.maximum(0, np.maximum(b - np.maximum(a, c), np.minimum(a, c) - b))
    return d.reshape(HEIGHT // CELL, CELL, WIDTH // CELL, CELL).mean(axis=(1, 3))


def patch_error(previous, current, following, y, x):
    # Ignore repeated shapes displaced by camera motion. Use alternate samples.
    s = HALF_PATCH
    patch = current[y-s:y+s:2, x-s:x+s:2]

    def best(img):
        radius = s + SEARCH
        search = img[max(0, y-radius):y+radius, max(0, x-radius):x+radius]
        samples = windows(search, (s*2, s*2))[:, :, ::2, ::2]
        return np.abs(samples - patch).mean(axis=(2, 3)).min()

    return float(min(best(previous), best(following)))


def candidates(previous, current, following, left, mid, right, args):
    ys, xs = np.where(mid > args.min_change)
    if not len(ys):
        return []
    peaks = np.maximum(left, right)
    area = RADIUS*2 + 1
    background = windows(np.pad(peaks, RADIUS, mode="edge"), (area, area))
    baseline = background[ys, xs].max(axis=(1, 2))
    score = mid[ys, xs] - baseline*args.min_isolation
    hits = []
    for index in np.argsort(score)[::-1]:
        if score[index] < 0:
            break
        row, col = int(ys[index]), int(xs[index])
        y, x = row*CELL + CELL//2, col*CELL + CELL//2
        if min(x, y, WIDTH-x, HEIGHT-y) < HALF_PATCH:
            continue
        if any((2*x-h["x"])**2 + (2*y-h["y"])**2 < NEAR**2 for h in hits):
            continue
        error = patch_error(previous, current, following, y, x)
        if error < args.min_patch:
            continue
        hits.append(dict(x=2*x, y=2*y, change=round(float(mid[row, col]), 3),
                         adjacent=round(float(baseline[index]), 3),
                         residual=round(error, 3)))
        if len(hits) >= args.max_hits:
            break
    return hits


def scan(args):
    count = args.last - args.first + 1
    if count < 5:
        raise ValueError("Scan at least five frames")
    for number in range(args.first, args.last+1):
        path = args.frames / f"{number:04d}.png"
        if not path.is_file():
            raise FileNotFoundError(path)
    # ffmpeg's image2 reader can look beyond the requested interval
    # before the trim filter sees it. Limit the directory to those files
    # to keep a partial review independent of adjacent ranges.
    with TemporaryDirectory(prefix="takao-frames-") as temp:
        source=Path(temp)
        for number in range(args.first,args.last+1):
            name=f"{number:04d}.png"
            (source/name).symlink_to((args.frames/name).resolve(strict=True))
        command = ["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error", "-xerror",
                   "-threads", "2", "-framerate", "24", "-start_number", str(args.first),
                   "-i", str(source / "%04d.png"),
                   "-vf", f"trim=end_frame={count},crop=3840:2160:0:0,scale=1920:1080:flags=area,format=gray",
                   "-frames:v", str(count), "-f", "rawvideo", "-pix_fmt", "gray", "-"]
        hits = {}
        old = prev = now = left = mid = None
        cuts = {n for first in args.cut for n in (first-1, first)}
        with subprocess.Popen(command, stdout=subprocess.PIPE) as proc:
            for number in range(args.first, args.last+1):
                raw = proc.stdout.read(WIDTH*HEIGHT)
                if len(raw) != WIDTH*HEIGHT:
                    raise RuntimeError(f"Incomplete frame {number}")
                future = np.frombuffer(raw, dtype=np.uint8).reshape(HEIGHT, WIDTH).astype(np.int16)
                if prev is not None:
                    right = peak_map(prev, now, future)
                    target = number - 2
                    if left is not None and target not in cuts:
                        rows = candidates(old, prev, now, left, mid, right, args)
                        if rows:
                            hits[f"{target:04d}"] = rows
                    left, mid = mid, right
                old, prev, now = prev, now, future
            if proc.wait():
                raise RuntimeError("ffmpeg failed to read all frames")
    return dict(input=args.frames.name, frame_range=[args.first, args.last],
                scored_range=[args.first+2, args.last-2], cut_starts=args.cut,
                settings=dict(min_change=args.min_change, min_isolation=args.min_isolation,
                              min_patch=args.min_patch, max_hits=args.max_hits,
                              cell_pixels=2*CELL, neighborhood_pixels=2*CELL*RADIUS,
                              patch_pixels=4*HALF_PATCH, search_pixels=2*SEARCH,
                              suppression_pixels=NEAR), candidates=hits)



def triplets(directory, out, report):
    """Copy native pixel crops, without magnifying or retouching the source."""
    entries = [(int(frame), item) for frame, items in report["candidates"].items() for item in items]
    pages = []
    w,h = 240,164
    for page, base in enumerate(range(0,len(entries),8),1):
        rows = entries[base:base+8]
        sheet = Image.new("RGB", (3*w+8, (h+24)*len(rows)), (20,21,24))
        draw = ImageDraw.Draw(sheet)
        for row,(f,hit) in enumerate(rows):
            x0 = max(0,min(3840-w,hit["x"]-w//2))
            y0 = max(0,min(2160-h,hit["y"]-h//2))
            y = row*(h+24)
            for col,n in enumerate((f-1,f,f+1)):
                x = col*(w+4)
                draw.text((x+5,y+4), f"{n:04d}   ({hit['x']}, {hit['y']})",
                          fill=(255,218,135) if n==f else (212,213,216))
                with Image.open(directory / f"{n:04d}.png") as frame:
                    assert frame.size == (3840,2160)
                    sheet.paste(frame.crop((x0,y0,x0+w,y0+h)), (x,y+22))
        name = f"triplets-{page:02d}.png"
        sheet.save(out / name)
        pages.append(name)
    return pages


def analyse(directory, first, last, output):
    if not 1 <= first <= last <= 1440:
        raise ValueError("Expected an inclusive range within 1..1440")
    args=SimpleNamespace(frames=directory, first=first,last=last,
                         cut=[f for f in CUTS if first <= f <= last],
                         min_change=38.,min_isolation=2.6,min_patch=15.,max_hits=3)
    report=scan(args)
    ignored={k for start in args.cut for k in (start-1,start)}
    report["scored_frames"]=sum(i not in ignored for i in range(first+2,last-1))
    report["review_required"]=bool(report["candidates"])
    output.mkdir(parents=True,exist_ok=True)
    report["triplets"]=triplets(directory,output,report)
    for old in output.glob("triplets-[0-9][0-9]*.png"):
        if old.name not in report["triplets"] and old.stem[9:].isdigit():
            old.unlink()
    (output/"report.json").write_text(json.dumps(report, indent=2)+"\n")
    return report


if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frames",type=Path,default=ROOT/"frames")
    ap.add_argument("--output",type=Path,default=ROOT/"checks/continuity")
    ap.add_argument("--first",type=int,default=1)
    ap.add_argument("--last",type=int,default=1440)
    options=ap.parse_args()
    report=analyse(options.frames,options.first,options.last,options.output)
    print(report["scored_frames"],"scored centres. Review the following candidates in context.")
    print(json.dumps(report["candidates"], indent=2))
    print(len(report["triplets"]),"sheets in",options.output)
