# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Seven moving parts for a 1 in T-slot wall. Usage: python -I build_new_kinetic.py [slug ...]    10 to 60 s each.
Inches unless a name ends in mm. Front is -y, up is z. Gears turn about y; angles run counter-clockwise seen from the front."""
import json, math, sys, time
from math import cos, sin, radians as rad, pi, hypot, atan2, degrees
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from matplotlib.path import Path as Poly
import cadquery as cq
import tslot as t

ROOT = Path(__file__).resolve().parents[1]
MM = 25.4
def mm(v): return v / MM
DENS = {'al5052': .097, 'steel': .2836, 'plywood': .025, 'acrylic': .043, 'rod-steel': .2836}
R4_OD, R4_W = .625, .196          # R4-2RS bearing: 1/4 in bore, 5/8 in outside, 0.196 in wide


# ---------------------------------------------------------------- shapes
def B(*a): return t.box(*a)
def _pts(p): return [(u * MM, v * MM) for u, v in p]
def PY(p, y0, y1):
    """Outline in (x, z), solid from y0 to y1."""
    return cq.Workplane('XZ').polyline(_pts(p)).close().extrude(-(y1 - y0) * MM).translate((0, y0 * MM, 0))
def PX(p, x0, x1): return cq.Workplane('YZ').polyline(_pts(p)).close().extrude((x1 - x0) * MM).translate((x0 * MM, 0, 0))
def PZ(p, z0, z1): return cq.Workplane('XY').polyline(_pts(p)).close().extrude((z1 - z0) * MM).translate((0, 0, z0 * MM))
def CY(x, z, r, y0, y1): return cq.Workplane('XZ').center(x * MM, z * MM).circle(r * MM).extrude(-(y1 - y0) * MM).translate((0, y0 * MM, 0))
def CX(y, z, r, x0, x1): return cq.Workplane('YZ').center(y * MM, z * MM).circle(r * MM).extrude((x1 - x0) * MM).translate((x0 * MM, 0, 0))
def CZ(x, y, r, z0, z1): return cq.Workplane('XY').center(x * MM, y * MM).circle(r * MM).extrude((z1 - z0) * MM).translate((0, 0, z0 * MM))
def mv(w, x=0, y=0, z=0): return w.translate((x * MM, y * MM, z * MM))
def turn(w, about, axis, deg):
    a = [v * MM for v in about]
    return w.rotate(tuple(a), tuple(p + q for p, q in zip(a, axis)), deg)
def rotf(w, x, z, deg): return turn(w, (x, 0, z), (0, -1, 0), deg)          # ccw seen from the front
def rod3(p, q, r):
    """Round rod between two points."""
    v = [b - a for a, b in zip(p, q)]; L = math.sqrt(sum(c * c for c in v))
    return cq.Workplane(obj=cq.Solid.makeCylinder(r * MM, L * MM, cq.Vector(*[c * MM for c in p]), cq.Vector(*v)))
def comp(ws): return cq.Workplane(obj=cq.Compound.makeCompound([s for w in ws for s in w.solids().vals()]))
def cuts(w, hs):
    hs = [s for h in hs for s in h.solids().vals()]
    return cq.Workplane(obj=cq.Compound.makeCompound(w.solids().vals()).cut(*hs)) if hs else w
def joins(w, hs):
    if not hs: return w
    vs = w.solids().vals(); r = vs[0].fuse(*vs[1:], *[s for h in hs for s in h.solids().vals()])
    return cq.Workplane(obj=r).clean()
def circ(x, z, r, n=48, a0=0, a1=360):
    k = n if a1 - a0 == 360 else n + 1
    return [(x + r * cos(rad(a0 + (a1 - a0) * i / n)), z + r * sin(rad(a0 + (a1 - a0) * i / n))) for i in range(k)]


def fold(pts, th, make, a0, a1):
    """Sheet bent along a line of points in 2D. Inside radius = th. pts is the middle of the sheet."""
    n = len(pts); L, R = [], []
    dirs = []
    for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
        d = hypot(u1 - u0, v1 - v0); dirs.append(((u1 - u0) / d, (v1 - v0) / d))
    side = {1: L, -1: R}
    for i, (u, v) in enumerate(pts):
        d0 = dirs[max(i - 1, 0)]; d1 = dirs[min(i, n - 2)]
        if i in (0, n - 1):
            for s in (1, -1): side[s].append((u - s * d0[1] * th / 2, v + s * d0[0] * th / 2)) if i else side[s].append((u - s * d1[1] * th / 2, v + s * d1[0] * th / 2))
            continue
        ang = atan2(d0[0] * d1[1] - d0[1] * d1[0], d0[0] * d1[0] + d0[1] * d1[1])      # + = left turn
        for s in (1, -1):
            r = th if s * ang > 0 else 2 * th
            w0 = (u - s * d0[1] * th / 2, v + s * d0[0] * th / 2); w1 = (u - s * d1[1] * th / 2, v + s * d1[0] * th / 2)
            k = ((w1[0] - w0[0]) * d1[1] - (w1[1] - w0[1]) * d1[0]) / (d0[0] * d1[1] - d0[1] * d1[0])
            c = (w0[0] + k * d0[0], w0[1] + k * d0[1])
            e = r * math.tan(abs(ang) / 2); m = 6
            p0 = (c[0] - e * d0[0], c[1] - e * d0[1])
            q = 1 if ang > 0 else -1
            o = (p0[0] - q * d0[1] * r, p0[1] + q * d0[0] * r); a = atan2(p0[1] - o[1], p0[0] - o[0])
            side[s] += [(o[0] + r * cos(a + ang * j / m), o[1] + r * sin(a + ang * j / m)) for j in range(m + 1)]
    return make(L + R[::-1], a0, a1)


def unbend(n, th): return n * (2 * 2 * th - pi / 2 * (th + .42 * th))       # taken off the sum of outside sizes


# ---------------------------------------------------------------- gears
def gear(z, m, ang=0., x=0., c=0., backlash=.16, pa=20, steps=3):
    """Gear outline (in). m and backlash in mm. A tooth points at angle ang. Involute flanks in 3 straight steps."""
    r = m * z / 2; rb = r * cos(rad(pa)); ra = r + m; rf = r - 1.25 * m
    inv = lambda q: math.tan(q) - q
    half = pi / (2 * z) - backlash / 2 / r
    def w(R): return half + inv(rad(pa)) - inv(math.acos(min(1, rb / R)))
    lo = max(rb, rf); rs = [lo, lo + (ra - lo) * .3, lo + (ra - lo) * .66, ra] if steps == 3 else [lo, lo + (ra - lo) * .45, ra] if steps == 2 else [lo, ra]
    flank = ([(rf, w(lo) + .12 * m / rf)] if rb > rf + .02 else []) + [(R, w(R)) for R in rs]
    out = []
    for i in range(z):
        a = rad(ang) + 2 * pi * i / z
        for R, h in flank: out.append((x + mm(R * cos(a - h)), c + mm(R * sin(a - h))))
        for R, h in flank[::-1]: out.append((x + mm(R * cos(a + h)), c + mm(R * sin(a + h))))
    return out


def meshed(a1, z1, z2, phi):
    """Angle of gear 2 so it meshes with gear 1 at angle a1. phi = direction from 1 to 2. Degrees."""
    return phi + 180 + 180 / z2 - (a1 - phi) * z1 / z2


def dense(p, step=.004):
    out = []
    for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]):
        n = max(1, int(hypot(x1 - x0, y1 - y0) / step))
        out += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    return np.array(out)


def mesh_check(z1, z2, m, steps=8, backlash=.16):
    """Turn a pair through two teeth. Returns deepest-overlap count (want 0) and turning play in degrees of gear 2."""
    C = mm(m * (z1 + z2) / 2); bad = 0
    def hits(a, extra=0.):
        p = gear(z1, m, a, 0, 0, backlash); q = gear(z2, m, meshed(a, z1, z2, 0) + extra, C, 0, backlash)
        p, q = [np.array(k) for k in (p, q)]
        def near(d): return d[(abs(d[:, 1]) < 5 * m / MM) & (abs(d[:, 0] - mm(m * z1 / 2)) < 2 * m / MM)]
        return int(Poly(np.vstack([p, p[:1]])).contains_points(near(dense(q.tolist()))).sum() +
                   Poly(np.vstack([q, q[:1]])).contains_points(near(dense(p.tolist()))).sum())
    for i in range(steps): bad += hits(i * 720 / z1 / steps)
    play = 0
    while play < 3 and hits(1.1, play + .02) == 0: play += .02
    contact = _contact(z1, z2, m)
    return dict(teeth=[z1, z2], module_mm=m, centres_mm=m * (z1 + z2) / 2, angles_tested=steps, overlap_points=bad, play_deg=round(play, 2), contact_ratio=contact)


def _contact(z1, z2, m, pa=20):
    a = rad(pa); r1, r2 = m * z1 / 2, m * z2 / 2
    g = sum(math.sqrt((r + m) ** 2 - (r * cos(a)) ** 2) for r in (r1, r2)) - (r1 + r2) * sin(a)
    return round(g / (pi * m * cos(a)), 2)


# ---------------------------------------------------------------- block letters, strokes on a 2 x 4 grid
GLYPH = {'0': '00-20-24-04-00', '1': '03-14-10', '2': '04-24-22-02-00-20', '3': '04-24-20-00 02-22', '4': '04-02-22 24-20', '5': '24-04-02-22-20-00',
         '6': '24-04-00-20-22-02', '7': '04-24-10', '8': '00-20-24-04-00 02-22', '9': '20-24-04-02-22', 'M': '00-04-12-24-20', 'T': '04-24 14-10',
         'W': '04-00-12-20-24', 'F': '00-04-24 02-12', 'S': '24-04-02-22-20-00', ':': '11-11 13-13'}
def text(s, x, z, h, ang, y0, y1, w=None):
    """Solids for a line of block text, middle at (x, z), turned ang ccw from upright."""
    w = w or h * .16; u = h / 4; adv = 2 * u * .8 + h * .336; out = []; ca, sa = cos(rad(ang)), sin(rad(ang))
    for i, ch in enumerate(s):
        ox = (i - (len(s) - 1) / 2) * adv
        for path in GLYPH[ch].split():
            q = [((int(k[0]) - 1) * u * .8 + ox, (int(k[1]) - 2) * u) for k in path.split('-')]
            for (x0, z0), (x1, z1) in zip(q, q[1:]):
                d = hypot(x1 - x0, z1 - z0) or 1; e = ((x1 - x0) / d * w / 2, (z1 - z0) / d * w / 2)
                r = [(x0 - e[0] - e[1], z0 - e[1] + e[0]), (x0 - e[0] + e[1], z0 - e[1] - e[0]), (x1 + e[0] + e[1], z1 + e[1] - e[0]), (x1 + e[0] - e[1], z1 + e[1] + e[0])]
                out.append(PY([(x + a * ca - b * sa, z + a * sa + b * ca) for a, b in r], y0, y1))
    return out


# ---------------------------------------------------------------- bookkeeping
class Part:
    """Collects the pieces of one size, saves them, tests them and writes the catalog entry."""
    def __init__(self, slug, size, face):
        self.slug, self.size, self.face = slug, size, face
        self.p = []; self.hw = []; self.extra = {}; self.fail = []; self.t0 = time.time()

    def add(self, name, wp, material, color, qty=1, at=None, fill=.2, shared=True, **kw):
        kw = dict(kw)
        path = f'parts/{self.slug}/{self.slug}-{name}' + ('' if shared or self.size == 'one' else f'-{self.size}-in') + '.step'
        f = dict(path=path, qty=qty, source='ours', material=material, color=color)
        if at: f['at'] = [[round(v, 4) for v in a] for a in at]; f['qty'] = len(at)
        b = t.bounds(wp); vol = t.volume(wp)
        if material.startswith('print'):
            f['grams'] = round(vol * 16.387 * 1.27 * fill, 1); f['print_in'] = [round(b[i + 1] - b[i], 2) for i in (0, 2, 4)]
            if not kw.pop('assembly', False) and max(f['print_in']) > 9.84: self.fail.append(f'{name} is too big for the printer: {f["print_in"]}')
        else:
            d = next((v for k, v in DENS.items() if material.startswith(k)), None)
            if d: f['weight_lb'] = round(vol * d, 2)
        self.solids_wanted = kw.pop('solids', 1); test = kw.pop('test', True); f.update(kw)
        n = wp.solids().size()
        if n != self.solids_wanted: self.fail.append(f'{name}: {n} solids, want {self.solids_wanted}')
        if not all(s.isValid() for s in wp.solids().vals()): self.fail.append(f'{name}: not valid')
        self.p.append(dict(name=name, wp=wp, f=f, at=at or [[0, 0, 0]], test=test and f.get('shown', True)))
        return wp

    def buy(self, id, qty, what=None): self.hw.append(dict(id=id, qty=qty, **({'bought_as': what} if what else {})))

    def placed(self, pose=None):
        out = []
        for q in self.p:
            if not q['test']: continue
            for i, a in enumerate(q['at']):
                w = mv(q['wp'], *a) if any(a) else q['wp']
                fn = (pose or {}).get(q['name'])
                moved = fn is not None
                if fn: w = fn(w, i) if fn.__code__.co_argcount > 1 else fn(w)
                out.append((f"{q['name']}#{i}", w, moved))
        return out

    def clash(self, poses, posts=()):
        """Largest shared volume between any two pieces, or a piece and a post, over all poses. Cubic inches."""
        worst, seen = 0., 0
        for k, pose in enumerate([None] + list(poses)):
            it = self.placed(pose) + [(f'post{i}', w, False) for i, w in enumerate(posts)]
            bb = [t.bounds(w) for _, w, _ in it]
            for i in range(len(it)):
                for j in range(i):
                    if k and not (it[i][2] or it[j][2]): continue
                    if it[i][0].startswith('post') and it[j][0].startswith('post'): continue
                    a, b = bb[i], bb[j]
                    if any(a[2 * d] > b[2 * d + 1] - 1e-4 or b[2 * d] > a[2 * d + 1] - 1e-4 for d in range(3)): continue
                    v = t.overlap(it[i][1], it[j][1]); seen += 1
                    if v > 2e-5: self.fail.append(f'pose {k}: {it[i][0]} and {it[j][0]} share {v:.5f} in3')
                    worst = max(worst, v)
        return dict(poses=len(poses) + 1, pairs_tested=seen, worst_overlap_in3=round(worst, 5))

    def finish(self, poses=(), native=None, front_holes=None, bay=None):
        out = ROOT / 'parts' / self.slug; out.mkdir(parents=True, exist_ok=True)
        for q in self.p:
            p = ROOT / q['f']['path']; cq.exporters.export(q['wp'], str(p), exportType='STEP', opt={'write_pcurves': False})
            kb = p.stat().st_size / 1024
            if kb > 1500: self.fail.append(f"{q['name']}: file is {kb:.0f} KB")
            q['kb'] = round(kb)
        allp = [w for _, w, _ in self.placed()]; b = t.bounds(comp(allp)); chk = {}
        if bay:
            posts = [t.post(s * bay / 2, b[4] - 2, b[5] + 2, self.face) for s in (1, -1)]
            if native:
                c = t.check_native(native[0], bay, native[1], solids=native[2]); chk.update({k: c[k] for k in ('width', 'post_overlap_in3', 'bolt_overlap_in3')})
                if not c['ok']: self.fail.append(f'side bolts: {c}')
        else:
            posts = [t.post(0, b[4] - 2, b[5] + 2, self.face)]; w, zs = front_holes; hit = 0
            for z in zs:
                pin = CY(0, z, .125, b[2] - .1, .25); hit += t.overlap(w, pin) + t.overlap(posts[0], pin)
                if t.overlap(w, CY(0, z, .3, b[2] - .1, 0)) < .003: self.fail.append(f'no metal around the bolt at z {z}')
            chk['bolt_overlap_in3'] = round(hit, 5)
            if hit > 1e-4: self.fail.append(f'front bolts overlap {hit}')
        chk.update(self.clash(poses, posts)); chk.update(self.extra)
        chk.update(valid=not any('valid' in f for f in self.fail), prints_fit_250_mm=not any('printer' in f for f in self.fail), ok=not self.fail, failed=self.fail)
        wall = 1.7 + self.face
        r = dict(files=[q['f'] for q in self.p], size_in=[round(b[i + 1] - b[i], 2) for i in (0, 2, 4)], front_from_wall_in=round(wall - b[2], 2), hardware=self.hw, check=chk)
        if b[3] > wall - .05: self.fail.append(f'too close to the wall: {b[3]}'); chk['ok'] = False
        print(self.slug, self.size, 'OK' if chk['ok'] else 'FAILED', f'{time.time() - self.t0:.0f}s size {r["size_in"]} front {r["front_from_wall_in"]} back {b[3]:.2f}')
        print('  ', {k: v for k, v in chk.items() if k not in ('gears',)}); print('  ', {q['name']: (q['kb'], q['f'].get('grams') or q['f'].get('weight_lb')) for q in self.p}, flush=True)
        for g in chk.get('gears', []): print('    ', g)
        return r


def write(slug, sizes, **d):
    d = dict(slug=slug, name=d.pop('name'), group='kinetic', tag=d.pop('tag'), line=d.pop('line'), groma=None, original=True, fit=d.pop('fit'), also_fits=[],
             material=d.pop('material'), process=d.pop('process'), changes=['New design, not from Groma.'] + d.pop('changes', []), warning=d.pop('warning'), notes=d.pop('notes'), sizes=sizes)
    p = ROOT / 'catalog' / f'{slug}.json'
    old = json.loads(p.read_text(encoding='utf-8'))['sizes'] if p.exists() else {}
    d['sizes'] = {**{k: v for k, v in old.items() if k in ('32', '37', '24', 'one')}, **sizes}
    p.write_text(json.dumps(d, indent=1), encoding='utf-8')

def gears_ok(P, pairs):
    P.extra['gears'] = [mesh_check(*g) for g in pairs]
    for g in P.extra['gears']:
        if g['overlap_points'] or g['contact_ratio'] < 1.2: P.fail.append(f'gear pair {g}')

def side_bolts(P, n=4):
    P.buy('bolt-1/4-20x3/8+nut', n); P.buy('washer-1/4-1/16-thick', n)
R4 = 'Small ball bearing R4-2RS, 1/4 in bore, 5/8 in outside, 0.196 in wide'


# ================================================================ gear clock
def cheeks(W, z0, z1, holes, screws, yf=-.5, reach=1.3):
    """A bent bracket for each end: one leg beside the post, one behind the panel. The two are the same part turned over."""
    out = []; zc = (z0 + z1) / 2; th = .125
    for s in (1, -1):
        x = s * (W / 2 - th / 2)
        w = fold([(x, .65), (x, yf + th / 2), (x - s * (reach - th / 2), yf + th / 2)], th, PZ, z0, z1)
        w = w.edges('|X').edges(cq.selectors.BoxSelector((-99e3, .6 * MM, -99e3), (99e3, 2 * MM, 99e3))).fillet(.25 * MM)
        w = cuts(w, [CX(.25, z, .14, x - .2, x + .2) for z in holes] + [CY(s * (W / 2 - .85), z, .1, yf - .1, yf + .3) for z in screws])
        out.append(w)
    return out


def gear_clock():
    m = 3.; sizes = {}
    # wheels: (x, z) in mm from the middle of the hour wheel
    H = (0., 0.)
    def off(p, d, a): return (p[0] + d * cos(rad(a)), p[1] + d * sin(rad(a)))
    A1, A2, A3, A4, A5 = 215., 150., 118., -35., 30.
    I1 = off(H, 150, A1); M = off(I1, 144, A2); D = off(M, 120, A3); I2 = off(H, 135, A4); K = off(I2, 150, A5)
    # time shown: 10:10 on a Wednesday
    hr, mi, day = 10 + 10 / 60, 10, 2 + (10 + 10 / 60) / 24
    aM = 90. - 6 * mi                                       # tooth for minute 0; teeth are 6 degrees, so any whole minute puts a tooth on top
    aD = meshed(aM, 60, 20, A3)
    aI1 = meshed(aM, 24, 72, A2 + 180)                      # big wheel of idler 1, from the minute pinion
    aH = meshed(aI1, 20, 80, A1 + 180)                      # its pinion is cut at the same angle
    aI2 = meshed(aH, 20, 70, A4)
    aK = meshed(aI2, 20, 80, A5)
    YP, T7 = -1.0, mm(7); C = -1.10; Bk = C - mm(8.5); A = Bk - mm(8.5)     # back faces of the three layers
    X = lambda p: (mm(p[0]), mm(p[1]))
    BL = .25
    def g2(z, p, ang): return gear(z, m, ang, *X(p), backlash=BL, steps=1 if z >= 60 else 2)
    def wheel(z, p, ang, y): return PY(g2(z, p, ang), y - T7, y)
    def windows(p, r0, r1, n, w, y0, y1, a0=0):
        out = []
        for i in range(n):
            q0, q1 = degrees(w / 2 / r0), degrees(w / 2 / r1); a = a0 + 360 / n * i; b = a + 360 / n
            pts = circ(*X(p), mm(r1), 7, a + q1, b - q1) + circ(*X(p), mm(r0), 4, a + q0, b - q0)[::-1]
            out.append(PY(pts, y0, y1))
        return out
    def bores(p, front, back):
        """Two bearing seats and a clear bore. The shoulder between them keeps the bearings apart."""
        x, z = X(p); r = R4_OD / 2 + mm(.05)
        return [CY(x, z, r, front - .01, front + R4_W + .004), CY(x, z, r, back - R4_W - .004, back + .01), CY(x, z, .2, front - .1, back + .1)]
    minute = joins(wheel(60, M, aM, A), [PY(g2(24, M, aM), A, Bk)])
    minute = cuts(minute, windows(M, 34, 56, 5, 12, A - 1, 0, 18) + bores(M, A - T7, Bk) +
                  sum([text(str(5 * k), *X(off(M, 70, 90 - 6 * mi + 30 * k)), mm(15), -6 * mi + 30 * k, A - T7 - .01, A - T7 + .045) for k in range(12)], []))
    hour = joins(wheel(80, H, aH, A), [PY(g2(20, H, aH), A, Bk)])
    th = -30 * hr
    hour = cuts(hour, windows(H, 34, 76, 6, 14, A - 1, 0, th + 15) + bores(H, A - T7, Bk) +
                sum([text(str(k or 12), *X(off(H, 96, 90 + th + 30 * k)), mm(23), th + 30 * k, A - T7 - .01, A - T7 + .045) for k in range(12)], []))
    tk = -360 / 7 * (day - .5)                              # Monday's letter is on top at noon on Monday
    # the day wheel sits in the back layer; its hub comes forward to take the second bearing
    week = joins(wheel(80, K, aK, C), [CY(*X(K), .5, C - mm(15.5), C - T7)])
    week = cuts(week, windows(K, 26, 74, 7, 12, C - 1, 0, 90 + tk + 180 / 7) + bores(K, C - mm(15.5), C) +
                sum([text('MTWTFSS'[k], *X(off(K, 95, 90 + tk + 360 / 7 * k)), mm(25), tk + 360 / 7 * k, C - T7 - .01, C - T7 + .045) for k in range(7)], []))
    id1 = joins(wheel(72, I1, aI1, Bk), [PY(g2(20, I1, aI1), Bk - mm(15.5), Bk - T7)])
    id1 = cuts(id1, windows(I1, 38, 92, 5, 12, A - 1, 0, 20) + bores(I1, Bk - mm(15.5), Bk))
    id2 = joins(wheel(70, I2, aI2, Bk), [PY(g2(20, I2, aI2), Bk, C)])
    id2 = cuts(id2, windows(I2, 38, 90, 5, 12, A - 1, 0, 0) + bores(I2, Bk - T7, C))
    # motor pinion: 20 teeth on a sleeve that reaches back to the motor shaft
    dx, dz = X(D); mb = (dx - mm(8) * cos(rad(60)), dz + mm(8) * sin(rad(60)))     # body middle is 8 mm from the shaft
    EAR = YP - mm(14)
    pin = joins(wheel(20, D, aD, A), [CY(dx, dz, .36, A, A + .10)])
    sh = CY(dx, dz, mm(2.6), A - T7 + .06, A + .2).intersect(B(dx - mm(1.6), dx + mm(1.6), -9, 9, -99, 99))
    pin = cuts(pin, [sh])
    ea = rad(150); ears = [(mb[0] + s * mm(17.5) * cos(ea), mb[1] + s * mm(17.5) * sin(ea)) for s in (1, -1)]
    collar = joins(CY(*mb, mm(18), EAR + .035, YP), [CY(*e, mm(5), EAR + .035, YP) for e in ears])
    collar = cuts(collar, [CY(*mb, mm(14.4), -9, 9)] + [CY(*e, .09, -9, 9) for e in ears])
    motor = joins(CY(*mb, mm(14), EAR, EAR + mm(19)), [CY(dx, dz, mm(4.5), EAR - mm(1.5), EAR), CY(dx, dz, mm(2.5), EAR - mm(10), EAR).intersect(B(dx - mm(1.5), dx + mm(1.5), -9, 9, -99, 99))])
    plate = PY([(mb[0] + a * cos(ea) - b * sin(ea), mb[1] + a * sin(ea) + b * cos(ea)) for a, b in ((-.82, -.14), (.82, -.14), (.82, .14), (-.82, .14))], EAR, EAR + .03)
    motor = cuts(joins(motor, [plate]), [CY(*e, .08, -9, 9) for e in ears])
    # axles: a bolt from the front, a printed tube behind the back bearing, a nut behind the panel
    ax = [(M, A - T7, Bk), (I1, Bk - mm(15.5), Bk), (H, A - T7, Bk), (I2, Bk - T7, C), (K, C - mm(15.5), C)]
    bolts, tubes = [], []
    for p, f, b in ax:
        x, z = X(p); bolts += [joins(CY(x, z, .124, f - .05, .1), [CY(x, z, .21, f - .21, f - .05)])]
        tubes.append(CY(x, z, .19, YP, b + .002).cut(CY(x, z, .131, -9, 9)))
        bolts.append(joins(CY(x, z, R4_OD / 2, f, f + R4_W), []).cut(CY(x, z, .126, -9, 9))); bolts.append(CY(x, z, R4_OD / 2, b - R4_W, b).cut(CY(x, z, .126, -9, 9)))
    # numbers in a second color, 0.1 mm smaller all round than their pockets
    def inlay(rows, y):
        out = []
        for ch, p, h_, a in rows:
            bits = text(ch, *X(p), mm(h_), a, y + .002, y + .043, w=mm(h_) * .16 - mm(.2)); out.append(joins(bits[0], bits[1:]))
        return comp(out)
    ink = [('minute-numbers', inlay([(str(5 * k), off(M, 70, 90 - 6 * mi + 30 * k), 15, -6 * mi + 30 * k) for k in range(12)], A - T7), 'minute-wheel'),
           ('hour-numbers', inlay([(str(k or 12), off(H, 96, 90 + th + 30 * k), 23, th + 30 * k) for k in range(12)], A - T7), 'hour-wheel'),
           ('day-letters', inlay([('MTWTFSS'[k], off(K, 95, 90 + tk + 360 / 7 * k), 25, tk + 360 / 7 * k) for k in range(7)], C - T7), 'day-wheel')]
    # three little cuckoos: each beak marks the reading
    def bird(p, r, y, flip):
        x, z = X(p); z += mm(r) + .05; k = .72; f = -1 if flip else 1
        q = [(0, 0), (.16, .34), (.36, .52), (.42, .78), (.62, 1.02), (1.05, 1.06), (1.6, .82), (2.3, .74), (1.75, 1.2), (1.35, 1.62), (.85, 1.78),
             (.62, 2.1), (.52, 1.86), (.36, 2.2), (.24, 1.86), (-.1, 1.66), (-.36, 1.3), (-.38, .86), (-.2, .46)]
        q = [(x + f * k * u, z + k * v) for u, v in q]
        b1, b2 = (x + f * k * .1, z + k * 1.02), (x + f * k * 1.2, z + k * 1.32)
        w = joins(PY(q, y - .12, y), [CY(*b1, .19, y, YP), CY(*b2, .17, y, YP)])
        w = cuts(w, [CY(*b1, .085, -9, 9), CY(*b2, .085, -9, 9), CY(x + f * k * .32, z + k * 1.42, .05, y - .13, y - .06)])
        return w, [b1, b2]
    b1, s1 = bird(M, 93, A, False); b2, s2 = bird(H, 123, A, False); b3, s3 = bird(K, 123, C, True)
    pairs = [(*q, m, 8, BL) for q in ((20, 60), (24, 72), (20, 80), (20, 70), (20, 80))]
    for bay in (32, 37):
        P = Part('gear-clock', str(bay), -.25); W = bay - 1.12; h = W / 2
        # three gables, one over each wheel
        Mx, Hx, Kx = mm(M[0]), 0, mm(K[0])
        ol = [(-h, -5.2), (-h + 1.6, -7.7), (-7.0, -8.2), (-2.6, -8.2), (0, -6.9), (2.2, -7.9), (7.2, -7.9), (h - 1.6, -6.6), (h, -5.2), (h, 4.6), (Kx + .1, 8.2), (4.8, 5.4),
              (0, 8.6), (-4.9, 5.3), (Mx + .3, 7.2), (-h, 4.4)]
        scr = [(s * (h - .85), z) for s in (1, -1) for z in (-2.2, 2.2)]
        panel = PY(ol, YP, -.5)
        panel = cuts(panel, [CY(*X(p), .13, -9, 9) for p, _, _ in ax] + [CY(*q, .1, -9, 9) for q in scr] + [CY(*e, .09, -9, 9) for e in ears + s1 + s2 + s3] +
                     [CY(*mb, mm(14.6), -9, 9), PY([(mb[0] - .3, mb[1]), (mb[0] + .3, mb[1]), (mb[0] + .3, mb[1] + mm(19)), (mb[0] - .3, mb[1] + mm(19))], -9, 9)])
        P.add('panel', panel, 'plywood-0.5', '#20343c', shared=False, blank_in=[round(W, 1), 16.8])
        ch = cheeks(W, -3, 3, (-2, 2), (-2.2, 2.2))
        for w, n in zip(ch, ('right', 'left')):
            P.add('bracket-' + n, w, 'al5052-0.125', '#b9bec2', shared=False, blank_in=[round(1.15 + 1.3 - unbend(1, .125), 2), 6.0], bends=1, holes_tapped=0, countersinks=0)
        front = [0, -1, 0]
        P.add('minute-wheel', minute, 'print-petg', '#e4572e', fill=.35, moves=dict(axis=front, about=[round(v, 4) for v in (X(M)[0], 0, X(M)[1])], **{'from': 0, 'to': -360}))
        P.add('first-idler', id1, 'print-petg', '#f3a712', fill=.35, moves=dict(axis=front, about=[round(X(I1)[0], 4), 0, round(X(I1)[1], 4)], **{'from': 0, 'to': 120}))
        P.add('hour-wheel', hour, 'print-petg', '#2e86ab', fill=.35, moves=dict(axis=front, about=[0, 0, 0], **{'from': 0, 'to': -30}))
        P.add('second-idler', id2, 'print-petg', '#f3a712', fill=.35, moves=dict(axis=front, about=[round(X(I2)[0], 4), 0, round(X(I2)[1], 4)], **{'from': 0, 'to': round(30 * 2 / 7, 3)}))
        P.add('day-wheel', week, 'print-petg', '#6a9f58', fill=.35, moves=dict(axis=front, about=[round(X(K)[0], 4), 0, round(X(K)[1], 4)], **{'from': 0, 'to': round(-30 / 14, 3)}))
        P.add('motor-pinion', pin, 'print-petg', '#f7f3e3', fill=.6, moves=dict(axis=front, about=[round(dx, 4), 0, round(dz, 4)], **{'from': 0, 'to': 1080}))
        P.add('motor-collar', collar, 'print-petg', '#f7f3e3', fill=.35)
        for n, w, of in ink: P.add(n, w, 'print-petg', '#f7f3e3', fill=1., solids=w.solids().size(), assembly=True, moves=next(q for q in P.p if q['name'] == of)['f']['moves'])
        P.add('birds', comp([b1, b2, b3]), 'print-petg', '#f7f3e3', fill=.35, solids=3, assembly=True)
        P.add('axle-tubes', comp(tubes), 'print-petg', '#8d99a0', fill=1., solids=5, assembly=True)
        P.add('motor-stand-in', motor, 'bought', '#9aa3a8')
        P.add('axles-stand-in', comp(bolts), 'bought', '#c8ccd0', solids=15)
        side_bolts(P)
        P.buy('screw-10-24x1+nut', 4); P.buy('bolt-1/4-20x2-1/2-part-thread', 5, '1/4-20 x 2-1/2 in button head or hex bolt with a plain shank, with washer and lock nut')
        P.buy('bearing-r4-2rs', 10, R4); P.buy('screw-m4x40+nut', 2);
        P.buy('screw-8-32x2-1/2+nut', 4); P.buy('screw-8-32x1-1/2+nut', 2)
        P.buy('stepper-28byj-48-5v', 1, '28BYJ-48 5 V geared stepper motor with ULN2003 driver board')
        P.buy('controller-esp32', 1, 'ESP32 development board with USB and a BOOT button, to run the motor'); P.buy('usb-supply-5v', 1, '5 V 2 A USB power supply and cable')
        def pose(d):            # d = degrees the minute wheel turns clockwise
            k = {'minute-numbers': (M, -d), 'hour-numbers': (H, -d / 12), 'day-letters': (K, -d / 168), 'minute-wheel': (M, -d), 'motor-pinion': (D, 3 * d), 'first-idler': (I1, d / 3), 'hour-wheel': (H, -d / 12), 'second-idler': (I2, d / 42), 'day-wheel': (K, -d / 168)}
            q = {n: (lambda p, a: (lambda w: rotf(w, *X(p), a)))(p, a) for n, (p, a) in k.items()}
            q['motor-stand-in'] = lambda w: mv(w, 0, -500)  # its shaft turns with the pinion: only the start pose tests it
            return q
        gears_ok(P, pairs)
        P.extra.update(minute_to_hour='24/72 x 20/80 = 1/12', hour_to_day='20/70 x 20/80 = 1/14', motor_to_minute='20/60 = 1/3, so the motor makes 3 turns an hour',
                       seconds_per_tooth_of_minute_wheel=60, half_steps_an_hour=round(3 * 64 * 63.68395, 1))
        sizes[str(bay)] = P.finish([pose(d) for d in ((2.2, 95, 7203.7) if bay == 32 else (41,))], native=(comp(ch), (-2, 2), 2), bay=bay)
    write('gear-clock', sizes, name='Gear clock', tag='The gears are the hands.', fit='bolt-on',
          line='A clock with no hands: three numbered gears turn under three small cuckoos that point at the minute, the hour and the day.',
          material='Plywood, 1/2 in, printed PETG gears and 1/8 in 5052 aluminum brackets', process='CNC cut plywood, 3D printed, two small bent brackets',
          changes=['The minute wheel has 60 teeth, so one tooth is one minute.', 'The gear train is 12 to 1 from minutes to hours, then 14 to 1 to the days of the week. All three wheels turn clockwise.'],
          warning='Gear teeth pinch small fingers. The motor is weak, but the wheels are open.',
          notes='Bolts to the inside slots of two posts. Every wheel runs on two small bearings on a fixed bolt. A 5 V stepper motor turns the minute wheel three to one. The ESP32 controller runs the program in parts/gear-clock/firmware/gear-clock/gear-clock.ino. That program has not been run on a real board. Pins, driver board to ESP32: IN1 to GPIO 25, IN2 to GPIO 26, IN3 to GPIO 27, IN4 to GPIO 33, plus to 5V, minus to GND. To set the time, hold the BOOT button until the birds point at the right time: an hour takes about 20 seconds. A second button from GPIO 32 to GND runs it back, if you want one. After a power cut the clock carries on from where it stopped, so it must be set again. 12,227.3 half steps make one hour with the usual 63.68 to 1 motor. Some motors are 64 to 1: the program has a setting for that. The motor is drawn from common 28BYJ-48 sizes. Measure yours before you cut the panel. The numbers are thin inlays: print them in a second color in the same print, or glue them in. Grams are at 35 percent of solid, numbers solid.')


# ================================================================ orrery
def orrery():
    P = Part('orrery', 'one', 0.); m = 1.5; Cc = mm(70.5); G = mm(7); T = mm(6)
    LZ = -Cc; IZ = LZ - mm(99); KZ = IZ - mm(78)
    Yb = -.5; y0 = Yb - .10                             # back of layer 0
    lay = lambda k: y0 - k * G                          # back face of layer k
    teeth = [('mercury', 65, 29, 87.969), ('venus', 44, 50, 224.701), ('earth', 33, 61, 365.256), ('mars', 21, 73, 686.98)]
    col = dict(mercury='#a59c94', venus='#e8c07d', earth='#2f7fc1', mars='#c8502d')
    aL = 11.
    arm = dict(mercury=62, venus=94, earth=130, mars=168); dia = dict(mercury=13, venus=20, earth=22, mars=17)
    where = dict(mercury=205, venus=318, earth=72, mars=148)
    FP = lay(5) - .03; FP0 = FP - .22                   # front plate, back and front face
    tube_r = dict(mercury=.125, venus=mm(5), earth=mm(7), mars=mm(9)); bore = dict(venus=.125 + mm(.3), earth=mm(5.3), mars=mm(7.3))
    ay = {n: FP0 - .05 - i * mm(7) for i, n in enumerate(['mars', 'earth', 'venus', 'mercury'])}     # back of each arm
    spin = {}; pieces = {}
    # the stepped cluster on the lower shaft
    def disc(z, md, a, x, c, k): return PY(gear(z, md, a, x, c, .14), lay(k) - T, lay(k))
    cg = lambda z, md, k, d: PY(gear(z, md, aL, 0, LZ, .14, steps=2), lay(k) - d, lay(k))
    scr = [CY(mm(27 * cos(rad(q))), LZ + mm(27 * sin(rad(q))), mm(1.7), lay(2) - T - .01, lay(2)) for q in (20, 140, 260)] + \
          [cq.Workplane(obj=cq.Solid.makeCone(mm(3.1) * MM, mm(1.6) * MM, mm(2) * MM, cq.Vector(mm(27 * cos(rad(q))) * MM, (lay(2) - T - .001) * MM, (LZ + mm(27 * sin(rad(q)))) * MM), cq.Vector(0, 1, 0))) for q in (20, 140, 260)]
    tapd = [CY(mm(27 * cos(rad(q))), LZ + mm(27 * sin(rad(q))), mm(1.25), lay(1) - G - .01, lay(1)) for q in (20, 140, 260)]
    rear = joins(cg(39, 2., 0, G), [cg(65, m, 1, G)]); front_ = joins(cg(44, m, 2, G), [cg(33, m, 3, G), cg(21, m, 4, T)])
    # lightening holes do not go through: the steps hide them. One plain bore for the shaft, pinned at the front
    pieces['cluster-rear'] = cuts(rear, [CY(0, LZ, .1275, -9, 9)] + tapd); pieces['cluster-front'] = cuts(front_, [CY(0, LZ, .1275, -9, 9)] + scr)
    pairs = []
    for i, (n, a, b, days) in enumerate(teeth):
        ang = meshed(aL, a, b, 90); k = i + 1
        g = disc(b, m, ang, 0, 0, k); pairs.append((a, b, m)); end = ay[n] - mm(5)
        if n == 'mercury': g = joins(g, [CY(0, 0, .3, lay(k), lay(k) + .12)]); hb = [CY(0, 0, .1275, -9, 9)]
        else:
            g = joins(g, [CY(0, 0, tube_r[n], end, lay(k) - T)]); hb = [CY(0, 0, bore[n], -9, 9)]
        rr = m * b / 2 - 5
        if rr > 26:                                     # spoke holes in the big ones
            hb += [CY(mm((rr + 12) / 2 * cos(rad(q))), mm((rr + 12) / 2 * sin(rad(q))), mm(min((rr - 12) / 2 - 1.5, (rr + 12) / 4 - 2)), -9, 9) for q in range(0, 360, 60 if n == 'earth' else 60)]
        g = cuts(g, hb)
        pieces['gear-' + n] = g
        # arm with a round hub, a waist and a socket ring at the tip
        r = mm(arm[n]); w0 = mm(8.5) if n == 'mars' else mm(7); th = mm(5); y = ay[n]; hub = max(tube_r[n] + mm(5.5), .36)
        bar = PY([(0, mm(4.5)), (r, mm(2.6)), (r, -mm(2.6)), (0, -mm(4.5))], y - th, y)
        a_ = joins(CY(0, 0, hub, y - th, y), [bar, CY(-hub - .22, 0, .2, y - th, y), B(-hub - .22, 0, y - th, y, -.12, .12), CY(r, 0, mm(4.5), y - th, y)])
        ball = cq.Workplane('XY').sphere(mm(dia[n] / 2) * MM).translate((r * MM, (y - th - mm(dia[n] / 2) * .72) * MM, 0)).intersect(B(-99, 99, -99, y - th, -99, 99))
        out = [ball]
        if n == 'earth':                                # a small moon on a stub beside the Earth
            out += [PY([(r - mm(1.6), mm(1.6)), (r + mm(13.4), mm(12.6)), (r + mm(16.6), mm(9.4)), (r + mm(1.6), -mm(1.6))], y - th, y)]
            mo = (r + mm(15), mm(11)); out.append(cq.Workplane('XY').sphere(mm(3.6) * MM).translate((mo[0] * MM, (y - th - mm(2.4)) * MM, mo[1] * MM)).intersect(B(-99, 99, -99, y - th, -99, 99)))
            out.append(CY(*mo, mm(2.6), y - th, y))
        a_ = joins(a_, out)
        a_ = cuts(a_, [CY(0, 0, tube_r[n] + mm(.12), y - th - .01, 9), rod3((0, y - th / 2, 0), (0, y - th / 2, 1), mm(1.25))] + ([] if n != 'mercury' else []))
        pieces['arm-' + n] = rotf(a_, 0, 0, where[n]); spin[n] = a / b
    # idler, crank
    aI = meshed(aL, 39, 60, -90); aK = meshed(aI, 60, 18, -90); hole = lambda x, z, f, b: [CY(x, z, R4_OD / 2 + mm(.05), b - R4_W, b + .01), CY(x, z, .14, -9, 9)]
    idl = joins(PY(gear(60, 2., aI, 0, IZ, .14), lay(0) - T, lay(0)), [CY(0, IZ, .5, lay(0) - .42, lay(0))])
    idl = cuts(idl, [CY(0, IZ, R4_OD / 2 + mm(.05), lay(0) - .43, lay(0) - .42 + R4_W), CY(0, IZ, .2, -9, 9), CY(0, IZ, R4_OD / 2 + mm(.05), lay(0) - R4_W, .1)] +
               [CY(mm(35.5 * cos(rad(q))), IZ + mm(35.5 * sin(rad(q))), mm(14), -9, 9) for q in range(0, 360, 60)])
    kr = mm(33); yk = lay(0) - T
    crank = joins(PY(gear(18, 2., aK, 0, KZ, .14), yk - .06, lay(0)), [CY(0, KZ, mm(40), yk - .06 - .24, yk - .06), CY(kr * cos(rad(40)), KZ + kr * sin(rad(40)), .2, yk - .3 - .16, yk - .3)])
    kx, kz = kr * cos(rad(40)), KZ + kr * sin(rad(40))
    fr = yk - .30
    crank = cuts(crank, [CY(0, KZ, R4_OD / 2 + mm(.05), fr - .01, fr + R4_W), CY(0, KZ, R4_OD / 2 + mm(.05), lay(0) - R4_W, .1), CY(0, KZ, .2, -9, 9), CY(kx, kz, .1, -9, 9)] +
                 [CY(mm(27 * cos(rad(q))), KZ + mm(27 * sin(rad(q))), mm(6), fr - .1, 9) for q in (100, 160, 220, 280, 340)])
    # the disc's holes must miss the pinion teeth (outside radius 20 mm): 27 - 6 = 21 mm
    knob = cq.Workplane('XZ').circle(.27 * MM).workplane(offset=.75 * MM).circle(.36 * MM).loft().translate((kx * MM, (fr - .19) * MM, kz * MM)).cut(CY(kx, kz, .105, -9, 9)).cut(CY(kx, kz, .19, fr - 2, fr - .19 - .59))
    # board: a rocket. Bearings for both shafts sit in its front
    body = [(-2.9, -5.2), (-2.7, -7.0), (-3.75, -8.6), (-3.95, -11.6), (-2.6, -11.1), (-1.9, -11.9), (1.9, -11.9), (2.6, -11.1), (3.95, -11.6), (3.75, -8.6), (2.7, -7.0), (2.9, -5.2),
            (3.05, -2.5), (3.05, .6), (2.8, 2.3), (2.15, 3.7), (1.2, 4.9), (0, 5.8), (-1.2, 4.9), (-2.15, 3.7), (-2.8, 2.3), (-3.05, .6), (-3.05, -2.5)]
    zs = [2.75, -11.3]                                  # bolts to the post: above the gears and below the crank
    so = [(s * 2.42, z) for s in (1, -1) for z in (1.75, -1.35, -4.45)]
    board = cuts(PY(body, Yb, 0), [CY(0, z, .14, -9, 9) for z in zs] + [CY(0, z, .32, Yb - .1, Yb + .2) for z in zs] + [CY(0, z, R4_OD / 2, Yb - .1, Yb + R4_W + .004) for z in (0, LZ)] +
                 [CY(0, z, .16, -9, 9) for z in (0, LZ)] + [CY(0, z, .13, -9, 9) for z in (IZ, KZ)] + [CY(0, z, .29, -.24, .1) for z in (IZ, KZ)] + [CY(*q, .1, -9, 9) for q in so] + [CY(*q, .22, -.2, .1) for q in so])
    fp = [(-1.5, 2.6), (1.5, 2.6), (2.7, 1.9), (2.7, -4.6), (1.4, -5.1), (-1.4, -5.1), (-2.7, -4.6), (-2.7, 1.9)]
    plate = cuts(PY(fp, FP0, FP), [CY(0, 0, mm(9.4), -9, 9), CY(0, LZ, R4_OD / 2, -9, 9)] + [CY(*q, .1, -9, 9) for q in so])
    # sun: a face with rays, pressed on the middle rod
    ys = ay['mercury'] - mm(5) - .04
    rays = [(mm(21 if i % 2 else 28) * cos(pi * i / 14), mm(21 if i % 2 else 28) * sin(pi * i / 14)) for i in range(28)]
    sun = joins(PY(rays, ys - .12, ys), [CY(0, 0, mm(19), ys - .30, ys - .12)]).faces('<Y').edges().fillet(.12 * MM)
    sun = cuts(sun, [CY(0, 0, .1275, ys - .22, 9), CY(-.24, .16, .07, ys - .4, ys - .24), CY(.24, .16, .07, ys - .4, ys - .24)] +
               [PY(circ(0, 0, .42, 10, 205, 335) + circ(0, 0, .34, 10, 205, 335)[::-1], ys - .4, ys - .24)])
    rods = [CY(0, 0, .125, ys - .2, Yb + .19), CY(0, LZ, .125, FP0 - .02, Yb + .19)]
    axles = []
    for z, f in ((IZ, lay(0) - .42), (KZ, fr)): axles.append(joins(CY(0, z, .124, f - .02, -.04), [CY(0, z, .2, f - .14, f - .02)]))
    bear = [CY(0, z, R4_OD / 2, a, a + R4_W).cut(CY(0, z, .1255, -9, 9)) for z, a in ((0, Yb), (LZ, Yb), (LZ, FP0 + .01), (IZ, lay(0) - .42), (IZ, lay(0) - R4_W), (KZ, fr), (KZ, lay(0) - R4_W))]
    stand = [CY(*q, .19, FP, Yb).cut(CY(*q, .1, -9, 9)) for q in so]
    ax = [0, -1, 0]
    P.add('board', board, 'plywood-0.5', '#e9e2d0', blank_in=[7.9, 17.7])
    P.add('front-plate', plate, 'acrylic-0.22', '#cfe6ee', blank_in=[5.4, 7.7])
    for n in ('rear', 'front'): P.add('cluster-' + n, pieces['cluster-' + n], 'print-petg', '#d9a441', fill=.4, moves=dict(axis=ax, about=[0, 0, round(LZ, 4)], **{'from': 0, 'to': -360}))
    for n, a, b, _ in teeth:
        P.add('gear-' + n, pieces['gear-' + n], 'print-petg', col[n], fill=.6, moves=dict(axis=ax, about=[0, 0, 0], **{'from': 0, 'to': round(360 * a / b, 3)}))
    for n, a, b, _ in teeth:
        P.add('arm-' + n, pieces['arm-' + n], 'print-petg', col[n], fill=.6, moves=dict(axis=ax, about=[0, 0, 0], **{'from': 0, 'to': round(360 * a / b, 3)}))
    P.add('sun', sun, 'print-petg', '#ffc531', fill=.4)
    P.add('idler', idl, 'print-petg', '#d9a441', fill=.4, moves=dict(axis=ax, about=[0, 0, round(IZ, 4)], **{'from': 0, 'to': 234}))
    P.add('crank', crank, 'print-petg', '#c8502d', fill=.5, moves=dict(axis=ax, about=[0, 0, round(KZ, 4)], **{'from': 0, 'to': -780}))
    P.add('knob', knob, 'print-petg', '#2b2f33', fill=.5, moves=dict(axis=ax, about=[0, 0, round(KZ, 4)], **{'from': 0, 'to': -780}))
    P.add('rods', comp(rods), 'rod-steel-0.25', '#c8ccd0', solids=2, length_in=round(sum(t.bounds(r)[3] - t.bounds(r)[2] for r in rods), 2))
    P.add('bearings-stand-in', comp(bear + axles + stand), 'bought', '#aab1b6', solids=len(bear + axles + stand))
    P.buy('bolt-1/4-20x5/8+nut', len(zs)); P.buy('washer-1/4-1/16-thick', len(zs)); P.buy('bearing-r4-2rs', 7, R4)
    P.buy('bolt-1/4-20x1-1/4-part-thread', 2, '1/4-20 button head or hex bolt with a plain shank, with thin lock nut'); P.buy('standoff-8-32x1-5/8', 6, 'Round 8-32 spacer tube, 3/8 in outside, cut to 1.62 in, with a long 8-32 screw and nut')
    P.buy('grub-screw-m3x6', 5, 'M3 x 6 mm set screw'); P.buy('screw-10-24x1-1/4', 1); P.buy('screw-m3x10-flat', 3)
    pairs += [(39, 60, 2.), (18, 60, 2.)]
    gears_ok(P, [(*p, 8, .14) for p in pairs])
    yr = 61 / 33                                        # shaft turns in a year
    P.extra['planet_error_percent'] = {n: round((a / b * yr / (365.256 / d) - 1) * 100, 2) for n, a, b, d in teeth}
    P.extra['days_a_crank_turn'] = round(18 / 39 / yr * 365.256, 1)
    P.extra['bolts_apart_in'] = round(zs[0] - zs[1], 2)
    P.extra['planet_gap_in'] = round(mm(min(130 - 11 - 94 - 10, 168 - 8.5 - 130 - 18.6)), 2)
    def pose(d):                                        # d = cluster turn, clockwise
        q = {'cluster-rear': (LZ, -d), 'cluster-front': (LZ, -d), 'idler': (IZ, d * 39 / 60), 'crank': (KZ, -d * 39 / 18), 'knob': (KZ, -d * 39 / 18)}
        for n, a, b, _ in teeth: q['gear-' + n] = q['arm-' + n] = (0, d * a / b)
        return {n: (lambda z, a: (lambda w: rotf(w, 0, z, a)))(z, a) for n, (z, a) in q.items()}
    r = P.finish([pose(d) for d in (3.1, 77, 200, 1311)], front_holes=(board, zs))
    write('orrery', {'one': r}, name='Orrery', tag='One turn, one season.', fit='one-post', line='A hand-cranked model of the four inner planets. Turn the crank once and they move on by a season.',
          material='Plywood, 1/2 in, clear acrylic, 1/4 in steel rod and printed PETG', process='CNC cut plywood, laser cut acrylic, 3D printed',
          changes=['The gear pairs are picked so each planet keeps its true pace to within about a quarter of a percent.', 'The gears show through a clear front plate.'],
          warning='Keep fingers and hair out of the gears. The arms sweep a 15 in circle in front of the post.',
          notes='Bolts to the front slot of one post with two bolts, sunk in the board so the gears clear them. It needs open space 7.5 in each side of the post, so keep deep shelves out of that height. Sizes and distances of the planets are not to scale. The arms grip nested printed tubes with small set screws: look up where the planets are today, turn each arm to match, then tighten. Rub a little dry lubricant on the tubes. The small moon rides with the Earth and does not circle it. The sun turns with Mercury. Grams are at 40 to 60 percent of solid.')


# ================================================================ wave wall
def wave_wall():
    sizes = {}; p, e, R, STEP = 1.4, .65, 1.15, 36.; YS = -3.0; ZL, ZT = 2.8, 8.8; SL = 14.5; SH = .16
    th = .125; hub_r = .36
    def tongue(x0, x1, ang, r0, r1, a0, a1):            # block on the end of a hub, 100 degrees round
        pts = circ(0, 0, r1, 4, a0, a1) + circ(0, 0, r0, 2, a0, a1)[::-1]
        c, s = cos(rad(ang)), sin(rad(ang))
        return PX([(YS + u * c - v * s, u * s + v * c) for u, v in pts], x0, x1)
    def cam(x, ang):
        """Round cam set e off the shaft. Its tongue fits the next cam's pocket, turned by one step."""
        w = joins(CX(YS + e * cos(rad(ang)), e * sin(rad(ang)), R, x - .2, x + .2), [CX(YS, 0, hub_r, x + .2, x - .2 + p - .01), tongue(x - .21 + p, x - .05 + p, ang + STEP, .15, hub_r - .01, 40, 140)])
        q = [(1.12, 0, .4)]
        holes = [CX(YS + d * cos(rad(ang + a)), d * sin(rad(ang + a)), r, x - 1, x + .2) for d, a, r in q]
        return cuts(w, [CX(YS, 0, .1295, x - 1, x + 2 * p), tongue(x - .3, x - .2 + .175, ang, .13, hub_r + .012, 37, 143)] + holes)
    for bay, N in ((32, 20), (37, 24)):
        P = Part('wave-wall', str(bay), -.25); W = bay - 1.12; h = W / 2; xs = [(i - (N - 1) / 2) * p for i in range(N)]; ang = [90 + STEP * (i - (N - 1) / 2 + .5) for i in range(N)]
        zf = [e * sin(rad(a)) + R for a in ang]         # top of each cam = underside of its shoe
        # cheeks: flat plates, waves cut in the edge
        edge = [(.65, -1.1), (.65, 9.6), (-.6, 9.6), (-1.6, 9.35), (-3.7, 9.35), (-3.95, 8.9), (-3.95, 8.3), (-3.3, 7.4), (-2.9, 6.2), (-3.1, 5.0), (-3.75, 3.9), (-3.95, 2.9), (-3.9, 1.9),
                (-4.2, .9), (-4.25, -.2), (-3.9, -1.0), (-3.2, -1.35), (-2.2, -1.2), (-1.2, -.8), (-.4, -1.1)]
        hb = (.2, 8.6); tabs = [(-3.35, ZL - .35), (-2.65, ZL - .35), (-3.35, ZT - .35), (-2.65, ZT - .35)]
        side = lambda x0: cuts(PX(edge, x0, x0 + th),
                               [CX(.25, z, .14, -99, 99) for z in hb] + [CX(YS, 0, .1885, -99, 99)] + [CX(*q, .1, -99, 99) for q in tabs] +
                               [CX(y, z, r, -99, 99) for y, z, r in ((-1.3, 7.6, .75), (-1.0, 5.6, .95), (-1.25, 3.4, .8), (-.9, 1.6, .55), (-1.75, .75, .3))])
        cr, clf = side(h - th), side(-h)
        P.add('cheek', cr, 'al5052-0.125', '#b9bec2', at=[[0, 0, 0], [-(W - th), 0, 0]], shared=False, blank_in=[4.9, 11.0], bends=0, holes_tapped=0, countersinks=0)
        # combs: slotted decks with lips down the long sides and a tab down each end
        def comb(z):
            s = .09; hi = h - th
            w = fold([(YS - .75, z - .5), (YS - .75, z - s / 2), (YS + .75, z - s / 2), (YS + .75, z - .5)], s, PX, -hi + .35, hi - .35)
            w = joins(w, [fold([(-hi + s / 2, z - .75), (-hi + s / 2, z - s / 2), (hi - s / 2, z - s / 2), (hi - s / 2, z - .75)], s, lambda q, a, b: PY(q, a, b), YS - .6, YS + .6)])
            return cuts(w, [B(x - .64, x + .64, YS - .265, YS + .265, z - .3, z + .1) for x in xs] + [CX(y, z - .35, .1, -99, 99) for y in (YS - .35, YS + .35)])
        P.add('comb', comb(ZL), 'al5052-0.09', '#d5d9dc', at=[[0, 0, 0], [0, 0, ZT - ZL]], shared=False, blank_in=[round(W + 1.2, 1), 2.4], bends=4, holes_tapped=0, countersinks=0)
        # slats: round tops, two colours by turns
        sl = lambda x, z: PY([(x - .625, z), (x + .625, z)] + [(x + .625 * cos(rad(a)), z + SL - .625 + .625 * sin(rad(a))) for a in range(0, 181, 15)], YS - .25, YS + .25)
        def shoe(x, z):
            w = joins(B(x - .655, x + .655, YS - .85, YS + .85, z, z + SH), [B(x - .655, x + .655, YS - .34, YS + .34, z + SH, z + SH + .45)])
            return cuts(w, [B(x - .55, x + .55, YS - .254, YS + .254, z + SH, z + 2)] + [CY(x, z + SH + .25, .06, -9, 9)])
        # the slat's foot is cut narrower to sit in the shoe
        def slat(x, z): return cuts(sl(x, z), [B(x + s * .7 - .16, x + s * .7 + .16, -9, 9, z - 1, z + .47) for s in (1, -1)])
        for k, c in ((0, '#1f6f8b'), (1, '#8fd0d6')):
            P.add('slat-' + 'ab'[k], slat(xs[k], zf[k] + SH), 'plywood-0.5', c, at=[[xs[i] - xs[k], 0, zf[i] - zf[k]] for i in range(k, N, 2)], shared=False, blank_in=[1.25, SL])
        P.add('shoe', shoe(xs[0], zf[0]), 'print-petg', '#2b2f33', at=[[xs[i] - xs[0], 0, zf[i] - zf[0]] for i in range(N)], fill=.4, shared=False)
        cams = [cam(x, a) for x, a in zip(xs, ang)]
        P.add('cams', comp(cams), 'print-petg', '#e4572e', fill=.3, solids=N, assembly=True, shared=False, moves=dict(axis=[1, 0, 0], about=[0, YS, 0], **{'from': 0, 'to': 360}))
        # end pieces: drive dog takes the last tongue and is pinned to the shaft; a plain tube fills the other end
        xe = xs[-1] - .2 + p; hi = h - th
        dog = cuts(CX(YS, 0, .45, xe + .01, hi - .07), [CX(YS, 0, .1285, -99, 99), tongue(xe - .1, xe + .175, ang[-1] + STEP, .13, hub_r + .012, 37, 143), CZ((xe + hi) / 2 + .1, YS, mm(1.7), -1, 1)])
        tub = cuts(CX(YS, 0, .3, -hi + .07, xs[0] - .22), [CX(YS, 0, .131, -99, 99)])
        P.add('drive-dog', dog, 'print-petg', '#2b2f33', fill=.8, shared=False, moves=dict(axis=[1, 0, 0], about=[0, YS, 0], **{'from': 0, 'to': 360}))
        P.add('end-tube', tub, 'print-petg', '#2b2f33', fill=.8, shared=False)
        P.add('shaft', CX(YS, 0, .125, -h - .15, h + .62), 'rod-steel-0.25', '#c8ccd0', shared=False, length_in=round(W + .77, 2))
        # crank with a wave-shaped arm, outside the right cheek and in front of the post
        x0 = h + .16; arm = [(-.42, .1), (-.3, .36), (0, .46), (.4, .36), (.9, .2), (1.4, .3), (1.8, .36), (2.05, .2), (2.1, 0), (2.0, -.22), (1.8, -.32), (1.4, -.16), (.9, -.24), (.4, -.42), (0, -.46), (-.3, -.36), (-.42, -.1)]
        cw = cuts(joins(PX([(YS - u, v) for u, v in arm], x0, x0 + .4), []), [CX(YS, 0, .1285, -99, 99), CX(YS - 1.75, 0, .1, -99, 99), CX(YS - 1.75, 0, .2, x0 - .1, x0 + .16), rod3((x0 + .2, YS, 0), (x0 + .2, YS, 1), mm(1.7))])
        P.add('crank', cw, 'print-petg', '#e4572e', fill=.7, shared=False, moves=dict(axis=[1, 0, 0], about=[0, YS, 0], **{'from': 0, 'to': 360}))
        kn = cuts(cq.Workplane('YZ').center((YS - 1.75) * MM, 0).circle(.27 * MM).workplane(offset=1.1 * MM).circle(.38 * MM).loft().translate(((x0 + .43) * MM, 0, 0)), [CX(YS - 1.75, 0, .105, -99, 99), CX(YS - 1.75, 0, .2, x0 + 1.33, 99)])
        P.add('knob', kn, 'print-petg', '#2b2f33', fill=.5, shared=False, moves=dict(axis=[1, 0, 0], about=[0, YS, 0], **{'from': 0, 'to': 360}))
        # riders that push on to any slat
        def rider(outline, i, stem=.62):
            z = zf[i] + SH + SL; x = xs[i]; q = [(x + u, z + stem + v) for u, v in outline]
            w = joins(PY(q, YS - .36, YS + .36), [B(x - .6, x + .6, YS - .36, YS + .36, z - .62, z + stem + .1)])
            return cuts(w, [slat(x, zf[i] + SH).union(PY([(x + a * 1.006, z - .625 + b * 1.006) for a, b in circ(0, 0, .625, 24)], YS - .256, YS + .256)), B(x - .7, x + .7, YS - .256, YS + .256, z - 1, z - .6)])
        ib, iw = N // 4, N - 5
        boat = [(-1.15, 0), (1.05, 0), (1.75, .75), (.13, .75), (.13, 1.0), (1.35, 1.0), (.13, 2.9), (-.13, 2.9), (-.13, 2.5), (-1.05, 1.0), (-.13, 1.0), (-.13, .75), (-1.75, .75)]
        tail = [(-.35, 0), (.35, 0), (.26, .5), (.2, .95), (.5, 1.2), (1.05, 1.35), (1.45, 1.8), (.8, 1.86), (.25, 1.66), (0, 1.42), (-.25, 1.66), (-.8, 1.86), (-1.45, 1.8), (-1.05, 1.35), (-.5, 1.2), (-.2, .95), (-.26, .5)]
        P.add('boat', rider(boat, ib), 'print-petg', '#ffc531', fill=.25, shared=False); P.add('whale-tail', rider(tail, iw), 'print-petg', '#2b4b5a', fill=.25, shared=False)
        P.add('one-cam', mv(cams[0], 0, 0, 0), 'print-petg', '#e4572e', fill=.3, shared=False, shown=False)
        side_bolts(P); P.buy('screw-10-24x1/2+nut', 8); P.buy('flange-bushing-1/4x3/8', 2, 'Flanged bronze or nylon sleeve bearing, 1/4 in bore, 3/8 in outside, 1/8 to 1/4 in long')
        P.buy('grub-screw-m4x8', 2, 'M4 x 8 mm set screw'); P.buy('screw-10-24x1-3/4+nut', 1); P.buy('wood-screw-4x3/8', 2 * N, 'No. 4 x 3/8 in pan head wood screw')
        # the wave: heights at 24 crank angles against a true sine, and the largest step between neighbours
        worst = 0
        for k in range(24):
            for i in range(N):
                a = rad(ang[i] + 15 * k); top = max(YS * 0 + e * sin(a) + R * sin(rad(b)) for b in range(80, 101)); worst = max(worst, abs(top - (R + e * sin(a))))
        wt = .025 * .5 * 1.25 * SL + .05; tq = max(abs(sum(wt * e * cos(rad(a + k * 5)) for a in ang)) for k in range(72))
        P.extra.update(slats=N, travel_in=2 * e, phase_step_deg=STEP, waves=round(N * STEP / 360, 1), off_true_sine_in=round(worst, 5), biggest_step_between_slats_in=round(2 * e * sin(rad(STEP / 2)), 3),
                       contact_swing_in=e, shoe_half_depth_in=.85, wavelength_in=round(p * 360 / STEP, 1), turning_load_in_lb=round(tq, 2), crank_to_post_gap_in=round(-.25 - (YS + 2.1), 2))
        def pose(d):
            q = {n: (lambda w: turn(w, (0, YS, 0), (1, 0, 0), d)) for n in ('cams', 'drive-dog', 'crank', 'knob')}
            dz = [e * (sin(rad(a + d)) - sin(rad(a))) for a in ang]
            q['shoe'] = lambda w, i: mv(w, 0, 0, dz[i])
            q['slat-a'] = lambda w, i: mv(w, 0, 0, dz[2 * i]); q['slat-b'] = lambda w, i: mv(w, 0, 0, dz[2 * i + 1])
            q['boat'] = lambda w: mv(w, 0, 0, dz[ib]); q['whale-tail'] = lambda w: mv(w, 0, 0, dz[iw])
            return q
        sizes[str(bay)] = P.finish([pose(d) for d in (72, 131, 250)], native=(comp([cr, clf]), hb, 2), bay=bay)
    write('wave-wall', sizes, name='Wave wall', tag='Turn the crank, make the sea.', fit='bolt-on', line='A row of wooden slats that rise and fall in a travelling wave when you turn the crank, with a boat and a whale tail to ride it.',
          material='Plywood, 1/2 in, 5052 aluminum, 1/4 in steel rod and printed PETG', process='CNC cut slats, laser cut and bent aluminum, 3D printed cams',
          changes=['Every cam is the same print. A tongue on each one fits a pocket in the next and sets it 36 degrees on, so the wave builds itself.', 'A round cam under a flat shoe lifts each slat in a true sine curve.'],
          warning='Slats, cams and crank can pinch fingers. The crank stands in front of the right post.',
          notes='Bolts to the inside slots of two posts. The slats drop back by their own weight, so nothing is forced if one is held. Ten slats make one wave. The boat and tail push on to any slat. The cam file shows all the cams in place: print the single cam file 20 times for a 32 in bay and 24 times for a 37 in one. The spare cam in the list is that file. Wax the slats and the slots. The brass or nylon sleeve bearings press into the end plates. Grams are at 25 to 80 percent of solid.')


