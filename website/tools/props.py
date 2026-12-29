# SPDX-License-Identifier: AGPL-3.0-or-later
"""Plain things to stand on the wall, drawn for this page. None is a drawing of a real product, book or record.

Each function gives a list of (solid, colour, kind), in inches, standing on z = 0 with its middle at x = 0, y = 0.
The room is toward -y. Kinds are wall.js's: s steel, w wood, t thing, d dark thing.
"""
import math
import cadquery as cq

I = 25.4
W = lambda p="XY": cq.Workplane(p)


def box(w, d, h, x=0, y=0, z=0, r=0):
    b = W().box(w * I, d * I, h * I, centered=(True, True, False))
    if r:
        b = b.edges("|Z").fillet(r * I)
    return b.translate((x * I, y * I, z * I))


def slab(w, h, d, x=0, y=0, z=0, r=0):
    """An upright sheet: wide, high, thick, corners rounded as seen from the front."""
    b = W("XZ").center(0, h / 2 * I).rect(w * I, h * I).extrude(d / 2 * I, both=True)
    if r:
        b = b.edges("|Y").fillet(r * I)
    return b.translate((x * I, y * I, z * I))


def cyl(r, h, x=0, y=0, z=0, r2=None):
    c = W().circle(r * I).extrude(h * I) if r2 is None else W().circle(r * I).workplane(offset=h * I).circle(r2 * I).loft()
    return c.translate((x * I, y * I, z * I))


def disc(r, d, x=0, y=0, z=0):
    """A round plate facing the room."""
    return W("XZ").circle(r * I).extrude(d / 2 * I, both=True).translate((x * I, y * I, z * I))


def rod(a, b, r):
    a, b = [cq.Vector(*(v * I for v in p)) for p in (a, b)]
    return cq.Workplane(obj=cq.Solid.makeCylinder(r * I, (b - a).Length, a, b - a))


def spin(pts, x=0, y=0, z=0, wall=0):
    """A turned shape from its (radius, height) outline."""
    p = W("XZ").polyline([(0, pts[0][1] * I)] + [(r * I, h * I) for r, h in pts] + [(0, pts[-1][1] * I)]).close().revolve(360, (0, 0, 0), (0, 1, 0))
    return p.translate((x * I, y * I, z * I))


def tilt(L, deg):
    return [(s.rotate((0, 0, 0), (1, 0, 0), deg), c, k) for s, c, k in L]


def mug(c="#c8452f"):
    b = cyl(1.6, 3.6).cut(cyl(1.4, 3.4, z=.3))
    h = W("XZ").center(1.75 * I, 1.8 * I).circle(1.1 * I).circle(.8 * I).extrude(.22 * I, both=True).cut(cyl(1.58, 5, z=-.5))
    return [(b.union(h), c, "t")]


def pencils():
    L = [(cyl(1.5, 4.2).cut(cyl(1.35, 4, z=.3)), "#3f4244", "d")]
    for i, c in enumerate(("#e3b341", "#c8452f", "#2c5282", "#3f6b52", "#e9e3d3")):
        a = i * 1.257
        L.append((rod((.5 * math.cos(a), .5 * math.sin(a), .5), (1.7 * math.cos(a), 1.7 * math.sin(a), 6.4 + .4 * (i % 3)), .15), c, "t"))
    return L


def plant(c="#e9dfca", leaf="#5f8f57", h=5.0, r=2.6, n=11, tall=9):
    L = [(cyl(r * .78, h, r2=r), c, "t"), (cyl(r * .9, .1, z=h), "#4a3b30", "d")]
    for i in range(n):
        a, t = i * 2.4, .35 + .5 * ((i * 7) % n) / n
        l = tall * (1.05 - .45 * t)
        p = W("XZ").moveTo(0, 0).threePointArc((l * .17 * I, l * .45 * I), (0, l * I)).threePointArc((-l * .17 * I, l * .45 * I), (0, 0)).close().extrude(.05 * I, both=True)
        p = p.rotate((0, 0, 0), (1, 0, 0), math.degrees(t) * .95).rotate((0, 0, 0), (0, 0, 1), math.degrees(a)).translate((0, 0, h * I))
        L.append((p, leaf, "t"))
    return L


def trailing(c="#b9543f", leaf="#5f8f57"):
    """A pot that drops through a pot shelf's hole, with a rim that rests on it."""
    L = [(cyl(2.0, 4.6, z=-4.2, r2=2.55), c, "t"), (cyl(3.0, .7, z=.02), c, "t")]
    return L + [(s.translate((0, 0, (.7 - .1) * I)), k, t) for s, k, t in plant(leaf=leaf, h=.1, r=2.4, tall=7, n=12)[2:]]


