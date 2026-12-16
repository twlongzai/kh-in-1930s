"""Cross-check every production frame in another Cycles run before encoding.

Use the same .blend and render settings. Render descending frames in small,
disposable batches. Recheck all suspect frames of a batch in a fresh process,
and compare against original-camera proofs rendered outside the film pipeline.
Never copy from the comparison run, mix pixels or re-save a rendered file.
"""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import uuid

import numpy as np
from PIL import Image, ImageChops

from production import SAMPLES, binary, frames, logs, missing, root, scene

IDS = tuple(range(1, 1441))
SIZE = (3840, 2160)
REPORT = logs / "film-repeat.json"
SOURCES = ("queued_blender.py", "blender_load.py", "common.py", "production.py", "render.py", "render_settings.json", "film_repeat.py")
GROUP = 48


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    require(path.is_file() and not path.is_symlink(), f"Expected a regular file: {path}")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def references(scene_hash):
    """Bind any independent original-camera proofs to this production.

    A full rebuild supplies both sets. Manual renders from a packed scene can
    start without proofs. Technical grip crops do not use the film camera.
    """
    checks = root / "checks"
    require(not checks.is_symlink(), "Linked check directory")
    result = {}
    for name in ("film", "lift"):
        folder = checks / name
        record = folder / "review.json"
        require(not folder.is_symlink() and not record.is_symlink(), "Linked review")
        if not folder.exists():
            continue
        data = json.loads(record.read_text())
        require(data["scene_sha256"] == scene_hash, f"UHD proofs from a different scene: {name}")
        require(data["resolution"] == list(SIZE) and data["samples"] == SAMPLES,
                f"UHD proof settings differ: {name}")
        for view in data["frames"]:
            n = view["frame"]
            require(n in IDS and str(n) not in result, f"Invalid or repeated UHD proof: {n}")
            result[str(n)] = dict(folder=name, sha256=sha(folder / f"{n:04d}.png"))
    return result


def manifest():
    actual = json.loads((logs / "production.json").read_text())
    expected = dict(scene=scene.name, sha256=sha(scene), samples=SAMPLES,
                    resolution=list(SIZE), fps=24, frame_count=len(IDS))
    require(all(actual.get(k) == v for k, v in expected.items()), "Scene or render settings changed")
    require(not frames.is_symlink() and not missing(), "Incomplete or linked frame directory")
    return dict(production=expected, scripts={name: sha(root / "src" / name) for name in SOURCES},
                references=references(expected["sha256"]))


def agrees(counts):
    return counts["above_8"] < 128 and counts["above_16"] < 8 and counts["above_32"] < 2


def difference(left, right, n):
    require(not left.samefile(right), f"Repeated file for {n}")
    with Image.open(left) as a, Image.open(right) as b:
        for image in (a, b):
            require(image.format == "PNG" and image.size == SIZE and image.mode == "RGB"
                    and int(image.info["Frame"]) == n
                    and int(image.info["cycles.ViewLayer.samples"]) == SAMPLES
                    and Path(image.info["File"]).name == scene.name, f"Unexpected input at frame {n}")
        delta = np.asarray(ImageChops.difference(a, b)).max(axis=2)
    y, x = np.unravel_index(delta.argmax(), delta.shape)
    result = dict(peak=int(delta[y, x]), xy=[int(x), int(y)])
    for threshold in (8, 16, 32):
        result[f"above_{threshold}"] = int(np.count_nonzero(delta > threshold))
    if not agrees(result):
        ys, xs = np.where(delta > 8)
        result["bounds"] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    return result


def select(first, repeat, n, fresh, pair=None):
    if pair is None:
        pair = difference(first, repeat, n)
    row = dict(pair=pair, first=sha(first), repeat=sha(repeat))
    selected = first
    if not agrees(pair):
        solo = fresh()
        row.update(single=sha(solo), single_first=difference(solo, first, n),
                   single_repeat=difference(solo, repeat, n))
        if not agrees(row["single_first"]):
            if not agrees(row["single_repeat"]):
                again = fresh()
                row.update(again=sha(again), single_again=difference(solo, again, n))
                require(agrees(row["single_again"]), f"No stable render for {n}")
            selected = solo
    row["sha256"] = row["first"] if selected == first else row["single"]
    validate(row, n)
    return selected, row


def validate(row, n):
    message = f"Invalid repeat record for {n}"

    def matching(key):
        counts = row[key]
        x, y = counts["xy"]
        require(0 <= x < SIZE[0] and 0 <= y < SIZE[1] and 0 <= counts["peak"] <= 255, message)
        require(0 <= counts["above_32"] <= counts["above_16"] <= counts["above_8"] <= SIZE[0]*SIZE[1], message)
        for threshold in (8, 16, 32):
            require((counts[f"above_{threshold}"] > 0) == (counts["peak"] > threshold), message)
        if not agrees(counts):
            x1, y1, x2, y2 = counts["bounds"]
            require(0 <= x1 <= x <= x2 < SIZE[0] and 0 <= y1 <= y <= y2 < SIZE[1], message)
        return agrees(counts)

    chosen = "first"
    digests = {"first", "repeat"}
    metrics = {"pair"}
    if not matching("pair"):
        digests.add("single")
        metrics.update(("single_first", "single_repeat"))
        primary, other = matching("single_first"), matching("single_repeat")
        if not primary:
            chosen = "single"
            if not other:
                digests.add("again")
                metrics.add("single_again")
                require(matching("single_again"), message)
    require(set(row) == digests | metrics | {"sha256"}, message)
    require(all(re.fullmatch("[a-f0-9]{64}", row[k]) for k in digests), message)
    require(row["sha256"] == row[chosen], message)


