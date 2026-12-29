# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Groma's flat shelves as bolt-on parts for 1 in T-slot posts.

python -I build_shelves_a.py <groma folder> [slug ...]      writes parts/<slug>/*.step and catalog/<slug>.json
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadquery as cq
import tslot as t

ROOT = Path(__file__).resolve().parent.parent
MM = t.MM
# bolt: 3/16 panel + 1/16 washer + 0.097 slot lip = 0.347, so a 1/2 in bolt leaves 0.15 in in the nut and ends 0.25 in into the slot
STEEL = 0.284                      # lb per cubic inch
BIG = (-40, 40, -40, 40)
GROMA = {}                         # filled in main
ARC = lambda deg: math.radians(deg) * (0.158 + 0.42 * 0.1875)      # flat length of a bend, inside radius 0.158


# ---------------------------------------------------------------- widening without disturbing the pattern
def part(wp, x0, x1, dx=0):
    return wp.intersect(t.box(x0, x1, *BIG)).translate((dx * MM, 0, 0))


def add_pitch(wp, p):
    """Lengthen by one repeat, p, of a pattern centred on x = 0. The cuts at +-p/2 are in plain section."""
    return part(wp, -40, p / 2, -p / 2).union(part(wp, -p / 2, p / 2, p / 2)).union(part(wp, p / 2, 40, p / 2)).clean()


def pots_37(g, width, n=4, pitch=8.5):
    """Groma's ends on a plain middle, then its pot hole cut n times at an even pitch."""
    x, half = 12.3, t.bounds(g)[1]
    d = width / 2 - half
    face = part(g, x, x + .02).faces("<X").vals()
    out = part(g, x, 40, d).union(part(g, -40, -x, -d))
    for f in face:
        out = out.union(cq.Workplane(obj=cq.Solid.extrudeLinear(f, cq.Vector(-2 * (x + d) * MM, 0, 0))).translate((d * MM, 0, 0)))
    out = out.clean()
    plug = t.box(-2.6, 2.6, -7.9, -1.2, 1.05, 1.15).cut(g)
    tool = cq.Workplane(obj=cq.Solid.extrudeLinear(plug.faces("<Z").vals()[0], cq.Vector(0, 0, MM))).translate((0, 0, -.5 * MM))
    for i in range(n):
        out = out.cut(tool.translate(((i - (n - 1) / 2) * pitch * MM, 0, 0)))
    return out


# ---------------------------------------------------------------- flat blanks, estimated
def blank(w, front, top_edge, down, back_flat, front_extra=0.0):
    """w = outside width, front = |y| of the front edge or fold, down = deck top to the foot of the end panel."""
    return [round(w + 2 * (down - 2 * .346 + ARC(90)), 1), round(front + front_extra + back_flat, 1)]


LIP = -.601 + ARC(90) + 1.029      # how far back the folded rear lip reaches when flat
RAILLIP = -.601 + ARC(90) + 2.032
TAB = .65

W37 = "The 37 in size is a longer span than Groma drew."
COMMON = ("There is 0.06 in of air between each end and the post. Put a 1/16 in washer on each bolt, between panel and post, "
          "so tightening does not bend the panel. Nobody has built or load tested this part. The upper bolts sit behind the shelf's back edge: reach them "
          "with a short hex key from the side, before the shelf is loaded.")
PLAIN_TRIM = "0.17 in of plain steel taken out near each end, so it fits between the posts"


def spec(name, line, sizes, z=(-5.0, .5), holes=(-4.25, -.25), **k):
    return dict(name=name, line=line, sizes=sizes, z=z, holes=holes, **k)


# sizes: bay -> Groma bay it is made from
S = {
 "two-way-shelf": spec("Two-way shelf", "A plain 8 in deep shelf that bolts on either way up.", {32: 32, 24: 24, 16: 16, 37: 32},
    notes="Still works either way up: the bolts clamp anywhere in the side slot, so turn the shelf over and use the same four holes. "
          "One way up it is a flat shelf. The other way up the ends and back edge stand up around it."),
 "slim-shelf": spec("Slim shelf", "A 4 in deep shelf for jars and paperbacks.", {32: 32, 24: 24, 16: 16, 37: 32}),
 "record-shelf": spec("Record shelf", "A 12 in deep shelf for records, with a cord slot at the back.", {32: 32, 24: 24, 37: 32},
    z=(-12.0, .5), holes=(-11.25, -.25), probe="cord",
    notes="Its front edge is 13.7 in from the wall, 0.2 in inside the middle of the front feet. Records are heavy, so put it low and keep the anti-tip tethers on. "
          "The unchanged Groma shelf on a hook strip stands 0.44 in further out, past the feet: treat that as a tipping concern."),
 "turntable-shelf": spec("Turntable shelf", "A 15 in deep shelf for a turntable, with a cord slot at the back.", {24: 24, 32: 24, 37: 24},
    z=(-13.0, .5), holes=(-12.25, -.25), probe="cord",
    warning="Tipping: the front edge is 16.7 in from the wall. That is 2.8 in past the middle of the front feet and 1.8 in past the end of the floor bars. "
            "Fit the anti-tip tethers, keep it low and put the weight at the back.",
    notes="Groma makes this for a 24 in bay only. The 32 and 37 in sizes are ours."),
 "shelf-with-a-rail": spec("Shelf with a rail", "A shelf with a row of slots along its back edge for Groma hooks.", {32: 32, 24: 24, 16: 16, 37: 32},
    probe="rail"),
 "lit-shelf": spec("Lit shelf", "A shelf whose front edge folds down to hide an LED light bar.", {32: 32, 24: 24, 16: 16, 37: 32}, probe="lip"),
 "lamp-shelf": spec("Lamp shelf", "A shelf with a slot at the back for a lamp cord.", {24: 24, 16: 16, 32: 24, 37: 24}, probe="cord",
    notes="Bring your own small table lamp with a cord. Groma's example is the Mini Glo-Ball; any small lamp works. "
          "Groma makes this in 24 and 16 in. The 32 and 37 in sizes are ours."),
 "pot-shelf": spec("Pot shelf", "A shelf with large holes that hold plant pots by the rim.", {32: 32, 24: 24, 16: 16, 37: 32}, probe="pots",
    notes="Pots are not included. The holes are 4.57 in across: pick pots with a rim wider than that and a body that is narrower. "
          "Holes: 3 in the 32 in size, 2 in 24, 1 in 16, 4 in 37. Water runs straight through, so use pots that do not drip."),
 "glass-shelf": spec("Glass shelf", "Slots that hold stemmed glasses upside down by the foot.", {32: 32, 24: 24, 16: 16, 37: 32}, probe="slots",
    notes="Glasses are not included. Two glasses to a slot, as Groma counts them: 14 in the 32 in size, 10 in 24, 6 in 16, 16 in 37. "
          "Check that the foot of your glass is wider than the slot and the stem is narrower."),
 "wine-shelf": spec("Wine shelf", "A folded cradle that holds wine bottles on their sides.", {32: 32, 24: 24, 16: 16, 37: 32},
    z=(-3.3, .3), holes=(-2.7, -.3), probe="bottles",
    notes="Bottles are not included. It holds 7 in the 32 in size, 5 in 24, 3 in 16, 8 in 37. The end panels are short, so the two bolts are 2.4 in apart, not 4."),
 "bookend-shelf": spec("Bookend shelf", "A shelf with two bookends folded up out of it.", {32: 32, 24: 24, 37: 32}, probe="bookends",
    notes="The bookends leave two openings in the shelf between them. Small things can fall through. In the 37 in size the extra length is outside the bookends."),
 "step-shelf": spec("Step shelf", "A shelf on two levels, 3 in apart.", {32: 32, 24: 24, 16: 16, 37: 32}),
}
LED = ["led-driver-30w", "led-power-cord-11ft", "led-connection-cord", "foam-tape-1/2-in"]


def make(slug, g, bay, src):
    """Hooks off, width set, tabs on. Returns (part, native without hooks, what was done to the width)."""
    W = bay - 1.12
    n = t.strip_hooks(g)
    m, how = n, PLAIN_TRIM
    end = lambda wp: t.bounds(wp)[1] - (1.25 if slug == "wine-shelf" else 1.1)     # plain strip between the notch and the end fold
    if bay == src:
        m = t.resize(m, W, end(m))
    elif slug == "pot-shelf":
        m, how = pots_37(n, W), "37 in: Groma's ends on a longer plain middle, with four of its pot holes 8.5 in apart"
    elif slug in ("shelf-with-a-rail", "glass-shelf", "wine-shelf"):
        p, what = {"shelf-with-a-rail": (5.0, "five more hook slots"), "glass-shelf": (108 / MM, "one more slot"),
                   "wine-shelf": (106.5 / MM, "one more bottle place")}[slug]
        m = add_pitch(n, p)
        m, how = t.resize(m, W, end(m)), f"37 in: made from the 32 in shelf with {what} at the same spacing"
    else:
        m = t.resize(m, W, 9.0 if slug == "bookend-shelf" else 5.0)
        how = f"{bay} in: made from Groma's {src} in shelf by adding plain steel" + ("" if slug in ("two-way-shelf", "slim-shelf", "step-shelf") else " outside the openings")
        if slug == "lit-shelf":
            how = "37 in: made from the 32 in shelf by adding plain steel, light fold included"
    p = t.add_tabs(m, *S[slug]["z"], S[slug]["holes"])
    healed = not all(x.isValid() for x in p.solids().vals())       # Groma's sheet is a hair off 0.1875 in, which can upset the join
    if healed:
        p = cq.Workplane(obj=p.solids().vals()[0].fix())
    return p, n, m, how, healed


# ---------------------------------------------------------------- our own checks
def pieces(wp, box):
    """[x0, x1] of each separate piece of wp inside a thin box."""
    return sorted([s.BoundingBox().xmin / MM, s.BoundingBox().xmax / MM] for s in wp.intersect(t.box(*box)).solids().vals())


def openings(wp, kind):
    """Middle of each opening or feature, found by slicing the part."""
    y = {"cord": (-2.4, -2.2, 1.05, 1.15), "rail": (-.4, -.3, -.6, -.5), "pots": (-4.35, -4.25, 1.05, 1.15),
         "slots": (-7.0, -6.9, 1.05, 1.15), "bottles": None, "bookends": (-4.35, -4.25, 3.0, 3.1), "lip": (-8.3, -8.2, .3, .4)}[kind]
    if kind == "bottles":           # crests of the rear scallops; a bottle lies between two of them
        b = t.bounds(wp)
        p = pieces(wp, (-40, 40, b[2] - 1, -3.0, b[5] - .25, b[5] - .2))
    else:
        p = pieces(wp, (-40, 40, *y))
    if kind == "lip":
        q = [i for i in p if i[1] - i[0] > 1]
        return [round(q[0][0], 3), round(q[0][1], 3)]
    if kind == "bookends":
        return [round((a + b) / 2, 3) for a, b in p]
    if kind == "rail":              # first and last pieces are the end panels, not the slotted edge
        p = p[1:-1]
    return [round((p[i][1] + p[i + 1][0]) / 2, 3) for i in range(len(p) - 1)]


def differs(ours, native):
    """Cubic inches by which our two ends (outer 1 in, all plain and folded shapes there, ahead of the tabs) and, when only
    trimmed, the whole middle differ from Groma's. Want 0."""
    ob, nb = t.bounds(ours)[1], t.bounds(native)[1]
    def sd(a, b):
        return t.volume(a.cut(b)) + t.volume(b.cut(a))
    front = lambda w, x0, x1: w.intersect(t.box(x0, x1, -40, -.6, -40, 40))
    v = [sd(front(ours, ob - 1, 40), front(native, nb - 1, 40).translate(((ob - nb) * MM, 0, 0))),
         sd(front(ours, -40, 1 - ob), front(native, -40, 1 - nb).translate(((nb - ob) * MM, 0, 0)))]
    if ob < nb:
        x = nb - 1.3
        v.append(sd(ours.intersect(t.box(-x, x, *BIG)), native.intersect(t.box(-x, x, *BIG))))
    return round(max(v), 5)


def bolt_heads(wp, holes):
    """Room for a 0.56 in head, 0.2 in high, on the inside of each tab."""
    x = t.bounds(wp)[1] - .189
    return round(sum(t.overlap(wp, cq.Workplane("YZ").center(.25 * MM, z * MM).circle(.28 * MM).extrude(.2 * MM)
                               .translate(((x - .2 if s > 0 else -x) * MM, 0, 0))) for s in (1, -1) for z in holes), 5)


def inner_wires(wp):
    return sum(len(f.innerWires()) for f in wp.faces().vals())


def coat_hook(shelf, bay, where):
    """Groma's coat hook in every slot, resting on the slot's rounded lower corners: shared volume with the shelf, the posts and the bolt heads."""
    hook = t.load(GROMA["dir"] / "parts/coat-hook/coat-hook.step").translate((0, -.195 * MM, -1.249 * MM))
    b = t.bounds(shelf)
    solid = shelf
    for s in (1, -1):
        solid = solid.union(t.post(s * bay / 2, b[4] - 1, b[5] + 1, t.NATIVE_FACE))
        for z in S["shelf-with-a-rail"]["holes"]:
            xi = s * (b[1] - .1875)
            solid = solid.union(t.box(*sorted((xi, xi - s * .2)), 0, .5, z - .25, z + .25))
    return round(sum(t.overlap(solid, hook.translate((x * MM, 0, 0))) for x in where), 5)


def on_strip(g, bay):
    """Least shared volume of the unchanged Groma part with our hook strip, trying its seats."""
    n = 16
    p, s, _ = t.hook_strip(n)
    side = [t.post(sx * bay / 2, -9, 9, t.STRIP_FACE).union(p.translate((sx * bay / 2 * MM, 0, 0))).union(s.translate((sx * bay / 2 * MM, 0, 0)))
            for sx in (1, -1)]
    return min(round(sum(t.overlap(g.translate((0, 0, dz * MM)), q) for q in side), 4) for dz in (.25, .3, .35, .4, .45, .5, .55, .6, .75))


def flat(slug, w):
    if slug == "wine-shelf":       # the panel folds along the sloped rear plate
        return [round(w + 9.1, 1), 7.6]
    down = {"record-shelf": 13.7, "turntable-shelf": 14.7}.get(slug, 6.7)
    front = {"slim-shelf": 4.39, "record-shelf": 12.264, "turntable-shelf": 15.256}.get(slug, 8.327)
    if slug == "step-shelf":       # deck, riser and lower tray in one run
        return blank(w, .256 + 2.883 + 2.496 + 4.252 + 2 * ARC(90), 0, down, TAB)
    if slug == "lit-shelf":
        return blank(w, 7.981, 0, down, LIP, ARC(90) + 1.029)
    return blank(w, front, 0, down, RAILLIP if slug == "shelf-with-a-rail" else LIP)


BENDS = {"lit-shelf": 4, "step-shelf": 4, "bookend-shelf": 5}


def build(slug):
    c = S[slug]
    out = ROOT / "parts" / slug
    out.mkdir(parents=True, exist_ok=True)
    sizes, hows, native = {}, [], {}
    for bay, src in c["sizes"].items():
        g = t.load(GROMA["dir"] / f"parts/{slug}/{slug}-{src}-in.step")
        p, n, m, how, healed = make(slug, g, bay, src)
        path = out / f"{slug}-{bay}-in.step"
        t.save(p, path)
        p = t.load(path)                    # every check below is on the saved file
        hows.append(how) if how not in hows else None
        r = t.check_native(p, bay, c["holes"])
        kind, extra = c.get("probe"), []
        def test(name, value, good):
            r[name] = value
            if not good:
                extra.append(name)
        b, nb = t.bounds(p), t.bounds(n)
        test("holes_native", inner_wires(n) // 2, True)
        # 4 bolt holes and nothing else, unless this size has a longer pattern
        more = {"shelf-with-a-rail": 5, "pot-shelf": 1}.get(slug, 0) if bay != src else 0
        test("holes_ours", inner_wires(p) // 2, inner_wires(p) == inner_wires(n) + 2 * (4 + more))
        test("depth_and_height_kept", True, abs(b[2] - nb[2]) < .002 and abs(b[4] - nb[4]) < .002 and abs(b[5] - nb[5]) < .002)
        # faces in one repeat of the pattern; any other extra face would be a step in the deck
        new = {"shelf-with-a-rail": 5 * 8, "glass-shelf": 7, "wine-shelf": 14, "pot-shelf": 1}.get(slug, 0) if bay != src else 0
        test("extra_faces_at_joints", m.faces().size() - n.faces().size() - new, m.faces().size() - n.faces().size() == new)
        v = differs(p, n)
        test("differs_from_groma_in3", v, v < .002)
        v = bolt_heads(p, c["holes"])
        test("bolt_head_overlap_in3", v, v < 1e-4)
        r["healed"] = healed
        if kind:
            o, q = openings(p, kind), openings(n, kind)
            if kind == "lip":
                test("light_fold_length", round(o[1] - o[0], 2), abs((o[1] - o[0]) - (q[1] - q[0]) - (0 if bay == src else bay - 1.12 - 31.218)) < .01)
            else:
                want = len(q) + ({"rail": 5, "pots": 1, "slots": 1, "bottles": 1}.get(kind, 0) if bay != src else 0)
                gaps = [y - x for x, y in zip(o, o[1:])]
                test("features_native", len(q), True)
                test("features_ours", len(o), len(o) == want)
                test("feature_x", o, True)
                test("evenly_spaced", not gaps or max(gaps) - min(gaps) < .005, not gaps or max(gaps) - min(gaps) < .005)
                test("centred", abs(sum(o)) < .01, abs(sum(o)) < .01)
                if bay == src:
                    test("features_moved_in", round(max(abs(x - y) for x, y in zip(o, q)), 4), max(abs(x - y) for x, y in zip(o, q)) < .002)
        if slug == "shelf-with-a-rail":
            v = coat_hook(p, bay, o)
            test("coat_hook_overlap_in3", v, v < 1e-4)
        if slug == "two-way-shelf":
            f = t.check_native(p.rotate((0, 0, 0), (0, 1, 0), 180), bay, [-z for z in c["holes"]])
            test("upside_down_ok", f["ok"], f["ok"])
        if bay == src:
            v = on_strip(g, bay)
            native[bay] = v
            r["groma_part_on_hook_strip_overlap_in3"] = v
        r["failed"] = extra
        r["ok"] = bool(r["ok"] and not extra)
        hw = [{"id": "bolt-1/4-20x1/2+nut", "qty": 4}, {"id": "washer-1/4-1/16-thick", "qty": 4}]
        if slug == "lit-shelf":
            hw += [{"id": f"led-bar-{ {32: 24, 37: 24, 24: 18, 16: 12}[bay]}-in", "qty": 1}] + [{"id": i, "qty": 1} for i in LED]
        w = b[1] - b[0]
        sizes[str(bay)] = dict(
            files=[dict(path=f"parts/{slug}/{path.name}", qty=1, source="ours", material="steel-0.188", blank_in=flat(slug, w),
                        bends=BENDS.get(slug, 3), holes_tapped=0, countersinks=0, weight_lb=round(t.volume(p) * STEEL, 1))],
            size_in=[round(w, 2), round(b[3] - b[2], 2), round(b[5] - b[4], 2)],
            front_from_wall_in=round(1.7 + t.NATIVE_FACE - b[2], 1), hardware=hw, check=r)
        print(slug, bay, "OK" if r["ok"] else "FAIL", {k: v for k, v in r.items() if k not in ("ok", "valid")}, sizes[str(bay)]["files"][0]["weight_lb"], "lb", flush=True)
    span = W37 + " It has not been load tested, and will bend more than the 32 in one under the same load."
    warn = " ".join(filter(None, [c.get("warning"), span]))
    tail = c.get("notes")
    if slug == "lit-shelf":
        L = {k: v["check"]["light_fold_length"] for k, v in sizes.items()}
        tail = ("Buy the light: an LED bar (2700 K; 24 in long for the 32 and 37 in shelves, 18 in for 24, 12 in for 16), a 30 W driver, a power cord with a switch, a connection cord and "
                "1/2 in foam tape. The bar's clips take wood screws, so on steel they are taped. Groma proposes the tape and has not tried it. A wireless dimmer is optional and not confirmed to pair. "
                f"The fold that hides the bar keeps Groma's length: {L['32']} in, {L['24']} in and {L['16']} in; it is {L['37']} in on the 37 in shelf, so the light stops short of its ends. "
                "Groma calls the 12 in bar a tight fit in the 16 in shelf.")
    if slug == "shelf-with-a-rail":
        N = {k: v["check"]["features_ours"] for k, v in sizes.items()}
        tail = (f"Slots: {N['32']} in the 32 in size, {N['24']} in 24, {N['16']} in 16, {N['37']} in 37, all 1 in apart. Groma's coat hook was placed in every slot in CAD, resting on the slot's lower edge, "
                "and touches neither shelf, posts nor bolt heads. Other hooks were not tried. The slotted edge hides the upper bolts, so fit those before the hooks.")
    fits = bool(native) and max(native.values()) < 1e-3
    cat = dict(slug=slug, name=c["name"], group="shelves", line=c["line"], groma=slug, fit="bolt-on", also_fits=["hook-strip"] if fits else [],
               material="Mild steel, 3/16 in", process=f"laser cut, {BENDS.get(slug, 3)} bends, zinc plated",
               changes=["Hooks cut off", f"Both end panels carried back 0.9 in beside the posts, with two bolt holes each, {abs(c['holes'][1] - c['holes'][0]):.4g} in apart. Same flat piece, no new bend"] + hows,
               warning=warn, notes=" ".join(filter(None, [tail, COMMON])), sizes=sizes)
    (ROOT / "catalog" / f"{slug}.json").write_text(json.dumps(cat, indent=1), encoding="utf8")


if __name__ == "__main__":
    GROMA["dir"] = Path(sys.argv[1])
    for s in sys.argv[2:] or S:
        build(s)
