# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Shared geometry for fitting Groma parts to 1 in, 10 series T-slot posts. Inches in, millimetres in the files.

Axes are Groma's: x across the bay (0 = middle), z up, y back toward the wall. y = 0 is the back face of
Groma's 1/4 in slotted front plate, y = -0.25 its front face. Hooks reach y = +0.165.
"""
import cadquery as cq

MM = 25.4
POST = 1.0                 # post is 1 x 1 in
SLOT_HALF = 0.128          # half the slot opening
SLOT_DEPTH = 0.33          # post face to slot floor (from the repo's rough profile, not the maker's drawing)
HOLE = 0.28                # clearance for 1/4-20
SIDE_GAP = 0.06            # shelf end to post side, so outside width = bay - 1.12, as in design B
NATIVE_FACE = -0.25        # bolt-on parts: y of the post's front face
STRIP_FACE = 0.188         # hook strip: y of the post's front face, behind the spacer
COL = 0.4845               # hook column, from the post's middle
_SLOT = [(.51, -.128), (.51, .128), (.413, .128), (.413, .292), (.355, .292), (.17, .118),
         (.17, -.118), (.355, -.292), (.413, -.292), (.413, -.128)]


def load(path):
    return cq.importers.importStep(str(path))


def save(wp, path):
    cq.exporters.export(wp, str(path))


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box((x1 - x0) * MM, (y1 - y0) * MM, (z1 - z0) * MM, centered=False)\
        .translate((x0 * MM, y0 * MM, z0 * MM))


def bounds(wp):
    b = cq.Compound.makeCompound(wp.solids().vals()).BoundingBox()
    return [v / MM for v in (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax)]


def volume(wp):
    return sum(s.Volume() for s in wp.solids().vals()) / MM ** 3


def post(x, z0, z1, face):
    """A T-slot post centred on x with its front face at y = face."""
    p = cq.Workplane("XY").rect(MM, MM).extrude((z1 - z0) * MM)
    for a in (0, 90, 180, 270):
        c = cq.Workplane("XY").polyline([(u * MM, v * MM) for u, v in _SLOT]).close().extrude((z1 - z0) * MM)
        p = p.cut(c.rotate((0, 0, 0), (0, 0, 1), a))
    return p.translate((x * MM, (face + .5) * MM, z0 * MM))


def overlap(a, b):
    """Shared volume, cubic inches."""
    return volume(a.intersect(b))


def _slab_ok(wp, x, w):
    """True if the section does not change between x and x + w."""
    b = bounds(wp)
    def cut(x0, x1):
        return volume(wp.intersect(box(x0, x1, b[2] - 1, b[3] + 1, b[4] - 1, b[5] + 1)))
    t = w / 4
    parts = [cut(x + i * t, x + (i + 1) * t) for i in range(4)]
    return min(parts) > 0 and max(parts) - min(parts) < 1e-4 * max(parts)


def clean_x(wp, w, x_from=0.05, x_to=None, step=0.25):
    """Smallest positive x where a slab of width w has a constant section on BOTH sides. None if there is none."""
    x_to = x_to or bounds(wp)[1] - 1.5
    x = x_from
    while x + w < x_to:
        if _slab_ok(wp, x, w) and _slab_ok(wp, -x - w, w):
            return x
        x += step
    return None


def resize(wp, width, x=None):
    """Change overall width by taking out, or adding, plain section at +-x. Ends, folds and holes keep their shape."""
    b = bounds(wp)
    d = (width - (b[1] - b[0])) / 2
    if abs(d) < 1e-6:
        return wp
    w = max(abs(d), 0.1) if d < 0 else 0.1
    x = clean_x(wp, w) if x is None else x
    if x is None:
        raise ValueError("no plain section to resize at")
    Y = (b[2] - 1, b[3] + 1, b[4] - 1, b[5] + 1)
    out = None
    if d < 0:
        mid = wp.intersect(box(-x, x, *Y))
        r = wp.intersect(box(x - d, b[1] + 1, *Y)).translate((d * MM, 0, 0))
        l = wp.intersect(box(b[0] - 1, -x + d, *Y)).translate((-d * MM, 0, 0))
        out = mid.union(r).union(l)
    else:
        mid = wp.intersect(box(-x, x, *Y))
        r = wp.intersect(box(x, b[1] + 1, *Y)).translate((d * MM, 0, 0))
        l = wp.intersect(box(b[0] - 1, -x, *Y)).translate((-d * MM, 0, 0))
        out = mid.union(r).union(l)
        for s in (1, -1):
            thin = wp.intersect(box(*sorted((s * x, s * (x + 0.02))), *Y))
            for f in thin.faces("<X" if s > 0 else ">X").vals():
                out = out.union(cq.Workplane(obj=cq.Solid.extrudeLinear(f, cq.Vector(s * d * MM, 0, 0))))
    return out.clean()


def strip_hooks(wp):
    """Cut off everything that reached into or behind Groma's slotted plate."""
    b = bounds(wp)
    return wp.cut(box(b[0] - 1, b[1] + 1, -0.2565, b[3] + 1, b[4] - 1, b[5] + 1))


