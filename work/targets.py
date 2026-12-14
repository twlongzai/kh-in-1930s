"""Fetch missing MakeHuman targets from the pinned MPFB source tree."""
import concurrent.futures
import json
from pathlib import Path
import re
import subprocess
import tempfile

work = Path(__file__).resolve().parent
head = work.parent / 'assets' / 'head'
pattern = re.compile(
    r'targets/(macrodetails/(asian-(fe)?male-(young|old)|'
    r'universal-(fe)?male-(young|old)-averagemuscle-averageweight)|'
    r'head/head-(oval|round|diamond)|nose/nose-width2-incr|'
    r'expression/units/asian/(eye-.*-closure|mouth-corner-puller))\.target\.gz$'
)


def main():
    tree = json.loads((work/'tree.json').read_text())
    head.mkdir(parents=True, exist_ok=True)
    paths = [obj['path'] for obj in tree['tree'] if pattern.search(obj['path'])]
    if not paths:
        raise RuntimeError('No matching targets in tree.json')

    def download(target):
        path = head / Path(target).name
        if path.is_file():
            return
        url = f'https://raw.githubusercontent.com/makehumancommunity/mpfb2/{tree["sha"]}/{target}'
        with tempfile.TemporaryDirectory(dir=head) as tmp:
            part = Path(tmp) / path.name
            subprocess.run(['curl', '--max-time', '40', '-fsSL', '--retry', '3',
                            url, '-o', str(part)], check=True)
            part.replace(path)

    with concurrent.futures.ThreadPoolExecutor(7) as pool:
        list(pool.map(download, paths))
    print(f'Checked {len(paths)} targets.')


if __name__ == '__main__':
    main()
