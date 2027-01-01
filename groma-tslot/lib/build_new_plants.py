# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Plants and pets: seven original parts for 1 in T-slot posts. Our own designs, not Groma's.
Usage: python -I build_new_plants.py [slug ...]     Writes parts/<slug>/ and catalog/<slug>.json. Inches in, millimetres out."""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tslot as t
import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
MM = 25.4
YC = .25                    # side slot centre, bolt-on parts
bx = t.box
DENS = {'steel': .2836, 'rod': .2836, 'al5052': .0968, 'plywood': .0245, 'acrylic': .043}     # lb/in3
PLY, DARK, ALU, CLEAR, SAGE, RUST, BRASS, CREAM = '#d9b98a', '#2f4858', '#c9ced2', '#cfe8ee', '#7f9c7a', '#c8643c', '#d1a03f', '#f1e6d0'
WASH, BOLT38 = 'washer-1/4-1/16-thick', 'bolt-1/4-20x3/8+nut'


# ---------------------------------------------------------------- shapes
def mv(w, dx=0, dy=0, dz=0): return w.translate((dx * MM, dy * MM, dz * MM))
def turn(w, c, axis, deg):
    p = tuple(v * MM for v in c); return w.rotate(p, tuple(a + b for a, b in zip(p, axis)), deg)
def plane(ax):
    """2D axes: x -> (y, z), y -> (x, z), z -> (x, y)."""
    return {'x': cq.Workplane('YZ'), 'z': cq.Workplane('XY'),
            'y': cq.Workplane(cq.Plane((0, 0, 0), xDir=(1, 0, 0), normal=(0, -1, 0)))}[ax]
def ext(ax, a, b, draw):
    s = draw(plane(ax)).extrude((b - a) * MM)
    return s.translate({'x': (a * MM, 0, 0), 'y': (0, b * MM, 0), 'z': (0, 0, a * MM)}[ax])
def S(pts): return [(p[0] * MM, p[1] * MM) for p in pts]
def poly(ax, a, b, pts): return ext(ax, a, b, lambda w: w.polyline(S(pts)).close())
def cyl(ax, c, r, a, b): return ext(ax, a, b, lambda w: w.center(c[0] * MM, c[1] * MM).circle(r * MM))
def slot(ax, c, L, wd, ang, a, b): return ext(ax, a, b, lambda w: w.center(c[0] * MM, c[1] * MM).slot2D(L * MM, wd * MM, ang))
def ball(c, r): return cq.Workplane('XY').sphere(r * MM).translate(tuple(v * MM for v in c))
def fil(w, sel, r): return w.edges(sel).fillet(r * MM)
def one(w): return w.clean()


def leaf(ax, c, L, wd, ang, a, b, r=.06):
    """A leaf: two arcs, with the points cut round so the corner can be made."""
    def d(w):
        return w.center(c[0] * MM, c[1] * MM).transformed(rotate=(0, 0, ang)).moveTo(-L / 2 * MM, 0)\
            .threePointArc((0, wd / 2 * MM), (L / 2 * MM, 0)).threePointArc((0, -wd / 2 * MM), (-L / 2 * MM, 0)).close()
    s = ext(ax, a, b, d)
    return s.edges('|' + ax.upper()).fillet(r * MM)


# ---------------------------------------------------------------- pieces, checks, files
class Kit:
    """All the pieces of one size, in their assembled place."""
    def __init__(self, slug, size, posts, tag=''):
        self.slug, self.size, self.posts, self.tag, self.p, self.bolts = slug, size, posts, tag, [], []

    def add(self, name, w, mat, color, at=((0, 0, 0),), shown=True, fill=None, pr=None, moves=None, **kw):
        w = one(w); b = t.bounds(w); v = t.volume(w)
        f = dict(path=f'parts/{self.slug}/{self.slug}-{name}{self.tag}.step', qty=len(at), source='ours', material=mat, color=color)
        if len(at) > 1: f['at'] = [[round(q, 4) for q in a] for a in at]
        if not shown: f['shown'] = False
        if mat.startswith('print'):
            pr = pr or (0, 1, 2); d = [round(b[2 * i + 1] - b[2 * i], 2) for i in pr]
            f.update(print_in=d, grams=round(v * 16.387 * 1.27 * (fill or .35)))
        elif mat != 'bought':
            f['weight_lb'] = round(v * DENS[mat.split('-')[0]], 2)
            f.update(blank_in=kw.pop('blank'), bends=0, holes_tapped=0, countersinks=0)
        if moves: f['moves'] = moves
        f.update(kw); self.p.append(dict(name=name, w=w, at=at, f=f)); return w

    def placed(self): return [(q['name'], mv(q['w'], *a) if any(a) else q['w'], q['f'].get('moves')) for q in self.p for a in q['at']]

    def hit(self, A, B):
        """Total and list of overlaps between two lists of (name, shape); a box test first, to be quick."""
        tot, bad = 0, []
        for n, a in A:
            ba = t.bounds(a)
            for m, b in B:
                bb = t.bounds(b)
                if all(ba[i] < bb[i + 1] - 1e-4 and bb[i] < ba[i + 1] - 1e-4 for i in (0, 2, 4)):
                    v = t.overlap(a, b); tot += v
                    if v > 1e-4: bad.append(f'{n}/{m} {v:.4f}')
        return round(tot, 5), bad

    def check(self, motions=(), **more):
        al = self.placed(); L = [(n, w) for n, w, _ in al]; P = [('post', p) for p in self.posts]; r = {}; bad = []
        r['valid'] = all(s.isValid() for q in self.p for s in q['w'].solids().vals()) and all(q['w'].solids().size() == 1 for q in self.p)
        if not r['valid']: bad.append(str([(q['name'], q['w'].solids().size(), [s.isValid() for s in q['w'].solids().vals()]) for q in self.p if q['w'].solids().size() != 1 or not all(s.isValid() for s in q['w'].solids().vals())]))
        r['pieces'] = len(L)
        r['post_overlap_in3'], x = self.hit(L, P); bad += x
        tot = 0
        for i in range(len(L)):
            v, x = self.hit(L[i:i + 1], L[:i]); tot += v; bad += x
        r['piece_overlap_in3'] = round(tot, 5)
        # bolts: (axis, point on the post face, direction, thickness of the part there)
        bh = 0; held = True
        for ax, c, s, th in self.bolts:
            def rod(rad, a, b):
                a, b = sorted((a, b)); e = {'x': 0, 'y': 1, 'z': 2}[ax]; o = [c[i] for i in range(3) if i != e]
                return cyl(ax, o, rad, a, b)
            f0 = c['xyz'.index(ax)]
            v, x = self.hit([('bolt', rod(.125, f0 - s * th, f0 + s * .315))], L + P); bh += v; bad += x
            held &= sum(t.overlap(rod(.3, f0 - s * th, f0), w) for n, w in L if t.bounds(w)) > .005
        r['bolts'] = len(self.bolts); r['bolt_overlap_in3'] = round(bh, 5)
        if not held: bad.append('a bolt has nothing round it')
        # motions: name, set of moving pieces, list of functions that move them, pieces left out
        for nm, names, steps, skip in motions:
            A = [(n, w) for n, w in L if n in names]; B = [(n, w) for n, w in L if n not in names and n not in skip] + P; tot = 0
            for st in steps:
                v, x = self.hit([(n, st(w)) for n, w in A], B); tot += v; bad += [f'{nm}: {k}' for k in x]
            r[nm + '_positions'] = len(steps); r[nm + '_overlap_in3'] = round(tot, 5)
        big = [q['name'] for q in self.p if 'print_in' in q['f'] and max(q['f']['print_in']) > 250 / 25.4]
        r['prints_fit_250_mm'] = not big; bad += [f'too big to print: {b}' for b in big]
        r.update(more); bad += [k for k, v in more.items() if v is False]
        r['ok'] = not bad; r['failed'] = bad
        return r

    def out(self, chk, hardware):
        d = ROOT / 'parts' / self.slug; d.mkdir(parents=True, exist_ok=True)
        for q in self.p:
            p = ROOT / q['f']['path']; t.save(q['w'], p)
            back = t.load(p)
            if abs(t.volume(back) - t.volume(q['w'])) > 1e-3 or p.stat().st_size > 1.5e6:
                chk['ok'] = False; chk['failed'].append(f"file {p.name} {p.stat().st_size}")
        bs = [t.bounds(w) for _, w, _ in self.placed()]
        lo = [min(b[i] for b in bs) for i in (0, 2, 4)]; hi = [max(b[i] for b in bs) for i in (1, 3, 5)]
        face = t.bounds(self.posts[0])[2]
        chk['front_inside_front_feet'] = 1.7 + face - lo[1] <= 13.95
        if not chk['front_inside_front_feet']: chk['ok'] = False
        print(self.slug, self.size, json.dumps(chk), flush=True)
        return dict(files=[q['f'] for q in self.p], size_in=[round(h - l, 2) for h, l in zip(hi, lo)],
                    front_from_wall_in=round(1.7 + face - lo[1], 2), hardware=hardware, check=chk)


def write(slug, sizes, **k):
    d = dict(slug=slug, name=k['name'], group='plants-pets', line=k['line'], tag=k['tag'], groma=None, original=True, fit=k['fit'], also_fits=[],
             material=k['material'], process=k['process'], changes=['New part, our own design.'], warning=k['warning'], notes=k['notes'], sizes=sizes)
    (ROOT / 'catalog').mkdir(exist_ok=True)
    (ROOT / 'catalog' / f'{slug}.json').write_text(json.dumps(d, indent=1), encoding='utf-8')


def H(id, qty, bought=None): return dict(id=id, qty=qty, **({'bought_as': bought} if bought else {}))
def bay_posts(bay, z0, z1): return [t.post(s * bay / 2, z0, z1, t.NATIVE_FACE) for s in (1, -1)]
def side_bolts(bay, zs, th): return [('x', (s * (bay / 2 - .5), YC, z), s, th) for s in (1, -1) for z in zs]
UNBUILT = 'Nobody has built or load tested this part. '


def tipping(front, high):
    """Tipping sums for one 15 lb cat. No credit is given for the weight of the wall itself."""
    cat, foot = 15., 13.95
    pull = 1.5 * cat                                   # hauling itself up by its claws, straight out from the wall
    return dict(cat_lb=cat, front_edge_from_wall_in=round(front, 2), landing_load_lb=3 * cat,
                landing_moment_holding_the_wall_back_inlb=round(3 * cat * (foot - front)),
                claw_pull_lb=pull, perch_height_in=high, claw_moment_tipping_inlb=round(pull * high),
                tether_pull_79_in_frame_lb=round(pull * high / 79, 1), tether_pull_55_in_frame_lb=round(pull * high / 55, 1),
                wall_weight_that_would_balance_it_without_tethers_lb=round(pull * high / (foot - 3)))


CAT_WARN = ('Fit the anti-tip tethers to studs before a cat uses this. Worked out for one 15 lb cat, and not tested with any animal. Landing on it presses the wall down '
            'behind the front feet. But a cat that hauls itself up by its claws pulls outward: we took 22 lb at 48 in above the floor, a tipping moment of about 1,080 in-lb. An empty wall may not '
            'resist that by its own weight, so the tethers must (about 14 lb of pull on a 79 in frame, 20 lb on a 55 in one). Keep its highest edge 48 in or lower. Never use it without tethers. ')


# ---------------------------------------------------------------- 1 cat perch
def cat_perch(slug):
    sizes = {}
    T = .75
    for bay in (32, 37):
        hw = (bay - 1.12) / 2; xi = hw - T; K = Kit(slug, bay, bay_posts(bay, -17, 8), f'-{bay}-in'); DZ = -9.
        inner = 2 * xi - T; xm = -xi + .385 * inner + T / 2                 # middle of the riser
        # cheek: a sleeping cat seen from the side, head to the room. The step's cheek is the same board, 9 in lower
        def side(w):
            w = w.moveTo(1.1 * MM, -5.7 * MM).lineTo(1.1 * MM, 2.6 * MM).threePointArc((.2 * MM, 4.0 * MM), (-1.6 * MM, 4.1 * MM))
            w = w.spline(S([(-4.2, 2.6), (-6.7, 2.3)]), tangents=[(-1, -.75), (-1, .35)], includeCurrent=True)
            w = w.lineTo(-7.25 * MM, 4.7 * MM).lineTo(-8.55 * MM, 3.55 * MM).lineTo(-9.75 * MM, 3.55 * MM).lineTo(-11.05 * MM, 4.7 * MM).lineTo(-11.4 * MM, 2.3 * MM)
            return w.threePointArc((-11.55 * MM, .5 * MM), (-10.6 * MM, -1.3 * MM)).spline(S([(-5, -3.2), (-1.4, -5.7)]), tangents=[(1, -.35), (1, -.2)], includeCurrent=True).close()
        ch = ext('x', xi, hw, side)
        ch = fil(ch, cq.selectors.BoxSelector((0, -7.3 * MM, 3.4 * MM), (999, -7.2 * MM, 6 * MM)), .22)
        ch = fil(ch, cq.selectors.BoxSelector((0, -11.1 * MM, 3.4 * MM), (999, -11.0 * MM, 6 * MM)), .22)
        ten = [(-9.4, -7.4), (-3.9, -1.9)]                                # tenon places along y
        for a, b in ten: ch = ch.cut(bx(xi - 1, hw + 1, a - .005, b + .005, -T - .005, .005))
        for z in (2.5, -4.5): ch = ch.cut(cyl('x', (YC, z), t.HOLE / 2, xi - 1, hw + 1))
        K.add('cheek', ch, 'plywood-0.75', PLY, at=[(0, 0, 0), (-(2 * hw - T), 0, DZ)], blank=[12.7, 10.4])
        K.bolts = [('x', (bay / 2 - .5, YC, z), 1, .81) for z in (2.5, -4.5)] + [('x', (-bay / 2 + .5, YC, z + DZ), -1, .81) for z in (2.5, -4.5)]
        # riser between the levels, with the scratch mat on the step side
        rs = ext('x', xm - T / 2, xm + T / 2, lambda w: w.polyline(S([(.6, 0), (.6, DZ - 3.2), (-2, DZ - 3.2), (-10.2, DZ - 2.0), (-11.2, DZ - 1), (-11.2, 0)])).close())
        rs = fil(rs, '|X', .2)
        for a, b in ten:
            rs = rs.cut(bx(xm - 1, xm + 1, a - .005, b + .005, DZ - T - .005, DZ + .005))
        # the perch deck sits in a 3/8 in deep step along the riser's top, so the top is flush
        rs = rs.cut(bx(xm, xm + 1, -12, 1, -T, 1))
        K.add('riser', rs, 'plywood-0.75', PLY, blank=[round(3.2 - DZ, 1), 11.8])
        def deck(x0, x1, z, left, right, through):
            d = bx(x0, x1, -11.2, .6, z - T, z)
            for a, b in ten:
                if left: d = d.union(bx(x0 - T, x0 + .01, a, b, z - T, z))
                if right: d = d.union(bx(x1 - .01, x1 + T, a, b, z - T, z))
            return d
        K.add('perch', deck(xm, xi, 0, False, True, 0), 'plywood-0.75', PLY, blank=[round(xi - xm + T, 1), 11.8])
        K.add('step', deck(-xi, xm - T / 2, DZ, True, True, 0), 'plywood-0.75', PLY, blank=[round(xm + xi + T, 1), 11.8])
        # back board: the beam that ties both ends together
        r, l, y0, y1 = xi, -xi, .6, 1.1
        bk = ext('y', y0, y1, lambda w: w.moveTo(l * MM, -12.4 * MM).lineTo((xm + 1.5) * MM, -12.4 * MM)
                 .spline(S([(xm + 4.5, -9.0), (r, -5.2)]), tangents=[(1, .2), (1, .1)], includeCurrent=True).lineTo(r * MM, 2.4 * MM)
                 .threePointArc(((xm + r) / 2 * MM, 5.6 * MM), (xm * MM, 2.4 * MM))
                 .spline(S([(xm - 3.5, -3.4), (l, -5.2)]), tangents=[(-.3, -1), (-1, .0)], includeCurrent=True).close())
        K.add('back', bk, 'plywood-0.5', DARK, blank=[round(2 * xi, 1), 18.0])
        def lip(x0, x1, z):
            n = max(3, round((x1 - x0) / 3.0)); p = (x1 - x0) / n
            w0 = bx(x0, x1, -11.7, -11.2, z - T, z + .55)
            for i in range(n): w0 = w0.union(cyl('y', (x0 + (i + .5) * p, z + .55), p * .33, -11.7, -11.2))      # toe beans
            return w0
        K.add('perch-lip', lip(xm, xi, 0), 'plywood-0.5', DARK, blank=[round(xi - xm, 1), 2.4])
        K.add('step-lip', lip(-xi, xm - T / 2, DZ), 'plywood-0.5', DARK, blank=[round(xm + xi, 1), 2.4])
        K.add('pad', fil(bx(xm + .45, xi - .1, -11.05, .15, .01, 1.26), '|Z or >Z', .4), 'bought', RUST)
        K.add('scratch-mat', bx(xm - T / 2 - .26, xm - T / 2 - .01, -10.6, -.6, DZ + .3, -.4), 'bought', '#b79a6b')
        tip = tipping(1.45 + 11.7, 48)
        c = K.check(perch_in=[round(xi - xm - .1, 1), 11.8], step_up_in=9.0, step_in=[round(xm - T / 2 - .26 + xi, 1), 11.8],
                    closed_holes_a_paw_could_enter=0, tipping=tip, landing_inside_front_feet=tip['landing_moment_holding_the_wall_back_inlb'] > 0)
        sizes[str(bay)] = K.out(c, [H('bolt-1/4-20x1-1/8+nut', 4, '1/4-20 x 1-1/8 in button head bolt with 10 series T-nut'), H(WASH, 8), H('screw-wood-8x1-1/2', 26, 'No. 8 x 1-1/2 in flat head wood screws'),
            H('cat-pad', 1, 'Foam pad 1-1/4 in thick with a washable cover, cut to the perch'), H('hook-and-loop-tape', 3, 'Adhesive hook-and-loop tape, 1 in wide, per foot'),
            H('sisal-mat', 1, 'Woven sisal mat, about 1/4 in thick, cut to 10 x 8-1/4 in')])
    write(slug, sizes, name='Cat perch', fit='bolt-on', tag='First class, with a boarding step.',
        line='A padded perch and a lower step for one cat, with a scratch mat on the riser between them.',
        material='Plywood, 3/4 in and 1/2 in', process='CNC or laser cut, tenons glued and screwed, oiled',
        warning=CAT_WARN,
        notes=UNBUILT + 'Both end boards are the same board: a dozing cat in profile, set 9 in lower for the step. The paw-toe lips stop the pad sliding. The front edge is inside the front feet, so weight on it cannot tip the wall by itself. '
        'There are no closed holes for a head or paw. Bolt heads sit in front of the back board, so all four can be reached with the pad off. Put one 1/16 in washer between each end board and the post and one under each bolt head. '
        'Round over every edge, glue the mat down flat with no loose strands, and cut it back when it frays. Leave 14 in of clear air above the perch. Check the bolts monthly.')


# ---------------------------------------------------------------- 2 cat porthole
def cat_porthole(slug):
    sizes = {}; T = .5; Ht = 12.6; F0, F1 = -11.2, -10.7
    for bay in (32, 37):
        hw = (bay - 1.12) / 2; xi = hw - T; K = Kit(slug, bay, bay_posts(bay, -3, 22), f'-{bay}-in'); px = hw - 5.5; pz = 6.3
        ten = [(-9.2, -7.2), (-3.6, -1.6)]
        end = bx(xi, hw, F1, 1.1, 0, Ht)
        for a, b in ten:
            for z in (0, Ht - T): end = end.cut(bx(xi - 1, hw + 1, a - .005, b + .005, z - .005, z + T + .005))
        for z in (2.3, 10.3): end = end.cut(cyl('x', (YC, z), t.HOLE / 2, xi - 1, hw + 1))
        K.add('end', end, 'plywood-0.5', DARK, at=[(0, 0, 0), (-(2 * hw - T), 0, 0)], blank=[11.8, Ht])
        K.bolts = side_bolts(bay, (2.3, 10.3), .56)
        d = bx(-xi, xi, F1, .6, 0, T)
        for a, b in ten: d = d.union(bx(-hw, hw, a, b, 0, T))
        K.add('floor', d, 'plywood-0.5', PLY, blank=[round(2 * hw, 1), 11.3])
        top = mv(d, 0, 0, Ht - T)
        for x in (-2.4, 2.4): top = top.cut(cyl('z', (x, -6.0), .09, Ht - 1, Ht + 1))
        K.add('roof', top.cut(cyl('z', (0, -6.0), .3, Ht - 1, Ht + 1)), 'plywood-0.5', DARK, blank=[round(2 * hw, 1), 11.3])
        K.add('back', bx(-xi, xi, .6, 1.1, 0, Ht), 'plywood-0.5', DARK, blank=[round(2 * xi, 1), Ht])
        fr = fil(bx(-hw, hw, F0, F1, 0, Ht), '|Y', .6)
        for x in (-px, px): fr = fr.cut(cyl('y', (x, pz), 4.0, F0 - 1, F1 + 1))
        fr = fr.cut(cyl('y', (0, 5.4), 2.3, F0 - 1, F1 + 1))
        for x, z, r in ((1.9, 9.0, .12), (2.35, 9.65, .1), (1.85, 10.3, .14), (2.3, 11.0, .1), (-1.9, 9.3, .12), (-2.35, 10.0, .1), (-1.95, 10.7, .14)):       # bubbles: air holes under 0.3 in
            fr = fr.cut(cyl('y', (x, z), r, F0 - 1, F1 + 1))
        sc = [(s * x, z) for s in (1, -1) for x, z in ((hw - .8, .25), (hw - .8, Ht - .25), (4.0, .25), (4.0, Ht - .25))]
        for x, z in sc: fr = fr.cut(cyl('y', (x, z), .09, F0 - 1, F1 + 1))
        bolts8 = [(math.cos(math.radians(22.5 + 45 * i)), math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]
        for x in (-px, px):
            for u, v in bolts8: fr = fr.cut(cyl('y', (x + 4.4 * u, pz + 4.4 * v), .085, F0 - 1, F1 + 1))
        for u, v in bolts8[::2]: fr = fr.cut(cyl('y', (2.72 * u, 5.4 + 2.72 * v), .085, F0 - 1, F1 + 1))
        K.add('front', fr, 'plywood-0.5', '#3f7f8c', blank=[round(2 * hw, 1), Ht])
        # porthole ring: a flange on the front and a sleeve that covers the cut edge
        def ring(x, z, ro, rs, ri, br, nb, y1):
            q = cyl('y', (x, z), ro, F0 - .22, F0 - .005)
            q = q.edges('<Y').chamfer(.09 * MM)
            q = q.union(cyl('y', (x, z), rs, F0 - .1, y1)).cut(cyl('y', (x, z), ri, F0 - 1, y1 + 1))
            q = q.edges(cq.selectors.RadiusNthSelector(0)).edges('>Y or <Y').fillet(.07 * MM)
            for u, v in nb: q = q.cut(cyl('y', (x + br * u, z + br * v), .09, F0 - 1, y1 + 1))
            return q
        K.add('porthole-ring', ring(px, pz, 4.75, 3.98, 3.75, 4.4, bolts8, F1), 'print-petg', BRASS, at=[(0, 0, 0), (-2 * px, 0, 0)], fill=.4, pr=(0, 2, 1))
        w = cyl('y', (0, 5.4), 3.05, F0 - .37, F0 - .13).edges('<Y').chamfer(.09 * MM).cut(cyl('y', (0, 5.4), 2.1, F0 - 1, 0))
        for u, v in bolts8[::2]: w = w.cut(cyl('y', (2.72 * u, 5.4 + 2.72 * v), .09, F0 - 1, F1 + 1))
        K.add('window-ring', w, 'print-petg', BRASS, fill=.4, pr=(0, 2, 1))
        g = cyl('y', (0, 5.4), 3.0, F0 - .13, F0 - .005)
        for u, v in bolts8[::2]: g = g.cut(cyl('y', (2.72 * u, 5.4 + 2.72 * v), .1, F0 - 1, F1 + 1))
        K.add('window', g, 'acrylic-0.125', CLEAR, blank=[6.0, 6.0])
        # conning tower and a periscope that turns
        ov = lambda a, b: (lambda q: q.center(0, -6.0 * MM).slot2D(a * MM, b * MM, 0))
        tw = ext('z', Ht, Ht + 2.6, ov(6.6, 3.4)).edges('>Z').fillet(.12 * MM).cut(ext('z', Ht - 1, Ht + 2.45, ov(6.36, 3.16)))
        for x in (-2.4, 2.4): tw = tw.union(cyl('z', (x, -6.0), .3, Ht, Ht + 2.5)).cut(cyl('z', (x, -6.0), .07, Ht - 1, Ht + 1))
        tw = tw.cut(cyl('z', (0, -6.0), .39, Ht, Ht + 3))
        for x in (-1.7, 0, 1.7): tw = tw.union(cyl('y', (x, Ht + 1.3), .42, -7.82, -7.65)).cut(cyl('y', (x, Ht + 1.3), .26, -8, -7.72))
        K.add('tower', tw, 'print-petg', '#3f7f8c', fill=.5)
        zt = Ht + 2.6
        pe = cyl('z', (0, -6.0), .375, zt - .42, zt + 3.6).union(cyl('z', (0, -6.0), .55, zt + .01, zt + .22))
        pe = pe.union(ball((0, -6.0, zt + 3.6), .375)).union(cyl('y', (0, zt + 3.6), .375, -7.1, -6.0)).union(cyl('y', (0, zt + 3.6), .46, -7.4, -7.1)).cut(cyl('y', (0, zt + 3.6), .24, -8, -7.3))
        pe = pe.cut(bx(-1, -.31, -8, -4, zt - 1, zt + 5)).cut(cyl('z', (0, -6.0), .065, zt - 1, zt + .5))
        M = dict(axis=[0, 0, 1], about=[0, -6.0, zt])
        M.update({'from': -90, 'to': 90})
        K.add('periscope', pe, 'print-petg', BRASS, fill=.5, pr=(1, 2, 0), moves=M)
        tip = tipping(1.45 + 11.57, 48)
        c = K.check([('periscope_turn', ('periscope',), [lambda w, a=a: turn(w, (0, -6.0, zt), (0, 0, 1), a) for a in (-90, -45, 45, 90)], ())],
                    doorway_in=7.5, inside_height_in=round(Ht - 1, 2), inside_depth_in=11.3, ways_out=2, landing_inside_front_feet=tip['landing_moment_holding_the_wall_back_inlb'] > 0, largest_small_hole_in=.28, tipping=tip)
        sizes[str(bay)] = K.out(c, [H('bolt-1/4-20x7/8+nut', 4, '1/4-20 x 7/8 in button head bolt with 10 series T-nut'), H(WASH, 8), H('insert-m4-wood', 8), H('screw-m4x16-button', 8),
            H('screw-m4x20-button', 20, 'M4 x 20 mm button head screws, for the rings'), H('nut-m4-cap', 20), H('screw-m4x20-pan', 3), H('washer-m4-wide', 1, 'M4 penny washer, 20 mm across'),
            H('screw-wood-8x1-1/4', 24, 'No. 8 x 1-1/4 in flat head wood screws'), H('carpet-strip', 1, 'Low-pile carpet or fleece mat, cut to the floor')])
    write(slug, sizes, name='Cat porthole', fit='bolt-on', tag='Dive, dive, nap.',
        line='A submarine-shaped tunnel for one cat, with two round doorways, a window and a periscope that turns.',
        material='Plywood, 1/2 in, printed rings and tower, acrylic window', process='CNC or laser cut, glued and screwed, 3D printed',
        warning=CAT_WARN,
        notes=UNBUILT + 'Both doorways are 7-1/2 in across and always open, so there are two ways out. The bubble holes are air holes under 0.3 in, too small for a toe. The sleeve on each ring covers the cut edge of the plywood. '
        'Measure your cat: one that is broad across the chest needs a bigger doorway. The front comes off with eight screws, for cleaning and to reach the four post bolts. Put a 1/16 in washer between each end and the post and one under each bolt head. Cap nuts go inside, so nothing sharp points in. '
        'The periscope is held from below by a screw and a wide washer, so it cannot be knocked off. Expect the cat to use the roof too. Print fill 40 to 50 percent. Print the rings front face down.')


# ---------------------------------------------------------------- 3 drip cascade
def drip_cascade(slug):
    K = Kit(slug, 'one', [t.post(0, -24, 7, 0)]); R, WT, HP, PX, PY, DZ = 3.0, .11, 4.6, 3.2, -3.4, 6.4
    PET = 'print-petg'; GREY, PINK = '#8fa3b0', '#e7a9a0'
    LOW = 2 * DZ
    def pot(s):
        """Elephant facing -s. Drawn for s = +1 (pot on the right, trunk to the left), then mirrored."""
        o = cyl('z', (PX, PY), R, 0, HP).edges('<Z').chamfer(.12 * MM)
        o = o.union(bx(-.5, 5.0, -.35, 0, 0, HP)).union(bx(1.3, 5.0, -1.6, -.2, 0, HP)).union(bx(-.115, .115, -.1, .08, 0, HP))
        o = o.union(cyl('x', (PY, .72), .73, -.22, .8).intersect(bx(-1, 2, -9, 0, 0, 9)))                    # socket for the trunk
        for a in (math.radians(140), math.radians(220)):                                                   # eyes, each with a dimple
            e = cyl('x', (0, 0), .34, -.03, .19).edges('>X').fillet(.07 * MM).cut(cyl('x', (.03, .03), .15, .1, 1)).rotate((0, 0, 0), (0, 0, 1), math.degrees(a))
            o = o.union(mv(e, PX + 2.95 * math.cos(a), PY + 2.95 * math.sin(a), 3.1))
        o = o.cut(cyl('z', (PX, PY), R - WT, .14, HP + 1)).cut(cyl('x', (PY, .72), .515, -1, .16)).cut(cyl('x', (PY, .72), .2, -1, 1.2))
        for i in range(6):                                                                                 # feet that hold the soil grid up
            a = math.radians(30 + 60 * i); o = o.union(cyl('z', (PX + 2.45 * math.cos(a), PY + 2.45 * math.sin(a)), .16, .1, .95))
        o = o.cut(fil(bx(-.5, 1.4, PY - .55, PY + .55, HP - .5, HP + 1), '|X and <Z', .2))                      # overflow notch over the trunk
        o = o.union(poly('z', 0, 3.6, [(PX - .2, PY - R + .06), (PX - .34, PY - R - .24), (PX + .34, PY - R - .24), (PX + .2, PY - R + .06)]))     # dovetail for the ear
        for z in (1.7, 3.8): o = o.cut(cyl('y', (0, z), t.HOLE / 2, -.6, 1))
        tail = cyl('x', (PY, 2.6), .5, PX + R - .15, PX + R + .22).cut(cyl('x', (PY, 2.6), .28, PX + R, PX + R + 1))                     # a loop of a tail
        return o.union(tail) if s > 0 else o.union(tail).mirror('YZ')
    def trunk(s):
        path = plane('y').spline(S([(.13, .72), (-.3, .7), (-.92, .16), (-1.12, -.7), (-1.28, -1.9)]), tangents=[(-1, 0), (-.12, -1)])
        path = path.translate((0, PY * MM, 0))
        sec = lambda r: cq.Workplane('YZ', origin=(.13 * MM, 0, 0)).center(PY * MM, .72 * MM).circle(r * MM).sweep(path)
        o = sec(.5)
        w = path.val()
        for u in (.3, .42, .54, .66, .78, .9):                                                              # wrinkles
            p, d = w.positionAt(u), w.tangentAt(u); o = o.union(cq.Workplane(cq.Plane(p, normal=d)).circle(.56 * MM).extrude(.1 * MM, both=False))
        o = o.cut(sec(.2)).cut(bx(-3, 3, PY + .41, PY + 2, -5, 5)).cut(bx(.15, 1, -9, 9, -5, 5))
        return o if s > 0 else o.rotate((0, PY * MM, 0), (0, PY * MM, 1), 180)
    def ear(s):
        y0, y1 = PY - R - .40, PY - R - .02
        o = ext('y', y0, y1, lambda w: w.moveTo((PX - 1.0) * MM, 3.9 * MM).spline(S([(PX + .6, 4.35), (PX + 1.7, 3.0), (PX + 1.1, 1.3), (PX + .1, .55), (PX - .6, 1.6)]), includeCurrent=True).close())
        o = o.cut(ext('y', y0 - 1, y0 + .06, lambda w: w.moveTo((PX - .5) * MM, 3.55 * MM).spline(S([(PX + .55, 3.9), (PX + 1.3, 2.9), (PX + .8, 1.65), (PX + .1, 1.1), (PX - .3, 1.8)]), includeCurrent=True).close()))
        o = o.cut(poly('z', -1, 3.62, [(PX - .19 - .015, PY - R + .06), (PX - .355, PY - R - .255), (PX + .355, PY - R - .255), (PX + .205, PY - R + .06)]))
        return o if s > 0 else o.mirror('YZ')
    two = [(0, 0, 0), (0, 0, -LOW)]; mid = [(0, 0, 0)]
    K.add('elephant-right', pot(1), PET, GREY, at=two, fill=.45); K.add('elephant-left', mv(pot(-1), 0, 0, -DZ), PET, GREY, fill=.45)
    K.add('trunk-right', trunk(1), PET, GREY, at=two, fill=.6, pr=(0, 2, 1)); K.add('trunk-left', mv(trunk(-1), 0, 0, -DZ), PET, GREY, fill=.6, pr=(0, 2, 1))
    K.add('ear-right', ear(1), PET, PINK, at=two, fill=.4, pr=(0, 2, 1)); K.add('ear-left', mv(ear(-1), 0, 0, -DZ), PET, PINK, fill=.4, pr=(0, 2, 1))
    g = cyl('z', (PX, PY), R - WT - .04, .96, 1.08)
    for i in range(-4, 5):
        h = math.sqrt(2.5 ** 2 - (i * .55) ** 2)
        g = g.cut(slot('z', (PX, PY + i * .55), 2 * h, .1, 0, 0, 2))
    K.add('soil-grid', g, PET, CREAM, at=[(0, 0, 0), (-2 * PX, 0, -DZ), (0, 0, -LOW)], fill=1)
    # peanut tub on a bracket
    z0, h, ty = -LOW - DZ, 3.75, -3.1; zt = z0 + h
    def nut(r, a, b):
        q = cyl('z', (-2.2, ty), r, a, b).union(cyl('z', (2.2, ty), r, a, b))
        return q.union(poly('z', a, b, [(-1.3, ty - r * .82), (-.5, ty - r * .62), (.5, ty - r * .62), (1.3, ty - r * .82), (1.3, ty + r * .82), (.5, ty + r * .62), (-.5, ty + r * .62), (-1.3, ty + r * .82)]))
    tub = nut(2.45, z0, zt).edges('<Z').chamfer(.1 * MM).union(cyl('x', (ty, z0 + 2.95), .3, 4.5, 5.0)).cut(nut(2.34, z0 + .12, zt + 1)).cut(cyl('x', (ty, z0 + 2.95), .2, 4, 6))
    tub = tub.union(cyl('x', (ty, z0 + 2.95), .34, 4.85, 4.95).cut(cyl('x', (ty, z0 + 2.95), .2, 4, 6)))
    tub = tub.cut(bx(-.96, .96, -5.05, -4.75, z0 - 1, z0 + .06))                                               # a groove that drops over the bracket's lip
    K.add('peanut-tub', tub, PET, '#d8a657', fill=1)
    cav = t.volume(nut(2.34, z0 + .12, z0 + 2.75))
    lid = nut(2.45, zt + .005, zt + .13).union(nut(2.30, zt - .15, zt + .05).cut(nut(2.18, zt - 1, zt + .02)))
    lid = lid.cut(cyl('z', (-1.28, ty), .74, zt - 1, zt + 1)).union(cyl('z', (-3.25, ty), .3, zt + .1, zt + .4)).cut(cyl('z', (-3.25, ty), .145, zt - 1, zt + 1))
    K.add('peanut-lid', lid, PET, '#e6bf7c', fill=1)
    ck = cyl('z', (-3.25, ty), .47, z0 + .13, z0 + 1.9); K.add('cork', ck.cut(cyl('z', (-3.25, ty), .125, z0 + 1.1, z0 + 3)), 'bought', '#c69c6d', moves=dict(slide=[0, 0, 1.6]))
    fl = cyl('z', (-3.25, ty), .12, z0 + 1.12, z0 + 4.6).cut(bx(-5, 0, ty + .09, ty + 1, z0, z0 + 9))
    pn = cyl('y', (-3.25, z0 + 4.85), .36, ty - .11, ty + .09).union(cyl('y', (-3.25, z0 + 5.38), .3, ty - .11, ty + .09))
    K.add('peanut-float', fl.union(pn), PET, RUST, fill=1, pr=(0, 2, 1), moves=dict(slide=[0, 0, 1.6]))
    br = poly('x', -.9, .9, [(0, z0 + 2.9), (-.3, z0 + 2.9), (-.3, z0 - .01), (-4.8, z0 - .01), (-4.8, z0 + .05), (-5.0, z0 + .05), (-5.0, z0 - .3), (-.3, z0 - 2.4), (0, z0 - 2.4)])
    br = br.union(bx(-.115, .115, -.1, .08, z0 - 2.4, z0 + 2.9)).cut(poly('x', -2, 2, [(-.42, z0 - .3), (-.42, z0 - 1.85), (-3.75, z0 - .3)]).edges('|X').fillet(.1 * MM))
    for z in (z0 + .8, z0 + 2.3): br = br.cut(cyl('y', (0, z), t.HOLE / 2, -.6, 1))
    K.add('tub-bracket', br, PET, GREY, fill=.6, pr=(1, 2, 0))
    K.bolts = [('y', (0, 0, z), 1, .35) for z in (1.7, 3.8, 1.7 - DZ, 3.8 - DZ, 1.7 - LOW, 3.8 - LOW)] + [('y', (0, 0, z), 1, .3) for z in (z0 + .8, z0 + 2.3)]
    tb = ('peanut-tub', 'peanut-lid', 'cork', 'peanut-float')
    corkv = t.volume(ck) * 16.387; load = corkv * .2 + t.volume(fl.union(pn)) * 16.387 * 1.27
    c = K.check([('float_rise', ('cork', 'peanut-float'), [lambda w, d=d: mv(w, 0, 0, d) for d in (.5, 1.1, 1.6)], ()),
                 ('tub_lift_and_pull', tb, [lambda w, d=d: mv(w, *d) for d in ((0, 0, .1), (0, -.5, .1), (0, -3, .1), (0, -6, .1))], ())],
                trunk_tip_inside_next_rim_in=round(1.9 - (DZ - HP), 2), trunk_tip_to_next_pot_wall_in=round(-1.28 - .56 + PX + R - WT, 2),
                soil_per_pot_litre=round(math.pi * (R - WT) ** 2 * (HP - .5 - 1.08) * .016387, 2), tub_litre_below_overflow=round(cav * .016387, 2),
                cork_lift_g=round(corkv, 1), float_weight_g=round(load, 1), float_floats=load < .8 * corkv)
    s = K.out(c, [H('bolt-1/4-20x5/8+nut', 8), H('wine-cork', 1, 'Natural wine cork, about 24 x 45 mm'), H('tubing-3/8-id-per-ft', 4, 'Clear flexible tubing, 3/8 in inside, per foot'), H('silicone-aquarium', 1, 'Aquarium silicone, small tube')])
    write(slug, {'one': s}, name='Drip cascade', fit='one-post', tag='An elephant never forgets to water the one below.',
        line='Three elephant planters down one post. Each trunk drains into the next pot, and the last one fills a peanut tub.',
        material='Printed PETG', process='3D printed, 0.2 mm layers, 4 walls',
        warning='Water. Never fit it above or beside plugs, power strips or anything electric, and keep cables off this post. Lead the overflow tube to a sink or a bucket. Test it over a bath first.',
        notes=UNBUILT + f'Bolts to the front slot of one post. Water the top elephant slowly: it runs through the soil and grid, out of the trunk and into the next pot. If a trunk clogs, a notch in the rim above it spills down the same trunk. The tub takes about {cav * .016387:.1f} litres before its overflow tube runs. '
        'A cork lifts the little peanut flag as the tub fills. Lift the tub 0.1 in and pull it forward to empty it. Pour what you collect back in at the top. Add as many elephants as the post has room for, 6.4 in apart, left and right by turns. '
        'Bolt each pot on before its trunk goes in. Seal each trunk joint with silicone. Print the pots, tub and lid watertight and test them. Trunks and ears print lying flat. Fill: pots 45 percent, tub, lid and grids solid. Some houseplants are poisonous to cats.')


# ---------------------------------------------------------------- 4 test-tube garden
def test_tube_garden(slug):
    K = Kit(slug, 'one', [t.post(0, -4, 13, 0)]); AY = -1.5; PET = 'print-petg'
    sw = dict(axis=[0, 0, 1], about=[0, AY, 0]); sw.update({'from': 0, 'to': -180})
    KZ = (0.0, 7.4)                                    # bottom of the lower and upper knuckles
    r = [2.3 + 1.45 * i for i in range(6)]; wave = [.75 * math.sin(2 * math.pi * i / 5 - .4) for i in range(6)]; base = 1.3
    P = .0625
    # vine plate
    zc = lambda x: base + 2.3 + .75 * math.sin(2 * math.pi * (x - 2.3) / 7.25 - .4)
    xs = [1.4 + .76 * i for i in range(12)]
    top = [(x, zc(x) + 1.0) for x in xs]; bot = [(x, zc(x) - 1.0) for x in xs]
    m = [(x, zc(x)) for x in xs]
    up = [(x, z + 1.0) for x, z in m]; dn = [(x, z - 1.0) for x, z in m]
    pts = [(.2, .15), (.2, 8.25), (.75, 8.25), (1.1, 6.3)] + up + [(xs[-1] + .35, m[-1][1] + .75), (xs[-1] + .55, m[-1][1]), (xs[-1] + .35, m[-1][1] - .75)] + dn[::-1] + [(1.0, 1.35), (.75, .15)]
    pl = ext('y', AY - P, AY + P, lambda w: w.moveTo(pts[0][0] * MM, pts[0][1] * MM).lineTo(pts[1][0] * MM, pts[1][1] * MM).lineTo(pts[2][0] * MM, pts[2][1] * MM).spline(S(pts[3:-1] + pts[-1:]), includeCurrent=True).close())
    # leaves grow from the top edge between tubes; each rises behind the glass
    for i, x in enumerate((3.0, 5.9, 8.8)):
        pl = pl.union(leaf('y', (x + .1, zc(x) + 3.1), 4.8, 1.25, 84, AY - P, AY + P, .14))
    for i, x in enumerate((4.45, 7.35)):
        pl = pl.union(leaf('y', (x + .1, zc(x) - 2.2), 3.0, 1.0, -80, AY - P, AY + P, .14))
    for i in range(5):
        x = r[i] + .725; pl = pl.cut(slot('y', (x, zc(x)), 1.0, .26, 90 if i % 2 else 70, AY - 1, AY + 1))
    scr = [(x, base + w + dz) for x, w in zip(r, wave) for dz in (1.75, 2.95)]
    for x, z in scr: pl = pl.cut(cyl('y', (x, z), .066, AY - 1, AY + 1))
    kn_s = [(.42, KZ[0] + .35), (.42, KZ[0] + .85), (.42, KZ[1] + .2), (.42, KZ[1] + .65)]
    for x, z in kn_s: pl = pl.cut(cyl('y', (x, z), .066, AY - 1, AY + 1))
    K.add('vine-plate', pl, 'al5052-0.125', SAGE, blank=[10.5, 11.2], moves=sw)
    # knuckles: grip the plate, turn on the rod. The lower one has four ribs that drop into the block's twelve grooves
    def knuckle(z0, h, ribs):
        q = cyl('z', (0, AY), .5, z0, z0 + h).union(bx(0, .62, AY - .25, AY + .25, z0, z0 + h)).cut(cyl('z', (0, AY), .131, z0 - 1, z0 + h + 1)).cut(bx(.19, 2, AY - P - .005, AY + P + .005, z0 - 1, z0 + h + 1))
        if ribs:
            for a in range(4): q = q.union(turn(ext('x', .2, .46, lambda w: w.center(AY * MM, z0 * MM).circle(.07 * MM)), (0, AY, 0), (0, 0, 1), 90 * a))
        for x, z in kn_s:
            if z0 < z < z0 + h: q = q.cut(cyl('y', (x, z), .066, AY - 1, AY + 1))
        return q
    K.add('knuckle-low', knuckle(KZ[0], 1.2, True), PET, BRASS, fill=1, moves=sw); K.add('knuckle-high', knuckle(KZ[1], .85, False), PET, BRASS, fill=1, moves=sw)
    def block(z0, z1, zb0, zb1, bolt):
        q = cyl('z', (0, AY), .55, z0, z1).union(bx(-.5, .5, AY + .1, 0, z0, z1)).union(bx(-.5, .5, -.35, 0, zb0, zb1)).union(bx(-.115, .115, -.1, .08, zb0, zb1))
        return q.cut(cyl('y', (0, bolt), t.HOLE / 2, -.36, 1))
    lo = block(-.8, -.012, -2.0, -.012, -1.4).cut(cyl('z', (0, AY), .131, -.65, 1))
    for a in range(12): lo = lo.cut(turn(ext('x', .15, .8, lambda w: w.center(AY * MM, 0).circle(.085 * MM)), (0, AY, 0), (0, 0, 1), 30 * a))
    hi = block(8.4, 9.0, 8.4, 10.2, 9.6).cut(cyl('z', (0, AY), .131, 8, 10))
    K.add('block-low', lo, PET, DARK, fill=.6, pr=(0, 1, 2)); K.add('block-high', hi, PET, DARK, fill=.6)
    K.add('pin', cyl('z', (0, AY), .125, -.64, 9.3), 'rod-steel-0.25', '#8d9399', blank=[9.94, .25])
    K.bolts = [('y', (0, 0, -1.4), 1, .35), ('y', (0, 0, 9.6), 1, .35)]
    # cradle: cup at the foot, ring higher up, flat back
    cy = AY - P - .2 - .53; x0, w0 = r[0], wave[0]; b0 = base + w0
    q = bx(x0 - .42, x0 + .42, AY - P - .2, AY - P, b0, b0 + 4.0)
    q = q.union(cyl('z', (x0, cy), .62, b0, b0 + 1.1)).union(cyl('z', (x0, cy), .62, b0 + 3.45, b0 + 4.0)).cut(bx(x0 - 1, x0 + 1, AY - P, 0, 0, 12))
    q = q.cut(cyl('z', (x0, cy), .512, b0 + .12, b0 + 9))
    for dz in (1.75, 2.95): q = q.cut(cyl('y', (x0, b0 + dz), .066, -9, 0)).cut(cq.Workplane(obj=cq.Solid.makeCone(.135 * MM, .066 * MM, .075 * MM, cq.Vector(x0 * MM, (AY - P - .2) * MM, (b0 + dz) * MM), cq.Vector(0, 1, 0))))
    at = [(x - x0, 0, w - w0) for x, w in zip(r, wave)]
    K.add('cradle', q, PET, CREAM, at=at, fill=.6, pr=(0, 2, 1), moves=sw)
    rt = 12.5 / 25.4
    tb = cyl('z', (x0, cy), rt, b0 + .14 + rt, b0 + .14 + 5.9).union(ball((x0, cy, b0 + .14 + rt), rt))
    tb = tb.cut(cyl('z', (x0, cy), rt - .045, b0 + .14 + rt, b0 + 9)).cut(ball((x0, cy, b0 + .14 + rt), rt - .045))
    K.add('tube', tb, 'bought', '#bfe3e0', at=at, moves=sw)
    A = ('vine-plate', 'knuckle-low', 'knuckle-high', 'cradle', 'tube')
    rot = lambda a, up=0: (lambda w: mv(turn(w, (0, AY, 0), (0, 0, 1), a), 0, 0, up))
    out = max(math.hypot(r[-1] + .62, cy - AY - .62), xs[-1] + .55)
    tub = 6 * math.pi * (rt - .045) ** 2 * 5 * 16.387 / 1000
    c = K.check([('swing_clicks', A, [rot(-a) for a in (30, 60, 90, 120, 150, 180)], ()), ('swing_between_clicks', A, [rot(-a, .075) for a in (15, 45, 105, 165)], ())],
                reach_from_pin_in=round(out, 2), straight_out_front_from_wall_in=round(1.7 - AY + out, 2), straight_out_inside_front_feet=1.7 - AY + out < 13.95,
                click_every_deg=30, lift_over_a_click_in=.07, tubes=6, tube_od_mm=25, water_litre=round(tub, 2))
    s = K.out(c, [H('bolt-1/4-20x5/8+nut', 2), H('glass-test-tube-25x150', 6, 'Glass test tube, 25 x 150 mm, round bottom, with a rolled or plain rim'), H('screw-m3x12-flat', 12, 'M3 x 12 mm flat head screws'),
        H('screw-m3x16-button', 4, 'M3 x 16 mm button head screws'), H('nut-m3-lock', 16, 'M3 lock nuts')])
    s['front_from_wall_in'] = round(1.7 - AY + out, 2)
    write(slug, {'one': s}, name='Test-tube garden', fit='one-post', tag='Every cutting gets a turn in the sun.',
        line='Six cuttings in glass tubes on a leafy arm that swings round a post and clicks every 30 degrees.',
        material='5052 aluminum, 1/8 in, printed PETG, 1/4 in steel pin', process='laser cut and painted, 3D printed',
        warning='Glass. Hang it where nobody walks into it and a cat cannot bat it, and swing it slowly. Keep it away from plugs and electric things: a knocked tube spills. Fingers can be pinched at the hinge.',
        notes=UNBUILT + 'Bolts to the front slot of one post, two bolts. The arm lies flat in front of the bay on either side, or stands straight out to catch the light. It needs 12 in of clear space on the sides you swing it to, so fit it where no shelf sticks out. '
        'It clicks by its own weight: four ribs drop into twelve grooves, and it rides up 0.07 in to turn. The tubes stand at rising and falling heights, like pan pipes, so leaves have room. The cups have closed bottoms, to catch drips. Fill the tubes no more than three quarters, and lift them out to top up. '
        'Lift the pin out and the whole arm comes off. Leave the tubes out until it is up. Tubes sold as 25 mm vary: the cup takes up to 26 mm. Front distance is with the arm straight out. Fill 60 percent, knuckles solid. Print the cradles on their backs.')


# ---------------------------------------------------------------- 5 grow canopy
def grow_canopy(slug):
    sizes = {}; th = .09; ANG = math.degrees(math.atan2(3.7, 9.9)); STAINED = '#e9a13b'
    for bay in (32, 37, 24):
        hw = (bay - 1.12) / 2; K = Kit(slug, bay, bay_posts(bay, -4, 20), f'-{bay}-in'); RISE = 10
        go = dict(slide=[0, 0, RISE]); BY, FY = -.5, -10.4
        prof = [(BY, 0), (BY, 5.9), (FY, 2.2), (FY, 0)]
        o = fil(poly('x', -hw, hw, prof), '|X and >Z', .18)
        o = fil(o, cq.selectors.BoxSelector((-999, (FY - .1) * MM, 2.1 * MM), (999, (FY + .1) * MM, 2.3 * MM)), .18)
        nx = math.sin(math.radians(ANG)); nz = math.cos(math.radians(ANG)); k = th / nz
        ii = [(BY - th, -1), (BY - th, 5.9 - k - th * math.tan(math.radians(ANG))), (FY + th, 2.2 - k + th * math.tan(math.radians(ANG))), (FY + th, -1)]
        i0 = fil(poly('x', -hw + th, hw - th, ii), '|X and >Z', .09)
        o = o.cut(i0)
        o = o.cut(bx(-hw + th, hw - th, BY - .2, BY + .1, -1, 4.7))                                               # open back, with a 1 in stiffening lip
        # valance: scallops hang under the front edge
        n = round((2 * hw) / 3.1); n += 1 - n % 2; p = (2 * hw - .3) / n
        val = None
        for i in range(n):
            x = -hw + .15 + (i + .5) * p
            s = ext('y', FY, FY + th, lambda w: w.moveTo((x - p / 2 + .02) * MM, 0).lineTo((x - p / 2 + .02) * MM, .5 * MM).lineTo((x + p / 2 - .02) * MM, .5 * MM).lineTo((x + p / 2 - .02) * MM, 0)
                    .threePointArc((x * MM, -1.15 * MM), ((x - p / 2 + .02) * MM, 0)).close())
            val = s if val is None else val.union(s)
        o = o.union(val)
        for i in range(n):                                                                                   # a leaf in one scallop, a sun in the next
            x = -hw + .15 + (i + .5) * p
            if i % 2: o = o.cut(cyl('y', (x, .72), .42, FY - 1, FY + th + .01))
            else: o = o.cut(leaf('y', (x, .72), 1.7, .72, 50, FY - 1, FY + th + .01))
            if i % 2:
                for a in range(0, 360, 45): o = o.cut(slot('y', (x + .74 * math.cos(math.radians(a)), .72 + .74 * math.sin(math.radians(a))), .32, .12, a, FY - 1, FY + th + .01))
        for s in (1, -1):                                                                                    # corner relief beside the valance bends
            o = o.cut(cyl('y', (s * (hw - .09), 2.2 - .09), .09, FY - 1, FY + .3))
            o = o.cut(bx(*sorted((s * (hw - .12), s * (hw - .09))), FY - 1, FY + th + .001, -3, 2.15))
        for s in (1, -1):                                                                                    # tabs beside the posts, same plane as the ends
            a, b = sorted((s * hw, s * (hw - th))); tab = fil(bx(a, b, BY - .3, .65, 0, 5.6), '|X and >Y', .3)
            o = o.union(tab)
        for z in (.9, 4.7): o = o.cut(cyl('x', (YC, z), t.HOLE / 2, -99, 99))
        scx = [-hw + .15 + i * p for i in range(1, n)]; scx = [x for j, x in enumerate(scx) if j % 3 == 0] ; scx = sorted(set([round(x, 4) for x in scx] + [round(-x, 4) for x in scx]))
        for x in scx: o = o.cut(cyl('y', (x, 1.55), .07, FY - 1, FY + .3))
        L = {32: 26, 37: 26, 24: 20}[bay]
        # two light bars lie under the slope: work flat, then tilt about the front bend
        def tilt(w): return turn(w, (0, FY, 2.2), (1, 0, 0), ANG)
        ys = (FY + 3.2, FY + 7.0)
        for y in ys:
            for x in (-L / 2 + 2, L / 2 - 2): o = o.cut(tilt(cyl('z', (x, y), .09, 1.8, 2.6)))
        K.add('hood', o, 'al5052-0.09', CREAM, blank=[round(2 * hw + 2 * 5.4, 1), round(1.15 + 2.2 + math.hypot(3.7, 9.9) + 1.0, 1)], bends=4, moves=go)
        gl = bx(-hw + .3, hw - .3, FY + th + .005, FY + th + .13, -.35, 1.85)
        for x in scx: gl = gl.cut(cyl('y', (x, 1.55), .08, FY - 1, FY + 1))
        K.add('glow-strip', gl, 'acrylic-0.125', STAINED, blank=[round(2 * hw - .6, 1), 2.2], moves=go)
        lb = tilt(fil(bx(-L / 2, L / 2, ys[0] - .5, ys[0] + .5, 2.2 - th - .56, 2.2 - th - .01), '|X and <Z', .15))
        dv = (ys[1] - ys[0]); K.add('grow-bar', lb, 'bought', '#f7f4ff', at=[(0, 0, 0), (0, dv * nz, dv * nx)], moves=go)
        # sprout stop: bolts under the hood's tab and curls round to the post's front
        fx = bay / 2 - .5
        def sprout(s):
            q = bx(fx - .36, fx, -.05, .55, -1.35, -.02).union(bx(fx - .36, fx - .0, -.62, 0, -.9, -.45)).union(bx(fx - .36, bay / 2 + .12, -.62, -.27, -.9, -.45))
            q = q.union(bx(bay / 2 - .12, bay / 2 + .12, -.62, -.27, -.9, .55))
            q = q.union(leaf('y', (bay / 2 + .17, 1.05), 1.3, .56, 68, -.62, -.27)).union(leaf('y', (bay / 2 - .17, .78), 1.2, .56, 114, -.62, -.27))
            q = q.union(bx(fx - .02, fx + .08, YC - .115, YC + .115, -1.35, -.02)).cut(cyl('x', (YC, -.72), t.HOLE / 2, fx - 1, fx + 1))
            return q if s > 0 else q.mirror('YZ')
        K.add('sprout-stop-right', sprout(1), 'print-petg', SAGE, fill=.6, pr=(0, 2, 1)); K.add('sprout-stop-left', sprout(-1), 'print-petg', SAGE, fill=.6, pr=(0, 2, 1))
        K.bolts = side_bolts(bay, (.9, 4.7), .15) + side_bolts(bay, (-.72,), .36)
        M = ('hood', 'glow-strip', 'grow-bar')
        c = K.check([('ride_up', M, [lambda w, d=d: mv(w, 0, 0, d) for d in (2.5, 5, 7.5, 10)], ())], ride_shown_in=RISE, hood_slope_deg=round(ANG, 1), light_bar_in=L, light_volts=24,
                    open_back_for_heat_in=[round(2 * hw - 2 * th, 1), 4.7])
        sizes[str(bay)] = K.out(c, [H(BOLT38, 2), H('washer-nylon-1/4', 6, 'Nylon washer, 1/4 in hole, 1/16 in thick'), H('knob-1/4-20-stud', 2, 'Star knob with 1/4-20 x 1/2 in stud'), H('nut-10-series-1/4-20', 2, '10 series slide-in T-nut, 1/4-20'),
            H('bolt-1/4-20x5/8+nut', 2), H(f'led-grow-bar-24v-{L}-in', 2, f'24 V DC LED grow bar about {L} in long, IP65 or better, full spectrum'), H('led-supply-plug-in', 1, 'Plug-in 24 V DC supply, UL listed, sized for both bars'),
            H('screw-m4x8-button', 4), H('screw-m3x8-button', len(scx), 'M3 x 8 mm button head screws'), H('nut-m3-lock', len(scx), 'M3 lock nuts'), H('cable-clip', 4, 'Adhesive cable clips')])
    write(slug, sizes, name='Grow canopy', fit='bolt-on', tag='A cafe awning for your basil.',
        line='A shop awning for plants. It holds two 24 V grow bars and rides up the posts as the plants grow.',
        material='5052 aluminum, 0.090 in, amber acrylic, printed PETG stops', process='laser cut, 4 bends, spray painted at home white; acrylic laser cut; stops 3D printed',
        warning='Water and electrics meet here. Use only a bought 24 V DC bar rated IP65 or better. Keep its plug-in supply outside the hood, above the plants and away from splashes, and leave a drip loop in the cord. Turn it off before you water. Hold the hood up with one hand before you loosen a knob, or it will drop onto the stops.',
        notes=UNBUILT + 'Light glows through the leaf and sun cut-outs in the amber strip. To move it, loosen both star knobs, slide it, and tighten. The upper bolts stay just snug, on nylon washers, and act as runners. The two printed sprouts are the stops: bolt them right under the hood each time you move it, so it cannot fall if a knob slips. '
        'They also show how far the plants have come. Each covers the front of its post, so two canopies side by side must sit at different heights. The back is open, so warm air gets out. The light bars are a stand-in: drill the four slope holes to suit the clips on the bar you buy. Keep the bar as far above the leaves as its maker says. The bay must be clear of shelves over the distance it rides. Nylon washers also fill the gap to the post.')


# ---------------------------------------------------------------- 6 trellis wave
def trellis_wave(slug):
    sizes = {}; T = .5; Ht = 28.; BK, CUT, LAM = -.3, -1.0, 14.; zs = (3.5, 10.5, 17.5, 24.5); C = .006
    for bay, n in ((32, 14), (37, 16), (24, 10)):
        hw = (bay - 1.12) / 2; K = Kit(slug, bay, bay_posts(bay, -2, 30), f'-{bay}-in'); p = (2 * hw - T) / (n - 1); X = [-hw + T / 2 + i * p for i in range(n)]
        f = lambda i, z: -2.95 - 1.2 * math.sin(math.pi / 2 * i + 2 * math.pi * z / LAM)                 # front of the wave; i counts ribs
        def rib(i, x, end):
            pts = [(f(i, Ht * j / 24), Ht * j / 24) for j in range(25)]; back = .65 if end else BK
            r = ext('x', x - T / 2, x + T / 2, lambda w: w.moveTo(back * MM, 0).lineTo(pts[0][0] * MM, 0).spline(S(pts[1:]), includeCurrent=True).lineTo(back * MM, Ht * MM).close())
            if end: r = fil(r, '|X and >Y', .4)
            for z in zs:
                if end: r = r.cut(bx(x - 1, x + 1, -1.7 - C, -.6 + C, z - T / 2 - C, z + T / 2 + C))
                else: r = r.cut(bx(x - 1, x + 1, CUT, 1, z - T / 2 - C, z + T / 2 + C))
            if end:
                for z in (7, 14, 21): r = r.cut(cyl('x', (YC, z), t.HOLE / 2, x - 1, x + 1))
            for j in range(1, 14):                                                                       # twine holes just behind the wave
                z = 2. * j; r = r.cut(cyl('x', (f(i, z) + .35, z), .09, x - 1, x + 1))
            return r
        for k in range(4):
            ii = [i for i in range(1, n - 1) if i % 4 == k]
            K.add('rib-' + 'abcd'[k], rib(ii[0], X[ii[0]], False), 'plywood-0.5', PLY, at=[(X[i] - X[ii[0]], 0, 0) for i in ii], blank=[3.9, Ht])
        K.add('end-left', rib(0, X[0], True), 'plywood-0.5', PLY, blank=[4.8, Ht]); K.add('end-right', rib(n - 1, X[-1], True), 'plywood-0.5', PLY, blank=[4.8, Ht])
        def slat(z):
            a, b = X[0] + T / 2, X[-1] - T / 2; m = 4 * (n - 1)
            g = lambda x: f((x - X[0]) / p, z)
            xx = [a + (b - a) * j / m for j in range(m + 1)]
            s = ext('z', z - T / 2, z + T / 2, lambda w: w.moveTo(a * MM, BK * MM).lineTo(a * MM, g(a) * MM).spline(S([(x, g(x)) for x in xx[1:]]), includeCurrent=True).lineTo(b * MM, BK * MM).close())
            s = s.union(bx(X[0] - T / 2, a + .01, -1.7, -.6, z - T / 2, z + T / 2)).union(bx(b - .01, X[-1] + T / 2, -1.7, -.6, z - T / 2, z + T / 2))
            for x in X[1:-1]: s = s.cut(bx(x - T / 2 - C, x + T / 2 + C, -9, CUT, z - 1, z + 1))
            return s
        K.add('slat-a', slat(zs[0]), 'plywood-0.5', '#b98d5c', at=[(0, 0, 0), (0, 0, 14.)], blank=[round(2 * hw, 1), 3.9])
        K.add('slat-b', slat(zs[1]), 'plywood-0.5', '#b98d5c', at=[(0, 0, 0), (0, 0, 14.)], blank=[round(2 * hw, 1), 3.9])
        # ladybird clip: springs over a rib's front edge and holds a stem in an open loop
        def crest(i, lo, hi): return next(z for z in [LAM / 4 - i * LAM / 4 + LAM * m for m in range(-3, 9)] if lo <= z <= hi)
        i0 = 3; z0 = crest(i0, 4.5, 19); x = X[i0]; y = f(i0, z0) - .02
        cl = bx(x - .36, x + .36, y - .12, y + .62, z0 - .3, z0 + .3).cut(bx(x - .255, x + .255, y, y + 2, z0 - 1, z0 + 1))
        cl = cl.union(cyl('z', (x + .6, y + .12), .32, z0 - .3, z0 + .3).cut(bx(x - .3, x + .3, -9, 9, z0 - 1, z0 + 1))).cut(cyl('z', (x + .6, y + .12), .21, z0 - 1, z0 + 1)).cut(bx(x + .5, x + .75, y - 1, y, z0 - 1, z0 + 1))
        bug = cq.Workplane('XY').sphere(.32 * MM).translate((x * MM, (y - .1) * MM, z0 * MM)).intersect(bx(x - 1, x + 1, y - 1, y - .1, z0 - .3, z0 + .3))
        bug = bug.cut(bx(x - .02, x + .02, y - 1, y - .3, z0 - 1, z0 + .12))
        for dx, dz in ((-.13, -.06), (.13, -.06), (-.11, .11), (.11, .11)): bug = bug.cut(cyl('y', (x + dx, z0 + dz), .045, y - 1, y - .27))
        places = [i for i in (3, 5, 9, 11, 13) if i < n - 2]
        K.add('ladybird-clip', cl.union(bug), 'print-petg', '#d1402f', at=[(X[i] - x, 0, crest(i, 4.5, 19) - z0 if j % 2 == 0 else crest(i, 12, 26) - z0) for j, i in enumerate(places)], fill=.8)
        K.bolts = side_bolts(bay, (7, 14, 21), .56); gap = p - T
        c = K.check(ribs=n, gap_between_ribs_in=round(gap, 2), gap_between_slats_in=6.5, gap_under_2_in=gap < 2, wave_depth_in=2.4, wave_length_in=LAM, joint_play_in=.006)
        sizes[str(bay)] = K.out(c, [H('bolt-1/4-20x7/8+nut', 6, '1/4-20 x 7/8 in button head bolt with 10 series T-nut'), H(WASH, 12), H('wood-glue', 1, 'Waterproof wood glue'), H('jute-twine', 1, 'Garden twine, for the first climb')])
    write(slug, sizes, name='Trellis wave', fit='bolt-on', tag='Surf’s up, says the ivy.',
        line='A climbing-plant grid whose ribs roll across the bay like a wave.',
        material='Exterior plywood, 1/2 in, and printed clips', process='CNC or laser cut, slotted together, glued and oiled',
        warning='Not for climbing, by cats or people. Stand each pot in a saucer or tray that holds more than you pour, and keep water off anything electric.',
        notes=UNBUILT + 'Four rib shapes repeat across the bay, each a quarter wave on from the last. Ribs and slats slot half way into each other, like an egg box, so there is little to measure. The cut-outs are drawn for 0.500 in plywood with 0.012 in of slack. Measure your sheet: 1/2 in plywood is often thinner. '
        'Gaps between ribs are under 2 in, narrower than an adult cat\'s head, with smooth straight sides so a paw comes back out. Kittens are smaller: keep them off it. Thread twine through the holes behind the wave for the first climb. The ladybirds clip over a rib and hold a stem loosely in the open loop. '
        'Put a 1/16 in washer between each end and the post and one under each bolt head. Reach the bolts from the front, between the first two ribs, with a short L key, before the plants go in. The pot stands on a shelf below. Oil or varnish every edge.')


# ---------------------------------------------------------------- 7 bug hotel
def bug_hotel(slug):
    sizes = {}; th = .09; E = .125; PET = 'print-petg'; Ht = 13.
    for bay in (32, 24, 37):
        hw = (bay - 1.12) / 2; K = Kit(slug, bay, bay_posts(bay, -3, 20), f'-{bay}-in'); xi = hw - E; F, B = -9.1, 1.0
        # end: a C-shaped plate. The pan stands on its foot, the lid screws to its top
        o = bx(xi, hw, F, B, 0, Ht).union(bx(hw - 1.1, hw, F + .1, B - .1, 0, E)).union(bx(hw - .8, hw, -8.1, .3, Ht - E, Ht))
        for z in (5.2, 11.6): o = o.cut(cyl('x', (YC, z), t.HOLE / 2, 0, 99))
        for y in (-7.4, -.5): o = o.cut(cyl('z', (hw - .47, y), .11, Ht - 1, Ht + 1))
        chs = [(yy, z) for yy in (-8.69, .745) for z in (4.6, 11.6)]
        for yy, z in chs: o = o.cut(cyl('x', (yy, z), .07, 0, 99))
        for s, nm in ((1, 'right'), (-1, 'left')): K.add('end-' + nm, o if s > 0 else o.mirror('YZ'), 'al5052-0.125', DARK, blank=[10.1, 14.6], bends=2, holes_tapped=0, countersinks=2)
        # watertight pan, lifts out
        px = xi - .03; pz = E + .005
        q = fil(fil(bx(-px, px, F + .05, B - .01, pz, 3.6), '|Z', .2), '<Z', .2)
        q = q.cut(fil(fil(bx(-px + th, px - th, F + .05 + th, B - .01 - th, pz + th, 9), '|Z', .11), '<Z', .11))
        sx, sy = -px + 2.2, -7.6; q = q.cut(cyl('z', (sx, sy), .315, -1, 1))
        K.add('pan', q, 'al5052-0.09', DARK, blank=[round(2 * px + 6.7, 1), 16.8], bends=4)
        zf = pz + th
        sp = cyl('z', (sx, sy), .3, -1.1, zf + 1.3).union(cyl('z', (sx, sy), .62, zf + .005, zf + .14))
        sp = sp.cut(cyl('z', (sx, sy), .2, -9, 9))
        for a in (0, 90): sp = sp.cut(turn(bx(sx - 1, sx + 1, sy - .05, sy + .05, zf + 1.05, 9), (sx, sy, 0), (0, 0, 1), a))
        K.add('standpipe', sp, PET, RUST, fill=1)
        # glass runs in printed channels
        def chan(yc):
            u = bx(xi - .42, xi - .005, yc - .2, yc + .2, 3.66, 12.8).cut(bx(xi - .9, xi - .1, yc - .122, yc + .122, 0, 20))
            for z in (4.6, 11.6): u = u.cut(cyl('x', (yc, z), .066, 0, 99)).cut(cq.Workplane(obj=cq.Solid.makeCone(.12 * MM, .066 * MM, .06 * MM, cq.Vector((xi - .1) * MM, yc * MM, z * MM), cq.Vector(1, 0, 0))))
            return u
        c0 = chan(-8.69); at = [(0, 0, 0), (0, .745 + 8.69, 0)]
        K.add('channel-right', c0, PET, BRASS, at=at, fill=.6, pr=(1, 2, 0)); K.add('channel-left', c0.mirror('YZ'), PET, BRASS, at=at, fill=.6, pr=(1, 2, 0))
        gw = xi - .17
        K.add('front-pane', bx(-gw, gw, -8.80, -8.58, 2.9, 12.75), 'acrylic-0.22', CLEAR, blank=[round(2 * gw, 1), 9.85], moves=dict(slide=[0, 0, 11]))
        K.add('back-pane', bx(-gw, gw, .635, .855, 2.9, 12.75), 'acrylic-0.22', '#a8c7a0', blank=[round(2 * gw, 1), 9.85])
        # lid with a stepped art deco sign
        l = bx(-hw, hw, F, B, Ht + .005, Ht + .095); z1 = Ht + .005
        st = [(-7.2, 0), (-7.2, 1.7), (-6.2, 1.7), (-6.2, 2.5), (-5.2, 2.5), (-5.2, 3.3), (5.2, 3.3), (5.2, 2.5), (6.2, 2.5), (6.2, 1.7), (7.2, 1.7), (7.2, 0)]
        sg = poly('y', F, F + th, [(x, z1 + z) for x, z in st]).union(cyl('y', (0, z1 + 3.3), 1.5, F, F + th).intersect(bx(-9, 9, -20, 0, z1 + 3.2, z1 + 9)))
        for a in range(20, 161, 28): sg = sg.cut(slot('y', (1.0 * math.cos(math.radians(a)), z1 + 3.45 + 1.0 * math.sin(math.radians(a))), .55, .13, a, F - 1, 0))
        b0, b1 = z1 + .75, z1 + 2.75; W = 1.45; TK = .3
        def cut(x, a, b, c, d):
            nonlocal sg
            sg = sg.cut(bx(x + a, x + b, F - 1, F + 1, b0 + c, b0 + d))
        H2 = b1 - b0
        for ch, x in zip('HOTEL', [-4.55 + 1.9125 * i for i in range(5)]):
            if ch in 'HEL': cut(x, 0, TK, 0, H2)
            if ch == 'H': cut(x, W - TK, W, 0, H2); cut(x, TK - .01, W - TK + .01, H2 / 2 - .15, H2 / 2 + .15)
            if ch == 'O':                                                                                  # two halves, with bridges that hold the middle in
                cut(x, 0, TK, 0, H2); cut(x, W - TK, W, 0, H2)
                for a, b in ((TK - .01, W / 2 - .09), (W / 2 + .09, W - TK + .01)): cut(x, a, b, 0, TK); cut(x, a, b, H2 - TK, H2)
            if ch == 'T': cut(x, W / 2 - TK / 2, W / 2 + TK / 2, 0, H2); cut(x, 0, W, H2 - TK, H2)
            if ch in 'EL': cut(x, TK - .01, W, 0, TK)
            if ch == 'E': cut(x, TK - .01, W, H2 - TK, H2); cut(x, TK - .01, W - .3, H2 / 2 - .15, H2 / 2 + .15)
        l = l.union(sg)
        nv = 4 if bay > 24 else 3; vw = (2 * hw - 2.4 - .5 * (nv - 1)) / nv
        for i in range(nv):
            x = -hw + 1.2 + i * (vw + .5); l = l.cut(fil(bx(x, x + vw, -7.4, -.4, Ht - 1, Ht + 1), '|Z', .4))
        for s in (1, -1):
            for y in (-7.4, -.5): l = l.cut(cyl('z', (s * (hw - .47), y), .09, Ht - 1, Ht + .5))
        K.add('lid', l, 'al5052-0.09', BRASS, blank=[round(2 * hw, 1), 15.0], bends=1)
        K.add('mesh', bx(-hw + .85, hw - .85, -8.0, .2, Ht - .02, Ht), 'bought', '#8d9399')
        so = fil(bx(-px + th + .1, px - th - .1, F + .05 + th + .1, B - .01 - th - .1, zf + .01, 2.89), '|Z', .15).cut(cyl('z', (sx, sy), .68, 0, 5))
        K.add('soil', so, 'bought', '#5b4636')
        # inside: a three-storey hide with rooms, and a shallow dish. Both print flat on their backs
        hx = hw * .42; hz = 2.9; hy0, hy1 = -4.6, -2.2
        t0 = bx(hx - 2.4, hx + 2.4, hy0, hy1, hz, hz + 5.2).union(poly('y', hy0, hy1, [(hx - 2.75, hz + 5.2), (hx + 2.75, hz + 5.2), (hx, hz + 7.2)]))
        for fl in range(3):
            t0 = t0.union(bx(hx - 2.6, hx + 2.6, hy0 - .3, hy0 + .1, hz + 1.65 * fl, hz + 1.65 * fl + .16)) if fl else t0
            for c2 in (-1, 0, 1):
                x, z = hx + 1.52 * c2, hz + .3 + 1.65 * fl
                t0 = t0.cut(bx(x - .52, x + .52, hy0 - 1, hy1 - .15, z, z + .62)).cut(cyl('y', (x, z + .62), .52, hy0 - 1, hy1 - .15))
        for i in range(2): t0 = t0.cut(cyl('x', (-3.0, hz + 1.1 + 1.65 * (i + .0)), .16, hx - 1.6, hx + 1.6))       # stairs: holes between rooms
        t0 = t0.cut(cyl('y', (hx, hz + 5.95), .38, hy0 - 1, hy1 - .15))
        K.add('hide', t0, PET, RUST, fill=.3, pr=(0, 2, 1))
        dx = -hw * .45; ds = cyl('z', (dx, -4.2), 1.3, hz, hz + .45).edges('>Z').fillet(.1 * MM).cut(cyl('z', (dx, -4.2), 1.1, hz + .15, hz + 1))
        for i in range(7):
            a = 2 * math.pi * i / 6; k = 0 if i == 6 else .62; ds = ds.union(cyl('z', (dx + k * math.cos(a), -4.2 + k * math.sin(a)), .16, hz + .1, hz + .42))
        K.add('water-dish', ds, PET, CREAM, fill=1)
        # front door on the pan, with an awning
        yb = F + .05 - .045; dr = bx(-1.0, 1.0, yb - .3, yb, .35, 2.2).union(cyl('y', (0, 2.2), 1.0, yb - .3, yb)).cut(bx(-.74, .74, yb - 1, yb - .12, .5, 2.2)).cut(cyl('y', (0, 2.2), .74, yb - 1, yb - .12))
        dr = dr.union(bx(-.04, .04, yb - .25, yb - .05, .5, 2.9)).union(ball((.2, yb - .14, 1.4), .09)).union(ball((-.2, yb - .14, 1.4), .09)).union(bx(-1.3, 1.3, yb - .75, yb, .15, .36))
        K.add('front-door', dr.cut(bx(-2, 2, yb, 0, -1, 9)), PET, CREAM, fill=.4, pr=(0, 2, 1))
        K.bolts = side_bolts(bay, (5.2, 11.6), .185)
        area = 2 * (px - th) * (B - .01 - F - .05 - 2 * th)
        c = K.check([('front_pane_lift', ('front-pane',), [lambda w, d=d: mv(w, 0, 0, d) for d in (3, 7, 11)], ('lid', 'mesh'))],
                    pan_blank_sealed_below_in=3.6, standpipe_overflow_above_pan_floor_in=1.3, soil_top_above_overflow_in=round(2.89 - zf - 1.3, 2), water_held_before_overflow_litre=round(area * 1.3 * .4 * .016387, 1),
                    wet_fill_lb=round(area * 1.3 * .030 + area * (2.89 - zf - 1.3) * .045, 1), widest_gap_before_foam_in=.2, bolts_above_the_pan_rim=True)
        sizes[str(bay)] = K.out(c, [H('bolt-1/4-20x1/2+nut', 4), H(WASH, 4), H('washer-rubber-1/4', 4, 'Rubber-backed sealing washer, 1/4 in'), H('screw-m3x10-flat', 8, 'M3 x 10 mm flat head screws'), H('nut-m3-lock', 8, 'M3 lock nuts'),
            H('thumb-screw-m4x10', 4, 'M4 x 10 mm thumb screw'), H('nut-m4-press-in', 4), H('mesh-stainless-0.5mm', 1, 'Stainless steel mesh, 0.5 mm openings, cut to the lid'), H('foam-tape-1/4-in', 1, 'Closed-cell foam tape, 1/4 in wide, about 3 mm thick'),
            H('silicone-aquarium', 1, 'Aquarium silicone, one tube'), H('tubing-5/8-id-per-ft', 4, 'Clear flexible tubing, 5/8 in inside, per foot'), H('clay-pebbles', 1, 'Expanded clay pebbles, about 5 litres'), H('foam-tape-1/2-in', 1)])
    write(slug, sizes, name='Bug hotel terrarium', fit='bolt-on', tag='No reservations. No vacuum cleaners.',
        line='A clear-fronted case for moss and small bugs, with a vented lid, a three-storey hide and a hotel sign.',
        material='5052 aluminum, 0.090 and 1/8 in, acrylic, printed PETG', process='laser cut, bent, sealed and powder coated; 3D printed',
        warning='Filled and wet, it is heavy: allow about 50 lb with the case itself in the 32 in size, 55 lb in the 37. Not load tested. Check the bolts before you fill it. Keep plugs and electric things out from under it, and lead the overflow tube to a bottle or tray. Only for moss, plants and harmless small invertebrates such as woodlice. Nothing that bites or stings.',
        notes=UNBUILT + 'The pan holds the water; all four post bolts are above its rim. Seal its four corners with aquarium silicone and leave it full overnight before you use it. Lay 1.3 in of clay pebbles, then mesh, then about 1-1/4 in of soil. Extra water drains through the slotted standpipe and out of the bottom, so it cannot fill past the pebbles. '
        'Line the pan if your soil is salty or acid. The front pane slides up once the lid\'s four thumb screws are off. Stick foam tape along the top and bottom edges of both panes, or small guests will check out early. The panes run in printed channels. The hide has nine rooms joined by hidden passages. The dish has steps so nobody drowns. '
        'Keep it out of direct sun, which would cook it. Fill: channels 60 percent, hide 30, pipe and dish solid.')


JOBS = {'cat-perch': cat_perch, 'cat-porthole': cat_porthole, 'drip-cascade': drip_cascade, 'test-tube-garden': test_tube_garden,
        'grow-canopy': grow_canopy, 'trellis-wave': trellis_wave, 'bug-hotel-terrarium': bug_hotel}
if __name__ == '__main__':
    for k in sys.argv[1:] or JOBS: JOBS[k](k)
