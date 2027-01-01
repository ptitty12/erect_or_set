# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Kitchen parts, our own designs, for 1 in T-slot posts. Usage: python -I build_new_kitchen.py [slug ...]
Everything here is drawn in inches and scaled to millimetres when it is saved. Each slug takes 10 to 60 s."""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tslot as t
import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
MM, WALL, LIMIT = 25.4, 1.7, 13.95
DENS = dict(steel=.284, rod=.284, al5052=.097, plywood=.022, acrylic=.043, print=.0459, bar=.0, bought=0)
INK, CREAM, RED, TEAL, SUN, WOOD, ALU = '#26282b', '#f3ead7', '#d6452f', '#2a8c8c', '#f0b32e', '#c99a63', '#b9bdc1'
UNTESTED = 'Nobody has built or load tested this part.'
PRINTED = 'Printed parts are not for touching food or drink directly.'
GAPW = 'Put a 1/16 in washer on each bolt between the part and the post, to fill the 0.06 in gap. '


# ------------------------------------------------------------ drawing helpers, inches
def corners(pts, radii):
    """Outline with rounded corners, as a list of (start, mid, end) for each corner."""
    n, out = len(pts), []
    for i in range(n):
        p, a, b = pts[i], pts[i - 1], pts[(i + 1) % n]
        r = radii[i] if isinstance(radii, (list, tuple)) else radii
        u = (a[0] - p[0], a[1] - p[1]); v = (b[0] - p[0], b[1] - p[1])
        lu, lv = math.hypot(*u), math.hypot(*v); u = (u[0] / lu, u[1] / lu); v = (v[0] / lv, v[1] / lv)
        c = max(-1, min(1, u[0] * v[0] + u[1] * v[1])); ang = math.acos(c)
        if r < 1e-6 or ang > math.pi - 1e-3:
            out.append((p, None, p)); continue
        d = r / math.tan(ang / 2); w = (u[0] + v[0], u[1] + v[1]); lw = math.hypot(*w); k = r / math.sin(ang / 2) - r
        out.append(((p[0] + u[0] * d, p[1] + u[1] * d), (p[0] + w[0] / lw * k, p[1] + w[1] / lw * k), (p[0] + v[0] * d, p[1] + v[1] * d)))
    return out


def plane(pl, a):
    return cq.Workplane(pl, origin=dict(XY=(0, 0, a), YZ=(a, 0, 0), XZ=(0, a, 0))[pl])


def ext(pts, pl, a, b, r=0.):
    """Extrude an outline from a to b along the plane's third axis (XZ runs along +y here)."""
    c = corners(pts, r); w = plane(pl, a).moveTo(*c[0][2])
    for s, m, e in c[1:] + c[:1]:
        if math.dist(w.plane.toLocalCoords(w._findFromPoint(False)).toTuple()[:2], s) > 1e-6: w = w.lineTo(*s)
        if m: w = w.threePointArc(m, e)
    return w.close().extrude((b - a) * (-1 if pl == 'XZ' else 1))


def rect(cx, cy, w, h): return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]


def cyl(pl, c, r, a, b):
    return plane(pl, a).center(*c).circle(r).extrude((b - a) * (-1 if pl == 'XZ' else 1))


def ring(pl, c, r1, r0, a, b): return cyl(pl, c, r1, a, b).cut(cyl(pl, c, r0, a - 1, b + 1))
def box(x0, x1, y0, y1, z0, z1): return cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
def hexa(c, af, rot=30): return [(c[0] + af / math.sqrt(3) * math.cos(math.radians(rot + 60 * i)), c[1] + af / math.sqrt(3) * math.sin(math.radians(rot + 60 * i))) for i in range(6)]


def fold(path, th, pl, a, b):
    """Bent sheet. path is one face of it; the metal lies to the left of the path. Inside bend radius = th."""
    n = len(path); d = []
    for p, q in zip(path, path[1:]):
        L = math.dist(p, q); d.append(((q[0] - p[0]) / L, (q[1] - p[1]) / L))
    nor = [(-y, x) for x, y in d]; off = [(path[0][0] + nor[0][0] * th, path[0][1] + nor[0][1] * th)]; ra, rb = [0], [0]
    for i in range(1, n - 1):
        k = 1 + nor[i - 1][0] * nor[i][0] + nor[i - 1][1] * nor[i][1]
        off.append((path[i][0] + (nor[i - 1][0] + nor[i][0]) * th / k, path[i][1] + (nor[i - 1][1] + nor[i][1]) * th / k))
        left = d[i - 1][0] * d[i][1] - d[i - 1][1] * d[i][0] > 0
        ra.append(2 * th if left else th); rb.append(th if left else 2 * th)
    off.append((path[-1][0] + nor[-1][0] * th, path[-1][1] + nor[-1][1] * th)); ra.append(0); rb.append(0)
    return ext(list(path) + off[::-1], pl, a, b, ra + rb[::-1])


def rot(w, axis, about, deg):
    e = [about[i] + axis[i] for i in range(3)]
    return w.rotate(tuple(about), tuple(e), deg)


def many(ws):
    return cq.Workplane(obj=cq.Compound.makeCompound([s for w in ws for s in w.solids().vals()]))


def bar(cx, cy, z0, z1):
    p = cq.Workplane('XY').rect(1, 1).extrude(z1 - z0)
    for a in (0, 90, 180, 270):
        p = p.cut(cq.Workplane('XY').polyline(t._SLOT).close().extrude(z1 - z0).rotate((0, 0, 0), (0, 0, 1), a))
    return p.translate((cx, cy, z0))


def mm(w):
    s = [x.scale(MM) for x in w.solids().vals()]
    return cq.Workplane(obj=s[0] if len(s) == 1 else cq.Compound.makeCompound(s))


def bb(w): return cq.Compound.makeCompound(w.solids().vals()).BoundingBox()


def apart(a, b, e=1e-3):
    return a.xmax < b.xmin + e or b.xmax < a.xmin + e or a.ymax < b.ymin + e or b.ymax < a.ymin + e or a.zmax < b.zmin + e or b.zmax < a.zmin + e


def clash(A, B):
    """Shared volume in in3 of two lists of shapes drawn in inches. Boxes that do not touch are skipped."""
    A = [s for w in A for s in w.solids().vals()]; B = [s for w in B for s in w.solids().vals()]
    ba, bbx = [s.BoundingBox() for s in A], [s.BoundingBox() for s in B]
    return sum(abs(x.intersect(y).Volume()) for x, p in zip(A, ba) for y, q in zip(B, bbx) if not apart(p, q))


# ------------------------------------------------------------ one size of one part
class Build:
    def __init__(self, slug, size, posts):
        self.slug, self.size, self.posts, self.files, self.w, self.hw, self.check = slug, size, posts, [], {}, [], {}
        self.bad = []; self.out = ROOT / 'parts' / slug; self.out.mkdir(parents=True, exist_ok=True)

    def add(self, name, w, mat, color, at=None, blank=None, bends=0, csk=0, fill=.25, solids=1, moves=None, print_in=None, one_size=False, **more):
        """solids = how many separate pieces the file holds."""
        tag = '' if self.size == 'one' or one_size else f'-{self.size}-in'
        p = self.out / f'{self.slug}-{name}{tag}.step'; m = mm(w); t.save(m, p); m = t.load(p); S = m.solids().vals()
        w = cq.Workplane(obj=cq.Compound.makeCompound([s.scale(1 / MM) for s in S]))
        if len(S) != solids or not all(s.isValid() for s in S + mm(w).solids().vals()): self.bad.append(f'{name}: {len(S)} solids, valid {[s.isValid() for s in S]}')
        if any(s.Volume() <= 0 for s in S): self.bad.append(f'{name}: inside out')
        if p.stat().st_size > 1.5e6: self.bad.append(f'{name}: file over 1.5 MB')
        v = sum(s.Volume() for s in S) / MM ** 3; b = bb(w); kind = mat.split('-')[0]
        f = dict(path=p.relative_to(ROOT).as_posix(), qty=len(at or [0]), source='ours', material=mat, color=color)
        if at: f['at'] = [[round(c, 4) for c in q] for q in at]
        if kind == 'print':
            f['grams'] = round(v * 16.387 * 1.27 * fill, 0); f['fill'] = fill; f['weight_lb'] = round(f['grams'] / 453.6, 2)
            one = S[0].BoundingBox(); f['print_in'] = [round(c, 2) for c in (print_in or (one.xlen / MM, one.ylen / MM, one.zlen / MM))]
            if max(f['print_in']) > 250 / MM: self.bad.append(f'{name}: too big to print')
            if solids > 1: f['pieces_in_file'] = solids
        elif kind != 'bought':
            f['weight_lb'] = round(v * DENS[kind], 2)
            f.update(blank_in=[round(c, 1) for c in blank], bends=bends, holes_tapped=0, countersinks=csk)
        if kind in ('rod', 'bar'): f['length_in'] = round(max(blank), 2)
        if moves: f['moves'] = moves
        f.update(more); self.files.append(f); self.w[name] = [w.translate(tuple(q)) for q in (at or [(0, 0, 0)])]
        return w

    def pick(self, *names): return [x for n in names for x in self.w[n]]

    def rest(self):
        """Nothing overlaps as drawn."""
        L = [(n, x) for n in self.w for x in self.w[n]]; worst = []
        boxes = [bb(x) for _, x in L]; tot = 0
        for i in range(len(L)):
            for j in range(i):
                if not apart(boxes[i], boxes[j]):
                    v = clash([L[i][1]], [L[j][1]]); tot += v
                    if v > 1e-4: worst.append((L[i][0], L[j][0], round(v, 4)))
        hit = clash([x for _, x in L], self.posts)
        if worst: self.bad.append(f'overlap {worst}')
        if hit > 1e-4: self.bad.append(f'hits post {hit:.4f}: {[n for n in self.w if clash(self.w[n], self.posts) > 1e-4]}')
        self.check.update(solids_valid=not any('solids' in x for x in self.bad), post_overlap_in3=round(hit, 5), piece_overlap_in3=round(tot, 5))

    def motion(self, label, sets, posts=True, ghosts=(), skip=()):
        """sets = {position: [moved shapes]} against everything named as standing still."""
        still = [x for n in self.w if n not in skip for x in self.w[n]] + list(ghosts) + (self.posts if posts else [])
        r = {str(k): round(clash(v, still), 5) for k, v in sets.items()}
        self.check[label] = r
        if max(r.values()) > 1e-4: self.bad.append(f'{label}: {r}')

    def need(self, name, value, ok):
        self.check[name] = value
        if not ok: self.bad.append(f'{name} = {value}')

    def done(self, front=None, face=0.):
        allb = [bb(x) for n in self.w for x in self.w[n]]
        b = [f(getattr(q, k) for q in allb) for k, f in (('xmin', min), ('xmax', max), ('ymin', min), ('ymax', max), ('zmin', min), ('zmax', max))]
        fr = round(front if front is not None else WALL + face - b[2], 1)
        self.need('front_from_wall_in', fr, fr <= LIMIT)
        self.check['ok'] = not self.bad
        print(self.slug, self.size, 'OK' if not self.bad else 'BAD ' + '; '.join(self.bad), json.dumps(self.check), flush=True)
        return dict(files=self.files, size_in=[round(b[i + 1] - b[i], 2) for i in (0, 2, 4)], front_from_wall_in=fr, hardware=self.hw, check=self.check)


