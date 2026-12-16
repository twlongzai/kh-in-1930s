"""Build and verify one self-contained Takao scene from current project inputs."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime

from stage import PROJECT, digest

SCRIPTS = Path(__file__).resolve().parent
QUEUE = "src/queued_blender.py"
DEFAULT_BIN = "/Applications/Blender.app/Contents/MacOS/Blender"
PACKED = "outputs/Takao-1930.blend"
CHECKS = ("packed", "edition", "packed_people", "photo_binding", "eye_motion", "groom",
          "cloth", "wrist_motion", "gait", "gait_final", "carrier_gait",
          "quay_clearance", "quay_view", "freight_contact", "portrait_motion",
          "hand_surface", "foot_surface", "yoke_contact", "harbor", "canopy", "rolling_stock", "bag_contact", "cuffs", "sleeves", "quay_people", "rolled", "ledgers", "free_hands", "armholes", "sack_contact")
REGULAR = (1, 97, 192, 193, 232, 244, 274, 307, 340, 377, 384, 385, 435, 475, 496, 520, 552,
           627, 640, 672, 709, 710, 715, 718, 721, 727, 728, 729, 737, 744, 804, 827, 850, 887, 922,
           964, 1061, 1117, 1125, 1129, 1205, 1272, 1273, 1377, 1439, 1440)
HANDS = (985, 1007, 1024, 1052, 1112, 1128)
PORTRAITS = (193, 232, 709, 715, 718, 721, 727, 728, 729, 737, 744, 1052, 1128)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, help="new directory outside the project")
    ap.add_argument("--preview", action="store_true", help="stop after tested scene, stills and details")
    ap.add_argument("--workers", type=int, choices=(1, 2, 3), default=3,
                    help="production ceiling (default: 3). Start with one, protect awake displays")
    args = ap.parse_args()
    if sys.flags.optimize or os.getenv("PYTHONOPTIMIZE"):
        ap.error("Assertions must be enabled for validation")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    original = os.environ.get("BLENDER") or DEFAULT_BIN
    if Path(original).resolve().name == Path(QUEUE).name:
        original = DEFAULT_BIN
    binary = os.environ.get("TAKAO_BLENDER_BIN") or original
    if Path(binary).resolve().name == Path(QUEUE).name:
        ap.error("TAKAO_BLENDER_BIN must point to the real Blender executable")
    for command in ("uv", "xcrun", str(PROJECT / QUEUE), binary, "ffmpeg", "ffprobe"):
        if not shutil.which(command):
            ap.error(f"Missing executable {command}")
    if not Path("/System/Library/Fonts/Supplemental/Songti.ttc").is_file():
        ap.error("Missing Songti.ttc")
    if not args.preview:
        for option, feature in (("-encoders", "hevc_videotoolbox"), ("-hwaccels", "videotoolbox")):
            if feature not in subprocess.check_output(["ffmpeg", "-hide_banner", option], text=True):
                ap.error(f"Missing FFmpeg feature {feature}")
    destination = args.output or Path(tempfile.mkdtemp(prefix="takao-", dir=PROJECT.parent)) / "scene"
    destination = destination.expanduser()
    if destination.exists() or destination.is_symlink():
        ap.error("Choose a new destination")
    root = destination.resolve()
    if root.is_relative_to(PROJECT) or not root.parent.is_dir():
        ap.error("Use an existing parent outside this checkout")
    subprocess.run([sys.executable, "-B", SCRIPTS / "stage.py", "rebuild", root], check=True)
    scripts = root / SCRIPTS.relative_to(PROJECT)
    if digest(scripts / "rebuild.py") != digest(Path(__file__)):
        raise SystemExit("Rebuild script changed during staging")
    # All copies dispatch through the same per-user queue, including the
    # shell build, independent portraits, full renders and isolated retries.
    blender = str(root / QUEUE)
    if digest(root / QUEUE) != digest(PROJECT / QUEUE) or not os.access(blender, os.X_OK):
        raise SystemExit("Missing or changed Blender queue launcher")
    os.environ.update(BLENDER=blender, TAKAO_BLENDER_BIN=str(Path(shutil.which(binary)).resolve()),
                      TAKAO_PRODUCTION_LIMIT=str(args.workers))
    py = root / ".venv/bin/python"
    logs = root / "logs"
    timeline = logs / "steps.jsonl"

    def run(name, *command):
        command = list(map(str, command))
        output = logs / (name + ".log")
        print(datetime.now().isoformat(timespec="seconds"), name, output, flush=True)
        with output.open("w") as stream:
            result = subprocess.run(command, cwd=root, stdout=stream, stderr=subprocess.STDOUT)
        with timeline.open("a") as stream:
            print(json.dumps(dict(step=name, command=command, returncode=result.returncode,
                                  finished=datetime.now().astimezone().isoformat()), ensure_ascii=False), file=stream)
        if result.returncode:
            print(output.read_text(errors="replace")[-2200:], file=sys.stderr)
            raise SystemExit(f"{name} failed ({result.returncode}) — {output}")

    def scene(name, script, *params):
        run(name, blender, "-b", "--factory-startup", "--disable-autoexec", PACKED,
            "--python-exit-code", "1", "-P", script, *(["--", *params] if params else []))

    run("sources", sys.executable, "-B", scripts / "check_sources.py", "--here")
    run("venv", "uv", "venv", "--python", "3.13", ".venv")
    run("install", "uv", "pip", "install", "--python", py, "-r", "src/requirements.txt")
    run("packages", "uv", "pip", "check", "--python", py, "--offline")
    run("load-test", py, "tests/blender_load_test.py")
    run("queue-test", py, "tests/queued_blender_test.py")
    run("frame-gate-test", py, "tests/frame_gate_test.py")
    run("metal-probe", "xcrun", "swift", "tests/MetalProbe.swift")
    run("blender-metal", blender, "-b", "--factory-startup", "--disable-autoexec",
        "--python-exit-code", "1", "-P", "tests/cycles.py")
    run("make", "src/make.sh")
    run("cast", py, "work/performers/trace.py")
    run("apron", py, "tests/apron_support.py")
    run("plates", py, "tests/plate_check.py")
    run("rail_posts", py, "tests/rail_posts.py")
    run("wagon", py, "tests/wagon_surface.py")
    run("portrait-guards", py, "tests/portrait_stability.py")
    run("film-guards", py, "tests/film_stability.py")
    if digest(root / "work/camera.txt") != digest(logs / "camera.txt"):
        raise SystemExit("Camera tables do not match")
    run("roof", py, "tests/roof_blocks.py")
    run("geometry", py, "src/clearance.py")
    run("pack", "src/build.sh")
    for test in CHECKS:
        scene(test, "tests/" + test + ".py")
    scene("exposure", "tests/freight_contact.py", "--subframes")
    scene("film-views", scripts / "review.py", "film", *REGULAR)
    scene("lift", scripts / "review.py", "lift", *HANDS, "--grips")
    scene("details", "src/detail_views.py", "details", "east", "west", "carry", "feet", "roofs", "blocks",
          "ship0", "ship1", "ship2", "rail", "van")
    # Render the same cameras in reverse order as a separate stability check.
    run("portraits", py, "-u", scripts / "portrait_repeat.py", *PORTRAITS, "--add",
          "67:193,220", "68:263", "69:300,307,315", "70:307,340", "71:329,333,340",
          "72:373,377,381", "73:340,384", "74:340,384", "75:317,321,344,380", "83:475,496", "138:640,650,659,660",
          "140:713,728,741", "143:737,744", "146:737,744",
          "172:804,817,827,859", "173:804,827,832,859",
          "235:1112,1116,1128")
    run("review", py, scripts / "check_review.py", "film", "lift", "details", "portraits")
    run("references", py, scripts / "check_history.py")
    if not args.preview:
        run("production", py, "-u", "src/production.py", args.workers)
        run("film-repeat", py, "-u", "src/film_repeat.py")
        run("ready", py, scripts / "status.py", "--ready")
        run("continuity", py, "src/continuity.py")
        run("encode", py, "src/finish.py")
        run("proofs", py, "src/proofs.py")
        run("movie", py, "-u", "tests/movie.py")
        run("screen", py, "src/screening.py", "screen")
    run("gallery", py, "src/gallery.py", *(["--preview"] if args.preview else []))
    run("gallery-test", py, "tests/gallery.py")
    run("refresh", py, scripts / "refresh_links.py", *([] if args.preview else ["--complete"]))
    if not args.preview:
        run("history-final", py, scripts / "check_history.py", "--final")
        run("status", py, scripts / "status.py", "--movie")
        run("delivery", py, "tests/delivery.py")
    print("PASS", "preview" if args.preview else "full", root / "outputs", flush=True)


if __name__ == "__main__":
    main()
