# SPDX-License-Identifier: AGPL-3.0-or-later
"""The big wall: an earlier version of the one in this repo (posts, floor bars, desk, TV), with the parts hung on it and plain props.

Inches here, measured as the design measures them: x from the corner of the room, y out from the wall (negative), z up.
Writes hero.json in the format wall.js reads.
"""
import math, random
import cadquery as cq
import meshes, props
from props import box, cyl, W, I

MID = 107.0                                     # the middle of the picture, from the corner
POSTS = [(22, 77.25), (54, 77.25), (86, 77.25), (123, 53.25), (160, 53.25), (197, 25.25)]
BAYS = [(22, 54), (54, 86), (86, 123), (123, 160), (160, 197)]
OFF, FRONT, FOOT = .7, 1.7, 1.75                # posts off the wall, their front face, where they start
NATIVE, STRIP = -1.45, -1.888                   # y of a bolt-on part's and a hooked part's own zero
STEEL, ALU, DARK, PLY = "#e4eaea", "#d3d8db", "#3a3b3e", "#d9b98a"
SLOT = [(.51, -.128), (.51, .128), (.413, .128), (.413, .292), (.355, .292), (.17, .118), (.17, -.118), (.355, -.292), (.413, -.292), (.413, -.128)]


def tslot(length):
    """1 x 1 in, four slots, the repo's rough section. Along z from 0."""
    p = W().rect(I, I).extrude(length * I)
    for a in (0, 90, 180, 270):
        p = p.cut(W().polyline([(u * I, v * I) for u, v in SLOT]).close().extrude(length * I).rotate((0, 0, 0), (0, 0, 1), a))
    return p


def plate_l(s=2.0, t=.125, w=1.0):
    """A flat corner plate, against x = 0, going up and out."""
    return W("YZ").polyline([(0, 0), (-s * I, 0), (-s * I, w * I), (-w * I, w * I), (-w * I, s * I), (0, s * I)]).close().extrude(t * I)


def bracket():
    """A corner bracket under a bar: against y = 0 and z = 0, reaching out and down 1 in."""
    b = W("YZ").polyline([(0, 0), (-1 * I, 0), (-1 * I, -.15 * I), (-.15 * I, -1 * I), (0, -1 * I)]).close().extrude(.4 * I, both=True)
    return b.cut(W("YZ").polyline([(-.16 * I, -.16 * I), (-.8 * I, -.16 * I), (-.16 * I, -.8 * I)]).close().extrude(.28 * I, both=True))


