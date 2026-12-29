# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Adapters that carry Groma parts on 1 in, 10 series T-slot, and the rail parts checked against them.

    python -I build_adapters.py <groma folder> [strips|rail|parts|bridge|notes|all]

Writes parts/<slug>/ and catalog/<slug>.json. Every check in the catalog is run here, none is typed in.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cadquery as cq  # noqa: E402
import tslot as t  # noqa: E402

ROOT = HERE.parent
SRC = Path(sys.argv[1]) / "parts"
STEEL = 0.2836             # lb per cubic inch
FACE = t.STRIP_FACE        # y of the T-slot face behind the spacer
RAIL_H, BACK_H = 0.9375, 0.625
HEAD_D, HEAD_H = 0.44, 0.132     # 1/4-20 button head
CSK_D = 0.51               # 82 degree countersink for a 1/4 in flat head
BOLT = 0.75                # bolt length, flat heads measured overall
WALL = 1.7                 # wall to the post's front face
RAIL_BAYS = (37, 32, 24, 16)
FLAT = "bolt-1/4-20x3/4-flat+nut"
BUTTON = "bolt-1/4-20x3/4+nut"


# ---------- small helpers ----------
def rnd(v, n=5):
    return round(v, n) + 0.0


def move(wp, x=0, y=0, z=0):
    return wp.translate((x * t.MM, y * t.MM, z * t.MM))


def rod(x, z, r, y0, y1):
    return cq.Workplane(obj=cq.Solid.makeCylinder(r * t.MM, (y1 - y0) * t.MM, cq.Vector(x * t.MM, y0 * t.MM, z * t.MM), cq.Vector(0, 1, 0)))


def near(wp, z0, z1, x0=-99, x1=99, y0=-1.0):
    """Only the piece of a big part that is close to an adapter. Keeps the checks quick."""
    return wp.intersect(t.box(x0, x1, y0, 3, z0, z1))


def hit(part, others):
    return sum(t.overlap(part, o) for o in others)


def valid(wp, n=1):
    s = wp.solids().vals()
    return len(s) == n and all(v.isValid() for v in s)


def size(wp):
    b = t.bounds(wp)
    return [round(b[1] - b[0], 2), round(b[3] - b[2], 2), round(b[5] - b[4], 2)]


def write(slug, name, wp):
    d = ROOT / "parts" / slug
    d.mkdir(parents=True, exist_ok=True)
    t.save(wp, d / name)
    return f"parts/{slug}/{name}"


def catalog(slug, data):
    p = ROOT / "catalog" / f"{slug}.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    print("wrote", p.name, flush=True)


def made(path, wp, material, blank, csk=0):
    return dict(path=path, qty=1, source="ours", material=material, blank_in=blank, bends=0, holes_tapped=0,
                countersinks=csk, weight_lb=round(t.volume(wp) * STEEL, 2))


def seat(part, z=0.0, x=0.0):
    """Slide a hooked part down until it rests in a slot whose centre is at the given z. Hook necks sit at part z = 0
    or, on the parts that hang either way up, wherever the neck's lower edge is, so it is read from the part."""
    neck = part.intersect(t.box(-99, 99, -0.2, -0.05, -99, 99))
    low = min(t.bounds(cq.Workplane(obj=s))[4] for s in neck.solids().vals())
    return move(part, x, 0, z - 0.25 - low), round(low, 3)


# ---------- the hook strip ----------
def strip(n, single=False):
    plate, spacer, bolts = t.hook_strip(n, (1,) if single else (-1, 1))
    if single:                       # cut flush with the post's outer face
        plate = plate.intersect(t.box(-0.5, 1, -1, 1, -99, 99))
    return plate, spacer, bolts


def strip_fasteners(bolts):
    """Bolt heads in front of the plate, and shanks back to the tip inside the slot."""
    out = []
    for z in bolts:
        out += [rod(0, z, HEAD_D / 2, -0.25 - HEAD_H, -0.25), rod(0, z, 0.125, -0.25, -0.25 + BOLT)]
    return out


HOOKED = ["two-way-shelf", "slim-shelf", "record-shelf", "cross-rail", "slot-bar", "pot-shelf", "step-shelf", "tv-mount", "drawer-unit"]


