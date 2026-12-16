"""Exercise mismatch handling without starting Blender or modifying a render."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / ".codex/skills/rebuild-takao-1930s/scripts"))
import portrait_repeat as repeat
from check_review import agrees, check_repeat


GOOD = dict(above_8=3, above_16=1, agrees=True)
BAD = dict(above_8=172, above_16=85, agrees=False)
VIEW = dict(scene_sha256="scene", views={"clerk": dict(sha256="whole", frame=728, lens_mm=84)})


class PortraitChecks(unittest.TestCase):
    def test_tolerance(self):
        self.assertTrue(agrees(dict(above_16=7, above_8=127)))
        self.assertFalse(agrees(dict(above_16=8, above_8=31)))
        self.assertFalse(agrees(dict(above_16=0, above_8=128)))

    def test_metadata(self):
        second = deepcopy(VIEW)
        second["views"]["clerk"]["sha256"] = "different"
        repeat.match_views(VIEW, second, ["clerk"])
        second["views"]["clerk"]["frame"] += 1
        with self.assertRaises(ValueError):
            repeat.match_views(VIEW, second, ["clerk"])

    def test_selection_and_record(self):
        first, second, third, fourth = map(Path, ("initial", "reverse", "solo", "again"))
        for results, selected, new_renders in (
                ([GOOD], first, 0), ([BAD, GOOD, BAD], third, 1), ([BAD, BAD, GOOD], third, 1),
                ([BAD, BAD, BAD, GOOD], third, 2)):
            render = Mock(side_effect=[third, fourth])
            history = dict(sha256="whole", isolated=selected == third)
            with patch.object(repeat, "difference", side_effect=results):
                self.assertEqual(repeat.select(first, second, render, history), selected)
            self.assertEqual(render.call_count, new_renders)
            record = dict(scene_sha256="scene", views={"clerk": history})
            check_repeat(record, VIEW)
            history["sha256"] = "unrelated"
            with self.assertRaises(ValueError):
                check_repeat(record, VIEW)

    def test_reject_unstable(self):
        with patch.object(repeat, "difference", return_value=BAD), self.assertRaises(ValueError):
            repeat.select(Path("first"), Path("second"), Mock(return_value=Path("solo")), {})


if __name__ == "__main__":
    unittest.main()
