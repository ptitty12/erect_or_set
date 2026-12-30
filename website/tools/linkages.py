"""Parts whose pieces do not simply turn or slide: a stay that slides on a pin, a strut that drops into a pocket, a lift on two arms.
Their true paths are worked out here with the numbers in groma-tslot/lib/build_new_kitchen.py and build_new_hideaway.py.
A path is a list of steps, evenly spaced in time: how far the piece has turned about the x axis at a point of its own, and how far that point has gone (y, z), in inches.
If the catalog's own hinge is not where these numbers say it is, the part gets no motion: none is better than wrong."""
import math

N = 28
C = lambda a: math.cos(math.radians(a))
S = lambda a: math.sin(math.radians(a))


def cocktail_drop():
    H, D, P = (-4.9, 1.0), (-9.4, 1.75), (-4.0, 7.3)
    way = lambda q: math.degrees(math.atan2(P[1] - q[1], P[0] - q[0]))
    door, stay = [], []
    for i in range(N + 1):
        a = -90 * i / N
        y, z = D[0] - H[0], D[1] - H[1]
        q = (H[0] + y * C(a) - z * S(a), H[1] + y * S(a) + z * C(a))
        door.append((a, 0, 0))
        stay.append((way(q) - way(D), q[0] - D[0], q[1] - D[1]))
    return ("door", H), {"door": (H, door), "stay-ears": (H, door), "stay": (D, stay)}


def murphy_table():
    H, B0, pocket = (-1.0, 0.0), (-6.0, 0.0), (-1.65, -5.0)
    L = math.dist(B0, pocket)
    B = lambda a: (H[0] - 5 * C(a), -5 * S(a))
    way = lambda q, p: math.degrees(math.atan2(p[1] - q[1], p[0] - q[0]))

    def leaf(p):                                                # how far the leaf hangs when the bar is at p. Lifted is less than 0
        lo, hi = -25.0, 10.0
        f = lambda a: math.dist(B(a), p) - L
        for _ in range(60):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if (f(lo) < 0) == (f(m) < 0) else (lo, m)
        return lo

    steps, track = [], [pocket, (-1.65, -4.5), (-1.32, -4.3), (-1.0, -3.95)]        # up out of the pocket, over, and into the long slot
    for a, b in zip(track, track[1:]):
        for i in range(3):
            p = tuple(u + (v - u) * i / 3 for u, v in zip(a, b))
            steps.append((leaf(p), p))
    a0 = leaf(track[-1])
    for i in range(N + 1):
        a = a0 + (90 - a0) * i / N
        q = B(a)
        steps.append((a, (-1.0, q[1] - math.sqrt(L * L - (q[0] + 1.0) ** 2))))
    top = [(a, 0, 0) for a, _ in steps]
    return ("leaf", H), {"leaf": (H, top), "bracket": (H, top), "strut": (B0, [(way(B(a), p) - way(B0, pocket), B(a)[0] - B0[0], B(a)[1] - B0[1]) for a, p in steps]),
                         "release-bar": (pocket, [(0, p[0] - pocket[0], p[1] - pocket[1]) for _, p in steps])}


def typewriter_lift():                                          # here f is forward from the wall, so y = -f
    L, HI, LO, A1 = 7.0, 80, -30, (2.2, 0.0)
    A2, G = (A1[0] + 3.2 * C(115), 3.2 * S(115)), (A1[0], -6.5)

    def strut(th):
        p = (A1[0] + 2.0 * C(th), A1[1] + 2.0 * S(th))
        return math.dist(p, G), math.degrees(math.atan2(p[1] - G[1], p[0] - G[0]))
    tray, arm, body, rod = [], [], [], []
    s0, g0 = strut(HI)
    for i in range(N + 1):
        th = HI + (LO - HI) * i / N
        s, g = strut(th)
        tray.append((0, -L * (C(th) - C(HI)), L * (S(th) - S(HI))))
        arm.append((HI - th, 0, 0))
        body.append((g0 - g, 0, 0))
        rod.append((g0 - g, -C(g) * (s - s0), S(g) * (s - s0)))
    y = lambda p: (-p[0], p[1])
    return ("lower-arm", y(A1)), {"lower-arm": (y(A1), arm), "upper-arm": (y(A2), arm), "pull-pin": (y(A2), arm), "gas-strut-body": (y(G), body), "gas-strut-rod": (y(G), rod),
                                  "cheek": (y(A1), tray), "tray": (y(A1), tray), "key": (y(A1), tray), "spacer": (y(A1), tray)}


PARTS = {"cocktail-drop": cocktail_drop, "murphy-table": murphy_table, "typewriter-lift": typewriter_lift}


def in_turn(slug, files):
    """The spice wheel: the park pin comes out first, then the wheel turns. "during": which stretch of the travel a move takes."""
    if slug == "spice-ferris":
        for _, f in files:
            m = f.get("moves")
            if isinstance(m, dict):
                m["during"] = [0, .08] if "slide" in m else [.08, 1]


def paths(slug, files, left):
    """Replaces the "moves" of the files of these parts. files: (shape name, the file's entry)."""
    in_turn(slug, files)
    if slug not in PARTS:
        return
    (first, hinge), way = PARTS[slug]()
    named = lambda f, k: f["path"].split("/")[-1].startswith(f"{slug}-{k}-")
    lead = next((f.get("moves") for _, f in files if named(f, first)), None)
    good = isinstance(lead, dict) and isinstance(lead.get("about"), list) and all(abs(a - b) < .002 for a, b in zip(lead["about"][1:], hinge))
    moving = [f for _, f in files if f.get("moves")]
    if not good or any(not any(named(f, k) for k in way) for f in moving):
        left.append(f"{slug}: its hinge or its moving pieces are not those of tools/linkages.py, so it is shown without motion")
        way = {}
    for _, f in files:
        f.pop("moves", None)
        k = next((k for k in sorted(way, key=len, reverse=True) if named(f, k)), None)
        if k:
            o, steps = way[k]
            f["moves"] = {"path": [[round(a, 2), round(y, 3), round(z, 3)] for a, y, z in steps], "at": list(o)}