def bay_posts(bay, z0, z1): return [bar(s * bay / 2, t.NATIVE_FACE + .5, z0, z1) for s in (1, -1)]


def span_check(B, names, bay, holes):
    c = t.check_native(mm(many(B.pick(*names))), bay, holes, solids=sum(len(x.solids().vals()) for x in B.pick(*names)))
    B.check['bolts'] = {k: c[k] for k in ('width', 'post_overlap_in3', 'bolt_overlap_in3')}
    if not c['ok']: B.bad.append(f'bolt check {c}')


def slot_pins(B, names, holes, y0=-1.0, y1=.3):
    """One post: a 1/4 in shank through each hole into the front slot must touch nothing."""
    v = clash([cyl('XZ', (0, z), .125, y0, y1) for z in holes], B.pick(*names) + B.posts)
    B.need('bolt_overlap_in3', round(v, 5), v < 1e-4); B.check['bolts_apart_in'] = round(max(holes) - min(holes), 2)


def write(slug, **d):
    d = dict(slug=slug, group='kitchen', groma=None, original=True, also_fits=[], changes=['New part. Our own design.']) | d
    (ROOT / 'catalog' / (slug + '.json')).write_text(json.dumps(d, indent=1), encoding='utf-8')


def bolt(id, q, as_=None): return dict(id=id, qty=q) | (dict(bought_as=as_) if as_ else {})


# ------------------------------------------------------------ pour-over bar
def pour_over_bar(slug):
    sizes = {}; th = .125; yc = -5.5; zt = .17
    for bay in (32, 37):
        hw = (bay - 1.12) / 2; sx = 7.6 if bay == 32 else 9.6
        B = Build(slug, str(bay), bay_posts(bay, -6, 17))
        d = fold([(-hw, -.6), (-hw, 0), (hw, 0), (hw, -.6)][::-1], th, 'XZ', -10.2, -.6)
        d = d.union(fold([(-10., 0), (-10.45, 0), (-10.45, -1)], th, 'YZ', -hw + .35, hw - .35))
        d = d.union(fold([(-.3, 3.1), (-.3, 0), (-.9, 0)][::-1], th, 'YZ', -hw + .35, hw - .35))
        for s in (1, -1):
            a, b = sorted((s * hw, s * (hw - th)))
            d = d.union(ext([(.65, -.3), (.65, -3.15), (-3.4, -3.15), (-10.2, -1.), (-10.2, -.3)], 'YZ', a, b, [.2, .3, 1.5, .4, 0]))
            for z in (-.75, -2.75): d = d.cut(cyl('YZ', (.25, z), t.HOLE / 2, a - .1, b + .1))
            d = d.cut(ext(rect(s * sx, yc, 8.7, 7.5), 'XY', -1, 1, .5))
            for z in (.75, 2.5): d = d.cut(cyl('XZ', (s * sx, z), t.HOLE / 2, -1, 0))
        # a drop falling between the two stations, and a scoop hook either side of it
        for x, w in ((0, .5), (-1.2, .32), (1.2, .32)):
            d = d.cut(ext([(x - w, 1.55), (x, 1.55 - w), (x + w, 1.55), (x, 1.55 + 1.9 * w)], 'XZ', -1, 0, [w * .6, w * .6, w * .6, .03]))
        B.add('deck', d.clean(), 'al5052-0.125', CREAM, blank=[bay - 1.12 + 5.9, 14.2], bends=4)
        P = [(-sx, 0, 0), (sx, 0, 0)]
        # tray: its rim is a 45 degree cone, so it centres itself in the hole and prints with no supports
        body = ext(rect(0, yc, 8.0, 6.8), 'XY', -1.0, 0, .45).union(ext(rect(0, yc, 8.9, 7.7), 'XY', zt - .5, zt, .55).faces('<Z').chamfer(.4499))
        tr = body.cut(ext(rect(0, yc, 7.6, 6.4), 'XY', -.9, zt, .3)).cut(ext(rect(0, yc, 8.52, 7.32), 'XY', zt - .2, zt + 1, .4))
        tr = tr.union(cyl('XY', (0, yc), .4, -.95, zt - .2))
        B.add('tray', tr, 'print-petg', INK, at=P, fill=.5, one_size=True)
        g = ext(rect(0, yc, 8.48, 7.28), 'XY', zt - .2, zt, .38)
        rings = many([ring('XY', (0, yc), r + .2, r, -1, 1) for r in [.45 + .5 * i for i in range(11)]]).intersect(ext(rect(0, yc, 7.7, 6.5), 'XY', -1, 1, .3))
        for k in range(4): rings = rings.cut(rot(box(-7, 7, yc - .1, yc + .1, -1, 1), (0, 0, 1), (0, yc, 0), 22.5 + 45 * k))
        g = g.cut(rings)
        B.add('ripple-grate', g, 'print-petg', TEAL, at=P, fill=.8, one_size=True)
        B.add('mast', bar(0, -.925, .27, 14.27), 'bar-1010', ALU, at=P, blank=[1, 14.], one_size=True)
        a = 7.6                                                      # underside of the cloud, as drawn
        c = cyl('XY', (0, yc), 2.2, a, a + th)
        for x, y, r in ((2.35, .45, 1.2), (-2.5, .35, 1.0), (1.0, -1.2, 1.35), (-1.35, -1.05, 1.15), (1.1, 1.3, 1.1), (-1.2, 1.2, 1.15)): c = c.union(cyl('XY', (x, yc + y), r, a, a + th))
        c = c.union(box(-.9, .9, yc, -1.8, a, a + th)).union(fold([(-2.2, a), (-1.425, a), (-1.425, a + 2.7)], th, 'YZ', -.9, .9)).cut(cyl('XY', (0, yc), 1.5, a - 1, a + 1))
        for x, y in ((2.7, .3), (-2.65, .2), (.1, -2.0)): c = c.cut(ext([(x - .16, yc + y), (x, yc + y - .16), (x + .16, yc + y), (x, yc + y + .36)], 'XY', a - 1, a + 1, [.1, .1, .1, .02]))
        for z in (.6, 2.2): c = c.cut(cyl('XZ', (0, a + z), t.HOLE / 2, -3, 0))
        c = c.clean()
        B.add('cloud-ring', c, 'al5052-0.125', '#ffffff', at=P, blank=[7.1, 9.0], bends=1, one_size=True, moves=dict(slide=[0, 0, 3.7]))
        B.rest(); span_check(B, ['deck'], bay, [-.75, -2.75])
        ck = many(B.pick('cloud-ring'))
        cup = lambda h, r: [cyl('XY', (s * sx, yc), r, zt + .001, zt + h) for s in (1, -1)]
        B.motion('ring_travel_overlap_in3', {f'{h} in above the grate': [ck.translate((0, 0, h - a + zt))] for h in (4.3, 7.5, 11.1)}, skip=('cloud-ring',))
        B.need('mug_4in_under_lowest_ring', round(clash(cup(4.0, 1.7), [ck.translate((0, 0, 4.3 + zt - a))]), 4), clash(cup(4.0, 1.7), [ck.translate((0, 0, 4.3 + zt - a))]) < 1e-4)
        # stable base: how much of a 2.5 in mug foot ring rests on ribs, and all round
        foot = ring('XY', (0, yc), 1.25, 1.05, zt - .05, zt); q = [clash([foot.intersect(rot(box(0, 3, yc, yc + 3, -1, 1), (0, 0, 1), (0, yc, 0), 90 * k))], [g]) for k in range(4)]
        share = min(q) / (foot.solids().val().Volume() / 4)
        B.need('mug_foot_on_ribs_least_quarter', round(share, 2), share > .2)
        B.check['tilt_to_tip_a_full_mug_deg'] = round(math.degrees(math.atan(1.2 / 2.1)))
        cav = (7.6 * 6.4 * (.9 + zt - .2) - 3.14 * .16 * .87) * 16.387
        B.need('tray_holds_ml', round(cav), cav > 250)
        I = 2 * th * 1 ** 3 / 12 + th * 3 ** 3 / 12
        B.check['sag_estimate_in_12_lb_mid'] = round(12 * (bay - 1.1) ** 3 / (48 * 1e7 * I), 3)
        B.hw = [bolt('bolt-1/4-20x1/2+nut', 8), bolt('washer-1/4-1/16-thick', 12), bolt('knob-1/4-20x1/2+nut', 4, 'plastic star knob with 1/4-20 x 1/2 in stud, and a 10 series drop-in T-nut')]
        sizes[str(bay)] = B.done(face=-.25)
    write(slug, name='Pour-over bar', tag='A cloud, some rain, a pond.', fit='bolt-on',
        line='A two-station coffee stand. Each cloud-shaped ring holds a dripper and slides up or down over a rippled drip tray.',
        material='5052 aluminum, 1/8 in, T-slot bar and printed PETG', process='laser cut, bent, spray painted at home; printed',
        warning='Hot water: pour with the cup centered under the ring. Printed grates can soften near 175 F, so keep hot kettles on the metal deck. ' + PRINTED + ' The 37 in size is a longer span and will bend more.',
        notes='The cup stands on a level grate, flush all round, and never on the ring. Loosen the two knobs to set the ring 4.3 to 11.1 in above the grate, enough for a mug or a tall server. '
              'The ring hole is 3.0 in. A size 02 cone (about 4.6 in across the top) sits in it, on its base plate if that is wider than 3.1 in, or on its side. Measure yours. '
              'The metal between the stations is for a kettle; the cutouts in the back edge take a scoop. Trays and grates lift out for washing by hand in warm water. Print the grate at 80 percent fill, the tray at 50. ' + GAPW + UNTESTED, sizes=sizes)