class Hero:
    def __init__(self, shapes):
        self.lib, self.shapes, self.ref, self.cols, self.objs, self.place, self.sys, self.books = shapes, [], {}, [], [], [], [], []
        self.rnd = random.Random(606)

    def col(self, c):
        if c not in self.cols:
            self.cols.append(c)
        return self.cols.index(c)

    def shape(self, key, make):
        """A shape by name. `make` is a name in shapes.json, or a solid."""
        if key not in self.ref:
            self.ref[key] = len(self.shapes)
            self.shapes.append(make if isinstance(make, str) else meshes.pack(make.val() if len(make.vals()) == 1 else cq.Compound.makeCompound(make.vals()), tol=.25, ang=.42))
        return self.ref[key]

    def put(self, key, make, x, y, z, col=STEEL, kind="s", own=-1):
        i = self.shape(key, make)
        self.place.append([i, round((x - MID) * I, 2), round(y * I, 2), round(z * I, 2), self.col(col), "swtdic".index(kind), own])
        return i, self.place[-1][1:4]

    def thing(self, key, L, x, y, z, turn=0):
        """A prop. Things have a name, so the page can move each on its own."""
        self.objs.append(f"{key}#{len(self.objs)}")
        own = len(self.objs) - 1
        for n, (s, c, k) in enumerate(L):
            self.put(f"{key}:{turn}:{n}:{own}", s.rotate((0, 0, 0), (0, 0, 1), turn) if turn else s, x, y, z, c, k, own)

    def part(self, parts, slug, key, x, y, z, opens=()):
        """One of our parts, if it is there. Its shapes come from shapes.json, so they are not stored twice."""
        p = parts.get(slug)
        s = p and p["sizes"].get(key)
        if not s:
            return False
        bits = []
        for ref, dx, dy, dz, *more in s["bits"]:
            col = more[0] if more and more[0] else None
            if ref.startswith("drawer:") and slug != "drawer":      # a drawer is shut here, and slides when it is pointed at
                self.objs.append(f"d:{slug}|{key}#{len(self.objs)}")
                self.put("part:" + ref, ref, x + dx / I, y - 8.577, z + dz / I, STEEL, "s", len(self.objs) - 1)
                continue
            i, at = self.put("part:" + ref, ref, x + dx / I, y + dy / I, z + dz / I, col or ("#cfe3df" if ref.startswith("glass_") else STEEL), "w" if ref.startswith("wood_") else "t" if col else "s")
            bits.append([i, *at])
        self.sys.append([slug, key, bits])
        return True

    def row(self, x0, x1, z, y, tall=(7, 10), deep=(5.2, 7), lean=True):
        """Plain books, standing, with their backs `y` out from the wall."""
        r, x = self.rnd, x0
        pal = ["#e9e3d3", "#c8452f", "#2c5282", "#e3b341", "#f3f1ea", "#3f6b52", "#d98a4e", "#9fb4c4", "#d9d2c0", "#7a3b3b", "#2f3033", "#e8501f", "#26466d"]
        while x < x1:
            w, h, d = r.uniform(.5, 1.6), r.uniform(*tall), r.uniform(*deep)
            if x + w > x1:
                break
            c = r.choice(pal)
            self.books.append([self.col(c), int(c == "#2f3033"), *(round(v * I, 1) for v in (w - .03, 0, 0, 0, 0, h, 0, -d, 0, x - MID, y, z))])
            x += w
        if lean:                                            # the last one leans on the row
            a, h, d, w = .2, r.uniform(*tall), r.uniform(*deep), .9
            s, k = math.sin(a), math.cos(a)
            self.books.append([self.col(r.choice(pal)), 0, *(round(v * I, 1) for v in (w * k, 0, w * s, -h * s, 0, h * k, 0, -d, 0, x + h * s + .05 - MID, y, z))])
        return x

    def records(self, x0, x1, z, y):
        r, x = self.rnd, x0
        pal = ["#f3f1ea", "#26466d", "#c8452f", "#e3b341", "#2f3033", "#4d8a86", "#e2ddd0", "#7a3b3b", "#9fb4c4"]
        while x < x1:
            w, c = r.choice((.16, .16, .22, .3)), r.choice(pal)
            self.books.append([self.col(c), int(c == "#2f3033"), *(round(v * I, 1) for v in (w, 0, 0, 0, 0, 12.3, 0, -12.2, 0, x - MID, y - r.uniform(0, .25), z))])
            x += w


def turned(o, R):
    import base64, struct
    n = len(base64.b64decode(o["p"])) // 2
    q = struct.unpack(f"<{n}H", base64.b64decode(o["p"]))
    out = []
    for i in range(0, n, 3):
        p = [o["lo"][a] + q[i + a] / 65535 * (o["hi"][a] - o["lo"][a]) for a in range(3)]
        out.append([sum(R[a * 3 + b] * p[b] for b in range(3)) for a in range(3)])
    lo, hi = [min(p[a] for p in out) for a in range(3)], [max(p[a] for p in out) for a in range(3)]
    flat = [round((p[a] - lo[a]) / ((hi[a] - lo[a]) or 1) * 65535) for p in out for a in range(3)]
    t = struct.unpack(f"<{len(base64.b64decode(o['i'])) // 2}H", base64.b64decode(o["i"]))
    det = R[0] * (R[4] * R[8] - R[5] * R[7]) - R[1] * (R[3] * R[8] - R[5] * R[6]) + R[2] * (R[3] * R[7] - R[4] * R[6])
    if det < 0:                                             # a mirror turns the triangles inside out
        t = [v for i in range(0, len(t), 3) for v in (t[i], t[i + 2], t[i + 1])]
    b = lambda L: base64.b64encode(struct.pack(f"<{len(L)}H", *L)).decode()
    return {**o, "lo": [round(v, 3) for v in lo], "hi": [round(v, 3) for v in hi], "p": b(flat), "i": b(list(t))}