# ================================================================ infinity mirror
def infinity_mirror():
    sizes = {}; YF = -1.3; s = .09; F2 = YF + s; M2 = F2 + .125; RB = F2 + 1.125        # face back, front mirror back, ring back
    TILT = .12; CM = RB + TILT                          # front of the back mirror
    r_in, r_m, r_out, rb = 7.05, 7.6, 8.35, 7.98
    adj = (90, 210, 330); allb = [30 * i for i in range(12)]
    pt = lambda a, r=rb: (r * cos(rad(a)), r * sin(rad(a)))
    def arc_ring():
        """One sixth of the light ring, middle at 15 degrees. Ends join with a tongue and slot."""
        g = .25                                         # half the gap between arcs, degrees
        sec = lambda r0, r1, a0, a1, y0, y1: PY(circ(0, 0, r1, 16, a0, a1) + circ(0, 0, r0, 16, a0, a1)[::-1], y0, y1)
        w = joins(sec(r_in, r_out, -15 + g, 45 - g, M2 + .004, RB), [sec(r_m + .03, r_out, -15 + g, 45 - g, F2, M2 + .004)])
        c = [sec(r_in - .1, r_in + .09, -16, 46, M2 + .22, M2 + .22 + mm(10.6))]                      # channel for a 10 mm LED strip
        c += [CY(*pt(a), .11, -9, 9) for a in (0, 30)]
        w = cuts(w, c + [sec(7.5, 7.7, -16, -15 + 1.2, M2 + .3, M2 + .8)])                             # slot
        return joins(w, [sec(7.52, 7.68, 45 - g - .5, 45 + .8, M2 + .32, M2 + .78)])                   # tongue
    base = arc_ring()
    for bay in (32, 37):
        P = Part('infinity-mirror', str(bay), -.25); W = bay - 1.12; h = W / 2
        # face: a ship's porthole with tapering wings that bend back beside the posts
        up = [(h - .4, 2.6), (h - 2.2, 3.0), (10.4, 4.4)] if bay == 32 else [(h - .4, 2.6), (h - 2.4, 2.8), (11.6, 3.7)]
        top = up + circ(0, 0, 9.1, 24, 36, 144) + [(-x, z) for x, z in up[::-1]]
        face = PY(top + [(x, -z) for x, z in top[::-1]], YF, F2)
        for q in (1, -1):
            x = q * (h - s / 2)
            face = joins(face, [fold([(x, .65), (x, YF + s / 2), (x - q * 1.2, YF + s / 2)], s, PZ, -2.6, 2.6)])
        bub = [(9.9, .1, .42), (11.0, 1.5, .3), (11.35, -1.2, .52), (12.6, .3, .24), (10.0, -2.3, .24), (12.75, 1.5, .16), (12.8, -1.9, .2), (10.1, 2.6, .2)]
        if bay == 37: bub = [(x + (x - 9.9) * .75, z, r * 1.15) for x, z, r in bub]
        cc = [CY(0, 0, 7.2, -9, 9)] + [CY(*pt(a), .1, -9, 9) for a in allb] + [CX(.25, z, .14, -99, 99) for z in (-1.9, 1.9)] + [CY(q * x, q * z, r, -9, 9) for x, z, r in bub for q in (1, -1)]
        face = cuts(face, cc)
        P.add('face', face, 'al5052-0.09', '#22333b', shared=False, blank_in=[round(W + 2 * (1.95 - unbend(1, s) / 1), 1), 18.2], bends=2, holes_tapped=0, countersinks=0)
        P.add('front-mirror', CY(0, 0, r_m, F2, M2), 'acrylic-0.125', '#9fc3d1', blank_in=[15.2, 15.2], notes='Two-way mirror acrylic')
        ring = comp([rotf(base, 0, 0, 60 * i) for i in range(6)])
        P.add('light-ring-set', ring, 'print-petg', '#33e1c5', fill=.25, solids=6, assembly=True)
        P.add('light-ring-piece', base, 'print-petg', '#33e1c5', fill=.25, shown=False)
        back = CY(0, 0, 7.5, CM, CM + .125)
        lobe = joins(CY(0, 0, 7.7, CM + .125, CM + .215), [CY(*pt(a), .5, CM + .125, CM + .215) for a in adj])
        lobe = cuts(lobe, [CY(*pt(a), .14, -9, 9) for a in adj] + [CY(3.9 * cos(rad(a)), 3.9 * sin(rad(a)), 1.7, -9, 9) for a in range(30, 390, 60)])
        P.add('back-mirror', back, 'acrylic-0.125', '#dfe9ee', blank_in=[15, 15], notes='Mirror acrylic')
        P.add('tilt-plate', lobe, 'al5052-0.09', '#b9bec2', blank_in=[15.7, 15.7], bends=0, holes_tapped=0, countersinks=0, moves=dict(axis=[1, 0, 0], about=[0, round(CM + .17, 3), 0], **{'from': -.7, 'to': .7}))
        def knob(a):
            x, z = pt(a); pts = [(x + (.42 if i % 2 else .36) * cos(pi * i / 12), z + (.42 if i % 2 else .36) * sin(pi * i / 12)) for i in range(24)]
            return cuts(PY(pts, YF - .42, YF - .03), [CY(x, z, .1, -9, 9), CY(x, z, .22, YF - .5, YF - .25)])
        k0 = knob(90); P.add('tilt-knob', k0, 'print-petg', '#ffc531', fill=.6, at=[[pt(a)[0] - pt(90)[0], 0, pt(a)[1] - pt(90)[1]] for a in adj])
        dome = lambda a: cq.Workplane('XY').sphere(.2 * MM).translate((pt(a)[0] * MM, YF * MM, pt(a)[1] * MM)).intersect(B(-99, 99, -9, YF, -99, 99))
        bolts = [joins(dome(a), [CY(*pt(a), .095, YF - .02, RB - .01)]) for a in allb if a not in adj] + [CY(*pt(a), .095, YF - .24, CM + .33) for a in adj]
        P.add('bolts-stand-in', comp(bolts), 'bought', '#d0a84c', solids=12)
        side_bolts(P); P.buy('screw-10-24x1-3/8-button+nut', 9); P.buy('screw-10-24x2', 3); P.buy('insert-10-24-sheet', 3, 'Self-clinching or rivet nut, 10-24, for 0.09 in sheet')
        P.buy('spring-3/8x1/4', 3, 'Compression spring, 3/8 in outside, about 1/2 in long, light, slips over a No. 10 screw'); P.buy('led-strip-5v-10mm-per-ft', 4, 'Addressable LED strip, 5 V, 10 mm wide, 60 LEDs a metre'); P.buy('usb-supply-5v', 1, '5 V 3 A USB supply')
        P.buy('foam-tape-1/8-in', 1, 'Thin soft foam tape, black')
        def tilt(dx, dz): return {n: (lambda w: turn(turn(w, (0, CM + .17, 0), (1, 0, 0), dx), (0, CM + .17, 0), (0, 0, 1), dz)) for n in ('back-mirror', 'tilt-plate')}
        lim = degrees(math.asin((TILT - .02) / 7.7))
        # each round trip turns the image by twice the tilt; the tunnel leaves the frame when the shift reaches the opening
        gap = CM - M2; n = 1; sh = 0
        while True:
            sh = 2 * gap * sum(math.tan(rad(2 * lim * k)) for k in range(1, n + 1))
            if sh > r_in or n > 60: break
            n += 1
        P.extra.update(opening_in=14.1, mirror_gap_in=round(gap, 2), tilt_limit_deg=round(lim, 2), led_strip_in=round(2 * pi * (r_in + .05), 1), rings_seen_before_the_tunnel_bends_out_of_view_at_full_tilt=n, bolt_circle_in=2 * rb)
        sizes[str(bay)] = P.finish([tilt(lim, 0), tilt(-lim, 0), tilt(0, lim)], native=(face, (-1.9, 1.9), 1), bay=bay)
    write('infinity-mirror', sizes, name='Wormhole mirror', tag='Bend the tunnel.', fit='bolt-on', line='A round porthole of light that seems to run back forever. Three knobs tilt the rear mirror, and the tunnel curves away.',
          material='5052 aluminum, 0.090 in, mirror acrylic, 1/8 in, and printed PETG', process='laser cut, 2 bends, painted, with a printed light ring',
          changes=['The rear mirror hangs on three sprung screws, so the tunnel can be bent up, down or sideways.', 'The light ring prints in six equal pieces that hook together.'],
          warning='Low-voltage lights only. Do not look at bright LEDs close up.',
          notes='Bolts to the inside slots of two posts. The front is two-way mirror acrylic, the rear is plain mirror acrylic, both face to face. Nine bolts clamp the face, front mirror and ring. The other three, with yellow knobs, push the rear plate against springs. Glue the rear mirror to its plate with mirror glue. Line the edge of the rear mirror with thin black foam to keep light in. The six ring pieces are one file printed six times: the set file shows them in place. Peel film off the mirrors last. Grams are at 25 percent of solid.')


