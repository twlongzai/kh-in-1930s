"""Run with python3 -B tests/blender_load_test.py. No hardware or Blender required."""
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import blender_load as load


SYSTEM = "409600\n1\ntotal = 4.0G  used = 1.25G  free = 2.75G\n"
MEMORY = """Mach Virtual Memory Statistics: (page size of 4096 bytes)
Pages free: 5.
File-backed pages: 20.
Anonymous pages: 40.
Pages wired down: 25.
Pages stored in compressor: 50.
Pages occupied by compressor: 10.
"""
GPU = '{"Renderer Utilization %"=99,"Device Utilization %"=10}\n"Device Utilization %"=56.5'


class MonitorTest(unittest.TestCase):
    def test_two_samples_and_tick_rollover(self):
        ticks = [(2**32 - 1, 1, 2, 0), (1, 2, 8, 1), (1, 2, 18, 1)]
        readings = [SYSTEM, MEMORY, GPU] * 2
        with patch.object(load, "_read", side_effect=readings), \
                patch.object(load, "_awake", return_value=False), \
                patch.object(load, "_ticks", side_effect=ticks), patch.object(load.time, "sleep"):
            monitor = load.Monitor()
            self.assertEqual(monitor.sample(), dict(pressure="normal", swap_mib=1280.0,
                                                   memory_pct=75.0, gpu_pct=56.5,
                                                   cpu_pct=40.0, awake=False))
            self.assertEqual(monitor.sample()["cpu_pct"], 0.0)

    def test_pressure_and_swap_units(self):
        for flag, name in [("2", "warning"), ("4", "critical")]:
            for amount, mib in [("0.00M", 0), ("512K", 0.5), ("1T", 1048576)]:
                raw = SYSTEM.replace("\n1\n", f"\n{flag}\n").replace("1.25G", amount)
                with patch.object(load, "_read", side_effect=[raw, MEMORY]):
                    self.assertEqual(load._memory(), (name, mib, 75.0))

    def test_invalid_memory(self):
        for raw, stats in [(SYSTEM.replace("\n1\n", "\n7\n"), MEMORY),
                           (SYSTEM.replace("used", "none"), MEMORY),
                           (SYSTEM, MEMORY.replace("Anonymous", "Unknown")),
                           (SYSTEM, MEMORY.replace("40.", "400."))]:
            with patch.object(load, "_read", side_effect=[raw, stats]), self.assertRaises(ValueError):
                load._memory()

    def test_invalid_gpu(self):
        for sample in ["", GPU.replace("56.5", "101"), GPU.replace("10", "-1")]:
            with patch.object(load, "_read", return_value=sample), self.assertRaises(ValueError):
                load._gpu()

    def test_cached_cpu_ticks_across_launches(self):
        # First launch sees a cached reading at 0.1, 0.3, 0.5, 0.7 and
        # 0.9 seconds. CPU usage must come from an actual later sample.
        a, b, c = (16, 12, 24, 0), (17, 13, 32, 0), (21, 16, 35, 0)
        with (patch.object(load, "_ticks", side_effect=[a] * 6 + [b, b, b, c]),
              patch.object(load.time, "sleep") as pause,
              patch.object(load, "_read", side_effect=[SYSTEM, MEMORY, GPU] * 2),
              patch.object(load, "_awake", return_value=True)):
            monitor = load.Monitor()
            self.assertEqual(monitor.sample()["cpu_pct"], 20.)
            self.assertEqual(pause.call_count, 6)
            self.assertEqual(monitor.sample()["cpu_pct"], 70.)
            self.assertEqual(pause.call_count, 8)

    def test_no_ticks(self):
        with patch.object(load, "_ticks", return_value=(0, 0, 0, 0)), \
                patch.object(load.time, "sleep"), self.assertRaises(ValueError):
            load.Monitor().sample()

    def test_timeout_propagates(self):
        with patch.object(subprocess, "check_output", side_effect=subprocess.TimeoutExpired("ioreg", 2)) as run:
            with self.assertRaises(subprocess.TimeoutExpired):
                load._gpu()
            self.assertGreater(run.call_args.kwargs["timeout"], 0)

    def test_any_awake_or_unknown_display_protected(self):
        def displays(limit, ids, count):
            count._obj.value = 2
            ids[0], ids[1] = 10, 11
            return 0

        with patch.object(load.ct, "CDLL") as library:
            cg = library.return_value
            cg.CGGetOnlineDisplayList.side_effect = displays
            cg.CGDisplayIsAsleep.return_value = 1
            self.assertFalse(load._awake())
            cg.CGDisplayIsAsleep.side_effect = [1, 0]
            self.assertTrue(load._awake())
            cg.CGGetOnlineDisplayList.side_effect = OSError("No display information")
            self.assertTrue(load._awake())


if __name__ == "__main__":
    unittest.main()