def frame(h, P):
    """Posts, floor bars, desk frame and tops, as in designs/B-stands-on-its-own."""
    bar_y = lambda n: tslot(n).rotate((0, 0, 0), (1, 0, 0), 90)                 # from y = 0 toward the room
    bar_x = lambda n: tslot(n).rotate((0, 0, 0), (0, 1, 0), 90)
    def bar(way, n, x, y, z, col=ALU):
        return h.put(f"bar{way}{n}", {"z": tslot, "y": bar_y, "x": bar_x}[way](n) if f"bar{way}{n}" not in h.ref else None, x, y, z, col)
    for x, tall in POSTS:
        if x == POSTS[-1][0] and "marble-run" in P:             # the marble run needs a taller post at the end
            tall = 53.25
        i, at = bar("z", tall, x, -OFF - .5, FOOT)
        h.sys.append([None, None, [[i, *at]], "T-slot post", f"{tall:g} in long. The wall stands on six."])
        i, at = bar("y", 14.25, x, -OFF, FOOT - .5)
        h.sys.append([None, None, [[i, *at]], "Floor bar", "It keeps the wall standing on its own feet."])
        h.put("cap", box(1, .12, 1), x, -OFF - 14.31, FOOT - 1, DARK, "d")
        h.put("captop", box(1, 1, .12), x, -OFF - .5, FOOT + tall, DARK, "d")
        for y in (-OFF - 1.5, -OFF - 13.25):
            h.put("foot", cyl(.62, .3).union(cyl(.2, .78)), x, y, 0, DARK, "d")
        for s in (-1, 1):
            h.put(f"plate{s}", plate_l() if s > 0 else plate_l().mirror("YZ"), x + s * .5, -OFF, FOOT - 1, ALU)
        h.put("bumper", cyl(.5, .7).rotate((0, 0, 0), (1, 0, 0), 90), x, 0, FOOT + tall - 5, DARK, "d")
    # the desk
    high, front, back, deep, far, seam = 27.5, 1.7, 1.9, 25, 17.2 + 70.75, 26.925
    h.put("desktop", box(70.75, deep, .75), 17.2 + 70.75 / 2, -back - deep / 2, high, PLY, "t")
    h.put("jut", box(deep, 48, .75), far - deep / 2, -seam - .025 - 24, high, PLY, "t")
    for x in (22, 54, 86):
        bar("y", seam - .5 - front, x, -front, high - .5)
        h.put("under", bracket(), x, -front, high - 1, ALU)
    bar("x", 65, 21.5, -seam, high - .5)
    bar("y", 39, 65, -seam - .5, high - .5)
    bar("y", 39, 86, -seam - .5, high - .5)
    bar("x", 22, 64.5, -seam - 40, high - .5)
    for x, y in ((24, -seam), (84, -seam), (67, -seam - 40), (84, -seam - 40)):
        bar("z", 25.5, x, y, 1)
        h.put("legfoot", cyl(.7, .3).union(cyl(.2, 1.02)), x, y, 0, DARK, "d")
        h.put(f"legplate{int(x == 84)}", box(2, .125, 1, x=(-.5 if x == 84 else .5), z=-1).union(box(1, .125, 2, z=-2)), x, y + .56, high, ALU)
    # the TV on its crossbar
    bar("x", 75, 85.5, -front - .5, 53)
    for x in (86, 123, 160):
        h.put("over", bracket().rotate((0, 0, 0), (1, 0, 0), 180).rotate((0, 0, 0), (0, 0, 1), 180), x, -front, 53.5, ALU)
        h.put("under", None, x, -front, 52.5, ALU)
    h.thing("tv", props.tv(), 123, -4.6, 35.1)


