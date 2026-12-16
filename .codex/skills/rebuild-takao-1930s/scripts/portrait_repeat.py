"""Verify technical portraits from two fresh Blender processes before publication."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
from uuid import uuid4

import numpy as np
from PIL import Image

from check_review import agrees, check, inspect
from stage import verify_scene


def difference(left, right):
    """Allow small GPU/denoiser rounding differences, flag local shape changes."""
    with Image.open(left) as a, Image.open(right) as b:
        check(a.size == b.size and a.mode == b.mode == "RGB", "Incompatible portraits")
        delta = np.abs(np.asarray(a, dtype=np.int16) - np.asarray(b)).max(axis=2)
    y, x = np.unravel_index(delta.argmax(), delta.shape)
    strong = int(np.count_nonzero(delta > 16))
    moderate = int(np.count_nonzero(delta > 8))
    result = dict(peak=int(delta[y, x]), xy=[int(x), int(y)], above_16=strong, above_8=moderate)
    result["agrees"] = agrees(result)
    return result


def camera(record):
    return {k: v for k, v in record.items() if k != "sha256"}


def match_views(reference, current, keys):
    check(camera_group(reference) == camera_group(current), "Different capture settings")
    check(set(current["views"]) == set(keys), "Different portrait list")
    for key in keys:
        check(camera(reference["views"][key]) == camera(current["views"][key]),
              f"Changed camera or frame for {key}")


def camera_group(record):
    return {k: v for k, v in record.items() if k != "views"}


def select(first, second, fresh, history):
    history["pair"] = difference(first, second)
    if history["pair"]["agrees"]:
        return first
    # A discrepant image must be reproducible on a new scene load. Select an
    # entire rendered PNG and its own verified record, never composite pixels.
    third = fresh()
    history["single_first"] = difference(third, first)
    history["single_second"] = difference(third, second)
    if not (history["single_first"]["agrees"] or history["single_second"]["agrees"]):
        history["single_repeat"] = difference(third, fresh())
        check(history["single_repeat"]["agrees"], f"Unstable renders for {first.name}")
    return third


def publish(root, args, render):
    checks = root / "checks"
    output = checks / "portraits"
    report = root / "logs/portrait-repeat.json"
    check(checks.is_dir() and not checks.is_symlink(), "Expected a local checks folder")
    check(not output.exists() and not output.is_symlink(), "Preserving existing portraits")
    check(not report.exists() and not report.is_symlink(), "Preserving prior verification")
    scene_hash = verify_scene(root)
    token = "portraits-" + uuid4().hex
    scratch = []
    records = {}

    def capture(arguments):
        folder = checks / f"{token}-{len(scratch)}"
        check(not folder.exists() and not folder.is_symlink(), f"Existing {folder}")
        render(folder.name, arguments)
        inspect(root, folder.name, scene_hash)
        records[folder] = json.loads((folder / "inspection.json").read_text())
        scratch.append(folder)
        return folder

    first = capture(args)
    primary = records[first]
    views = primary["views"]

    def request(names):
        return ["--add", *(f"{views[k]['actor']}:{views[k]['frame']}" for k in names)]

    second = capture(request(reversed(views)))
    match_views(primary, records[second], views)
    chosen, audit = {}, {}
    for key in views:
        name = key + ".png"

        def fresh():
            solo = capture(request([key]))
            match_views(primary, records[solo], [key])
            return solo / name

        entry = audit[key] = {}
        selected = select(first / name, second / name, fresh, entry)
        entry["isolated"] = selected.parent != first
        entry["sha256"] = records[selected.parent]["views"][key]["sha256"]
        chosen[key] = selected
    check(verify_scene(root) == scene_hash, "Scene changed while checking portraits")
    # Only expose the group after checking every file, camera and digest.
    ready = checks / (token + "-selected")
    ready.mkdir()
    manifest = camera_group(primary)
    manifest["views"] = {k: records[p.parent]["views"][k] for k, p in chosen.items()}
    for path in chosen.values():
        shutil.copy2(path, ready / path.name)
    (ready / "inspection.json").write_text(json.dumps(manifest, indent=2) + "\n")
    inspect(root, ready.name, scene_hash)
    with report.open("x") as stream:
        json.dump(dict(scene_sha256=scene_hash, views=audit), stream, indent=2)
        stream.write("\n")
    ready.rename(output)
    inspect(root, output.name, scene_hash)
    for folder in scratch:
        shutil.rmtree(folder)
    print("PASS", len(audit), "repeat views. Isolated:", [k for k, v in audit.items() if v["isolated"]])


if __name__ == "__main__":
    blender = os.environ.get("BLENDER", str(Path.cwd() / "src/queued_blender.py"))

    def run(folder, arguments):
        subprocess.run([blender, "-b", "--factory-startup", "--disable-autoexec",
                        "outputs/Takao-1930.blend", "--python-exit-code", "1",
                        "-P", "src/portrait_views.py", "--", folder, *arguments], check=True)

    publish(Path.cwd(), sys.argv[1:], run)
