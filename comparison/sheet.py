"""Build one self-contained comparison page from the four designs' local renders.

usage: python -I sheet.py OUT.html WORK_DIR
Reads WORK_DIR/<folder>/look.png, play.png and WORK_DIR/gen/cost-<key>.json. Standard library only.
"""
import base64
import html
import json
import sys

out, work = sys.argv[1], sys.argv[2]

DESIGNS = [
    ("A", "cad-9723", "A: bare bones", "https://claude.ai/artifact/KfUpkrDimWHR4WnUS4nbEt", [
        "Posts stand on the floor on leveling feet",
        "13 small screws tie the posts to studs",
        "Store-cut plywood boards on bar arms",
        "Plywood desk and jut on bar legs",
    ]),
    ("B", "cad-3a1d", "B: stands on its own", "https://claude.ai/artifact/8BDMejgM6QMk19nu5319nr", [
        "Posts stand on 16 in floor bars",
        "Wall fixings: three anti-tip tethers only",
        "TV hangs on a crossbar between posts",
        "Aluminum trays and IKEA steel shelves",
        "Plywood desk and jut on a bar frame",
    ]),
    ("C", "cad-26ca", "C: folded steel mix", "https://claude.ai/artifact/5npqpwUtWmoK1bpMaBJNjK", [
        "Posts stand on the floor on leveling feet",
        "13 small screws tie the posts to studs",
        "Folded galvanized shelves and flush trays",
        "Birch desk and jut on IKEA legs",
    ]),
    ("D", "cad-1d1f", "D: showpiece", "https://claude.ai/artifact/4bb23L5r1Yd3cPdfzMxctz", [
        "Posts hang on the wall, clear of the floor",
        "36 screws into studs",
        "Folded aluminum shelves bolted to the posts",
        "Birch desk and jut on bar frames",
    ]),
]


def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


rows = []
for key, folder, name, link, facts in DESIGNS:
    total = json.load(open(f"{work}/gen/cost-{key}.json"))["total"]
    rows.append((total, key, folder, name, link, facts))
rows.sort()

parts = []
for total, key, folder, name, link, facts in rows:
    look = b64(f"{work}/{folder}/look.png")
    play = b64(f"{work}/{folder}/play.png")
    lis = "".join(f"<li>{html.escape(t)}</li>" for t in facts)
    parts.append(f"""
<section style="--look:url(data:image/png;base64,{look});--play:url(data:image/png;base64,{play})">
  <div class="txt">
    <h2>{html.escape(name)}</h2>
    <p class="price">About ${int(total + 0.5):,}</p>
    <ul>{lis}</ul>
    <p><a href="{link}">Open the 3D design</a></p>
  </div>
  <figure><div class="pic iso"></div><figcaption>The model</figcaption></figure>
  <figure><div class="pic room"></div><figcaption>In the room</figcaption></figure>
  <figure><div class="pic front"></div><figcaption>Facing the wall</figcaption></figure>
</section>""")

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Shelving wall: four builds compared</title>
<style>
  body {{ font: 15px/1.45 system-ui, "Segoe UI", sans-serif; color: #1c1c1c; background: #f6f5f2; margin: 0; padding: 24px; }}
  h1 {{ font-size: 22px; margin: 0 0 4px; }}
  .sub {{ color: #555; margin: 0 0 20px; max-width: 70ch; }}
  section {{ display: flex; flex-wrap: wrap; gap: 16px; align-items: flex-start; background: #fff; border: 1px solid #dddad2; border-radius: 8px; padding: 16px; margin-bottom: 16px; }}
  .txt {{ width: 250px; flex: 0 0 250px; }}
  h2 {{ font-size: 17px; margin: 0; }}
  .price {{ font-size: 26px; font-weight: 600; margin: 4px 0 8px; }}
  ul {{ margin: 0 0 8px; padding-left: 18px; }}
  li {{ margin-bottom: 2px; }}
  a {{ color: #0b57a4; }}
  figure {{ margin: 0; }}
  figcaption {{ color: #555; font-size: 13px; margin-top: 4px; }}
  .pic {{ background-repeat: no-repeat; border: 1px solid #e3e0d8; border-radius: 4px; }}
  .iso {{ width: 400px; height: 300px; background-image: var(--look); background-size: 800px auto; background-position: 0 0; }}
  .room {{ width: 400px; height: 230px; background-image: var(--play); background-size: 1600px auto; background-position: -1200px -20px; }}
  .front {{ width: 400px; height: 230px; background-image: var(--play); background-size: 1600px auto; background-position: -1200px -520px; }}
  .foot {{ color: #555; font-size: 13px; max-width: 90ch; }}
</style>
</head>
<body>
<h1>Shelving wall: four builds compared</h1>
<p class="sub">Cheapest first. Each one has the same 16 shelves, the corner desk with its jut, and the TV. The white standing desk under the windows is the one being kept.</p>
{''.join(parts)}
<p class="foot">Prices seen December 29, 2026, before sales tax and freight. Each design's cost tab marks which rows are estimates and not quotes. None of these has been load tested: have someone qualified check the design before it is built or loaded.</p>
</body>
</html>
"""

with open(out, "w", encoding="utf-8", newline="\n") as f:
    f.write(page)
print("wrote", out, len(page), "bytes;", ", ".join(f"{k} {t:,.2f}" for t, k, *_ in rows))