def steel_shelf():
    """The bought 36 x 12 in shelf of the TV bays."""
    b = box(35.81, 12, 1.25, y=-6, z=-1.25).edges("|Z").fillet(.1 * I).faces("<Z").shell(-.036 * I)
    return b.cut(box(40, .1, .1))


def shelf_bought(h, bay, z, arms):
    x0, x1 = BAYS[bay]
    i, at = h.put("s1236", steel_shelf() if "s1236" not in h.ref else None, (x0 + x1) / 2, -FRONT - .15, z, "#a4abb1")
    h.sys.append([None, None, [[i, *at]], "Bought steel shelf, 36 x 12 in", "From the first design. It sits between two short bars."])
    for x in (x0, x1):
        if (x, z) not in arms:
            arms.add((x, z))
            h.put("bary12", tslot(12).rotate((0, 0, 0), (1, 0, 0), 90) if "bary12" not in h.ref else None, x, -FRONT, z - .5, ALU)
            h.put("under", None, x, -FRONT, z - 1, ALU)
            h.put("cap", None, x, -FRONT - 12.06, z - 1, DARK, "d")


def build(parts, shapes):
    h, P = Hero(shapes), {p["slug"]: p for p in parts}
    frame(h, P)
    lamps = dress(h, P)
    mm = lambda x: round((x - MID) * I, 1)
    return {"lamps": lamps, "bays": [[mm(a), mm(b), 1] for a, b in BAYS], "rail": 0, "floor": [-4300, 4300, -3950], "cols": h.cols, "shapes": h.shapes,
            "objs": h.objs, "sys": h.sys, "place": h.place, "books": h.books}