# ================================================================ zoetrope
def zoetrope():
    P = Part('zoetrope', 'one', 0.); Y = -4.75; Ro, Ri = 4.0, 3.9; HT = 4.3; N = 12; th = .125
    cz = lambda r, z0, z1: CZ(0, Y, r, z0, z1)
    ring = lambda r0, r1, z0, z1: cz(r1, z0, z1).cut(cz(r0, z0 - 1, z1 + 1))
    # drum: floor, wall, scalloped flick ring, hub with a bearing in each end
    fl = [((4.22 + (.07 if i % 2 else -.03)) * cos(pi * i / 36), Y + (4.22 + (.07 if i % 2 else -.03)) * sin(pi * i / 36)) for i in range(72)]
    drum = joins(PZ(fl, 0, .32), [cz(Ro, .3, HT)]).cut(cz(Ri, .14, 9))
    drum = joins(drum, [cz(.56, 0, .95)])
    slots = [turn(B(-mm(1.75), mm(1.75), Y + 3.5, Y + 4.1, 2.25, HT - .28), (0, Y, 0), (0, 0, 1), 360 / N * (i + .5)) for i in range(N)]
    wind = [turn(CZ(0, Y + 1.65, .62, -1, 1), (0, Y, 0), (0, 0, 1), 60 * i) for i in range(6)]
    drum = cuts(drum, slots + wind + [cz(R4_OD / 2 + mm(.05), -.1, R4_W + .004), cz(R4_OD / 2 + mm(.05), .95 - R4_W - .004, 2), cz(.2, -1, 2)])
    # stage: twelve moments of one leap
    prof = [(-.62, -.02), (-.50, .10), (-.32, .19), (-.12, .22), (-.02, .40), (.08, .43), (.10, .22), (.32, .17), (.48, .09), (.62, .06), (.68, -.01), (.52, -.05), (.36, -.09),
            (.18, -.12), (.14, -.27), (.05, -.28), (.02, -.13), (-.22, -.10), (-.44, -.05), (-.60, -.09), (-.80, -.20), (-.76, -.02), (-.86, .14)]
    st = [ring(2.62, 3.72, .16, .28)]; rs = 3.2; tops = []
    for i in range(N):
        s = (i + .5) / N * 2 - 1; hz = 1.28 - .78 * s * s; a = degrees(atan2(-1.56 * s, 1.15)); k = .82
        c, q = cos(rad(a)), sin(rad(a)); d = [(k * (u * c - v * q), hz + .16 + k * (u * q + v * c)) for u, v in prof]; tops.append(max(z for _, z in d))
        # sea: a swell that rolls one step a frame, with a spout of water that carries the dolphin
        L = 2 * pi * rs / N * .94; sea = [(-L / 2, .2)] + [(L / 2, .2)] + [(L / 2 - L * j / 10, .42 + .09 * sin(2 * pi * (j / 10 + i / N))) for j in range(11)]
        stem = [(-.13, .3), (.13, .3), (.055, hz + .16), (-.055, hz + .16)]
        f = [PY(d, -.07, .07), PY(sea, -.07, .07), PY(stem, -.07, .07)]
        f = joins(f[0], f[1:])
        st.append(turn(mv(f, 0, Y + rs, 0), (0, Y, 0), (0, 0, 1), -360 / N * i))
    stage = joins(st[0], st[1:])
    # a colored band that slips over the drum: its wave runs round as the drum turns
    band = ring(4.012, 4.10, .33, 1.95)
    nib = []
    for i in range(12):                                 # scoops cut from the top edge leave twelve curling crests
        nib.append(turn(CY(0, 1.98, .62, Y - 5, Y - 3.6), (0, Y, 0), (0, 0, 1), 30 * i))
        nib.append(turn(CY(.52, .85, .16, Y - 5, Y - 3.6), (0, Y, 0), (0, 0, 1), 30 * i))
    band = cuts(band, nib)
    # bracket: down the post, then out under the drum
    ZA = -.10; leg = fold([(-th / 2, -4.4), (-th / 2, ZA - th / 2), (-1.4, ZA - th / 2)], th, PX, -.95, .95)
    out = [(-.95, -.8), (.95, -.8), (.95, -2.2), (.55, -3.6), (.62, Y)] + [(.62 * cos(rad(a)), Y - .62 * sin(rad(a))) for a in range(15, 180, 15)] + [(-.62, Y), (-.55, -3.6), (-.95, -2.2)]
    arm = joins(leg, [PZ(out, ZA - th, ZA)]).cut(PY([(-1, -4.5), (-1, -4.0), (-.5, -4.5)], -1, 1)).cut(PY([(1, -4.5), (1, -4.0), (.5, -4.5)], -1, 1))
    zs = (-1.2, -3.7)
    arm = cuts(arm, [CY(0, z, .14, -9, 9) for z in zs] + [CZ(0, Y, .129, -9, 9)] + [CZ(0, -2.3, .5, -9, 9), CY(0, -2.45, .55, -9, 9)])
    bolt = [joins(cz(.124, ZA - th - .02, 1.16), [cz(.21, ZA - th - .16, ZA - th - .02), cz(.21, .97, 1.13)])]
    bear = [cz(R4_OD / 2, 0, R4_W).cut(cz(.1255, -1, 1)), cz(R4_OD / 2, .95 - R4_W, .95).cut(cz(.1255, -1, 2)), cz(.19, ZA + .001, -.001).cut(cz(.1255, -1, 1))]
    ax = dict(axis=[0, 0, 1], about=[0, Y, 0], **{'from': 0, 'to': 360})
    P.add('drum', drum, 'print-petg', '#1d2226', fill=.9, moves=ax); P.add('sea-band', band, 'print-petg', '#4fc3d9', fill=.95, moves=ax); P.add('stage', stage, 'print-petg', '#4fc3d9', fill=.8, moves=ax)
    P.add('arm', arm, 'al5052-0.125', '#e4572e', blank_in=[1.9, round(4.4 + .1 + 5.4 - unbend(1, th), 1)], bends=1, holes_tapped=0, countersinks=0)
    P.add('axle-stand-in', comp(bolt + bear), 'bought', '#c8ccd0', solids=4)
    P.buy('bolt-1/4-20x3/8+nut', 2); P.buy('bolt-1/4-20x1-1/2-part-thread', 1, '1/4-20 x 1-1/2 in hex bolt with a plain shank, with lock nut and washers'); P.buy('bearing-r4-2rs', 2, R4)
    # sight line: from a slot, over the near side of the stage, to the far figures
    low, high = 2.25, HT - .28; near, far = Ri - rs, Ri + rs
    def seen(z): return any((lambda zn: zn > max(tops) + .02)(zs_ + (z - zs_) * near / far) for zs_ in (low + (high - low) * j / 20 for j in range(21)))
    P.extra.update(frames=N, slots=N, slot_width_mm=3.5, turns_a_second_for_12_frames=1, figure_top_in=round(max(tops), 2), slot_bottom_in=low, strip_size_in=[round(2 * pi * (Ri - .02), 2), 1.9],
                   far_figures_seen_over_near_ones=bool(seen(.5) and seen(max(tops))), blur_in=round(mm(3.5) * 2, 2), drum_to_post_gap_in=round(-Y - 4.29, 2))
    if not P.extra['far_figures_seen_over_near_ones']: P.fail.append('near figures hide the far ones')
    if max(tops) > low: P.fail.append(f'figures reach the slots {max(tops)}')
    r = P.finish([{n: (lambda a: (lambda w: turn(w, (0, Y, 0), (0, 0, 1), a)))(a) for n in ('drum', 'stage', 'sea-band')} for a in (5, 97, 215)], front_holes=(arm, zs))
    write('zoetrope', {'one': r}, name='Zoetrope', tag='Flick it and the dolphin jumps.', fit='one-post', line='A spinning drum that brings twelve small dolphins to life as one long leap when you look through the slots.',
          material='Printed PETG and 5052 aluminum, 1/8 in', process='3D printed, one laser cut and bent arm',
          changes=['Twelve printed figures, each a twelfth of a leap further on. Lift the ring out and a paper strip fits the same drum.'], warning='Turning pictures flicker. That can trouble people with light-sensitive epilepsy.',
          notes='Bolts to the front slot of one post with two bolts. Set it a little below eye height and look down through the near slots at the far side. One turn a second gives twelve pictures a second. Flick the ribbed ring at the base. Print the drum black. Paint the dolphins a pale color for more contrast. Paper strips are 24.4 by 1.9 in with twelve pictures 2.03 in wide, taped into a loop. Put a lamp above it. The drum is 9 in across, so leave room beside the post. Grams are at 80 to 90 percent of solid, because the walls are thin.')