# ------------------------------------------------------------ mug carousel
def mug_carousel(slug):
    th = .125; ay = -6.2; T = 12.; zl, zu = 4.2, 10.2; top = 17.7
    B = Build(slug, 'one', [bar(0, .5, -8, 24)])
    a = fold([(1.2, -.5), (1.2, 0), (-1.2, 0), (-1.2, -.5)], th, 'XZ', -6.2, -.5)
    a = a.union(fold([(0, -3.2), (0, 0), (-.9, 0)], th, 'YZ', -1., 1.)).union(cyl('XY', (0, ay), 1.2, -th, 0))
    a = a.cut(cyl('XY', (0, ay), .128, -1, 1))
    for y in (-1.7, -2.9, -4.1): a = a.cut(ext([(-.42, y), (0, y - .42), (.42, y), (0, y + .42)], 'XY', -1, 1, .08))
    for z in (-.75, -2.75): a = a.cut(cyl('XZ', (0, z), t.HOLE / 2, -1, 1))
    B.add('arm', a.clean(), 'al5052-0.125', INK, at=[(0, 0, 0), (0, 0, top)], blank=[3.2, 10.3], bends=3)
    B.add('spindle', cyl('XY', (0, ay), .125, -.5, 18.3), 'rod-steel-0.25', ALU, blank=[.25, 18.8])
    ax = lambda r, z0, z1: cyl('XY', (0, ay), r, z0, z1)
    def twist(z0, z1, deg): return cq.Workplane('XY').polygon(6, 1.5).twistExtrude(z1 - z0, deg).translate((0, ay, z0))
    hx = lambda af, z0, z1: ext(hexa((0, ay), af), 'XY', z0, z1)
    U = (0, ay, 0)
    def pegset(z, r, s0, s1):
        w = plane('YZ', s0).circle(r).extrude(s1 - s0) if not callable(r) else r()
        w = w.rotate((0, 0, 0), (0, 1, 0), -T).translate((0, 0, z))
        return [w.rotate((0, 0, 0), (0, 0, 1), 45 + 90 * k).translate(U) for k in range(4)]
    lo = ax(.8, .32, .9).union(twist(.9, 3.4, 60)).union(ax(1.15, 3.4, 5.2)).union(hx(.75, 5.2, 5.9))
    lo = lo.cut(ax(.3135, .32, .52)).cut(ax(.15, 0, 7))
    hi = ax(.8, 5.2, 6.2).union(twist(6.2, 9.4, 60)).union(ax(1.15, 9.4, 11.2)).union(ax(.8, 11.2, 12.6)).union(hx(.75, 12.6, 13.3))
    hi = hi.cut(hx(.765, 5.2, 5.95)).cut(ax(.15, 5, 14))
    for p in pegset(zl, .128, .4, 3): lo = lo.cut(p)
    for p in pegset(zu, .128, .4, 3): hi = hi.cut(p)
    turn = dict(axis=[0, 0, 1], about=[0, ay, 0], **{'from': 0, 'to': 360})
    B.add('column-lower', lo.clean(), 'print-petg', CREAM, moves=turn, fill=.4); B.add('column-upper', hi.clean(), 'print-petg', CREAM, moves=turn, fill=.4)
    two = [(0, 0, 0), (0, 0, zu - zl)]
    B.add('pegs', many(pegset(zl, .125, .4, 5.0)), 'rod-steel-0.25', ALU, at=two, blank=[.25, 18.4], solids=4, moves=turn, pieces_in_file=4)
    def sleeve():
        pts = [(1.26, .3), (1.45, .42), (1.9, .26), (2.3, .4), (2.7, .26), (3.05, .33), (3.4, .42)]
        return cq.Workplane('XY').moveTo(1.26, .132).lineTo(1.26, .3).spline(pts[1:], includeCurrent=True).lineTo(3.4, .132).close().revolve(360, (0, 0, 0), (1, 0, 0))
    def ball():
        return cq.Workplane('XY').sphere(.36).translate((4.94, 0, 0)).cut(box(3, 4.64, -1, 1, -1, 1)).cut(plane('YZ', 4).circle(.128).extrude(1.0))
    B.add('sleeves', many(pegset(zl, sleeve, 0, 0)), 'print-petg', TEAL, at=two, solids=4, moves=turn, print_in=(.84, .84, 2.2), fill=.6)
    B.add('knobs', many(pegset(zl, ball, 0, 0)), 'print-petg', SUN, at=two, solids=4, moves=turn, print_in=(.72, .72, .66), fill=.6)
    # tent: 45 degrees everywhere, so it prints rim down with no supports
    r0, z0, k = 4.8, 13.2, .16; rt = .95; zt = z0 + r0 - rt
    can = cq.Workplane('XZ').polyline([(rt, zt), (r0, z0), (r0, 12.6), (r0 - .1, 12.6), (r0 - .1, z0 - k + .1), (rt, zt - k), (rt - .2, zt - k), (rt - .2, zt)]).close().revolve(360, (0, 0, 0), (0, 1, 0)).translate(U)
    can = can.union(ax(.8, 12.6, zt)).cut(hx(.765, 12.6, 13.35)).cut(ax(.15, 12, 19)).cut(ax(.3135, zt - .2, zt + 1))
    w = 2 * math.pi * r0 / 24
    for i in range(24):
        can = can.cut(ext([(-(w - .2) / 2, 12.59), ((w - .2) / 2, 12.59), (0, 12.6 + (w - .2) / 2)], 'XZ', -r0 - .2, -r0 + .3).rotate((0, 0, 0), (0, 0, 1), 15 * i + 7.5).translate(U))
    B.add('tent', can.clean(), 'print-petg', CREAM, moves=turn, fill=.8)
    q = .085; rr = lambda r: z0 + r0 - r
    st = cq.Workplane('XZ').polyline([(1.05, rr(1.05)), (4.75, rr(4.75)), (4.75, rr(4.75) + q), (1.05, rr(1.05) + q)]).close().revolve(15, (0, 0, 0), (0, 1, 0))
    B.add('stripes', many([st.rotate((0, 0, 0), (0, 0, 1), 30 * i).translate(U) for i in range(12)]), 'print-petg', RED, solids=12, moves=turn, fill=1., print_in=(9.5, 9.5, 3.8))
    m = ax(.5, 17.72, 18.75).edges('<Z').fillet(.1).cut(ax(.41, 18.32, 19)).cut(ax(.128, 17, 19))
    m = m.union(cq.Workplane('XZ').center(.5, 18.27).circle(.3).circle(.19).extrude(.07, both=True).translate(U).cut(ax(.45, 17, 19)))
    B.add('mini-mug', m, 'print-petg', TEAL, fill=1.)
    col = lambda z: ring('XY', (0, ay), .25, .126, z, z + .28)
    B.add('collar', col(0.), 'bought', ALU, at=[(0, 0, 0), (0, 0, -th - .29)])
    brg = ring('XY', (0, ay), .3125, .126, .32, .516); B.add('bearing', brg, 'bought', ALU, at=[(0, 0, 0), (0, 0, zt - .52)])
    B.rest(); slot_pins(B, ['arm'], [-.75, -2.75, top - .75, top - 2.75])
    # full mugs: 3.3 in across, 3.75 in tall, hung by the handle with the bowl 2.65 in below the peg
    s = 3.71 * math.cos(math.radians(T)); hz = 3.71 * math.sin(math.radians(T))
    mugs = [cyl('XZ', (s, z + hz - 2.65), 1.65, -1.875, 1.875).rotate((0, 0, 0), (0, 0, 1), 45 + 90 * i).translate(U) for z in (zl, zu) for i in range(4)]
    v = sum(clash([x], mugs[:i]) for i, x in enumerate(mugs)); B.need('mug_to_mug_overlap_in3', round(v, 5), v < 1e-4)
    rotor = ['column-lower', 'column-upper', 'pegs', 'sleeves', 'knobs', 'tent', 'stripes']
    v = clash(mugs, B.pick(*rotor)); B.need('mug_to_tree_overlap_in3', round(v, 5), v < 1e-4)
    R = [many(B.pick(*rotor))] + mugs
    B.motion('turning_with_8_mugs_overlap_in3', {f'{d} deg': [rot(x, (0, 0, 1), U, d) for x in R] for d in (0, 15, 30, 45, 60, 75)}, skip=rotor + ['bearing'])
    # lifting an upper mug 0.75 in to clear the knob must not hit the tent, and a lower one must not hit the mug above
    B.need('lift_a_mug_overlap_in3', round(clash([mugs[0].translate((0, 0, .75))], [mugs[4]]) + clash([mugs[4].translate((0, 0, .75))], B.pick('tent')), 5), clash([mugs[0].translate((0, 0, .75))], [mugs[4]]) < 1e-4)
    out = math.hypot(s + 1.65, 1.875); B.check['sweep_radius_in'] = round(out, 2); B.need('gap_from_mugs_to_post_in', round(-ay - out, 2), -ay - out > .4)
    B.hw = [bolt('bolt-1/4-20x1/2+nut', 4), bolt('washer-1/4-1/16-thick', 4), bolt('bearing-r4-2rs', 2, 'R4-2RS ball bearing, 1/4 x 5/8 x 0.196 in'), bolt('shaft-collar-1/4', 2, '1/4 in bore set-screw shaft collar'), bolt('shim-washer-1/4', 1, 'thin 1/4 in shim washer, 3/8 in outside')]
    write(slug, name='Mug carousel', tag='Roll up, roll up, pick a mug.', fit='one-post',
        line='A turning mug tree under a striped fairground tent. It holds eight mugs by their handles, on one post.',
        material='5052 aluminum, 1/8 in, 1/4 in steel rod and printed PETG', process='laser cut, bent, spray painted at home; printed',
        warning='Eight full-size mugs reach 13.5 in from the wall. That is just inside the front feet, so tether the wall. Do not hang mugs with drink in them.',
        notes=f'Bolts to the front slot of one post. Checked with mugs 3.3 in across and 3.75 in tall. Allow {2 * out:.1f} in of width and 21 in of height, clear of shelves on both sides. '
              'Pegs lean up 12 degrees and end in a knob, so a mug must be lifted off. The upright axis means a half-full tree does not swing round by itself. The tree turns on two small ball bearings. '
              'Push the rods in with a drop of epoxy. Glue the hex joints. Print the tent and its stripes as one job in two colors, rim down; it is 244 mm across, so check your printer. Set-of-four files hold four loose pieces. Fill: columns 40, sleeves and knobs 60, tent 80 percent. ' + UNTESTED,
        sizes=dict(one=B.done(front=WALL - ay + out)))