def vase(c="#4d7a86"):
    return [(spin([(1.4, 0), (2.4, 1.6), (2.7, 3.2), (2.0, 5.0), (.9, 6.2), (.8, 7.4), (1.1, 8.0)]), c, "t")]


def bowl(c="#d98a4e"):
    return [(spin([(1.4, 0), (1.5, .3), (3.4, 2.4), (3.2, 2.4), (1.2, .5)]), c, "t")]


def bottle(c="#6f8f74"):
    return [(spin([(1.45, 0), (1.45, 7.2), (.6, 9.0), (.55, 11.4), (.62, 11.4), (.62, 11.9)]), c, "t")]


def glass():
    return [(spin([(1.3, 0), (.15, .2), (.15, 3.2), (1.2, 4.2), (1.35, 5.4), (1.1, 6.6)]), "#e9f1f0", "t")]


def speaker():
    return [(box(6.6, 7, 11), "#2f3033", "d"), (disc(2.4, .2, y=-3.55, z=3.9), "#6b6e72", "t"), (disc(1.0, .3, y=-3.55, z=3.9), "#2f3033", "d"), (disc(1.0, .2, y=-3.55, z=8.6), "#6b6e72", "t")]


def radio():
    L = [(box(11, 4, 6, r=.4), "#e6dcc6", "t"), (disc(1.0, .5, 3.6, -2.1, 3.9), "#c8452f", "t"), (slab(5.6, 3.9, .12, -1.6, -2.05, 1.0, .2), "#3a3b3e", "d")]
    return L + [(rod((4.6, 1, 6), (7.4, 1, 12), .07), "#9a9ea2", "t")]


def box_(w=11, d=8, h=6, c="#caa06a"):
    return [(box(w, d, h), c, "t"), (box(w + .3, d + .3, 1.3, z=h - 1.1), c, "t")]


def spool(c="#e8501f", x=0):
    """A roll of printer filament, on its rim."""
    f = lambda y: disc(3.9, .16, y=y, z=3.9).cut(disc(1.05, .4, y=y, z=3.9))
    return [(f(-1.25), "#3a3b3e", "d"), (f(1.25), "#3a3b3e", "d"), (disc(3.5, 2.3, z=3.9).cut(disc(1.05, 3, z=3.9)), c, "t")]


def monitor(w=24.2, h=14.2):
    return [(slab(w, h, .7, r=.25), "#2f3033", "d"), (slab(w - .6, h - .9, .06, y=-.38, z=.6), "#7fa3bd", "t"),
            (slab(8, 5, .04, -5.5, -.43, 6.5, .2), "#e9e3d3", "t"), (slab(9, 8.4, .04, 5, -.43, 3.2, .2), "#e3b341", "t"), (slab(6, 2.6, .04, -5.6, -.43, 2.2, .2), "#c8452f", "t")]


def tv(w=48.6, h=27.8):
    L = [(slab(w, h, 1.4, r=.3), "#26272a", "d"), (slab(w - .8, h - 1.1, .06, y=-.72, z=.7), "#33405e", "t")]
    L.append((disc(5.2, .05, 10, -.77, 17), "#f0c27a", "t"))                                     # a plain landscape, as shapes
    for pts, c in (([(-23.8, .75), (-23.8, 9), (-13, 17), (-3, 8), (6, .75)], "#5d6f9c"), ([(-8, .75), (4, 11), (12, 6), (23.8, 13), (23.8, .75)], "#4d8a86")):
        L.append((W("XZ").polyline([(x * I, z * I) for x, z in pts]).close().extrude(.03 * I).translate((0, (-.77 - .02 * len(L)) * I, 0)), c, "t"))
    return L


def keyboard():
    L = [(box(14, 4.6, .5, r=.3), "#e4e4e0", "t")]
    for r in range(4):
        L.append((box(13, .8, .22, y=1.6 - r * 1.05, z=.5), "#fafaf6" if r % 2 else "#d8d9d6", "t"))
    return L


def laptop():
    s = tilt([(slab(12.4, 8.4, .2, r=.3), "#b9bdc1", "t"), (slab(11.7, 7.5, .04, y=-.13, z=.5), "#2f3033", "d")], -18)
    return [(box(12.4, 8.6, .5, r=.3), "#b9bdc1", "t"), (box(10.6, 3.6, .05, y=1.4, z=.5), "#3a3b3e", "d")] + [(p.translate((0, 4.2 * I, .5 * I)), c, k) for p, c, k in s]


