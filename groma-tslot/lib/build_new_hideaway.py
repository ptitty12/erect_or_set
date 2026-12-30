# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Folding, sliding and lifting parts of our own: books that hide a box, a drop-leaf table, a sun and moon screen,
a dumbwaiter, a swing-down typewriter tray, a bear that holds a cup, and a periscope.
Usage: python -I build_new_hideaway.py [slug ...]        Each slug takes up to about 60 s.
Modelled in inches, saved in millimetres. Every piece is saved where it sits in the assembled part."""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tslot as t
import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
MM = 25.4
WALL = 1.7                                     # post front face to wall
SETBACK = 13.95                                # past this from the wall, a load is a tipping concern
LB = {'steel': .2836, 'al5052': .097, 'plywood': .022, 'acrylic': .043, 'rod-steel': .2836, 'print': .0459}
UNTESTED = 'Nobody has built or load tested this part. '
WASHERS = 'Put a 1/16 in washer on each post bolt, between part and post, to fill the 0.06 in gap. '


# ---- shapes, in inches
def bx(x0, x1, y0, y1, z0, z1): return cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
def cx(y, z, r, x0, x1): return cq.Workplane('YZ', origin=(x0, 0, 0)).center(y, z).circle(r).extrude(x1 - x0)
def cy(x, z, r, y0, y1): return cq.Workplane('XZ', origin=(0, y1, 0)).center(x, z).circle(r).extrude(y1 - y0)
def cz(x, y, r, z0, z1): return cq.Workplane('XY', origin=(0, 0, z0)).center(x, y).circle(r).extrude(z1 - z0)
def px(pts, x0, x1): return cq.Workplane('YZ', origin=(x0, 0, 0)).polyline(pts).close().extrude(x1 - x0)     # (y, z)
def py(pts, y0, y1): return cq.Workplane('XZ', origin=(0, y1, 0)).polyline(pts).close().extrude(y1 - y0)     # (x, z)
def pz(pts, z0, z1): return cq.Workplane('XY', origin=(0, 0, z0)).polyline(pts).close().extrude(z1 - z0)     # (x, y)
def mv(w, x=0, y=0, z=0): return w.translate((x, y, z))
def rx(w, a, y, z): return w.rotate((0, y, z), (1, y, z), a)
def ry(w, a, x, z): return w.rotate((x, 0, z), (x, 1, z), a)
def rz(w, a, x, y): return w.rotate((x, y, 0), (x, y, 1), a)
def flipx(w): return w.mirror('YZ')


def capsule(a, b, r, make):
    """Round-ended slot from a to b (2D), as a solid. make = px, py or pz with its two depths bound in."""
    d = math.hypot(b[0] - a[0], b[1] - a[1]); n = 10
    h = math.atan2(b[1] - a[1], b[0] - a[0])
    p = [(b[0] + r * math.cos(h - math.pi / 2 + math.pi * i / n), b[1] + r * math.sin(h - math.pi / 2 + math.pi * i / n)) for i in range(n + 1)]
    p += [(a[0] + r * math.cos(h + math.pi / 2 + math.pi * i / n), a[1] + r * math.sin(h + math.pi / 2 + math.pi * i / n)) for i in range(n + 1)]
    return make(p) if d > 1e-6 else make(p)


def fuse(*w):
    o = w[0]
    for k in w[1:]:
        o = o.union(k)
    return o


def cut(w, *k):
    for q in k:
        w = w.cut(q)
    return w


def near_fillet(w, axis, pts, r):
    """Fillet the edges along `axis` that pass through the given points in the other two axes."""
    i = 'XYZ'.index(axis); o = [k for k in range(3) if k != i]
    def hit(e):
        c = e.Center().toTuple()
        return any(abs(c[o[0]] - p[0]) < 2e-3 and abs(c[o[1]] - p[1]) < 2e-3 for p in pts)
    es = [e for e in w.edges('|' + axis).vals() if hit(e)]
    if not es:
        raise ValueError(f'no edges at {pts}')
    return w.newObject(es).fillet(r)


def bent(axis, pts, th, lo, hi, side=1):
    """A sheet folded along `axis`. pts = path of one face, in the other two axes. side = which side the metal is on."""
    n = len(pts); off = []
    seg = []
    for a, b in zip(pts, pts[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1]); seg.append(((b[0] - a[0]) / d, (b[1] - a[1]) / d))
    nm = [(-s[1] * side, s[0] * side) for s in seg]
    for i, p in enumerate(pts):
        if i in (0, n - 1):
            v = nm[0] if i == 0 else nm[-1]; off.append((p[0] + th * v[0], p[1] + th * v[1])); continue
        a, b = nm[i - 1], nm[i]; k = th / (1 + a[0] * b[0] + a[1] * b[1])
        off.append((p[0] + k * (a[0] + b[0]), p[1] + k * (a[1] + b[1])))
    w = {'X': px, 'Y': py, 'Z': pz}[axis](pts + off[::-1], lo, hi)
    for i in range(1, n - 1):
        turn = (seg[i - 1][0] * seg[i][1] - seg[i - 1][1] * seg[i][0]) * side
        inner, outer = (off[i], pts[i]) if turn > 0 else (pts[i], off[i])
        w = near_fillet(w, axis, [inner], th); w = near_fillet(w, axis, [outer], 2 * th)
    return w


def text(s, size, depth, x, y, z, rot=0):
    """Raised letters on a face that looks toward -y. (x, z) is the middle, y the face."""
    w = cq.Workplane('XZ', origin=(0, y + .01, 0)).text(s, size, depth + .01, font='Arial', kind='bold')
    return ry(w, rot, 0, 0).translate((x, 0, z))


def bnd(w):
    b = cq.Compound.makeCompound(w.solids().vals()).BoundingBox()
    return [b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax]


def vol(w): return sum(s.Volume() for s in w.solids().vals())
def r3(v): return round(float(v), 3)


# ---- pieces, checks and files
class P:
    def __init__(s, name, w, mat, color=None, at=None, blank=None, bends=0, tapped=0, csk=0, fill=None, moves=None, shown=True, length=None, group=None):
        s.__dict__.update(locals()); del s.__dict__['s']
        s.at = at or [[0, 0, 0]]
        s.move = group or name


def gap_ok(a, b):
    p, q = bnd(a), bnd(b)
    return any(p[2 * i + 1] <= q[2 * i] + 1e-6 or q[2 * i + 1] <= p[2 * i] + 1e-6 for i in range(3))


def ov(a, b): return 0. if gap_ok(a, b) else vol(a.intersect(b))


def posed(pieces, pose):
    out = []
    for p in pieces:
        f = pose.get(p.move)
        for i, d in enumerate(p.at):
            w = mv(p.w, *d); out.append((p.name + (f'#{i}' if len(p.at) > 1 else ''), f(w) if f else w, bool(f)))
    return out


def check(pieces, posts, poses, allow=()):
    """Every piece valid; nothing touches a post or another piece in any pose."""
    bad, worst = [], 0.
    for p in pieces:
        s = p.w.solids().vals()
        if len(s) != 1 or not s[0].isValid():
            bad.append(f'{p.name}: {len(s)} solids, valid {[k.isValid() for k in s]}')
    first = True
    for name, pose in poses.items():
        L = posed(pieces, pose)
        for i, (n, w, m) in enumerate(L):
            for k, q in enumerate(posts):
                if m or first:
                    v = ov(w, q)
                    if v > 1e-5: bad.append(f'{name}: {n} in post {k}: {v:.5f}')
                    worst = max(worst, v)
            for n2, w2, m2 in L[i + 1:]:
                if (m or m2 or first) and not any(n.startswith(a) and n2.startswith(b) or n2.startswith(a) and n.startswith(b) for a, b in allow):
                    v = ov(w, w2)
                    if v > 1e-5: bad.append(f'{name}: {n} x {n2}: {v:.5f}')
                    worst = max(worst, v)
        first = False
    fit = [p.name for p in pieces if p.mat.startswith('print') and max(b * MM for b in size3(p.w)) > 250]
    bad += [f'{n}: bigger than the print bed' for n in fit]
    return dict(valid=not any('solids' in b for b in bad), positions_tested=list(poses), worst_overlap_in3=round(worst, 6),
                prints_fit_bed=not fit, failed=bad, ok=not bad)


def size3(w): b = bnd(w); return [b[1] - b[0], b[3] - b[2], b[5] - b[4]]


def post(x, z0, z1, face): return cq.Workplane(obj=t.post(x, z0, z1, face).val().scale(1 / MM))


def bar_x(x0, x1, y, z):
    """A 1010 bar lying across, centred on (y, z)."""
    p = cq.Workplane(obj=t.post(0, 0, x1 - x0, -.5).val().scale(1 / MM))
    return p.rotate((0, 0, 0), (0, 1, 0), 90).translate((x0, y, z))


def span_check(plates, bay, zs):
    """Same bolt test as every other bolt-on part."""
    w = cq.Workplane(obj=cq.Compound.makeCompound([s.scale(MM) for p in plates for s in p.solids().vals()]))
    r = t.check_native(w, bay, zs, solids=sum(p.solids().size() for p in plates))
    return dict(width=r['width'], bolt_overlap_in3=r['bolt_overlap_in3'], frame_ok=bool(r['ok']))


def heads(bay, zs, th):
    """Post bolt heads with washers: things that moving pieces must miss."""
    i = bay / 2 - .56 - th
    return [flipx(cx(.25, z, .24, i - .17, i)) if k < 0 else cx(.25, z, .24, i - .17, i) for z in zs for k in (1, -1)]


def record(slug, key, p):
    """Write one STEP and return its catalog row."""
    f = f'{slug}-{p.name}' + (f'-{key}-in' if key != 'one' else '')
    path = ROOT / 'parts' / slug / (f + '.step'); path.parent.mkdir(parents=True, exist_ok=True)
    s = p.w.val().scale(MM); cq.exporters.export(cq.Workplane(obj=s), str(path), opt={'write_pcurves': False})
    if path.stat().st_size > 1.5e6: print('   BIG', f, path.stat().st_size)
    v = vol(p.w); fam = 'rod-steel' if p.mat.startswith('rod') else p.mat.split('-')[0]
    r = dict(path=f'parts/{slug}/{f}.step', qty=len(p.at), source='ours', material=p.mat)
    d = sorted(size3(p.w), reverse=True)
    if fam == 'print':
        r.update(grams=round(v * 16.387 * 1.27 * p.fill) or round(v * 16.387 * 1.27 * p.fill, 1), print_in=[round(k, 2) for k in (p.blank or size3(p.w))], weight_lb=round(v * .0459 * p.fill, 2))
    elif fam in ('steel', 'al5052', 'plywood', 'acrylic'):
        r.update(blank_in=[round(k, 1) for k in (p.blank or d[:2])], bends=p.bends, holes_tapped=p.tapped, countersinks=p.csk, weight_lb=round(v * LB[fam], 2))
    elif fam == 'rod-steel': r.update(length_in=round(d[0], 2), weight_lb=round(v * LB[fam], 2))
    elif fam == 'bar': r.update(length_in=p.length, weight_lb=round(p.length * .0425, 2))
    if len(p.at) > 1: r['at'] = [[r3(k) for k in a] for a in p.at]
    if p.color: r['color'] = p.color
    if p.moves: r['moves'] = p.moves
    if not p.shown: r['shown'] = False
    return r


def finish(slug, meta, sizes):
    """sizes: key -> dict(pieces, posts, poses, hardware, front_face, extra, allow). Checks, saves, writes the catalog file."""
    out = {}
    old = ROOT / 'parts' / slug
    if old.exists():
        for f in old.glob('*.step'): f.unlink()
    for key, s in sizes.items():
        c = check(s['pieces'], s['posts'], s['poses'], s.get('allow', ()))
        c.update(s.get('extra', {}))
        c['ok'] = bool(c['ok'] and all(v is not False for k, v in c.items()))
        L = [bnd(w) for _, w, _ in posed(s['pieces'], next(iter(s['poses'].values())))]
        lo = [min(b[2 * i] for b in L) for i in range(3)]; hi = [max(b[2 * i + 1] for b in L) for i in range(3)]
        far = min(bnd(w)[2] for q in s['poses'].values() for _, w, _ in posed(s['pieces'], q))
        wall = s['face'] + WALL; back = max(bnd(w)[3] for q in s['poses'].values() for _, w, _ in posed(s['pieces'], q))
        c['clear_of_wall_in'] = r3(wall - back); c['furthest_reach_from_wall_in'] = r3(wall - far)
        if back > wall: c['ok'] = False; c['failed'].append('hits the wall')
        out[key] = dict(files=[record(slug, key, p) for p in s['pieces']], size_in=[round(hi[i] - lo[i], 2) for i in range(3)],
                        front_from_wall_in=round(wall - lo[1], 2), hardware=s['hardware'], check=c)
        print(slug, key, json.dumps({k: v for k, v in c.items() if k != 'positions_tested'}))
    d = dict(slug=slug, name=meta.pop('name'), group='hideaway', tag=meta.pop('tag'), line=meta.pop('line'), groma=None, original=True, **meta, sizes=out)
    (ROOT / 'catalog' / (slug + '.json')).write_text(json.dumps(d, indent=1), encoding='utf-8')


def hw(id, qty, bought=None):
    return dict(id=id, qty=qty, **({'bought_as': bought} if bought else {}))


# ======================================================================================= murphy table
def murphy_table():
    H, B0 = (-1.0, 0.), (-6.0, 0.)
    yc, pocket, r = -1.0, (-1.65, -5.0), .135
    S = math.dist(B0, pocket); TOP = 1.4
    def solve(a, py_):
        """Pin height when the leaf has dropped a degrees and the pin sits at y = py_."""
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        B = (H[0] - 5 * c, -5 * s); return B, B[1] - math.sqrt(S * S - (B[0] - py_) ** 2)
    track = [pocket, (-1.65, -4.5), (-1.32, -4.3), (yc, -3.95)]
    def state(a, P=None):
        B, z = solve(a, yc); P = P or (yc, z)
        ang = math.degrees(math.atan2(P[1] - B[1], P[0] - B[0]) - math.atan2(pocket[1] - B0[1], pocket[0] - B0[0]))
        fs = lambda w: rx(w, ang, *B0).translate((0, B[0] - B0[0], B[1] - B0[1]))
        return {'leaf': lambda w: rx(w, a, *H), 'strut': fs, 'bar': lambda w: mv(w, 0, P[0] - pocket[0], P[1] - pocket[1])}
    def lifted(P):
        """Leaf angle that lets the pin be at P."""
        lo, hi = -25., 10.
        f = lambda a: math.dist(solve(a, yc)[0], P) - S
        for _ in range(50):
            m = (lo + hi) / 2
            if (f(lo) < 0) == (f(m) < 0): lo = m
            else: hi = m
        return lo
    sizes = {}
    for bay in (32, 37, 24):
        o = bay / 2 - .56; i = o - .125
        zs = (-10.5, -.1)
        plate = px([(-2.4, -12.3), (.65, -12.3), (.65, .55), (-2.4, .55)], i, o)
        plate = near_fillet(plate, 'X', [(-2.4, -12.3), (-2.4, .55), (.65, -12.3), (.65, .55)], .4)
        mk = lambda p: px(p, i - .1, o + .1)
        for a, b in zip(track, track[1:] ): plate = plate.cut(capsule(a, b, r, mk))
        plate = plate.cut(capsule((yc, -3.95), (yc, -11.95), r, mk)).cut(cx(*H, .13, i - .1, o + .1))
        for z in zs: plate = plate.cut(cx(.25, z, .14, i - .1, o + .1))
        for z in (-2.6, -4.2, -5.8, -7.4): plate = plate.cut(cx(.05, z, .42, i - .1, o + .1))
        v = o - .435                                       # inside face of the bracket's upright
        br = bent('Y', [(v + .0, -.38), (v, .525), (v - 1.2, .525)], .125, -6.5, -.55, side=-1)
        br = near_fillet(br, 'X', [(-6.5, -.38), (-.55, -.38)], .3)
        br = cut(br, cx(*H, .13, v - .1, v + .3), cx(*B0, .13, v - .1, v + .3), *[cz(v - .7, y, .09, 0, 1) for y in (-1.2, -3.5, -5.8)])
        L = bnd(br)
        hs = v + .155                                      # strut, a washer away from the bracket
        ln = capsule(B0, pocket, .36, lambda p: px(p, hs, hs + .125))
        ln = cut(ln, cx(*B0, .13, hs - .1, hs + .3), cx(*pocket, .13, hs - .1, hs + .3))
        mid = [((B0[0] * (1 - k) + pocket[0] * k), (B0[1] * (1 - k) + pocket[1] * k)) for k in (.25, .75)]
        ln = ln.cut(capsule(*mid, .15, lambda p: px(p, hs - .1, hs + .3)))
        hl = o - .24
        leaf = bx(-hl, hl, -12.4, -.4, .65, TOP).edges('|Z').fillet(.6).edges('>Z').chamfer(.06)
        eyes = []
        for x in (-4.6, 4.6):
            leaf = cut(leaf, cz(x, -4.3, 1.95, TOP - .22, 2), cz(x + .55, -4.75, .5, 0, 2))
        ex = 5.0; arc = lambda rr, off: [(rr * math.sin(math.radians(a)), -4.6 - rr * math.cos(math.radians(a))) for a in off]
        A = [-46 + 92 * k / 16 for k in range(17)]
        smile = pz(arc(6.95, A) + arc(5.85, A[::-1]), 0, 2).edges('|Z').fillet(.3)
        leaf = leaf.cut(smile)
        re = o + .16
        bar = cx(*pocket, .125, -re, re)
        al, wood = '#c9ced3', '#d9b27c'
        pcs = [P('side-plate-right', plate, 'al5052-0.125', al), P('side-plate-left', flipx(plate), 'al5052-0.125', al),
               P('leaf', leaf, 'plywood-0.75', wood, moves=dict(axis=[1, 0, 0], about=[0, *H], **{'from': 0, 'to': 90})),
               P('bracket-right', br, 'al5052-0.125', al, blank=[5.95, 1.9], bends=1, group='leaf', moves=dict(axis=[1, 0, 0], about=[0, *H], **{'from': 0, 'to': 90})),
               P('bracket-left', flipx(br), 'al5052-0.125', al, blank=[5.95, 1.9], bends=1, group='leaf', moves=dict(axis=[1, 0, 0], about=[0, *H], **{'from': 0, 'to': 90}))]
        # the strut turns and shifts; one turn about this point joins its two end positions exactly
        a0 = math.atan2(pocket[1] - B0[1], pocket[0] - B0[0]); a1 = -math.pi / 2; th = a1 - a0; B1 = (-1., -5.)
        # centre c with R(B0-c)+c = B1
        C, Sn = math.cos(th), math.sin(th); m = [[1 - C, Sn], [-Sn, 1 - C]]; v2 = (B1[0] - (C * B0[0] - Sn * B0[1]), B1[1] - (Sn * B0[0] + C * B0[1]))
        det = m[0][0] * m[1][1] - m[0][1] * m[1][0]
        c = ((v2[0] * m[1][1] - m[0][1] * v2[1]) / det, (m[0][0] * v2[1] - m[1][0] * v2[0]) / det)
        ms = dict(axis=[1, 0, 0], about=[0, r3(c[0]), r3(c[1])], **{'from': 0, 'to': r3(math.degrees(th))})
        pcs += [P('strut', ln, 'al5052-0.125', al, at=[[0, 0, 0], [-2 * hs - .125, 0, 0]], moves=ms),
                P('release-bar', bar, 'rod-steel-0.25', '#e2572b', group='bar', moves=dict(slide=[0, r3(yc - pocket[0]), r3(-5 - S - pocket[1])]))]
        lift = lifted((-1.32, -4.3)); lift2 = lifted((-1.65, -4.5))
        poses = {'open': {}, 'lifted, bar in the pocket top': state(lift2, (-1.65, -4.5)), 'lifted, bar crossing over': state(lift, (-1.32, -4.3))}
        for a in (15, 40, 65, 90): poses[f'{a} degrees down'] = state(a)
        # force along each strut for 10 lb on the front edge
        u = ((pocket[0] - B0[0]) / S, (pocket[1] - B0[1]) / S); arm = abs((B0[0] - H[0]) * u[1])
        sizes[str(bay)] = dict(pieces=pcs, posts=[post(s * bay / 2, -14, 3, -.25) for s in (1, -1)] + heads(bay, zs, .125), poses=poses, face=-.25,
            hardware=[hw('bolt-1/4-20x1/2+nut', 4), hw('washer-1/4-1/16-thick', 4), hw('shoulder-screw-1/4x1/2', 4, '1/4 in shoulder screw, 1/2 in shoulder, 10-24 thread, with nylon lock nut'),
                      hw('spacer-1/4x3/16', 2, 'nylon spacer, 1/4 in hole, 3/16 in long'), hw('washer-nylon-1/4', 6, 'nylon washer, 1/4 in hole, 1/32 in thick'),
                      hw('e-clip-1/4', 4, 'E-clip for a 1/4 in shaft'), hw('screw-wood-8x5/8', 6, 'No. 8 x 5/8 in pan head wood screw')],
            extra=dict(span_check([plate, flipx(plate)], bay, zs), lift_to_release_deg=round(-min(lift, lift2), 1),
                       pocket_depth_in=.5, strut_force_per_side_for_10_lb_at_the_front_edge=round(10 * 11.4 / arm / 2, 1)))
        c_ = sizes[str(bay)]['extra']; c_['release_lift_under_15_deg'] = c_['lift_to_release_deg'] < 15
    finish('murphy-table', dict(name='Murphy table', tag='Off duty, it smiles.',
        line='A side table that hangs flat between two posts and props itself up level when you lift it.',
        fit='bolt-on', also_fits=[], material='3/4 in plywood leaf, 1/8 in 5052 aluminum', process='CNC routed leaf, laser cut plates, 1 bend in each bracket',
        changes=['Hanging down, the two coaster recesses are eyes and the handle is a grin',
                 'Lift the leaf until the orange bar drops into its pocket: it holds itself. To fold, lift a little, push the bar back toward the wall, and lower'],
        warning='Do not lean or sit on the open leaf: its front edge is 13.9 in from the wall, so weight there pulls the frame forward. The struts and the hinge can pinch fingers. Hold the front edge all the way down; the leaf weighs several pounds.',
        notes=UNTESTED + WASHERS + 'The pocket is a plain drop-in lock, 1/2 in deep. Check that both ends of the bar have dropped in before you put anything down. '
              'Folded, it needs 12 in of clear post below the hinge. Holes under the coasters let you push them out, so it will not hold back a spill. Bolts go in the side slots.'), sizes)


# ======================================================================================= sliding screen
def involute_gear(n, m, thin=.1, tip=1.0, root=1.25, pa=20):
    """Points (mm) of a spur gear, a tooth centred on angle 0. thin = mm taken off each tooth for running clearance."""
    rp = n * m / 2; rb = rp * math.cos(math.radians(pa)); ra = rp + tip * m; rr = rp - root * m
    inv = lambda r: math.sqrt(max((r / rb) ** 2 - 1, 0)) - math.atan(math.sqrt(max((r / rb) ** 2 - 1, 0)))
    half = math.pi / 2 / n - thin / 2 / rp + inv(rp); lo = max(rb, rr)
    rs = [lo + (ra - lo) * k / 2 for k in range(3)]; pts = []
    for k in range(n):
        a0 = 2 * math.pi * k / n
        side = [(r, half - inv(r)) for r in rs]
        if rr < lo - 1e-6: side = [(rr, half - inv(lo))] + side
        for r, a in side: pts.append((r, a0 - a))
        for r, a in side[::-1]: pts.append((r, a0 + a))
    return [(r * math.cos(a), r * math.sin(a)) for r, a in pts]


def sliding_screen():
    M, N = 3.0, 78; pitch = math.pi * M / MM; rp = N * M / 2 / MM; T = math.pi * rp; Y = -10.; G = 14.
    rackz = .5 + .15; line = rackz + 1.25 * M / MM; axis = line + rp + .008
    blue, white = '#22304f', '#f4f4f0'
    # wheel: face looks at -y. Disc in x, z about (0, axis); a gap between teeth points straight down at the start
    y0, y1 = Y + .16, Y + .46
    pts = [(x / MM, z / MM) for x, z in involute_gear(N, M)]
    wheel = py(pts, y0, y1); wheel = ry(wheel, 90, 0, 0)
    wheel = wheel.cut(cy(0, 0, 4.0, y0 - .1, y0 + .14)).union(cy(0, 0, .55, y0, y1)).cut(cy(0, 0, .16, y0 - 1, y1 + 1))
    star = lambda n, a, b, ph=0: [((a if k % 2 == 0 else b) * math.cos(math.pi * k / n + ph), (a if k % 2 == 0 else b) * math.sin(math.pi * k / n + ph)) for k in range(2 * n)]
    for x, z, r in ((-2.6, -1.0, .26), (-1.7, -2.9, .2), (2.55, -1.3, .22), (1.9, -2.95, .28), (-3.2, -.35, .15), (3.35, -.45, .15)):
        wheel = wheel.union(mv(py(star(5, r, r * .42, math.pi / 2 + math.pi), y0 + .08, y0 + .16), x, 0, z))   # stars, moon half
    wheel = mv(wheel, 0, 0, axis)
    sun = py(star(14, 1.5, 1.08), y0 + .02, y0 + .14); sun = mv(sun, 0, 0, axis + 2.25)
    sun = sun.union(cy(0, axis + 2.25, .82, y0 - .02, y0 + .03)).union(cy(0, axis + 2.25, 1.02, y0 + .02, y0 + .14))
    for x, z in ((-.28, .2), (.28, .2)): sun = sun.cut(cy(x, axis + 2.25 + z, .1, y0 - .1, y0 + .06))
    moon = cy(0, axis - 2.25, 1.25, y0 + .0, y0 + .14).cut(cy(-.62, axis - 2.45, 1.02, y0 - .1, y0 + 1))
    moon = moon.cut(cy(.78, axis - 2.1, .16, y0 - .1, y0 + .06)).cut(cy(.6, axis - 2.95, .11, y0 - .1, y0 + .06))
    # rack: 22 teeth a piece, two pieces, bolted to the slot at the back of the lower bar
    nr = 22; L = nr * pitch; add, ded = M / MM, 1.25 * M / MM; tn = math.tan(math.radians(20)); hb = pitch / 4 - .002
    rk = [(-L / 2, rackz - .15), (-L / 2, rackz)]
    for k in range(nr):
        c = -L / 2 + (k + .5) * pitch
        rk += [(c - hb - ded * tn, rackz), (c - hb + add * tn, line + add), (c + hb - add * tn, line + add), (c + hb + ded * tn, rackz)]
    rk += [(L / 2, rackz), (L / 2, rackz - .15)]
    rack = py(rk, Y + .15, Y + .72).union(bx(-L / 2, L / 2, Y + .505, Y + .72, -.45, rackz))
    for x in (-3, 3): rack = rack.cut(cy(x, 0, .14, Y, Y + 1))
    # tooth centre under the wheel: phase the wheel so a gap meets it
    r_at = [[-L / 2, 0, 0], [L / 2, 0, 0]]
    sizes = {}
    for bay in (32, 37):
        o = bay / 2 - .56; i = o - .125
        W = 2 * i - T - .1; X0 = -T / 2
        top = G + .5
        wl = ry(wheel, 0, 0, axis)
        # panel: 0.22 acrylic running in the bar slots
        z0, z1 = .31, top + .12
        pan = bx(-W / 2, W / 2, Y - .11, Y + .11, z0, z1).edges('|Y').fillet(.12)
        h = [(3.6 * math.cos(math.pi * k / 40), axis + .62 + 3.35 * math.sin(math.pi * k / 40)) for k in range(41)]
        pan = pan.cut(py(h, Y - 1, Y + 1)).cut(cy(0, axis, .133, Y - 1, Y + 1))
        px_ = W / 2 - 1.1
        for s in (1, -1): pan = pan.cut(py([(s * px_ + q[0], 9.2 + q[1]) for q in [(.55 * math.cos(2 * math.pi * k / 32), 1.1 * math.sin(2 * math.pi * k / 32)) for k in range(32)]], Y - 1, Y + 1))
        lo = bar_x(-i, i, Y, 0); hi = bar_x(-i, i, Y, G + 1)
        zs = (.0, G + 1)
        pl = px([(-10.6, -.6), (.65, -.6), (.65, G + 1.6), (-10.6, G + 1.6)], i, o).edges('|X').fillet(.6)
        for z in zs: pl = pl.cut(cx(.25, z, .14, i - 1, o + 1)).cut(cx(Y, z, .14, i - 1, o + 1))
        yc, zc = -4.9, (G + 1) / 2
        sunp = pl.cut(px([(yc + a, zc + b) for a, b in star(14, 4.1, 3.15)], i - 1, o + 1))
        hole = cx(yc, zc, 4.0, i - 1, o + 1).cut(cx(yc + 1.75, zc + .5, 3.15, i - 2, o + 2))
        moonp = flipx(pl.cut(hole))
        run = bx(-i + .05, i - .05, Y - .12, Y + .12, .175, .3)
        # saved with the panel at the left, sun up
        mvs = dict(slide=[r3(T), 0, 0]); roll = dict(axis=[0, 1, 0], about=[r3(X0), 0, r3(axis)], **{'from': 0, 'to': 180}, slide=[r3(T), 0, 0])
        dg = 360 / N
        # rack tooth centres sit at (k+.5) pitch; a wheel gap must sit on x = X0 + d for the nearest one
        d = ((X0 / pitch - .5) % 1); d = (d - 1 if d > .5 else d) * pitch            # wheel is d right of a rack tooth
        turn = math.degrees(d / rp) + (dg / 2)
        wt = mv(ry(wl, turn, 0, axis), X0)
        pcs = [P('sun-side-plate', sunp, 'al5052-0.125', '#e8b23a'), P('moon-side-plate', moonp, 'al5052-0.125', '#8d9bb8'),
               P('bar', lo, 'bar-1010', '#c9ced3', at=[[0, 0, 0], [0, 0, G + 1]], length=round(2 * i, 2)),
               P('panel', mv(pan, X0), 'acrylic-0.22', white, moves=mvs),
               P('wheel', wt, 'print-petg', blue, fill=.5, moves=roll, blank=[size3(wt)[0], size3(wt)[2], .3]),
               P('sun', mv(sun, X0), 'print-petg', '#ffc531', fill=.6, moves=roll, blank=[3, 3, .16], group='wheel'),
               P('moon', mv(moon, X0), 'print-petg', '#f3efdc', fill=.6, moves=roll, blank=[2.5, 2.5, .14], group='wheel'),
               P('rack', rack, 'print-petg', '#e2572b', at=r_at, fill=.6, blank=[L, 1.4, .57]),
               P('runner', run, 'bought', '#ffffff')]
        def pose(k):
            X = X0 + T * k; a = 180 * k
            return {'panel': lambda w: mv(w, X - X0), 'wheel': lambda w: mv(ry(w, a, X0, axis), X - X0)}
        slip = all(ov(ry(wt, s * dg / 4, X0, axis), mv(rack, *r_at[0])) > 1e-4 for s in (1, -1))
        sizes[str(bay)] = dict(pieces=pcs, posts=[post(s * bay / 2, -2, G + 3, -.25) for s in (1, -1)] + heads(bay, zs, .125),
            poses={'left, sun up': {}, **{f'{int(k * 100)} percent across': pose(k) for k in (.013, .25, .5, .75)}, 'right, moon up': pose(1)}, face=-.25,
            hardware=[hw('bolt-1/4-20x1/2+nut', 8), hw('washer-1/4-1/16-thick', 4), hw('bolt-1/4-20x3/4', 4), hw('tap-bar-end-1/4-20', 4, '1/4-20 thread cut in the end hole of a 10 series bar'),
                      hw('shoulder-screw-1/4x5/8', 1, '1/4 in shoulder screw, 5/8 in shoulder, 10-24 thread, with lock nut'), hw('washer-nylon-1/4', 2, 'nylon washer, 1/4 in hole, 1/32 in thick'),
                      hw('uhmw-strip-1/4x1/8-per-ft', math.ceil(2 * i / 12), 'UHMW slippery plastic strip, 1/4 in wide, 1/8 in thick')],
            extra=dict(span_check([sunp, moonp], bay, zs), slide_in=r3(T), teeth_stop_the_wheel_slipping=bool(slip), wheel_turn_over_the_slide_deg=180.0, pitch_diameter_in=r3(2 * rp),
                       panel_width_in=r3(W), slot_gap_each_side_in=r3(.128 - .11), slot_grip_in={'bottom': r3(.5 - z0), 'top': r3(z1 - top)},
                       panel_lifts_out=bool(z1 + (.5 - z0) + .01 <= top + .33)))
    finish('sliding-screen', dict(name='Sun and moon screen', tag='Slide the mess into tomorrow.',
        line='A white panel that slides across the front of a bay to hide half of it. A wheel rolls along with it, so the sun sets and the moon rises.',
        fit='bolt-on', also_fits=[], material='Opal acrylic, 1010 bar, 1/8 in 5052 aluminum, printed PETG', process='laser cut and 3D printed, no bends',
        changes=['The wheel is a gear on a toothed track. One full slide is exactly half a turn', 'The panel runs in the slots of two bars and lifts out for cleaning'],
        warning='The panel edge and the end plates can pinch fingers: use the finger holes. The toothed track is open at the back.',
        notes=UNTESTED + WASHERS + 'It hides a space 14 in high and 9 in deep between two shelves, about half the bay at a time. The slots are measured from an approximate drawing of the bar, '
              'so try a scrap of 0.22 in acrylic in yours first. The bars bolt through the end plates into tapped ends. The runner strip lies in the bottom slot under the panel. '
              'Dab white paint on the raised stars. Glue the sun and moon to the wheel; when the wheel is fitted at the left end, turn it so the sun is at the top. Print fill: 50 to 60 percent.'), sizes)


# ======================================================================================= secret books
def book_block(vols, x0, colh=.08):
    """Hollow books, open at the back, printed standing up. vols = (width, height, set-back of the spine, title, bands)."""
    yb = -8.32; out = None; x = x0
    for w, h, inset, title, bands in vols:
        yf = -9.72 + inset
        o = bx(x, x + w - .025, yf, yb, .15, h); r = min(.34, w * .26)
        o = o.edges('|Z and <Y').fillet(r).edges('>Z').chamfer(.03)
        inn = bx(x + .11, x + w - .135, yf + .13, yb + 1, 0, h - .1)
        o = o.cut(inn.edges('|Z and <Y').fillet(max(r - .13, .1)))
        flat = w - .025 - 2 * r; cxm = x + (w - .025) / 2
        for z in bands: o = o.union(bx(cxm - flat / 2 - .04, cxm + flat / 2 + .04, yf - .035, yf + .08, z, z + .1))
        o = o.union(text(title, min(.72, flat * .82, 8.4 / len(title)), .035, cxm, yf, (bands[0] + bands[-1] + .1) / 2, rot=90).intersect(bx(x, x + w, yf - .1, yf + .2, 0, h)))
        # screw posts, full height so nothing hangs in the air
        out = o if out is None else out.union(bx(x - .03, x + .2, yf + .3, yb, .15, h - .05)).union(o)
        x += w
    return out, x


def secret_books():
    DECK = .5; W0 = -14.9
    A = [(2.25, 9.3, .10, 'HOLLOW VICTORY', (1.1, 1.35, 7.9, 8.15)), (1.75, 8.5, .28, 'DUST JACKETS', (1.0, 7.4)), (2.35, 9.0, .0, 'MOBY THICK', (1.4, 7.6))]
    B = [(2.45, 8.8, .06, 'WAR AND PIECES', (1.0, 1.25, 7.5, 7.75)), (1.8, 9.35, .30, 'NOT A BOX', (1.7, 7.7)), (2.45, 8.3, .12, 'NICE TRY', (1.5, 6.7))]
    HA = (-9.3, 1.05)                                                       # what the trigger book tips on
    a, xa = book_block(A, W0); tx0 = xa + .05; tx1 = tx0 + 1.5; b, xb = book_block(B, tx1 + .075)
    # trigger book: a shell with a tail that drops into a notch
    c = (tx0 + tx1) / 2; ht = 8.95
    g = bx(tx0, tx1, -9.66, -8.36, .2, ht).edges('|Z and <Y').fillet(.36).edges('>Z').chamfer(.03)
    g = g.cut(bx(tx0 + .1, tx1 - .1, -9.52, -7, 1.5, ht - .1).edges('|Z and <Y').fillet(.22))
    g = g.cut(px([(-8.0, 1.05), (-8.0, 0), (-8.75, 0), (-8.36, 1.05)], tx0 - 1, tx1 + 1))
    for z in (1.7, 1.95, 7.4, 7.65): g = g.union(bx(c - .43, c + .43, -9.695, -9.6, z, z + .1))
    g = g.union(text('OPEN SESAME', .6, .035, c, -9.66, 4.73, rot=90))
    tail = bx(c - .2, c + .2, -8.6, -6.98, 1.05, 1.42).union(px([(-7.27, 1.1), (-6.98, 1.1), (-6.98, .72), (-7.27, .72)], c - .2, c + .2))
    g = g.union(tail).cut(cx(*HA, .07, tx0 - 1, tx1 + 1))
    a = a.cut(cx(*HA, .07, tx0 - .3, tx0)); b = b.cut(cx(*HA, .07, tx1, tx1 + .4))
    pin = cx(*HA, .0625, tx0 - .11, tx1 + .13)
    yk = -7.34
    keep = bx(c - .95, c + .95, yk, -6.94, 0, .2).union(py([(c - .8, .1), (c - .8, .4), (c - .32, 1.02), (c + .32, 1.02), (c + .8, .4), (c + .8, .1)], yk, -6.94))
    keep = keep.cut(bx(c - .23, c + .23, yk - 1, -6, .7, 2))
    for s in (1, -1): keep = keep.cut(cz(c + s * .62, (yk - 6.94) / 2, .07, -1, 2))
    # carrier plate and slide blocks
    yp = -8.31; car = bx(W0 + .05, xb - .08, yp, yp + .09, .2, 8.15).edges('|Y').fillet(.2)
    car = car.cut(bx(c - .32, c + .32, yp - 1, yp + 1, .8, 2.0))
    seams = [W0 + A[0][0] + .085, W0 + A[0][0] + A[1][0] + .085, tx1 + .075 + B[0][0] + .085, tx1 + .075 + B[0][0] + B[1][0] + .085]
    for x in seams:
        for z in (2.6, 6.6):
            car = car.cut(cy(x, z, .07, yp - 1, yp + 1))
            pilot = cy(x, z, .05, yp - .6, yp + .1); a = a.cut(pilot); b = b.cut(pilot)
    for x in (-13.0, -10.4, -4.4, -2.0): car = car.cut(cy(x, 4.6, .75, yp - 1, yp + 1))
    yr, zr = -7.75, (.55, 7.6)
    bl = bx(-.6, .6, yp + .09, -7.42, zr[1] - .36, zr[1] + .36).edges('|X and >Y').fillet(.12)
    bl = bl.cut(capsule((yr, zr[1] - .02), (yr, zr[1] + .02), .137, lambda p: px(p, -1, 1)))
    xs = (W0 + 1.3, xb - 1.5)
    for x in xs:
        for z in zr:
            for k in (-.42, .42): car = car.cut(cy(x + k, z + .25, .065, yp - 1, yp + 1))
    for k in (-.42, .42): bl = bl.cut(cy(k, zr[1] + .25, .05, yp - 1, -7.5))
    sizes = {}
    for bay in (32, 37):
        o = bay / 2 - .56; i = o - .5
        sh = -(i - 14.94)                                                     # move the row and box to the left end
        zs = (.9, 8.6)
        side = px([(-9.95, -.5), (1.0, -.5), (1.0, 10.1), (-9.95, 10.1)], i, o)
        side = near_fillet(side, 'X', [(-9.95, 10.1)], 1.2)
        for z in zs: side = side.cut(cx(.25, z, .14, i - 1, o + 1))
        for z in zr: side = side.cut(cx(yr, z, .13, i - 1, o + 1))
        for y in (-9, -5, -1.2): side = side.cut(cx(y, -.25, .09, i - 1, o + 1))
        deck = bx(-i, i, -9.95, .5, -.5, 0)
        back = bx(-i, i, .5, 1.0, -.5, 9.6)
        dx = -1.15 + sh
        div = bx(dx, dx + .5, -6.9, .5, 0, 9.1)
        lid = bx(-i, dx + .5, -6.9, .5, 9.1, 9.6)
        rod = cx(yr, zr[0], .125, -o - .15, o + .15)
        S = lambda w: mv(w, sh)
        TT = i - .06 - (xb + sh)
        row = dict(slide=[r3(TT), 0, 0]); wood = '#d9b27c'
        pcs = [P('side', side, 'plywood-0.5', wood, at=[[0, 0, 0], [-i - o, 0, 0]]), P('deck', deck, 'plywood-0.5', wood), P('back', back, 'plywood-0.5', wood),
               P('divider', div, 'plywood-0.5', wood), P('lid', lid, 'plywood-0.5', wood),
               P('rod', rod, 'rod-steel-0.25', '#c9ced3', at=[[0, 0, 0], [0, 0, r3(zr[1] - zr[0])]]),
               P('carrier', S(car), 'al5052-0.09', '#c9ced3', moves=row, group='row'),
               P('books-left', S(a), 'print-petg', '#7c2f2b', fill=.95, moves=row, group='row'), P('books-right', S(b), 'print-petg', '#2f4f46', fill=.95, moves=row, group='row'),
               P('trigger-book', S(g), 'print-petg', '#d9a72e', fill=.8, group='trigger', moves=dict(axis=[1, 0, 0], about=[0, *HA], **{'from': 0, 'to': 12}, slide=[r3(TT), 0, 0])),
               P('latch', S(keep), 'print-petg', '#e2572b', fill=.8), P('slide-block', bl, 'print-petg', '#e2572b', fill=.8, at=[[r3(x + sh), 0, r3(z - zr[1])] for x in xs for z in zr], moves=row, group='row'),
               P('pivot-pin', S(pin), 'bought', '#c9ced3', group='row', moves=row)]
        # a turn of +12 about x moves the top toward -y
        def pose(k, ang, TT=TT): return {'row': lambda w: mv(w, TT * k), 'trigger': lambda w: mv(rx(w, ang, *HA), TT * k)}
        poses = {'shut and latched': {}, 'trigger book pulled': pose(0, 12), 'just moving': pose(.03, 12), 'half way': pose(.5, 0), 'trigger pulled half way': pose(.5, 12), 'open': pose(1, 0)}
        locked = sum(ov(mv(S(g), d), S(keep)) for d in (.1,)) > 1e-3 and ov(mv(S(g), -.1), S(keep)) > 1e-3
        sizes[str(bay)] = dict(pieces=pcs, posts=[post(s * bay / 2, -2, 12, -.25) for s in (1, -1)] + heads(bay, zs, .5), poses=poses, face=-.25,
            hardware=[hw('bolt-1/4-20x7/8+nut', 4), hw('washer-1/4-1/16-thick', 4), hw('push-cap-1/4', 4, 'push-on cap nut for a 1/4 in rod'), hw('screw-m3x8', 16, 'M3 x 8 mm self-tapping screw for plastic'),
                      hw('pin-1/8x1-3/4', 1, '1/8 in steel dowel pin, 1-3/4 in long'), hw('screw-wood-6x1-1/4', 22, 'No. 6 x 1-1/4 in wood screw')],
            extra=dict(span_check([side, mv(side, -i - o)], bay, zs), slide_in=r3(TT), hidden_space_in=[r3(dx + i), 7.4, 9.1],
                       box_opening_uncovered=bool(W0 + sh + TT > dx - .1), latch_holds_the_row_both_ways=bool(locked), row_covers_the_box=bool(xb + sh > dx + .4)))
        sizes[str(bay)]['extra']['uncovered_in'] = r3(W0 + sh + TT + i)
    finish('secret-books', dict(name='Secret books', tag='Pull Open Sesame. Tell no one.',
        line='A shelf where a row of false books slides aside to show a hidden box. One book is the handle: tip it toward you to let the row go.',
        fit='bolt-on', also_fits=[], material='1/2 in plywood, 0.09 in 5052 aluminum, printed PETG', process='cut plywood, laser cut plate, 3D printed books',
        changes=['The trigger book lifts a hidden latch when you tip it, and falls back by its own weight', 'The titles are part of the print, so you can recolour or rename them'],
        warning='The row can pinch fingers against the end panel as it shuts. It hides things from a glance. It is not a lock or a safe.',
        notes=UNTESTED + WASHERS + 'Real books go on the other side, up to 6-3/4 in deep, so the row can pass in front of them. The post bolts are inside the case, in front of the back panel: reach them with a short L key. '
              'The books print standing up without supports, 95 percent of a solid shell. The tail of the trigger book needs supports. Screws go into printed holes, so stop when they are snug.'), sizes)




def hull(pts):
    """Convex outline round a set of points."""
    p = sorted({(round(a, 5), round(b, 5)) for a, b in pts}); out = []
    for seq in (p, p[::-1]):
        h = []
        for q in seq:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 1e-9: h.pop()
            h.append(q)
        out += h[:-1]
    return out


def ring_pts(a, b, r, n=36): return [(a + r * math.cos(2 * math.pi * k / n), b + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
def deg(a): return math.cos(math.radians(a)), math.sin(math.radians(a))


# ======================================================================================= typewriter lift
def typewriter_lift():
    # f = forward from the back face line, so y = -f. Arms are L long and swing from 80 up to 30 down.
    L, HI, LO = 7.0, 80, -30; A1 = (2.2, 0.); d = deg(115); A2 = (A1[0] + 3.2 * d[0], 3.2 * d[1]); off = (A2[0] - A1[0], A2[1])
    ra, G = 2.0, (A1[0], -6.5); rq = 4.4; stops = [80, 58, 36, 14, -8, -30]
    end = lambda th: (A1[0] + L * deg(th)[0], L * deg(th)[1])
    B1 = end(HI); MID = B1[0] + 2.8                                         # middle of the tray when it is up
    yz = lambda pts: [(-f, z) for f, z in pts]
    def geom(th):
        p = (A1[0] + ra * deg(th)[0], ra * deg(th)[1]); s = math.dist(p, G); u = ((p[0] - G[0]) / s, (p[1] - G[1]) / s)
        return p, s, (p[0] - A1[0]) * u[1] - p[1] * u[0], math.degrees(math.atan2(u[1], u[0]))
    k = sum(L * deg(a)[0] * geom(a)[2] for a in range(LO, HI + 1, 5)) / sum(geom(a)[2] ** 2 for a in range(LO, HI + 1, 5))
    resid = max(abs(k * geom(a)[2] - L * deg(a)[0]) for a in range(LO, HI + 1, 5)) / L
    al, st = '#c9ced3', '#8f979e'; sizes = {}
    for bay in (32, 24):
        o = bay / 2 - .56; i = o - .125; ao = o - .155; ai = ao - .12; ch = o - 1.03
        zs = (-6.0, 6.6)
        frame = px(hull(yz(ring_pts(-.25, -6.3, .4) + ring_pts(-.25, 6.9, .4) + ring_pts(*G, .5) + ring_pts(*A1, .55) +
                 [q for a in range(-34, 85, 6) for q in ring_pts(A2[0] + rq * deg(a)[0], A2[1] + rq * deg(a)[1], .35, 12)])), i, o)
        for z in zs: frame = frame.cut(cx(.25, z, .14, i - 1, o + 1))
        for f, z in (A1, A2, G): frame = frame.cut(cx(-f, z, .13, i - 1, o + 1))
        for a in stops: frame = frame.cut(cx(-(A2[0] + rq * deg(a)[0]), A2[1] + rq * deg(a)[1], .13, i - 1, o + 1))
        frame = frame.cut(px(yz(hull(ring_pts(1.05, -4.2, .5) + ring_pts(1.05, -1.6, .5))), i - 1, o + 1))
        frame = frame.cut(px(yz(hull([q for a in (15, 40, 65) for q in ring_pts(A2[0] + 2.4 * deg(a)[0], A2[1] + 2.4 * deg(a)[1], .55)])), i - 1, o + 1))
        def arm(A, extra):
            e = (A[0] + L * deg(HI)[0], A[1] + L * deg(HI)[1])
            w = px(yz(hull(ring_pts(*A, .6) + ring_pts(*e, .6))), ai, ao)
            for r in [0, L] + extra: w = w.cut(cx(-(A[0] + r * deg(HI)[0]), A[1] + r * deg(HI)[1], .13, ai - 1, ao + 1))
            return w
        low, up = arm(A1, [ra]), arm(A2, [rq])
        B2 = (B1[0] + off[0], B1[1] + off[1]); zd = B1[1] - .95                # top of the tray deck
        c = hull(yz(ring_pts(*B1, .5) + ring_pts(*B2, .5) + [(B1[0] - .5, zd + .3), (B1[0] + 4.2, zd + .3), (B1[0] + 4.2, zd + .8)]))
        cheek = px(c, ch - .125, ch)
        cheek = cheek.union(bent('Y', [(ch, zd + .6), (ch, zd), (ch - 1.1, zd)], .125, -(B1[0] + 4.2), -(B1[0] - .5), side=-1))
        for f, z in (B1, B2): cheek = cheek.cut(cx(-f, z, .13, ch - 1, ch + 1))
        cheek = cheek.cut(px(yz(hull(ring_pts(B1[0] + .95, B1[1] + .35, .28) + ring_pts(B1[0] + .15, B1[1] + 1.55, .28) + ring_pts(B1[0] + 1.9, B1[1] + .0, .22))), ch - 1, ch + 1))
        hx = ch - .72; hf = [B1[0] + .1, B1[0] + 1.9, B1[0] + 3.7]
        for f in hf: cheek = cheek.cut(cz(hx, -f, .1, zd - 1, zd + .3))
        TW = ch - .26; f0, f1 = MID - 6.5, MID + 6.5
        # deck sits on the cheek flanges, lips up at front and back so nothing rolls off
        tray = bent('X', [(-f0, zd + .85), (-f0, zd + .127), (-f1, zd + .127), (-f1, zd + .85)], .125, -TW + .0, TW, side=-1)
        tray = tray.edges('|Y').edges('>Z').fillet(.3)
        zt = bnd(tray)
        for f in hf:
            for s in (1, -1): tray = tray.cut(cz(s * hx, -f, .1, zd - 1, zd + .5))
        outer = min(8.7, TW - 1.7)
        for f in (MID - 5.3, MID + 2.3, MID + 3.3, MID + 4.3, MID + 5.3):
            for s in (1, -1): tray = tray.cut(capsule((s * 4.6, -f), (s * outer, -f), .1, lambda p: pz(p, zd - 1, zd + .6)))
        tray = tray.cut(capsule((-1.7, -(f1 - 1.1)), (1.7, -(f1 - 1.1)), .5, lambda p: pz(p, zd - 1, zd + .6)))
        for s in (1, -1): tray = tray.cut(cz(s * (TW - 1.0), -(f1 - .7), .14, zd - 1, zd + .6))
        for n in range(-3, 4): tray = tray.cut(capsule((n * 1.05, -(MID - 2.6)), (n * 1.05, -(MID + 1.0)), .16, lambda p: pz(p, zd - 1, zd + .6)))
        zt0 = zd + .127 + .0
        dk = [b for b in (bnd(tray.intersect(bx(2.4, 3.4, -MID - 1, -MID + 1, -50, 50))),)][0]; ztop = dk[5]
        # key caps that turn on an off-centre screw
        def key(ch_, x, f, turn):
            w = cz(0, 0, .78, 0, .34).union(cz(0, 0, .78, .34, .52).faces('>Z').edges().chamfer(.1)).cut(cz(0, 0, .6, .44, .6))
            w = w.union(cq.Workplane('XY', origin=(0, 0, .4)).text(ch_, .66, .12, font='Arial', kind='bold').translate((0, -.17, 0)))
            w = w.cut(cz(0, .5, .1, -1, .9)).cut(cz(0, .5, .19, .28, 1))
            return rz(w, turn, 0, .5).translate((x, -f - .5, ztop))
        keys = [key('T', -6.4, MID - 5.3, 0), key('Y', 6.4, MID - 5.3, 0), key('P', -6.4, MID + 4.3, 0), key('E', 6.4, MID + 4.3, 0)]
        # stand-ins: gas strut (open), spacers, pull pin
        xs = (o - .66)
        def strut(th):
            p, s, _, a = geom(th); ux, uz = deg(a)
            body = cq.Workplane(obj=cq.Solid.makeCylinder(.3, 4.2, cq.Vector(xs, -(G[0] + .5 * ux), G[1] + .5 * uz), cq.Vector(0, -ux, uz)))
            eye = lambda q: cx(-q[0], q[1], .25, xs - .2, xs + .2).cut(cx(-q[0], q[1], .13, xs - 1, xs + 1))
            body = body.union(cq.Workplane(obj=cq.Solid.makeCylinder(.12, .4, cq.Vector(xs, -(G[0] + .2 * ux), G[1] + .2 * uz), cq.Vector(0, -ux, uz)))).union(eye(G))
            rod = cq.Workplane(obj=cq.Solid.makeCylinder(.11, s - 4.75, cq.Vector(xs, -(G[0] + 4.72 * ux), G[1] + 4.72 * uz), cq.Vector(0, -ux, uz))).union(eye(p))
            return body, rod
        body, rod = strut(HI)
        r80 = geom(HI)
        qy = (A2[0] + rq * deg(HI)[0], A2[1] + rq * deg(HI)[1])
        pinp = cx(-qy[0], qy[1], .12, ai, o + .05).union(cx(-qy[0], qy[1], .28, ai - .75, ai)).union(cx(-qy[0], qy[1], .36, ai - 1.25, ai - .75))
        sp = lambda q, x0, x1: cx(-q[0], q[1], .25, x0, x1).cut(cx(-q[0], q[1], .13, x0 - 1, x1 + 1))
        spB = [sp(B1, ch, ai), sp(B2, ch, ai)]
        e0, e1 = end(HI), end(LO)
        def pose(th):
            e = end(th); a = th - HI                                       # forward is -y, so a turn of -a about x
            p, s, _, g = geom(th)
            u0 = geom(HI)
            def rodf(w):
                w = rx(w, -(g - u0[3]), -G[0], G[1]); q = deg(g); sh = s - u0[1]
                return mv(w, 0, -q[0] * sh, q[1] * sh)
            return {'tray': lambda w: mv(w, 0, -(e[0] - e0[0]), e[1] - e0[1]), 'low': lambda w: rx(w, -a, -A1[0], A1[1]),
                    'up': lambda w: rx(w, -a, -A2[0], A2[1]), 'body': lambda w: rx(w, -(g - u0[3]), -G[0], G[1]), 'rod': rodf}
        T = dict(slide=[0, r3(-(e1[0] - e0[0])), r3(e1[1] - e0[1])])
        turn = lambda A: dict(axis=[1, 0, 0], about=[0, r3(-A[0]), r3(A[1])], **{'from': 0, 'to': HI - LO})
        gl = geom(LO); tb = dict(axis=[1, 0, 0], about=[0, -G[0], G[1]], **{'from': 0, 'to': r3(r80[3] - gl[3])})
        mir = lambda x0, x1: [[0, 0, 0], [-(x0 + x1), 0, 0]]
        nk = ['key-t', 'key-y', 'key-p', 'key-e']
        pcs = [P('frame-plate', frame, 'al5052-0.125', al, at=mir(i, o)),
               P('lower-arm', low, 'steel-0.12', st, at=mir(ai, ao), group='low', moves=turn(A1)), P('upper-arm', up, 'steel-0.12', st, at=mir(ai, ao), group='up', moves=turn(A2)),
               P('cheek-right', cheek, 'al5052-0.125', al, bends=1, blank=[5.3, 5.4], group='tray', moves=T), P('cheek-left', flipx(cheek), 'al5052-0.125', al, bends=1, blank=[5.3, 5.4], group='tray', moves=T),
               P('tray', tray, 'al5052-0.125', '#3b4a45', bends=2, blank=[2 * TW, 14.1], group='tray', moves=T)]
        pcs += [P(n, w, 'print-petg', '#f3efe2', fill=.4, group='tray', moves=T, blank=[1.56, 1.56, .52]) for n, w in zip(nk, keys)]
        pcs += [P('gas-strut-body', body, 'bought', '#2b2b2b', at=mir(xs, xs), group='body', moves=tb), P('gas-strut-rod', rod, 'bought', '#dddddd', at=mir(xs, xs), group='rod'),
                P('spacer', spB[0], 'bought', '#eeeeee', at=[[a_[0], y, z] for a_ in mir(ch, ai) for y, z in ((0, 0), (-off[0], off[1]))], group='tray', moves=T),
                P('pull-pin', pinp, 'bought', '#e2572b', at=[[0, 0, 0]], group='up', moves=turn(A2)), P('pull-pin-left', flipx(pinp), 'bought', '#e2572b', group='up', moves=turn(A2))]
        mids = {th: r3(MID - e0[0] + end(th)[0] - .25 + WALL) for th in stops}
        far = max(MID - e0[0] + end(a)[0] - .25 + WALL for a in range(LO, HI + 1))
        lens = [geom(a)[1] for a in range(LO, HI + 1)]
        sizes[str(bay)] = dict(pieces=pcs, posts=[post(s * bay / 2, -9, 11, -.25) for s in (1, -1)] + heads(bay, zs, .125),
            poses={'up': {}, **{f'{th} degrees': pose(th) for th in stops[1:-1]}, 'down': pose(LO)}, face=-.25, allow=[('pull-pin', 'upper-arm'), ('gas-strut', 'gas-strut')],
            hardware=[hw('bolt-1/4-20x1/2+nut', 4), hw('washer-1/4-1/16-thick', 4),
                hw('gas-strut-8.5in', 2, 'gas strut, 8.5 in eye to eye when open, 5.75 in or less closed, 1/4 in eyes. Choose the force from the notes'),
                hw('indexing-plunger-1/4', 2, 'pull-pin indexing plunger, 1/4 in pin, weld-free plate mount'), hw('shoulder-screw-1/4x1/4', 4, '1/4 in shoulder screw, 1/4 in shoulder, with nylon lock nut'),
                hw('shoulder-screw-1/4x1', 4, '1/4 in shoulder screw, 1 in shoulder, with nylon lock nut'), hw('spacer-1/4x3/4', 4, 'steel or nylon spacer, 1/4 in hole, 3/4 in long'),
                hw('bolt-1/4-20x1-1/4', 4), hw('screw-10-24x1/2+nut', 10, '10-24 x 1/2 in button head screw with lock nut'), hw('leveling-foot-1/4-20', 2, 'rubber leveling foot with 1/4-20 stud'),
                hw('mat-non-slip', 1, 'non-slip shelf liner, 12 x 12 in')],
            extra=dict(span_check([frame, mv(frame, -(i + o))], bay, zs), tray_drops_in=r3(e0[1] - e1[1]), tray_comes_forward_in=r3(e1[0] - e0[0]),
                stops_height_below_the_top_in=[r3(e0[1] - end(a)[1]) for a in stops], middle_of_tray_from_wall_at_each_stop_in=list(mids.values()),
                middle_of_tray_furthest_from_wall_in=r3(far), middle_inside_13_95=bool(far < SETBACK), arms_gap_at_the_ends_in=r3(3.2 * math.cos(math.radians(55)) - 1.2),
                strut_force_each_per_lb_on_the_arms=r3(k / 2), left_over_push_at_tray_per_lb=r3(resid), strut_length_in=[r3(min(lens)), r3(max(lens))],
                typewriter_foot_space_in=dict(wide=[r3(2 * (4.6 - .5 - .78)), r3(2 * (outer + .5 - .78))], deep=[r3(7.6 - 1.56 - 1), r3(10.6 - 1.56 + 1)])))
    finish('typewriter-lift', dict(name='Typewriter lift', tag='Ding. Down it comes.',
        line='A tray that stores a typewriter up high, then swings down and forward to typing height. It stays level all the way.',
        fit='bolt-on', also_fits=[], material='1/8 in 5052 aluminum, 0.12 in steel arms, printed PETG', process='laser cut, 2 bends in the tray, 1 in each cheek, 3D printed keys',
        changes=['Two pairs of matched arms keep the tray level', 'Gas struts carry most of the weight, and a pull pin on each side drops into one of six stops',
                 'The corner stops are giant T, Y, P and E keys. Each turns on an off-centre screw to hug the machine'],
        warning='Tipping: part way down, the front edge is 20 in from the wall, and 19 in when lowered. The middle of the load stays inside the front feet with little to spare, so do not lean on it, and use the wall tethers. Rest the two front feet on a desk or table before typing. '
                'The arms can pinch or crush fingers: hold the front of the tray with both hands and get a second person to work the pins. Never pull the pins with the tray empty: the struts will throw it up.',
        notes=UNTESTED + WASHERS + f'Weigh the typewriter first. Each strut should push about {k / 2:.2f} times the weight of typewriter plus tray (about 6 lb): near 40 lb each for a 15 lb portable, 70 lb each for a 30 lb desk machine. '
              'With both pins in, the pins hold it and the struts only help. The stops fit machines whose feet stand about 7 to 16 in apart side to side (24 in bay: 7 to 16 in) and 5.5 to 9.8 in front to back; measure yours. '
              'Leave the whole swing clear: from 9 in below the hinge to the top of the typewriter in its high place.'), sizes)


# ======================================================================================= dumbwaiter
def dumbwaiter():
    """One end post, x = 0, front face y = 0. The car rides up the outer side; the winch and pulley sit on the front slot."""
    teal, cream, red, brass = '#2f6f6d', '#f3e9d2', '#c8452f', '#d3a03a'
    cy0, rc = -2.39, .80; xc = .125                                          # drum middle, cord radius, cord line
    # the dial stops short of the shaft, so the pin meets each slot a little early: fine for a hand crank
    a, n, Rw, lock = 2.8, 12, 2.39, .60; h15 = math.pi / n
    r = math.hypot(Rw * math.sin(h15), a - Rw * math.cos(h15)); enter = math.degrees(math.atan2(Rw * math.sin(h15), a - Rw * math.cos(h15)))
    pv = (cy0 - 1.7, 1.38); dz = -a
    # ---- winch frame, one print, back plate on the bed
    A = hull([(0, -2.8), (0, 2.8), (-.25, 2.8), (-.25, -2.8)] + ring_pts(cy0, 0, .7) + ring_pts(*pv, .4))
    Bp = hull([(0, -2.8), (0, 2.8), (-.25, 2.8), (-.25, -2.8)] + ring_pts(cy0, 0, .8) + ring_pts(*pv, .4) + ring_pts(cy0, dz, .5) + [(cy0, dz - Rw - .32), (cy0 + .9, dz - Rw + .3)])
    fr = bx(-.5, 1.2, -.25, 0, -2.8, 2.8).union(px(A, -.5, -.25)).union(px(Bp, .95, 1.2))
    fr = cut(fr, cx(cy0, 0, .13, -1, 0), cx(cy0, 0, .468, .5, 2), cx(cy0, dz, .13, .5, 2), cx(*pv, .08, -1, 2))
    fr = cut(fr, px(hull(ring_pts(-1.0, 0, .45) + ring_pts(-1.0, 1.0, .3) + ring_pts(-1.0, -1.0, .3)), -1, 0))
    for z in (-2.35, 2.35): fr = fr.cut(cy(0, z, .14, -1, 1))
    # ---- drum, ratchet, journal, square drive
    NT, Ro, Ri = 16, 1.3, 1.08
    # going round from +y to -y at the top: high tip, drop, then rise to the next tip
    tooth = []
    for k in range(NT):
        t0 = 90 + 360 * k / NT; s = 360 / NT
        tooth += [(Ro * deg(t0)[0], Ro * deg(t0)[1]), (Ri * deg(t0 + .5)[0], Ri * deg(t0 + .5)[1]), ((Ri + .02) * deg(t0 + s * .35)[0], (Ri + .02) * deg(t0 + s * .35)[1])]
    q = .20
    drum = fuse(cx(0, 0, 1.1, -.22, -.14), cx(0, 0, rc - .04, -.15, .5), px(tooth, .48, .86), cx(0, 0, .455, .85, 1.23), bx(1.22, 1.88, -q, q, -q, q))
    drum = drum.cut(cx(0, 0, .13, -1, 3)).cut(bx(-.02, .06, .55, .9, -.05, .05).translate((.0, 0, 0)))
    drum = mv(drum, 0, cy0, 0)
    # ---- paw: the pawl. Tip sits in front of a tooth; the thumb end sticks out at the front
    tip = cy0 - .012; top = Ri + .035
    paw = px(hull([(tip, top), (tip, 1.6), (tip - .26, top + .13), (tip - .3, 1.6)]), .5, .84).union(px([(tip - .02, 1.62), (tip - .02, 1.36), (pv[0], 1.36 - .16), (pv[0], 1.62)], .5, .84))
    paw = paw.union(px(hull(ring_pts(*pv, .3) + ring_pts(pv[0] - 1.1, pv[1] + .28, .2)), .5, .84)).union(px(hull(ring_pts(pv[0] - 1.1, pv[1] + .28, .2) + ring_pts(pv[0] - 1.35, pv[1] + .3, .2)), .2, 1.14))
    for k in range(4): paw = paw.union(cz(.2 + .12 + .234 * k, pv[0] - 1.42, .12, pv[1] + .12, pv[1] + .56))
    paw = paw.cut(cx(*pv, .085, 0, 2))
    # ---- driver: pin wheel that nudges the dial one step a turn. Pin points down at the start + half a step
    drv = cx(0, 0, .95, 1.25, 1.4).union(cx(0, 0, lock - .012, 1.38, 1.62)).cut(cx(-0, -a, Rw + .04, 1.41, 2))
    drv = drv.union(cx(0, -r, .08, 1.38, 1.61)).cut(bx(1, 2, -q - .008, q + .008, -q - .008, q + .008))
    drv = mv(rx(drv, 180, 0, 0), 0, cy0, 0)                                  # saved with the pin at the top: dial locked
    # ---- dial
    dial = cx(0, 0, Rw, 1.42, 1.60)
    for k in range(n):
        dial = dial.cut(rx(px([(-.09, a - r - .1), (.09, a - r - .1), (.09, Rw + 1), (-.09, Rw + 1)], 1, 2), 360 * (k + .5) / n, 0, 0))
        dial = dial.cut(rx(cx(0, a, lock + .012, 1, 2), 360 * k / n, 0, 0))
    dial = dial.union(cx(0, 0, .4, 1.22, 1.45))
    # numbers stand upright at the bottom, by the pointer: 0 at the start, one more for each turn
    for k in range(9):
        w = cq.Workplane('YZ', origin=(1.50, 0, 0)).text(str(k), .42, .2, font='Arial', kind='bold').translate((0, 0, -1.42))
        dial = dial.cut(rx(w, 360 * k / n * DIAL, 0, 0))
    dial = dial.cut(cx(0, 0, .135, 0, 3)).cut(cq.Workplane(obj=cq.Solid.makeCone(.13, .27, .14, cq.Vector(1.461, 0, 0), cq.Vector(1, 0, 0))))
    dial = mv(dial, 0, cy0, dz)
    # ---- crank and knob
    crank = px(hull(ring_pts(0, 0, .5) + ring_pts(0, -2.4, .34)), 1.68, 1.95).union(cx(0, 0, .5, 1.63, 1.95)).cut(bx(1, 1.90, -q - .008, q + .008, -q - .008, q + .008)).cut(cx(0, 0, .135, 1, 3)).cut(cx(0, -2.4, .1, 1, 3))
    crank = mv(crank, 0, cy0, 0)
    knob = cx(cy0, -2.4, .36, 1.97, 3.3).edges('>X').fillet(.15).cut(cx(cy0, -2.4, .105, 1, 4)).cut(cx(cy0, -2.4, .2, 3.1, 4))
    # ---- top pulley and its bracket
    TRAVEL, ZC = 24., 3.3; H = 4.6; rp = .62; ZP = ZC + H + TRAVEL + 1.4; yp = -.35 - rp
    pul = cx(yp, ZP, rp + .09, xc - .17, xc + .17)
    groove = cq.Workplane('XZ').polyline([(xc - .13, rp + .2), (xc + .13, rp + .2), (xc + .05, rp - .04), (xc - .05, rp - .04)]).close().revolve(360, (0, 0, 0), (1, 0, 0)).translate((0, yp, ZP))
    pul = pul.cut(groove).cut(cx(yp, ZP, .133, -1, 1))
    out = hull([(0, ZP - .35), (0, ZP + 1.2), (-.25, ZP + 1.2), (-.25, ZP - .35)] + ring_pts(yp, ZP, .42))
    br = bx(-.4, .62, -.25, 0, ZP - .35, ZP + 2.9).union(px(out, -.4, xc - .2)).union(px(out, xc + .2, .62)).cut(cx(yp, ZP, .13, -1, 1))
    for z in (ZP + 1.5, ZP + 2.5): br = br.cut(cy(0, z, .14, -1, 1))
    # ---- car: a sleeve that clasps the post on three sides, and a lift cage
    g = .016; z0 = ZC
    sl = cq.Workplane('XY', origin=(0, 0, z0)).polyline([(-.38, -g), (-.38, -.5), (.92, -.5), (.92, 1.32), (-.25, 1.32), (-.25, 1 + g), (.5 + g, 1 + g), (.5 + g, -g)]).close().extrude(H)
    sl = sl.union(bx(-.108, .108, -g - .05, .2, z0, z0 + H)).union(bx(-.108, .108, .8, 1.1, z0, z0 + H)).union(bx(.3, .55, .392, .608, z0, z0 + H))
    sl = sl.cut(cz(xc, -.35, .06, 0, 99))
    X0, X1, Y0, Y1, WH = .93, 6.0, -3.9, 1.35, 2.7
    cage = bx(X0, X1, Y0, Y1, z0, z0 + WH).edges('|Z and >X').fillet(.45).cut(bx(X0 + .12, X1 - .12, Y0 + .12, Y1 - .12, z0 + .12, 99).edges('|Z and >X').fillet(.33))
    arch = lambda c, w, zb, zt: [(c - w, zb), (c + w, zb)] + [(c + w * deg(t)[0], zt - w + w * deg(t)[1] * 1.0) for t in range(0, 181, 15)]
    for k in range(5): cage = cage.cut(px(arch(-3.0 + .75 * k + .0, .26, z0 + .95, z0 + 2.4), X1 - .3, X1 + .3))
    for k in range(5): cage = cage.cut(py(arch(X0 + .8 + .78 * k, .27, z0 + .95, z0 + 2.4), Y1 - .3, Y1 + .1))
    cage = cage.cut(bx(X0 + .55, X1 - .7, Y0 - 1, Y0 + .3, z0 + .85, 99))      # open front above the sill
    cage = cage.union(text('GOING UP', .5, .04, (X0 + X1) / 2, Y0, z0 + .46))
    # tall back wall with a stepped top, screwed to the sleeve
    step = [(-1.7, z0), (Y1, z0), (Y1, z0 + 3.3), (1.0, z0 + 3.3), (1.0, z0 + 3.75), (.7, z0 + 3.75), (.7, z0 + 4.15), (.1, z0 + 4.15), (.1, z0 + 3.75), (-.2, z0 + 3.75), (-.2, z0 + 3.3), (-1.7, z0 + 2.7)]
    cage = cage.union(px(step, X0, X0 + .16))
    for y in (-.25, 1.1):
        for z in (z0 + .7, z0 + 3.0):
            cage = cage.cut(cx(y, z, .085, X0 - 1, X0 + 1)); sl = sl.cut(cx(y, z, .065, .62, 2))
    cage = cage.cut(cx(.4, z0 + 3.6, .2, X0 - 1, X0 + 1))
    cord = cz(xc, -.35, .04, z0 + .3, ZP).union(cz(xc, -.35 - 2 * rp, .04, 0, ZP)).union(cx(yp, ZP, rp + .04, xc - .04, xc + .04).cut(cx(yp, ZP, rp - .04, -1, 1)).cut(bx(-1, 1, -5, 0, 0, ZP)))
    turns = TRAVEL / (2 * math.pi * rc)
    mc = dict(slide=[0, 0, TRAVEL]); spin = dict(axis=[1, 0, 0], about=[0, cy0, 0], **{'from': 0, 'to': r3(-360 * turns)})
    pcs = [P('winch-frame', fr, 'print-petg', teal, fill=.6), P('drum', drum, 'print-petg', cream, fill=.8, moves=spin, group='drum'), P('paw', paw, 'print-petg', red, fill=1., group='paw', moves=dict(axis=[1, 0, 0], about=[0, *pv], **{'from': 0, 'to': 14})),
           P('dial-driver', drv, 'print-petg', red, fill=1., moves=spin, group='drum'), P('dial', dial, 'print-petg', brass, fill=.8, group='dial', moves=dict(axis=[1, 0, 0], about=[0, cy0, dz], **{'from': 0, 'to': r3(-DIAL * 30 * round(turns))})),
           P('crank', crank, 'print-petg', brass, fill=.9, moves=spin, group='drum'), P('knob', knob, 'print-petg', red, fill=.5, moves=spin, group='drum'),
           P('pulley', pul, 'print-petg', cream, fill=.9), P('pulley-bracket', br, 'print-petg', teal, fill=.6), P('sleeve', sl, 'print-petg', teal, fill=.5, group='car', moves=mc),
           P('car', cage, 'print-petg', cream, fill=.9, group='car', moves=mc), P('cord', cord, 'bought', '#ffffff')]
    def step_(th):
        """Drum turned th degrees in the lifting direction (minus about x) and the dial angle that goes with it."""
        ph = (th % 360) - 180;                                              # pin angle from straight down
        whole = th // 360
        half = enter
        if abs(ph) >= half: psi = -180 / n if ph < 0 else 180 / n
        else: psi = math.degrees(math.atan2(r * math.sin(math.radians(ph)), a - r * math.cos(math.radians(ph))))
        return whole * 360 / n + psi + 180 / n
    lift = lambda w: rx(w, 14, *pv)
    def pose(z, th, paw_up=True):
        s = step_(th)
        return {'car': lambda w: mv(w, 0, 0, z), 'drum': lambda w: rx(w, -th, cy0, 0), 'dial': lambda w: rx(w, s * -DIAL, cy0, dz), **({'paw': lift} if paw_up else {})}
    poses = {'bottom, paw in': {}, 'paw lifted': pose(0, 0)}
    for th in (110, 129, 140, 160, 180, 205, 231, 250): poses[f'crank at {th}'] = pose(th / 360 * 2 * math.pi * rc, th)
    poses['half way'] = pose(TRAVEL / 2, 360 * turns / 2); poses['top'] = pose(TRAVEL, 360 * round(turns), False)
    hold = ov(rx(drum, 3, cy0, 0), paw); slack = max(k for k in (0., .5, 1., 1.5, 2., 3.) if ov(rx(drum, k, cy0, 0), paw) < 1e-5)
    e = math.hypot((X0 + X1) / 2 - xc, (Y0 + Y1) / 2 + .35)
    bolts = [cy(0, z, .24, -.42, -.25) for z in (-2.35, 2.35, ZP + 1.5, ZP + 2.5)]
    finish('dumbwaiter', dict(name='Dumbwaiter', tag='Snacks to the third floor, please.',
        line='A tiny hand-cranked lift that carries small things up and down the outside of an end post.',
        fit='one-post', also_fits=[], material='Printed PETG', process='3D printed, 11 pieces',
        changes=['A toothed wheel and a paw-shaped catch hold the car whenever you let go. Press the paw down only to lower', 'A dial moves on one number for every turn of the crank, like an old hotel lift'],
        warning='For small, light things only: keys, snacks, tea bags. Never hot drinks, glass, pets or anything over your head. If you hold the paw down and let go of the crank, the car will run down fast. Keep fingers, hair and the cord away from the drum, and keep it out of reach of small children.',
        notes=UNTESTED + 'Fits one end post with nothing on its outer side: winch and pulley bolt to the front slot, the car slides round the front, outer and back faces. It needs about 6 in of room beside the post. Drawn with 24 in of travel. '
              'The drum holds 8 turns side by side, about 40 in. The paw drops by its own weight; check that it clicks at every tooth before each use, and replace it if it wears. Knot the cord under the sleeve and through the hole in the drum. '
              'To take the car off, unbolt the pulley and slide it up off the top of the post. Print the frame on its back plate, the sleeve standing up. Print fill: 50 to 100 percent, most for the paw and drum.'),
        {'one': dict(pieces=pcs, posts=[post(0, -7, ZP + 4, 0)] + bolts, poses=poses, face=0, allow=[('cord', 'sleeve'), ('cord', 'pulley')],
            hardware=[hw('bolt-1/4-20x1/2+nut', 4), hw('washer-1/4', 6), hw('bolt-1/4-20x3', 1, '1/4-20 x 3 in button head bolt with nylon lock nut'), hw('bolt-1/4-20x1-1/4', 1), hw('bolt-1/4-20x3/4-flat', 1, '1/4-20 x 3/4 in flat head bolt with thin nylon lock nut'),
                      hw('bolt-m4x50', 1, 'M4 x 50 mm bolt with lock nut'), hw('bolt-10-24x2', 1, '10-24 x 2 in button head screw with lock nut'), hw('screw-m4x12', 4, 'M4 x 12 mm self-tapping screw for plastic'), hw('cord-braided-2mm-per-ft', 8, '2 mm braided nylon or polyester cord')],
            extra=dict(ratchet_teeth=NT, most_the_car_can_drop_before_it_catches_in=r3(2 * math.pi * rc / NT), paw_stops_the_drum=bool(hold > 1e-4), slack_deg=slack, lift_per_turn_in=r3(2 * math.pi * rc),
                turns_for_this_travel=r3(turns), dial_gear_centres_in=a, dial_steps_a_turn=n, push_on_knob_for_1_lb=r3(rc / 2.4), slides_without_jamming=bool(2 * .3 * e / H < 1), jam_ratio_at_friction_0_3=r3(2 * .3 * e / H)))})


# ======================================================================================= bear cup
def pop_out_cup():
    brown, dark, tan = '#8a5a35', '#2b1c12', '#e2bf8f'
    yh = -.42; ZR = 3.5; C = 2.15; Ri, Ro = 1.62, 1.97; TH = .175; zh = ZR + C       # hinge line, ring hinge height, hinge to cup middle
    head = cy(0, zh, 1.98, -.2, 0); torso = py(hull([(-1.15, -.75), (1.15, -.75), (1.3, 1), (1.1, ZR + .4), (-1.1, ZR + .4), (-1.3, 1)]), -.2, 0).edges('|Y').fillet(.25)
    pl = head.union(torso)
    face = cy(0, zh, 1.58, -.36, -.1).faces('<Y').edges().chamfer(.08)
    pl = pl.union(face); snout = cy(0, zh - .42, .82, -.52, -.36).faces('<Y').edges().chamfer(.08)
    for s in (1, -1):
        pl = pl.cut(cy(s * .62, zh + .55, .1, -1, -.12))
        pl = pl.union(bx(1.55 if s > 0 else -1.632, 1.632 if s > 0 else -1.55, -.33, -.27, zh - .3, zh + .3).intersect(cy(0, zh, 1.632, -1, 0)))
    A = [200 + 140 * k / 12 for k in range(13)]
    grin = [(.42 * deg(a)[0], .42 * deg(a)[1]) for a in A] + [(.34 * deg(a)[0], .34 * deg(a)[1]) for a in A[::-1]]
    snout = snout.cut(mv(py(grin, -1, -.45), 0, 0, zh - .55))
    eye = cy(.62, zh + .55, .2, -.46, -.36).faces('<Y').edges().chamfer(.05).union(cy(.62, zh + .55, .094, -.4, -.15)).cut(cy(.68, zh + .62, .05, -1, -.42))
    nose = zh - .22; low = 1.87
    pl = pl.cut(cy(0, nose, .14, -1, 1)).cut(cy(0, low, .14, -1, 1)); snout = snout.cut(cy(0, nose, .14, -1, 1)).cut(cy(0, nose, .25, -1, -.42))
    bolt = cy(0, nose, .22, -.55, -.42).faces('<Y').edges().fillet(.08)
    lug = lambda z: fuse(*[px(hull([(-.1, z - .5), (-.1, z + .32)] + ring_pts(yh, z, .2)), min(s * .78, s * 1.08), max(s * .78, s * 1.08)) for s in (1, -1)])
    pin = lambda z: cx(yh, z, .084, -2, 2)
    pl = pl.union(lug(0)).union(lug(ZR)).cut(pin(0)).cut(pin(ZR))
    # behind each knuckle the plate stays flat: the heel lands on it
    def knuckle(z):
        w = px([(yh - 1.0, z - TH), (yh - 1.0, z + TH), (yh, z + TH)] + [(yh + TH * deg(a)[0], z + TH * deg(a)[1]) for a in range(75, -1, -15)] + [(-.208, z - .02), (-.208, z - .5), (-.36, z - .5)], -.75, .75)
        return w
    def bosses(z): return bx(-1.76, 1.76, yh - 1.2, yh - .8, z - TH, z + TH)
    yc = yh - C
    ring = cz(0, yc, Ro, ZR - TH, ZR + TH)
    for s in (1, -1):
        e = (s * (Ro + .22) * math.sin(math.radians(42)), yc - (Ro + .22) * math.cos(math.radians(42)))
        ring = ring.union(cz(*e, .62, ZR - TH, ZR + TH)).cut(cz(*e, .38, ZR - 1, ZR - TH + .1))
    ring = ring.union(knuckle(ZR)).union(bosses(ZR)).cut(cz(0, yc, Ri, 0, 9)).cut(cz(0, yc, Ri + .035, ZR + .07, ZR + .17))
    floor = cq.Workplane('XY', origin=(0, 0, -TH)).center(0, yc).ellipse(1.55, 1.08).extrude(2 * TH).union(knuckle(0)).union(bosses(0))
    pad = cq.Workplane('XY', origin=(0, 0, -1)).center(0, yc + .28).ellipse(.42, .3).extrude(2)
    for x, y in ((-.55, -.12), (-.2, -.42), (.2, -.42), (.55, -.12)): pad = pad.union(cz(x, yc + y, .14, -1, 1))
    floor = floor.cut(pad)
    yq = yh - 1.0
    for w_ in (1, -1):
        q = lambda z: cx(yq, z, .055, min(w_ * 1.2, w_ * 2), max(w_ * 1.2, w_ * 2))
        ring = ring.cut(q(ZR)); floor = floor.cut(q(0))
    arm = px(hull(ring_pts(yq, 0, .27) + ring_pts(yq, ZR, .27)), 1.78, 1.96)
    for z in (0, ZR): arm = arm.cut(cx(yq, z, .068, 1, 3))
    arm = arm.cut(px(hull(ring_pts(yq, 1.1, .1) + ring_pts(yq, 2.4, .1)), 1, 3))
    # turning the front up is a negative turn about x
    def pose(a):
        d = deg(a); dy, dz = -1.0 * d[0] + 1.0, 1.0 * d[1]
        return {'ring': lambda w: rx(w, -a, yh, ZR), 'floor': lambda w: rx(w, -a, yh, 0), 'arm': lambda w: mv(w, 0, dy, dz)}
    m = lambda z: dict(axis=[1, 0, 0], about=[0, yh, z], **{'from': 0, 'to': -90})
    pcs = [P('bear-back', pl, 'print-petg', brown, fill=.5), P('snout', snout, 'print-petg', tan, fill=.7, blank=[1.64, 1.64, .16]), P('eye', eye, 'print-petg', dark, fill=1., at=[[0, 0, 0], [-1.24, 0, 0]], blank=[.4, .4, .31]), P('nose', bolt, 'bought', '#111111'),
           P('ring', ring, 'print-petg', brown, fill=.7, moves=m(ZR), blank=[4.0, 5.0, .68]), P('floor', floor, 'print-petg', tan, fill=.7, moves=m(0), blank=[3.52, 3.6, .68]),
           P('arm', arm, 'print-petg', dark, fill=1., at=[[0, 0, 0], [-3.74, 0, 0]], moves=dict(slide=[0, 1, 1]), blank=[4.04, .54, .18])]
    stop = min(ov(rx(ring, 4, yh, ZR), pl), ov(rx(floor, 4, yh, 0), pl))
    poses = {'open': {}, **{f'{k} degrees up': pose(k) for k in (20, 45, 70)}, 'folded': pose(90)}
    fd = [bnd(w) for _, w, _ in posed(pcs, pose(90))]
    finish('pop-out-cup', dict(name='Bear cup', tag='Will hold your drink. Will not share it back.',
        line='A bear hugs the post. Pull its head down and its ears, arms and belly unfold into a cup holder.',
        fit='one-post', also_fits=[], material='Printed PETG', process='3D printed, 8 pieces, no supports',
        changes=['Ring and floor move together, linked by the bear\'s arms', 'Its nose is a bolt that holds it to the post', 'Folded, the ring clicks round its face'],
        warning='Not for hot drinks in open cups. The hinges and arms can pinch fingers as it folds. Keep it away from anything that must not get wet.',
        notes=UNTESTED + 'Bolts to the front slot of one post. It is 4 in wide, so it needs about 8 in of post with no shelf ends beside it, or an end post. It takes cups, cans and tumblers up to 3-1/4 in wide, not mugs with handles below the ring. '
              'Open, the weight of the cup pushes ring and floor against their stops, so it cannot fold under load. The nose is a black button head bolt, 3/4 in long. The eyes push in. The click fit depends on your printer: file the two small bumps if it is too tight. Print fill: 50 percent for the back, 70 to 100 for the rest.'),
        {'one': dict(pieces=pcs, posts=[post(0, -3, 10, 0), cy(0, low, .24, -.37, -.2)], poses=poses, face=0,
            hardware=[hw('bolt-1/4-20x1/2+nut', 1), hw('bolt-1/4-20x3/4+nut', 1, '1/4-20 x 3/4 in black button head bolt with T-slot nut'), hw('bolt-m4x60', 2, 'M4 x 60 mm bolt with lock nut'), hw('screw-m3x10', 4, 'M3 x 10 mm self-tapping screw for plastic')],
            extra=dict(largest_cup_in=r3(2 * Ri - .04), floor_to_ring_in=ZR, stops_hold_it_open=bool(stop > 1e-4), folded_depth_in=r3(-min(b[2] for b in fd)), click_overlap_in=.012))})


# ======================================================================================= periscope shelf
def periscope_shelf():
    grey, yel, navy = '#c9ced3', '#f0b429', '#2c4a5e'
    X, Yc = 0., -3.5; RT = .775; ZT = .95; DROP = 6.6
    # collar
    col = fuse(cz(0, Yc, 1.65, .0, .2), cz(0, Yc, 1.12, -1.6, .1), cz(0, Yc, 1.15, .1, ZT))
    for k in range(8): col = col.cut(cz(1.42 * deg(45 * k + 22.5)[0], Yc + 1.42 * deg(45 * k + 22.5)[1], .06 if k % 2 else .085, -1, 1))
    col = col.cut(cz(0, Yc, RT + .014, -9, 9))
    # groove for the pin: up from below, a sixth of a turn, then down into a pocket. Closed at the top
    def sector(a0, a1, z0, z1, r=.985):
        return pz([(0, Yc)] + [(r * deg(a0 + (a1 - a0) * k / 10)[0], Yc + r * deg(a0 + (a1 - a0) * k / 10)[1]) for k in range(11)], z0, z1)
    hw_ = 7.2
    col = col.cut(sector(90 - hw_, 90 + hw_, -9, .62)).cut(sector(90 - hw_, 150 + hw_, .40, .62)).cut(sector(150 - hw_, 150 + hw_, .2, .62))
    # tube, saved raised, pin in the pocket
    zb = -1.5; zt = 7.8; zpin = .30
    tube = cz(0, Yc, RT, zb, zt).cut(cz(0, Yc, RT - .14, zb - 1, zt - .3)).cut(cz(0, Yc, .3, 0, 99))
    ang = deg(150)
    pin = cq.Workplane(obj=cq.Solid.makeCylinder(.08, .32, cq.Vector((RT - .14) * ang[0], Yc + (RT - .14) * ang[1], zpin), cq.Vector(*ang, 0)))
    tube = tube.cut(cq.Workplane(obj=cq.Solid.makeCylinder(.081, 2, cq.Vector(0, Yc, zpin), cq.Vector(*ang, 0))))
    for z in range(1, 6): tube = tube.cut(cz(0, Yc, RT + 1, z + .6, z + .64).cut(cz(0, Yc, RT - .03, 0, 9)))      # height marks
    # yoke
    zs0 = zt - 1.0; piv = zt + 3.55
    yoke = cz(0, Yc, 1.02, zs0, zt + .15)
    # fork: two arms at 45 degrees, thick enough to print standing up
    ar = [(-1.0, zt - .3), (1.0, zt - .3), (2.62, piv - .9), (2.62, piv + .42), (2.30, piv + .42), (2.30, piv - .72), (.8, zt + .62), (-.8, zt + .62), (-2.30, piv - .72), (-2.30, piv + .42), (-2.62, piv + .42), (-2.62, piv - .9)]
    yoke = yoke.union(py(ar, Yc - .42, Yc + .42)).cut(cz(0, Yc, RT + .014, 0, zt)).cut(cx(Yc, piv, .135, -5, 5)).cut(cy(0, zt - .55, .08, Yc, Yc + 3))
    dish = cq.Workplane('XY').polyline([(0, .95), (1.15, .95), (2.0, .1), (2.0, -.72), (2.06, -.78), (2.06, -1.0), (1.91, -1.0), (1.91, -.62), (0, -.62)]).close().revolve(360, (0, 0, 0), (0, 1, 0))
    dish = dish.cut(cy(0, 0, 1.1, -.44, .75).union(cq.Workplane(obj=cq.Solid.makeCone(1.75, 1.1, .5, cq.Vector(0, -.44, 0), cq.Vector(0, 1, 0)))))
    dish = dish.union(bx(1.75, 2.27, -.36, .36, -.36, .36)).union(bx(-2.27, -1.75, -.36, .36, -.36, .36)).cut(cx(0, 0, .13, -5, 5))
    for s in (1, -1): dish = dish.cut(cx(0, 0, .26, min(s * 1.2, s * 1.88), max(s * 1.2, s * 1.88)))
    dish = mv(dish, 0, Yc, piv)
    mir = mv(cy(0, 0, 1.875, -.87, -.62), 0, Yc, piv)
    grip = cx(Yc, piv, .42, 2.66, 4.7).edges('>X').fillet(.18).cut(cx(Yc, piv, .13, 2, 4.2)).cut(px([(Yc + .255 * deg(60 * k + 30)[0], piv + .255 * deg(60 * k + 30)[1]) for k in range(6)], 2.6, 2.9))
    for k in range(4): grip = grip.cut(cx(Yc, piv, 1, 3.2 + .33 * k, 3.28 + .33 * k).cut(cx(Yc, piv, .38, 0, 9)))
    def pose(z, turn_, tilt, pan=0):
        base = lambda w: mv(rz(w, turn_, 0, Yc), 0, 0, z)
        head = lambda w: mv(rz(w, pan, 0, Yc), 0, 0, z)
        return {'tube': base, 'yoke': head, 'dish': lambda w: head(rx(w, tilt, Yc, piv)), 'grip': head}
    LOW = ZT - zs0 + .01
    sizes = {}
    for bay in (32, 24, 37):
        o = bay / 2 - .56; zs = (.8, 3.6); th = .09
        sh = bent('Y', [(-o, 4.3), (-o, -th), (o, -th), (o, 4.3)], th, -7.4, -.45, side=1)
        # end panels lean back to a low front, then carry on beside the posts
        prof = near_fillet(px([(-7.4, -1), (.65, -1), (.65, 4.3), (-1.6, 4.3), (-7.4, 1.1)], -o - 1, o + 1), 'X', [(.65, 4.3)], .4)
        tab = [bx(min(s * o, s * (o - th)), max(s * o, s * (o - th)), -.8, .65, .35, 4.3) for s in (1, -1)]
        sh = fuse(sh, *tab).intersect(prof)
        body = sh.cut(bx(-(o - .25), o - .25, -7.5, -7.1, -1, .01)).cut(bx(-(o - .25), o - .25, -.75, -.4, -1, .01))
        f = bent('X', [(-6.6, 0), (-7.4, 0), (-7.4, -1.0)], th, -(o - .25), o - .25, side=1); b = bent('X', [(-1.0, 0), (-.45, 0), (-.45, -1.0)], th, -(o - .25), o - .25, side=-1)
        sh = fuse(body, f, b)
        for z in zs:
            for s in (1, -1): sh = sh.cut(cx(.25, z, .14, min(s * (o - 1), s * (o + 1)), max(s * (o - 1), s * (o + 1))))
        for y, z, rr in ((-2.2, 1.9, .85), (-4.3, 1.35, .55), (-5.9, 1.0, .3)): sh = sh.cut(cx(y, z, rr, -o - 1, o + 1))
        sh = sh.cut(cz(0, Yc, 1.14, -1, 1))
        for k in (1, 3, 5, 7): sh = sh.cut(cz(1.42 * deg(45 * k + 22.5)[0], Yc + 1.42 * deg(45 * k + 22.5)[1], .085, -1, 1))
        sl = dict(slide=[0, 0, r3(LOW)])
        pcs = [P('shelf', sh, 'al5052-0.09', grey, bends=4, blank=[2 * o + 8.2, 8.7]), P('collar', col, 'print-petg', navy, fill=.7, blank=[3.3, 3.3, 2.55]), P('tube', tube, 'print-petg', yel, fill=.9, moves=sl),
               P('tube-pin', pin, 'bought', '#888888', group='tube', moves=sl), P('yoke', yoke, 'print-petg', yel, fill=.6, moves=sl), P('mirror-dish', dish, 'print-petg', navy, fill=.6, moves=sl, group='dish', blank=[4.54, 4.32, 1.95]),
               P('mirror', mir, 'bought', '#dfe9ee', moves=sl, group='dish'), P('grip', grip, 'print-petg', navy, fill=.6, moves=sl, at=[[0, 0, 0]], blank=[.84, .84, 2.04]), P('grip-left', flipx(grip), 'print-petg', navy, fill=.6, moves=sl, group='grip', blank=[.84, .84, 2.04])]
        poses = {'up and locked': {}, 'up, tipped down 20': pose(0, 0, 20), 'up, tipped up 20, turned 45': pose(0, 0, -20, 45), 'lifted out of the pocket': pose(.2, 0, 0), 'turned to the groove': pose(.2, -60, 0),
                 'half way down': pose(-3, -60, 0), 'down': pose(LOW, -60, 0)}
        chk = t.check_native(cq.Workplane(obj=sh.val().scale(MM)), bay, zs)
        # view: eye 28 in in front of the mirror and 10 in below it
        need = math.degrees(math.atan2(10, 28)) / 2
        lock_ = min(ov(rz(tube.union(pin), s * 12, 0, Yc), col) for s in (1, -1)) > 1e-4 and ov(mv(pin, 0, 0, -.2), col) > 1e-4
        sizes[str(bay)] = dict(pieces=pcs, posts=[post(s * bay / 2, -10, 14, -.25) for s in (1, -1)] + heads(bay, zs, th), poses=poses, face=-.25,
            allow=[('tube-pin', 'tube')],
            hardware=[hw('bolt-1/4-20x3/8+nut', 4), hw('washer-1/4-1/16-thick', 4), hw('mirror-round-convex-3.75', 1, 'stick-on round convex blind spot mirror, 3-3/4 in'), hw('bolt-1/4-20x2-1/4', 2, '1/4-20 x 2-1/4 in hex head bolt with nylon washer'), hw('screw-m4x10+nut', 4, 'M4 x 10 mm screw with nut'), hw('pin-4mm', 1, '4 mm x 8 mm steel dowel pin, glued in the tube'), hw('thumbscrew-m4x12', 1, 'M4 x 12 mm thumb screw')],
            extra=dict(width=chk['width'], bolt_overlap_in3=chk['bolt_overlap_in3'], frame_ok=bool(chk['ok']), mirror_middle_above_shelf_in={'up': r3(piv), 'down': r3(piv + LOW)}, rise_in=r3(-LOW),
                       pin_locks_height_and_turn=bool(lock_), tilt_each_way_deg=20, tilt_to_see_level_behind_you_deg=r3(need), tilt_is_enough=bool(need < 20), clear_space_needed_below_in=r3(-(zb + LOW))))
    finish('periscope-shelf', dict(name='Periscope shelf', tag='Up periscope. Who is at the door?',
        line='A shelf with a pop-up mirror on a mast. From a desk facing the wall, it shows the room behind you.',
        fit='bolt-on', also_fits=[], material='0.09 in 5052 aluminum, printed PETG', process='laser cut, 4 bends, 3D printed periscope',
        changes=['Lift the grips and twist a sixth of a turn: a pin drops into a pocket and holds the mast up', 'Twist the grips to lock the tilt. The head turns on the mast', 'The mirror looks over your head, so you see the door and not yourself', 'Portholes in the ends'],
        warning='The mirror is glass. Keep it out of direct sun: a mirror can throw a hot, bright spot. Things in a convex mirror are closer than they look.',
        notes=UNTESTED + WASHERS + 'With the mast down, the tube hangs 8 in below the shelf, so leave that space clear. For light things only: the 37 in size will sag the most. '
              'Set the shelf so the mirror ends up about 10 in above your eyes. Tip the dish down until you see the door. The mast can be printed standing up; 90 percent of a solid shell. The fork of the yoke is steeper than 45 degrees and needs no supports.'), sizes)


DIAL = -1                                      # which way the dial turns: worked out from the pin drive


# ======================================================================================= main
PARTS = {'murphy-table': murphy_table, 'sliding-screen': sliding_screen, 'secret-books': secret_books,
         'typewriter-lift': typewriter_lift, 'dumbwaiter': dumbwaiter, 'pop-out-cup': pop_out_cup, 'periscope-shelf': periscope_shelf}


if __name__ == '__main__':
    for slug in sys.argv[1:] or PARTS:
        PARTS[slug]()