def dress(h, P):
    """What hangs where. A part that is not in the catalog is left off, so this works while parts are still being made."""
    mid = lambda b: sum(BAYS[b]) / 2
    arms, lamps, F = set(), [], 1.2                             # F: a plain shelf's top is this far above its own zero

    def hang(slug, bay, z, key=None, dx=0, y=NATIVE):
        return h.part(P, slug, key or str(BAYS[bay][1] - BAYS[bay][0]), mid(bay) + dx, y, z)

    def post(slug, n, z):
        """A part on one post. Its zero is the middle of the post's front face."""
        return h.part(P, slug, "one", POSTS[n][0], -FRONT, z)

    post("headphone-perch", 0, 41)
    # over the desk, left: a pot shelf, a lit shelf, a screen on a bar
    if hang("pot-shelf", 0, 71):
        for i, (c, leaf) in enumerate((("#b9543f", "#5f8f57"), ("#e9dfca", "#4f7f52"), ("#4d7a86", "#6f9c5a"))):
            h.thing("pot", props.trailing(c, leaf), mid(0) + (i - 1) * 9.6, NATIVE - 4.45, 71 + F, i * 40)
    if hang("lit-shelf", 0, 55):
        x = h.row(23, 36, 55 + F, -2.2, (7, 8.6))
        h.thing("clock", props.clock(), 42.4, -6, 55 + F)
        h.thing("robot", props.robot(), 49.6, -6, 55 + F)
        lamps.append([[(mid(0) - 13.7 - MID) * I, -233, 55 * I - 2], [(mid(0) + 13.7 - MID) * I, -233, 55 * I - 2]])
    if not hang("screen-bar", 0, 48):
        hang("thin-screen-bar", 0, 48)
    h.thing("monitor", props.monitor(), mid(0), -3.0, 36.6)
    # over the desk, right: books between bookends, a shelf, records on show, a rail with hooks
    secret = hang("secret-books", 1, 52)
    if secret:                                                  # it has its own books, and leaves the top of the bay free
        post("mini-hoop", 2, 70)
        post("test-tube-garden", 1, 65)
        post("zoetrope", 2, 45.6)
    elif hang("bookend-shelf", 1, 71):
        h.row(64.2, 75.6, 71 + F, -3, (5.4, 6.8), (4.4, 5.4), lean=False)
        h.thing("globe", props.globe(), 59, -6, 71 + F)
        h.thing("vase", props.vase(), 81, -6, 71 + F)
    if not secret and hang("two-way-shelf", 1, 58):
        h.row(55.2, 65, 58 + F, -2.2, (7, 9))
        for i, c in enumerate(("#e8501f", "#4d8a86", "#e3b341")):
            h.thing("spool", props.spool(c), 71 + i * 4.1, -6, 58 + F, 78)
    if not secret and hang("display-shelf", 1, 51):
        for i in range(2):
            L = props.tilt(props.cover((4, 1)[i]), -15)
            h.thing("display", L, mid(1) - 7 + i * 14, NATIVE - 4.35, 51 - 7.05)
    if hang("rail", 1, 37.5, y=STRIP):
        for slug, x in (("coat-hook", -12.4), ("key-shelf", -5.6), ("cup-ring", 1.8), ("long-hook", 6.4), ("big-hook", 10.6), ("small-hook", 13.4)):
            hang(slug, 1, 37.5, "one", x, STRIP)
        h.thing("headphones", [(s.rotate((0, 0, 0), (0, 0, 1), 90), c, k) for s, c, k in props.headphones()], mid(1) + 6.4, STRIP - 2.6, 37.5 - 7.6)
        h.thing("glass", [(cyl(1.25, 4.4, r2=1.5), "#9fb4c4", "t")], mid(1) + 1.8, STRIP - 2.3, 37.5 - 1.9)
    # by the TV: a drawer, a shelf with a rail, a deep shelf, and the bought shelves of the design below them
    for b in (2, 3, 4):
        shelf_bought(h, b, 8, arms)
    if hang("drawer-unit", 2, 22.8):
        h.thing("speaker", props.speaker(), 91, -6.4, 22.8 + F)
        h.thing("radio", props.radio(), 103, -6, 22.8 + F)
        h.thing("bowl", props.bowl(), 114, -6, 22.8 + F)
    else:
        shelf_bought(h, 2, 24, arms)
    mugs = post("mug-carousel", 4, 28.6)
    if hang("speaker-float", 3, 23.2):
        h.thing("speaker", props.speaker(), mid(3), -6.4, 23.2)
    elif hang("shelf-with-a-rail", 3, 22.8):
        h.row(124.4, 137, 22.8 + F, -2.2, (7, 9.4))
        h.thing("books", props.stack(), 145, -6, 22.8 + F)
        if not mugs:
            h.thing("speaker", props.speaker(), 155, -6.4, 22.8 + F)
    else:
        shelf_bought(h, 3, 24, arms)
    if hang("record-shelf", 4, 22.8):
        h.thing("player", props.player(), 173, -8.2, 22.8 + F)
        if not post("marble-run", 5, 28):
            h.thing("plant", props.plant(), 189, -7, 22.8 + F)
    else:
        shelf_bought(h, 4, 24, arms)
    h.thing("box", props.box_(), 94.5, -7.4, 8)
    h.thing("box", props.box_(13, 9, 7.6, "#e9dfca"), 110, -7.4, 8)
    h.records(124.6, 141, 8, -1.9)
    h.thing("crate", props.crate(), 150.5, -8.2, 8)
    h.records(162, 176, 8, -1.9)
    h.thing("blocks", props.blocks(), 184, -7, 8)
    # on the desk and round it
    h.thing("keyboard", props.keyboard(), 38, -15.5, 28.25)
    h.thing("mug", props.mug(), 49.5, -14, 28.25)
    h.thing("toolcan", props.pencils(), 25.6, -8, 28.25)
    h.thing("tasklamp", props.lamp(), 60, -8, 28.25)
    h.thing("laptop", props.laptop(), 74, -38, 28.25, -90)
    h.thing("books", props.stack(("#e3b341", "#f3f1ea")), 72.6, -10, 28.25, 8)
    h.thing("chair", props.chair(), 41, -33, 0, 14)
    h.thing("rug", props.rug(), 141, -56, 0)
    h.thing("floorplant", props.floor_plant(), 207.5, -14, 0)
    h.thing("poster", props.poster(22, 30), 178.5, -.5, 42)
    return lamps