def lamp():
    """A desk lamp. Its bulb is near x 6.2, y -2.6, z 13.5 (used for the light after dark)."""
    shade = cyl(3.0, 3.4, r2=1.1).rotate((0, 0, 0), (0, 1, 0), -24).translate((6.2 * I, -2.6 * I, 13 * I))
    return [(cyl(3.2, .7), "#2f3033", "d"), (rod((0, 0, .6), (-4.4, 0, 9.5), .2), "#2f3033", "d"), (rod((-4.4, 0, 9.5), (4.9, -2.4, 16), .2), "#2f3033", "d"), (cq.Workplane(obj=cq.Solid.makeSphere(.45 * I, angleDegrees1=-90)).translate((-4.4 * I, 0, 9.5 * I)), "#9a9ea2", "t"), (shade, "#2f3033", "d")]


def globe():
    return [(cyl(2.2, .5), "#8a6a48", "t"), (rod((0, 0, .4), (0, 0, 2), .2), "#8a6a48", "t"), (cq.Workplane(obj=cq.Solid.makeSphere(3.4 * I, angleDegrees1=-90)).translate((0, 0, 5.1 * I)), "#7fa3bd", "t")]


def clock():
    L = [(disc(4.4, .8, z=4.4), "#f4f1ea", "t"), (slab(.35, 3.0, .1, y=-.46, z=4.2), "#2f3033", "d"), (slab(2.4, .35, .1, x=1.05, y=-.46, z=4.2), "#2f3033", "d")]
    return L


def headphones():
    a = W("XZ").center(0, 3.4 * I).circle(3.2 * I).circle(2.85 * I).extrude(.4 * I, both=True).cut(box(8, 2, 3.4))
    return [(a, "#3a3b3e", "d")] + [(cyl(1.35, .9).rotate((0, 0, 0), (0, 1, 0), 90).translate((x * I, 0, 2.6 * I)), "#b9bdc1", "t") for x in (-3.4, 2.5)]


def robot():
    """A small block figure."""
    L = [(box(1.1, 1.3, 2, x=s * .8), "#4d8a86", "t") for s in (-1, 1)] + [(box(3.4, 2, 3, z=2), "#e3b341", "t"), (box(2.4, 1.8, 1.9, z=5.2), "#e9e3d3", "t"), (cyl(.5, .2, z=5), "#3a3b3e", "d")]
    return L + [(disc(.28, .1, s * .55, -.95, 6.3), "#2f3033", "d") for s in (-1, 1)] + [(box(.7, 1, 2.6, x=s * 2.1, z=2.3), "#c8452f", "t") for s in (-1, 1)]


def blocks():
    return [(box(2.4, 2.4, 2.4), "#c8452f", "t"), (box(2.4, 2.4, 2.4, x=2.9), "#2c5282", "t"), (box(2.4, 2.4, 2.4, x=1.3, z=2.4), "#e3b341", "t")]


def slot_profile(w, d, fill="#e4eaea"):
    """The end of a T-slot bar, as a small sculpture."""
    s = [(.51, -.128), (.51, .128), (.413, .128), (.413, .292), (.355, .292), (.17, .118), (.17, -.118), (.355, -.292), (.413, -.292), (.413, -.128)]
    p = W("XZ").rect(w * I, w * I).extrude(d / 2 * I, both=True)
    for a in (0, 90, 180, 270):
        p = p.cut(W("XZ").polyline([(u * w * I, v * w * I) for u, v in s]).close().extrude(d * I, both=True).rotate((0, 0, 0), (0, 1, 0), a))
    return p.cut(disc(w * .1, d * 3))


def poster(w=24, h=32):
    """A framed print of the T-slot section this wall is made of."""
    f = slab(w, h, .9).cut(slab(w - 1.2, h - 1.2, 2, z=.6))
    return [(f, "#2f3033", "d"), (slab(w - 1.1, h - 1.1, .2, z=.55), "#e8501f", "t"), (slot_profile(w * .62, .1).translate((0, -.18 * I, (h * .56) * I)), "#f4f1ea", "t"),
            (slab(w * .62, .5, .1, y=-.15, z=h * .17), "#f4f1ea", "t"), (slab(w * .3, .5, .1, x=-w * .16, y=-.15, z=h * .125), "#f4f1ea", "t")]


