"""Every gallery image must open from disk and belong to this run."""
from pathlib import Path
from html.parser import HTMLParser
import json
import sys
from PIL import Image

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from gallery import art, checks, details, film, out, scene, sha, sheets


class Gallery(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.images = []
        self.frames = {}
        self.shots = None
        self.jumps = []

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag == "a":
            self.links.append(attr["href"])
            assert "data-focus" not in attr or "data-frame" in attr
            if "data-frame" in attr:
                self.frames[attr["href"]] = int(attr["data-frame"]), attr.get("data-focus")
        elif tag == "form" and attr.get("id") == "reel":
            self.shots = json.loads(attr["data-shots"])
        elif tag == "option" and attr.get("value"):
            self.jumps.append(int(attr["value"]))
        elif tag == "img":
            assert attr["alt"].strip()
            self.images.append(attr["src"])


record = json.loads((root / "logs/gallery.json").read_text())
paths = {n+".jpg" for n in (*sheets, *details)}
if not record["preview"]:
    paths.update(n+".jpg" for n in (*film, "過渡"))
    assert record["files"]["Takao-1930-4K.mp4"] == sha(out/"Takao-1930-4K.mp4")
assert record["files"][scene.name] == sha(scene)
assert record["files"]["看圖.html"] == sha(out / "看圖.html")
for name in paths:
    assert record["files"][name] == sha(out / name)
paths.update("../assets/"+p+".png" for _, p in art)
gallery = Gallery()
gallery.feed((out/"看圖.html").read_text())
gallery.close()
assert gallery.links == gallery.images
if record["preview"]:
    assert gallery.shots == [] and not gallery.frames
else:
    shots = [line.split(maxsplit=2) for line in (root/"logs/shots.txt").read_text().splitlines()]
    assert len(shots) == 9 and int(shots[-1][1]) == 1440
    assert gallery.shots == [[int(stop), label] for _, stop, label in shots]
    assert {377, 728, 744, 1052, 1440} <= set(gallery.jumps)
    assert all(1 <= n <= 1440 for n in gallery.jumps)
    assert len(gallery.frames) == len(details) == 32
    sources = {kind: json.loads((checks/kind/"inspection.json").read_text())["views"]
               for kind in ("details", "portraits")}
    for title, key in details.items():
        kind, slug = key.split("/")
        view = sources[kind][slug]
        n, focus = gallery.frames[title+".jpg"]
        assert n == view["frame"] and 1 <= n <= 1440
        assert (root/"frames"/f"{n:04d}.png").is_file()
        point = view["film_point"]
        if point is None:
            assert focus is None and kind == "details", key
        else:
            coords = [float(x) for x in focus.split(",")]
            assert len(coords) == len(point) == 2
            assert all(0 <= a <= 1 and abs(a-b) < 1e-6 for a,b in zip(coords, point))
    for name in ("西裝男子", "堀江町挑夫握擔", "握把與袖褶"):
        assert gallery.frames[name+".jpg"][1], name
assert len(gallery.links) == len(paths) and set(gallery.links) == paths
for rel in paths:
    path = (out / rel).resolve(strict=True)
    assert path.is_relative_to(root)
    with Image.open(path) as im:
        im.load()
        assert im.width >= 640 and im.height >= 240
        if rel == "過渡.jpg":
            assert im.size == (2572, 2180)
        if rel == "握把.jpg":
            assert im.size == (2820, 2900)
        if rel == "握把特寫.jpg":
            assert im.size == (2292, 732)
print("PASS", len(paths), "local images and links")