def add_tabs(wp, z0, z1, holes, thick=0.1875, root=-0.6):
    """Carry both end panels back beside the posts and drill them for the side slot.

    z0..z1 must lie inside the end panel's back edge. holes = z of each bolt. The tab is in the panel's own
    plane, so it is the same flat blank and adds no bend. root = how far forward it overlaps the panel."""
    b = bounds(wp)
    yc = NATIVE_FACE + 0.5
    for s in (1, -1):
        xo = b[1] if s > 0 else b[0]
        x0, x1 = sorted((xo, xo - s * thick))
        tab = box(x0, x1, root, yc + 0.4, z0, z1).edges("|X and >Y").fillet(0.25 * MM)
        for z in holes:
            h = cq.Workplane("YZ").center(yc * MM, z * MM).circle(HOLE / 2 * MM).extrude(4 * MM, both=True)\
                .translate((xo * MM, 0, 0))
            tab = tab.cut(h)
        wp = wp.union(tab)
    return wp.clean()


def check_native(wp, bay, holes, solids=1):
    """The fit test every bolt-on part must pass. Returns a dict for the catalog; ok is False on any failure."""
    b = bounds(wp)
    posts = [post(s * bay / 2, b[4] - 2, b[5] + 2, NATIVE_FACE) for s in (1, -1)]
    hit = sum(overlap(wp, p) for p in posts)
    yc = NATIVE_FACE + 0.5
    # a 0.26 in pin through each hole into the slot must touch neither the part nor the post
    pin_hit = 0
    metal = True
    for s, p in zip((1, -1), posts):
        for z in holes:
            def rod(r, x0, x1):
                return cq.Workplane("YZ").center(yc * MM, z * MM).circle(r * MM).extrude((x1 - x0) * MM).translate((x0 * MM, 0, 0))
            xi = s * (bay / 2 - 0.5)
            x0, x1 = sorted((xi - s * 0.5, xi + s * 0.25))
            pin_hit += overlap(wp, rod(.125, x0, x1)) + overlap(p, rod(.125, x0, x1))
            metal &= overlap(wp, rod(.3, x0, x1)) > 0.01     # there is a panel around the hole
    v = [s.isValid() for s in wp.solids().vals()]
    r = dict(width=round(b[1] - b[0], 3), solids=len(v), valid=all(v), post_overlap_in3=round(hit, 5),
             bolt_overlap_in3=round(pin_hit, 5), volume_in3=round(volume(wp), 2))
    r["ok"] = (r["valid"] and len(v) == solids and hit < 1e-4 and pin_hit < 1e-4 and metal and b[1] - b[0] <= bay - 1.1)
    return r


def hook_strip(length, cols=(-1, 1)):
    """(plate, spacer): slotted plate and spacer that put Groma slots on a post. Slot k is centred on z = k + 0.5."""
    n = int(length)
    L = n - 0.0625
    hw = 0.953
    plate = box(-hw, hw, -0.25, 0, -L / 2, L / 2)
    zs = [k + 0.5 - n / 2 for k in range(n)]
    for c in cols:
        for z in zs:
            plate = plate.cut(box(c * COL - .1435, c * COL + .1435, -0.3, 0.05, z - .25, z + .25))
    spacer = box(-.3125, .3125, 0, STRIP_FACE, -L / 2, L / 2)
    # bolts sit on the solid webs between slots, about 6 in apart, the first and last 1 in from the ends
    gaps = max(1, -(-(n - 2) // 6))
    bolts = sorted({round(1 + (n - 2) * i / gaps) - n / 2 for i in range(gaps + 1)})
    for z in bolts:
        h = cq.Workplane("XZ").center(0, z * MM).circle(HOLE / 2 * MM).extrude(4 * MM, both=True)
        plate, spacer = plate.cut(h), spacer.cut(h)
    return plate, spacer, bolts
