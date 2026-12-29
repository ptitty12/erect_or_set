# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Drawers, boards, bars, screens, desk and lights from Groma, made to bolt to 1 in, 10 series T-slot.

Run: python -I build_units.py <groma folder> [slug ...]      no slug = all of them (about 3 minutes)
Writes parts/<slug>/*.step and catalog/<slug>.json. Axes and units as in tslot.py: inches here, mm in the files.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import cadquery as cq
import tslot as t
from tslot import MM, NATIVE_FACE, box, bounds, overlap, volume

ROOT = Path(__file__).resolve().parent.parent
G = None                                # Groma's parts folder, set in main()
WALL = 1.45                             # y of the wall behind bolt-on parts: posts stand 0.7 in off it
FEET = 13.95                            # front feet, inches from the wall
YC = NATIVE_FACE + 0.5                  # y of the post's side slot
B = 50                                  # bigger than anything here
DENSITY = {"steel": 0.2836, "al5052": 0.0968, "wood": 0.0237, "rod": 0.2836}
BOLT = "bolt-1/4-20x1/2+nut"
LONG = "bolt-1/4-20x5/8+nut"            # 1/4 in plate with a washer behind it
WASHER = "washer-1/4-1/16-thick"
GAP = "A 1/16 in washer goes on each bolt between the end panel and the post, to fill the gap there. Without it, tightening bends the panel. "
SPAN37 = "The 37 in size is wider than anything Groma drew. That span has not been tested."
UNTESTED = "Nothing here has been built or load tested."


# ---------- geometry helpers ----------
def groma(rel):
    return t.load(G / (rel + ".step"))


def strip_ends(wp, x):
    """Take the hooks off the ends only (|x| > x), so a foot in the middle that reaches the wall is kept."""
    for s in (1, -1):
        wp = wp.cut(box(*sorted((s * x, s * B)), -0.2565, 3, -B, B))
    return wp


def gap_bolts(n, thick=0.1875):
    """n bolts through a panel that stands 1/16 in off the post. Under the rule in SPEC.md, or it stops."""
    length, i = (.5, BOLT) if thick < .2 else (.625, LONG)
    into, thread = length - thick - .0625, length - thick - .0625 - .097
    if into > .33 or thread < .15:
        raise ValueError("bolt length")
    return [(i, n), (WASHER, n)]


def tabs(wp, spans, thick=0.1875, sides=(1, -1)):
    """Like tslot.add_tabs, but several tabs an end, a chosen side, and flat plates: sides=(0,) is a plate at x = 0.
    spans = [(z0, z1, [bolt z, ...]), ...]"""
    b = bounds(wp)
    for s in sides:
        x0, x1 = (b[0], b[0] + thick) if s < 0 else (b[1] - thick, b[1]) if s > 0 else (-thick / 2, thick / 2)
        for z0, z1, holes in spans:
            tab = box(x0, x1, -0.6, YC + 0.4, z0, z1).edges("|X and >Y").fillet(0.25 * MM)
            for z in holes:
                tab = tab.cut(rod(t.HOLE / 2, x0 - 1, x1 + 1, YC, z))
            wp = wp.union(tab)
    return heal(wp.clean())


def heal(wp):
    if all(s.isValid() for s in wp.solids().vals()):
        return wp
    return cq.Workplane(obj=cq.Compound.makeCompound([s.fix() for s in wp.solids().vals()]))


def rod(r, x0, x1, y, z):
    return cq.Workplane("YZ").center(y * MM, z * MM).circle(r * MM).extrude((x1 - x0) * MM).translate((x0 * MM, 0, 0))


def differ(a, b, *region):
    """Volume, cubic inches, that is in one of two parts and not in the other, inside a box."""
    q = box(*region)
    a, b = a.intersect(q), b.intersect(q)
    if not a.solids().vals() or not b.solids().vals():      # cut() on an empty result would fall back to the whole part
        return round(volume(a) + volume(b), 5)
    return round(volume(a.cut(b)) + volume(b.cut(a)), 5)


def same_features(old, new, x, back=-.62):
    """The middle (|x| < cut) must be untouched and each end must have moved as one piece. Tabs and hooks left out."""
    d = bounds(new)[1] - bounds(old)[1]
    lo = min(bounds(old)[4], bounds(new)[4]) - 1
    r = differ(old, new, -x, x, -B, B, lo, B)
    e = x + max(0, -d) + 1e-4
    for s in (1, -1):
        r += differ(old.translate((s * d * MM, 0, 0)), new, *sorted((s * (e + d), s * B)), -B, back, lo, B)
        # and all the way back, up to the end panel, so flanges beside the posts count too
        if back < B:
            r += differ(old.translate((s * d * MM, 0, 0)), new, *sorted((s * (e + d), s * (bounds(new)[1] - .4))), back, B, lo, B)
    if d > 0:                           # added metal: its section must be Groma's section at x, all the way along
        for s in (1, -1):
            thin = (x, x + .02)
            for k in (.001, d / 2, d - .021):
                a = old.intersect(box(*sorted((s * thin[0], s * thin[1])), -B, B, lo, B)).translate((s * k * MM, 0, 0))
                r += differ(a, new, *sorted((s * (x + k), s * (x + k + .02))), -B, B, lo, B) * 50 * d / 3
    return round(r, 5)


def mirror(wp):
    return wp.mirror("YZ")


def check_plate(wp, holes, thick, x_shift=None):
    """check_native for a part that bolts to the side of ONE post. The plate's flat face lies on the post, no gap."""
    b = bounds(wp)
    post = t.post(0.5 + thick / 2 if x_shift is None else x_shift, b[4] - 2, b[5] + 2, NATIVE_FACE)
    pins, metal = 0, True
    for z in holes:
        p = rod(.125, -.6, thick / 2 + .3, YC, z)
        pins += overlap(wp, p) + overlap(post, p)
        metal &= overlap(wp, rod(.3, -.6, .6, YC, z)) > .01
    v = [s.isValid() for s in wp.solids().vals()]
    hit = overlap(wp, post)
    r = dict(thickness=thick, solids=len(v), valid=all(v), post_overlap_in3=round(hit, 5),
             bolt_overlap_in3=round(pins, 5), bolt_spacing_in=round(max(holes) - min(holes), 2), volume_in3=round(volume(wp), 2))
    r["ok"] = r["valid"] and len(v) == 1 and hit < 1e-4 and pins < 1e-4 and metal and r["bolt_spacing_in"] >= 2
    return r


def check_strip(wp, bay=None):
    """Groma's own part against our hook strip and post: least overlap at any of four heights inside one slot pitch."""
    b = bounds(wp)
    n = 2 * math.ceil((b[5] - b[4]) / 2) + 4
    plate, spacer, _ = t.hook_strip(n)
    mid = round((b[4] + b[5]) / 2)
    out = []
    for dz in (0, .25, .5, .75):
        hit = 0
        for x in ((bay / 2, -bay / 2) if bay else (t.COL,)):
            at = (x * MM, 0, (mid + dz) * MM)
            hit += overlap(wp, plate.translate(at)) + overlap(wp, spacer.translate(at))
            hit += overlap(wp, t.post(x, b[4] - 2, b[5] + 2, t.STRIP_FACE))
        out.append(hit)
    return round(min(out), 5)


# ---------- catalog helpers ----------
def flat(lengths, bends, thick, r=0.158):
    """Flat length from outside sizes: K factor 0.44, 90 degree bends."""
    return round(sum(lengths) - bends * (2 * (r + thick) - math.pi / 2 * (r + .44 * thick)), 2)


def entry(wp, slug, name, material, blank, bends=0, tapped=0, cs=0, qty=1):
    p = ROOT / "parts" / slug / (name + ".step")
    p.parent.mkdir(parents=True, exist_ok=True)
    t.save(wp, p)
    back = t.load(p)                    # what a shop will open
    if not all(s.isValid() for s in back.solids().vals()):
        raise ValueError(name + " is not valid when read back")
    if len(back.solids().vals()) != len(wp.solids().vals()) or abs(volume(back) - volume(wp)) > 1e-3:
        raise ValueError(name + " changed when saved")
    return dict(path=f"parts/{slug}/{name}.step", qty=qty, source="ours", material=material, blank_in=list(blank),
                bends=bends, holes_tapped=tapped, countersinks=cs,
                weight_lb=round(volume(wp) * DENSITY[material.split("-")[0]], 1))


def original(rel, material, blank, bends=0, tapped=0, cs=0, qty=1):
    return dict(path=f"groma/parts/{rel}.step", qty=qty, source="groma", material=material, blank_in=list(blank),
                bends=bends, holes_tapped=tapped, countersinks=cs,
                weight_lb=round(volume(groma(rel)) * DENSITY[material.split("-")[0]], 1))


def size(files, wp, hardware, check, wall=True):
    b = bounds(wp)
    return dict(files=files, size_in=[round(b[1] - b[0], 2), round(b[3] - b[2], 2), round(b[5] - b[4], 2)],
                front_from_wall_in=round(WALL - b[2], 2) if wall else None,
                hardware=[dict(id=i, qty=q) for i, q in hardware if q], check=check)


def write(slug, name, group, line, fit, sizes, changes, material, process, warning=None, notes=None, also=(), src="same"):
    bad = [k for k, v in sizes.items() if not v["check"].get("ok")]
    d = dict(slug=slug, name=name, group=group, line=line, groma=slug if src == "same" else src, fit=fit, also_fits=list(also),
             material=material, process=process, changes=changes, warning=warning, notes=notes, sizes=sizes)
    (ROOT / "catalog").mkdir(exist_ok=True)
    (ROOT / "catalog" / (slug + ".json")).write_text(json.dumps(d, indent=1), encoding="utf-8")
    for k, v in sizes.items():
        print(slug, k, "front", v["front_from_wall_in"], json.dumps(v["check"]), flush=True)
    if bad:
        print("  FAILED:", slug, bad, flush=True)


HOOKS_OFF = "The hooks are cut off."
TABS = "Both end panels run back beside the posts as flat tabs, with 0.28 in holes for 1/4-20 bolts into the side slots."


def narrower(what="It"):
    return f"{what} is 0.34 in narrower than Groma's in the same bay, so it fits between the posts. The plain metal near each end was taken out; every hole and cutout keeps its place from the middle."


def spanning(rel, bay, x, spans, thick=0.1875, ends_only=None):
    """(Groma's part, ours, check) for a part that runs from post to post. x = where plain metal is taken out or added."""
    g = groma(rel)
    n = strip_ends(g, ends_only) if ends_only else t.strip_hooks(g)
    n = t.resize(n, bay - 1.12, x)
    n = tabs(n, spans, thick)
    holes = [z for s in spans for z in s[2]]
    c = t.check_native(n, bay, holes)
    c["changed_features_in3"] = same_features(g, n, x)
    c["bolt_spacing_in"] = round(max(holes) - min(holes), 2)
    c["ok"] = bool(c["ok"] and c["changed_features_in3"] < 5e-3 and c["bolt_spacing_in"] >= 2)
    return g, n, c


# ---------- drawers ----------
def drawer_fit(housing, drawer, n, half_in, half_box):
    """Put n drawers in a housing where Groma's slide holes put them. Returns side room and any overlap."""
    hit = 0
    for k in range(n):
        hit += overlap(housing, drawer.translate((0, -8.327 * MM, (-5.263 - 6 * k) * MM)))
    return dict(slide_room_each_side_in=round(half_in - half_box, 3), drawer_overlap_in3=round(hit, 5))


def box_half(drawer):
    """Half the drawer box's outside width, behind the front panel, where the slides sit."""
    return bounds(drawer.intersect(box(-B, B, 1, 7, .9, 1.0)))[1]


def inside_half(housing):
    return -bounds(housing.intersect(box(-B, 0, -5, -4, -5, -4.9)))[1]


HOUSINGS = {1: ("housing-one-drawer", [(-5.4, .8, [-4.9, .3])]),
            2: ("housing-two-drawers", [(-11.4, -9.9, [-10.9]), (-.7, .8, [.3]), (-6.05, -4.55, [-5.3])]),
            3: ("housing-three-drawers", [(-17.4, -15.9, [-16.9]), (-.7, .8, [.3]), (-9.05, -7.55, [-8.3])])}


def slides(n):
    return [("drawer-slides-200mm-pair", n), ("screw-m4x6-button", 4 * n)]


def drawer_for(bay):
    g = groma("drawer/drawer-32-in" if bay > 24 else "drawer/drawer-24-in")
    w = bounds(g)[1] * 2 + (bay - 1.12) - (31.2185 if bay > 24 else 23.2185)
    return g, t.resize(g, w, 5)


def build_drawer_unit():
    sizes = {}
    for key, bay, n in (("24", 24, 1), ("24-two-drawers", 24, 2), ("24-three-drawers", 24, 3), ("32", 32, 1), ("37", 37, 1)):
        f, spans = HOUSINGS[n]
        g, w, c = spanning("drawer-unit/" + (f if bay == 24 else "drawer-unit-32-in"), bay, 5, spans)
        gd, d = drawer_for(bay)
        c.update(drawer_fit(w, d, n, inside_half(w), box_half(d)))
        c["groma_slide_room_in"] = round(inside_half(g) - box_half(gd), 3)
        c["ok"] = bool(c["ok"] and c["drawer_overlap_in3"] < 1e-4 and abs(c["slide_room_each_side_in"] - c["groma_slide_room_in"]) < .002)
        b = bounds(w)
        name = f"drawer-unit-{bay}-in" if n == 1 else f"drawer-unit-{'two' if n == 2 else 'three'}-drawers-{bay}-in"
        fl = entry(w, "drawer-unit", name, "steel-0.188", (flat([bay - 1.12, 2 * (b[5] - b[4])], 2, .1875), round(b[3] - b[2], 2)), 2, 4 * n)
        sizes[key] = size([fl], w, gap_bolts(2 * sum(len(s[2]) for s in spans)) + slides(n), c)
    write("drawer-unit", "Drawer unit", "storage", "A steel housing between two posts that holds one, two or three drawers on slides.", "bolt-on", sizes,
          [HOOKS_OFF, TABS + " The two and three drawer units have three small tabs an end.", narrower("The housing") + " The drawer shrinks by the same amount.", "The 37 in size is new."],
          "Mild steel, 3/16 in", "laser cut, 2 bends, tapped M4, zinc plated",
          SPAN37 + " A closed drawer stays behind the front feet, but an open one reaches about 17.7 in from the wall, 3.7 in past them. A full open drawer pulls the wall forward. Keep the tethers on, and open one drawer at a time.",
          GAP + "Order the drawers separately, in the same bay size. The slides, 200 mm, one pair a drawer, are listed here and not with the drawer. The M4 press-in nuts go in the drawers and are listed there; the holes in this housing are tapped. Each part lists its own four screws a drawer. The bolts sit behind the drawer, so take the drawer out to reach them. " + UNTESTED, ["hook-strip"])


def build_drawer():
    sizes = {}
    for bay in (24, 32, 37):
        g, d = drawer_for(bay)
        h = spanning("drawer-unit/" + ("housing-one-drawer" if bay == 24 else "drawer-unit-32-in"), bay, 5, HOUSINGS[1][1])[1]
        v = [s.isValid() for s in d.solids().vals()]
        c = dict(width=round(2 * bounds(d)[1], 3), solids=len(v), valid=all(v), volume_in3=round(volume(d), 2),
                 changed_features_in3=same_features(g, d, 5, B), **drawer_fit(h, d, 1, inside_half(h), box_half(d)))
        c["front_gap_each_side_in"] = round(bounds(h)[1] - .1875 - bounds(d)[1], 3)
        c["ok"] = bool(all(v) and len(v) == 1 and c["changed_features_in3"] < 5e-3 and c["drawer_overlap_in3"] < 1e-4 and abs(c["slide_room_each_side_in"] - .5) < .002)
        w = 2 * bounds(d)[1]
        fl = entry(d, "drawer", f"drawer-{bay}-in", "steel-0.075", (flat([2 * box_half(d), 4.0], 2, .075, .079), flat([7.906, 5.197, 2.0], 2, .075, .079)), 4)
        s = size([fl], d, [("screw-m4x6-button", 4), ("nut-m4-press-in", 4)], c, False)
        s["front_from_wall_in"] = round(WALL + 8.327, 2)
        sizes[str(bay)] = s
    write("drawer", "Drawer", "storage", "A folded steel drawer that runs in the drawer unit on 200 mm slides.", "as-is", sizes,
          ["0.34 in narrower than Groma's, to match our narrower housing. The 0.5 in each side for the slides is the same.", "Slide holes and folds have not moved.", "The 37 in size is new."],
          "Mild steel, 0.075 in", "laser cut, 4 bends, press-in nuts, zinc plated",
          SPAN37 + " Open, it reaches past the front feet: see the drawer unit.",
          "It only goes in our drawer unit of the same bay size. In a Groma housing, use Groma's drawer. The slides are listed with the drawer unit, not here. The four press-in nuts go in this drawer and are listed here only. " + UNTESTED)


# ---------- boards and rails ----------
def build_slotted(slug):
    board = slug == "magnet-board"
    spans = [(-9.4, -7.9, [-8.9]), (-.85, .65, [.15])] if board else [(-2.45, .65, [-2.05, .2])]
    z = -9.046 if board else -.841                       # foot of the hook slots
    sizes = {}
    for bay in (16, 24, 32, 37):
        src = min(bay, 32)
        x = src / 2 - 2.4
        g, w, c = spanning(f"{slug}/{slug}-{src}-in", bay, x, spans)
        n = {16: 11, 24: 19, 32: 27, 37: 31}[bay]
        if bay == 37:
            for k in (14, 15):
                for s in (1, -1):
                    w = w.cut(box(s * k - .1436, s * k + .1436, -3, -2.4, z, z + .5).edges("|Y").fillet(.063 * MM))
            c.update({k: v for k, v in t.check_native(w, bay, [h for q in spans for h in q[2]]).items() if k != "ok"})
            c["ok"] = bool(c["ok"] and c["valid"])
        found = [f for f in w.faces("|X").vals() if .05 < f.Area() / MM ** 2 < .08]
        c["hook_slots"] = len(found) // 2
        c["ok"] = bool(c["ok"] and c["hook_slots"] == n)
        c["strip_overlap_in3"] = check_strip(g, bay) if bay < 37 else None
        b = bounds(w)
        fl = entry(w, slug, f"{slug}-{bay}-in", "steel-0.188", (flat([bay - 1.12, 2 * (b[3] - b[2])], 2, .1875), round(b[5] - b[4], 2)), 2)
        sizes[str(bay)] = size([fl], w, gap_bolts(4) + ([("magnet-3/8x3/8", 6)] if board else []), c)
    ch = [HOOKS_OFF, TABS, narrower(), "The 37 in size is new. It has two more slots at each end, at the same 1 in spacing."]
    if board:
        write(slug, "Magnet board", "bars", "A steel board for magnets, with a row of hook slots along its foot.", "bolt-on", sizes, ch,
              "Mild steel, 3/16 in", "laser cut, 2 bends, zinc plated", SPAN37,
              GAP + "Small magnets are dangerous if swallowed. The slots only fit Groma's hooks. " + UNTESTED, ["hook-strip"])
    else:
        write(slug, "Slot bar", "bars", "A bar between two posts with a slot every inch for Groma's small hooks.", "bolt-on", sizes, ch,
              "Mild steel, 3/16 in", "laser cut, 2 bends, zinc plated", SPAN37, GAP + UNTESTED, ["hook-strip"])


def build_cross_rail():
    sizes = {}
    for bay in (16, 24, 32, 37):
        src = min(bay, 32)
        g, w, c = spanning(f"cross-rail/cross-rail-{src}-in", bay, 4, [(-2.45, .68, [-2.05, .25])], .25)
        # what the clip-on hooks grip: the flat bar between the ends must be exactly Groma's section
        q = (3, 3.5, -B, B, -B, B)
        c["bar_section_change_in3"] = differ(g, w, *q)
        c["strip_overlap_in3"] = check_strip(g, bay) if bay < 37 else None
        c["ok"] = bool(c["ok"] and c["bar_section_change_in3"] < 1e-4)
        b = bounds(w)
        fl = entry(w, "cross-rail", f"cross-rail-{bay}-in", "steel-0.250", (flat([bay - 1.12, 2 * (b[3] - b[2])], 2, .25, .252), round(b[5] - b[4], 2)), 2)
        sizes[str(bay)] = size([fl], w, gap_bolts(4, .25), c)
    write("cross-rail", "Cross rail", "rail", "A flat bar between two posts that Groma's rail hooks, lights and small shelves clip over.", "bolt-on", sizes,
          [HOOKS_OFF, TABS, narrower().replace("0.34", "0.4"), "The bar itself is exactly Groma's section, so the clip-on parts fit as they are.", "The 37 in size is new."],
          "Mild steel, 1/4 in", "laser cut, 2 bends, zinc plated", SPAN37,
          GAP + "This is the simplest way to use Groma's rail parts on our posts: no other adapter is needed. " + UNTESTED, ["hook-strip"])


def build_long_bar():
    slug = "long-bar"
    g = groma("long-bar/long-bar-end")
    left = tabs(t.strip_hooks(g), [(-5.45, .65, [-4.95, .2])], sides=(0,))
    right = mirror(left)
    pc = check_plate(left, [-4.95, .2], .1875)
    same = differ(g, left, -1, 1, -B, -.62, -B, B)
    ends = [entry(left, slug, "long-bar-end-left", "steel-0.188", (4.59, 6.19), cs=1), entry(right, slug, "long-bar-end-right", "steel-0.188", (4.59, 6.19), cs=1)]
    sizes = {}
    for bay in (16, 24, 32, 37):
        L = bay - 1.12 - .375
        gr = groma(f"long-bar/long-bar-rod-{min(bay, 32)}-in")
        r = t.resize(gr, L, 3)
        x = bay / 2 - .56 - .09375
        whole = left.translate((-x * MM, 0, 0)).add(right.translate((x * MM, 0, 0))).add(r.translate((0, -3.248 * MM, 0)))
        c = t.check_native(whole, bay, [-4.95, .2], solids=3)
        # the M4 screw must run through each end and into the tapped hole in the rod
        screw = rod(.06, -bay / 2, bay / 2, -3.248, 0).cut(box(-L / 2 + .5, L / 2 - .5, -9, 9, -9, 9))
        c.update(rod_length_in=round(L, 3), rod_to_end_overlap_in3=round(overlap(r.translate((0, -3.248 * MM, 0)), left.translate((-x * MM, 0, 0))), 5),
                 screw_overlap_in3=round(sum(overlap(q, screw) for q in (left.translate((-x * MM, 0, 0)), right.translate((x * MM, 0, 0)), r.translate((0, -3.248 * MM, 0)))), 5),
                 changed_features_in3=same, bolt_spacing_in=5.15, strip_overlap_in3=check_strip(g) if bay < 37 else None)
        c["ok"] = bool(c["ok"] and pc["ok"] and same < 1e-3 and c["rod_to_end_overlap_in3"] < 1e-4 and c["screw_overlap_in3"] < 1e-4)
        fl = entry(r, slug, f"long-bar-rod-{bay}-in", "rod-steel-0.625", (round(L, 3), .625), tapped=2)
        sizes[str(bay)] = size(ends + [fl], whole, gap_bolts(4) + [("screw-m4x12-flat", 2), ("threadlocker", 1)], c)
    write(slug, "Long bar", "bars", "A 5/8 in round bar between two flat ends, for towels or clothes.", "bolt-on", sizes,
          ["The hooks are cut off the flat ends, and each end runs back beside its post with two holes for 1/4-20 bolts.", "The rod is 0.34 in shorter than Groma's in the same bay. Its tapped ends are the same.",
           "There is now a left and a right end, so the screw heads sink into the outside faces.", "The 37 in rod is new, and still cuts from a 36 in bar."],
          "Mild steel ends, 3/16 in, and a 5/8 in stainless rod", "ends laser cut and countersunk, zinc plated; rod cut and tapped M4", SPAN37,
          GAP + "Screw the rod to the ends first, then bolt the ends to the posts. " + UNTESTED, ["hook-strip"])


# ---------- screens ----------
def longer_foot(wp, d):
    """Carry the foot under a screen bar further back, so it reaches the wall behind our posts."""
    zone = (-3.5, 3.5, -.12, 3, -B, -8.7)
    foot = wp.intersect(box(*zone))
    rest = wp.cut(box(*zone))
    slab = wp.intersect(box(-3.5, 3.5, -.12, -.10, -B, -8.7))
    out = rest.union(foot.translate((0, d * MM, 0)))
    for f in slab.faces("<Y").vals():
        out = out.union(cq.Workplane(obj=cq.Solid.extrudeLinear(f, cq.Vector(0, d * MM, 0))))
    return out.clean()


def build_screen(slug):
    thin, cover = slug.startswith("thin"), slug.endswith("cover")
    spans = [(-4.25, .5, [-3.75, .1])] if thin else [(-6.25, .64, [-5.75, .15])]
    sizes = {}
    reach = WALL - .125 - .188
    for bay in (32, 37):
        g, w, c = spanning(f"{slug}/{slug}", bay, 8, spans, ends_only=15.3)
        base = w
        w = longer_foot(w, reach)
        c.update({k: v for k, v in t.check_native(w, bay, [z for s in spans for z in s[2]]).items() if k != "ok"})
        foot = bounds(w.intersect(box(-3.5, 3.5, -.2, 3, -B, -8.7)))
        c.update(foot_reaches_y_in=round(foot[3], 3), foot_to_wall_in=round(WALL - foot[3], 3),
                 foot_volume_ok=abs(volume(w) - volume(base) - reach * .1875 * (2 * 1.484 if cover else 4.78)) < .03)
        if cover:                       # Groma's cable cover must still go on
            cv = groma("cable-cover/cable-cover")
            c.update(cable_cover_overlap_in3=round(overlap(w, cv), 5), cable_cover_overlap_groma_in3=round(overlap(g, cv), 5))
            c["ok"] &= c["cable_cover_overlap_in3"] <= c["cable_cover_overlap_groma_in3"] + 1e-4
        c["strip_overlap_in3"] = check_strip(strip_ends(g, 40), bay) if bay == 32 else None
        c["ok"] = bool(c["ok"] and c["valid"] and c["solids"] == 1 and c["foot_volume_ok"])
        b = bounds(w)
        nb = (4 if thin else 6) + (1 if cover else 0)
        fl = entry(w, slug, f"{slug}-{bay}-in", "steel-0.188", (flat([bay - 1.12, 2 * (b[3] - b[2]) - 1.4], 2, .1875), flat([b[5] - b[4], 1.0, 2.37], 2, .1875)), nb)
        sizes[str(bay)] = size([fl], w, gap_bolts(4) + [("screw-m4x10-pan", 4), ("bumper-pad-1/8-in", 2 if cover else 1)], c)
    nm = ("Thin screen bar" if thin else "Screen bar") + (" for a cable cover" if cover else "")
    warn = "The 37 in size is wider than Groma's one size, 32 in. That span has not been tested."
    if not thin:
        warn += " Groma's list pairs this bar with a monitor arm. An arm pulled out holds the screen in front of the feet, so on this wall bolt the screen straight to the bar."
    write(slug, nm, "screens", "A bar between two posts that holds a monitor by its 75 or 100 mm VESA holes" + (", split at the foot for a cable cover." if cover else "."),
          "bolt-on", sizes,
          [HOOKS_OFF, TABS, "0.34 in narrower than Groma's in a 32 in bay, taken out of the plain bar on each side. The screen holes have not moved.",
           f"The foot is {reach:.2f} in longer. Groma's wall is close behind the bar; ours is 1.7 in behind the post's front face, so the old foot touched nothing.", "The 37 in size is new."],
          "Mild steel, 3/16 in", f"laser cut, {nb} bends, zinc plated", warn,
          GAP + "The foot stops 1/8 in short of the wall for a stick-on pad. That needs posts 0.7 in off the wall: for another gap, change the foot. On the hook strip, use Groma's file and put a 1.7 in block behind its foot. "
          + ("The bends beside the split foot are close together: ask the shop. " if cover else "") + UNTESTED, ["hook-strip"])


def build_cable_cover():
    g = groma("cable-cover/cable-cover")
    c = {}
    for s in ("screen-bar-for-a-cable-cover", "thin-screen-bar-for-a-cable-cover"):
        p = ROOT / "parts" / s / f"{s}-32-in.step"
        if not p.exists():
            build_screen(s)
        c["overlap_with_our_" + s.split("-for")[0].replace("-", "_") + "_in3"] = round(overlap(g, t.load(p)), 5)
        c["overlap_with_groma_" + s.split("-for")[0].replace("-", "_") + "_in3"] = round(overlap(g, groma(f"{s}/{s}")), 5)
    k = list(c.values())
    c["ok"] = k[0] <= k[1] + 1e-4 and k[2] <= k[3] + 1e-4
    write("cable-cover", "Cable cover", "screens", "A thin folded channel that hides the cords from the screen down to the desk.", "as-is",
          {"one": size([original("cable-cover/cable-cover", "steel-0.075", (flat([1.732, 2.2], 2, .075, .066), 6.44), 2)], g, [], c)},
          ["Nothing. This is Groma's file."], "Mild steel, 0.075 in", "laser cut, 2 bends, zinc plated", None,
          "It only goes on the two screen bars with a split foot. Our longer foot leaves its gap the same width. " + UNTESTED)


def build_tv_mount():
    sizes = {}
    spans = [(-13.4, -11.9, [-12.9]), (-7.15, -5.65, [-6.4]), (-.85, .65, [.15])]
    for bay in (32, 37):
        g, w, c = spanning("tv-mount/tv-mount", bay, 11, spans)
        c["strip_overlap_in3"] = check_strip(g, bay) if bay == 32 else None
        c["screen_holes"] = len({(round(f.Center().x, 1), round(f.Center().z, 1)) for f in w.faces("%CYLINDER").vals()
                                 if abs(f.BoundingBox().ymax - f.BoundingBox().ymin - .1875 * MM) < .1 and abs(f.BoundingBox().zmax - f.BoundingBox().zmin - .3386 * MM) < .1})
        c["ok"] = bool(c["ok"] and c["screen_holes"] == 24)
        b = bounds(w)
        fl = entry(w, "tv-mount", f"tv-mount-{bay}-in", "steel-0.188", (flat([bay - 1.12, 2 * (b[3] - b[2])], 2, .1875), 14.19), 2)
        sizes[str(bay)] = size([fl], w, gap_bolts(6) + [("screw-m6x20-pan", 4), ("washer-m6-wide", 4), ("screw-m8x20-button", 4)], c)
    write("tv-mount", "TV mount", "screens", "A steel frame between two posts that holds a TV flat against the wall unit.", "bolt-on", sizes,
          [HOOKS_OFF, "Three flat tabs an end run back beside the posts, with 0.28 in holes for 1/4-20 bolts into the side slots.",
           "0.34 in narrower than Groma's in a 32 in bay, taken out of the plain bars beside the two outer windows. All 24 TV holes have not moved.", "The 37 in size is new. Only the outer windows are wider."],
          "Mild steel, 3/16 in", "laser cut, 2 bends, zinc plated",
          "The 37 in size is wider than Groma's one size, 32 in. That span has not been tested. Weigh your TV and have the frame and posts checked before you hang it. Never add a swing arm: it puts the TV in front of the feet.",
          GAP + "Against our TV wall: design B already has a T-slot crossbar over two 37 in bays with a bought fixed mount, about $77. That one puts the TV on the middle post, takes most TVs, and comes with a rating from its maker. "
          "This one puts the TV in the middle of one bay, only fits holes 200, 300 or 400 mm across, is a heavy single plate, and has no rating. Keep the crossbar for design B. This suits a new wall where the TV sits between two posts. "
          "Its front is 3.7 in from the wall, before the TV. Use the four M6 or the four M8 screws, whichever your TV takes. " + UNTESTED, ["hook-strip"])


# ---------- parts on one or two posts ----------
def plate(rel, thick, spans):
    """A flat Groma plate, made to lie on the side of one post."""
    g = groma(rel)
    w = tabs(t.strip_hooks(g), spans, thick, sides=(0,))
    holes = [z for s in spans for z in s[2]]
    c = check_plate(w, holes, thick)
    c["changed_features_in3"] = differ(g, w, -5, 5, -B, -.62, -B, B)
    c["strip_overlap_in3"] = check_strip(g)
    c["ok"] = bool(c["ok"] and c["changed_features_in3"] < 5e-3)
    return g, w, c


ONE_POST = "The hooks are cut off. The plate runs back 0.9 in past the post's front face, in its own plane, with holes for 1/4-20 bolts into the side slot."


def past(front, extra):
    return f"It reaches {front:.1f} in from the wall, {front - FEET:.1f} in past the front feet. {extra}"


def build_desk():
    slug = "desk"
    spans = [(-14.4, -12.9, [-13.9]), (-7.75, -6.25, [-7.0]), (-.45, 1.05, [.3])]
    g, left, c0 = plate("desk/desk-end", .25, spans)
    right = mirror(left)
    top = t.resize(groma("desk/desk-top"), 32 - 1.12 - .5 - .06, 5)
    x = 16 - .56 - .125
    whole = left.translate((-x * MM, 0, 0)).add(right.translate((x * MM, 0, 0))).add(top)
    c = t.check_native(whole, 32, [-13.9, -7.0, .3], solids=3)
    c.update(changed_features_in3=c0["changed_features_in3"], strip_overlap_in3=c0["strip_overlap_in3"], bolt_spacing_in=14.2,
             top_to_end_gap_in=round(x - .125 - bounds(top)[1], 3), top_overlap_in3=round(overlap(top, left.translate((-x * MM, 0, 0))), 5))
    c["ok"] = bool(c["ok"] and c0["ok"] and c["top_overlap_in3"] < 1e-4)
    fl = [entry(left, slug, "desk-end-left", "steel-0.250", (16.89, 15.7), cs=3), entry(right, slug, "desk-end-right", "steel-0.250", (16.89, 15.7), cs=3),
          entry(top, slug, "desk-top-32-in", "wood-ash-0.75", (30.32, 15.9))]
    s = size(fl, whole, gap_bolts(6, .25) + [("screw-m4x12-flat", 6), ("insert-m4-wood", 6)], c)
    write(slug, "Desk", "desk", "A small ash desk held between two posts by two steel ends.", "bolt-on", {"32": s},
          [ONE_POST.replace("The plate runs", "Each end runs") + " Three bolts an end.", "The ash top is 0.4 in shorter, 30.32 in, to fit between the ends in our 32 in bay.", "There is now a left and a right end, so the screw heads sink into the outside faces."],
          "Mild steel ends, 1/4 in, and an ash top, 3/4 in", "ends laser cut, countersunk, zinc plated; top cut by a woodworker",
          past(s["front_from_wall_in"], "Leaning on its front edge, or a heavy load there, can tip the wall forward. Do not use it unless the tethers hold the wall to studs and someone qualified has checked it."),
          GAP + "Groma's desk hangs from a wall. Our wall stands on its feet, and design B already has a separate desk on its own legs, which is the better way here. Not made for a 37 in bay: the top hangs on three small screws an end. " + UNTESTED, ["hook-strip"])


def build_long_arm():
    g, w, c = plate("long-arm/long-arm", .25, [(-8.4, .66, [-7.9, .2])])
    fl = entry(w, "long-arm", "long-arm", "steel-0.250", (14.92, 10.29), qty=2)
    s = size([fl], w, [(BOLT, 4)], c)
    write("long-arm", "Long arm", "storage", "A flat steel arm with a raised tip, used in pairs to hold timber or a board.", "bolt-on", {"one": s}, [ONE_POST],
          "Mild steel, 1/4 in", "laser cut, no bends, zinc plated",
          past(s["front_from_wall_in"], "Timber stacked to the tip pulls the wall forward. Keep heavy pieces against the posts and keep the tethers on."),
          "The files and bolts listed are for one pair. The arms can go on either side of a post, in any bay. " + UNTESTED, ["hook-strip"])


def build_lamp_arm():
    g, w, c = plate("lamp-arm/lamp-arm", .1875, [(-5.4, .5, [-4.9, 0])])
    s = size([entry(w, "lamp-arm", "lamp-arm", "steel-0.188", (13.9, 6.07))], w, [(BOLT, 2), ("pendant-cord-set", 1)], c)
    write("lamp-arm", "Lamp arm", "lights", "A thin arm on one post that holds a hanging lamp by its cord.", "bolt-on", {"one": s}, [ONE_POST + " The four cord notches have not moved."],
          "Mild steel, 3/16 in", "laser cut, no bends, zinc plated",
          past(s["front_from_wall_in"], "Hang only a light pendant from it, never plants or bags."),
          "The lamp and cord are bought. " + UNTESTED, ["hook-strip"])


def build_reading_light():
    g, w, c = plate("reading-light/reading-light", .1875, [(-4.4, .5, [-3.9, 0])])
    s = size([entry(w, "reading-light", "reading-light", "steel-0.188", (3.74, 5.07), tapped=2)], w, [(BOLT, 2), ("screw-m4x10-pan", 2), ("ikea-navlinge-light", 1), ("threadlocker", 1)], c)
    write("reading-light", "Reading light", "lights", "A small plate on one post that carries a plug-in reading light.", "bolt-on", {"one": s}, [ONE_POST + " The two lamp holes have not moved."],
          "Mild steel, 3/16 in", "laser cut, no bends, tapped M4, zinc plated", None,
          "The light is bought: IKEA's NÄVLINGE clamp light, in Groma's list. Groma has not tried its screws in the lamp. " + UNTESTED, ["hook-strip"])


def build_line_light():
    g, w, c = plate("line-light/line-light", .1875, [(-2.45, .48, [-2.0, .05])])
    s = size([entry(w, "line-light", "line-light", "steel-0.188", (flat([.945, 2.8], 1, .1875), 3.03), 1, qty=2)], w,
             [(BOLT, 4), ("led-bar-32-in", 1), ("led-supply-plug-in", 1), ("foam-tape-1/2-in", 1)], c)
    write("line-light", "Line light", "lights", "Two small brackets on one post that hold an upright LED bar 32 in long.", "bolt-on", {"one": s}, [ONE_POST],
          "Mild steel, 3/16 in", "laser cut, 1 bend, zinc plated", None,
          "Two brackets a light. Bolt them to the left side of a post and the light bar stands almost in front of it, 1.7 in clear of the post. The LED bar, its supply and the foam tape are bought; Groma has not tried the tape. " + UNTESTED, ["hook-strip"])


def crate_arm(rel, s):
    """Groma's arm holds a bought crate, so the arms may not move. Only the part that meets the post moves in."""
    d, T, zz = .169, .1875, (-1.367, .197)
    g = groma(rel)
    n = t.strip_hooks(g)
    def part(x0, x1, y0, y1):
        return n.intersect(box(*sorted((s * x0, s * x1)), y0, y1, -B, B))
    arm = part(6, 9, -B, -4.068)
    root = part(6, 9, -2.893, B).translate((-s * d * MM, 0, 0))
    lap = part(-B, 6 - d, -2.893, B)
    # new sideways step between them: two bends of Groma's radius and a straight
    R = .158 + T / 2
    c1, c2 = (7.264 - d, -2.893), (7.238, -4.068)
    off, L = c1[0] + R - (c2[0] - R), 1.175
    lo, hi = 0.01, 1.5
    for _ in range(60):
        a = (lo + hi) / 2
        k = (L - 2 * R * math.sin(a)) / math.cos(a)
        lo, hi = (a, hi) if 2 * R * (1 - math.cos(a)) + k * math.sin(a) < off else (lo, a)
    def p(c, r, ang):
        return (s * (c[0] + r * math.cos(ang)) * MM, (c[1] + r * math.sin(ang)) * MM)
    o, i = T / 2, -T / 2
    w = cq.Workplane("XY").moveTo(*p(c1, R + o, 0)).threePointArc(p(c1, R + o, -a / 2), p(c1, R + o, -a)).lineTo(*p(c2, R - o, math.pi - a))\
        .threePointArc(p(c2, R - o, math.pi - a / 2), p(c2, R - o, math.pi)).lineTo(*p(c2, R - i, math.pi))\
        .threePointArc(p(c2, R - i, math.pi - a / 2), p(c2, R - i, math.pi - a)).lineTo(*p(c1, R + i, -a))\
        .threePointArc(p(c1, R + i, -a / 2), p(c1, R + i, 0)).close().extrude((zz[1] - zz[0]) * MM).translate((0, 0, zz[0] * MM))
    out = arm.union(w).union(root).union(lap).clean()
    out = tabs(out, [(-10.4, -8.9, [-9.9]), (-3.35, -1.85, [-2.35])], T, sides=(s,))
    diff = differ(g, out, *sorted((s * 6, s * 9)), -B, -4.07, -B, B) + differ(g, out, *sorted((-s * 6, s * 5)), -2.8, B, -B, B)
    return g, out, round(diff, 5)


def build_crate_arms():
    slug = "crate-arms"
    gl, l, dl = crate_arm("crate-arms/crate-arm-left", -1)
    gr, r, dr = crate_arm("crate-arms/crate-arm-right", 1)
    whole = l.translate((0, 0, 0)).add(r)
    c = t.check_native(whole, 16, [-9.9, -2.35], solids=2)
    screws = [cq.Workplane("XZ").center(x * MM, -.94 * MM).circle(.06 * MM).extrude(2 * MM, both=True) for x in (.472, -.472)]
    c.update(changed_features_in3=round(dl + dr, 5), arm_to_arm_overlap_in3=round(overlap(l, r), 5),
             lap_screw_overlap_in3=round(sum(overlap(q, z) for q in (l, r) for z in screws), 5),
             room_between_arms_in=round(bounds(r.intersect(box(0, 9, -17, -5, -B, B)))[0] - bounds(l.intersect(box(-9, 0, -17, -5, -B, B)))[1], 3),
             groma_room_in=13.786, strip_overlap_in3=check_strip(gl.translate((0, 0, 0)).add(gr), 16), bolt_spacing_in=7.55)
    c["ok"] = bool(c["ok"] and c["changed_features_in3"] < 5e-3 and c["arm_to_arm_overlap_in3"] < 1e-4 and c["lap_screw_overlap_in3"] < 1e-4 and abs(c["room_between_arms_in"] - 13.786) < .002)
    bl = (flat([8.424, 18.76], 3, .1875), 10.7)
    s = size([entry(l, slug, "crate-arm-left-16-in", "steel-0.188", bl, 3, 5), entry(r, slug, "crate-arm-right-16-in", "steel-0.188", bl, 3, 3, 2)], whole,
             gap_bolts(4) + [("drawer-slides-350mm-pair", 1), ("screw-m4x6-button", 6), ("screw-m4x8-button", 6), ("nut-m4-cap", 6), ("screw-m4x12-flat", 2), ("sidiocrate-2", 1)], c)
    write(slug, "Crate arms", "storage", "Two steel arms that hold a crate on slides, like a drawer.", "bolt-on", {"16": s},
          ["The hooks are cut off, and each arm runs back beside its post with two small tabs and 1/4-20 bolts into the side slot.",
           "The part of each arm at the post moves in 0.17 in, by a smaller sideways step in the arm. The arms and the crate stay where Groma has them, 13.79 in apart.",
           "The strips that overlap at the back are 0.17 in shorter each. Their holes still line up."],
          "Mild steel, 3/16 in", "laser cut, 3 bends each, tapped M4, zinc plated",
          past(s["front_from_wall_in"], "An open crate reaches further still. A full crate pulls the wall forward. Do not use it on the free-standing wall unless someone qualified has checked it."),
          GAP + "For a 16 in bay only, because the crate is a bought size. Design B has no 16 in bay. The two bends that make the sideways step are close together, as in Groma's: ask the shop. " + UNTESTED, ["hook-strip"])


# ---------- drawers under the desk ----------
def desk_bars():
    """The jut of our desk, from designs/B.../desk.asm.txt, in its own inches: x along the wall, y = -(distance from the wall)."""
    first, bay, front, seam, jut, tuck, hi = 22, 32, 1.7, 26.925, 48, 8, 27.5
    X = first + 2 * bay
    def bar(x0, x1, y0, y1, z0=hi - 1, z1=hi):
        return box(x0, x1, y0, y1, z0, z1)
    end = -seam - jut + tuck
    d = {"left rail": bar(X - 21.5, X - 20.5, end + .5, -seam - .5), "right rail": bar(X - .5, X + .5, end + .5, -seam - .5),
         "end rail": bar(X - 21.5, X + .5, end - .5, end + .5), "front rail": bar(first - .5, X + .5, -seam - .5, -seam + .5),
         "arm": bar(X - .5, X + .5, -seam + .5, -front), "arm 2": bar(first + bay - .5, first + bay + .5, -seam + .5, -front)}
    for n, x, y in (("front right leg", X - 2, -seam), ("end left leg", X - 19, end), ("end right leg", X - 2, end)):
        d[n] = bar(x - .5, x + .5, y - .5, y + .5, 0, hi - 1)
    # the 3 in corner plates on the legs, drawn as full squares, reaching either way
    for n, x, y in (("end left plate", X - 19, end), ("end right plate", X - 2, end), ("front right plate", X - 2, -seam)):
        d[n] = bar(x - 2.5, x + 2.5, y + .5, y + .69, hi - 3, hi)
    d["new bar"] = bar(X - 15.5, X - 14.5, end + .5, -seam - .5)
    return d, X, end, seam


def build_under_desk():
    slug = "under-desk-drawer"
    sizes = {}
    gd = groma("drawer/drawer-24-in")
    bars, X, end, seam = desk_bars()
    for n, word in ((1, "one"), (2, "two")):
        g = groma("drawer-unit/" + HOUSINGS[n][0])
        w = t.strip_hooks(g)
        rows, xs = (-7.827, -1.827), (-9.5, 9.5)
        for y in rows:
            for x in xs:
                w = w.cut(cq.Workplane("XY").center(x * MM, y * MM).circle(t.HOLE / 2 * MM).extrude(3 * MM))
        w = w.clean()
        # turn it so the front faces the chair side of the jut, top against the underside of the bars
        def seat(p, out=0):
            return p.rotate((0, 0, 0), (0, 0, 1), -90).translate(((X - 21 + 7.827 - out) * MM, ((end - seam) / 2) * MM, (26.5 - bounds(w)[5]) * MM))
        hit = sum(overlap(seat(w), b) for b in bars.values())
        dr = [gd.translate((0, -8.327 * MM, (-5.263 - 6 * k) * MM)) for k in range(n)]
        swing = sum(overlap(seat(d, o), b) for d in dr for o in (0, 2, 4, 6, 7.9) for b in bars.values())
        heads = [cq.Workplane("XY").center(x * MM, y * MM).circle(.22 * MM).extrude(.16 * MM).translate((0, 0, (1.2 - .1875 - .16) * MM)) for x in xs for y in rows]
        # each bolt must come up in the middle of a bar's bottom slot
        hb = seat(cq.Workplane("XY").pushPoints([(x * MM, y * MM) for x in xs for y in rows]).circle(.01 * MM).extrude(MM))
        cx = sorted({round(v.Center().x / MM, 3) for v in hb.solids().vals()})
        b = bounds(w)
        v = [s.isValid() for s in w.solids().vals()]
        c = dict(width=round(b[1] - b[0], 3), solids=len(v), valid=all(v), desk_overlap_in3=round(hit, 5), open_drawer_overlap_in3=round(swing, 5),
                 bolt_head_overlap_in3=round(sum(overlap(h, q) for h in heads for q in dr + [w]), 5), bolt_rows_off_bar_middle_in=round(max(abs(cx[0] - (X - 21)), abs(cx[1] - (X - 15))), 3),
                 changed_features_in3=differ(g, w, -B, B, -B, -.62, -B, .9), **drawer_fit(w, gd, n, inside_half(w), box_half(gd)),
                 underside_from_floor_in=round(26.5 - (b[5] - b[4]), 2), volume_in3=round(volume(w), 2))
        c["ok"] = bool(all(v) and len(v) == 1 and max(hit, swing, c["bolt_head_overlap_in3"], c["changed_features_in3"], c["drawer_overlap_in3"], c["bolt_rows_off_bar_middle_in"]) < 1e-3 and abs(c["slide_room_each_side_in"] - .5) < .002)
        fl = entry(w, slug, f"under-desk-drawer-housing-{word}", "steel-0.188", (flat([b[1] - b[0], 2 * (b[5] - b[4])], 2, .1875), round(b[3] - b[2], 2)), 2, 4 * n)
        dfl = original("drawer/drawer-24-in", "steel-0.075", (flat([21.844, 4.0], 2, .075, .079), flat([7.906, 5.197, 2.0], 2, .075, .079)), 4, qty=n)
        sizes[word + ("-drawer" if n == 1 else "-drawers")] = size([fl, dfl], w, [(BOLT, 4), ("bar-1010-per-in", 39), ("corner-bracket-10s", 2)] + [(i, q * (2 if i.startswith("screw") else 1)) for i, q in slides(n)] + [("nut-m4-press-in", 4 * n)], c, False)
    write(slug, "Under-desk drawer", "desk", "One or two steel drawers that hang under the side part of our desk and open toward the chair.", "bolt-on", sizes,
          ["Groma's 24 in housing with the hooks cut off and four 0.28 in holes in its top. The width has not changed, so Groma's own 24 in drawer fits.",
           "It bolts up into the bottom slots of two bars: the desk's own jut rail nearest the chair, and one new 39 in bar beside it, 6 in away middle to middle, with a corner bracket at each end."],
          "Mild steel, 3/16 in housing and 0.075 in drawer", "laser cut, 2 and 4 bends, tapped M4, press-in nuts, zinc plated",
          "The steel and what is in the drawers hang from the desk's rails, which nobody has checked for this. Open drawers pull that side of the desk down.",
          "Where it fits: under the jut, 24 in of the 39 in rail between the desk's front rail and end rail. Its underside is 19.8 in above the floor with one drawer and 13.8 in with two, so knees and chair arms do not go under it. "
          "Where it does not fit: between the two long arms under the main top. It would fill the only knee space, and a front leg stands in the way of a full-width drawer. "
          "The drawers are Groma's, 8 in front to back. A deeper one needs longer slides, and Groma gives no drawer holes for those. The corner plates were checked as simple shapes. " + UNTESTED, src="drawer-unit")


BUILD = {"drawer-unit": build_drawer_unit, "drawer": build_drawer, "under-desk-drawer": build_under_desk,
         "magnet-board": lambda: build_slotted("magnet-board"), "slot-bar": lambda: build_slotted("slot-bar"), "cross-rail": build_cross_rail, "long-bar": build_long_bar,
         **{s: (lambda s=s: build_screen(s)) for s in ("screen-bar", "thin-screen-bar", "screen-bar-for-a-cable-cover", "thin-screen-bar-for-a-cable-cover")},
         "cable-cover": build_cable_cover, "tv-mount": build_tv_mount, "crate-arms": build_crate_arms, "desk": build_desk, "lamp-arm": build_lamp_arm,
         "reading-light": build_reading_light, "line-light": build_line_light, "long-arm": build_long_arm}

if __name__ == "__main__":
    G = Path(sys.argv[1]) / "parts"
    for name in sys.argv[2:] or BUILD:
        BUILD[name]()
