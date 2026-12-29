# SPDX-License-Identifier: AGPL-3.0-or-later
"""Turns groma-tslot/ into everything the site shows: website/site/data/*.json and website/site/models/*.zip.

    python -I website/tools/build.py PATH_TO_GROMA_CLONE [--parts FOLDER] [--out FOLDER] [--strict]

Needs cadquery. Safe to run again at any time: parts or costs that are not there yet are left out and listed at the end.
--strict ends with an error if anything was left out.
"""
import argparse, json, re, sys, zipfile
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import meshes, scene                                            # noqa: E402
from assembly import assemble                                   # noqa: E402

ORDER = ["shelves", "corners", "storage", "desk", "screens", "lights", "rail", "bars", "adapters"]
LABEL = {"shelves": "Shelves", "corners": "Corners", "storage": "Storage", "desk": "Desk", "screens": "Screens", "lights": "Lights", "rail": "Rail", "bars": "Bars", "adapters": "Adapters"}
KEYS = ["37", "32", "24", "16", "one"]
HARDWARE = {
    "bolt-1/4-20x3/8+nut": "1/4-20 x 3/8 in button head bolt, with a T-nut", "bolt-1/4-20x1/2+nut": "1/4-20 x 1/2 in button head bolt, with a T-nut",
    "bolt-1/4-20x5/8+nut": "1/4-20 x 5/8 in button head bolt, with a T-nut", "bolt-1/4-20x3/4+nut": "1/4-20 x 3/4 in button head bolt, with a T-nut",
    "corner-bracket-10s": "10 series corner bracket, with its bolts and nuts", "bar-1010-per-in": "1 x 1 in T-slot bar, by the inch",
}
NOTICE = """Erect or Set: Groma parts changed to fit 1 in, 10 series T-slot posts
https://github.com/ptitty12/erect_or_set

{name}, {size}
{files}

Based on Groma, https://github.com/callil/groma (parts version 1.5, commit 722ccd3)
Copyright 2026 github.com/callil. Changes copyright 2026 the Erect or Set contributors.
Licensed under CERN-OHL-S v2 (see LICENSE). You may make, change and sell these parts. If you pass on a changed
design, or things made from it, share its files under the same license.

What was changed, December 2026:
{changes}

No warranty. Nothing here has been built or load tested, and no weight rating is given.
"""


def hw_text(i):
    if i in HARDWARE:
        return HARDWARE[i]
    m = re.match(r"bolt-(\S+?)x([\d/.-]+)\+nut$", i)
    if m:
        return f"{m[1]} x {m[2]} in bolt, with a T-nut"
    s = i.replace("-", " ").replace("+", " and ")
    return s[0].upper() + s[1:]


def _mesh(a):
    try:
        return a[0], meshes.from_step(a[1], a[2]), None
    except Exception as e:                                      # one bad file must not stop the rest
        return a[0], None, f"{a[1]}: {e}"


def cost_of(costs, slug, key):
    """One size's cost, however the keys are written. Numbers only where there are numbers."""
    c = (costs.get("parts") or {}).get(slug) or {}
    c = c.get(key) or c.get(key + "-in") or (next(iter(c.values())) if len(c) == 1 and key == "one" else None)
    return c if isinstance(c, dict) else None


