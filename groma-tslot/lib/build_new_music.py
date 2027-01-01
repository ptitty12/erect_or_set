# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Music parts for 1 in T-slot posts. Our own designs.
Usage: python -I build_new_music.py [slug ...]     Writes parts/<slug>/ and catalog/<slug>.json."""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tslot as t
import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
MM = 25.4
LB = {'steel': .2836, 'al5052': .0968, 'plywood': .0247, 'acrylic': .043}       # lb/in3
FILL = .4
LIMIT = 13.95
UNTESTED = 'Nobody has built or load tested this part.'
GAP = 'Put a 1/16 in washer on each bolt between the end panel and the post, to fill the 0.06 in gap.'
box = t.box


# ---------- helpers ----------
def sh(w, dx=0, dy=0, dz=0): return w.translate((dx * MM, dy * MM, dz * MM))
def rx(w, deg, y=0, z=0): return w.rotate((0, y * MM, z * MM), (1, y * MM, z * MM), deg)
def rot2(p, deg, c=(0, 0)):
    a = math.radians(deg); y, z = p[0] - c[0], p[1] - c[1]
    return c[0] + y * math.cos(a) - z * math.sin(a), c[1] + y * math.sin(a) + z * math.cos(a)


def cyl(axis, c, r, a, b):
    """Cylinder along x, y or z from a to b; c = the other two coordinates in x, y, z order."""
    if axis == 'x':
        return cq.Workplane('YZ').center(c[0] * MM, c[1] * MM).circle(r * MM).extrude((b - a) * MM).translate((a * MM, 0, 0))
    if axis == 'y':
        return cq.Workplane('XZ').center(c[0] * MM, c[1] * MM).circle(r * MM).extrude(-(b - a) * MM).translate((0, a * MM, 0))
    return cq.Workplane('XY').center(c[0] * MM, c[1] * MM).circle(r * MM).extrude((b - a) * MM).translate((0, 0, a * MM))


def poly(plane, pts, a, b):
    """Extrude a polygon. plane yz: along x from a to b. plane xz: along y from a to b."""
    pts = [(p[0] * MM, p[1] * MM) for p in pts]
    if plane == 'yz':
        return cq.Workplane('YZ').polyline(pts).close().extrude((b - a) * MM).translate((a * MM, 0, 0))
    return cq.Workplane('XZ').polyline(pts).close().extrude(-(b - a) * MM).translate((0, a * MM, 0))


def capsule(p, q, r, a, b, plane='xz'):
    """Rounded bar between two points in a plane, extruded a to b."""
    d = math.hypot(q[0] - p[0], q[1] - p[1]); ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    w = cq.Workplane('XZ' if plane == 'xz' else 'YZ').center((p[0] + q[0]) / 2 * MM, (p[1] + q[1]) / 2 * MM)\
        .transformed(rotate=(0, 0, ang)).slot2D((d + 2 * r) * MM, 2 * r * MM)
    return w.extrude(-(b - a) * MM).translate((0, a * MM, 0)) if plane == 'xz' else w.extrude((b - a) * MM).translate((a * MM, 0, 0))


def bent(pts, th, a, b, plane='yz', r=None):
    """Sheet metal: pts is the middle line of the section. Inside bend radius = r (default the thickness)."""
    r = th if r is None else r; R = r + th / 2
    n = len(pts); L, Rr = [], []
    def u(p, q):
        d = math.hypot(q[0] - p[0], q[1] - p[1]); return (q[0] - p[0]) / d, (q[1] - p[1]) / d
    h = th / 2
    d = u(pts[0], pts[1]); L.append(('p', (pts[0][0] - d[1] * h, pts[0][1] + d[0] * h))); Rr.append(('p', (pts[0][0] + d[1] * h, pts[0][1] - d[0] * h)))
    for i in range(1, n - 1):
        d0, d1, v = u(pts[i - 1], pts[i]), u(pts[i], pts[i + 1]), pts[i]
        cr = d0[0] * d1[1] - d0[1] * d1[0]; s = 1 if cr > 0 else -1
        phi = math.acos(max(-1, min(1, d0[0] * d1[0] + d0[1] * d1[1]))); T = R * math.tan(phi / 2)
        A = (v[0] - d0[0] * T, v[1] - d0[1] * T); B = (v[0] + d1[0] * T, v[1] + d1[1] * T)
        C = (A[0] - d0[1] * R * s, A[1] + d0[0] * R * s)
        k = u(C, v)
        for lst, o in ((L, h), (Rr, -h)):
            rad = R - s * o
            f = lambda P: (C[0] + (P[0] - C[0]) * rad / R, C[1] + (P[1] - C[1]) * rad / R)
            lst += [('p', f(A)), ('a', (C[0] + k[0] * rad, C[1] + k[1] * rad), f(B))]
    d = u(pts[-2], pts[-1]); L.append(('p', (pts[-1][0] - d[1] * h, pts[-1][1] + d[0] * h))); Rr.append(('p', (pts[-1][0] + d[1] * h, pts[-1][1] - d[0] * h)))
    m = lambda p: (p[0] * MM, p[1] * MM)
    w = cq.Workplane('YZ' if plane == 'yz' else 'XZ').moveTo(*m(L[0][1]))
    for e in L[1:]:
        w = w.lineTo(*m(e[1])) if e[0] == 'p' else w.threePointArc(m(e[1]), m(e[2]))
    end = [e for e in Rr]                                     # walk the right side backwards
    w = w.lineTo(*m(end[-1][1]))
    i = len(end) - 2
    while i >= 0:
        if end[i][0] == 'a':
            w = w.lineTo(*m(end[i][2])).threePointArc(m(end[i][1]), m(end[i - 1][1])); i -= 2
        else:
            w = w.lineTo(*m(end[i][1])); i -= 1
    w = w.close()
    return w.extrude((b - a) * MM).translate((a * MM, 0, 0)) if plane == 'yz' else w.extrude(-(b - a) * MM).translate((0, a * MM, 0))


def flat_len(pts, th, r=None):
    r = th if r is None else r; s = sum(math.dist(p, q) for p, q in zip(pts, pts[1:]))
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        phi = abs((math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(b[1] - a[1], b[0] - a[0]) + math.pi) % (2 * math.pi) - math.pi)
        s += phi * (r + .42 * th) - 2 * (r + th / 2) * math.tan(phi / 2)
    return round(s, 1)


def text(s, size, depth, x, z, y, deg=0):
    """Letters facing -y, standing proud from y toward -y."""
    w = cq.Workplane('XZ').text(s, size * MM, depth * MM, font='Arial', kind='bold')
    return w.rotate((0, 0, 0), (0, 1, 0), deg).translate((x * MM, y * MM, z * MM))


def cat(*ws):
    return cq.Workplane(obj=cq.Compound.makeCompound([s for w in ws for s in w.solids().vals()]))


class P:
    """One piece, drawn where it goes."""
    def __init__(self, name, wp, mat, color=None, blank=None, bends=0, up='z', at=None, moves=None, shown=True, qty=None, taps=0, csk=0):
        self.__dict__.update(locals()); del self.__dict__['self']
        self.qty = qty or (len(at) if at else 1)

    def all(self, shift=(0, 0, 0)):
        return [sh(self.wp, *(a + b for a, b in zip(q, shift))) for q in (self.at or [(0, 0, 0)])]


def write_step(slug, p, size):
    out = ROOT / 'parts' / slug; out.mkdir(parents=True, exist_ok=True)
    f = out / (f'{slug}-{p.name}.step' if size == 'one' else f'{slug}-{p.name}-{size}-in.step')
    cq.exporters.export(p.wp, str(f), opt={'write_pcurves': False})      # about half the file size
    n = p.wp.solids().size()
    d = dict(path=f.relative_to(ROOT).as_posix(), qty=p.qty, source='ours', material=p.mat)
    v = t.volume(p.wp)
    if p.mat.startswith('print'):
        b = t.bounds(p.wp); s = [round(b[1] - b[0], 2), round(b[3] - b[2], 2), round(b[5] - b[4], 2)]
        i = 'xyz'.index(p.up); d['print_in'] = [s[k] for k in range(3) if k != i] + [s[i]]
        d['grams'] = round(v * 16.387 * 1.27 * FILL, 1)
    elif p.mat != 'bought':
        d.update(blank_in=p.blank, bends=p.bends, holes_tapped=p.taps, countersinks=p.csk,
                 weight_lb=round(v * LB[p.mat.split('-')[0]], 2))
    if p.color: d['color'] = p.color
    if p.at: d['at'] = [list(q) for q in p.at]
    if p.moves: d['moves'] = p.moves
    if not p.shown: d['shown'] = False
    ok = all(s.isValid() for s in p.wp.solids().vals()) and n == 1 and f.stat().st_size < 1.5e6
    fits = 'print_in' not in d or max(d['print_in']) * MM < 250
    return d, ok, fits, f.stat().st_size, n


def clash(items):
    """Worst shared volume between any two solids in [(name, wp)]."""
    bb = [t.bounds(w) for _, w in items]; worst, who = 0., None
    for i in range(len(items)):
        for j in range(i):
            if all(bb[i][k] < bb[j][k + 1] - 1e-4 and bb[j][k] < bb[i][k + 1] - 1e-4 for k in (0, 2, 4)):
                o = t.overlap(items[i][1], items[j][1])
                if o > worst: worst, who = o, (items[i][0], items[j][0])
    return round(worst, 5), who


def pose(p, f):
    m = p.moves
    if not m: return p.all()
    if 'slide' in m: return p.all(tuple(f * s for s in m['slide']))
    a = m['from'] + f * (m['to'] - m['from']); o = [q * MM for q in m['about']]; e = [o[k] + m['axis'][k] for k in range(3)]
    return [w.rotate(tuple(o), tuple(e), a) for w in p.all()]


def bolt_ok(ps, posts, bolts):
    """bolts = [(axis dir from post outward 'x+','x-','y-', c1, c2)]: a 1/4 in pin must clear part and slot, with metal round it."""
    part = cat(*ps); bad = 0.; metal = True
    for d, u, z, start in bolts:                             # start = post face position on that axis
        s = -1 if d[1] == '-' else 1
        a, b = sorted((start - s * .28, start + s * .16))
        pin = cyl(d[0], (u, z), .125, a, b); a, b = sorted((start, start + s * .3)); ring = cyl(d[0], (u, z), .3, a, b)
        bad += t.overlap(part, pin) + sum(t.overlap(p, pin) for p in posts)
        metal &= t.overlap(part, ring) > .008
    return round(bad, 5), metal


def finish(slug, meta, sizes):
    """sizes = {key: dict(pieces, posts, hardware, front, check, native=(bay, holes, [names]) or bolts=[...])}"""
    out = {}
    for key, s in sizes.items():
        files, oks, fit = [], [], []
        for p in s['pieces']:
            d, ok, f, size, n = write_step(slug, p, key); files.append(d); oks.append(ok); fit.append(f)
            if not ok or not f: print('  !!', p.name, 'solids', n, 'bytes', size, 'valid/fit', ok, f)
        shown = [p for p in s['pieces'] if p.shown]; moving = any(p.moves for p in shown)
        worst_pair, worst_post, reach, who = 0., 0., 99., None
        steps = (0, .25, .5, .75, 1) if moving else (0,)
        for f in steps:
            it = [(p.name, w) for p in shown for w in pose(p, f)]
            # drawn cords do not stretch, so they are only compared at rest
            a, w = clash([q for q in it if not f or q[0] not in s.get('stretchy', ())])
            if a > worst_pair: worst_pair, who = a, (w, f)
            for q in s['posts']:
                worst_post = max(worst_post, sum(t.overlap(w2, q) for n2, w2 in it))
            reach = min(reach, min(t.bounds(w2)[2] for _, w2 in it))
        c = dict(valid=all(oks), post_overlap_in3=round(worst_post, 5), piece_overlap_in3=worst_pair)
        if moving: c['positions_tested'] = len(steps)
        if any(p.mat.startswith('print') for p in s['pieces']): c['prints_fit_250_mm'] = all(fit)
        good = [c['valid'], worst_post < 1e-4, worst_pair < 1e-4, all(fit)]
        if who: print('  !! clash', who, worst_pair)
        if 'native' in s:
            bay, holes, names = s['native']
            n = t.check_native(cat(*[w for p in s['pieces'] if p.name in names for w in p.all()]), bay, holes, solids=s.get('solids', 2))
            c.update(width=n['width'], bolt_overlap_in3=n['bolt_overlap_in3']); good.append(n['ok'])
            if not n['ok']: print('  !! native', n)
        if 'bolts' in s:
            bad, metal = bolt_ok([w for p in s['pieces'] if p.shown for w in p.all()], s['posts'], s['bolts'])
            c['bolt_overlap_in3'] = bad; good += [bad < 1e-4, metal]
            if bad or not metal: print('  !! bolts', bad, metal)
        c.update(s.get('check', {})); good += s.get('tests', [])
        front = round(s['wall'] - min(reach, s.get('load_y', 99)), 1)
        c['loaded_front_from_wall_in'] = front
        if front > LIMIT and not meta['warning']: good.append(False)
        c['ok'] = bool(all(good))
        b = [f(x) for f, x in zip((min, max) * 3, zip(*[t.bounds(w) for p in shown for w in p.all()]))]
        out[key] = dict(files=files, size_in=[round(b[1] - b[0], 2), round(b[3] - b[2], 2), round(b[5] - b[4], 2)],
                        front_from_wall_in=round(s['wall'] - b[2], 1), hardware=s['hardware'], check=c)
        print(slug, key, out[key]['size_in'], json.dumps(c), 'tests', s.get('tests'), flush=True)
    (ROOT / 'catalog').mkdir(exist_ok=True)
    cat_ = dict(slug=slug, group='music', groma=None, original=True, also_fits=[], changes=[])
    cat_.update(meta); cat_['sizes'] = out
    (ROOT / 'catalog' / f'{slug}.json').write_text(json.dumps(cat_, indent=1), encoding='utf-8')


def hw(id, qty, bought=None):
    d = dict(id=id, qty=qty)
    if bought: d['bought_as'] = bought
    return d


def front_post(z0, z1): return t.post(0, z0, z1, 0)
def bay_posts(bay, z0, z1): return [t.post(s * bay / 2, z0, z1, t.NATIVE_FACE) for s in (1, -1)]
def mirror(w): return w.mirror('YZ')


# ---------- 1. now playing ----------
def now_playing():
    TH, TILT = .09, 10.
    H = 11.6                                                     # height of the back, along its face
    top = (-TH / 2, 0.)                                          # where the back meets the post tab, middle line; z=0 here
    a = math.radians(TILT)
    base = (top[0] - H * math.sin(a), top[1] - H * math.cos(a))  # back/ledge corner, middle line
    e, n = (math.sin(a), math.cos(a)), (-math.cos(a), math.sin(a))      # up the back, out of the back
    def g(u, v): return base[0] + e[0] * u + n[0] * v, base[1] + e[1] * u + n[1] * v
    LEDGE = 1.45
    pts = [g(.6, LEDGE), g(0, LEDGE), g(0, 0), top, (top[0], 1.5)]
    w = bent(pts, TH, -5.95, 5.95)
    # local tools: x, u (up the back), v (out of the back; 0 = middle of the sheet), then lean and place
    def place(q): return sh(rx(q, -TILT), 0, base[0], base[1])
    hub = (7., 6.25)
    keep = box(-5.95, 5.95, -3, .5, -1, 1.5)
    keep = keep.union(box(-5.3, 1.0, -.5, .5, .5, 9.9).edges('|Y and >Z').fillet(1.2 * MM)).union(box(-.9, .9, -.5, .5, 9, 11.0))
    w1 = w.intersect(place(keep)).union(w.intersect(box(-.9, .9, -1, 1, -1.5, 3)))
    arm = capsule((-1, hub[1]), hub, .85, -TH / 2, TH / 2)
    w1 = w1.union(place(arm))
    for r in (7.3, 8.5, 9.7, 10.9):                              # sound waves, centred on the record
        ring = cyl('y', hub, r + .17, -.3, .3).cut(cyl('y', hub, r - .17, -.3, .3))
        A = math.radians(27)
        wedge = poly('xz', [hub, (hub[0] - 14 * math.cos(A), hub[1] + 14 * math.sin(A)), (hub[0] - 14 * math.cos(A), hub[1] - 14 * math.sin(A))], -.3, .3)
        w1 = w1.cut(place(ring.intersect(wedge).intersect(box(-4.7, -.95, -1, 1, 2.0, 8.9))))
    w1 = w1.cut(place(cyl('y', hub, .13, -.3, .3)))
    BS = 2.05
    for x in (-.5, .5): w1 = w1.cut(place(cyl('y', (x, BS), .1, -.3, .3)))
    w1 = w1.cut(cyl('y', (0, .85), t.HOLE / 2, -1, 1)).clean()
    # lower stand-off: post tab, arm, then up the back
    o = -TH - .004
    q1, q2 = g(BS + .5, o), g(BS - .6, o)
    low = bent([(-TH / 2, q2[1] - 3.35), (-TH / 2, q2[1]), q2, q1], TH, -.8, .8)
    zl = [q2[1] - 2.95, q2[1] - .75]
    for z in zl: low = low.cut(cyl('y', (0, z), t.HOLE / 2, -1, 1))
    for x in (-.5, .5): low = low.cut(place(cyl('y', (x, BS), .1, -.4, .4)))
    # the turning record
    f = -TH / 2 - .06
    disc = cyl('y', hub, 5.9, f - .118, f).cut(cyl('y', hub, .19, -1, 1))
    for r in (2.6, 3.2, 3.8, 4.4, 5.0, 5.6):
        disc = disc.cut(cyl('y', hub, r + .025, f - .118, f - .098).cut(cyl('y', hub, r - .025, -1, 1)))
    lab = cyl('y', hub, 1.95, f - .118 - .08, f - .118).cut(cyl('y', hub, .19, -1, 1))
    for s, k in zip('ABCD', range(4)):
        th = math.radians(90 - 90 * k)
        lab = lab.union(text(s, .85, .08, hub[0] + 1.33 * math.cos(th), hub[1] + 1.33 * math.sin(th), f - .118 - .079, deg=90 * k))
    fk = f - .118 - .08                                          # 45 adapter knob
    kn = cyl('y', hub, .72, fk - .16, fk).cut(cyl('y', hub, .13, -1, 1))
    for k in range(3):
        c = math.radians(120 * k + 90)
        arc = cyl('y', hub, .58, -1, 1).cut(cyl('y', hub, .36, -1, 1)).intersect(
            poly('xz', [hub] + [(hub[0] + 2 * math.cos(c + d), hub[1] + 2 * math.sin(c + d)) for d in (-.75, 0, .75)], -1, 1))
        kn = kn.cut(arc)
    c0 = g(hub[1], 0)
    spin = {'axis': [0, round(n[0], 6), round(n[1], 6)], 'about': [hub[0], round(c0[0], 4), round(c0[1], 4)], 'from': 0, 'to': 270}
    B = [P('easel', w1, 'al5052-0.09', '#d9dcdf', [13.8, flat_len(pts, TH)], 3),
         P('stand-off', low, 'al5052-0.09', '#d9dcdf', [1.6, flat_len([(0, 0), (0, 3.35), (0 - 1.6, 3.35), (-1.5, 4.4)], TH)], 2),
         P('record', place(disc), 'acrylic-0.125', '#17181a', [11.8, 11.8], moves=spin),
         P('label', place(lab), 'print-pla', '#e4572e', up='y', moves=spin),
         P('knob', place(kn), 'print-pla', '#f3c623', up='y', moves=spin)]
    # a 12.4 in sleeve, 1/4 in thick, on 3/8 in pads
    v0 = TH / 2 + .375
    sleeve = place(box(-6.2, 6.2, -v0 - .25, -v0, TH / 2 + .01, TH / 2 + 12.41))
    hit = sum(t.overlap(sleeve, p.wp) for p in B)
    load_y = t.bounds(sleeve)[2]
    finish('now-playing', dict(name='Now playing', fit='one-post',
        line='A stand for the sleeve of the record that is on. A second record peeks out and turns to show the side.',
        tag='The sleeve gets a front row seat.',
        material='Aluminum 5052, 0.090 in, a black acrylic record and printed label', process='laser cut, bent, 3D printed',
        warning=None, notes='Bolts to the front slot of one post with three bolts. The black record is a sign, not a real one: turn it until side A, B, C or D is at the top. '
        'A wave washer gives it drag so it stays put. The sleeve leans on four stick-on rubber pads, 3/8 in thick, so it never rubs the turning record. The ledge is about 1 1/4 in deep: room for the sleeve that is on and the next few. '
        'It leans back 10 degrees. The record is set to the right; the sleeve needs 6 1/4 in clear on the left of the post and the record 13 in on the right. Print the label and knob flat, letters up. Grams are at 40 percent fill. ' + UNTESTED),
        {'one': dict(pieces=B, posts=[front_post(-17, 4)], wall=1.7, load_y=load_y,
            bolts=[('y-', 0, .85, 0), ('y-', 0, zl[0], 0), ('y-', 0, zl[1], 0)],
            hardware=[hw('bolt-1/4-20x3/8+nut', 3), hw('screw-10-32x3/8+nut', 2, '10-32 x 3/8 in button head screw with lock nut'),
                      hw('screw-1/4-20x1-button+locknut', 1, '1/4-20 x 1 in button head screw with nylon lock nut'),
                      hw('bushing-1/4x3/8-nylon', 1, 'nylon sleeve bushing, 1/4 in inside, 3/8 in outside, 3/16 in long'),
                      hw('wave-washer-1/4', 1, 'wave spring washer for a 1/4 in bolt'),
                      hw('rubber-pad-3/8', 4, 'stick-on rubber bumper, 3/8 in thick')],
            check=dict(sleeve_in=[12.4, 12.4], sleeve_overlap_in3=round(hit, 5), sleeve_to_letters_gap_in=round(v0 - (TH / 2 + .06 + .118 + .159), 3), lean_deg=TILT),
            tests=[hit < 1e-4])})


# ---------- 2. flip bin ----------
def flip_bin():
    TH, PLY = .09, .5
    CLOSED, OPEN, FLARE = -8., 20., 12.
    FB, HP, FLOOR = 3.0, 1.5, 5.7            # pivot to back panel face, pivot above floor, floor depth
    YP, ZP = -3.3, 0.
    # section in the bin's own frame, y toward the wall, inside faces; pivot at (0, 0)
    yb, zf = FB, -HP; yf = yb - FLOOR
    fl = math.radians(FLARE)
    BH, FH = 9.0, 6.2
    ftop = (yf - FH * math.sin(fl), zf + FH * math.cos(fl))
    h = TH / 2
    mid = [(yb + h, zf + BH), (yb + h, zf - h), (yf - h * 1.2, zf - h), (ftop[0] - h, ftop[1]), (ftop[0] - h - .62, ftop[1] + .1)]
    def place(q, ang=CLOSED): return sh(rx(q, ang), 0, YP, ZP)
    def swing(p, ang): return rot2(p, ang)[0] + YP, rot2(p, ang)[1] + ZP
    sizes = {}
    for bay in (24, 32, 37):
        X = (bay - 1.12) / 2; Xb = X - PLY - .16             # inside the cheeks, 0.16 in for washers
        IN = 2 * (Xb - PLY)
        sheet = bent(mid, TH, -Xb, Xb)
        # sound bars cut in the front, heights like a level meter
        n = int((2 * Xb - 1.6) / .8)
        for k in range(n):
            x = (k - (n - 1) / 2) * .8
            ht = 1.0 + 1.35 * abs(math.sin(k * .55) + .6 * math.sin(k * 1.3 + 1)) / 1.0
            ht = min(ht, 4.0)
            c = capsule((x, .95), (x, .95 + ht), .2, -.5, .5).rotate((0, 0, 0), (1, 0, 0), FLARE)
            sheet = sheet.cut(sh(c, 0, yf, zf))
        # screw holes into the plywood edges
        for x in (-Xb + PLY / 2, Xb - PLY / 2):
            for z in (.8, 5.0): sheet = sheet.cut(cyl('y', (x, zf + z), .09, yb - .3, yb + .5))
            for y in (yb - 1, yf + 1): sheet = sheet.cut(cyl('z', (x, y), .09, zf - .5, zf + .3))
            for z in (.9, 4.6):
                sheet = sheet.cut(sh(cyl('y', (x, z), .09, -.5, .3).rotate((0, 0, 0), (1, 0, 0), FLARE), 0, yf, zf))
        e = .012
        side_pts = [(yb - e, zf + e + .03), (yb - e, zf + 8.6), (yb - 1.2, zf + 8.6), (yb - 3.2, zf + 6.0), (yf - 5.4 * math.sin(fl) + .03, zf + 5.4), (yf + .03 + e, zf + e + .03)]
        side = poly('yz', side_pts, 0, PLY)
        side = side.edges('|X').edges('>Z').fillet(.5 * MM)
        side = side.edges(cq.selectors.BoxSelector((-MM, (yb - 3.3) * MM, (zf + 5.9) * MM), (2 * MM, (yb - 3.1) * MM, (zf + 6.1) * MM))).fillet(1.5 * MM)
        # clear the sheet's bend radius
        side = side.edges('|X').edges('<Z').chamfer(.1 * MM)
        def arc_slot(q, x0, x1):
            RS = 1.95                                        # pin sits straight above the pivot in space, slot moves past it
            a0, a1 = 90 - OPEN, 90 - CLOSED
            ring = cyl('x', (0, 0), RS + .19, x0, x1).cut(cyl('x', (0, 0), RS - .19, x0 - 1, x1 + 1))
            R = 4; w = [(0, 0)] + [(R * math.cos(math.radians(v)), R * math.sin(math.radians(v))) for v in (a0, (a0 + a1) / 2, a1)]
            s = ring.intersect(poly('yz', w, x0, x1))
            for v in (a0, a1):
                s = s.union(cyl('x', (RS * math.cos(math.radians(v)), RS * math.sin(math.radians(v))), .19, x0, x1))
            return q.cut(s)
        sidep = arc_slot(side, -.1, PLY + .1)
        sidep = sidep.cut(box(-.1, PLY + .1, -.1575, .1575, -.1575, .1575)) # square neck of a 5/16 carriage bolt
        # room inside: LP columns 12.55, singles 7.35, or a pocket for the brush
        walls = {24: [12.55], 32: [12.55, 12.55], 37: [12.55, 12.55]}[bay]
        divs = []; x = -IN / 2
        for w_ in walls: x += w_; divs.append(x); x += PLY
        spare = IN / 2 - x
        pcs, mv = [], {'axis': [1, 0, 0], 'about': [0, YP, ZP], 'from': 0, 'to': OPEN - CLOSED}
        pcs.append(P('bin', place(sheet), 'al5052-0.09', '#e9e4d8', [round(2 * Xb, 1), flat_len(mid, TH)], 3, moves=mv))
        s1 = sh(sidep, Xb - PLY); s2 = sh(sidep, -Xb)
        bl = [round(t.bounds(side)[3] - t.bounds(side)[2], 1), round(t.bounds(side)[5] - t.bounds(side)[4], 1)]
        pcs.append(P('side', place(s1), 'plywood-0.5', '#c89f6a', bl, at=[(0, 0, 0), (-2 * Xb + PLY, 0, 0)], moves=mv))
        pcs.append(P('divider', place(sh(side, divs[0])), 'plywood-0.5', '#c89f6a', bl, at=[(d - divs[0], 0, 0) for d in divs], moves=mv))
        # screw holes for dividers
        extra = sheet
        for d in divs:
            for y in (yb - 1, yf + 1): extra = extra.cut(cyl('z', (d + PLY / 2, y), .09, zf - .5, zf + .3))
            extra = extra.cut(cyl('y', (d + PLY / 2, zf + 5), .09, yb - .3, yb + .5))
        pcs[0].wp = place(extra)
        # index card for the browser: acrylic with a star or bolt on its tab
        xL = -IN / 2 + .1
        card = box(xL, xL + 12.3, -.06, .06, .05, 12.35).union(box(xL + .8, xL + 3.6, -.06, .06, 12, 13.5).edges('|Y and >Z').fillet(.4 * MM))
        star = [(math.cos(math.radians(90 + 36 * k)) * (.5 if k % 2 == 0 else .21) + xL + 2.2, math.sin(math.radians(90 + 36 * k)) * (.5 if k % 2 == 0 else .21) + 12.85) for k in range(10)]
        card = card.cut(poly('xz', star, -1, 1)).edges('|Y and <Z').fillet(.2 * MM)
        pcs.append(P('index-card', place(sh(card, 0, yb - 2.3, zf)), 'acrylic-0.125', '#f0562f', [12.3, 13.5], moves=mv))
        # cheeks: a plywood record round the pivot, with a neck to the post
        ck = cyl('x', (YP, ZP), 2.9, 0, PLY).union(poly('yz', [(.65, -3.1), (.65, 3.6), (-.15, 3.6), (YP + .4, 2.86), (YP + .4, -2.86), (-.15, -3.1)], 0, PLY))
        for r in (1.35, 2.3, 2.6):
            ck = ck.cut(cyl('x', (YP, ZP), r + .03, -.01, .05).cut(cyl('x', (YP, ZP), r - .03, -1, 1)).intersect(box(-1, 1, -9, YP + .3, -5, 5)))
        ck = ck.cut(cyl('x', (YP, ZP), .19, -1, 1)).cut(cyl('x', (YP, ZP + 1.95), .1875, -1, 1))   # bushing, stop insert
        holes = [-2.5, 3.0]
        for z in holes: ck = ck.cut(cyl('x', (.25, z), t.HOLE / 2, -1, 1))
        L_, R_ = sh(ck, -X), mirror(sh(ck, -X))
        pcs += [P('cheek-left', L_, 'plywood-0.5', '#a9763f', [7.0, 6.7]), P('cheek-right', R_, 'plywood-0.5', '#a9763f', [7.0, 6.7])]
        # records as blocks: closed they lean on the back, open they fall on the flared front
        def cg(n_rec, open_):
            T = n_rec * .15
            if not open_: p = (yb - T / 2, zf + 6.2); ang = CLOSED
            else: p = (yf + (T / 2) / math.cos(fl) - 6.2 * math.sin(fl), zf + 6.2 * math.cos(fl)); ang = OPEN
            y, z = rot2(p, ang); return y
        bal = {str(k): [round(-cg(k, False), 2), round(-cg(k, True), 2)] for k in (5, 15, 30)}
        ncol = len(walls); lps = 30 * ncol; lbs = lps * .5 + (3 if bay != 32 else 0)
        rec_open = min(swing((yf + d * 1 - 12.4 * math.sin(fl), zf + 12.4 * math.cos(fl)), OPEN)[0] for d in (0, .1))
        rec_back = swing((yb, zf + 12.4), CLOSED)[0]
        cg_wall = 1.45 - (YP + cg(30, True))
        # sleeves really clear everything, both ways
        x0 = -IN / 2 + .07
        blk = box(x0, x0 + 12.4, yb - 4.5, yb - .01, zf + .1, zf + 12.5)
        hit = sum(t.overlap(place(blk), q) for q in bay_posts(bay, -8, 14)) + t.overlap(blk, extra)
        use = {24: 'one column of LPs and one of 7 in singles', 32: 'two columns of LPs and a pocket for the brush and cloth', 37: 'two columns of LPs and one of 7 in singles'}[bay]
        sizes[str(bay)] = dict(pieces=pcs, posts=bay_posts(bay, -8, 14), wall=1.45, native=(bay, holes, ['cheek-left', 'cheek-right']), load_y=rec_open,
            hardware=[hw('bolt-1/4-20x7/8+nut', 4), hw('washer-1/4-1/16-thick', 8),
                      hw('carriage-bolt-5/16x1-3/4+locknut', 2, '5/16-18 x 1 3/4 in carriage bolt with nylon lock nut and washer'),
                      hw('bushing-5/16x3/8-bronze', 2, 'bronze sleeve bushing, 5/16 in inside, 3/8 in outside, 1/2 in long'),
                      hw('washer-5/16-nylon-1/8', 2, 'nylon washer, 5/16 in hole, 1/8 in thick'),
                      hw('screw-1/4-20x1-button', 2, '1/4-20 x 1 in button head screw, for the stops'),
                      hw('threaded-insert-1/4-20-wood', 2, '1/4-20 threaded insert for wood, 3/8 in hole, 1/2 in long or less'),
                      hw('rubber-sleeve-1/4x3/8', 2, 'rubber tube, 1/4 in inside, 3/8 in outside, 3/8 in long'),
                      hw('wood-screw-6x3/4', 12 + 3 * len(divs), '#6 x 3/4 in pan head wood screw')],
            check=dict(holds=use, swing_deg=OPEN - CLOSED, sleeve_overlap_in3=round(hit, 5), lps_at_full=lps, load_lb_estimate=lbs,
                       load_ahead_of_pivot_in_closed_open=bal, load_centre_from_wall_open_in=round(cg_wall, 1),
                       sleeve_top_to_wall_closed_in=round(1.45 - rec_back, 2), spare_column_in=round(spare, 2)),
            tests=[hit < 1e-4, rec_back < 1.2, all(a < -.3 and b > .3 for a, b in bal.values()), spare > (7.3 if bay != 32 else 2.0)])
    finish('flip-bin', dict(name='Flip bin', fit='bolt-on',
        line='A record bin that tips forward so you can flip through the covers, then tips back flat.',
        tag='Record shop rules: no rushing.',
        material='Birch plywood, 1/2 in, and aluminum 5052, 0.090 in, with acrylic index cards', process='CNC cut, laser cut, bent',
        warning='Fingers can be pinched between the bin and its side plates. A full bin moves with a thump: keep a hand on the front lip until it stops, both ways. Tether the wall before loading it.',
        notes='No latch. The pivot sits so that the weight of the records holds the bin back when it is shut, and holds it forward once the records have flopped onto the front. Worked out for 5, 15 and 30 records in each column; not tried. '
        'A bolt in a curved slot stops it at both ends, 28 degrees apart. Leave about a quarter of each column empty so there is room to flip: about 30 LPs a column. Records weigh about half a pound each. '
        'Open, the tops of the sleeves come 13.3 in from the wall, just inside the front feet, and the middle of the load stays well behind them. Leave 15 in clear above the pivot and 3 in below. '
        'The bin sits partly between the posts, so nothing can run behind it there. ' + GAP + ' The second set of washers goes under the bolt heads. ' + UNTESTED), sizes)


# ---------- 3. headphone perch ----------
def headphone_perch():
    m = 1 / MM
    W, HT, D = 112 * m, 150 * m, 58 * m                        # head
    zc = 0.
    def outline(off, y0, y1):
        """Skull: wide round top, narrower chin."""
        r = W / 2 + off
        a = cyl('y', (0, HT / 2 - W / 2), r, y0, y1)
        jaw = 40 * m + off
        b = cyl('y', (0, -HT / 2 + 40 * m), jaw, y0, y1)
        # tangent hull between the two circles
        c1, c2, r1, r2 = HT / 2 - W / 2, -HT / 2 + 40 * m, r, jaw
        s = (r1 - r2) / (c1 - c2); co = math.sqrt(1 - s * s)
        q = [(r1 * co, c1 - r1 * s), (-r1 * co, c1 - r1 * s), (-r2 * co, c2 - r2 * s), (r2 * co, c2 - r2 * s)]
        return a.union(b).union(poly('xz', q, y0, y1))
    wall = 2.4 * m; base = 5 * m
    shell = outline(0, -D, 0).cut(outline(-wall, -D - 1, -base))
    crown = box(-5, 5, -9, 9, HT / 2 - 48 * m, 9)
    lip = 7 * m
    back = outline(lip, -4 * m, 0).intersect(crown)
    # front lip grows out at 45 degrees so it prints without support
    front = None
    for k in range(7):
        s = outline((k + 1) * m, -D + (6 - k) * m, -D + (7 - k) * m).intersect(crown)
        front = s if front is None else front.union(s)
    front = front.union(outline(lip, -D, -D + 1 * m).intersect(crown))
    inner = outline(-wall / 2, -D - 1, 1)
    shell = shell.union(back).union(front.cut(inner))
    cheeks = [(-31 * m, -20 * m), (31 * m, -20 * m)]
    for c in cheeks:
        shell = shell.union(cyl('y', c, 8 * m, -D + 4 * m, -base + .01)).union(cyl('y', c, 5 * m, -D - 1.6 * m, -D + 4 * m))
        shell = shell.cut(cyl('y', c, 3 * m, -D + 14 * m, 1))
    bz = [-38 * m, 38 * m]
    for z in bz: shell = shell.cut(cyl('y', (0, z), t.HOLE / 2, -1, 1))
    shell = shell.clean()
    # faces drop inside the rim
    fy0, fy1 = -D, -D + 3.5 * m
    def face(mood):
        f = outline(-wall - .3 * m, fy0, fy1)
        for c in cheeks: f = f.cut(cyl('y', c, 5.1 * m, -9, 9))
        ez = 13 * m
        for s in (-1, 1):
            f = f.cut(cyl('y', (s * 34.5 * m, ez), 2.1 * m, -9, 9))       # holes for the glasses' pegs
            if mood == 'awake':
                f = f.cut(cyl('y', (s * 20 * m, ez), 5.5 * m, -9, 9).cut(cyl('y', (s * 20 * m + 2 * m, ez + 2.5 * m), 1.8 * m, -9, 9).union(
                    capsule((s * 20 * m + 2 * m, ez + 2.5 * m), (s * 20 * m + 2 * m, ez + 9 * m), 1. * m, -9, 9))))
            else:                                               # closed and happy
                a = cyl('y', (s * 20 * m, ez - 5 * m), 9 * m, -9, 9).cut(cyl('y', (s * 20 * m, ez - 5 * m), 6.2 * m, -9, 9)).intersect(box(-9, 9, -9, 9, ez - 1 * m, 9))
                f = f.cut(a)
        r = 17 * m if mood == 'awake' else 14 * m; mz = -24 * m
        sm = cyl('y', (0, mz), r, -9, 9)
        sm = sm.cut(cyl('y', (0, mz), r - 3.4 * m, -9, 9)).intersect(box(-9, 9, -9, 9, -9, mz - 5 * m)) if mood == 'awake' else sm.intersect(box(-9, 9, -9, 9, -9, mz - 2 * m))
        return f.cut(sm).clean()
    gl = box(-5 * m, 5 * m, fy0 - 3 * m, fy0 - .004, 13.5 * m, 17 * m)
    for s in (-1, 1):
        gl = gl.union(cyl('y', (s * 20 * m, 13 * m), 17 * m, fy0 - 3 * m, fy0 - .004)).union(cyl('y', (s * 34.5 * m, 13 * m), 2 * m, fy0 - .02, fy0 + 3 * m))
    for s in (-1, 1): gl = gl.cut(cyl('y', (s * 20 * m, 13 * m), 12.6 * m, -9, 9))
    gl = gl.clean()
    # bow tie: the cord wraps round its stem, behind the wings
    bzz = -HT / 2 - 34 * m; S = 24 * m; T_ = 5 * m
    wing = [(6 * m, 7 * m), (46 * m, 21 * m), (46 * m, -21 * m), (6 * m, -7 * m)]
    bow = poly('xz', wing, -S - T_, -S).edges('|Y').edges('>X').fillet(5 * m * MM)
    bow = bow.union(mirror(bow)).union(box(-13 * m, 13 * m, -S - T_, -S, -9 * m, 9 * m))
    for s in (-1, 1):
        for a_, b_ in ((5, 9), (0, 0), (-5, -9)):
            bow = bow.cut(capsule((s * 18 * m, a_ * m * .8), (s * 36 * m, b_ * m), .9 * m, -S - T_ - .01, -S - T_ + 1.2 * m))
    bow = bow.union(cyl('y', (0, 0), 11 * m, -S - .01, 0))
    bow = bow.union(box(-2.9 * m, 2.9 * m, 0, 2.2 * m, -10.5 * m, -5.5 * m)).union(box(-2.9 * m, 2.9 * m, 0, 2.2 * m, 5.5 * m, 10.5 * m))
    bow = bow.cut(cyl('y', (0, 0), t.HOLE / 2, -2, 1)).cut(cyl('y', (0, 0), 7.2 * m, -2, -5 * m))
    knot = box(-10 * m, 10 * m, -S - T_ - 6 * m, -S - T_, -11 * m, 11 * m).edges('|Y').fillet(5 * m * MM).edges('<Y').chamfer(1.5 * m * MM)
    knot = knot.union(cyl('y', (0, 0), 7.1 * m, -S - T_ - .01, -S - T_ + 8 * m).cut(cyl('y', (0, 0), 5.2 * m, -S - T_ + .01, 9)))
    pcs = [P('head', shell, 'print-petg', '#4cb5ab', up='y'), P('face-awake', face('awake'), 'print-petg', '#ffe3b8', up='y'),
           P('face-blissful', face('bliss'), 'print-petg', '#ffe3b8', up='y', shown=False),
           P('glasses', gl, 'print-petg', '#2b2d31', up='y'), P('bow-tie', sh(bow, 0, 0, bzz), 'print-petg', '#e4572e', up='y'), P('knot', sh(knot, 0, 0, bzz), 'print-petg', '#b83c1c', up='y')]
    room = D - 4 * m - 7 * m
    finish('headphone-perch', dict(name='Headphone perch', fit='one-post',
        line='A little head on a post that wears your headphones. The cord winds round its bow tie.',
        tag='Finally, a good listener.', material='3D printed PETG', process='3D printed',
        warning=None, notes='Bolts to the front slot of one post: two bolts for the head, behind the face, and one for the bow tie. Pull the face off to reach the bolts. The knot is a push-in cap over the bow tie bolt. '
        'The glasses push into two small holes and fit both faces. Two faces are included: awake, and lost in the music. The band sits in a groove 1.8 in wide on the crown. The ear cups rest on the cheeks, either side of the post, so leave 5 in clear each side. '
        'The cord space is 0.95 in deep behind the bow tie. Two small keys on its back sit in the post slot so it cannot turn. Print the head on its back, the faces face up, the glasses and bow tie on their fronts. Grams are at 40 percent fill. ' + UNTESTED),
        {'one': dict(pieces=pcs, posts=[front_post(-7, 5)], wall=1.7, bolts=[('y-', 0, z, 0) for z in bz] + [('y-', 0, bzz, 0)],
            hardware=[hw('bolt-1/4-20x1/2+nut', 3), hw('washer-1/4-1/16-thick', 3)],
            check=dict(head_width_in=round(W, 2), band_groove_in=round(room, 2), wall_mm=2.4, cord_space_in=round(S, 2)), tests=[room > 1.6])})


# ---------- 4. cassette ladder ----------
def cassette_ladder():
    m = 1 / MM
    W, TILT, PITCH = 132, 8., 22.; H = 4 * PITCH
    def b(x0, x1, y0, y1, z0, z1): return box(x0 * m, x1 * m, y0 * m, y1 * m, z0 * m, z1 * m)
    def unit(cell_w, cells, rows, depth, notch, cols=1):
        pitch = H / rows; wall = 2.4; rail = (W - cols * cell_w - (cols - 1) * wall) / 2
        g = .15
        u = b(-W / 2, -W / 2 + rail, -8 - depth, 0, g, H - g).edges('|Z').fillet(2.5)
        u = u.union(mirror(u))
        u = u.union(b(-18, 18, -8, 0, g, H - g))
        drop = math.tan(math.radians(TILT))
        for k in range(rows):
            z = k * pitch + 1.4 + (depth + 8) * drop             # shelf underside at the front; its back stays above the joint
            y0, y1 = -8 - depth, 0
            p = [(y0 * m, (z) * m), (y1 * m, (z - (y1 - y0) * drop) * m), (y1 * m, (z + wall - (y1 - y0) * drop) * m), (y0 * m, (z + wall) * m)]
            s = poly('yz', p, (-W / 2 + 2) * m, (W / 2 - 2) * m)
            for c in range(cols):
                xc = (c - (cols - 1) / 2) * (cell_w + wall)
                s = s.cut(cyl('z', (xc * m, y0 * m), notch * m, -1, 9))
                s = s.cut(b(xc - cell_w * .4, xc - 20 if cols == 1 else xc - 19, -38 if cols == 1 else -24, -6, -30, 200)) if cols == 1 else s
                if cols == 1: s = s.cut(b(xc + 20, xc + cell_w * .4, -38, -6, -30, 200))
            u = u.union(s)
        if cols == 2:
            y0 = -8 - depth                                      # middle wall, from the lowest shelf up, clear of the tape below
            u = u.union(poly('yz', [(y0 * m, (2 + (depth + 8) * drop) * m), (0, 2 * m), (0, (H - g) * m), (y0 * m, (H - g) * m)], -wall / 2 * m, wall / 2 * m))
        u = u.intersect(b(-W, W, -200, 10, g, H - g))
        # round pegs on the front of both rails, one a rung, for the climber
        for sx in (-1, 1):
            for k in range(4):
                u = u.union(cyl('y', (sx * (W / 2 - (5.375 if rail > 9 else 2.8)) * m, (k * PITCH + PITCH / 2) * m), 3 * m, (-8 - depth - 8) * m, (-8 - depth + 1) * m))
        return u, rail
    # bolts in the thick middle strip, reached from the front
    def drill(u, zs, depth):
        for z in zs:
            u = u.cut(cyl('y', (0, z * m), t.HOLE / 2, -1, 1)).cut(cyl('y', (0, z * m), 6.3 * m, -17 * m, -4 * m)).cut(cyl('y', (0, z * m), 3.6 * m, -9, 0))   # head, then the hex key's path
        return u.clean()
    zs, zs2 = [16., 81.4], [14., 72.7]
    tape, rail = unit(110.6, 4, 4, 52, 13)
    tape = drill(tape, zs, 52)
    cart, rail2 = unit(59., 6, 6, 40, 11, cols=2)
    cart = drill(cart, zs2, 40)
    # climber, 5 mm flat print
    px = W / 2 - 5.375; ytip = -60.
    def cap(p, q, r): return capsule(((px + p[0]) * m, p[1] * m), ((px + q[0]) * m, q[1] * m), r * m, (ytip - 6) * m, (ytip - 1) * m)
    z0 = PITCH * 6.5                                          # hand on this peg (second tape unit, third rung)
    def pt(x, z): return (x, z0 + z)
    man = cap(pt(0, 0), pt(.01, 0), 6).union(cap(pt(0, 0), pt(15, -15), 3)).union(cap(pt(16, -16), pt(19, -34), 5.5))
    man = man.union(cap(pt(24, -2), pt(24.01, -2), 8.5)).union(cap(pt(17, -14), pt(23, -6), 3))
    man = man.union(cap(pt(18, -17), pt(33, -21), 3)).union(cap(pt(33, -21), pt(40, -12), 3))
    man = man.union(cap(pt(18, -34), pt(7, -30), 3.6)).union(cap(pt(7, -30), pt(2, -38.5), 3.3)).union(cap(pt(0, -38), pt(7, -38), 2.6))
    man = man.union(cap(pt(20, -35), pt(24, -49), 3.6)).union(cap(pt(24, -49), pt(17, -60), 3.3)).union(cap(pt(15, -61), pt(22, -61), 2.6))
    man = man.union(box((px + 32) * m, (px + 50) * m, (ytip - 6) * m, (ytip - 1) * m, (z0 - 12) * m, (z0 - 1) * m).edges('|Y').fillet(1.5))   # his tape
    for dx in (37, 45): man = man.cut(cyl('y', ((px + dx) * m, (z0 - 6.5) * m), 2 * m, -9, 9))
    # headphones over the head
    hp = cyl('y', ((px + 24) * m, (z0 - 2) * m), 11.5 * m, (ytip - 6) * m, (ytip - 1) * m).cut(cyl('y', ((px + 24) * m, (z0 - 2) * m), 8.4 * m, -9, 9)).intersect(b(0, 300, -200, 0, z0 - 2, z0 + 30))
    man = man.union(hp).union(cap(pt(14.4, -4), pt(14.4, 0), 2.8)).union(cap(pt(33.6, -4), pt(33.6, 0), 2.8))
    man = man.cut(cyl('y', (px * m, z0 * m), 3.3 * m, -9, 9)).cut(cyl('y', (px * m, (z0 - 44) * m), 3.3 * m, -9, 9)).clean()
    zc = 2 * H
    pcs = [P('tape-rungs', tape, 'print-petg', '#f4a127', up='y', at=[(0, 0, 0), (0, 0, round(H * m, 5))]),
           P('cartridge-rungs', sh(cart, 0, 0, zc * m), 'print-petg', '#3f7cac', up='y'), P('climber', man, 'print-petg', '#e4572e', up='y')]
    # real things in their slots
    def lay(w, d, h, xc, z_front, front_y):                   # box lying on a sloping shelf, its back low
        q = box((xc - w / 2) * m, (xc + w / 2) * m, 0, d * m, 0, h * m)
        return sh(q.rotate((0, 0, 0), (1, 0, 0), -TILT), 0, front_y * m, z_front * m)
    hits, ytape = 0., -8 - 1 - 69.5 * math.cos(math.radians(TILT)) - 17 * math.sin(math.radians(TILT))
    dr = math.tan(math.radians(TILT)); posts = [front_post(-1, 11.5)]
    def top(z, rows, depth, k, y): return z + k * H / rows + 1.4 + (depth + 8) * dr + 2.4 - (y + 8 + depth) * dr + .15      # shelf top at y
    for k in range(4):
        tp = lay(109, 69.5, 17, 0, top(H, 4, 52, k, ytape), ytape)
        hits += sum(t.overlap(tp, q) for q in posts + pcs[0].all() + [pcs[1].wp, man])
    for k in range(6):
        for c in (-1, 1):
            for d, h in ((65, 8), (35, 8.5)):                 # Game Boy, Game Boy Advance
                yy = -8 - 1 - d * math.cos(math.radians(TILT)) - h * math.sin(math.radians(TILT))
                hits += t.overlap(lay(57, d, h, c * 30.7, top(zc, 6, 40, k, yy), yy), pcs[1].wp)
    finish('cassette-ladder', dict(name='Cassette ladder', fit='one-post',
        line='Tapes lie on the rungs of a ladder up one post, with small game cartridges at the top.',
        tag='Someone is already halfway up the B side.', material='3D printed PETG', process='3D printed',
        warning=None, notes='Bolts to the front slot of one post, two bolts a section. Each orange section is 3.46 in tall and holds four cassettes in their cases, spines out. The blue section holds twelve Game Boy or Game Boy Advance cartridges. Stack any number, in any order. '
        'Every rung slopes back 8 degrees so nothing slides out. The bolts are behind the tapes: fit them before loading. The climber hangs on the pegs at the side. Move him to mark the tape that is playing. '
        'Print each section on its back, the climber flat. The set drawn is two tape sections, one cartridge section and one climber: eight tapes and twelve cartridges. Grams are at 40 percent fill. ' + UNTESTED),
        {'one': dict(pieces=pcs, posts=posts, wall=1.7, load_y=ytape * m,
            bolts=[('y-', 0, (z + k * H) * m, 0) for k in range(3) for z in (zs if k < 2 else zs2)],
            hardware=[hw('bolt-1/4-20x3/8+nut', 6)],
            check=dict(tapes=8, cartridges=12, cassette_case_mm=[109, 69.5, 17], tape_slot_mm=[110.6, round(PITCH - 2.4, 1)], cartridge_mm=[57, 65, 8],
                       cartridge_slot_mm=[59, round(H / 6 - 2.4, 1)], held_items_overlap_in3=round(hits, 5), slope_deg=TILT, bolt_spacing_in=[round((q[1] - q[0]) * m, 2) for q in (zs, zs2)]),
            tests=[hits < 1e-4])})


# ---------- 5. guitar cradle ----------
def guitar_cradle():
    S = .1875; GAPN = 2.06; FR = .46                           # sheet, clear gap for the neck, finger radius
    fx = GAPN / 2 + FR; zp = 1.0                               # finger centre, pivot height above the plate
    yb0, yb1 = -3.0, -3.0 - S                                  # bracket front flange
    yf0 = yb1 - .0625                                          # fork flange back face
    ytip = -7.3
    # post bracket: side plate in the side slot, front flange across the front
    x0, x1 = .5, .5 + S
    pts = [(x0 + S / 2, .95), (x0 + S / 2, yb0 - S / 2), (-1.05, yb0 - S / 2)]
    br = bent(pts, S, -2.9, 1.3, plane='xz')                   # drawn in x-z, then turned so its second axis is y
    br = br.rotate((0, 0, 0), (1, 0, 0), -90)                  # (x, y, z) -> (x, z, -y)
    zlo, zhi = -1.3, 2.9
    br = sh(br, 0, 0, zlo - t.bounds(br)[4])
    if t.bounds(br)[3] > 1.5: br = br.mirror('XZ')
    side = poly('yz', [(.95, zlo), (.95, zhi), (-.3, zhi), (yb1 - .1, zp + .95), (yb1 - .1, zp - .85), (-.3, zlo)], -3, 3)
    fr = cyl('y', (0, zp), 1.05, -9, 9).union(box(-.2, 3, -9, 9, zp - .85, zp + .95))
    br = br.intersect(side).intersect(box(-3, 3, -2.7, 2, -9, 9).union(fr))
    br = br.cut(cyl('y', (0, zp), .19, -9, 0))
    LIM, RL = 20., .7
    A0, A1 = 90 - LIM, 90 + LIM
    slot = cyl('y', (0, zp), RL + .1, -9, 0).cut(cyl('y', (0, zp), RL - .1, -9, 0)).intersect(
        poly('xz', [(0, zp)] + [(3 * math.cos(math.radians(a)), zp + 3 * math.sin(math.radians(a))) for a in (A0, 90, A1)], -9, 0))
    for a in (A0, A1): slot = slot.union(cyl('y', (RL * math.cos(math.radians(a)), zp + RL * math.sin(math.radians(a))), .1, -9, 0))
    br = br.cut(slot)
    bz = [-.75, 2.35]
    for z in bz: br = br.cut(cyl('x', (.5, z), t.HOLE / 2, 0, 3))
    br = br.cut(capsule((-.55, zp), (-2.0, zp), .42, 0, 3, plane='yz')).clean()     # lightening slot
    # fork: flange up at the wrist, two prongs, tips turned up
    prof = [(yf0 - S / 2, zp + 1.05), (yf0 - S / 2, S / 2), (ytip, S / 2), (ytip, 1.35)]
    fk = bent(prof, S, -2.2, 2.2)
    PW = .25
    keep = box(-1.75, 1.75, -5.0, -3.95, -1, .4).union(box(-.85, .85, -4.1, -3, -1, .4)).union(box(-.85, .85, yf0 - S - .3, -3, -1, zp).union(cyl('y', (0, zp), .95, yf0 - S - .001, -3)))
    for s in (-1, 1): keep = keep.union(box(s * fx - PW, s * fx + PW, ytip - .3, -4.7, -1, 1.4))
    fk = fk.intersect(keep)
    fk = fk.cut(cyl('y', (0, zp), .19, -4.2, 0)).cut(cyl('y', (0, zp + RL), .1, -4.2, 0))
    for x in (-.9, .9): fk = fk.cut(cyl('z', (x, -4.5), .085, -1, .4))
    fk = fk.clean()
    # hand: two printed halves that clamp the plate
    zs = S / 2
    def finger(s):
        f = cyl('y', (s * fx, zs), FR, ytip, -4.7).union(cq.Workplane('XY').sphere(FR * MM).translate((s * fx * MM, ytip * MM, zs * MM)))
        f = f.union(cyl('z', (s * fx, ytip), FR, zs, 1.35)).union(cq.Workplane('XY').sphere(FR * MM).translate((s * fx * MM, ytip * MM, 1.35 * MM)))
        nail = box(s * fx - .2, s * fx + .2, ytip - FR - .1, ytip - FR + .05, 1.0, 1.5).edges('|Y').fillet(.18 * MM)
        return f.cut(nail)
    fist = box(-fx - FR, fx + FR, -5.05, -3.78, -.62, .98).edges('|Y').fillet(.45 * MM).edges('<Y or >Y').fillet(.2 * MM)
    hand = fist.union(finger(1)).union(finger(-1))
    for x in (-.5, .5):                                        # the two folded fingers
        k = box(x - .47, x + .47, -5.22, -4.2, -.7, 1.12).edges('|X').fillet(.4 * MM).edges('>X or <X').fillet(.14 * MM)
        hand = hand.union(k)
    # thumb across the folded fingers, underneath
    w_ = cq.Workplane('XY').center(.35 * MM, -4.42 * MM).transformed(rotate=(0, 0, 20.4)).slot2D(2.65 * MM, .74 * MM).extrude(.6 * MM).translate((0, 0, -1.02 * MM))
    w_ = w_.faces('<Z').edges().fillet(.25 * MM)
    hand = hand.union(w_)
    cl = .012
    pocket = box(-1.75 - cl, 1.75 + cl, -5.0 - cl, -3, -cl, S + cl)
    for s in (-1, 1):
        pocket = pocket.union(box(s * fx - PW - cl, s * fx + PW + cl, ytip - S / 2 - cl, -4.7, -cl, S + cl))
        pocket = pocket.union(box(s * fx - PW - cl, s * fx + PW + cl, ytip - S / 2 - cl, ytip + S / 2 + cl, 0, 1.35 + cl))
        pocket = pocket.union(box(s * fx - PW - cl, s * fx + PW + cl, ytip, ytip + .32, S, S + .24))   # inside of the bend
    hand = hand.cut(pocket)
    big = box(-9, 9, -9, 9, zs + .006, 9); lowb = box(-9, 9, -9, 9, -9, zs - .006)
    upper, lower = hand.intersect(big), hand.intersect(lowb)
    for x in (-.9, .9):
        upper = upper.cut(cyl('z', (x, -4.5), .05, 0, .62))
        lower = lower.cut(cyl('z', (x, -4.5), .065, -2, .2)).cut(cyl('z', (x, -4.5), .125, -2, -.28))
    mv = {'axis': [0, 1, 0], 'about': [0, 0, zp], 'from': -18, 'to': 18}
    # the assembled files show it level, so turn it from there
    pcs = [P('bracket', br, 'steel-0.188', '#2b2d31', [5.2, 4.2], 1), P('fork', fk, 'steel-0.188', '#6f747c', [4.0, 7.2], 3, moves=dict(mv)),
           P('hand-top', upper, 'print-petg', '#ffb347', up='z', moves=dict(mv)), P('hand-palm', lower, 'print-petg', '#ffb347', up='z', moves=dict(mv))]
    neck = box(-.95, .95, -6.6, -5.6, -9, 2.3)                 # 48 mm neck, 1 in thick
    head_ = box(-1.6, 1.6, -6.5, -5.9, zs + FR + .02, 6)
    hits = sum(t.overlap(neck, p.wp) + t.overlap(head_, p.wp) for p in pcs)
    stress = 6 * 7.5 * 1.6 / (2 * PW * S ** 2)                 # 15 lb guitar, 7.5 lb a prong, 1.6 in out from the palm
    finish('guitar-cradle', dict(name='Guitar cradle', fit='one-post',
        line='A rock horns hand that holds a guitar by its headstock. It turns to suit crooked headstocks.',
        tag='It would throw the horns, but its hands are full.', material='Mild steel, 3/16 in, inside a printed PETG hand', process='laser cut, bent, spray painted at home, 3D printed',
        warning='Not load tested. Check the bolts, and hang a bag of the same weight for a day, before trusting it with a guitar.',
        notes='Bolts to the side slot of one post, right side as drawn, with two bolts. The bracket is flat stock with one bend, so a left-hand one is the same blank bent the other way. '
        'The steel fork carries the guitar. The printed hand is a cover that clamps on with two small screws. The hand turns 18 degrees each way on its 3/8 in bolt, so both fingers touch a lopsided headstock; a small screw in a curved slot stops it. '
        'The gap between the fingers is 2.06 in. It suits most electric, acoustic and bass necks, but many classical guitar necks are 2 in or more at the nut: measure first. The fingertips stand up about 1.3 in, so lift the guitar over them. '
        'The neck hangs about 6 in in front of the post, which leaves room for a deep acoustic body. Stick thin cork or felt on the fingers: some lacquers react with plastic and rubber. '
        'Drawn at its middle position. Print both halves split side down. Grams are at 40 percent fill; use more for the fingers. ' + UNTESTED),
        {'one': dict(pieces=pcs, posts=[front_post(-3, 5)], wall=1.7, bolts=[('x+', .5, z, .5) for z in bz],
            hardware=[hw('bolt-1/4-20x1/2+nut', 2), hw('washer-1/4-1/16-thick', 2), hw('bolt-3/8-16x1+locknut', 1, '3/8-16 x 1 in hex bolt with nylon lock nut'),
                      hw('washer-3/8-nylon-1/16', 1, 'nylon washer, 3/8 in hole, 1/16 in thick'), hw('screw-10-32x5/8+locknut', 1, '10-32 x 5/8 in button head screw with lock nut'),
                      hw('screw-m3x16-plastic', 2, 'M3 x 16 mm self-tapping screw for plastic'), hw('cork-sheet-1/16', 1, 'self-stick cork sheet, 1/16 in thick')],
            check=dict(neck_gap_in=GAPN, turn_deg=[-18, 18], neck_and_head_overlap_in3=round(hits, 5), neck_front_of_post_in=6.1,
                       fork_stress_psi_with_15_lb_calculated=round(stress, -2)), tests=[hits < 1e-4])})


# ---------- 6. synth stairs ----------
def synth_stairs():
    TH, PLY, ALPHA, TR, RI = .09, .5, 30., 5.45, 1.75
    a = math.radians(ALPHA); T, N = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    add = lambda p, v, k: (p[0] + v[0] * k, p[1] + v[1] * k)
    p = [(0., 0.)]
    for k in range(3): p += [add(p[-1], N, RI)]; p += [add(p[-1], T, TR)]
    back = 1.25; dy = back - p[-1][0]; dz = 6 - p[-1][1] - 1.5
    pts = [(q[0] + dy, q[1] + dz) for q in p]
    sizes = {}
    for bay in (24, 32, 37):
        X = (bay - 1.12) / 2; Xi = X - PLY; Xs = Xi + .17
        st = bent(pts, TH, -Xs, Xs)
        wk = 1.2; n = int((2 * Xi - 1.2) / wk); xk = -n * wk / 2
        blacks = {0, 1, 3, 4, 5}
        tabs = 0
        for t_ in range(3):
            q0, q1 = pts[2 * t_], pts[2 * t_ + 1]               # bottom and top of this riser
            def loc(x0, x1, u0, u1, v0, v1):                    # u up the riser, v back along the tread
                w = box(x0, x1, v0, v1, u0, u1)
                return sh(rx(w, ALPHA), 0, q0[0], q0[1])
            for k in range(n):
                x = xk + k * wk
                if k % 7 in blacks and k < n - 1:
                    st = st.cut(loc(x + wk - .36, x + wk + .36, .42, 1.42, -.3, .3))
                if k % 7 == 6 or k % 7 == 2:                    # the lip tab: riser runs on past the bend, cut out of the tread
                    x0, x1 = x + .09, x + wk - .09
                    st = st.cut(loc(x0 - .06, x1 + .06, RI - .3, RI + .3, -.3, .56))
                    tab = box(x0, x1, -TH / 2, TH / 2, RI - .34, RI + .47).edges('|Y and >Z').fillet(.15 * MM)
                    st = st.union(sh(rx(tab, ALPHA), 0, q0[0], q0[1])); tabs += 1
        st = st.clean()
        # cheek: follows the steps, thick enough to hold a groove
        up = .55; dn = .8
        o = []
        for i, q in enumerate(pts):
            o.append(add(add(q, N, up), T, -up if i < 6 else 0))
        top = [add(add(pts[0], T, -up), N, -.35)] + o[1:]
        # drop the duplicate line points, close underneath with one long sweep
        low = [(1.3, pts[-1][1] + .3), (.68, 3.6), (.68, -4.0), (-.2, -4.0), (-1.4, -3.2), add(add(pts[0], N, -.35), T, .35)]
        top[-1] = (1.3, pts[-1][1] + .75)
        ck = poly('yz', top + low, 0, PLY)
        groove = bent(pts, TH + .02, PLY - .19, PLY + 1, r=TH - .01)
        ck = ck.cut(groove)
        holes = [-3.3, 1.2]
        for z in holes: ck = ck.cut(cyl('x', (.25, z), t.HOLE / 2, -1, 1))
        cc = (-2.3, -1.8); ck = ck.cut(cyl('x', cc, 1.0, -1, 1))   # cable hole, a jack socket ring round it
        ck = ck.cut(cyl('x', cc, 1.28, PLY - .05, PLY + .1).cut(cyl('x', cc, 1.2, -1, 1)))
        L_ = sh(ck, -X); R_ = mirror(L_)
        cb = t.bounds(ck); cbl = [round(cb[3] - cb[2], 1), round(cb[5] - cb[4], 1)]
        pcs = [P('stairs', st, 'al5052-0.09', '#f2efe8', [round(2 * Xs, 1), flat_len(pts, TH)], 5),
               P('cheek-left', L_, 'plywood-0.5', '#7a4a2b', cbl), P('cheek-right', R_, 'plywood-0.5', '#7a4a2b', cbl)]
        # small synths on every tread: 193 x 115 x 45 mm; pedals 73 x 129 x 59
        hits, across = 0., 0
        def gear(w_, d_, h_):
            nonlocal hits; c = int((2 * Xi - .2) // (w_ + .15))
            for k in range(3):
                q1 = pts[2 * k + 1]
                it = sh(rx(box(-(w_ * c + .15 * (c - 1)) / 2, (w_ * c + .15 * (c - 1)) / 2, TH / 2 + .06, TH / 2 + .06 + d_, TH / 2 + .004, h_), ALPHA), 0, *q1)
                hits += sum(t.overlap(it, z.wp) for z in pcs)
            return c
        c1, c2 = gear(7.6, 4.53, 1.77), gear(2.87, 5.08, 2.32)
        sizes[str(bay)] = dict(pieces=pcs, posts=bay_posts(bay, -8, 10), wall=1.45, native=(bay, holes, ['cheek-left', 'cheek-right']), load_y=pts[1][0] - 2.32 * math.sin(a) - TH,
            hardware=[hw('bolt-1/4-20x7/8+nut', 4), hw('washer-1/4-1/16-thick', 4), hw('rubber-feet-tape', 1, 'non-slip rubber tape, 1/2 in wide')],
            check=dict(tiers=3, slope_deg=ALPHA, tread_in=TR, small_synths_a_tier=c1, pedals_a_tier=c2, gear_overlap_in3=round(hits, 5), lip_tabs=tabs, lip_in=round(.47 - TH / 2, 2)),
            tests=[hits < 1e-4])
    finish('synth-stairs', dict(name='Synth stairs', fit='bolt-on',
        line='Three tilted steps for small synths and pedals. The cables go through the black keys.',
        tag='Climb your scales.', material='Aluminum 5052, 0.090 in, between birch plywood cheeks, 1/2 in', process='laser cut, 5 bends, CNC cut',
        warning=None, notes='One folded sheet makes all three steps. Its ends sit in a zigzag groove in each cheek, 3/16 in deep, so it needs no screws. Put the sheet between the cheeks first, then bolt the cheeks to the posts. '
        'The steps tilt 30 degrees. Small tabs, cut out of each tread and left standing in line with the riser, stop things sliding off; they add no bends. '
        'Each tread is 5.45 in deep: checked with synths 7.6 x 4.5 x 1.8 in and pedals 2.9 x 5.1 x 2.3 in. Plugs that stick straight out of the back of a pedal need the black-key holes to line up. '
        'Big holes in the cheeks take the power leads. Use a bought low-voltage pedal supply. Your own gear may differ, so measure it. ' + GAP + ' ' + UNTESTED), sizes)


# ---------- 7. speaker float ----------
def speaker_float():
    TH, DK = .125, .75
    IDR, CS, TOG = 3.225, .210, .24                            # o-ring AS568-338, toggle thickness
    inner = math.pi * IDR / 2                                  # inside length when pulled flat, roughly
    free = inner - 2 * TOG - TH - DK
    DROP = 1.05                                                # deck to catch, empty
    zt = free + TH                                             # deck top is z = 0; top flange top
    zb = -DK - DROP - TH
    FL, CX = 1.3, .72                                          # flange width, cord line from the outside face
    y0, y1 = -9.2, .55
    ys = [-8.0, -5.6, -3.2, -.8]
    E = (500., 900.)                                           # rubber, psi, a guess at 60 to 70 durometer
    kk = [8 * e * 2 * math.pi * CS ** 2 / 4 / (inner + CS) for e in E]
    lo, hi = 10., 40.
    sag = lambda W, k: W / k
    hz = lambda W, k: 3.13 / math.sqrt(W / k)
    sizes = {}
    # toggles: flat 6 mm prints, lying on their side
    def bar():
        b = capsule((-.42, 0), (.42, 0), .12, -.12, .12, plane='xz').rotate((0, 0, 0), (0, 0, 1), 90)
        return b
    top_t = bar().cut(cat(*[box(-1, 1, -.13, .13, s * .12 - .035, s * .12 + .035) for s in (1,)]))
    tas = bar().cut(box(-1, 1, -.13, .13, -.155, -.085))
    for s in (-1, 1):
        yy = s * .4
        tl = poly('yz', [(yy - .1, .0), (yy + .1, .0), (yy + .13, -.32), (yy + .2, -1.25), (yy - .2, -1.25), (yy - .13, -.32)], -.12, .12)
        for k in (-1, 0, 1): tl = tl.cut(box(-.2, -.08, yy + k * .1 - .022, yy + k * .1 + .022, -1.3, -.5)).cut(box(.08, .2, yy + k * .1 - .022, yy + k * .1 + .022, -1.3, -.5))
        tl = tl.union(box(-.12, .12, yy - .17, yy + .17, -.42, -.32))
        tas = tas.union(tl)
    tas = tas.clean()
    for bay in (24, 32, 37):
        X = (bay - 1.12) / 2
        c = bent([(X - FL, zt - TH / 2), (X - TH / 2, zt - TH / 2), (X - TH / 2, zb + TH / 2), (X - FL, zb + TH / 2)], TH, y0, y1, plane='xz')
        for y in ys:
            c = c.cut(box(X - CX - .36, X - CX + .36, y - .17, y + .17, zt - 1, zt + 1).edges('|Z').fillet(.14 * MM))
            c = c.cut(box(X - 3, X - CX + .3, y - .75, y + .75, zb - 1, zb + .4))
        # night sky window: moon and stars
        moon = cyl('x', (-5.7, 1.1), 1.25, 0, 40).cut(cyl('x', (-5.1, 1.45), 1.05, 0, 40)); c = c.cut(moon)
        for (yy, zz, r) in ((-2.6, 1.9, .42), (-3.4, .3, .28), (-7.8, 2.2, .28)):
            c = c.cut(poly('yz', [(yy + r * (1 if k % 2 == 0 else .42) * math.cos(math.radians(90 + 36 * k)), zz + r * (1 if k % 2 == 0 else .42) * math.sin(math.radians(90 + 36 * k))) for k in range(10)], 0, 40))
        holes = [zb + .6, zt - .6]
        for z in holes: c = c.cut(cyl('x', (.25, z), t.HOLE / 2, 0, 40))
        c = c.clean().edges('|Z and <X and <Y').fillet(.3 * MM)
        # the carpet
        hx = X - TH - .25
        d = box(-hx, hx, y0 + .1, y1 - .1, -DK, 0).edges('|Z').fillet(.4 * MM)
        for x in (X - CX, -X + CX):
            for y in ys: d = d.cut(box(x - .36, x + .36, y - .17, y + .17, -2, 1).edges('|Z').fillet(.14 * MM))
        ym = (y0 + y1) / 2; hy = (y1 - y0) / 2 - .1
        def frame(ix, iy, w):
            return box(-hx + ix, hx - ix, ym - hy + iy, ym + hy - iy, -.05, 1).cut(box(-hx + ix + w, hx - ix - w, ym - hy + iy + w, ym + hy - iy - w, -1, 2))
        d = d.cut(frame(1.35, .45, .1)).cut(frame(1.6, .7, .22))
        def dia(xc, r, w):
            f = lambda q: cq.Workplane('XY').polyline([((xc + q) * MM, ym * MM), (xc * MM, (ym + q) * MM), ((xc - q) * MM, ym * MM), (xc * MM, (ym - q) * MM)]).close().extrude(MM).translate((0, 0, -.05 * MM))
            return f(r).cut(f(r - w)) if w else f(r)
        cs = [0.] + [s * q for q in ((6.2,) if bay == 24 else (7.2,) if bay == 32 else (7.8,)) for s in (1, -1)]
        for xc in cs: d = d.cut(dia(xc, 3.1, .16)).cut(dia(xc, 2.2, .3)).cut(dia(xc, .8, 0))
        # o-ring pulled into a long loop
        rr = TOG / 2 + CS / 2
        za, zb_ = zt + .12, -DK - .12                          # middles of the two toggles
        path = cq.Workplane('XZ').moveTo((X - CX + rr) * MM, zb_ * MM).lineTo((X - CX + rr) * MM, za * MM).threePointArc(((X - CX) * MM, (za + rr) * MM), ((X - CX - rr) * MM, za * MM))\
            .lineTo((X - CX - rr) * MM, zb_ * MM).threePointArc(((X - CX) * MM, (zb_ - rr) * MM), ((X - CX + rr) * MM, zb_ * MM)).close()
        loop = cq.Workplane('XY').center((X - CX + rr) * MM, 0).circle(CS / 2 * .94 * MM).sweep(path)
        loop = sh(loop, 0, ys[0], 0)
        at = [(x, round(y - ys[0], 3), 0) for x in (0, round(-2 * (X - CX), 4)) for y in ys]
        mv = {'slide': [0, 0, -.8]}
        pcs = [P('end-right', c, 'al5052-0.125', '#29335c', [round(flat_len([(0, 0), (FL, 0), (FL, zt - zb - TH), (0, zt - zb - TH)], TH), 1), 9.75], 2),
               P('end-left', mirror(c), 'al5052-0.125', '#29335c', [round(flat_len([(0, 0), (FL, 0), (FL, zt - zb - TH), (0, zt - zb - TH)], TH), 1), 9.75], 2),
               P('carpet', d, 'plywood-0.75', '#b5523b', [round(2 * hx, 1), round(2 * hy, 1)], moves=mv),
               P('toggle', sh(top_t, X - CX, ys[0], za), 'print-petg', '#f3c623', up='x', at=at),
               P('tassel', sh(tas, X - CX, ys[0], zb_), 'print-petg', '#f3c623', up='x', at=at, moves=mv),
               P('loop', loop, 'bought', '#20201f', at=at)]
        s_ = [round(sag(w_, k), 2) for w_ in (lo, 25., hi) for k in kk]
        f_ = [round(hz(w_, k), 1) for w_ in (lo, 25., hi) for k in kk]
        sizes[str(bay)] = dict(pieces=pcs, posts=bay_posts(bay, -8, 9), wall=1.45, native=(bay, holes, ['end-right', 'end-left']),
            hardware=[hw('bolt-1/4-20x1/2+nut', 4), hw('washer-1/4-1/16-thick', 4), hw('o-ring-as568-338-epdm', 8, 'EPDM o-ring, size AS568-338, 3.225 in inside, 0.210 in thick, 60 or 70 durometer')],
            stretchy=('loop',), check=dict(load_lb=[10, 25, 40], sag_in_calculated=[s_[0:2][::-1], s_[2:4][::-1], s_[4:6][::-1]], bounce_hz_calculated=[f_[0:2], f_[2:4], f_[4:6]],
                       gap_to_catch_empty_in=DROP, height_free_at_ends_in=round(free, 2)),
            tests=[hi / kk[0] < DROP - .2])
    finish('speaker-float', dict(name='Speaker float', fit='bolt-on',
        line='A flying carpet for speakers or a turntable. It hangs on rubber loops, so less shake gets through.',
        tag='A whole new hertz.', material='Birch plywood, 3/4 in, aluminum 5052, 1/8 in, rubber o-rings and printed tassels', process='CNC cut, laser cut, bent, 3D printed',
        warning='The deck moves when touched. Keep speakers and turntables off its edges, and do not use it where a child or a pet can pull on it. Check the rubber loops twice a year and change any that are cracked.',
        notes='Eight o-rings go through slots in the ends and the deck. A small toggle holds each one on top and a pair of tassels holds it underneath, so no knots. Nothing hard touches the deck. '
        'If a loop breaks, the ends turn in under the deck to catch it about an inch down. Worked out for 10 to 40 lb: it should sink roughly 0.1 to 0.8 in and bounce about 3.5 to 10 times a second, which only cuts sound well above that. Rubber varies a lot, so treat those as guesses. '
        'Drawn empty. Put the load in the middle, or a speaker each side the same distance in. Things near the ends must be under 3.6 in tall, or stand clear of the last 1 3/8 in. '
        'The carpet pattern is cut 0.05 in deep. Print the toggles and tassels flat. Grams are at 40 percent fill. ' + GAP + ' ' + UNTESTED), sizes)


ALL = {'now-playing': now_playing, 'flip-bin': flip_bin, 'headphone-perch': headphone_perch, 'cassette-ladder': cassette_ladder,
       'guitar-cradle': guitar_cradle, 'synth-stairs': synth_stairs, 'speaker-float': speaker_float}

if __name__ == '__main__':
    for s in sys.argv[1:] or ALL:
        ALL[s]()