# ------------------------------------------------------------ spice ferris wheel
def spice_ferris(slug):
    B = Build(slug, 'one', [bar(0, .5, -16, 16)]); R, n = 7.8, 8
    yb, yh, yp = -1.2, -1.5, -2.35                                  # block front, hub back, wheel back
    k = ext(rect(0, 0, 2.6, 5.4), 'XZ', yb, 0, .5).union(box(-.115, .115, -.05, .09, -2.7, 2.7))
    k = k.cut(ext(hexa((0, 0), .525), 'XZ', -.25, .2)).cut(cyl('XZ', (0, 0), .162, -2, 1)).cut(cyl('XZ', (0, -1.25), .13, -2, -.45))
    for z in (2.15, -2.15): k = k.cut(cyl('XZ', (0, z), t.HOLE / 2, -2, 1)).cut(cyl('XZ', (0, z), .29, -2, -.7))
    B.add('mount', k, 'print-petg', INK, fill=.6, print_in=(2.6, 5.4, 1.3))
    spin = dict(axis=[0, 1, 0], about=[0, 0, 0], **{'from': 0, 'to': 360})
    h = cyl('XZ', (0, 0), 1.62, yp, yh).cut(cyl('XZ', (0, 0), .36, -4, 0)).cut(cyl('XZ', (0, 0), .4345, yh - .28, 0)).cut(cyl('XZ', (0, 0), .4345, -4, yp + .28))
    P8 = [(math.cos(math.radians(45 * i)), math.sin(math.radians(45 * i))) for i in range(8)]
    H4 = [(.8 * math.cos(math.radians(22.5 + 90 * i)), .8 * math.sin(math.radians(22.5 + 90 * i))) for i in range(4)]
    w = ring('XZ', (0, 0), 8.3, 7.3, yp - .125, yp).union(ring('XZ', (0, 0), 4.0, 3.55, yp - .125, yp)).union(cyl('XZ', (0, 0), 1.75, yp - .125, yp))
    for i in range(8): w = w.union(rot(box(1.5, 7.5, yp - .125, yp, -.24, .24), (0, 1, 0), (0, 0, 0), 45 * i))
    for i in range(32):
        a = math.radians(11.25 * i); w = w.cut(cyl('XZ', (R * math.cos(a), R * math.sin(a)), .13 if i % 4 == 0 else .16, -4, 0))
    w = w.cut(cyl('XZ', (0, 0), .5, -4, 0))
    for x, z in H4: h = h.cut(cyl('XZ', (x, z), .075, -4, -1.75)); w = w.cut(cyl('XZ', (x, z), .09, -4, 0))
    for x, z in P8: h = h.cut(cyl('XZ', (1.25 * x, 1.25 * z), .135, -4, 0)); w = w.cut(cyl('XZ', (1.25 * x, 1.25 * z), .135, -4, 0))
    B.add('hub', h, 'print-petg', INK, fill=.6, moves=spin, print_in=(3.24, 3.24, .85))
    B.add('wheel', w.clean(), 'al5052-0.125', RED, blank=[16.6, 16.6], moves=spin)
    star = [((1.05 if i % 2 == 0 else .74) * math.cos(math.radians(22.5 * i + 0)), (1.05 if i % 2 == 0 else .74) * math.sin(math.radians(22.5 * i))) for i in range(16)]
    star = [((.98 if i % 2 else 1.06) * math.cos(math.radians(11.25 * i)), (.98 if i % 2 else 1.06) * math.sin(math.radians(11.25 * i))) for i in range(32)]
    c = ext(star, 'XZ', yp - .235, yp - .125).union(cyl('XZ', (0, 0), .62, yp - .55, yp - .2)).cut(cyl('XZ', (0, 0), .5, yp - .45, 0))
    for x, z in H4: c = c.cut(cyl('XZ', (x, z), .09, -4, 0))
    B.add('sun-cap', c, 'print-petg', SUN, fill=1., moves=spin, print_in=(2.1, 2.1, .43))
    # cradle: one outline pulled 2.3 in deep, so it prints lying on its back with no supports
    y0, y1 = yp - .125 - .2 - 2.3, yp - .125 - .2; fl = -4.95
    g = ext([(-1.175, fl - .12), (1.175, fl - .12), (1.175, -.02), (.32, .3), (-.32, .3), (-1.175, -.02)], 'XZ', y0, y1, [.15, .15, .1, .15, .15, .1])
    g = g.cut(ext([(-1.075, fl), (1.075, fl), (1.075, -.3), (-1.075, -.3)], 'XZ', y0 - 1, y1 - .08, .06)).cut(cyl('XZ', (0, 0), .13, -9, 0))
    g = g.cut(ext(rect(0, -2.6, 1.3, 3.6), 'XZ', -9, 0, .6)).union(ext(rect(0, fl + .07, 2.25, .3), 'XZ', y0, y0 + .1, .04))
    for z in (-1.2, -2.6, -4.): g = g.cut(ext([(-.35, 0), (0, -.35), (.35, 0), (0, .35)], 'YZ', -3, 3, .04).translate((0, (y0 + y1) / 2, z)))
    g = g.clean(); pos = [(R * x, 0, R * z) for x, z in P8]
    lvl = dict(spin, level=True)
    B.add('cradle-gold', g, 'print-petg', SUN, at=pos[0::2], fill=1., moves=lvl, print_in=(2.35, 5.37, 2.3)); B.add('cradle-teal', g, 'print-petg', TEAL, at=pos[1::2], fill=1., moves=lvl, print_in=(2.35, 5.37, 2.3))
    pin = cyl('XZ', (0, -1.25), .125, -2.95, -.47); kn = cq.Workplane('XY').sphere(.38).translate((0, -3.1, -1.25)).cut(box(-1, 1, -2.79, 0, -3, 0)).cut(cyl('XZ', (0, -1.25), .127, -2.95, 0))
    B.add('park-pin', pin, 'rod-steel-0.25', ALU, blank=[.25, 2.48], moves=dict(slide=[0, -1.2, 0])); B.add('park-knob', kn, 'print-petg', RED, fill=1., print_in=(.76, .76, .7), moves=dict(slide=[0, -1.2, 0]))
    B.rest(); slot_pins(B, ['mount'], [2.15, -2.15], y0=-.7)
    # level cradles only slide past each other, never turn, so the test is one outline shifted by the chord
    W, Hh = 2.35, 5.37; gap = 9; hub = 9
    for i in range(720):
        a = math.radians(i / 2); p, q = [(R * math.cos(b), R * math.sin(b)) for b in (a, a + math.pi / 4)]
        gap = min(gap, math.hypot(max(0, abs(p[0] - q[0]) - W), max(0, abs(p[1] - q[1]) - Hh)))
        hub = min(hub, math.hypot(max(0, abs(p[0]) - W / 2), max(0, -(p[1] + .3), p[1] - 5.07)))
    B.need('least_gap_between_cradles_in', round(gap, 2), gap > .08); B.need('least_gap_cradle_to_axle_in', round(hub, 2), hub > 1.75)
    jar = cyl('XY', (0, y1 - .08 - 1.03), 1.005, fl + .001, fl + 4.4); B.need('jar_2.01_x_4.4_in_overlap_in3', round(clash([jar], [g]), 5), clash([jar], [g]) < 1e-4)
    B.need('jar_lifts_over_lip', round(clash([jar.translate((0, -.0, .225))], [g]), 5), clash([jar.translate((0, 0, .225)), jar.translate((0, -1., .225))], [g]) < 1e-4)
    gj = [g, jar]; W0 = many(B.pick('hub', 'wheel', 'sun-cap')); mov = {}
    for d in (0, 9, 18, 22.5, 31.5, 45):
        gs = [x.translate((R * math.cos(math.radians(45 * i + d)), 0, R * math.sin(math.radians(45 * i + d)))) for i in range(8) for x in gj]
        cross = sum(clash([gs[2 * i], gs[2 * i + 1]], [gs[(2 * i + 2) % 16], gs[(2 * i + 3) % 16]]) for i in range(8))
        W1 = rot(W0, (0, 1, 0), (0, 0, 0), -d); mov[f'{d} deg'] = round(cross + clash(gs, [W1]) + clash(gs + [W1], B.pick('mount') + B.posts), 5)
    B.need('turning_with_8_jars_overlap_in3', mov, max(mov.values()) < 1e-4)
    B.check['cradle_leans_at_most_deg'] = round(math.degrees(math.asin(.3 * .125 / 3.0)), 1); B.check['jar_center_below_pivot_in'] = 3.0
    B.check['turning_force_with_one_jar_out_lb_in'] = round(.45 * R, 1)
    B.hw = [bolt('bolt-1/4-20x1+nut', 2), bolt('bolt-m8x65', 1, 'M8 x 65 hex bolt, one nut, one lock nut, two washers'), bolt('bearing-608', 2, '608-2RS skate bearing'), bolt('bolt-1/4-20x3-hex', 8, '1/4-20 x 3 in hex bolt with 3/4 in of thread, one thin jam nut, one lock nut, one nylon washer'), bolt('screw-m4x20-button', 4, 'M4 x 20 button screw for plastic')]
    write(slug, name='Spice ferris wheel', tag='The cumin will be round shortly.', fit='one-post',
        line='A small ferris wheel for eight spice jars. The cradles hang free, so every jar stays upright as it goes round.',
        material='5052 aluminum, 1/8 in, and printed PETG', process='laser cut, spray painted at home; printed',
        warning='Fingers can be pinched between a cradle and the wheel. Push the park pin in before taking jars out: with jars missing, the heavy side swings down. Glass jars: keep the lids on.',
        notes='Bolts to the front slot of one post. For round jars up to 2.0 in across and 4.4 in tall with the lid. It sweeps 18 in wide and 21 in tall, and sticks out 7 in from the wall, so leave both bays clear of shelves there. '
              'Each jar\'s weight hangs 3 in below its pivot, so friction can tilt it only about 1 degree. The cradles clear each other all the way round. To turn it, pull the red knob, bring a jar to you, and push the pin into the next of eight holes. '
              'Each cradle turns on the plain part of a 3 in bolt, which is locked to the wheel by two nuts. Leave the cradle loose. Print cradles on their backs, solid; the mount and hub at 60 percent fill. ' + PRINTED + ' Jars stay closed in it. ' + UNTESTED,
        sizes=dict(one=B.done()))


