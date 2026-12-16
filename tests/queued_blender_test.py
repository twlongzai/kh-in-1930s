"""Run with python3 -B tests/queued_blender_test.py. No Blender or live queue."""
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import queued_blender as queue


def load(**values):
    sample = dict(pressure="normal", swap_mib=100, memory_pct=50,
                  cpu_pct=30, gpu_pct=40, awake=False)
    sample.update(values)
    return sample


class GuardTest(unittest.TestCase):
    def test_memory_emergency_releases_even_the_last_slot(self):
        for sample in (load(pressure="critical"), load(memory_pct=90)):
            self.assertEqual(queue.Guard(1, 100).action(sample, 0), "retire")

    def test_rising_swap_and_pressure_shed_secondary_workers_first(self):
        for readings in ([load(swap_mib=n) for n in (101, 102, 103)],
                         [load(pressure="warning")] * 3):
            guard = queue.Guard(1, 100)
            self.assertEqual([guard.action(s, 5*i) for i, s in enumerate(readings)],
                             ["run", "run", "retire"])
            for rank in (2, 3):
                self.assertEqual(queue.Guard(rank, 100).action(readings[0], 0), "retire")

    def test_transient_spikes_do_not_accumulate(self):
        guard = queue.Guard(1, 100)
        for i in range(8):
            sample = load(awake=True, gpu_pct=99, swap_mib=101, pressure="warning") if i % 2 else load()
            self.assertEqual(guard.action(sample, i*5), "run")

    def test_display_wake_retires_extra_workers(self):
        for rank, action in [(1, "run"), (2, "retire"), (3, "retire")]:
            self.assertEqual(queue.Guard(rank, 100).action(load(awake=True), 0), action)

    def test_cpu_or_gpu_saturation(self):
        for busy in (dict(cpu_pct=90), dict(gpu_pct=95)):
            for rank, awake, action in [(1, True, "pause"), (1, False, "run"),
                                        (2, False, "retire")]:
                with self.subTest(busy=busy, rank=rank, awake=awake):
                    guard = queue.Guard(rank, 100)
                    self.assertEqual([guard.action(load(awake=awake, **busy), t)
                                      for t in (0, 5, 10)], ["run", "run", action])

    def test_pause_needs_a_full_minute_of_uninterrupted_headroom(self):
        for spike in (dict(memory_pct=75), dict(cpu_pct=75), dict(gpu_pct=80),
                      dict(swap_mib=101), dict(pressure="warning")):
            with self.subTest(spike=spike):
                guard = queue.Guard(1, 100)
                for t in (0, 5, 10):
                    guard.action(load(awake=True, gpu_pct=99), t)
                for t in range(15, 140, 5):
                    sample = load(awake=True, **spike) if t == 75 else load(awake=True)
                    self.assertEqual(guard.action(sample, t), "pause")
                self.assertEqual(guard.action(load(awake=True), 140), "run")

    def test_critical_pressure_while_paused_still_releases_memory(self):
        guard = queue.Guard(1, 100)
        for t in (0, 5, 10):
            guard.action(load(awake=True, cpu_pct=99), t)
        self.assertEqual(guard.action(load(pressure="critical"), 15), "retire")

    def test_idle_scene_does_not_hold_memory_indefinitely(self):
        guard = queue.Guard(1, 100)
        for t in (0, 5, 10):
            guard.action(load(awake=True, gpu_pct=95), t)
        self.assertEqual([guard.action(load(memory_pct=80), t) for t in (15, 20, 25)],
                         ["pause", "pause", "retire"])


