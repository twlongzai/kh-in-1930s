#!/usr/bin/env python3
"""Check a set of completed previews against the current packed batch, read-only."""
import argparse
import json
import math
from pathlib import Path
import re
from PIL import Image
from stage import verify_scene


def check(condition, message):
    if not condition:
        raise ValueError(message)


def png(path, frame, size, samples):
    check(path.is_file() and not path.is_symlink(), f"Missing or linked file: {path}")
    with Image.open(path) as im:
        check(im.format == "PNG" and im.size == tuple(size), f"Wrong type or dimensions: {path}")
        check(int(im.info["Frame"]) == frame, f"Wrong frame: {path}")
        check(int(im.info["cycles.ViewLayer.samples"]) == samples, f"Wrong samples: {path}")
        im.verify()
    with Image.open(path) as im:
        im.load()


def matrix(view):
    rows = view["matrix_world"]
    check(len(rows) == 4 and all(len(r) == 4 and all(math.isfinite(x) for x in r) for r in rows),
          "Invalid camera matrix")


def inspect(root, name, digest):
    folder = root / "checks" / name
    check(re.fullmatch(r"[A-Za-z0-9_-]+", name) and folder.is_dir()
          and folder.resolve() == folder, f"Expected local checks directory: {name}")
    manifests = [folder / n for n in ("review.json", "inspection.json") if (folder / n).is_file()]
    check(len(manifests) == 1 and not manifests[0].is_symlink(), f"Expected one completed review: {name}")
    data = json.loads(manifests[0].read_text())
    check(data["scene_sha256"] == digest, f"{name} does not match the current scene")
    samples = data["samples"]
    check(isinstance(samples, int) and samples > 0, f"Invalid sample count: {name}")
    expected = set()

    def proof(rel, frame, size):
        expected.add(rel)
        png(folder / rel, frame, size, samples)

    if manifests[0].name == "inspection.json":
        check(data["views"] and not data["motion_blur"] and not data["dof"], "Invalid detail capture")
        for view, settings in data["views"].items():
            check(view in ("east", "west", "carry", "feet", "blocks", "roofs"), "Unknown view")
            overhead = view in ("blocks", "roofs")
            size = [3840, 2160] if overhead else [1440, 1080]
            frame = 97 if overhead else 1052
            check(settings["projection"] == ("ORTHO" if view == "blocks" else "PERSP")
                  and settings["size"] == size and settings["frame"] == frame, f"Wrong camera: {view}")
            matrix(settings)
            proof(view + ".png", frame, size)
    else:
        frames = [v["frame"] for v in data["frames"]]
        ids = list(map(int, (folder / "frames.txt").read_text().splitlines()))
        check(frames and ids == frames and len(set(ids)) == len(ids), f"Frame order mismatch: {name}")
        check(data["resolution"] == [3840, 2160], "Expected original UHD views")
        for item in data["frames"]:
            f = item["frame"]
            check(1 <= f <= 1440 and item["lens_mm"] > 0, f"Invalid shot {f}")
            matrix(item)
            proof(f"{f:04}.png", f, data["resolution"])
            if data["grips"]:
                check(985 <= f <= 1128 and not (folder / "details").is_symlink(), "Invalid grip view")
                for side in ("left", "right"):
                    proof(f"details/{f:04}-{side}.png", f, (704, 240))
        for sheet in (["all.jpg", "details/grips.jpg"] if data["grips"] else ["all.jpg"]):
            with Image.open(folder / sheet) as im:
                check(im.format == "JPEG", f"Bad sheet {sheet}")
                im.load()
    actual = {str(p.relative_to(folder)) for p in folder.rglob("*.png")}
    check(actual == expected, f"Unexpected or missing proofs: {actual ^ expected}")
    print(name, len(expected), "PNG", samples, "spp")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("names", nargs="+", help="directory names under checks")
    args = ap.parse_args()
    root = Path.cwd()
    try:
        digest = verify_scene(root)
        for name in args.names:
            inspect(root, name, digest)
        check(verify_scene(root) == digest, "Scene changed during inspection")
        print("PASS", digest)
    except (KeyError, OSError, ValueError, TypeError, SyntaxError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    main()
