# SPDX-License-Identifier: AGPL-3.0-or-later
"""How the pieces of one part go together on screen. The catalog says which files a part has, not where they sit.

assemble() gives [[shape, x, y, z, turn], ...] in millimetres. turn is a 3 x 3 matrix by rows, or null.
Most files are drawn where they belong, so they need nothing. The rest are listed in SPECIAL.
"""
import math, re

IN = 25.4
MIRROR_X = [-1, 0, 0, 0, 1, 0, 0, 0, 1]
SPECIAL = {}


def special(*slugs):
    def keep(f):
        for s in slugs:
            SPECIAL[s] = f
        return f
    return keep


def at(shape, x=0, y=0, z=0, turn=None):
    return [shape, round(x * IN, 2), round(y * IN, 2), round(z * IN, 2), turn]


TURN_L = [0, -1, 0, 1, 0, 0, 0, 0, 1]           # a quarter turn, seen from above
TURN_R = [0, 1, 0, -1, 0, 0, 0, 0, 1]
half = lambda key: (float(re.match(r"\d+", key)[0]) - 1.12) / 2     # half the outside width of a bolt-on part


@special("long-bar")
def long_bar(key, f, S):
    x = half(key) - .09
    return [at(f["long-bar-end-left"], -x), at(f["long-bar-end-right"], x), at(f[f"long-bar-rod-{key}-in"], 0, -3.25, 0)]


@special("short-bar")
def short_bar(key, f, S):
    n = {k.replace("-plain", ""): v for k, v in f.items()}
    return [at(n["short-bar-end-left"], -8), at(n["short-bar-end-right"], 8), at(n["short-bar-rod"])]


@special("desk")
def desk(key, f, S):
    x = half(key) - .125
    return [at(f["desk-end-left"], -x), at(f["desk-end-right"], x), at(next(v for k, v in f.items() if "top" in k))]


@special("long-arm")
def long_arm(key, f, S):
    return [at(f["long-arm"], -8), at(f["long-arm"], 8)]


@special("line-light")
def line_light(key, f, S):
    return [at(f["line-light"]), at(f["line-light"], 0, 0, 25)]


@special("ledge")
def ledge(key, f, S):
    return [at(f["ledge"], -4), at(f["ledge"], 4)]


@special("corner-shelf-outside")
def corner_outside(key, f, S):
    a, m = f["corner-shelf-outside-arm"], f["corner-shelf-outside-arm-mirrored"]
    return [at(next(v for k, v in f.items() if "arm" not in k)), at(a, -.1875, .1875, 0, TURN_R), at(m, -1.25), at(a, 0, 25.25), at(m, .1875, 24.1875, 0, TURN_L)]


def drawers(housing, S, width, n, pull):
    """A housing with its drawers in it, the lowest pulled out a little, as Groma shows it."""
    d = f"drawer:drawer-{width}-in"
    return [at(housing)] + ([at(d, 0, -8.577 - (pull if i == n - 1 else 0), -5.264 - 6 * (n - 1 - i)) for i in range(n)] if d in S else [])


@special("drawer-unit")
def drawer_unit(key, f, S):
    n = 3 if "three" in key else 2 if "two" in key else 1
    return drawers(next(iter(f.values())), S, re.match(r"\d+", key)[0], n, 4.7)


@special("under-desk-drawer")
def under_desk(key, f, S):
    return drawers(next(v for k, v in f.items() if "housing" in k), S, "24", 2 if "two" in key else 1, 4.7)


@special("rail")
def rail(key, f, S):
    return [at(v) for v in f.values()] + [at(f"aux:bar-x-{int(key) - 1}", -(int(key) - 1) / 2, .688, 0)]


@special("bay-bridge")
def bridge(key, f, S):
    p, s = (next(v for k, v in f.items() if w in k) for w in ("plate", "spacer"))
    return [at(p, -16), at(s, -16), at(p, 16, 0, 0, MIRROR_X), at(s, 16)] + [at("aux:bar-x-36", -18, .688, z) for z in (-7, 7)]


