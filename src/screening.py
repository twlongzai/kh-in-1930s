"""Decode the complete film into consecutive pages for independent review."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess as sp

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name', nargs='?', default='screen', help='new folder under checks')
    name = parser.parse_args().name
    folder = ROOT / 'checks' / name
    if not re.fullmatch('[A-Za-z0-9_-]+', name) or folder.exists() or folder.parent.is_symlink():
        parser.error('Choose a new directory name under checks')
    movie = ROOT / 'outputs/Takao-1930-4K.mp4'
    with movie.open('rb') as f:
        digest = hashlib.file_digest(f, 'sha256').hexdigest()
    lines = (ROOT / 'logs/movie.log').read_text().splitlines()
    if lines[-2:] != ['sha256 '+digest, 'PASS']:
        parser.error('Use the movie already verified by tests/movie.py')
    folder.mkdir(parents=True)
    pages = {}
    # Source coordinates below are UHD pixels. Crop before resizing.
    def series(prefix, start, end, crop, width, rows, cols):
        first = start - 1
        count, leftover = divmod(end-first, rows*cols)
        assert count > 0 and not leftover
        filters = f'trim=start_frame={first}:end_frame={end},setpts=PTS-STARTPTS,'
        if crop:
            filters += 'crop='+crop+','
        filters += f'scale={width}:-2:flags=lanczos,tile={cols}x{rows}:padding=2:color=0x141618'
        sp.run(['ffmpeg','-v','error','-nostdin','-xerror','-hwaccel','videotoolbox',
                '-i',str(movie),'-map','0:v:0','-vf',filters,'-fps_mode','passthrough',
                '-q:v','1',str(folder/f'{prefix}%02d.jpg')],check=True)
        files = sorted(folder.glob(prefix+'*.jpg'))
        assert len(files) == count
        for i, path in enumerate(files):
            lo = start + i*rows*cols
            with Image.open(path) as img:
                img.load()
                assert img.width == width*cols+2*(cols-1)
                pages[path.name] = dict(start=lo, end=lo+rows*cols-1, rows=rows, cols=cols,
                                        source_crop=crop or 'full', size=img.size)
        print(prefix,start,end,len(files),'pages',flush=True)

    from proofs import proof
    proof('交會動作.jpg',[697,707,717,721,737,744],3,800,'crop=1792:1008:2016:1072,')
    series('film-',1,1440,'',256,12,10)
    series('crossing-',697,744,'1792:1008:2016:1072',464,6,4)
    series('carry-',985,1128,'',464,6,4)
    series('feet-',985,1128,'3136:880:352:1280',536,6,4)
    assert sum(row['end']-row['start']+1 for row in pages.values()) == 1776
    (folder/'index.json').write_text(json.dumps(dict(sha256=digest,pages=pages),indent=2)+'\n')
    print('PASS 1440 film thumbnails, 48 street crops, 144 full and 144 lower-body views')


if __name__ == '__main__':
    main()