def bare():
    """The plain bars, feet and floor that "Design your own" stands its walls on."""
    up = lambda n, c=ALU: meshes.pack(tslot(n).val(), tol=.25, ang=.42, col=c)
    foot = cyl(.62, .3).union(cyl(.2, .78))
    S = {f"aux:post-{n:g}": up(n) for n in (77.25, 53.25, 25.25)}
    S["aux:foot-bar"] = meshes.pack(tslot(14.25).rotate((0, 0, 0), (1, 0, 0), 90).val(), tol=.25, ang=.42, col=ALU)
    S["aux:foot"] = meshes.pack(foot.val(), tol=.25, ang=.42, col=DARK)
    S["aux:plate"] = meshes.pack(plate_l().val(), col=ALU)
    S["aux:floor"] = meshes.pack(box(600, 400, .5, y=-200, z=-.5).val(), col="#2a2826")
    return S


def fits(shapes, hooked):
    """The three small drawings of how parts reach the posts. `hooked` is Groma's own two-way shelf."""
    pack = lambda s: meshes.pack(s.val(), tol=.1, ang=.3)
    S = {"f:post": pack(tslot(15)), "f:bar": pack(tslot(23).rotate((0, 0, 0), (0, 1, 0), 90)), "f:groma": hooked,
         "f:bolt": pack(cyl(.25, .15).rotate((0, 0, 0), (0, 1, 0), 90)), "f:front": pack(cyl(.25, .15).rotate((0, 0, 0), (1, 0, 0), 90)),
         "f:under": pack(bracket().rotate((0, 0, 0), (0, 0, 1), 90)), "f:over": pack(bracket().mirror("XY").rotate((0, 0, 0), (0, 0, 1), 90))}
    at = lambda m, x, y, z, c=None: [m, round(x * I, 2), round(y * I, 2), round(z * I, 2), c]
    V = {}
    if "two-way-shelf:two-way-shelf-32-in" in shapes:
        V["bolt"] = {"items": [at("two-way-shelf:two-way-shelf-32-in", 0, 0, 0), at("f:post", -16, .25, -10, ALU)] + [at("f:bolt", -15.25, .25, z, "#8d9398") for z in (-.25, -4.25)],
                     "c": [-12.6 * I, -2 * I, -2.2 * I], "w": 11 * I, "h": 11 * I, "yaw": .72, "pitch": .2}
    p = "hook-strip:hook-strip-plate-16-in"
    if p in shapes:
        V["strip"] = {"items": [at(p, -16, 0, 0), at("hook-strip:hook-strip-spacer-16-in", -16, 0, 0), at("f:post", -16, .688, -7.5, ALU), at("f:groma", 0, 0, .5 + .258)]
                      + [at("f:front", -16, -.25, z, "#8d9398") for z in (-7, 7, -2, 2)], "c": [-13.4 * I, -2 * I, -.8 * I], "w": 13 * I, "h": 13 * I, "yaw": .72, "pitch": .24}
    if "rail:rail-front-24-in" in shapes:
        V["rail"] = {"items": [at("rail:rail-front-24-in", 0, 0, 0), at("rail:rail-spacer-24-in", 0, 0, 0), at("f:bar", -11.5, .688, 0, ALU), at("f:post", -12, .688, -8, ALU), at("f:post", 12, .688, -8, ALU),
                     at("f:under", -11.5, .688, -.5, ALU), at("f:over", -11.5, .688, .5, ALU)]
                     + [at(f"{s}:{s}", x, 0, 0, c) for s, x, c in (("coat-hook", -6.5, "#e8501f"), ("key-shelf", 1, "#e8501f")) if f"{s}:{s}" in shapes],
                     "c": [-4 * I, -1 * I, -.6 * I], "w": 21 * I, "h": 14 * I, "yaw": .55, "pitch": .42}
    return {"views": V, "shapes": S}
