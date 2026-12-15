#!/usr/bin/env python3
"""Create a separate project for rebuilding, previewing, or checking an existing batch."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from refresh_links import update

PROJECT = Path(__file__).resolve().parents[4]
COMMON = ("src", "assets", "tests", "refs", "README.md")
PACKED = ("outputs/Takao-1930.blend", "logs/shots.txt", "logs/camera.txt",
          "work/letters.png", "work/camera.txt", "work/signs.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("rebuild", "packed", "batch"),
                        help="source only, packed scene, or existing batch including frames")
    parser.add_argument("destination", type=Path, help="new directory under an existing parent")
    parser.add_argument("--source", type=Path, default=PROJECT, help="source project or batch root")
    args = parser.parse_args()
    root = args.source.expanduser().resolve(strict=True)
    dest = args.destination.expanduser()
    if dest.exists() or dest.is_symlink():
        parser.error(f"Destination already exists: {dest}")
    dest = dest.resolve()
    if not dest.parent.is_dir() or dest.is_relative_to(root):
        parser.error("Choose a new directory outside the source under an existing parent.")
    files = list(COMMON)
    if args.mode == "packed":
        files.extend(PACKED)
    elif args.mode == "batch":
        # Keep the original manifest and matching evidence, including render_source.
        files.extend(("outputs", "logs", "frames", "work/letters.png", "work/camera.txt", "work/signs.json"))
        for item in ("checks", "previews", "work/labels.ffmeta", "work/scene.bin",
                     "work/groups.json", "work/groups.txt"):
            if (root / item).exists():
                files.append(item)
        if not (root / "logs/production.json").is_file():
            parser.error("An existing batch needs logs/production.json")
    required = ["src/build.py", "src/production.py", "tests/packed.py", "tests/movie.py"]
    if args.mode != "rebuild":
        required.extend(PACKED)
    for item in files + required:
        if not (root / item).exists():
            parser.error(f"Missing project input: {root / item}")
    for pattern in ("targets.py", "extract.py", "tree.json", "performers/*.py", "performers/*.sh",
                    "facades/*.py", "freight/*.py"):
        files.extend(p.relative_to(root) for p in (root / "work").glob(pattern))
    # Do not let a writable snapshot contain links back to the source.
    for item in files:
        src = root / item
        if src.is_symlink() or not src.resolve().is_relative_to(root):
            parser.error(f"Linked input: {src}")
        if src.is_dir():
            link = next((p for p in src.rglob("*") if p.is_symlink()), None)
            if link:
                parser.error(f"Linked input: {link}")
    dest.mkdir()
    for item in files:
        src, target = root / item, dest / item
        target.parent.mkdir(parents=True, exist_ok=True)
        if item == "frames" and sys.platform == "darwin":
            # Independent APFS copy-on-write files. No shared writable hard links.
            subprocess.run(["/bin/cp", "-cR", str(src), str(target)], check=True)
        elif src.is_dir():
            shutil.copytree(src, target, ignore=shutil.ignore_patterns(
                "__pycache__", "*.pyc", "*.part", ".DS_Store", "cycles.png"))
        else:
            shutil.copy2(src, target)
    for name in ("logs", "work", "outputs", "frames", "previews"):
        (dest / name).mkdir(exist_ok=True)
    if args.mode != "batch":
        update(dest, staging=True)
    print(dest)


if __name__ == "__main__":
    main()
