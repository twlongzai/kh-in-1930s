"""Verify a clean build can start from the project's own source tree."""
from pathlib import Path
import argparse
import ast
import re
import subprocess
import sys
import tempfile

from stage import PROJECT, SKILL, digest

SCRIPTS = Path(__file__).resolve().parent
TRANSFER = {"grip", "portrait", "step", "pair"}


def verify(root, *, history=True):
    for file in ("rebuild.py", "portrait_repeat.py", "check_review.py"):
        code = SCRIPTS / file
        ast.parse(code.read_text(), str(code))
    for path in ("tests/portrait_stability.py", "tests/film_stability.py",
                 "tests/blender_load_test.py", "tests/queued_blender_test.py", "tests/frame_gate_test.py",
                 "src/film_repeat.py", "src/hull_lines.py", "src/wheelhouse.py",
                 "src/wagon_body.py", "tests/wagon_surface.py",
                 "src/queued_blender.py", "src/blender_load.py", "src/render.py",
                 "src/build.py", "src/render_settings.json", "src/make.sh", "src/build.sh", "src/production.py",
                 "src/detail_views.py", "src/portrait_views.py", "src/film_focus.py", "src/gallery.py",
                 "src/gallery/header.html", "src/gallery/footer.html", "tests/gallery.py",
                 "src/transfer.py", "src/screening.py", "src/shiphouses.py", "tests/rail_posts.py",
                 "tests/movie.py", "tests/packed.py", "work/tree.json",
                 "refs/people_ref_port.jpg", "refs/people_ref_policeman.jpg",
                 "assets/head/base.obj", "assets/illustrations.sha256"):
        if not (root / path).is_file():
            raise ValueError(f"Missing input {path}")
    art = {p.relative_to(root).as_posix() for folder in ("illustrations", "transfer")
           for p in (root / "assets" / folder).glob("*.png")}
    files = set()
    values = set()
    for line in (root / "assets/illustrations.sha256").read_text().splitlines():
        value, _, path = line.partition("  ")
        if path not in art or not re.fullmatch("[0-9a-f]{64}", value):
            raise ValueError(f"Invalid source record {path}")
        if path in files or value in values or value != digest(root / path):
            raise ValueError(f"Duplicate or changed image {path}")
        files.add(path)
        values.add(value)
    if (files != art or len(art) != 9 or
            {Path(p).stem for p in art if p.startswith("assets/transfer/")} != TRANSFER):
        raise ValueError("Expected five illustrations and four distinct material sources")
    for folder in ("src", "tests", "work"):
        for path in (root / folder).rglob("*.py"):
            ast.parse(path.read_text(), str(path))
    if history:
        subprocess.run([sys.executable, "-B", SCRIPTS / "check_history.py"], cwd=root, check=True)
    print("PASS source and nine illustrations", root, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--here", action="store_true", help="check current directory only")
    args = parser.parse_args()
    if args.here:
        verify(Path.cwd())
        return
    # The input can consist of only the reconstruction sources. Validate
    # document links after staging has marked unavailable output pictures.
    verify(PROJECT, history=False)
    with tempfile.TemporaryDirectory(prefix="takao-check-", dir=PROJECT.parent) as tmp:
        stage = Path(tmp) / "scene"
        subprocess.run([sys.executable, "-B", SCRIPTS / "stage.py", "rebuild", stage], check=True)
        verify(stage)
        for folder in ("frames", "outputs", "logs"):
            if any((stage / folder).iterdir()):
                raise ValueError(f"Stale artifacts in {folder}")
        if not (stage / SKILL / "SKILL.md").is_file():
            raise ValueError("Missing rebuild skill in clean copy")
        for folder in ("src", "tests", "assets", "work", SKILL):
            for path in (stage / folder).rglob("*"):
                if path.is_file() and path.name != "README.md" and digest(path) != digest(PROJECT / path.relative_to(stage)):
                    raise ValueError(f"Changed while staging {path}")
        print("PASS clean staging")


if __name__ == "__main__":
    main()