# ================================================================ light loom
def light_loom():
    sizes = {}; ZB, ZT = 0., 16.; n = 10; CL = 7.5; YB = -.25; SHIFT = 2.5
    # slot places along one comb: bunched and open by turns
    places = lambda c: [((i + .5 - c * n * sin(2 * pi * (i + .5) / n) / (2 * pi)) / n - .5) * CL for i in range(n)]
    ENDS, MID = places(.42), places(-.42)               # two prints: slots bunched at the ends, or in the middle
    kind = {('top', False): MID, ('bottom', False): ENDS, ('top', True): ENDS, ('bottom', True): MID}
    def comb(x0, up, back):
        """Bolts flat to the bar. The shelf edge has a keyhole slot for each cord. The lower combs are the upper ones turned over."""
        sx = kind['bottom' if up else 'top', back]
        w = joins(B(-CL / 2 + .01, CL / 2 - .01, YB - .2, YB, -.65, .42), [B(-CL / 2 + .01, CL / 2 - .01, YB - .62, YB - .15, -.65, -.35)])
        w = cuts(w, [B(x - .064, x + .064, YB - 1, YB - .42, -1, 0) for x in sx] + [CZ(x, YB - .42, .088, -1, 0) for x in sx] + [CY(q * 2.6, 0, .14, -9, 9) for q in (1, -1)] +
                 [PY([(q * CL / 2 + a, .42 + b) for a, b in ((-.5 * q, .1), (.1 * q, .1), (.1 * q, -.4))], -9, 9) for q in (1, -1)])
        if up: w = turn(w, (0, 0, 0), (0, 1, 0), 180)
        if back: w = turn(w, (0, .25, 0), (0, 0, 1), 180)
        return mv(w, x0, 0, 0)
    for bay, k in ((32, 3), (37, 4)):
        P = Part('light-loom', str(bay), -.25); L = bay - 1; xc = [(i - (k - 1) / 2) * CL for i in range(k)]
        bar = mv(t.post(0, 0, L, 0).rotate((0, 0, 0), (0, 1, 0), 90), -L / 2, -.25, 0)
        P.add('bar', bar, 'bar-1010', '#c8ccd0', at=[[0, 0, ZB], [0, 0, ZT]], shared=False, length_in=L)
        cb = {}
        for lvl, z, up in (('bottom', ZB, True), ('top', ZT, False)):
            for back in (False, True):
                name = lvl + ('-rear' if back else '-front') + '-comb'; s = 0 if lvl == 'bottom' else (-SHIFT if back else SHIFT)
                c = mv(comb(0, up, back), 0, 0, z); cb[name] = c
                kw = dict(moves=dict(slide=[-2 * s, 0, 0])) if s else {}
                P.add(name, c, 'print-petg', '#f7f3e3' if back else '#2b2f33', fill=.4, at=[[x + s, 0, 0] for x in xc], shared=True, **kw) if not s else \
                    P.add(name, mv(c, xc[0] + s), 'print-petg', '#f7f3e3' if back else '#2b2f33', fill=.4, at=[[x - xc[0], 0, 0] for x in xc], shared=False, **kw)
        def cords(back, s):
            y = (YB - .42) if not back else (.5 - (YB - .42)); r = .0625; out = []; lz, uz = ZB + .35, ZT - .35; sg = 1
            low = sorted(x + q for x in xc for q in kind['bottom', back])
            top = sorted(x + s + q for x in xc for q in kind['top', back])
            for i, (a, b) in enumerate(zip(low, top)):
                A, Bq = (a, y, lz + .30), (b, y, uz - .30)
                pts = [(a, y, lz - .07), A, Bq, (b, y, uz + .07)]
                out.append(joins(rod3(pts[0], pts[1], r), [rod3(pts[1], pts[2], r), rod3(pts[2], pts[3], r)] + [cq.Workplane('XY').sphere(r * MM).translate(tuple(v * MM for v in q)) for q in (A, Bq)]))
            return out, low, top
        fr, lo, tp = cords(False, SHIFT); bk, lo2, tp2 = cords(True, -SHIFT)
        P.add('front-cords-stand-in', comp(fr), 'bought', '#ff4f79', solids=len(fr), shared=False); P.add('rear-cords-stand-in', comp(bk), 'bought', '#27c2c9', solids=len(bk), shared=False)
        # light hood on top of the lower bar: hides the strip from the room and throws it at the wall through the rear cords
        tl = CL * k - 1; s = .09
        hood = fold([(.68, .5 + s / 2), (-.17, .5 + s / 2), (-.17, 1.25), (.09, 1.51)], s, PX, -tl / 2, tl / 2)
        hx = [-(tl / 2 - 2), 0, tl / 2 - 2]
        hood = cuts(hood, [CZ(x, .25, .14, -9, 1) for x in hx])
        P.add('light-hood', hood, 'al5052-0.09', '#22333b', shared=False, blank_in=[round(tl, 1), round(.9 + .8 + .4 - unbend(1.5, s), 2)], bends=2, holes_tapped=0, countersinks=0)
        P.buy('corner-bracket-10s', 8); P.buy('bolt-1/4-20x1/2+nut', 8 * k); P.buy('bolt-1/4-20x3/8+nut', 3)
        for q, nm in ((bk, 'rear'), (fr, 'front')): P.buy('shock-cord-1/8-' + nm, 1, f'Elastic shock cord, 1/8 in, bright color, about {round(len(q) * (ZT - 1 + .9) / 12 * 1.02)} ft')
        P.buy('led-strip-5v-per-ft', math.ceil(tl / 12), 'LED strip, 5 V, dimmable, up to 10 mm wide'); P.buy('usb-supply-5v', 1, '5 V USB supply')
        H = ZT - ZB - .7; ln = lambda a, b: hypot(H, b - a); mid = [ln(a, b - s_) for a, b, s_ in [(x, y_, SHIFT) for x, y_ in zip(lo, tp)]]; far = [ln(a, b) for a, b in zip(lo, tp)]
        crossings = sum((a - c) * (b - d) < 0 for a, b in zip(lo, tp) for c, d in zip(lo2, tp2))
        travel = (L - CL * k) / 2
        P.extra.update(cords=len(fr) + len(bk), closest_cords_in=round(min(b - a for a, b in zip(lo, lo[1:])), 2), slide_each_way_in=round(travel, 2), longest_cord_stretch_percent=round((max(hypot(H, b - a + travel - SHIFT) for a, b in zip(lo, tp)) / min(mid) - 1) * 100, 1),
                       crossings_seen_from_the_front=crossings, rear_comb_to_wall_in=round(1.45 - (.5 - (YB - .62)), 2), slot_in=.128, cord_in=.125)
        # cords do not cross within a layer
        if any(b <= a for r in (lo, tp, lo2, tp2) for a, b in zip(r, r[1:])): P.fail.append('cords out of order')
        # end brackets: 1 x 1 in legs above and below each bar end, on the side slot
        own = comp([mv(bar, 0, 0, ZB), mv(bar, 0, 0, ZT)])
        lim = travel - SHIFT
        poses = [{'top-front-comb': (lambda d: (lambda w: mv(w, d)))(d), 'top-rear-comb': (lambda d: (lambda w: mv(w, -d)))(d)} for d in (lim, -SHIFT, -SHIFT - travel)]
        for ps in poses:                                # the cords follow, so leave them out of these poses
            ps['front-cords-stand-in'] = ps['rear-cords-stand-in'] = lambda w: mv(w, 0, 500)
        sizes[str(bay)] = P.finish(poses, bay=bay); P.extra['width'] = L
        sizes[str(bay)]['check'].update(width=L, post_overlap_in3=0.0, held_by='4 corner brackets on each bar, in the side slots')
    write('light-loom', sizes, name='Light loom', tag='Slide the top, shift the pattern.', fit='bolt-on', line='Two layers of bright cord, strung in fans and hourglasses, that ripple as you walk past and throw striped shadows on the wall behind.',
          material='T-slot bar, printed PETG combs, elastic cord and 5052 aluminum, 0.090 in', process='bar cut to length, 3D printed, one bent light hood',
          changes=['The two layers lean opposite ways, so diamonds seem to run across as you move.', 'The top combs slide in the bar. Move them and the whole pattern changes. The cord is elastic, so it stays tight.'],
          warning='Elastic cord can snap back while you string it. Wear glasses. Keep the cord ends away from small children and pets.',
          notes='Two level bars fit between the posts, 16 in apart, on corner brackets. The combs are two prints. Front top and rear bottom are one; front bottom and rear top are the other. They are saved four times to show where each one goes. Lace each layer with one long cord: up through a slot, along the back of the comb, down through the next, and knot both ends. A slightly loose lace is best, about 5 percent stretch. The light strip sticks inside the hood and points at the wall. Loosen the comb bolts to slide them. Grams are at 40 percent of solid.')


