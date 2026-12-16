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
from production import frames, logs, missing, scene, SAMPLES
from film_repeat import verify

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
assert meta['samples']==SAMPLES
verify()
proofs = json.loads((logs / "film-repeat.json").read_text())["references"]
for folder, total in (("film", 46), ("lift", 6)):
    assert sum(item["folder"] == folder for item in proofs.values()) == total, folder
print("PASS 52 independently rendered original-camera proofs")
assert meta['resolution']==[3840,2160] and meta['frame_count']==1440 and meta['fps']==24
movie = out / 'Takao-1930-4K.mp4'
assert (logs / 'movie.log').read_text().strip().splitlines()[-2:] == ['sha256 ' + sha256(movie), 'PASS']
assert not missing() and len(list(frames.glob('*.png'))) == 1440
with (logs / 'frame-data.csv').open() as stream:
    records=list(csv.DictReader(stream))
    assert [int(row['frame']) for row in records] == list(range(1,1441))
    assert all(int(x['samples'])==SAMPLES and (x['width'],x['height'])==('3840','2160') for x in records)
for name in ('九景預覽.jpg','步行動作.jpg','交會動作.jpg','搬運動作.jpg'):
    with Image.open(out/name) as image:
        assert image.format == 'JPEG' and image.width >= 1920
        image.verify()
screen = root / "checks/screen"
index = json.loads((screen / "index.json").read_text())
assert index["sha256"] == sha256(movie)
for series, first, last in (("film",1,1440), ("crossing",697,744), ("carry",985,1128), ("feet",985,1128)):
    pos = first
    for page, info in sorted(index["pages"].items()):
        if not page.startswith(series + "-"):
            continue
        assert re.fullmatch(series + r"-[0-9]{2}\.jpg",page)
        assert info["start"] == pos and info["end"] == pos+info["rows"]*info["cols"]-1
        with Image.open(screen/page) as image:
            image.load()
            assert image.format=="JPEG" and list(image.size)==info["size"]
        pos=info["end"]+1
    assert pos==last+1,series
print("PASS 1,440 film thumbnails and 336 additional action views")
inspection = root / 'checks/continuity'
survey = json.loads((inspection / 'report.json').read_text())
assert survey['frame_range']==[1,1440] and survey['scored_frames']==1420
assert survey['cut_starts']==[193,385,553,745,865,985,1129,1273]
hits=survey['candidates']
for key,rows in hits.items():
    assert 3 <= int(key) <= 1438 and len(rows) in range(1,4)
    assert all(0<=h['x']<3840 and 0<=h['y']<2160 for h in rows)
assert len(survey['triplets'])==(sum(map(len,hits.values()))+7)//8
for page in survey['triplets']:
    assert re.fullmatch(r'triplets-[0-9]{2,3}\.png',page)
    with Image.open(inspection / page) as image:
        assert image.format=='PNG' and image.width==728
        image.verify()
print('Temporal survey on 1420 frame centres. Inspect candidates visually:', len(hits))
print('Scene and movie hashes match. 1440 UHD frames and four previews verified.')
print('PASS')