def crop(bits, shapes):
    """A long thin part is a stick in the parts grid, so only its last 14 in are drawn there."""
    lo = [min(shapes[b[0]]["lo"][a] + b[1 + a] for b in bits) for a in range(3)]
    hi = [max(shapes[b[0]]["hi"][a] + b[1 + a] for b in bits) for a in range(3)]
    d = [h - l for l, h in zip(lo, hi)]
    a = d.index(max(d))
    if d[a] < 11 * sorted(d)[1] or d[a] < 500:
        return []
    return [[b[0], a, round(hi[a] - 14 * 25.4 - b[1 + a], 2)] for b in bits]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("groma", type=Path)
    ap.add_argument("--parts", type=Path, default=HERE.parents[1] / "groma-tslot")
    ap.add_argument("--out", type=Path, default=HERE.parent / "site")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    cache, left = HERE / ".cache", []
    if not (a.groma / "parts").is_dir():
        sys.exit(f"No Groma clone at {a.groma}")
    where = lambda f: a.groma / f["path"].split("/", 1)[1] if f.get("source") == "groma" or f["path"].startswith("groma/") else a.parts / f["path"]

    # ---------- the catalog
    cat = []
    for p in sorted((a.parts / "catalog").glob("*.json")):
        if p.name.startswith("_"):
            continue
        try:
            c = json.loads(p.read_text("utf-8"))
            c["sizes"], c["slug"], c["name"]
            cat.append(c)
        except Exception as e:                                  # someone may be half way through writing it
            left.append(f"catalog/{p.name}: {e!r}")
    try:                                                        # Groma parts that posts and adapters replace
        spare = json.loads((a.parts / "catalog/_not-needed.json").read_text("utf-8"))
    except Exception:
        spare = []
    try:
        costs = json.loads((a.parts / "costs.json").read_text("utf-8"))
    except Exception as e:
        costs = {}
        left.append(f"costs.json: {e!r}")
    cat.sort(key=lambda c: (ORDER.index(c.get("group")) if c.get("group") in ORDER else 99, c["name"].lower()))

    # ---------- meshes, one for each STEP file
    jobs = {}
    for c in cat:
        for s in c["sizes"].values():
            for f in s.get("files", []):
                p = where(f)
                if not p.is_file():
                    left.append(f"{c['slug']}: no file {f['path']}")
                elif p.suffix.lower() in (".step", ".stp"):
                    jobs[f["path"]] = (f["path"], str(p), str(cache))
    shapes, wood, failed = {}, {}, set()
    for c in cat:
        for s in c["sizes"].values():
            for f in s.get("files", []):
                m = f.get("material", "")
                wood[f["path"]] = "wood_" if m.startswith("wood") else "glass_" if m.startswith(("glass", "acrylic", "poly")) else ""
    name = lambda path: wood.get(path, "") + re.sub(r"\.(step|stp)$", "", path.split("parts/", 1)[-1]).replace("/", ":")
    with Pool(3) as pool:
        for path, o, err in pool.imap_unordered(_mesh, jobs.values()):
            if err:
                left.append(err)
                failed.add(path)
            else:
                if name(path).startswith("glass_"):
                    o = {**o, "col": "#cfe3df"}
                shapes[name(path)] = o

    for n in {f"aux:bar-x-{b - 1}" for b in (16, 24, 32, 37)}:          # the plain bars some adapters bolt to
        shapes[n] = meshes.pack(scene.tslot(int(n.rsplit("-", 1)[1])).rotate((0, 0, 0), (0, 1, 0), 90).val(), col="#c3c9cd")

    shapes.update(scene.bare())

    # ---------- the parts, their files and their zips
    models = a.out / "models"
    models.mkdir(parents=True, exist_ok=True)
    (a.out / "data").mkdir(parents=True, exist_ok=True)
    licence = (a.parts / "LICENSE").read_text("utf-8")
    parts, zips, crops = [], set(), []
    for c in cat:
        sizes = {}
        for key in [k for k in KEYS if k in c["sizes"]] + [k for k in c["sizes"] if k not in KEYS]:
            s = c["sizes"][key]
            files = [f for f in s.get("files", []) if f["path"] in jobs and f["path"] not in failed]
            bits = assemble(c["slug"], key, [(name(f["path"]), f.get("qty", 1), f["path"]) for f in files], shapes)
            for b in bits:                                  # turn a shape once, here, so the page need not
                if b[4]:
                    n = b[0] + "!" + "".join("n" if v < 0 else str(int(v)) for v in b[4])
                    shapes[n], b[0] = scene.turned(shapes[b[0]], b[4]), n
                b.pop()
            if not bits:
                left.append(f"{c['slug']} {key}: nothing to draw")
                continue
            crops += crop(bits, shapes)
            z = f"erect-or-set-{c['slug']}" + ("" if key == "one" else f"-{key}-in" if key.isdigit() else f"-{key}") + ".zip"
            with zipfile.ZipFile(models / z, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as q:
                def put(n, data):                               # a fixed date, so the same parts give the same zip
                    i = zipfile.ZipInfo(n, (2026, 12, 29, 0, 0, 0))
                    i.compress_type, i.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
                    q.writestr(i, data)
                for f in files:
                    put(Path(f["path"]).name, where(f).read_bytes())
                put("LICENSE.txt", licence)
                put("NOTICE.txt", NOTICE.format(name=c["name"], size="one size" if key == "one" else f"{key} in long" if c["slug"].startswith("hook-strip") else f"for {key} in bays" if key.isdigit() else key.replace("-", " "),
                    files="\n".join(f"- {Path(f['path']).name}: make {f.get('qty', 1)}" + (" (Groma's file, not changed)" if f.get("source") == "groma" else "") for f in files),
                    changes="\n".join("- " + x for x in c.get("changes") or ["Nothing."])))
            zips.add(z)
            k = cost_of(costs, c["slug"], key)
            if costs and not k:
                left.append(f"{c['slug']} {key}: no cost")
            ok = (s.get("check") or {}).get("ok")
            w = [f.get("weight_lb") for f in s.get("files", [])]
            sizes[key] = {"bits": bits, "size": s.get("size_in"), "front": s.get("front_from_wall_in"), "zip": z, "kb": round((models / z).stat().st_size / 1024),
                "files": [[Path(f["path"]).name, f.get("qty", 1), f.get("source", "ours"), f.get("material"), f.get("blank_in"), f.get("bends")] for f in files],
                "rails": (s.get("check") or {}).get("rail_bays"),
                "lb": round(sum(x * f.get("qty", 1) for x, f in zip(w, s["files"])), 1) if w and all(isinstance(x, (int, float)) for x in w) else None,
                "hw": [[h.get("qty", 1), h["id"]] for h in s.get("hardware") or []], "ok": ok, "cost": k}
        if sizes:
            parts.append({**{k: c.get(k) for k in ("slug", "name", "group", "line", "groma", "fit", "also_fits", "material", "process", "changes", "warning", "notes")}, "sizes": sizes})
    for z in models.glob("*.zip"):
        if z.name not in zips:
            z.unlink()

    dump = lambda f, o: (a.out / "data" / f).write_text(json.dumps(o, separators=(",", ":"), ensure_ascii=False), "utf-8")
    hero = scene.build(parts, shapes)
    ids = sorted({h[1] for p in parts for s in p["sizes"].values() for h in s["hw"]})
    groups = [g for g in ORDER if any(p["group"] == g for p in parts)]
    groups += sorted({p["group"] for p in parts} - set(groups))
    dump("parts.json", {"asof": costs.get("asof"), "about": costs.get("about"), "fit": costs.get("fit"), "groups": [[g, LABEL.get(g, str(g).capitalize())] for g in groups], "not_needed": spare, "hardware": {i: hw_text(i) for i in ids}, "parts": parts})
    dump("shapes.json", {"shapes": shapes, "crops": crops})
    dump("fits.json", scene.fits(shapes, meshes.from_step(a.groma / "parts/two-way-shelf/two-way-shelf-32-in.step", cache)))
    dump("hero.json", hero)
    print(f"{len(parts)} parts, {len(zips)} zips, {len(shapes)} shapes, {sum(1 for p in parts for s in p['sizes'].values() if s['cost'])} costs")
    if left:
        print(f"Left out ({len(left)}):", *left, sep="\n  ")
        if a.strict:
            sys.exit(1)


if __name__ == "__main__":
    main()