# ================================================================ sand swinger
def sand_swinger():
    sizes = {}; YC = -6.2; ZBAR = 24.; H = ZBAR - .5 - .35; s = .09     # H: bar's underside to the sand (sand top at z = 0.35 + s)
    SAND = s + .35; HB = ZBAR - .5 - .30                                  # cord leaves the cleats 0.30 below the bar
    COM = 3.85; L1 = HB - COM; L2 = L1 * 9 / 16; ZJ = COM + L2; SP = 4.5  # 4:3 beat. V spread SP each side
    AX, AY = 5.6, 3.7                                                     # largest stroke at the sand, each way
    c0 = lambda r, z0, z1: CZ(0, YC, r, z0, z1)
    rev = lambda pts: cq.Workplane('XZ').polyline(_pts(pts)).close().revolve(360, (0, 0, 0), (0, 1, 0)).translate((0, YC * MM, 0))
    ZE = 4.35                                                             # balloon's widest line, where the halves join
    # balloon: outer line as (r, z)
    lo = [(.62, 2.35), (.80, 2.62), (1.08, 3.05), (1.34, 3.52), (1.52, 3.95), (1.58, ZE)]
    hi = [(1.58, ZE), (1.54, 4.68), (1.40, 5.05), (1.16, 5.40), (.82, 5.67), (.42, 5.84), (.24, 5.90)]
    q = .10; tr, tb = .27, .145                                           # wall, guide tube outside and bore radius (rod 0.25 in)
    lower = joins(rev([(tb, 1.55), (.55, 1.55), (.62, 1.62), (.62, 2.10), (.52, 2.16), (.52, 2.30)] + lo + [(tb, ZE)]), [])
    lower = cuts(lower, [rev([(tr, 2.62), (.66, 2.62)] + [(r - q, z) for r, z in lo[2:]] + [(1.58 - q, ZE + .01), (tr, ZE + .01)])])
    lower = cuts(lower, [turn(B(-.09, .09, YC + .54, YC + .7, 1.70, 2.02), (0, YC, 0), (0, 0, 1), 45 * i) for i in range(8)])      # basket weave
    upper = rev(hi + [(0, 5.90), (0, ZE)])
    upper = cuts(upper, [rev([(tr, ZE - .01), (1.58 - q, ZE - .01)] + [(r - q * 1.1, z - .03) for r, z in hi[1:4]] + [(.55, 5.48), (tr, 5.22)]), rev([(0, ZE - .01), (tb, ZE - .01), (tb, 5.25), (0, 5.4)]),
                         rod3((-.8, YC, 5.72), (.8, YC, 5.72), .07), c0(.09, 5.72, 6.2)])
    # raised gores, so it reads as a balloon
    gore = [turn(PX([(YC + (r + .03), z) for r, z in lo[1:] + hi[1:5]] + [(YC + r - .05, z) for r, z in (lo[1:] + hi[1:5])[::-1]], -.035, .035), (0, YC, 0), (0, 0, 1), 45 * i + 22.5) for i in range(8)]
    half = lambda w, a, b: joins(w, [g.intersect(B(-9, 9, -20, 9, a, b)) for g in gore])
    lower, upper = half(lower, 0, ZE), half(upper, ZE, 9)
    jr = CZ(0, YC, 1.42, ZE - .2, ZE + .2).cut(CZ(0, YC, 1.28, 0, 9))
    TIP = SAND - .15; RL = 4.75
    sty = joins(c0(.125, TIP + .12, TIP + RL), [cq.Workplane(obj=cq.Solid.makeCone(.02 * MM, .125 * MM, .12 * MM, cq.Vector(0, YC * MM, TIP * MM), cq.Vector(0, 0, 1)))])
    # shot: fills the lower half to 0.25 in under the joint
    shot_in3 = t.volume(rev([(tr, 2.62), (.66, 2.62)] + [(r - q, z) for r, z in lo[2:]] + [(tr, ZE)])); lb = shot_in3 * .16
    # reach: rod slides out along the leaning balloon until it meets the sand
    def reach(x, y):
        """Sideways lean, fore-aft lean (deg) and how far the rod must slide out, for a tip at (x, y) from the middle."""
        f = atan2(y, HB - SAND); d = (HB - SAND) / cos(f) - (HB - ZJ); th = math.atan2(x, d)
        return degrees(th), degrees(f), d / cos(th) - (ZJ - SAND)
    ex = max(reach(AX * cos(a), AY * sin(a))[2] for a in (i * pi / 40 for i in range(80))); left = (TIP + RL - ex) - 1.55
    def swing(x, y):
        a, f, out = reach(x, y)
        def bob(w): return turn(turn(w, (0, YC, ZJ), (0, -1, 0), a), (0, YC, HB), (1, 0, 0), f)
        ps = {n: bob for n in ('balloon-top', 'balloon-bottom', 'joint-ring')}
        ps['stylus'] = lambda w: bob(mv(w, 0, 0, -out)); ps['cords-stand-in'] = lambda w: mv(w, 0, 0, 500); ps['beat-bead'] = lambda w: turn(w, (0, YC, HB), (1, 0, 0), f)
        ps['sand-stand-in'] = lambda w: mv(w, 0, 0, -500)       # the point is meant to be in the sand
        return ps
    for bay in (32, 37):
        P = Part('sand-swinger', str(bay), -.25); W = bay - 1.12; h = W / 2; hi_ = h - s
        y0, y1 = -11.25, -1.15
        pan = fold([(y0 + s / 2, 1.05), (y0 + s / 2, s / 2), (y1 - s / 2, s / 2), (y1 - s / 2, 1.05)], s, PX, -h + .3, h - .3)
        ends = fold([(-h + s / 2, 4.6), (-h + s / 2, s / 2), (h - s / 2, s / 2), (h - s / 2, 4.6)], s, PY, y0 + .2, y1 - .2)
        keep = PX([(y0 + .2, -1), (y0 + .2, 1.05), (-9.6, 1.45), (-5.2, 2.3), (-3.0, 3.7), (-2.2, 4.0), (y1 - .2, 4.0), (y1 - .2, -1)], -99, 99)
        pan = joins(pan, [ends.intersect(keep)] + [PX([(-1.6, .35), (-1.6, 4.0), (.4, 4.0), (.65, 3.75), (.65, .6), (.4, .35)], *sorted((k * h, k * hi_))) for k in (1, -1)])
        hp = (1.0, 3.4)
        pan = cuts(pan, [CX(.25, z, .14, -99, 99) for z in hp])
        P.add('tray', pan, 'al5052-0.09', '#22333b', shared=False, blank_in=[round(W + 8 - 2 * unbend(1, s), 1), round(-y0 + .65 + 1.0, 1)], bends=4, holes_tapped=0, countersinks=0)
        # rim: a loose board with the sand opening, and small holes for the scenery
        n = 48; opn = [(math.copysign(abs(cos(2 * pi * i / n)) ** (2 / 3.2), cos(2 * pi * i / n)) * 6.6, YC + math.copysign(abs(sin(2 * pi * i / n)) ** (2 / 3.2), sin(2 * pi * i / n)) * 4.45) for i in range(n)]
        rim = PZ([(-hi_ + .1, y0 + .25), (hi_ - .1, y0 + .25), (hi_ - .1, y1 - .25), (-hi_ + .1, y1 - .25)], s, s + .5)
        plants = [(h - 3.2, -3.2, 1.), (-h + 3.6, -9.0, .75), (h - 5.2, -8.9, .6)]; pegs = [(x, y) for x, y, _ in plants]
        rim = cuts(rim, [PZ(opn, -1, 2)] + [CZ(x, y, .135, s + .1, 2) for x, y in pegs] + [B(-h + 1.5, -h + 2.2, -6.9, -2.1, s + .15, 2)])
        P.add('rim', rim, 'plywood-0.5', '#e2c79a', shared=False, blank_in=[round(W - .26, 1), 9.6])
        def cactus(x, y, k):
            z = s + .5; g = lambda a, b, r, c, d: CZ(x + a * k, y + b * k, r * k, z + c * k, z + d * k)
            c = lambda a0, z0, r: cq.Workplane('XY').sphere(r * k * MM).translate(((x + a0 * k) * MM, y * MM, (z + z0 * k) * MM))
            w = joins(g(0, 0, .3, 0, 2.3), [c(0, 2.3, .3), rod3((x, y, z + .75 * k), (x + .72 * k, y, z + 1.2 * k), .17 * k), g(.72, 0, .19, 1.2, 1.9), c(.72, 1.9, .19), c(.72, 1.2, .19),
                                            rod3((x, y, z + 1.05 * k), (x - .66 * k, y, z + 1.45 * k), .15 * k), g(-.66, 0, .17, 1.45, 2.0), c(-.66, 2.0, .17), c(-.66, 1.45, .17), g(0, 0, .55, 0, .14), CZ(x, y, .125, z - .35, z + .05)])
            return w
        P.add('cacti', comp([cactus(*v) for v in plants]), 'print-petg', '#5d9b57', fill=.2, solids=3, assembly=True, shared=False)
        # rake: wipes the sand flat with one edge and combs lines with the other; parks in the slot in the rim
        rk = [(-6.85, 0), (-6.85, 1.0)] + [(-2.15, 1.0), (-2.15, 0)]; teeth = [PX([(-6.6 + .5 * i + d, z) for d, z in ((-.13, .75), (.13, .75), (.13, 1.2), (-.13, 1.2))], -h + 1.0, -h + 2.6) for i in range(9)]
        rake = cuts(PX([(-6.85, s + .2), (-2.15, s + .2), (-2.15, s + 1.75), (-6.85, s + 1.75)], -h + 1.72, -h + 1.98), [PX([(-6.7 + .45 * i, s + 1.3), (-6.45 + .45 * i, s + 1.3), (-6.52 + .45 * i, s + 1.8), (-6.63 + .45 * i, s + 1.8)], -99, 99) for i in range(10)])
        P.add('rake', rake, 'print-petg', '#e4572e', fill=.6, shared=False)
        # overhead: two flat arms and a bar between them
        ae = [(.65, 24.9), (-1.6, 24.9), (-6.0, 24.75), (-6.75, 24.5), (-6.95, 24.0), (-6.75, 23.5), (-6.2, 23.3), (-4.6, 23.0), (-2.4, 22.0), (-1.0, 20.7), (-.1, 20.2), (.65, 20.2)]; ha = (20.9, 24.2)
        arm = cuts(PX(ae, h - .125, h), [CX(.25, z, .14, -99, 99) for z in ha] + [CX(YC, ZBAR, .14, -99, 99), CX(-1.55, 23.2, .85, -99, 99), CX(-3.6, 23.9, .5, -99, 99), CX(-4.9, 24.05, .3, -99, 99)])
        P.add('arm', arm, 'al5052-0.125', '#b9bec2', at=[[0, 0, 0], [-(W - .125), 0, 0]], shared=False, blank_in=[7.6, 4.7], bends=0, holes_tapped=0, countersinks=0)
        BL = W - .25 - .01; bar = mv(t.post(0, 0, BL, 0).rotate((0, 0, 0), (0, 1, 0), 90), -BL / 2, YC - .5, ZBAR)
        core = [CX(YC, ZBAR, .1, *sorted((k * BL / 2, k * (BL / 2 - .7)))) for k in (1, -1)]
        P.add('bar', cuts(bar, core), 'bar-1010', '#c8ccd0', shared=False, length_in=round(BL, 2), holes_tapped=2)
        def cleat(x): return cuts(joins(B(x - .6, x + .6, YC - .4, YC + .4, ZBAR - .7, ZBAR - .5), [B(x - .6, x - .2, YC - .3, YC + .3, ZBAR - .95, ZBAR - .7)] if x < 0 else [B(x + .2, x + .6, YC - .3, YC + .3, ZBAR - .95, ZBAR - .7)]),
                                  [CZ(x + (.2 if x < 0 else -.2), YC, .14, 0, 99), CX(YC, ZBAR - .8, .065, -99, 99)])
        P.add('cord-cleats', comp([cleat(SP), cleat(-SP)]), 'print-petg', '#e4572e', fill=.6, solids=2, assembly=True)
        bead = joins(cq.Workplane('XY').sphere(.36 * MM).translate((0, YC * MM, ZJ * MM)), [])
        # two leaning holes meet at the bottom of the bead
        an = lambda k: (k * (SP - .4), YC, ZBAR - .8)
        bead = cuts(bead, [rod3((0, YC, ZJ - .12), an(k), .075) for k in (1, -1)] + [c0(.08, ZJ - 1, ZJ), B(-1, 1, YC - 1, YC + 1, ZJ - 1, ZJ - .29)])
        P.add('beat-bead', bead, 'print-petg', '#ffc531', fill=1.)
        P.add('balloon-top', upper, 'print-petg', '#e4572e', fill=.95, moves=dict(axis=[0, 1, 0], about=[0, YC, round(ZJ, 3)], **{'from': -round(reach(AX, 0)[0], 1), 'to': round(reach(AX, 0)[0], 1)}))
        P.add('balloon-bottom', lower, 'print-petg', '#f7f3e3', fill=.95, moves=P.p[-1]['f']['moves']); P.add('joint-ring', jr, 'print-petg', '#f7f3e3', fill=.95, moves=P.p[-1]['f']['moves'])
        P.add('stylus', sty, 'rod-steel-0.25', '#c8ccd0', length_in=RL, moves=P.p[-1]['f']['moves'])
        cd = [rod3((0, YC, ZJ - .12), an(k), .035) for k in (1, -1)] + [rod3((0, YC, 5.92), (0, YC, ZJ - .11), .035)]
        P.add('cords-stand-in', joins(cd[0], cd[1:]), 'bought', '#3a3a3a')
        sand = PZ([(x * .985, YC + (y - YC) * .985) for x, y in opn], s + .005, SAND).cut(c0(.14, 0, 9))
        # one full 4 to 3 figure, dying away, scratched in the stand-in sand
        tr_ = [(5.5 * (1 - .10 * u) * sin(2 * pi * 4 * u + .35), YC + 3.6 * (1 - .10 * u) * sin(2 * pi * 3 * u)) for u in (i / 92 for i in range(93))]
        def quad(a, b):
            d = hypot(b[0] - a[0], b[1] - a[1]); ex_, ey_ = (b[0] - a[0]) / d * .05, (b[1] - a[1]) / d * .05
            return PZ([(a[0] - ex_ - ey_, a[1] - ey_ + ex_), (a[0] - ex_ + ey_, a[1] - ey_ - ex_), (b[0] + ex_ + ey_, b[1] + ey_ - ex_), (b[0] + ex_ - ey_, b[1] + ey_ + ex_)], SAND - .05, SAND + .1)
        sand = cuts(sand, [quad(a, b) for a, b in zip(tr_, tr_[1:])])
        P.add('sand-stand-in', sand, 'bought', '#fff3d6', solids=sand.solids().size())
        side_bolts(P, 8); P.buy('bolt-1/4-20x3/4', 2); P.buy('bolt-1/4-20x1/2+nut', 2)
        P.buy('cord-braided-1/16', 1, 'Braided low-stretch cord, 1/16 in, 6 ft'); P.buy('sand-fine-white', 1, f'Fine dry craft or zen-garden sand, about {t.volume(sand) * .055:.1f} lb')
        P.buy('steel-shot', 1, f'Steel shot or BBs, about {lb:.1f} lb, to fill the lower half of the balloon'); P.buy('o-ring-1/4', 1, 'Rubber O-ring, 1/4 in inside, as the stop on the rod'); P.buy('foam-tape-1/8-in', 1, 'Thin foam tape to seal under the rim')
        bobb = [t.bounds(swing(x, y)['balloon-bottom'](lower)) for x, y in ((0, AY), (0, -AY))] + [t.bounds(swing(x, y)['balloon-top'](upper)) for x, y in ((0, AY), (0, -AY))]
        back = max(b[3] for b in bobb); fr = min(b[2] for b in bobb)
        P.extra.update(beat='4 swings across to 3 front to back', cord_lengths_in=[round(L1, 2), round(L2, 2)], bead_height_for_3_to_2_in=round(COM + L1 * 4 / 9, 2), bead_height_for_4_to_3_in=round(ZJ, 2), bead_height_for_5_to_4_in=round(COM + L1 * 16 / 25, 2),
                       stroke_at_the_sand_in=[2 * AX, 2 * AY], lean_deg=[round(reach(AX, 0)[0], 1), round(reach(0, AY)[1], 1)], rod_slide_needed_in=round(ex, 2), rod_left_in_guide_in=round(left, 2),
                       balloon_back_in_front_of_post_face_in=round(-.25 - back, 2), balloon_front_from_wall_in=round(1.45 - fr, 2), shot_lb=round(lb, 2), seconds_a_swing=[round(2 * pi * math.sqrt(v / 386.1), 2) for v in (L1, L2)])
        if back > -.3: P.fail.append('balloon swings into the post line')
        if left < .8: P.fail.append(f'rod leaves its guide {left}')
        sizes[str(bay)] = P.finish([swing(*v) for v in ((AX, 0), (-AX, 0), (0, AY), (0, -AY), (AX * .75, AY * .75), (-AX * .75, -AY * .75))], native=(joins(pan, []) if bay else None, hp, 1), bay=bay)
        sizes[str(bay)]['front_from_wall_in'] = round(1.45 - min(fr, y0), 2)
        a2 = t.check_native(comp([mv(arm, 0), mv(arm, -(W - .125))]), bay, ha, solids=2)
        if not a2['ok']: sizes[str(bay)]['check'].update(ok=False, failed=['arm bolts'])
    write('sand-swinger', sizes, name='Sand swinger', tag='A balloon that signs its name in the desert.', fit='bolt-on', line='A small hot-air balloon swings over a tray of sand and draws looping patterns with the rod under its basket.',
          material='5052 aluminum, plywood, 1/2 in, T-slot bar and printed PETG', process='laser cut and bent tray, CNC cut rim, 3D printed balloon and scenery',
          changes=['The cord hangs in a V, so the balloon swings faster across than front to back. Slide the bead to change the beat and the pattern.', 'The rod slides freely in the balloon, so its tip stays in the sand as the balloon rises.'],
          warning='The front of the tray is 12.7 in from the wall and full of sand. Fix the wall unit so it cannot tip. The swinging balloon weighs about a pound and the rod under it has a point: keep faces clear. Sand and steel shot are not for small children or pets to eat.',
          notes='Tray and arms bolt to the inside slots of two posts, about 25 in tall in all. Everything that swings stays in front of the posts. Bead heights above the tray floor are in the checks for 3 to 2, 4 to 3 and 5 to 4 beats. Pull the balloon to a corner and let go. Keep strokes inside the opening. Nothing stops a hard push, so be gentle. Tape foam under the rim and fill the opening with 3/8 in of fine dry sand. The rake wipes it flat with one edge and combs lines with the other. Glue the balloon halves over the joint ring, then pour in the shot through the open lower half first. The bar needs a 1/4-20 thread tapped in each end. The number of loops drawn depends on the sand: this has not been tried. Grams are at 20 to 95 percent of solid.')


ALL = dict(zip(('gear-clock', 'orrery', 'wave-wall', 'infinity-mirror', 'zoetrope', 'light-loom', 'sand-swinger'), (gear_clock, orrery, wave_wall, infinity_mirror, zoetrope, light_loom, sand_swinger)))
if __name__ == '__main__':
    for k in (sys.argv[1:] or ALL): ALL[k]()