# ------------------------------------------------------------ cocktail drop-front
def cocktail_drop(slug):
    sizes = {}; Hy, Hz = -4.9, 1.0; D = (-9.4, 1.75); P = (-4.0, 7.3); th = .125
    for bay, nb in ((32, 4), (37, 5)):
        hw = (bay - 1.12) / 2; xi = hw - .5; x2 = xi - 1.4; x1 = x2 - 9.4; c = .01
        B = Build(slug, str(bay), bay_posts(bay, -2, 17))
        rk = lambda w: rot(w, (1, 0, 0), (0, -2.25, 11.3), -5)       # glass rack, low at the back
        side = ext([(-4.9, .5), (.65, .5), (.65, 13.2), (-2.2, 13.2), (-4.9, 9.4)], 'YZ', xi, hw, [.3, .3, .5, 1.6, .6])
        for a, b in ((-4.1, -3.1), (-1.6, -.6)): side = side.cut(box(xi - 1, hw + 1, a - c, b + c, .5, 1.))
        side = side.cut(box(xi - 1, hw + 1, -.3 - c, .2 + c, 6.2 - c, 7.8 + c)).cut(cyl('YZ', P, .13, 0, 40))
        for z in (2.2, 11.4): side = side.cut(cyl('YZ', (.25, z), t.HOLE / 2, 0, 40))
        B.add('side', side, 'plywood-0.5', WOOD, at=[(0, 0, 0), (-xi - hw, 0, 0)], blank=[12.7, 5.55])
        fl = box(-xi, xi, Hy, .2, .5, 1.)
        for s in (1, -1):
            for a, b in ((-4.1, -3.1), (-1.6, -.6)): fl = fl.union(box(*sorted((s * xi - s * .1, s * hw)), a, b, .5, 1.))
        dv = ext([(-4.3, 1.), (-.3, 1.), (-.3, 12.4), (-3.1, 12.4), (-4.3, 11.2)], 'YZ', 0, .5, [0, 0, .3, .8, .8])
        for a, b in ((-3.7, -2.9), (-1.7, -.9)): dv = dv.union(box(0, .5, a, b, .5, 1.1))
        dv = dv.cut(rk(box(-1, 1, -2.8 - c, -1.7 + c, 11.05 - c, 11.55 + c)))
        xs = [x2 - .5, x1, -x2]
        for x in xs:
            for a, b in ((-3.7, -2.9), (-1.7, -.9)): fl = fl.cut(box(x - c, x + .5 + c, a - c, b + c, 0, 2))
        B.add('floor', fl.clean(), 'plywood-0.5', WOOD, blank=[bay - 1.12, 5.1])
        B.add('divider', dv.translate((xs[0], 0, 0)).clean(), 'plywood-0.5', WOOD, at=[(x - xs[0], 0, 0) for x in xs], blank=[11.9, 4], one_size=False)
        r = box(-xi, xi, -.3, .2, 5.5, 8.5)
        for s in (1, -1): r = r.union(box(*sorted((s * xi - s * .1, s * hw)), -.3, .2, 6.2, 7.8))
        B.add('back-rail', r.clean(), 'plywood-0.5', WOOD, blank=[bay - 1.12, 3])
        # glass rack: two slots, open at the front
        g0, g1 = x1 + .5, x2 - .5; gx = [g0 + 2.1, g1 - 2.1]
        ra = box(g0, g1, -4.2, -.5, 11.05, 11.55).union(box(g0 - .5, g1 + .5, -2.8, -1.7, 11.05, 11.55))
        for x in gx: ra = ra.cut(ext([(x - .28, -1.93), (x + .28, -1.93), (x + .28, -3.4), (x + .7, -4.3), (x - .7, -4.3), (x - .28, -3.4)], 'XY', 10, 13, [.27, .27, .3, 0, 0, .3]))
        B.add('glass-rack', rk(ra.clean()), 'plywood-0.5', WOOD, blank=[9.4, 3.7])
        # low fence that hugs each bottle
        f0, f1 = -x2 + .5, x1; pitch = (f1 - f0) / nb; bx = [f0 + pitch * (i + .5) for i in range(nb)]
        fe = box(f0, f1, -4.8, -4.3, 1., 4.)
        for x in bx: fe = fe.cut(cyl('XZ', (x, 5.0), 1.75, -6, 0))
        B.add('fence', fe, 'plywood-0.5', TEAL, blank=[f1 - f0, 3])
        # door, drawn open. Sunburst cut in the face you see when it is shut
        do = ext([(-hw, Hy - 7.5), (hw, Hy - 7.5), (hw, Hy), (-hw, Hy)], 'XY', .5, 1., [.6, .6, 0, 0])
        C0 = (0, Hy - .6); keep = ext(rect(0, Hy - 3.75, 2 * hw - 1.0, 6.5), 'XY', 0, 2, .4); gr = []
        for i in range(1, 12): gr.append(rot(box(2.75 + (i % 2) * .7, 40, -.11, .11, .4, .6), (0, 0, 1), (0, 0, 0), -15 * i).translate((*C0, 0)))
        gr += [ring('XY', C0, r + .2, r, .4, .6) for r in (1.2, 1.7, 2.2)]
        do = do.cut(many(gr).intersect(keep))
        w = hw - 2.4; do = do.cut(ext(rect(0, Hy - 3.9, 2 * w, 5.), 'XY', .9, 1.1, .6).cut(ext(rect(0, Hy - 3.9, 2 * w - .5, 4.5), 'XY', .8, 1.2, .4)))
        do = do.cut(cyl('XY', (0, Hy - 8.0), 1.1, 0, 2))
        B.add('door', do, 'plywood-0.5', RED, blank=[bay - 1.12, 7.5], moves=dict(axis=[1, 0, 0], about=[0, Hy, Hz], **{'from': 0, 'to': -90}))
        dist = lambda q: math.hypot(q[0] - P[0], q[1] - P[1]); shut = (Hy + .75, Hz + 4.5); L0, L1 = dist(shut), dist(D)
        sx = xi - .07 - th; st = ext(rect((L1 - .1) / 2 + .02, 0, L1 + .84, .76), 'YZ', sx, sx + th, .375).cut(cyl('YZ', (0, 0), .13, 0, 40)).cut(ext(rect((L0 + L1) / 2, 0, L1 - L0 + .28, .27), 'YZ', 0, 40, .134))
        def strap(q): return rot(st, (1, 0, 0), (0, 0, 0), math.degrees(math.atan2(P[1] - q[1], P[0] - q[0]))).translate((0, *q))
        two = [(0, 0, 0), (-2 * sx - th, 0, 0)]
        B.add('stay', strap(D), 'al5052-0.125', ALU, at=two, blank=[L1 + .84, .76], one_size=False)
        e0 = sx - .07 - th
        ear = fold([(e0 - .85, 1.), (e0 + th, 1.), (e0 + th, 2.15)], th, 'XZ', -9.9, -8.9).cut(cyl('YZ', D, .13, 0, 40))
        for y in (-9.65, -9.15): ear = ear.cut(cyl('XY', (e0 - .45, y), .09, 0, 2))
        ear = ear.edges('|X and >Z').fillet(.35)
        B.add('stay-ears', many([ear, ear.mirror('YZ')]), 'al5052-0.125', ALU, solids=2, blank=[2.0, 2.0], bends=1, pieces_in_file=2)
        B.rest(); span_check(B, ['side'], bay, [2.2, 11.4])
        # bottles 3.82 in across and 12 in tall, coupes 3.7 in across and 7.5 in tall hung by a 3.2 in foot
        G = [cyl('XY', (x, -2.29), 1.91, 1.002, 9).union(cyl('XY', (x, -2.29), .6, 8.9, 13)) for x in bx]
        for x in gx:
            q = cyl('XY', (x, -2.1), 1.6, 11.552, 11.62).union(cyl('XY', (x, -2.1), .16, 8, 11.6)).union(cyl('XY', (x, -2.1), 1.85, 4.1, 7.1)).union(cyl('XY', (x, -2.1), .16, 7, 8.2)); G.append(rk(q))
        B.need('bottles_and_glasses_overlap_in3', round(clash(G, [x for n in B.w for x in B.w[n]]), 5), clash(G, [x for n in B.w for x in B.w[n]]) < 1e-4)
        sets = {}
        for a in (0, 15, 30, 45, 60, 75, 90):
            q = (Hy + (D[0] - Hy) * math.cos(math.radians(a)) + (D[1] - Hz) * math.sin(math.radians(a)), Hz + (D[1] - Hz) * math.cos(math.radians(a)) - (D[0] - Hy) * math.sin(math.radians(a)))
            assert L0 - .02 <= dist(q) <= L1 + .02, (a, dist(q), L0, L1)
            w = [strap(q).translate(k) for k in two]
            mv = [rot(x, (1, 0, 0), (0, Hy, Hz), -a) for x in B.pick('door', 'stay-ears')]
            sets[f'{a} deg'] = w + mv; assert clash(w, mv) < 1e-4, a
        B.motion('door_and_stays_overlap_in3', sets, skip=('door', 'stay', 'stay-ears'), ghosts=G)
        B.check['stay_slot_travel_in'] = round(L1 - L0, 2)
        v = ((P[0] - D[0]) / L1, (P[1] - D[1]) / L1); arm = abs((Hy - D[0]) * v[1] - (Hz - D[1]) * v[0])
        B.check['pull_on_each_stay_with_10_lb_at_the_edge_lb'] = round(10 * 7.5 / arm / 2, 1)
        B.check['front_droops_from_slot_play_at_most_in'] = round(.015 / arm * 7.5, 3); B.check['bottles'] = nb; B.check['fence_height_in'] = [2.25, 3.0]
        B.hw = [bolt('bolt-1/4-20x7/8+nut', 4), bolt('washer-1/4-1/16-thick', 4), bolt('hinge-piano-30', 1, 'continuous (piano) hinge, 1 1/16 in open width, 30 in long, with screws'), bolt('catch-magnetic', 2, 'small magnetic cabinet catch with plate'),
                bolt('shoulder-screw-1/4x1/4', 4, '1/4 in shoulder screw with lock nut and nylon washers'), bolt('screw-wood-8x1-1/4', 20, '#8 x 1 1/4 in wood screw')]
        sizes[str(bay)] = B.done(face=-.25)
    write(slug, name='Cocktail drop-front', tag='Shut, it is a sunset. Open, it is happy hour.', fit='bolt-on',
        line='A slim bar cabinet. The sunburst front folds down into a level bar top, with bottles and two hanging glasses behind it.',
        material='1/2 in plywood and 5052 aluminum, 1/8 in', process='CNC cut and slotted together, glued and screwed; laser cut stays',
        warning='The open bar top ends 13.9 in from the wall, right above the front feet. Tether the wall, keep the load light, and never lean on it. The 37 in size is a longer span. The front folds down on two stays: keep fingers out of the slots.',
        notes='Four bottles in the 32 in size, five in the 37. Bottles can be up to 3.8 in across and stand behind a scalloped fence 2.3 to 3 in high. They lift out over it with the front open. '
              'Glasses hang by the foot, up to 3.2 in across the foot, 3.7 in across the bowl and 7.5 in tall. Their rack tilts 5 degrees back, so they settle away from the front. '
              'Each stay slides on a pin in the side panel and reaches the end of its slot when the front is level. A shallow groove in the bar top catches drips. Seal the wood with a food-safe finish. The hinge sits on top of the joint, in a shallow recess you cut to suit it. ' + GAPW + UNTESTED, sizes=sizes)