def load(signature):
    if not REPORT.exists():
        return {}
    require(not REPORT.is_symlink(), "Linked film report")
    data = json.loads(REPORT.read_text())
    rows = data.pop("frames")
    require(data == signature, "Repeat check belongs to other inputs")
    require(set(rows) <= {str(n) for n in IDS}, "Unexpected frame in report")
    for k, row in rows.items():
        validate(row, int(k))
    return rows


def persist(signature, rows):
    temp = REPORT.with_name(uuid.uuid4().hex + ".tmp")
    with temp.open("x") as stream:
        json.dump(dict(**signature, frames=rows), stream, indent=2)
        stream.write("\n")
    temp.replace(REPORT)


def pending(rows):
    return [n for n in IDS if str(n) not in rows
            or sha(frames / f"{n:04d}.png") != rows[str(n)]["sha256"]]


def verify():
    signature = manifest()
    rows = load(signature)
    todo = pending(rows)
    require(not todo, f"Missing or changed frames in film repeat check: {todo[:12]}")
    print("Independent UHD proofs:", len(signature.get("references", {})), flush=True)
    singles = sorted(int(k) for k, row in rows.items() if "single" in row)
    changed = sorted(int(k) for k, row in rows.items() if row["sha256"] != row["first"])
    print("PASS", len(rows), "repeat comparisons. Isolated:", singles, "Replaced:", changed, flush=True)


def render(folder, ids, log):
    folder.mkdir(parents=True)
    command = [binary, "-b", "--factory-startup", "--disable-autoexec", str(scene),
               "--python-exit-code", "1", "-P", str(root / "src/render.py"), "--",
               str(folder.relative_to(root)), str(SAMPLES), *(f"{n}-{n}" for n in ids)]
    with log.open("a") as stream:
        offset = stream.tell()
        print(datetime.now().isoformat(), " ".join(command), file=stream, flush=True)
        subprocess.run(command, cwd=root, stdout=stream, stderr=subprocess.STDOUT, check=True)
    with log.open() as stream:
        stream.seek(offset)
        text = stream.read()
    devices = [line for line in text.splitlines() if line.startswith("DEVICE ")]
    require(any(line.endswith(" CPU False") for line in devices)
            and any(line.endswith(" METAL True") for line in devices)
            and not any(line.endswith(" True") and not line.endswith(" METAL True")
                        for line in devices), f"Expected a Metal-only run in {log}")
    saved = [int(s) for s in re.findall(r"Saved: .*?/frames/(\d{4})\.png", text)]
    require(saved == ids, f"Unexpected render order in {log}: {saved}")
    require({p.name for p in folder.iterdir()} == {f"{n:04d}.png" for n in ids},
            f"Wrong frame list in {folder}")


def compare_group(scratch, batch, rows, signature):
    comparison = scratch / "frames"
    render(comparison, batch, logs / "repeat-worker.log")
    differences, initial = {}, {}
    for n in batch:
        filename = f"{n:04d}.png"
        initial[n] = sha(frames / filename)
        differences[n] = difference(frames / filename, comparison / filename, n)
    # A single missing mesh can affect a whole shot. Start a third Blender
    # process for just the disagreeing times, in ascending order. This also
    # limits the cost of a persistent omission to one extra pass of the group.
    suspects = sorted(n for n in batch if not agrees(differences[n]))
    confirmation = scratch / "confirmation" / "frames"
    if suspects:
        render(confirmation, suspects, logs / "cycles-isolated.log")

    chosen = {}
    for n in batch:
        first = frames / f"{n:04d}.png"

        def retries():
            yield confirmation / first.name
            # A fourth, single-frame check is needed only if the first three
            # results all differ. A failure leaves this group unmodified.
            folder = scratch / ("single-" + uuid.uuid4().hex) / "frames"
            render(folder, [n], logs / "cycles-isolated.log")
            yield folder / first.name

        selected, row = select(first, comparison / first.name, n, retries().__next__, differences[n])
        require(initial[n] == row["first"], f"Production frame changed during review: {n}")
        ref = signature.get("references", {}).get(str(n))
        if ref:
            proof = root / "checks" / ref["folder"] / first.name
            require(sha(proof) == ref["sha256"], f"Changed UHD proof at frame {n}")
            excess = difference(selected, proof, n)
            require(agrees(excess), f"Independent UHD proof disagrees at frame {n}: {excess}")
        if "single" in row:
            print("Isolated", n, row["pair"], "replace", selected != first, flush=True)
        rows[str(n)] = row
        if selected != first:
            chosen[first] = (selected, row)

    # Do not replace anything until every frame of this group is stable.
    for first, (solo, row) in chosen.items():
        require(sha(first) == row["first"] and sha(solo) == row["sha256"], "Files changed during review")
    for first, (solo, _) in chosen.items():
        solo.replace(first)
    persist(signature, rows)
    shutil.rmtree(scratch)


def run():
    signature = manifest()
    rows = load(signature)
    todo = list(reversed(pending(rows)))
    checks = root / "checks"
    require(not checks.is_symlink(), "Linked check directory")
    print(len(todo), "frames to verify", flush=True)
    for i in range(0, len(todo), GROUP):
        batch = todo[i:i+GROUP]
        scratch = checks / ("film-" + uuid.uuid4().hex)
        scratch.mkdir(parents=True)
        print("Rendering repeat", batch[0], "to", batch[-1], scratch, flush=True)
        compare_group(scratch, batch, rows, signature)
        print(len(todo)-i-len(batch), "remaining", flush=True)
    verify()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="verify existing records without rendering")
    args = parser.parse_args()
    if args.verify:
        verify()
    else:
        run()
