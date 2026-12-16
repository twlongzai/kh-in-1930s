"""Run with Blender in a staged batch. Produce ordered UHD proofs and optional grip views."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage import verify_scene

root = Path.cwd()
sys.path.insert(0, str(root / "src"))
from common import gpu
from freight import BEGIN, END, GRIP


def make_sheet(directory, filenames, columns, width, name):
    order = directory / f"{name}.txt"
    order.write_text("".join(f"file '{f}'\n" for f in filenames))
    rows = (len(filenames) + columns - 1) // columns
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n", "-f", "concat",
        "-safe", "1", "-i", str(order), "-vf",
        f"scale={width}:-2:flags=lanczos,tile={columns}x{rows}:padding=4:color=0x222222",
        "-frames:v", "1", "-q:v", "2", str(directory / f"{name}.jpg"),
    ], check=True)


def render(scene, file):
    scene.render.filepath = str(file)
    result = bpy.ops.render.render(write_still=True)
    if "FINISHED" not in result or not file.is_file():
        raise RuntimeError(f"Failed to render {file}")


def grips(scene, folder, frames):
    # Each handle is 0.605 m along local X from the crate centre in freight._crate.
    crate = scene.objects["榫板貨箱・雙耳鐵把"]
    camera = bpy.data.objects.new("Grip inspection", bpy.data.cameras.new("Grip lens"))
    scene.collection.objects.link(camera)
    camera.data.lens = 50
    # Close overhead during contact. Outside the grip interval an
    # elevated side view includes the released forearms without slicing
    # them on the inspection camera's near plane.
    views = []
    camera.data.dof.use_dof = False
    scene.render.use_motion_blur = False
    # Same horizontal field as the contact view. Inspect the ends of
    # the fingers on native pixels at twice the linear sampling density.
    width, height = 1408, 480
    scene.render.resolution_x, scene.render.resolution_y = width, height
    folder.mkdir()
    order = []
    for f in frames:
        scene.frame_set(f)
        scene.camera = camera
        for label, side in (("left", 1), ("right", -1)):
            target = crate.matrix_world @ Vector((side * .605, 0, GRIP))
            held = 1007 <= f <= 1112
            if not held:
                target += Vector((side * .115, 0, .17))
            camera.data.clip_start = .81 if held else .03
            camera.data.lens = 50 if held else 34
            camera.location = target + Vector((side * .23, 0, 1.06) if held else (side * .39, 1.28, .97))
            camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
            filename = f"{f:04}-{label}.png"
            render(scene, folder / filename)
            order.append(filename)
            views.append({"file": filename, "mode": "grip" if held else "release",
                          "lens_mm": camera.data.lens, "clip_start": camera.data.clip_start,
                          "matrix_world": [list(row) for row in camera.matrix_world]})
    make_sheet(folder, order, 2, width, "grips")
    return {"views": views, "motion_blur": False, "dof": False, "resolution": [width, height]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", help="new directory name under checks")
    parser.add_argument("frames", nargs="+", type=int)
    parser.add_argument("--grips", action="store_true", help="also inspect both ends of the crate")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if not bpy.app.background or Path(bpy.data.filepath).resolve() != root / "outputs/Takao-1930.blend":
        parser.error("Run Blender in the batch root with its packed scene")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.name) or (root / "checks").is_symlink():
        parser.error("Use a simple name under the local checks directory")
    frames = args.frames
    lo, hi = (BEGIN, END) if args.grips else (1, 1440)
    if len(set(frames)) != len(frames) or not all(lo <= f <= hi for f in frames):
        parser.error(f"Specify distinct frames from {lo} to {hi}")
    folder = root / "checks" / args.name
    if folder.exists() or folder.is_symlink():
        parser.error(f"Preserving existing review {folder}")
    scene_hash = verify_scene(root)
    scene = bpy.context.scene
    gpu(scene)
    folder.mkdir(parents=True)
    (folder / "frames.txt").write_text("".join(f"{f}\n" for f in frames))
    record = {"scene_sha256": scene_hash, "blender": bpy.app.version_string,
              "shutter": scene.render.motion_blur_shutter, "motion_blur": scene.render.use_motion_blur,
              "samples": scene.cycles.samples, "grips": args.grips,
              "resolution": [scene.render.resolution_x, scene.render.resolution_y],
              "frames": []}
    filenames = []
    for f in frames:
        scene.frame_set(f)
        dof = scene.camera.data.dof
        record["frames"].append({"frame": f, "dof": dof.use_dof,
                                 "focus_m": dof.focus_distance, "f_stop": dof.aperture_fstop,
                                 "lens_mm": scene.camera.data.lens,
                                 "matrix_world": [list(row) for row in scene.camera.matrix_world]})
        filename = f"{f:04}.png"
        render(scene, folder / filename)
        filenames.append(filename)
    make_sheet(folder, filenames, min(len(frames), 3), 640, "all")
    if args.grips:
        record["grip_camera"] = grips(scene, folder / "details", frames)
    if verify_scene(root) != scene_hash:
        raise RuntimeError("Scene changed during review. Discard these proofs.")
    (folder / "review.json").write_text(json.dumps(record, indent=2) + "\n")
    print("Review complete", folder, scene_hash)


if __name__ == "__main__":
    main()
