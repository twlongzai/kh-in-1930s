"""Publish a single set of previews from verified inspection cameras and the current film."""
from html import escape
from pathlib import Path
import argparse
import json
import shutil
import subprocess

from production import root, scene
from hashlib import file_digest

out = root / "outputs"
checks = root / "checks"
harbour = {
    "西泊位貨輪": "details/ship0", "中泊位貨輪": "details/ship1", "東泊位貨輪": "details/ship2",
    "岸線貨列": "details/rail", "篷車裝載": "details/van",
    "屋頂鳥瞰": "details/roofs", "街廓俯視": "details/blocks",
}
handling = {
    "頭巾工": "details/east", "草帽工": "details/west", "握把與袖褶": "details/carry",
    "草履與褲腳": "details/feet", "草帽工耳頸": "portraits/west-1052",
    "堀江町挑夫握擔": "portraits/porter-0377", "碼頭挑夫": "portraits/dockporter-1112",
}
people = {
    "西裝男子側望": "portraits/clerk-0715", "西裝男子垂眼": "portraits/clerk-0727",
    "西裝男子眨眼": "portraits/clerk-0728", "西裝男子睜眼": "portraits/clerk-0729",
    "西裝男子回望": "portraits/clerk-0737", "西裝男子": "portraits/clerk-0744",
    "市場挑夫": "portraits/farmer-0232", "糖攤前": "portraits/sugar-0263",
    "商人": "portraits/merchant-0340", "市場女子": "portraits/lady-0340",
    "街口商人": "portraits/broker-0340", "街口交談": "portraits/client-0340",
    "提箱行人": "portraits/gentry-0713", "扛貨行人": "portraits/laborer-0496", "持冊行人": "portraits/teacher-0640",
    "白帽學生": "portraits/student-0744", "灰衣商人": "portraits/vendor-0737",
    "州廳前": "portraits/official-0827",
}
details = {**people, **handling, **harbour}
film = ("九景預覽", "步行動作", "交會動作", "搬運動作")
sheets = ("場景試渲", "握把", "握把特寫")
art = (
    ("頭巾工近景", "transfer/portrait"), ("握把與袖褶", "transfer/grip"),
    ("草履落步", "transfer/step"), ("抬箱過軌", "transfer/pair"),
    *((n, "illustrations/" + n) for n in ("屋瓦與街廓", "1052-碼頭抬箱", "1377-商船泊地", "合力搬運", "商船靠岸")),
)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def jpeg(src, name, filters="null"):
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-xerror", "-y", "-i", src,
                    "-vf", filters, "-frames:v", "1", "-q:v", "1", out / (name + ".jpg")], check=True)


def grip_close_up():
    # Use the camera PNGs directly. Keep all four hands, with the two
    # ends side by side and the two stages of the lift in separate rows.
    inputs = []
    for f in (1024, 1052):
        for side in ("left", "right"):
            inputs.extend(["-i", checks / f"lift/details/{f}-{side}.png"])
    crops = ";".join(f"[{i}:v]crop=1144:364:132:58[g{i}]" for i in range(4))
    sheet = "[g0][g1][g2][g3]xstack=inputs=4:layout=0_0|w0+4_0|0_h0+4|w0+4_h0+4:fill=0x222222"
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-xerror", "-y", *inputs,
                    "-filter_complex", crops + ";" + sheet, "-frames:v", "1", "-q:v", "1",
                    out / "握把特寫.jpg"], check=True)


def publish(preview):
    view_frames = {}
    points = {}
    scene_hash = sha(scene)
    for subdir, manifest in (("film", "review"), ("lift", "review"),
                             ("details", "inspection"), ("portraits", "inspection")):
        record = json.loads((checks / subdir / (manifest + ".json")).read_text())
        for label, view in record.get("views", {}).items():
            key = f"{subdir}/{label}"
            view_frames[key] = view["frame"]
            if view.get("film_point") is not None:
                u, v = view["film_point"]
                assert 0 <= u <= 1 and 0 <= v <= 1
                points[key] = f"{u:.7f},{v:.7f}"
            if sha(checks / subdir / (label + ".png")) != view["sha256"]:
                raise ValueError(f"Changed inspection image {subdir}/{label}")
        if record["scene_sha256"] != scene_hash:
            raise ValueError(f"{subdir} belongs to another scene")
    for title, path in details.items():
        jpeg(checks / (path + ".png"), title)
    shutil.copyfile(checks / "film/all.jpg", out / "場景試渲.jpg")
    shutil.copyfile(checks / "lift/details/grips.jpg", out / "握把.jpg")
    grip_close_up()
    if not preview:
        # The first select index is zero-based. Preserve all 24 consecutive approach/release poses.
        expr = r"select=between(n\,994\,1005)+between(n\,1112\,1123)"
        jpeg(out / "Takao-1930-4K.mp4", "過渡", expr+",scale=640:-2:flags=lanczos,tile=4x6:padding=4:color=0x171914")
    write_page(preview, view_frames, points)
    hashes = {p.name:sha(p) for p in sorted(out.iterdir()) if p.suffix in (".jpg", ".mp4", ".blend", ".html")}
    (root / "logs/gallery.json").write_text(json.dumps(dict(files=hashes, preview=preview),
                                                       ensure_ascii=False, indent=2)+"\n")
    print("Gallery:", out / "看圖.html")


def write_page(preview, view_frames, points):
    """Map each technical still to the source frame, without duplicating UHD files."""
    panels = [("原鏡位與握把", [(n, n+".jpg") for n in sheets])]
    if not preview:
        panels.insert(0, ("成片取樣", [(n, n+".jpg") for n in (*film, "過渡")]))
    for group, titles in (("西裝男子與市街行人", people), ("搬運與手勢", handling), ("貨輪、貨列與街廓", harbour)):
        panels.append((group, [(n, n+".jpg") for n in titles]))
    panels.append(("獨立生成重繪", [(n, "../assets/"+p+".png") for n, p in art]))
    templates = root / "src" / "gallery"
    header = (templates / "header.html").read_text()
    shots = []
    if not preview:
        for row in (root / "logs/shots.txt").read_text().splitlines():
            start, stop, title = row.split(maxsplit=2)
            assert int(start) == (shots[-1][0] + 1 if shots else 1)
            shots.append([int(stop), title])
        assert len(shots) == 9 and shots[-1][0] == 1440
    page = [header.replace("<!--SHOTS-->", escape(json.dumps(shots, ensure_ascii=False)))]
    for index, (label, items) in enumerate(panels, 1):
        page.append(f'<section><h2><span>{index:02}</span>{label}</h2><div class="grid">')
        for name, path in items:
            if not (out / path).is_file():
                raise FileNotFoundError(path)
            p = escape(path)
            caption = escape(name)
            pair = details.get(name, "") if not path.startswith("../") else ""
            frame = view_frames[pair] if pair else None
            suffix = f"第 {frame} 格" if frame else ""
            native = f' data-frame="{frame}"' if frame and not preview else ""
            if native and pair in points:
                native += f' data-focus="{points[pair]}"'
            form = ' class="portrait"' if pair.startswith("portraits/") else ""
            page.append(f'<a href="{p}"{form}{native}><img src="{p}" alt="{caption}" aria-hidden="true" loading="lazy">'
                        f'<span>{caption}</span><small>{suffix}</small></a>')
        page.append("</div></section>")
    page.append((templates / "footer.html").read_text().rstrip("\n"))
    (out / "看圖.html").write_text("\n".join(page) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true")
    publish(parser.parse_args().preview)