class AdmissionTest(unittest.TestCase):
    group = json.dumps([1234, "/batch", "render.py", 3])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.now = 0
        self.monitor = Mock()
        self.monitor.sample.return_value = load()
        self.record = Mock()
        for override in (patch.object(queue, "QUEUE", self.root),
                         patch.object(queue, "time", monotonic=lambda: self.now, sleep=self.wait)):
            override.start()
            self.addCleanup(override.stop)

    def wait(self, seconds):
        # Other controllers must be free to inspect the queue between probes.
        with (self.root / "dispatch").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.now += seconds
        self.assertLess(self.now, 300, "worker did not make progress")

    def reserve(self, pid, **kwargs):
        with patch.object(queue.os, "getpid", return_value=pid):
            slot, rank, swap = queue.admit(self.group, 3, self.record, self.monitor, **kwargs)
        self.addCleanup(slot.close)
        self.assertEqual(swap, 100)
        return slot, rank

    def test_stagger_and_hard_cap(self):
        for n, expected_time in [(1, 10), (2, 70), (3, 130)]:
            slot, rank = self.reserve(n)
            self.assertEqual((rank, self.now), (n, expected_time))
            if n == 1:
                first = slot
        self.monitor.sample.side_effect = [load()] * 14 + [ValueError("end of test window")]
        with self.assertRaisesRegex(ValueError, "end of test window"):
            self.reserve(4)
        self.assertEqual(len(queue.active_jobs()), 3)
        first.close()
        self.assertEqual(len(queue.active_jobs()), 2)
        self.assertFalse((self.root / "1.job").exists())

    def test_other_batch_or_controller_must_wait_for_exit(self):
        for owner in ([1234, "/copy", "render.py", 3], [5678, "/batch", "render.py", 3],
                      [1234, "/batch", "build.py", 1]):
            with self.subTest(owner=owner), (self.root / "999.job").open("w") as slot:
                fcntl.flock(slot, fcntl.LOCK_EX)
                slot.write(json.dumps(owner))
                slot.flush()
                self.monitor.sample.side_effect = [load()] * 14 + [ValueError("end of window")]
                with self.assertRaisesRegex(ValueError, "end of window"):
                    self.reserve(2)
                self.assertEqual(list(queue.active_jobs().values()), [json.dumps(owner)])
        self.monitor.sample.side_effect = None
        _, rank = self.reserve(2)
        self.assertEqual(rank, 1)

    def test_awake_blocks_second_worker_until_a_minute_asleep(self):
        self.reserve(1)
        self.monitor.sample.side_effect = [load(awake=True)] * 15 + [load()] * 13
        _, rank = self.reserve(2)
        self.assertEqual((rank, self.now), (2, 10 + 75 + 60))

    def test_no_new_jobs_during_resource_pressure(self):
        for problem in (dict(pressure="warning"), dict(pressure="critical"),
                        dict(memory_pct=75), dict(cpu_pct=75), dict(gpu_pct=80)):
            with self.subTest(problem=problem):
                self.monitor.sample.side_effect = [load(**problem)] * 4 + [ValueError("end of window")]
                with self.assertRaisesRegex(ValueError, "end of window"):
                    self.reserve(1)
                self.assertFalse(queue.active_jobs())

    def test_recovery_and_interrupted_stability(self):
        self.monitor.sample.side_effect = ([load()] * 12 + [load(swap_mib=110)]
                                           + [load()] * 12 + [load(memory_pct=75)]
                                           + [load()] * 13)
        _, rank = self.reserve(1, recovering=True)
        self.assertEqual((rank, self.now), (1, 190))

    def test_yield_cooldown_applies_to_new_waiters(self):
        (self.root / "recover").touch()
        _, rank = self.reserve(1)
        self.assertEqual((rank, self.now), (1, 60))
        self.assertFalse((self.root / "recover").exists())

    def test_sampling_failures_leave_no_lease(self):
        for failure in (OSError("sysctl"), ValueError("bad data"),
                        subprocess.TimeoutExpired("ioreg", 2)):
            self.monitor.sample.side_effect = [load(), failure]
            with self.assertRaises(type(failure)):
                self.reserve(1)
            self.assertFalse(queue.active_jobs())

    def test_invalid_limit_fails_before_launch(self):
        argv = ["queued_blender.py", "-P", "src/render.py", "--", "frames", "16", "1-48"]
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.root)
        for limit in ("0", "4"):
            with patch.object(sys, "argv", argv), patch.dict(os.environ, clear=True,
                    TAKAO_PRODUCTION_LIMIT=limit), patch.object(subprocess, "Popen") as launch:
                with self.assertRaisesRegex(SystemExit, "TAKAO_PRODUCTION_LIMIT"):
                    queue.main()
                launch.assert_not_called()


class RemainingArgsTest(unittest.TestCase):
    def test_only_reschedule_unfinished_intervals(self):
        prefix = ["-b", "scene.blend", "-P", "src/render.py", "--", "frames", "16"]
        args = prefix + ["1-48", "97-144"]
        result = queue.remaining_args(args, {144, 143, 100, 97, 98, 48, 2, 1})
        self.assertEqual(result, prefix + ["1-2", "48-48", "97-98", "100-100", "143-144"])
        self.assertEqual(queue.remaining_args(args, set()), prefix)
        self.assertEqual(args, prefix + ["1-48", "97-144"])


if __name__ == "__main__":
    unittest.main()