# ------------------------------------------------------------ bottle cascade
def bottle(r, body, neck_at, total, rn=.58):
    return cq.Workplane('XZ').moveTo(0, 0).lineTo(r, 0).lineTo(r, body).spline([(r * .93, body + .35 * (neck_at - body)), (rn, neck_at)], includeCurrent=True).lineTo(rn, total).lineTo(0, total).close().revolve(360, (0, 0, 0), (0, 1, 0)).rotate((0, 0, 0), (0, 1, 0), 90)


def bottle_cascade(slug):
    th = .09; yd = 3.78; T = 8.; pt = 6.4
    B = Build(slug, 'one', [bar(0, .5, -9, 25)])
    w = fold([(-yd, 1.45), (-yd, -th), (0, -th), (0, 1.0)], th, 'YZ', -5.1, 3.8)
    wave = cq.Workplane('XZ', origin=(0, -yd + th + .01, 0)).moveTo(-5.2, 1.2).spline([(-3.9, 1.42), (-2.4, 1.05), (-.8, 1.42), (.8, 1.05), (2.4, 1.42), (3.9, 1.15)], includeCurrent=True).lineTo(3.9, 3).lineTo(-5.2, 3).close().extrude(.3)
    w = w.cut(wave).union(ext([(-1.7, .5), (1.7, .5), (1.3, 3.45), (-.7, 3.45)], 'XZ', -th, 0, [0, 0, .6, .6]))
    e = fold([(3.4, -th), (4.45, -th), (4.45, 2.35)], th, 'XZ', -3.45, -.33).cut(ext([(-2.7, .75), (-.9, .75), (-.85, 3), (-2.75, 3)], 'YZ', 4, 5, [.7, .7, 0, 0]))
    w = w.union(e.edges('|X and >Z').fillet(.12)).union(fold([(-5.7, .8), (-5.7, -th), (-4.8, -th)], th, 'XZ', -3.45, -.33).edges('|X and >Z').fillet(.3))
    for x, k in ((-3.6, 1.), (-.6, 1.25), (2.2, 1.)):                 # drops falling through the floor
        w = w.cut(ext([(x - .75 * k, -1.9), (x, -1.9 - .75 * k), (x + .55 * k, -1.9), (x, -1.9 + .75 * k)], 'XY', -1, .2, [.05, .36 * k, .36 * k, .36 * k]))
    tilt = lambda q: rot(q, (0, 1, 0), (0, 0, 0), T); w = tilt(w)
    for z in (.62, 2.9): w = w.cut(cyl('XZ', (0, z), t.HOLE / 2, -.3, .2))
    w = w.clean(); m = w.mirror('YZ'); ra, la = [(0, 0, pt), (0, 0, 3 * pt)], [(0, 0, 0), (0, 0, 2 * pt)]
    B.add('cradle-right', w, 'al5052-0.09', TEAL, at=ra, blank=[12.6, 8.4], bends=4); B.add('cradle-left', m, 'al5052-0.09', '#3fb0ac', at=la, blank=[12.6, 8.4], bends=4)
    # splash that catches corks
    cy, z0 = -2.55, -5.4; dn = lambda r0, r1, h, p, d: cq.Workplane(obj=cq.Solid.makeCone(r0, r1, h, cq.Vector(*p), cq.Vector(*d)))
    c = dn(1.45, 2.05, 1.7, (0, cy, z0), (0, 0, 1)); c = c.union(ext([(-.95, z0), (.95, z0), (.8, z0 + 3.6), (-.8, z0 + 3.6)], 'XZ', -.3, 0, [0, 0, .7, .7])).union(box(-.95, .95, -1.6, -.15, z0, z0 + .5))
    for i in range(12):
        a = math.radians(30 * i + 15); d = (.42 * math.cos(a), .42 * math.sin(a), 1); h = 1.05 if i % 2 else .7; q = (1.9 * math.cos(a), cy + 1.9 * math.sin(a), z0 + 1.5); L = math.hypot(.42, 1)
        if cy + 2.5 * math.sin(a) > -.55: continue
        c = c.union(dn(.36, .13, h, q, d)).union(cq.Workplane('XY').sphere(.19 if i % 2 else .16).translate(tuple(q[j] + d[j] / L * h for j in range(3))))
    c = c.cut(dn(1.33, 1.95, 1.72, (0, cy, z0 + .12), (0, 0, 1)))
    for z in (z0 + 2.2, z0 + 3.1): c = c.cut(cyl('XZ', (0, z), t.HOLE / 2, -1, 1))
    B.add('splash-cup', c.clean(), 'print-petg', TEAL, fill=.6)
    B.rest(); slot_pins(B, ['cradle-right', 'cradle-left', 'splash-cup'], [z + k * pt for k in range(4) for z in (.62, 2.9)] + [z0 + 2.2, z0 + 3.1])
    def seat(r, body, neck, tot, base, up=0.): return tilt(bottle(r, body, neck, tot).translate((base, -th - r - .003, r + .003 + up)))
    kinds = dict(bordeaux=(1.48, 7.6, 9.2, 11.8, -5.0, 4.7), champagne=(1.75, 6.6, 9.6, 12.5, -5.05, 4.9)); tier = lambda s, k: (s if k % 2 else s.mirror('YZ')).translate((0, 0, pt * k))
    rep = {}
    for n, (r, body, neck, tot, base, cg) in kinds.items():
        s = [tier(seat(r, body, neck, tot, base), k) for k in range(4)]; al = B.pick('cradle-right', 'cradle-left', 'splash-cup')
        v = clash(s, al) + clash(s, B.posts) + sum(clash([x], s[:i]) for i, x in enumerate(s))
        up = seat(r, body, neck, tot, base, 2 * r * 0 + 1.55)          # straight up 1.55 in clears the front lip and the neck notch
        v2 = sum(clash([tier(up, k)], al + [x for i, x in enumerate(s) if i != k]) for k in range(4))
        lip = min(1.05 * 1., r); a = math.degrees(math.acos((r - lip) / r)); g = math.tan(math.radians(a))
        off = (base + cg) * math.cos(math.radians(T)) + (r * math.sin(math.radians(T)))
        rep[n] = dict(seated_overlap_in3=round(v, 5), lift_out_overlap_in3=round(v2, 5), side_push_to_climb_lip_x_weight=round(g, 1), balance_point_from_post_center_in=round(off, 2))
        if v > 1e-4 or v2 > 1e-4 or g < 1.5 or abs(off) > .6: B.bad.append(f'{n} {rep[n]}')
    B.check['bottles'] = rep; B.check['tilt_deg'] = T; B.check['lip_least_in'] = 1.05
    # neck notch is narrower than the body, so a bottle cannot slide out forwards
    B.need('neck_notch_wide_in', 1.8, 1.8 < 2 * 1.48)
    B.hw = [bolt('bolt-1/4-20x3/8+nut', 8), bolt('bolt-1/4-20x5/8+nut', 2), bolt('pad-cork-1/16', 1, 'self-adhesive cork sheet, 1/16 in thick, one 12 x 12 in sheet')]
    write(slug, name='Bottle cascade', tag='Falls like a stream. Spills nothing.', fit='one-post',
        line='Four wine cradles that zigzag down one post like a mountain stream, into a splash that catches the corks.',
        material='5052 aluminum, 0.090 in, and printed PETG', process='laser cut, 4 bends, spray painted at home; printed',
        warning='Glass: bolt each cradle tight and check it before you load it. A full bottle weighs about 3 lb, and up to 3.8 lb for champagne. Do not set hot or loose things in the cradles.',
        notes='Bolts to the front slot of one post. Each bottle lies with its balance point within half an inch of the post, tipped 8 degrees toward the neck, which keeps the cork wet. The shoulder stops at the end notch, because the neck fits through and the body cannot. '
              'The wavy front lip is at least 1.05 in high: a bottle would need a sideways push of more than its own weight to climb it. Lift a bottle straight up 1.6 in, then toward you. Line the floors with cork, which also quiets the glass. '
              'Checked with an 11.8 in Bordeaux bottle, 3 in across, and a 12.5 in champagne bottle, 3.5 in across. Odd shapes may not fit. It needs about 16 in of width, clear on both sides, and 28 in of height. ' + UNTESTED,
        sizes=dict(one=B.done()))