def check_strip():
    """Groma parts, unchanged, in both columns of a 16 in strip with its bolts in."""
    plate, spacer, bolts = strip(16)
    post = t.post(0, -9, 9, FACE)
    fast = strip_fasteners(bolts)
    r = {"bolts_into_slot_in": round(BOLT - 0.25 - FACE, 3),
         "bolts_hit_post_or_plate_in3": rnd(hit(plate, fast) + hit(spacer, fast) + hit(post, [f for f in fast])), "parts": {}}
    ref = [t.load(SRC / "double-upright-16-in/double-16-front.step"),
           move(t.load(SRC / "double-upright-16-in/double-16-back.step"), y=0.188)]
    for slug in HOOKED:
        g = t.load(next(p for p in (SRC / slug / f"{slug}-32-in.step", SRC / slug / f"{slug}.step", *sorted((SRC / slug).glob("*32*.step"))) if p.exists()))
        m, low = seat(g, 0.5)
        # its left end hangs in this strip's right column, and a second copy's right end in the left column
        a = near(move(m, 16), -7.9, 7.9, -1.5, 1.5, -4)
        b = near(move(m, -16), -7.9, 7.9, -1.5, 1.5, -4)
        both = a.union(b) if t.volume(a) and t.volume(b) else a
        ax, bx = t.bounds(a), t.bounds(b)
        r["parts"][slug] = dict(
            seated_in3=rnd(hit(both, [plate, spacer, post] + fast)),
            groma_upright_in3=rnd(hit(both, ref)),
            down_0_01_in3=rnd(t.overlap(move(both, z=-0.01), plate)),
            gap_between_neighbours_in=round(ax[0] - bx[1], 3))
    return r


def check_stack():
    """Two 16 in strips end to end: slot pitch over the joint, and a shelf whose hooks straddle it."""
    p, s, _ = strip(16)
    lo, hi = move(p, z=-8), move(p, z=8)
    zs = []
    for w in (lo, hi):
        for v in w.faces("<Y").wires().vals():
            b = v.BoundingBox()
            if abs(b.ylen) < 1e-3 and abs(b.zlen / t.MM - 0.5) < 1e-3 and b.center.x > 0:
                zs.append(round(b.center.z / t.MM, 4))
    zs.sort()
    pitch = sorted({round(b - a, 4) for a, b in zip(zs, zs[1:])})
    g, _ = seat(t.load(SRC / "two-way-shelf/two-way-shelf-32-in.step"), -2.5)     # its hooks are 5 in apart
    a = near(move(g, 16), -12, 12, -1.5, 1.5)
    lips = [t.bounds(cq.Workplane(obj=v)) for v in a.intersect(t.box(-9, 9, 0.03, 1, -99, 99)).solids().vals()]
    return dict(slots=len(zs), pitches_in=pitch, gap_at_joint_in=round(t.bounds(hi)[4] - t.bounds(lo)[5], 4),
                hooks_below_joint=sum(b[5] < 0 for b in lips), hooks_above_joint=sum(b[4] > 0 for b in lips),
                shelf_over_joint_in3=rnd(hit(a, [lo, hi, move(s, z=-8), move(s, z=8)])))