def cover(n):
    """A 12 in square sleeve with a plain pattern of its own."""
    pal = [("#e8501f", "#f4f1ea", "#26466d"), ("#26466d", "#e3b341", "#f4f1ea"), ("#e2ddd0", "#c8452f", "#2f3033"), ("#3f6b52", "#f0c94a", "#e9dfca"), ("#e8b23a", "#2f3033", "#c8452f"), ("#2f3033", "#7fa3bd", "#e8501f")][n % 6]
    L = [(slab(12.2, 12.2, .15), pal[0], "t")]
    y = -.1
    if n % 6 == 0:
        L += [(disc(r, .03, y=y - .02 * i, z=6.1), pal[1 + i % 2], "t") for i, r in enumerate((4.8, 3.6, 2.4, 1.2))]
    elif n % 6 == 1:
        L += [(slab(1.1, 3 + 1.5 * i, .04, -4.2 + 1.7 * i, y, 1.4), pal[1 + (i % 2)], "t") for i in range(6)]
    elif n % 6 == 2:
        L += [(slab(9.4, 1.1, .04, 0, y, 1.6 + 1.9 * i), pal[1 + (i % 2)], "t") for i in range(5)]
    elif n % 6 == 3:
        L += [(slab(4.4, 4.4, .04, x, y, z), pal[1 + ((x > 0) ^ (z > 5))], "t") for x in (-2.6, 2.6) for z in (1.1, 6.6)]
    elif n % 6 == 4:
        L += [(slot_profile(8.4, .04).translate((0, y * I, 6.1 * I)), pal[1], "t")]
    else:
        L += [(disc(3.0, .04, -1.6, y, 7), pal[1], "t"), (disc(3.0, .04, 1.6, y - .04, 5), pal[2], "t")]
    return L


def player():
    L = [(box(17, 14, 3.4, r=.3), "#8f6a48", "t"), (cyl(5.9, .5, x=-1.8, z=3.4), "#2f3033", "d"), (cyl(1.9, .05, x=-1.8, z=3.9), "#e8501f", "t"), (cyl(.9, 1.2, x=6.6, y=4.4, z=3.4), "#c9cdd0", "t")]
    return L + [(rod((6.6, 4.4, 4.4), (4.6, -2.6, 4.4), .14), "#c9cdd0", "t")]


def stack(cs=("#2c5282", "#e9e3d3", "#c8452f"), w=8.4, d=6):
    L, z = [], 0
    for i, c in enumerate(cs):
        h = (1.1, .8, 1.4, .9)[i % 4]
        L.append((box(w - .7 * i, d - .4 * i, h, x=.25 * (i % 2), z=z), c, "t"))
        z += h
    return L


def chair():
    """A plain work chair, its back to the room."""
    L = [(box(17, 16, .8, z=17, r=2.5), "#c98f55", "t"), (slab(16, 10, .6, y=-8.2, z=23, r=2.2), "#c98f55", "t")]
    for x in (-7, 7):
        L += [(rod((x, 6.5, 17), (x * 1.18, 8.4, 0), .4), "#b9bdc1", "t"), (rod((x, -6.5, 17), (x * 1.18, -8.4, 0), .4), "#b9bdc1", "t"), (rod((x * .8, -6.5, 17.2), (x * .8, -8, 26), .35), "#b9bdc1", "t")]
    return L


def rug(w=74, d=44):
    """Plain stripes. Thin and wide, so the drawing treats it as part of the floor."""
    L = [(box(w, d, .22), "#c9622f", "t")]
    for i, (s, c) in enumerate(((4, "#e9dfca"), (9, "#26466d"), (14, "#e3b341"))):
        L += [(box(w - s, 1.6, .06, y=q * (d / 2 - s / 2), z=.22), c, "t") for q in (-1, 1)]
    L += [(slot_profile(17, .06).rotate((0, 0, 0), (1, 0, 0), 90).translate((x * I, 0, .25 * I)), "#e9dfca", "t") for x in (-20, 0, 20)]
    return L


def floor_plant():
    return plant(c="#b8bcc0", h=11, r=6.4, n=15, tall=27, leaf="#4f7f52")


def crate():
    b = box(13, 13, 10.5).cut(box(11.8, 11.8, 10.5, z=.6))
    for z in (2.6, 5.2):
        b = b.cut(slab(9, 1.3, 30, z=z))
    return [(b, "#7fa3bd", "t")]


def bag():
    s = W("XY").rect(10 * I, 3 * I).workplane(offset=11 * I).rect(12 * I, 1.2 * I).loft()
    h = W("XZ").center(0, 11 * I).ellipse(2.2 * I, 5 * I).ellipse(1.9 * I, 4.7 * I).extrude(.12 * I, both=True).cut(box(8, 4, 11))
    return [(s, "#e6dcc6", "t"), (h, "#e6dcc6", "t")]