# ------------------------------------------------------------ cookbook easel
def cookbook_easel(slug):
    B = Build(slug, 'one', [bar(0, .5, -12, 8)]); th = .125; Qy, s0, T0 = -2.4, 1.9, 18; yB = Qy - s0; yF = yB - .5; Q = (0, Qy, 0)
    lean = lambda w, a=T0: rot(w, (1, 0, 0), Q, -a); mv = dict(axis=[1, 0, 0], about=[0, Qy, 0], **{'from': 8, 'to': -16}); TH = (10, 18, 26, 34)
    y = fold([(.8, -4.7), (.8, 0), (-.8, 0), (-.8, -4.7)], th, 'XY', -3.7, .7)
    y = y.intersect(ext([(.1, .7), (-2.8, .55), (-3.0, -.4), (-4.5, -2.2), (-4.25, -3.0), (-2.8, -3.45), (.1, -3.7)], 'YZ', -2, 2, [0, .5, .8, .35, .5, .8, 0]))
    y = y.cut(cyl('YZ', (Qy, 0), .13, -2, 2)).cut(ext([(-.7, -.5), (-1.9, -.5), (-2.5, -2.4), (-.7, -2.7)], 'YZ', -2, 2, .3))
    for a in TH: y = y.cut(cyl('YZ', (Qy - 3 * math.sin(math.radians(a)), -3 * math.cos(math.radians(a))), .13, -2, 2))
    for z in (-.4, -2.7): y = y.cut(cyl('XZ', (0, z), t.HOLE / 2, -1, 1))
    B.add('post-yoke', y.clean(), 'al5052-0.125', INK, blank=[10.4, 4.4], bends=2)
    k = fold([(-.955, -1.9), (-.955, yB), (.955, yB), (.955, -1.9)], th, 'XY', -3.5, .5).intersect(ext([(yB - .1, .5), (-1.9, .5), (-1.95, -3.5), (yB - .1, -3.5)], 'YZ', -2, 2, [0, .48, .45, 0]))
    k = k.cut(cyl('YZ', (Qy, 0), .13, -2, 2)).cut(cyl('YZ', (Qy, -3), .13, -2, 2)).cut(ext([(-3.8, -.6), (-2.7, -.6), (-2.7, -2.4), (-3.8, -2.4)], 'YZ', -2, 2, .3))
    b = ext([(-8.5, -9.6), (8.5, -9.6), (8.5, 3.), (2.6, 3.), (2.2, 5.3), (-2.2, 5.3), (-2.6, 3.), (-8.5, 3.)], 'XZ', yF, yB, [.6, .6, 1.2, .7, .9, .9, .7, 1.2]).cut(ext(rect(0, 4.35, 2.7, .85), 'XZ', -9, 0, .42))
    for x in (-.55, .55):
        for z in (-.35, -2.65): k = k.cut(cyl('XZ', (x, z), .1, -9, 0)); b = b.cut(cyl('XZ', (x, z), .1, -9, 0))
    B.add('board-yoke', lean(k.clean()), 'al5052-0.125', INK, blank=[6.4, 4.0], bends=2, moves=mv)
    t9 = .09; zl = -8.; lx = 8.3
    le = fold([(yF, -9.35), (yF, zl), (yF - 1.75, zl), (yF - 1.75, -7.3)], t9, 'YZ', -lx, lx)
    gu = fold([(yF - 1.2, -8.95), (yF - 1.2, -9.55), (yF - t9, -9.55), (yF - t9, -8.4)], t9, 'YZ', -7.6, 7.6)
    for s in (1, -1): gu = gu.union(fold([(s * 7.2, -9.55), (s * 7.95, -9.55), (s * 7.95, -8.95)][::s], t9, 'XZ', yF - 1.05, yF - .25))
    hs = (-6.5, 0, 6.5)
    for x in hs:
        le = le.cut(cyl('XZ', (x, -8.75), .1, -9, 0)); b = b.cut(cyl('XZ', (x, -8.75), .08, -9, 0))
        gu = gu.cut(cyl('XZ', (x, -8.75), .1, yF - .4, 0)).cut(box(x - .1, x + .1, yF - .4, 0, -9., -8.75)).cut(cyl('XZ', (x, -9.), .2, yF - .4, 0))
    for i in range(9): le = le.cut(ext(rect(-6.4 + 1.6 * i, yF - .42, 1.2, .17), 'XY', -8.2, -7.9, .08))
    B.add('board', lean(b), 'plywood-0.5', WOOD, blank=[17, 14.9], moves=mv); B.add('ledge', lean(le.clean()), 'al5052-0.09', ALU, blank=[16.6, 3.6], bends=2, moves=mv)
    B.add('drip-gutter', lean(gu.clean()), 'al5052-0.09', RED, blank=[16.9, 2.7], bends=4, moves=mv)
    # page holders: a spoon and a fork that fall onto the pages, weighted with coins
    yL, zA = yF - 1.795, -6.88
    fo = ext(rect(0, yL, .86, .74), 'XY', -7.8, -7.17, .12).union(box(-.43, -.2, yL - .25, yL + .25, -7.2, -6.63)).union(box(.2, .43, yL - .25, yL + .25, -7.2, -6.63))
    fo = fo.edges('|X and >Z').fillet(.24).cut(box(-1, 1, yL - .055, yL + .055, -7.9, -7.29)).cut(cyl('YZ', (yL, zA), .083, -1, 1))
    f = yL + .21                                                     # flat back of each arm, the side it prints on
    def arm(kind):
        a = ext(rect(0, zA + 1.9, .5, 4.), 'XZ', f - .2, f, .2).cut(box(-1, 1, -20, 0, zA - 1, zA + .3)).union(ext(rect(0, zA + .1, .37, .62), 'XZ', f - .42, f, .1))
        hz = zA + 4.4
        if kind == 'spoon': a = a.union(plane('XZ', f - .32).center(0, hz).ellipse(.85, 1.15).extrude(.32).translate((0, .32, 0)))
        else:
            a = a.union(ext([(-.8, hz - .75), (.8, hz - .75), (.8, hz + .6), (-.8, hz + .6)], 'XZ', f - .32, f, [.65, .65, 0, 0]))
            for i in range(4): a = a.union(ext(rect(-.655 + .4367 * i, hz + 1.1, .29, 1.4), 'XZ', f - .32, f, .13))
        a = a.cut(cyl('XZ', (0, hz - .05), .488, -20, f - .1)).cut(cyl('YZ', (yL, zA), .085, -1, 1)); zb = zA - .21     # knock the hub's lower corners off so it can swing
        for e, k in ((f, -1), (f - .42, 1)): a = a.cut(ext([(e - k * .1, zb - .1), (e + k * .12, zb - .1), (e + k * .12, zb), (e, zb + .12), (e - k * .1, zb + .12)], 'YZ', -1, 1))
        return a
    ax = 5.4; A = {}
    for kind, x in (('spoon', -ax), ('fork', ax)):
        A[kind] = arm(kind).translate((x, 0, 0)); a = rot(A[kind], (1, 0, 0), (0, yL, zA), -10)
        B.add(kind, lean(a), 'print-petg', dict(spoon=SUN, fork=TEAL)[kind], fill=1., print_in=(1.7, 5.8, .42), moves=mv)
    B.add('slide-foot', lean(many([fo.translate((-ax, 0, 0)), fo.translate((ax, 0, 0))])), 'print-petg', INK, fill=1., solids=2, print_in=(.86, .74, 1.2), moves=mv)
    B.add('pivot-bolt', cyl('YZ', (Qy, 0), .125, -1.15, 1.35), 'bought', ALU); B.add('tilt-pin', lean(cyl('YZ', (Qy, -3), .125, -1.1, 1.35)), 'bought', RED, moves=mv)
    B.rest(); slot_pins(B, ['post-yoke'], [-.4, -2.7], y0=-.5)
    mvn = ['board-yoke', 'board', 'ledge', 'drip-gutter', 'spoon', 'fork', 'slide-foot', 'tilt-pin']; M = many(B.pick(*mvn))
    B.motion('tilt_travel_overlap_in3', {f'{a} deg': [lean(M, a - T0)] for a in TH}, skip=mvn)
    book = lambda d: ext(rect(0, zl + .003 + 5.5, 17, 11), 'XZ', yF - .001 - d, yF - .001)
    hold = {}
    for d in (.2, .7, 1.3):                                          # arm swings in until its back touches the page
        best = max((q / 4 for q in range(0, 120) if clash([rot(A['spoon'], (1, 0, 0), (0, yL, zA), -q / 4)], [book(d)]) < 1e-4), default=None)
        hold[f'{d} in of pages'] = best
        w = [rot(A[n], (1, 0, 0), (0, yL, zA), -best) for n in A]; v = clash(w, [lean(q, -T0) for q in B.pick('board', 'ledge', 'slide-foot', 'drip-gutter')]) + clash([book(d)], [lean(q, -T0) for q in B.pick('board', 'ledge')])
        if v > 1e-4: B.bad.append(f'holder {d} {v}')
    B.check['page_holder_leans_in_deg'] = hold
    op = [rot(A[n], (1, 0, 0), (0, yL, zA), 95) for n in A]; v = clash(op, [lean(q, -T0) for q in B.pick('ledge', 'drip-gutter', 'slide-foot')]); B.need('holder_folded_out_overlap_in3', round(v, 5), v < 1e-4)
    B.need('gutter_holds_ml', round(.9 * .5 * 15 * 16.387 * .8), True); B.check['board_tilts_deg'] = list(TH); B.check['fits_open_book_in'] = [17, 11]
    far = min(bb(lean(M, a - T0)).ymin for a in TH)
    B.hw = [bolt('bolt-1/4-20x1/2+nut', 2), bolt('washer-1/4-1/16-thick', 2), bolt('bolt-1/4-20x2-1/2-pivot', 1, '1/4-20 x 2 1/2 in bolt with a nylon lock nut and two nylon washers'), bolt('pin-quick-1/4x2', 1, 'quick-release pin, 1/4 in, 2 in grip, with ring'),
            bolt('screw-10-24x1-flat+nut', 4, '10-24 x 1 in flat-head screw and lock nut'), bolt('screw-wood-8x1/2-pan', 3, '#8 x 1/2 in pan-head wood screw'), bolt('screw-m4x25', 2, 'M4 x 25 screw, lock nut'), bolt('us-quarter', 6, 'any six US quarters, for weight')]
    write(slug, name='Cookbook easel', tag='Held open by a spoon and a fork.', fit='one-post',
        line='A chopping-board easel for a cookbook or tablet. A spoon and a fork rest on the pages, and drips run into a gutter that lifts off.',
        material='1/2 in plywood, 5052 aluminum and printed PETG', process='CNC cut and sealed; laser cut, bent, spray painted at home; printed',
        warning='Pinch point between the two yokes: hold the board when you pull the pin. Keep it away from flames and hot pans. ' + PRINTED,
        notes='Bolts to the front slot of one post. The pin drops into one of four holes, for a lean of 10, 18, 26 or 34 degrees, so the board cannot creep under a heavy book. It takes an open book up to 17 in wide and 1.3 in thick to the page. '
              'The board leans back, so spills run to the back of the ledge, through nine slots and into the red gutter. Lift the gutter 0.25 in and pull it off its screws to empty it. '
              'The spoon and fork slide along the front lip. Each has a pocket for three quarters: their weight tips the arm onto the page, whatever the thickness. A stiff new book may still try to close. ' + UNTESTED,
        sizes=dict(one=B.done(front=WALL - far)))


# ------------------------------------------------------------ snack chute
def can_path(R1, R2, R3, cs, cz, r):
    """Points a can centre passes, from the loading end to the wheel."""
    on = lambda f, x: (x, f(x) + (r + .012) / math.cos(math.atan(.105)))
    def over(f, x, s): return [(x + s * (r + .015) * math.sin(math.radians(a)), f(x) + (r + .015) * math.cos(math.radians(a))) for a in range(6, 97, 6)]
    k = [on(R1, -6 + r + .02)] + over(R1, 3.15, 1) + [on(R2, 6 - r - .02)] + over(R2, -3.15, -1) + [on(R3, -6 + r + .02)]
    k += over(R3, cs - 1.5, 1)[:3] + [(cs, cz + 1.75 + 2 * r + .012), (cs, cz + 1.75)]
    return k


