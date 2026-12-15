"""Check the single project's local links and deliverables without regenerating them."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
from PIL import Image
import csv
import hashlib
import json
import re
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'src'))
from production import frames, logs, missing, scene

def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

out = root / 'outputs'
docs = [root / 'README.md', root / 'src/README.md', *sorted((root / 'refs').glob('*.md')),
        *sorted(out.glob('*.md'))]
count = 0
for doc in docs:
    for url in re.findall(r'\]\(([^)]+)\)', doc.read_text()):
        link = urlsplit(url)
        if link.scheme or not link.path:
            continue
        target = (doc.parent / unquote(link.path)).resolve()
        assert target.is_relative_to(root) and target.exists(), (doc, url)
        count += 1
print('Verified local links', count, 'in',len(docs),'documents')
meta = json.loads((logs / 'production.json').read_text())
assert meta['scene'] == scene.name and meta['sha256'] == sha256(scene)
assert meta['resolution']==[3840,2160] and meta['frame_count']==1440 and meta['fps']==24
movie = out / 'Takao-1930-4K.mp4'
assert (logs / 'movie.log').read_text().strip().splitlines()[-2:] == ['sha256 ' + sha256(movie), 'PASS']
assert not missing() and len(list(frames.glob('*.png'))) == 1440
with (logs / 'frame-data.csv').open() as stream:
    assert [int(row['frame']) for row in csv.DictReader(stream)] == list(range(1,1441))
for name in ('九景預覽.jpg','步行動作.jpg','搬運動作.jpg'):
    with Image.open(out/name) as image:
        assert image.format == 'JPEG' and image.width >= 1920
        image.verify()
print('Scene and movie hashes match. 1440 UHD frames and three previews verified.')
print('PASS')
