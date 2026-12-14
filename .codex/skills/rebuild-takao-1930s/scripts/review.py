"""Run with Blender in a staged batch. Produce ordered UHD proofs and optional grip views."""
import argparse
from pathlib import Path
import re
import subprocess
import sys

import bpy
from mathutils import Vector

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
    # Clip the overhanging hats in this inspection view only.
    camera.data.clip_start = .81
    camera.data.dof.use_dof = False
    scene.render.use_motion_blur = False
    scene.render.resolution_x, scene.render.resolution_y = 704, 240
    folder.mkdir()
    order = []
    for f in frames:
        scene.frame_set(f)
        scene.camera = camera
        for label, side in (("left", 1), ("right", -1)):
            target = crate.matrix_world @ Vector((side * .605, 0, GRIP))
            camera.location = target + Vector((side * .23, 0, 1.06))
            camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
            filename = f"{f:04}-{label}.png"
            render(scene, folder / filename)
            order.append(filename)
    make_sheet(folder, order, 2, 704, "grips")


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
    scene = bpy.context.scene
    gpu(scene)
    folder.mkdir(parents=True)
    (folder / "frames.txt").write_text("".join(f"{f}\n" for f in frames))
    filenames = []
    for f in frames:
        scene.frame_set(f)
        filename = f"{f:04}.png"
        render(scene, folder / filename)
        filenames.append(filename)
    make_sheet(folder, filenames, min(len(frames), 3), 640, "all")
    if args.grips:
        grips(scene, folder / "details", frames)
    print("Review complete", folder)


if __name__ == "__main__":
    main()