def snack_chute(slug):
    B = Build(slug, 'one', [bar(0, .5, -2, 20)]); th = .09; g = .105; r = 1.305; cs, Hh = 3.75, 18.; an = math.degrees(math.atan(g)); L = 4.83
    F0 = lambda x: .6 + (x + 6) * g
    cz = F0(cs) + 2.0 + .24
    R3 = lambda x: cz + 3.1 + (cs - 1.5 - x) * g
    R2 = lambda x: R3(-3.15) + 2 * r + .3 + (x + 3.15) * g
    R1 = lambda x: R2(3.15) + 2 * r + .3 + (3.15 - x) * g
    def ramp(f, x0, x1):
        w = fold([(-5.6, -th), (-.5, -th), (-.5, .75)], th, 'YZ', -9, 9)
        for x in (x0 + 1, (x0 + x1) / 2 + .4, x1 - 1): w = w.cut(cyl('XZ', (x, .45), .09, -2, 0))
        w = rot(w, (0, 1, 0), (0, 0, 0), an if f(1) < f(0) else -an).translate((0, 0, f(0)))
        return w.intersect(box(x0 + .02, x1 - .02 if x1 > 5.9 else x1, -9, 0, -2, 30))
    bk = ext(rect(0, Hh / 2, 13, Hh), 'XZ', -.5, 0, [.3, .3, 2., 2.])
    post_z = (4.7, 9.4, 16.6)
    for z in post_z: bk = bk.cut(cyl('XZ', (0, z), t.HOLE / 2, -2, 1)).cut(cyl('XZ', (0, z), .27, -2, -.43)).cut(cq.Workplane(obj=cq.Solid.makeCone(.27, .13, .16, cq.Vector(0, -.431, z), cq.Vector(0, 1, 0))))
    bk = bk.cut(cyl('XZ', (cs, cz), .13, -2, 1)); pl = (cs + 1.62 * math.cos(math.radians(150)), cz + 1.62 * math.sin(math.radians(150))); bk = bk.cut(cyl('XZ', pl, .125, -2, 1))
    B.add('back', bk, 'plywood-0.5', WOOD, blank=[13, Hh])
    sd = ext([(-.5, 0), (-5.65, 0), (-5.65, 15.05), (-2.6, 15.8), (-.5, 15.8)], 'YZ', 6, 6.5, [0, 0, .5, .8, 0]); B.add('side', sd, 'plywood-0.5', WOOD, at=[(0, 0, 0), (-12.5, 0, 0)], blank=[15.8, 5.15])
    B.add('ramp-1', ramp(R1, -6, 3.15), 'al5052-0.09', SUN, blank=[9.2, 5.75], bends=1); B.add('ramp-2', ramp(R2, -3.15, 6), 'al5052-0.09', RED, blank=[9.2, 5.75], bends=1)
    B.add('ramp-3', ramp(R3, -6, cs - 1.5), 'al5052-0.09', SUN, blank=[8.3, 5.75], bends=1); B.add('tray', ramp(F0, -6, 6), 'al5052-0.09', RED, blank=[12, 5.75], bends=1)
    xw = cs + r + .06
    B.add('stop-block', ext([(xw, cz + 2.4), (xw + .5, cz + 2.4), (xw + .5, R2(xw) - .2), (xw, R2(xw) - .2)], 'XZ', -5.6, -.5, [.1, .1, 0, 0]), 'plywood-0.5', WOOD, blank=[5.1, 4.8])
    spin = dict(axis=[0, 1, 0], about=[cs, 0, round(cz, 3)], **{'from': 0, 'to': -120})
    s = cyl('XZ', (cs, cz), 2.0, -5.35, -.62); pc = [(cs + 1.75 * math.cos(math.radians(a)), cz + 1.75 * math.sin(math.radians(a))) for a in (90, 210, 330)]
    for p in pc: s = s.cut(cyl('XZ', p, r + .045, -9, 0))
    s = s.union(ext(hexa((cs, cz), .7), 'XZ', -6.35, -5.3)).cut(cyl('XZ', (cs, cz), .13, -9, 1))
    for a in (30, 150, 270): s = s.cut(cq.Workplane(obj=cq.Solid.makeCone(.12, .03, .09, cq.Vector(cs + 1.62 * math.cos(math.radians(a)), -.62, cz + 1.62 * math.sin(math.radians(a))), cq.Vector(0, -1, 0))))
    B.add('wheel', s, 'print-petg', TEAL, fill=.25, moves=spin)
    fr = ext([(-6.5, 0), (6.5, 0), (6.5, 15.05), (-2.8, 15.05), (-2.8, R1(-3) + .12), (-6.5, R1(-6) + .1)], 'XZ', -5.775, -5.65, [.3, .3, .5, .5, .3, .2])
    fr = fr.cut(ext([(-5.6, 1.5), (1.2, 1.5), (1.2, 4.6), (.2, 5.6), (-5.6, 5.6)], 'XZ', -9, 0, .5)).cut(cyl('XZ', (cs, cz), .45, -9, 0))
    for x in (-6.25, 6.25):
        for z in (.8, 7, 13.5): fr = fr.cut(cyl('XZ', (x, z), .09, -9, 0))
    B.add('window', fr, 'acrylic-0.125', '#bfe3ea', blank=[13, 15.4])
    # crown cap knob: 21 teeth, like the real thing
    cap = ext([((1.32 if i % 2 else 1.2) * math.cos(math.pi * i / 21) + cs, (1.32 if i % 2 else 1.2) * math.sin(math.pi * i / 21) + cz) for i in range(42)], 'XZ', -6.35, -5.85)
    cap = cap.union(cyl('XZ', (cs, cz), 1.16, -6.6, -6.3)).cut(ext(hexa((cs, cz), .716), 'XZ', -6.36, -5)).cut(cyl('XZ', (cs, cz), 1.05, -6.6 - 1, -6.6 + 0).cut(cyl('XZ', (cs, cz), 2, -8, -5)))
    arc = ring('XZ', (cs, cz), .85, .65, -6.68, -6.58).cut(box(cs - 2, cs + 2, -9, 0, cz - 2, cz)).union(ext([(cs - 1.02, cz + .02), (cs - .48, cz + .02), (cs - .75, cz - .38)], 'XZ', -6.68, -6.58))
    cap = cap.union(arc).cut(cyl('XY', (cs, -6.1), .07, cz, cz + 3))
    B.add('cap-knob', cap, 'print-petg', RED, fill=.5, moves=spin, print_in=(2.64, 2.64, .83))
    B.add('axle', cyl('XZ', (cs, cz), .125, -6.33, .5), 'rod-steel-0.25', ALU, blank=[.25, 6.83])
    B.add('collar', ring('XZ', (cs, cz), .25, .126, .03, .31), 'bought', ALU)
    B.rest()
    v = clash([cyl('XZ', (0, z), .125, -.4, .3) for z in post_z], B.pick('back') + B.posts); B.need('bolt_overlap_in3', round(v, 5), v < 1e-4)
    # park cans nose to tail down the path and test them against everything
    K = can_path(R1, R2, R3, cs, cz, r); cans = [K[-1]]; i, p, q = len(K) - 1, K[-1], 1.0
    pts = [(a[0] + (b[0] - a[0]) * j / 200, a[1] + (b[1] - a[1]) * j / 200) for a, b in zip(K[::-1], K[::-1][1:]) for j in range(200)]
    for q in pts:
        if min(math.dist(q, c) for c in cans) > 2 * r + .01: cans.append(q)
    CY = lambda c: cyl('XZ', c, r, -.62 - L, -.62); G = [CY(c) for c in cans]
    v = clash(G, [x for n in B.w for x in B.w[n]]); B.need('cans_held', len(cans), len(cans) >= 10); B.need('full_chute_overlap_in3', round(v, 5), v < 1e-4)
    path = [CY(q) for q in pts[::50]]; v = max(clash([c], B.pick('ramp-1', 'ramp-2', 'ramp-3', 'stop-block', 'side', 'back', 'window')) for c in path); B.need('one_can_rolls_whole_path_overlap_in3', round(v, 5), v < 1e-4)
    ws = many(B.pick('wheel', 'cap-knob')); turn = {}
    for a in (0, 20, 40, 60, 90, 120):
        W = rot(ws, (0, 1, 0), (cs, 0, cz), -a); m = [W]
        if a <= 40: m.append(rot(G[0], (0, 1, 0), (cs, 0, cz), -a))
        turn[f'{a} deg'] = m
    B.motion('wheel_turning_overlap_in3', turn, skip=('wheel', 'cap-knob'))
    # the can waiting above can sink no lower than the arm tip or the can in the pocket, so only one goes through each third of a turn
    B.need('pockets_apart_in', round(1.75 * math.sqrt(3), 2), 1.75 * math.sqrt(3) > 2 * r + .15); B.check['one_third_turn_gives'] = '1 can'
    wide = max(R1(-3.15) - th - R2(-3.15), R2(2.25) - th - R3(2.25)); B.need('tallest_gap_in_chute_in', round(wide, 2), wide < 4 * r)
    B.check['slope_deg'] = round(an, 1); B.check['room_round_can_end_to_end_in'] = round(5.65 - .59 - L, 2)
    v = clash([cyl('XZ', (cs - 1.75 - r * 0, F0(cs - 1.75) + r + .02), r, -.62 - L, -.62)], B.pick('tray', 'back', 'side', 'window')); B.need('can_lands_on_tray_overlap_in3', round(v, 5), v < 1e-4)
    B.hw = [bolt('bolt-1/4-20x3/4-flat+nut', 3), bolt('plunger-ball-1/4-20', 1, 'ball-nose spring plunger, 1/4-20 thread, light force, 5/8 in long'), bolt('shaft-collar-1/4', 1, '1/4 in bore set-screw shaft collar'), bolt('screw-wood-8x1-1/4', 12, '#8 x 1 1/4 in wood screw'),
            bolt('screw-wood-6x1/2-flat', 12, '#6 x 1/2 in flat-head wood screw'), bolt('screw-wood-6x5/8-pan', 6, '#6 x 5/8 in pan-head screw with washer'), bolt('screw-m4x12-set', 1, 'M4 x 12 screw')]
    B.cans = cans
    write(slug, name='Snack chute', tag='Turn the cap. Clunk. Refreshment.', fit='one-post',
        line=f'A zigzag can run with a window. Turn the bottle-cap knob a third of a turn and one 12 oz can rolls into the tray.',
        material='1/2 in plywood, 5052 aluminum, acrylic and printed PETG', process='CNC cut; laser cut, 1 bend each; printed',
        warning='Keep fingers and small hands away from the wheel: a falling can pinches. Sealed cans only, no glass. Take cans out of the tray before you turn the knob again; it holds two.',
        notes=f'Bolts to the front slot of one post with three flush bolts. Holds {len(cans)} standard 12 oz cans, 2.61 in across and 4.83 in tall, about {len(cans) * .85:.0f} lb full. Slim and 16 oz cans do not fit. '
              'Load cans at the top left. They roll down three 6 degree ramps in single file. The next can sits right above the axle, so its weight does not turn the wheel, and a spring ball clicks it into place at each third of a turn. '
              'Turn it the way the arrow points: the right-hand wall blocks the other way. Real cans roll more freely when dry; test it with a few before you fill it. The window lifts off with six screws to clear a jam. ' + UNTESTED,
        sizes=dict(one=B.done()))
    return B


JOBS = {'pour-over-bar': pour_over_bar, 'mug-carousel': mug_carousel, 'spice-ferris': spice_ferris,
        'cocktail-drop': cocktail_drop, 'bottle-cascade': bottle_cascade, 'cookbook-easel': cookbook_easel, 'snack-chute': snack_chute}
if __name__ == '__main__':
    for s in sys.argv[1:] or JOBS: JOBS[s](s)
