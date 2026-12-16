"""Exercise the actual launcher and render loop with a fake Blender in a private batch."""
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

PROJECT = Path(__file__).resolve().parents[1]
SAMPLES = json.loads((PROJECT / 'src/render_settings.json').read_text())['samples']


def settings(root):
    shutil.copy2(PROJECT / 'src/render_settings.json', root / 'src')


LAUNCHER = """
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path('src').resolve()))
import queued_blender as q
q.QUEUE = Path('queue').resolve()
q.INTERVAL = 0.02
q.STABLE_SECONDS = 0.08
def sample(self):
    # Hold the resource alarm until the in-progress frame actually closes.
    memory = 92 if Path('busy').exists() else 32
    gpu = 99 if Path('playing').exists() else 40
    return dict(pressure='normal', swap_mib=0, memory_pct=memory,
                cpu_pct=20, gpu_pct=gpu, awake=True)
q.Monitor.sample = sample
sys.exit(q.main())
"""

BLENDER = """#!/usr/bin/env python3
import os, runpy, sys, time
from pathlib import Path
from types import SimpleNamespace as NS
scene = NS(render=NS(), cycles=NS())
gate = Path(os.environ['TAKAO_FRAME_GATE'])
def render(animation):
    assert animation and scene.frame_start == scene.frame_end
    assert scene.cycles.samples == EXPECTED_SAMPLES
    n = scene.frame_start
    if n in (3, 8):
        flag, action = ('busy','retire') if n == 3 else ('playing','pause')
        Path(flag).touch()
        deadline = time.monotonic() + 5
        while not (gate / action).exists():
            assert time.monotonic() < deadline, action
            time.sleep(0.01)
        Path(flag).unlink()
    path = Path(scene.render.filepath.replace('####', f'{n:04d}.png'))
    # Only the quick completeness check is relevant here. Never use these as real frames.
    with path.open('xb') as f:
        f.write(bytes.fromhex('89504e470d0a1a0a') + bytes(8) + bytes.fromhex('00000f0000000870'))
        f.seek(200000)
        f.write(bytes.fromhex('49454e44ae426082'))
    print('Saved:', path, flush=True)
    return {'FINISHED'}
sys.modules['bpy'] = NS(context=NS(scene=scene), ops=NS(render=NS(render=render)))
sys.modules['common'] = NS(ROOT=Path.cwd(), gpu=lambda _: print('DEVICE Test METAL True'))
runpy.run_path('src/render.py')
"""


class GateTest(unittest.TestCase):
    def test_duplicate_controller_and_invalid_ceiling_do_not_start_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'logs').mkdir()
            (root / 'src').mkdir()
            settings(root)
            script = root / 'src/production.py'
            shutil.copy2(PROJECT / 'src/production.py', script)
            with (root / 'logs/production.lock').open('a') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                for workers, reason in [('3', 'already owns'), ('4', 'must be 1, 2 or 3')]:
                    result = subprocess.run([sys.executable, '-B', script, workers, str(SAMPLES)],
                                            cwd=root, capture_output=True, text=True,
                                            env=dict(os.environ, TAKAO_PRODUCTION_LIMIT='3'), timeout=5)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(reason, result.stderr)
                self.assertFalse((root / 'logs/production.json').exists())

    def test_blocked_queue_is_not_a_failed_frame_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'src').mkdir()
            settings(root)
            (root / 'outputs').mkdir()
            (root / 'outputs/Takao-1930.blend').touch()
            for name in ('production', 'render', 'common'):
                shutil.copy2(PROJECT / 'src' / f'{name}.py', root / 'src')
            stub = root / 'src/queued_blender.py'
            stub.write_text('#!/usr/bin/env python3\nimport os\nprint("BLOCKED")\n'
                            'raise SystemExit(os.EX_TEMPFAIL)\n')
            stub.chmod(0o700)
            result = subprocess.run([sys.executable, '-B', 'src/production.py', '3', str(SAMPLES)],
                                    env=dict(os.environ, BLENDER=str(stub), TAKAO_PRODUCTION_LIMIT='1'),
                                    cwd=root, capture_output=True, text=True, timeout=10)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout.count('BLOCKED'), 1)
            self.assertIn('Queue stopped', result.stderr)
            self.assertFalse(list((root / 'logs').glob('cycles-*.log')))

    def test_yield_then_resume_disjoint_frames_without_overwriting(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for name in ('src', 'outputs', 'logs'):
                (root / name).mkdir()
            settings(root)
            for name in ('production', 'render', 'common', 'queued_blender', 'blender_load'):
                shutil.copy2(PROJECT / 'src' / f'{name}.py', root / 'src')
            (root / 'outputs/Takao-1930.blend').touch()
            (root / 'logs/production.json').write_text('{}')
            stub = root / 'test blender'
            stub.write_text(BLENDER.replace('EXPECTED_SAMPLES', str(SAMPLES)))
            stub.chmod(0o700)
            env = dict(os.environ, TAKAO_BLENDER_BIN=str(stub), TAKAO_PRODUCTION_LIMIT='3',
                       TAKAO_CYCLES_WORKER='1', PYTHONDONTWRITEBYTECODE='1')
            result = subprocess.run([sys.executable, '-B', '-c', LAUNCHER, '-P', 'src/render.py',
                                     '--', 'frames', str(SAMPLES), '3-4', '8-9'], cwd=root,
                                    env=env, timeout=15, capture_output=True, text=True)
            log = (root / 'logs/cycles-1.log').read_text()
            self.assertEqual(result.returncode, 0, result.stderr + log)
            events = [json.loads(line) for line in (root / 'logs/blender-queue.jsonl').read_text().splitlines()]
            self.assertEqual([e['event'] for e in events if e['event'] not in ('probe', 'checkpoint')],
                             ['queued', 'start', 'retire', 'end', 'queued', 'start', 'pause', 'run', 'end'])
            queued = [e['arguments'] for e in events if e['event'] == 'queued']
            self.assertEqual(queued[1][-2:], ['4-4', '8-9'])
            self.assertEqual([f for e in events for f in e.get('closed_frames', [])], [3, 4, 8, 9])
            self.assertEqual(log.count('Saved:'), 4)
            self.assertEqual(log.count('METAL True'), 2)


if __name__ == '__main__':
    unittest.main()