def strips():
    base, stack = check_strip(), check_stack()
    ok = (base["bolts_hit_post_or_plate_in3"] < 1e-4 and base["bolts_into_slot_in"] <= 0.33
          and all(v["seated_in3"] < 1e-4 and v["gap_between_neighbours_in"] > HEAD_D for v in base["parts"].values())
          and stack["pitches_in"] == [1.0] and stack["shelf_over_joint_in3"] < 1e-4
          and min(stack["hooks_below_joint"], stack["hooks_above_joint"]) == 1)
    print(json.dumps(dict(base=base, stack=stack, ok=ok), indent=1))
    common = dict(group="adapters", groma=None, fit="adapter", also_fits=[], material="Mild steel, 1/4 in plate and 3/16 in spacer",
                  process="laser cut, zinc plated", warning=None)
    for single in (False, True):
        slug = "hook-strip-single" if single else "hook-strip"
        sizes = {}
        for n in (16, 24, 48):
            p, s, bolts = strip(n, single)
            b = t.bounds(p)
            w = round(b[1] - b[0], 3)
            fp = write(slug, f"{slug}-plate-{n}-in.step", p)
            fs = write(slug, f"{slug}-spacer-{n}-in.step", s)
            chk = dict(valid=valid(p) and valid(s), bolts=len(bolts), plate_against_post_in3=rnd(t.overlap(p, t.post(0, -30, 30, FACE)) + t.overlap(s, t.post(0, -30, 30, FACE))))
            if single:
                # a bolt-on part beside it has its panel 0.56 in from the post's middle, at the same height
                chk["gap_to_bolt_on_part_next_bay_in"] = round(b[0] - (-0.56), 3)
            chk.update(bolts_into_slot_in=base["bolts_into_slot_in"], parts_hung=len(base["parts"]),
                       worst_seated_overlap_in3=max(v["seated_in3"] for v in base["parts"].values()),
                       pitch_over_a_joint_in=stack["pitches_in"][0])
            chk["ok"] = bool(ok and chk["valid"] and chk["plate_against_post_in3"] < 1e-4)
            if n == 16:
                chk["tested"] = base["parts"]
                chk["stacking"] = stack
            L = round(n - 0.0625, 4)
            sizes[str(n)] = dict(files=[made(fp, p, "steel-0.25", [w, L]), made(fs, s, "steel-0.188", [0.625, L])],
                                 size_in=[w, round(0.25 + FACE, 3), L], front_from_wall_in=round(WALL + FACE + 0.25, 2),
                                 hardware=[dict(id=BUTTON, qty=len(bolts))], check=chk)
        catalog(slug, dict(
            slug=slug, name="Hook strip, one column" if single else "Hook strip",
            line=("Puts one column of Groma slots on a T-slot post, flush with the post's other side." if single else
                  "Puts two columns of Groma slots on a T-slot post, so Groma's own shelves hang on it unchanged."),
            **common,
            changes=["New part. The slots are the size and spacing of Groma's double upright, with a slot every inch.",
                     "One row of 1/4-20 bolts into the post's front slot replaces the wall screws and plate screws."]
            + (["One column only, cut flush with the post. Turn it over for the other end of the wall."] if single else []),
            notes=("Use it on end posts, and where the bay on the other side has bolt-on parts: a double strip is in the way of a bolt-on "
                   "part at the same height, this one clears it by 0.06 in. " if single else
                   "Posts must be 32, 24 or 16 in apart. Do not put a bolt-on part beside it at the same height, because they touch. ")
            + "Keep the plate at 1/4 in: the hook throats are made for it. A 3/16 in plate adds 1/16 in of play, which drops the front of a two-way shelf by about 0.1 in. "
              "To stack two, leave a 1/16 in gap so the slots stay 1 in apart, and set it with a shelf hooked over the joint. "
              "The bolts reach 0.31 in into a slot taken as 0.33 in deep. Measure your bar first.",
            sizes=sizes))


# ---------- the rail ----------
def rail_len(bay):
    return bay - 2.0       # stops short of the hook strips, which reach 0.953 in from each post's middle


