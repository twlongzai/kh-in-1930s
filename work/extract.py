"""Restore missing head atlases from an optional local MakeHuman CC0 system ZIP."""
from pathlib import Path
from zipfile import ZipFile
import argparse
import re

work = Path(__file__).resolve().parent
head = work.parent / 'assets' / 'head'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, nargs='?', default=work/'system.zip')
    args = parser.parse_args()
    needed = {f'{age}_asian_{sex}' for age in ('young', 'middleage', 'old')
              for sex in ('male', 'female') if not (head/f'{age}_asian_{sex}.png').is_file()}
    if not needed:
        print('All six face atlases are present.')
        return
    if not args.archive.is_file():
        parser.error(f'Pass the path of makehuman_system_assets_cc0.zip. Missing: {sorted(needed)}')
    head.mkdir(parents=True, exist_ok=True)
    with ZipFile(args.archive) as archive:
        for member in archive.namelist():
            match = re.fullmatch(r'skins/([^/]+)/[^/]+\.png', member)
            if match and match[1] in needed:
                (head / (match[1] + '.png')).write_bytes(archive.read(member))
                needed.remove(match[1])
    if needed:
        raise RuntimeError(f'Missing face atlases in archive: {sorted(needed)}')


if __name__ == '__main__':
    main()
