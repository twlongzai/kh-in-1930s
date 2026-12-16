#!/usr/bin/env python3
"""Check a set of completed previews against the current packed batch, read-only."""
import argparse
import json
import math
from pathlib import Path
import re
from PIL import Image
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "src"))
from port_views import PORT, view as port_view
from production import settings as render_settings
from stage import digest as file_hash, verify_scene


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


def agrees(counts):
    # Ignore single noisy pixels. Also catch a coherent change at a silhouette.
    return counts["above_16"] < 8 and counts["above_8"] < 128


def check_repeat(summary, manifest):
    check(summary["scene_sha256"] == manifest["scene_sha256"], "Changed repeat scene")
    check(summary["views"].keys() == manifest["views"].keys(), "Incomplete portrait checks")
    for key, entry in summary["views"].items():
        check(entry["sha256"] == manifest["views"][key]["sha256"], f"Changed selection for {key}")
        checks = [entry["pair"]]
        if entry["isolated"]:
            checks.extend((entry["single_first"], entry["single_second"]))
            check(not agrees(entry["pair"]), f"Unexpected separate capture for {key}")
            if not any(map(agrees, checks)):
                checks.append(entry["single_repeat"])
        for counts in checks:
            check(0 <= counts["above_16"] <= counts["above_8"] and agrees(counts) == counts["agrees"],
                  f"Inconsistent pixel counts for {key}")
        check(any(map(agrees, checks)), f"Unstable portrait {key}")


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
            portrait = re.fullmatch(r"(farmer|worker|assistant|merchant|porter|rail|teacher|gentry|colleague|official|dockporter|sugar|lady|laborer|student|vendor|client|broker|clerk|west)-(\d{4})", view)
            if portrait:
                frame = int(portrait[2])
                first, last, actor, size, lens = {
                    "farmer": (193, 384, 66, [800, 960], 84),
                    "worker": (193, 384, 67, [800, 960], 84),
                    "assistant": (193, 384, 69, [800, 960], 84),
                    "merchant": (193, 384, 70, [800, 960], 84),
                    "porter": (193, 384, 72, [800, 960], 84),
                    "rail": (193, 384, 75, [800, 960], 84),
                    "teacher": (553, 744, 138, [800, 960], 84),
                    "gentry": (553, 744, 140, [800, 960], 84),
                    "colleague": (745, 864, 172, [800, 960], 84),
                    "official": (745, 864, 173, [800, 960], 84),
                    "dockporter": (985, 1128, 235, [800, 960], 74),
                    "sugar": (193, 384, 68, [800, 960], 84),
                    "lady": (193, 384, 71, [800, 960], 84),
                    "laborer": (385, 552, 83, [800, 960], 84),
                    "student": (553, 744, 143, [800, 960], 84),
                    "vendor": (553, 744, 146, [800, 960], 84),
                    "client": (193, 384, 73, [800, 960], 84),
                    "broker": (193, 384, 74, [800, 960], 84),
                    "clerk": (553, 744, 141, [800, 960], 84),
                    "west": (985, 1128, 202, [768, 768], 95),
                }[portrait[1]]
                check(first <= frame <= last
                      and settings["frame"] == frame and settings["actor"] == actor
                      and settings["projection"] == "PERSP" and settings["size"] == size
                      and settings["lens_mm"] == lens
                      and samples == render_settings["portrait_samples"], f"Wrong portrait: {view}")
                matrix(settings)
                proof(view + ".png", frame, size)
                check(file_hash(folder / (view + ".png")) == settings["sha256"], f"Changed: {view}")
                continue
            check(file_hash(folder / (view + ".png")) == settings["sha256"], f"Changed: {view}")
            if view in PORT:
                pos, target, lens = port_view(view)
                matrix(settings)
                mat = settings["matrix_world"]
                actual = [r[3] for r in mat[:3]]
                aim = [-r[2] for r in mat[:3]]
                direction = [(b-a)/math.dist(pos, target) for a, b in zip(pos, target)]
                check(settings["projection"] == "PERSP" and settings["frame"] == 97
                      and settings["size"] == [1744, 980] and math.dist(actual, pos) < 0.0001
                      and math.dist(aim, direction) < 0.00001 and abs(settings["lens_mm"]-lens) < 0.0001,
                      f"Wrong inspection camera: {view}")
                proof(view + ".png", 97, (1744, 980))
                continue
            check(view in ("east", "west", "carry", "feet", "blocks", "roofs"), "Unknown view")
            overhead = view in ("blocks", "roofs")
            size = [3840, 2160] if overhead else [1440, 1080]
            frame = 97 if overhead else 1052
            if view == "blocks":
                check(settings["field_m"] == 398., f"Wrong scale: {view}")
            else:
                check(settings["lens_mm"] == (42. if overhead else 68.), f"Wrong lens: {view}")
            check(settings["projection"] == ("ORTHO" if view == "blocks" else "PERSP")
                  and settings["size"] == size and settings["frame"] == frame, f"Wrong camera: {view}")
            matrix(settings)
            proof(view + ".png", frame, size)
    else:
        frames = [v["frame"] for v in data["frames"]]
        ids = list(map(int, (folder / "frames.txt").read_text().splitlines()))
        check(frames and ids == frames and len(set(ids)) == len(ids), f"Frame order mismatch: {name}")
        check(data["resolution"] == [3840, 2160], "Expected original UHD views")
        if data["grips"]:
            grip = data["grip_camera"]
            check(grip["resolution"] == [1408, 480] and not grip["motion_blur"] and not grip["dof"],
                  "Expected sharp grip views at 1408 × 480")
            names = [f"{f:04}-{side}.png" for f in frames for side in ("left", "right")]
            check([v["file"] for v in grip["views"]] == names, "Check both ends of the crate in frame order")
            for v in grip["views"]:
                matrix(v)
                held = 1007 <= int(v["file"][:4]) <= 1112
                check(v["mode"] == ("grip" if held else "release")
                      and v["lens_mm"] == (50 if held else 34)
                      and abs(v["clip_start"] - (.81 if held else .03)) < 1.e-5,
                      f"Wrong grip camera at {v['file']}")
        for item in data["frames"]:
            f = item["frame"]
            check(1 <= f <= 1440 and item["lens_mm"] > 0, f"Invalid shot {f}")
            matrix(item)
            proof(f"{f:04}.png", f, data["resolution"])
            if data["grips"]:
                check(985 <= f <= 1128 and not (folder / "details").is_symlink(), "Invalid grip view")
                for side in ("left", "right"):
                    proof(f"details/{f:04}-{side}.png", f, grip["resolution"])
        for sheet in (["all.jpg", "details/grips.jpg"] if data["grips"] else ["all.jpg"]):
            with Image.open(folder / sheet) as im:
                check(im.format == "JPEG", f"Bad sheet {sheet}")
                if sheet == "details/grips.jpg":
                    check(im.size == (2820, 484*len(frames)-4), "Unexpected grip sheet size")
                im.load()
    actual = {str(p.relative_to(folder)) for p in folder.rglob("*.png")}
    check(actual == expected, f"Unexpected or missing proofs: {actual ^ expected}")
    repeat = root / "logs/portrait-repeat.json"
    if name == "portraits" and repeat.exists():
        check(not repeat.is_symlink(), "Linked portrait report")
        check_repeat(json.loads(repeat.read_text()), data)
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
