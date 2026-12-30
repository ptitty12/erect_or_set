# SPDX-License-Identifier: AGPL-3.0-or-later
"""STEP files and small solids, turned into the compact shapes that wall.js draws (its shapes.json format)."""
import base64, hashlib, json, struct
from pathlib import Path
import cadquery as cq

VERSION = "4"


def pack(solid, crease=0.88, tol=0.12, ang=0.36, col=None):
    """{c, lo, hi, p, i, l}: corners as 16-bit steps between lo and hi, triangles, no extra lines. Millimetres."""
    v, t = solid.tessellate(tol, ang)
    pts = [(p.x, p.y, p.z) for p in v]
    lo = [min(p[a] for p in pts) for a in range(3)]
    hi = [max(p[a] for p in pts) for a in range(3)]
    hi = [h if h - l > 1e-3 else l + 1e-3 for l, h in zip(lo, hi)]
    seen, new, flat = {}, [], []
    for p in pts:                                   # faces share corners, so an edge knows both its sides
        q = tuple(round((p[a] - lo[a]) / (hi[a] - lo[a]) * 65535) for a in range(3))
        if q not in seen:
            seen[q] = len(seen)
            flat += q
        new.append(seen[q])
    tri = []
    for a, b, c in t:
        a, b, c = new[a], new[b], new[c]
        if a != b and b != c and a != c:
            tri += [a, b, c]
    if len(seen) > 65535:
        raise ValueError("too many corners for a 16-bit index")
    b64 = lambda L: base64.b64encode(struct.pack(f"<{len(L)}H", *L)).decode()
    o = {"c": crease, "lo": [round(x, 3) for x in lo], "hi": [round(x, 3) for x in hi], "p": b64(flat), "i": b64(tri), "l": ""}
    if col:
        o["col"] = col
    return o


def from_step(path, cache, small=False):
    """The shape in a STEP file. Kept in `cache` by the file's own content, so a second run is quick."""
    path, cache = Path(path), Path(cache)
    key = hashlib.sha256((VERSION + ("s" if small else "")).encode() + path.read_bytes()).hexdigest()[:24]
    f = cache / (key + ".json")
    if f.exists():
        return json.loads(f.read_text())
    solids = cq.importers.importStep(str(path)).solids().vals()
    o = None
    # coarser until it is a sensible size. small: one piece of many in a part, so it gets less
    for tol, ang in ((0.2, 0.42), (0.4, 0.6), (0.8, 0.8), (1.5, 1.1)) if small else ((0.12, 0.36), (0.3, 0.45), (0.8, 0.5)):
        o = pack(cq.Compound.makeCompound(solids), tol=tol, ang=ang)
        if len(o["i"]) < (14000 if small else 90000):
            break
    cache.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(o, separators=(",", ":")))
    return o