# ---------- files that say where they sit themselves: "at" for copies, "color", "moves" and "shown"
COLORS = {"steel": None, "al5052": "#d3d8db", "bar": "#c3c9cd", "rod": "#b9bfc4", "plywood": "#d9b98a", "acrylic": "#cfe3df", "glass": "#cfe3df", "print": "#e8501f", "bought": "#8d9398"}
three = lambda v: isinstance(v, (list, tuple)) and len(v) == 3 and all(isinstance(x, (int, float)) for x in v)


def color_of(f):
    c = f.get("color")
    if isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c):
        return c.lower()
    return COLORS.get(re.split(r"[-_]", f.get("material") or "steel")[0])


def move_of(m, d=(0, 0, 0)):
    """One move for the page, in millimetres: {s: slide} or {a: axis, o: a point on it, f, t: degrees}. d: how far this copy is from the first."""
    if isinstance(m, dict) and three(m.get("slide")):
        return {"s": [round(v * IN, 2) for v in m["slide"]]}
    if isinstance(m, dict) and "path" in m:                     # see linkages.py
        return {"k": [[a, round(y * IN, 1), round(z * IN, 1)] for a, y, z in m["path"]], "o": [0, *(round(v * IN, 2) for v in m["at"])]}
    if isinstance(m, dict) and three(m.get("axis")) and any(m["axis"]) and isinstance(m.get("to"), (int, float)):
        n = math.hypot(*m["axis"])
        o = m.get("about") if three(m.get("about")) else (0, 0, 0)
        if m.get("level"):                                      # goes round the axle but stays upright. d is where it hangs, from the axle
            return {"a": [round(v / n, 5) for v in m["axis"]], "d": [round(v * IN, 2) for v in d], "f": m.get("from") or 0, "t": m["to"]}
        if m.get("shared"):                                     # every copy turns on one axle, as on a wheel
            d = (0, 0, 0)
        return {"a": [round(v / n, 5) for v in m["axis"]], "o": [round((v + w) * IN, 2) for v, w in zip(o, d)], "f": m.get("from") or 0, "t": m["to"]}
    return None


def lay_out(files, shapes, left):
    """[[shape, x, y, z, color, moves], ...] for files of our own parts. files: (shape name, the file's entry in the catalog)."""
    out = []
    for name, f in files:
        if name not in shapes or f.get("shown") is False:
            continue
        at = f.get("at")
        copies = [c for c in at if three(c)] if isinstance(at, list) else []
        if at is not None and (not copies or len(copies) != len(at)):
            left.append(f"{f['path']}: 'at' not understood")
        if copies and len(copies) != f.get("qty", 1):
            left.append(f"{f['path']}: {len(copies)} places for {f.get('qty', 1)} copies")
        moves = f.get("moves")
        for c in copies or [(0, 0, 0)]:
            ms = [move_of(m, c) for m in (moves if isinstance(moves, list) else [moves] if moves else [])]
            for m, q in zip(moves if isinstance(moves, list) else [moves], ms):
                if q and m.get("during"):
                    q["w"] = m["during"]
            if any(m is None for m in ms):
                left.append(f"{f['path']}: 'moves' not understood")
            out.append([name, *(round(v * IN, 2) for v in c), color_of(f), [m for m in ms if m] or None])
    return out


def assemble(slug, key, files, shapes):
    files = [f for f in files if f[0] in shapes]
    if not files:
        return []
    if slug in SPECIAL:
        try:
            r = SPECIAL[slug](key, {f[2].rsplit("/", 1)[-1].rsplit(".", 1)[0]: f[0] for f in files}, shapes)
            if r:
                return r
        except (KeyError, StopIteration, IndexError) as e:
            print(f"assembly for {slug} {key} did not fit its files ({e!r}); drawn as they lie")
    return [at(f[0]) for f in files]
