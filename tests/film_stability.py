"""Exercise the production comparison and resume path without launching Blender."""
from copy import deepcopy
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, PngImagePlugin

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import film_repeat as film


def fixture(path, n, value=0):
    meta = PngImagePlugin.PngInfo()
    meta.add_text("Frame", str(n))
    meta.add_text("File", str(film.scene))
    meta.add_text("cycles.ViewLayer.samples", str(film.SAMPLES))
    image = Image.new("RGB", film.SIZE, (28, 28, 28))
    if value:
        image.paste((28 + value, 28, 28), (2, 3, 14, 15))
    image.save(path, pnginfo=meta)
    return path


class FilmChecks(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.here = Path(folder.name)
        self.main = self.here / "frames"
        self.main.mkdir()
        self.report = self.here / "film-repeat.json"
        inputs = patch.multiple(film, SIZE=(28, 19), frames=self.main, IDS=(1, 2, 3, 4, 5),
                                REPORT=self.report, root=self.here, logs=self.here, GROUP=2)
        inputs.start()
        self.addCleanup(inputs.stop)

    def test_thresholds(self):
        self.assertTrue(film.agrees(dict(above_8=127, above_16=7, above_32=1)))
        self.assertFalse(film.agrees(dict(above_8=128, above_16=1, above_32=0)))
        self.assertFalse(film.agrees(dict(above_8=24, above_16=8, above_32=0)))
        self.assertFalse(film.agrees(dict(above_8=3, above_16=3, above_32=2)))

    def test_selection(self):
        first = fixture(self.here / "first.png", 4, 0)
        for j, (second, cold, winner) in enumerate(((1, [], 0), (90, [1], 0), (90, [89], 89),
                                                    (90, [42, 43], 42))):
            repeat = fixture(self.here / f"repeat-{j}.png", 4, second)
            solos = iter([fixture(self.here / f"solo-{i}.png", 4, x) for i, x in enumerate(cold)])
            chosen, row = film.select(first, repeat, 4, lambda: next(solos))
            self.assertIsNone(next(solos, None))
            self.assertEqual(film.sha(chosen), film.sha(fixture(self.here / "target.png", 4, winner)))
            if j:
                self.assertEqual(row["pair"]["bounds"], [2, 3, 13, 14])
            for key in row:
                broken = deepcopy(row)
                del broken[key]
                with self.assertRaises((KeyError, ValueError)):
                    film.validate(broken, 4)
            broken = deepcopy(row)
            broken["pair"]["above_32"] = 6000
            with self.assertRaises(ValueError):
                film.validate(broken, 4)

    def test_unstable_and_wrong_frame(self):
        first = fixture(self.here / "origin.png", 1)
        repeat = fixture(self.here / "repeat.png", 1, 88)
        a = fixture(self.here / "a.png", 1, 47)
        b = fixture(self.here / "b.png", 1, 145)
        with self.assertRaisesRegex(ValueError, "No stable render"):
            film.select(first, repeat, 1, iter([a, b]).__next__)
        with self.assertRaises(ValueError):
            film.difference(first, first, 1)
        with self.assertRaises(ValueError):
            film.difference(first, repeat, 2)

    def test_missing_building_across_a_whole_interval(self):
        # Both frames lack the same roof. The second load recovers it, so
        # confirm all suspect frames in a new process in the other order.
        calls = []
        for n in film.IDS:
            fixture(self.main / f"{n:04d}.png", n, 55 if n in (4, 5) else 0)

        def render(folder, ids, log):
            folder.mkdir(parents=True)
            calls.append(ids)
            for n in ids:
                fixture(folder / f"{n:04d}.png", n, 1 if "isolated" in log.name else 0)

        with patch.object(film, "manifest", return_value={"scene": "packed"}), \
                patch.object(film, "render", side_effect=render):
            film.run()
            self.assertEqual(calls, [[5, 4], [4, 5], [3, 2], [1]])
            rows = json.loads(self.report.read_text())["frames"]
            for n in (4, 5):
                item = rows[str(n)]
                self.assertEqual(item["sha256"], item["single"])
                self.assertNotEqual(item["sha256"], item["first"])
                self.assertNotEqual(item["sha256"], item["repeat"])
                self.assertEqual(film.sha(self.main / f"{n:04d}.png"), item["sha256"])

    def test_same_omission_in_two_processes_cannot_pass_the_proof(self):
        for n in film.IDS:
            fixture(self.main / f"{n:04d}.png", n, 55 if n == 5 else 0)
        proofs = self.here / "checks/film"
        proofs.mkdir(parents=True)
        fixture(proofs / "0005.png", 5)
        (proofs / "review.json").write_text(json.dumps(dict(
            scene_sha256="packed", resolution=list(film.SIZE), samples=film.SAMPLES,
            frames=[dict(frame=5)])))
        info = film.references("packed")
        self.assertEqual(set(info), {"5"})
        with self.assertRaisesRegex(ValueError, "different scene"):
            film.references("other")

        def render(folder, ids, log):
            folder.mkdir(parents=True)
            for n in ids:
                fixture(folder / f"{n:04d}.png", n, 55 if n == 5 else 0)

        with patch.object(film, "manifest", return_value={"references": info}), \
                patch.object(film, "render", side_effect=render):
            with self.assertRaisesRegex(ValueError, "UHD proof.*5"):
                film.run()
            self.assertFalse(self.report.exists())
            self.assertTrue(list((self.here / "checks").glob("film-*")))

    def test_resume_exact_files(self):
        for n in film.IDS:
            fixture(self.main / f"{n:04d}.png", n, 55 if n == 3 else 0)
        calls = []

        def render(folder, ids, log):
            folder.mkdir(parents=True)
            calls.append(ids)
            for n in ids:
                fixture(folder / f"{n:04d}.png", n, 1 if "isolated" in log.name else 0)

        with patch.object(film, "manifest", return_value={"scene": "packed"}), \
                patch.object(film, "render", side_effect=render):
            film.run()
            self.assertEqual(calls, [[5, 4], [3, 2], [3], [1]])
            calls.clear()
            film.run()
            self.assertFalse(calls)
            rows = json.loads(self.report.read_text())["frames"]
            self.assertEqual(rows["3"]["single"], rows["3"]["sha256"])
            self.assertEqual(film.sha(self.main / "0003.png"), rows["3"]["sha256"])
            self.assertFalse(list((self.here / "checks").iterdir()))
            fixture(self.main / "0002.png", 2, 2)
            with self.assertRaisesRegex(ValueError, "Missing or changed"):
                film.verify()
            film.run()
            self.assertEqual(calls, [[2]])
            with self.assertRaises(ValueError):
                film.load({"scene": "other"})


if __name__ == "__main__":
    unittest.main()