def rail_holes(bay):
    L = rail_len(bay)
    n = max(1, -(-(L - 2) // 7))
    return [round(-(L / 2 - 1) + (L - 2) * i / n, 4) for i in range(int(n) + 1)]


def rail(bay):
    """(plate, spacer, hole x): lies on the front slot of a level T-slot bar. z = 0 is the middle of the bar."""
    L = rail_len(bay)
    plate = t.box(-L / 2, L / 2, -0.25, 0, -RAIL_H / 2, RAIL_H / 2)
    spacer = t.box(-L / 2, L / 2, 0, FACE, -BACK_H / 2, BACK_H / 2)
    deep = (CSK_D - t.HOLE) / 2 / 0.8693          # tan 41 degrees
    xs = rail_holes(bay)
    for x in xs:
        cone = cq.Solid.makeCone(CSK_D / 2 * t.MM, t.HOLE / 2 * t.MM, deep * t.MM, cq.Vector(x * t.MM, -0.25 * t.MM, 0), cq.Vector(0, 1, 0))
        plate = plate.cut(rod(x, 0, t.HOLE / 2, -1, 1)).cut(cq.Workplane(obj=cone))
        spacer = spacer.cut(rod(x, 0, t.HOLE / 2, -1, 1))
    return plate, spacer, xs


def level_bar(bay):
    """The T-slot bar between two posts, front face level with the posts' front face."""
    b = t.post(0, -(bay - 1) / 2, (bay - 1) / 2, FACE).rotate((0, (FACE + .5) * t.MM, 0), (0, (FACE + .5) * t.MM + 1, 0), 90)
    return b


def bracket(x, side, up):
    """Rough 10 series corner bracket, 1 in, in the corner of post and bar. side: which way the post is."""
    a = t.box(-1, 0, FACE, FACE + 1, 0, 0.188).union(t.box(-0.188, 0, FACE, FACE + 1, 0, 1))
    if side < 0:
        a = a.mirror("YZ")
    if not up:
        a = a.mirror("XY")
    return move(a, x, 0, 0.5 if up else -0.5)


def rail_assembly(bay):
    p, s, xs = rail(bay)
    e = (bay - 1) / 2
    return dict(plate=p, spacer=s, bar=level_bar(bay), posts=[t.post(k * bay / 2, -6, 6, FACE) for k in (1, -1)],
                brackets=[bracket(k * e, k, u) for k in (1, -1) for u in (True, False)],
                bolts=[rod(x, 0, 0.125, -0.25, -0.25 + BOLT) for x in xs])


def rail_step():
    sizes = {}
    for bay in RAIL_BAYS:
        a = rail_assembly(bay)
        p, s, xs = rail(bay)
        L = rail_len(bay)
        fp = write("rail", f"rail-front-{bay}-in.step", p)
        fs = write("rail", f"rail-spacer-{bay}-in.step", s)
        solids = [p, s, a["bar"]] + a["posts"]
        clash = sum(t.overlap(solids[i], solids[j]) for i in range(len(solids)) for j in range(i))
        clash += sum(hit(b, solids) for b in a["brackets"])
        chk = dict(valid=valid(p) and valid(s), assembly_overlap_in3=rnd(clash), bolts=len(xs),
                   bolt_overlap_in3=rnd(sum(hit(b, [p, s, a["bar"]]) for b in a["bolts"])),
                   bolts_into_slot_in=round(BOLT - 0.25 - FACE, 3), longest_gap_between_bolts_in=round(max(b - c for b, c in zip(xs[1:], xs)), 2),
                   gap_to_a_hook_strip_in=round(bay / 2 - 0.953 - L / 2, 3))
        chk["ok"] = bool(chk["valid"] and clash < 1e-4 and chk["bolt_overlap_in3"] < 1e-4 and chk["gap_to_a_hook_strip_in"] > 0)
        print("rail", bay, chk, flush=True)
        sizes[str(bay)] = dict(files=[made(fp, p, "steel-0.25", [L, RAIL_H], len(xs)), made(fs, s, "steel-0.188", [L, BACK_H])],
                               size_in=[L, round(0.25 + FACE, 3), RAIL_H], front_from_wall_in=round(WALL + FACE + 0.25, 2),
                               hardware=[dict(id=FLAT, qty=len(xs)), dict(id="bar-1010-per-in", qty=bay - 1), dict(id="corner-bracket-10s", qty=4)],
                               check=chk)
    catalog("rail", dict(
        slug="rail", name="Rail", group="adapters",
        line="A level rail between two posts. Groma's hooks, small shelves and lights clip over its top edge.",
        groma=None, fit="adapter", also_fits=[], material="Mild steel, 1/4 in front and 3/16 in spacer, on a 1 in T-slot bar",
        process="laser cut, countersunk, zinc plated",
        changes=["New part. Same edge, height and stand-off as Groma's level rail, so its clips fit unchanged.",
                 "It bolts to a level T-slot bar with flat-head 1/4-20 bolts. Groma's screws to the wall.",
                 "No slots along its face. None of the clip-on parts use them."],
        warning=None,
        notes="The bar is the bay less 1 in, cut to fit between the posts with its face level with theirs. A corner bracket above and one below hold each "
              "end, in the posts' side slots. Four brackets come with their own bolts and nuts. They keep the bar from turning when something pulls on the front. "
              "The rail is 2 in shorter than the bay, so it clears hook strips on the posts. Leave about 1 in free above the rail to lift parts on. "
              "Where hook strips are already on posts 32, 24 or 16 in apart, Groma's own cross rail does the same job with no bar, but it stands "
              "1.27 in further forward and does not fit a 37 in bay. The bolts reach 0.31 in into a slot taken as 0.33 in deep. Measure your bar first.",
        sizes=sizes))


# ---------- the bridge ----------
def bridge_assembly():
    p, s, bolts = strip(16, True)
    out = dict(strips=[], spacers=[], bars=[], brackets=[], bolts=[])
    for k in (1, -1):                 # the slots face in, toward the middle of the bay
        turn = (lambda w: w.mirror("YZ")) if k > 0 else (lambda w: w)
        out["strips"].append(move(turn(p), k * 16))
        out["spacers"].append(move(turn(s), k * 16))
        out["bolts"] += [rod(k * 16, z, 0.125, -0.25, -0.25 + BOLT) for z in (7, -7)]
        out["bolts"] += [rod(k * 16, z, HEAD_D / 2, -0.25 - HEAD_H, -0.25) for z in (7, -7)]
    for z in (7, -7):
        out["bars"].append(move(level_bar(37), z=z))
        out["brackets"] += [move(bracket(k * 18, k, u), z=z) for k in (1, -1) for u in (True, False)]
    out["posts"] = [t.post(k * 18.5, -10, 10, FACE) for k in (1, -1)]
    return out


def bridge():
    a = bridge_assembly()
    metal = a["strips"] + a["spacers"] + a["bars"] + a["posts"]
    clash = sum(t.overlap(metal[i], metal[j]) for i in range(len(metal)) for j in range(i))
    clash += sum(hit(b, metal) for b in a["bolts"] + a["brackets"])
    parts = {}
    for slug in ("two-way-shelf", "slim-shelf", "record-shelf", "cross-rail"):
        g, _ = seat(t.load(SRC / slug / f"{slug}-32-in.step"), 3.5)
        parts[slug] = rnd(hit(near(g, -9, 9), metal + a["bolts"] + a["brackets"]))
    chk = dict(assembly_overlap_in3=rnd(clash), strip_to_post_gap_in=round(18 - 16.5, 2), groma_32_in_parts_seated_in3=parts)
    chk["ok"] = bool(clash < 1e-4 and max(parts.values()) < 1e-4)
    print("bridge", chk, flush=True)
    p, s, _ = strip(16, True)
    files = [made("parts/hook-strip-single/hook-strip-single-plate-16-in.step", p, "steel-0.25", [1.453, 15.9375]),
             made("parts/hook-strip-single/hook-strip-single-spacer-16-in.step", s, "steel-0.188", [0.625, 15.9375])]
    for f in files:
        f["qty"] = 2
    catalog("bay-bridge", dict(
        slug="bay-bridge", name="Bay bridge", group="adapters",
        line="Lets Groma's 32 in parts hang in the 37 in bays by the TV.", groma=None, fit="adapter", also_fits=[],
        material="Two level T-slot bars and two one-column hook strips", process="bars cut to length, strips laser cut and zinc plated",
        changes=["No new steel. Two 36 in bars go between the posts, 14 in apart. A 16 in one-column hook strip bolts to both bars at each side, "
                 "32 in apart, slots facing in."],
        warning=None,
        notes="Only the top and bottom bolt of each strip land on a bar. The strip spans 14 in between them with nothing behind it, so hang heavy parts from the slots "
              "nearest the bars, or put a 13 in piece of T-slot bar behind each strip. Vertical load rests on the lips of the bars' slots. The strips stay 32 in apart by "
              "clamping alone, so set them with a shelf hooked in. Parts use the middle 32 in of the bay and leave about 2.4 in at each side. For one shelf, a 37 in "
              "bolt-on version is simpler and cheaper. Use the bridge for parts that have no 37 in version, or that you want to swap.",
        sizes={"37": dict(files=files, size_in=[36.0, 1.44, 15.94], front_from_wall_in=round(WALL + FACE + 0.25, 2),
                          hardware=[dict(id=BUTTON, qty=4), dict(id="bar-1010-per-in", qty=72), dict(id="corner-bracket-10s", qty=8)], check=chk)}))


# ---------- Groma's rail parts, unchanged ----------
S25, S19, S08 = "steel-0.25", "steel-0.188", "steel-0.075"
FLAT_CUT, NAME = "laser cut flat, zinc plated", {S25: "Mild steel, 1/4 in", S19: "Mild steel, 3/16 in", S08: "Mild steel, 14 gauge"}
FRAMES = " The rail's face is 2.14 in from the wall here, so a frame leans back into open space instead of against a wall."
# slug: name, line, material, bends, blank (None = the flat outline), group, note
RAIL_PARTS = {    # bends of None are looked up in BENDS
    "coat-hook": ("Coat hook", "One flat hook for a coat, anywhere along the rail.", S25, 0, None, "rail", None),
    "small-hook": ("Small hook", "A short hook for keys.", S25, 0, None, "rail", None),
    "long-hook": ("Long hook", "A deeper hook that takes a few bags.", S25, 0, None, "rail", None),
    "big-hook": ("Big hook", "A 3 in half circle for a coil of cord or a big bag.", S25, 0, None, "rail", None),
    "picture-hook": ("Picture hook", "Holds a framed picture by its wire.", S25, 0, None, "rail", "Hangs from the rail." + FRAMES),
    "key-shelf": ("Key shelf", "A small shelf for keys and a phone.", S19, 2, None, "rail", None),
    "fork": ("Fork", "Two prongs for a guitar or a broom.", S19, 2, None, "rail", None),
    "ledge": ("Ledge", "Used in pairs. Holds a frame, a record or a book standing up.", S25, 0, None, "rail", "Order two." + FRAMES),
    "cord-cleat": ("Cord cleat", "Winds up a cord.", S25, 0, None, "rail", None),
    "cup-ring": ("Cup ring", "Holds a tumbler or a cup of pencils.", S19, 2, None, "rail", None),
    "bin-strip": ("Bin strip", "Holds four plastic bins, each 4 in wide.", S08, None, None, "rail", None),
    "short-bar": ("Short bar", "A 5/8 in bar between two plates, for towels or hangers.", S25, 0, None, "bars", None),
    "globe-light": ("Globe light", "Holds a bare globe bulb and its socket.", S19, 2, None, "lights", "Steel only. The cord set and bulb are bought."),
    "picture-light": ("Picture light", "Hides an LED bar that lights a picture below it.", S19, 3, None, "lights",
                      "Steel only. The LED bar and driver are bought. Groma puts it over a frame on the wall. Here it sits further from the wall, so the light lands lower."),
}


def rail_part(slug):
    if slug != "short-bar":
        return t.load(SRC / slug / f"{slug}.step")
    out = None
    for n, x in (("end-left", -8.0), ("end-right", 8.0), ("rod", 0)):
        g = t.load(SRC / slug / f"short-bar-{n}.step")
        b = t.bounds(g)
        if n != "rod":
            g = move(g, x)
        out = g if out is None else out.add(g)
    return cq.Workplane(obj=cq.Compound.makeCompound(out.solids().vals()))


def solids_of(wp):
    return [cq.Workplane(obj=s) for s in wp.solids().vals()]


def total(part, others):
    return sum(t.overlap(p, o) for p in solids_of(part) for o in others)


def bearing(part, plate):
    """Contact, in square inches, found by pushing the seated part 0.004 in into the plate three ways."""
    e = 0.004
    return dict(on_top_in2=round(total(move(part, z=-e), [plate]) / e, 3), on_front_in2=round(total(move(part, y=e), [plate]) / e, 3),
                behind_in2=round(total(move(part, y=-0.02 - e), [plate]) / e, 3))


def lift(part, blocks):
    """Straight up in small steps, then forward. Returns the lift needed and the worst clash on that path."""
    worst = 0
    for i in range(1, 9):
        worst = max(worst, total(move(part, z=i * 0.02), blocks))
    for y in (-.05, -.1, -.2, -.3, -.45):
        worst = max(worst, total(move(part, y=y, z=0.16), blocks))
    return rnd(worst)


def rail_parts(only=None):
    a = rail_assembly(37)
    ours = [a["plate"], a["spacer"], a["bar"]]
    gromas = [t.load(SRC / "level-rail/level-rail-front.step"), move(t.load(SRC / "level-rail/level-rail-back.step"), y=FACE)]
    # part of the cross rail that a clip sees, moved so its front plate lies where ours does
    cb = t.bounds(t.load(SRC / "cross-rail/cross-rail-32-in.step"))
    cross = move(t.load(SRC / "cross-rail/cross-rail-32-in.step"), y=-0.25 - cb[2], z=0.469 - cb[5])
    for slug, (name, line, mat, bends, blank, group, note) in RAIL_PARTS.items():
        if only and slug not in only:
            continue
        g = rail_part(slug)
        b = t.bounds(g)
        lips = [t.bounds(cq.Workplane(obj=s)) for s in g.intersect(t.box(-99, 99, 0.03, 1, 0.3, 0.5)).solids().vals()]
        reach = max(abs(v) for q in lips for v in q[:2])
        bays = [n for n in RAIL_BAYS if rail_len(n) / 2 >= reach]
        # at the middle, and centred on a bolt of the rail
        at_bolt = move(g, rail_holes(37)[3] - (0 if len(lips) == 1 else lips[-1][0] + (lips[-1][1] - lips[-1][0]) / 2))
        r = dict(seated_overlap_in3=rnd(total(g, ours)), seated_over_a_bolt_in3=rnd(total(at_bolt, ours + a["bolts"])),
                 on_groma_rail_in3=rnd(total(g, gromas)), on_cross_rail_in3=rnd(total(g, [cross])),
                 lift_needed_in=round(0.469 - min(q[4] for q in lips), 3) if lips else None,
                 lift_path_clash_in3=lift(g, ours), bears_ours=bearing(g, ours[0]), bears_groma=bearing(g, gromas[0]),
                 clear_of_bar_in=round(FACE - b[3], 3), rail_bays=sorted(bays))
        same = all(r["bears_ours"][k] >= r["bears_groma"][k] - 0.002 for k in r["bears_ours"])
        r["ok"] = bool(max(r["seated_overlap_in3"], r["seated_over_a_bolt_in3"], r["lift_path_clash_in3"]) < 1e-4 and same and r["bears_ours"]["on_top_in2"] > 0)
        print(slug, json.dumps(r), flush=True)
        sz = [round(b[1] - b[0], 2), round(b[3] - b[2], 2), round(b[5] - b[4], 2)]
        thick = float(mat.split("-")[1])
        lb = round(t.volume(g) * STEEL, 2)
        hw, notes = [], []
        if slug == "short-bar":
            files = [dict(path=f"groma/parts/short-bar/short-bar-end-{s}.step", qty=1, source="groma", material=S25, blank_in=[3.23, 1.13], bends=0,
                          holes_tapped=0, countersinks=1, weight_lb=round(0.774 * STEEL, 2)) for s in ("left", "right")]
            files.append(dict(path="groma/parts/short-bar/short-bar-rod.step", qty=1, source="groma", material="rod-steel-0.625", blank_in=[15.75, 0.625], bends=0,
                              holes_tapped=2, countersinks=0, weight_lb=round(4.832 * STEEL, 2)))
            hw = [dict(id="screw-m4x12-flat", qty=2)]
        else:
            if bends == 0:
                blank = sorted((sz[1], sz[2]), reverse=True)
            else:
                blank = BLANKS[slug](sz, thick)
            files = [dict(path=f"groma/parts/{slug}/{slug}.step", qty=1, source="groma", material=mat, blank_in=[round(v, 2) for v in blank],
                          bends=BENDS.get(slug, bends), holes_tapped=0, countersinks=0, weight_lb=lb)]
        if note:
            notes.append(note)
        if len(bays) < 4:
            notes.append(f"Its clips are {2 * reach:.1f} in apart, so it needs the {min(bays)} in rail or longer.")
        out = round(WALL + FACE - b[2], 2)
        catalog(slug, dict(
            slug=slug, name=name, group=group, line=line, groma=slug, fit="rail", also_fits=["hook-strip"],
            material=NAME[mat], process=(FLAT_CUT if slug != "short-bar" else "ends laser cut flat and countersunk, bar cut and tapped at both ends") if bends == 0 else f"laser cut, {BENDS[slug]} bends, zinc plated",
            changes=["None. Groma's file as it is, on our rail."],
            warning=f"It holds its load {out} in from the wall, past the front feet at 13.95 in." if out > 13.95 else None,
            notes=" ".join(notes + ["It also clips on Groma's cross rail, which hangs on two hook strips."]),
            sizes={"one": dict(files=files, size_in=sz, front_from_wall_in=out, hardware=hw, check=r)}))


# folded sizes laid flat: across, then front to back
_sides = lambda sz, th: [sz[0] + 2 * (sz[2] - th), sz[1]]
BLANKS = {"key-shelf": _sides, "fork": _sides, "cup-ring": _sides, "globe-light": _sides,
          "picture-light": lambda sz, th: [sz[0] + 2 * (sz[2] - th), sz[1] + 1.4],
          "bin-strip": lambda sz, th: [sz[0] + 2 * (sz[1] - th), sz[2]]}
BENDS = {"key-shelf": 2, "fork": 2, "cup-ring": 2, "globe-light": 2, "picture-light": 3, "bin-strip": 2}


def wire_clip():
    """It hooks into an upright's slot beside a shelf end, not over a rail. Checked on the hook strip, and on our rail to be sure."""
    p, s, bolts = strip(16)
    a = rail_assembly(32)
    r = {}
    for side, k in (("right", 1), ("left", -1)):
        g = seat(t.load(SRC / f"wire-clip/wire-clip-{side}.step"), 0.5, -k * 16)[0]
        blocks = [p, s, t.post(0, -9, 9, FACE)] + strip_fasteners(bolts)
        up = [t.overlap(move(g, z=0.02 * i), p) for i in range(0, 14)]
        out = [t.overlap(move(g, y=-y, z=0.26), p) for y in (0.05, 0.15, 0.25, 0.4)]
        r[side] = dict(seated_overlap_in3=rnd(hit(g, blocks)), down_0_01_in3=rnd(t.overlap(move(g, z=-0.01), p)),
                       lift_path_clash_in3=rnd(max(up + out)))
    g = t.load(SRC / "wire-clip/wire-clip-right.step")
    low = seat(g)[1]
    on_rail = move(g, -10, z=0.469 - low)
    r["on_our_rail_in3"] = rnd(hit(on_rail, [a["plate"], a["spacer"]]))
    r["on_groma_rail_in3"] = rnd(hit(on_rail, [t.load(SRC / "level-rail/level-rail-front.step"), move(t.load(SRC / "level-rail/level-rail-back.step"), y=FACE)]))
    r["ok"] = bool(all(r[k]["seated_overlap_in3"] < 1e-4 and r[k]["lift_path_clash_in3"] < 1e-4 and r[k]["down_0_01_in3"] > 0 for k in ("right", "left")))
    print("wire-clip", json.dumps(r), flush=True)
    sz = size(g)
    catalog("wire-clip", dict(
        slug="wire-clip", name="Wire clip", group="rail", line="Hooks into a slot of the hook strip and holds a cord beside the post.", groma="wire-clip", fit="hook-strip", also_fits=[],
        material=NAME[S08], process="laser cut, 1 bend, zinc plated", changes=["None. Groma's file as it is, on our hook strip."], warning=None,
        notes="Right and left. It hooks into an upright's slot. It does not seat on our rail, or on Groma's level rail, because the spacer behind the plate is in "
              "its way. On posts without a hook strip, a plain slot cover or a zip-tie block in the T-slot does the job.",
        sizes={"one": dict(files=[dict(path=f"groma/parts/wire-clip/wire-clip-{s}.step", qty=1, source="groma", material=S08, blank_in=[1.4, 0.7], bends=1,
                                       holes_tapped=0, countersinks=0, weight_lb=round(0.037 * STEEL, 3)) for s in ("right", "left")],
                           size_in=sz, front_from_wall_in=round(WALL + FACE + 0.528, 2), hardware=[], check=r)}))


def not_needed():
    post = "Our T-slot post does this job. A hook strip gives it the same slots where a part needs them."
    two = "One post carries both bays, with parts in its two side slots or on a two-column hook strip."
    rows = [("upright-16-in", "Upright, 16 in", post), ("upright-24-in", "Upright, 24 in", post), ("upright-48-in", "Upright, 48 in", post),
            ("double-upright-16-in", "Double upright, 16 in", two), ("double-upright-24-in", "Double upright, 24 in", two), ("double-upright-48-in", "Double upright, 48 in", two),
            ("back-plate", "Back plate", "It screws an upright to the wall. Our posts stand on the floor, and only the anti-tip tethers go into the wall."),
            ("level-rail", "Level rail", "It screws to studs. Our rail has the same edge and bolts to a T-slot bar between two posts."),
            ("joining-key", "Joining key", "It lines up two back plates end to end. Our posts are one length of bar, and stacked hook strips are lined up by the bolts and a 1/16 in gap."),
            ("aligner", "Aligner", "It sets the distance between uprights on a bare wall. A shelf or a cut bar sets ours, and the feet level the posts.")]
    catalog("_not-needed", [dict(groma=g, name=n, why=w) for g, n, w in rows])


if __name__ == "__main__":
    what = sys.argv[2] if len(sys.argv) > 2 else "all"
    if what in ("strips", "all"):
        strips()
    if what in ("rail", "all"):
        rail_step()
    if what in ("bridge", "all"):
        bridge()
    if what in ("parts", "all"):
        rail_parts(sys.argv[3:] or None)
        wire_clip()
    if what in ("notes", "all"):
        not_needed()
