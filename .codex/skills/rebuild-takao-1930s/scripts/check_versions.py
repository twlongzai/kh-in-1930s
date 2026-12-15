#!/usr/bin/env python3
"""Replay each release patch on an independent rebuild copy, without Blender."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

SKILL = Path(__file__).resolve().parents[1]
PROJECT = SKILL.parents[2]
ORIGINALS = dict(portrait='頭巾工近景', grip='握把與袖褶', step='草履落步', pair='抬箱過軌')


def check(version, temp):
    batch = temp / version
    patch = PROJECT / version / f'Takao-{version}.patch'
    subprocess.run([sys.executable, '-B', SKILL/'scripts/stage.py', 'rebuild',
                    batch, '--source', PROJECT], check=True)
    for flags in (['--check'], []):
        subprocess.run(['git', 'apply', '--whitespace=error', *flags, patch],
                       check=True, cwd=batch)
    if version == 'v4':
        dest = batch / 'assets/transfer'
        dest.mkdir(exist_ok=True)
        for key, stem in ORIGINALS.items():
            shutil.copyfile(PROJECT / 'v3' / (stem+'.png'), dest / (key+'.png'))
        subprocess.run(['shasum', '-a', '256', '-c', PROJECT / 'v4/來源圖.sha256'],
                       check=True, cwd=batch)
    subprocess.run([sys.executable, '-B', SKILL/'scripts/check_history.py'],
                   check=True, cwd=batch)
    print(version, 'PASS', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('versions', nargs='*', help='v2, v3 or v4 (default: all)')
    versions = parser.parse_args().versions or ['v2','v3','v4']
    if len(set(versions)) != len(versions) or set(versions) - {'v2','v3','v4'}:
        parser.error('Use each of v2, v3 and v4 at most once')
    with tempfile.TemporaryDirectory(prefix='takao-versions-', dir=PROJECT.parent) as tmp:
        for version in versions:
            check(version, Path(tmp))
