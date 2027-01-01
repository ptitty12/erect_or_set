# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Hardware-store builds: store boards, bought brackets and hooks, and T-slot bar. Nothing here goes to a laser shop.
Usage: python -I build_store.py [--shots <folder>] [slug ...]
Millimetres inside, inches where a name says so. Every part is drawn with the post's front face at y = 0; bay parts are
moved to the bolt-on frame (face at y = -0.25 in) when they are saved."""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *

PINE, ZINC, GRAY, FOAM, BAR, WARM = '#d9b583', '#b9bec4', '#7d838a', '#3a3f45', '#c9cdd2', '#c98a4b'
T = .75                                                                             # a 1x board is 3/4 in thick
WIDE = {'1x2': 1.5, '1x3': 2.5, '1x4': 3.5, '1x6': 5.5, '1x8': 7.25, '1x10': 9.25, '1x12': 11.25}
E_PINE, PINE_PSI = 1.2e6, 1000                                                      # cautious book-style values for common softwood boards
B12, B34, B114 = 'bolt-1/4-20x1/2+nut', 'bolt-1/4-20x3/4+nut', 'bolt-1/4-20x1-1/8+nut'
BKT10 = ('shelf-bracket-10x12-gray', 'Steel shelf bracket, 10 x 12 in, gray (Everbilt 14819 or like it)')
BKT8 = ('shelf-bracket-6x8-gray', 'Steel shelf bracket, 6 x 8 in, gray (Everbilt 14814 or like it)')
BRACE2 = ('corner-brace-2in', 'Steel corner brace, 2 in, zinc plated (Everbilt 24520, four in a pack, or like it)')
BRACE4 = ('corner-brace-4in', 'Steel corner brace, 4 in, zinc plated (Everbilt 24355, two in a pack, or like it)')
TUBE = ('foam-pipe-1in-per-ft', 'Foam pipe insulation for 1 in pipe, 3/8 in wall, by the foot')
DRILL = 'Open the two holes that go on the post to 9/32 in with a drill, since store brackets are punched for wood screws. We could not read the hole spacing from the store page, so hold the bracket up first. '
STORE = 'Made from things a hardware store sells, plus T-slot bolts and nuts. Nothing is laser cut. '
SHARE = 'Costs count the length of board used. You buy whole boards, so a single one costs a few dollars more. '


def ib(*a): return B(*[v * I for v in a])
def ring(axis, c, r, a0, a1): return cyl(axis, tuple(v * I for v in c), r * I, a0 * I, a1 * I)


def ell(pt, a, b, La, Lb, w, th, holes=(), strut=0.):
    """A bought bracket. Legs run from pt along a and b (unit axes), th thick, w wide. holes = (leg, distance). strut = reach of a diagonal brace."""
    n = tuple(a[(i + 1) % 3] * b[(i + 2) % 3] - a[(i + 2) % 3] * b[(i + 1) % 3] for i in range(3))
    P = lambda: cq.Workplane(cq.Plane(origin=tuple(v * I for v in pt), xDir=a, normal=n))
    flat = lambda pts, h: P().polyline([(u * I, v * I) for u, v in pts]).close().extrude(h / 2 * I, both=True)
    s = flat([(0, 0), (La, 0), (La, th), (th, th), (th, Lb), (0, Lb)], w)
    if strut: s = s.union(flat([(La * strut, th * .5), (La * strut + .5, th * .5), (th * .5, Lb * strut + .5), (th * .5, Lb * strut)], w * .45))
    for leg, d in holes:
        o, ax = ([pt[i] + a[i] * d for i in range(3)], b) if leg == 'a' else ([pt[i] + b[i] * d for i in range(3)], a)
        s = s.cut(cq.Workplane(cq.Plane(origin=tuple(v * I for v in o), xDir=n, normal=ax)).circle(3.56).extrude(.4 * I, both=True))
    return s


X, NX, NY, Y, Z, NZ = (1, 0, 0), (-1, 0, 0), (0, -1, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1)
def under(x, z, kind):
    """A shelf bracket below a board whose underside is at z: long leg down the post."""
    return {'10': lambda: ell((x, 0, z), NY, NZ, 10, 12, 1, .1, (('b', 1.5), ('b', 11))), '8': lambda: ell((x, 0, z), NY, NZ, 6, 8, .9, .1, (('b', 1.25), ('b', 7))),
            '4': lambda: ell((x, 0, z), NY, NZ, 4, 4, .8, .12, (('b', 1.4), ('b', 3.3))),
            '2': lambda: ell((x, 0, z), NY, NZ, 2, 2, .7, .1, (('b', .65), ('b', 1.6)))}[kind]()
HOLES = {'10': (1.5, 11), '8': (1.25, 7), '4': (1.4, 3.3), '2': (.65, 1.6)}
def inside(pt, a, b): return ell(pt, a, b, 1, 1, .9, .16, (('a', .58), ('b', .58)))     # 10 series corner bracket
def plate(x, side, pts):
    """10 series flat 90 degree plate on the x = side face: outline in y, z."""
    x0, x1 = sorted((x, x + side * .188)); return slab([(y * I, z * I) for y, z in pts], 'YZ', x0 * I, x1 * I)
def bar_y(x, z, y0, y1): return shift(t.post(0, 0, abs(y1 - y0), -.5).rotate((0, 0, 0), (1, 0, 0), 90), x * I, max(y0, y1) * I, z * I)
def bar_z(x, y, z0, z1): return t.post(x, z0, z1, y - .5)
def bar_x_at(L, face, z, x=0): return shift(bar_x(L, face), x * I, 0, z * I)
def tube(x0, x1, y, z): return ring('x', (y, z), .875, x0, x1).cut(ib(x0 - 1, x1 + 1, y - .501, y + .501, z - .501, z + .501))


class Store(Size):
    """A Size drawn with the post face at y = 0. bay: two posts that far apart, saved in the bolt-on frame."""
    def __init__(s, slug, key, lo, hi, bay=None):
        super().__init__(slug, key, [t.post(x * bay / 2, lo, hi, -.25) for x in (-1, 1)] if bay else [one_post(lo * I, hi * I)])
        s.bay, s.dy, s.at0 = bay, -.25 if bay else 0., {}

    def put(s, name, w, mat, color, **k):
        k.setdefault('file', f'{s.slug}-{name}' + ('' if s.key == 'one' else f'-{s.key}')); s.at0[name] = w
        return s.add(name, shift(w, 0, s.dy * I, 0), mat, color, **k)

    def board(s, name, w, size, L, **k): return s.put(name, w, 'pine-' + size, PINE, length_in=round(L, 2), **k)

    def bolts(s, w, x, zs):
        """A 1/4 in bolt goes through each hole into the front slot, and its head lands on something."""
        p = s.posts[0] if x <= 0 else s.posts[-1]; y = s.dy * I; w = shift(w, 0, y, 0)
        return all(vol(w.intersect(cyl('y', (x * I, z * I), 3.18, y - 60, y))) < 1e-3 and vol(p.intersect(cyl('y', (x * I, z * I), 3.18, y, y + 7))) < 1e-3
                   and vol(w.intersect(cyl('y', (x * I, z * I), 7, y - 30, y))) > 20 for z in zs)

    def done(s, **k): return s.finish(face=s.dy, **k)


def beam(lb, span, wide, thick=T):
    """An even load on a board between two brackets: stress, share of a cautious 1,000 psi, and sag."""
    J = wide * thick ** 3 / 12; m = lb * span / 8; st = m * thick / 2 / J
    return dict(load_lb=lb, stress_psi=round(st), share_of_1000_psi=round(st / PINE_PSI, 2), sag_in=round(5 * lb * span ** 3 / (384 * E_PINE * J), 3))


def pull(lb, arm, spacing): return bolt_pull(lb / 2, arm, spacing)
def mark(slug):
    """The site marks these parts as store-built."""
    p = ROOT / 'catalog' / f'{slug}.json'; d = json.loads(p.read_text('utf8')); d['store'] = True; p.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding='utf8')
def card(slug, name, group, line, tag, material, process, sizes, notes, warning=None, **k): catalog(slug, name, group, line, tag, material, process, sizes, STORE + NOTE + notes, warning, **k); mark(slug)


# ---------- shelves ----------
def board_shelf():
    slug, sizes = 'board-shelf', {}
    for key, bay, size, kind in (('32', 32, '1x12', '10'), ('37', 37, '1x12', '10'), ('32-slim', 32, '1x8', '8'), ('37-slim', 37, '1x8', '8')):
        d = WIDE[size]; L = bay - .06; s = Store(slug, key, -14, 6, bay); x = bay / 2
        s.board('board', ib(-L / 2, L / 2, -d - .05, -.05, 0, T).edges('|Z and <Y').fillet(6), size, L)
        k = under(-x, 0, kind); s.put('bracket', k, 'bought', GRAY, at=[[0, 0, 0], [bay, 0, 0]]); h = HOLES[kind]
        hw(s, ((BKT10 if kind == '10' else BKT8)[0], 2, (BKT10 if kind == '10' else BKT8)[1]), (B12, 4), ('screw-wood-8x5/8', 4, '#8 x 5/8 in wood screw'))
        lb = 40 if kind == '10' else 20
        sizes[key] = s.done(numbers=dict(board=beam(lb, bay, d), top_bolt_pull_lb=pull(lb, d / 2, h[1] - h[0]), bolts_apart_in=h[1] - h[0]), tests=dict(bolts_reach_slot=s.bolts(k, -x, [-v for v in h])))
    card(slug, 'Board shelf', 'shelves', 'A store-bought pine board on two steel brackets, for about a tenth of the price of a folded steel shelf.', 'One saw cut. Done.',
         'Pine board, 1x12 or 1x8, on bought steel brackets', 'one saw cut, sanded and oiled', sizes,
         DRILL + 'A 6 ft 1x12 gives two 36 in shelves, and the store will usually make the cut. The 1x12 is for books, records and a turntable. The slim size is for jars and paperbacks. '
         'The board ends on the middle of each post, so the next shelf along can share the bracket, or one long board can run across several bays. '
         'For a bookend, screw a 1x6 offcut to the end. The bracket maker gives 200 lb a pair on a wall; that is not a figure for T-slot posts or for this board. The sums use 40 lb (20 lb for the slim one). They are not a rating. ' + SHARE,
         'The deep size reaches 13 in from the wall, close to where the front feet stand. Keep heavy things low.', fit='bolt-on')


def plant_board():
    slug, sizes = 'plant-board', {}
    for bay in (32, 37):
        d = 11.25; L = bay - .06; s = Store(slug, str(bay), -14, 8, bay); x = bay / 2; P = 9.25 if bay == 32 else 11
        w = ib(-L / 2, L / 2, -d - .05, -.05, 0, T).edges('|Z and <Y').fillet(6)
        for i in (-1, 0, 1): w = w.cut(ring('z', (i * P, -5.7), 2.75, -1, 2))
        s.board('board', w, '1x12', L); k = under(-x, 0, '10'); s.put('bracket', k, 'bought', GRAY, at=[[0, 0, 0], [bay, 0, 0]])
        pot = rev([(1.9 * I, 0), (3.0 * I, 5.2 * I), (3.2 * I, 5.2 * I), (3.2 * I, 6 * I), (2.9 * I, 6 * I), (2.7 * I, 5.4 * I)])
        s.put('pot-stand-in', shift(pot, -P * I, -5.7 * I, (T - 3.97) * I), 'bought', '#b9694a', at=[[0, 0, 0], [P, 0, 0], [2 * P, 0, 0]])
        hw(s, (BKT10[0], 2, BKT10[1]), (B12, 4), ('screw-wood-8x5/8', 4, '#8 x 5/8 in wood screw'))
        sizes[str(bay)] = s.done(numbers=dict(hole_in=5.5, wood_beside_hole_in=round(5.7 - 2.75 - .05, 2), board_at_the_holes=beam(30, bay, d - 5.5), top_bolt_pull_lb=pull(30, 5.7, 9.5)), tests=dict(bolts_reach_slot=s.bolts(k, -x, (-1.5, -11))))
    card(slug, 'Plant board', 'shelves', 'A pine board with three big holes that hold plant pots by the rim.', 'Three pots, one hole saw.', 'Pine board, 1x12, on bought steel brackets', 'one saw cut and three 5 1/2 in holes, cut with a jigsaw or hole saw, sealed', sizes,
         DRILL + 'Does the job of the laser-cut pot shelf. Draw round the pot, then cut 1/4 in inside the line, so the hole suits your own pots: 5 1/2 in is a guess for 6 in pots. Seal the wood, edges of the holes too. ' + SHARE,
         'Use pots with no drain holes, and lift them down to water. A wet board swells and rots.', fit='bolt-on')


def picture_ledge():
    slug, sizes = 'picture-ledge', {}
    for bay in (32, 37):
        L = bay - .06; s = Store(slug, str(bay), -4, 14, bay); x = bay / 2
        bk = ib(-L / 2, L / 2, -T, 0, 0, 3.5)
        zs = (.95, 2.75); hx = x - .6                                      # holes sit 0.1 in off the post's middle would miss the slot, so the board laps the whole post
        L2 = bay + 1; bk = ib(-L2 / 2, L2 / 2, -T, 0, 0, 3.5)
        for q in (-x, x):
            for z in zs: bk = bk.cut(ring('y', (q, z), .14, -2, 1)).cut(ring('y', (q, z), .33, -2, -T + .2))
        s.board('back', bk, '1x4', L2)
        s.board('floor', ib(-L2 / 2, L2 / 2, -T - 3.5, -T, 0, T), '1x4', L2)
        s.board('lip', ib(-L2 / 2, L2 / 2, -2 * T - 3.5, -T - 3.5, 0, 1.5).edges('|X and >Z and <Y').fillet(4), '1x2', L2)
        a = math.degrees(math.atan2(2.2, 11.8)); rec = ib(-6.2, 6.2, -.15, 0, 0, 12.3).rotate((0, 0, 0), (1, 0, 0), -a)
        b = bb(rec); rec = shift(rec, -x / 2 * I, (-T - .02) * I - 0, (T + .002) * I - b[4])
        bb_ = bb(rec); top = bb_[3]; rec = shift(rec, 0, -max(0, top + .02), 0)
        s.put('sleeve-stand-in', rec, 'bought', '#55707f', at=[[0, 0, 0], [x, 0, 0]])
        hw(s, (B34, 4), ('washer-1/4', 4), ('screw-wood-8x1-5/8', 10, '#8 x 1 5/8 in wood screw'), ('wood-glue', 1))
        sizes[str(bay)] = s.done(numbers=dict(room_for_things_deep_in=3.5, lip_above_floor_in=.75, load_lb=15, back_on_edge=beam(15, bay, T, 3.5), top_bolt_pull_lb=pull(15, 3, zs[1] - zs[0]), bolts_into_slot_in=round(.75 - .55 - .065, 3)),
                                 tests=dict(bolts_reach_slot=s.bolts(bk, -x, zs) and s.bolts(bk, x, zs)))
    card(slug, 'Picture ledge', 'shelves', 'Three pine strips screwed into a ledge that shows records, books and frames face out.', 'The gallery look, at lumber prices.', 'Pine boards, 1x4 and 1x2', 'three saw cuts, glue and screws, oiled', sizes,
         'Does the job of the laser-cut display shelf. Things lean back by their own weight, about 10 degrees, against the back strip and the posts. Glue and screw the floor to the back from behind, then the lip to the floor. '
         'Drill four 9/32 in holes on the post lines, then a 5/8 in recess in front, 1/5 in deep, so the bolts reach the slot and the heads sit low. The ledge laps both posts, so two ledges in a row need 1/2 in cut off each where they meet. ' + SHARE, fit='bolt-on')


def corner_board():
    slug = 'corner-board'; s = Store(slug, 'one', -14, 6); d, F = 9.25, 1.7
    pz = lambda w: w
    p2 = t.post(0, -14, 6, 0).rotate((0, 0, 0), (0, 0, 1), 90)                         # front face looks toward +x
    s.posts = [t.post(1.2, -14, 6, -F), t.post(25.9, -14, 6, -F), shift(p2, F * I, -25.9 * I, 0)]
    A = ib(.1, 26.9, -F - .05 - d, -F - .05, 0, T); Bd = ib(F + .05, F + .05 + d, -26.9, -F - .07 - d, 0, T)
    s.board('board-long', A, '1x10', 26.8); s.board('board-short', Bd, '1x10', 26.9 - F - .07 - d)
    k1 = shift(under(0, 0, '8'), 1.2 * I, -F * I, 0); s.put('bracket', k1, 'bought', GRAY, at=[[0, 0, 0], [24.7, 0, 0]])
    k2 = shift(under(0, 0, '8').rotate((0, 0, 0), (0, 0, 1), 90), F * I, -25.9 * I, 0); s.put('bracket-side', k2, 'bought', GRAY)
    yj = -F - .06 - d
    s.put('mending-plate', ib(4.2, 4.95, yj - 2, yj + 2, -.09, 0), 'bought', ZINC, at=[[0, 0, 0], [3.6, 0, 0]])
    hw(s, (BKT8[0], 3, BKT8[1]), (B12, 6), ('mending-plate-4in', 2, 'Steel mending plate, 4 in, with screws'), ('screw-wood-8x5/8', 14, '#8 x 5/8 in wood screw'))
    ok = all(vol(k1.intersect(ring('y', (1.2, -z), .125, -F - 2, -F))) < 1e-3 for z in HOLES['8'])
    z = s.finish(front=round(F + .05 + d, 2), numbers=dict(from_corner_in=[26.9, 26.9], board=beam(20, 24.7, d), joint='two mending plates under the boards'), tests=dict(bolts_reach_slot=ok))
    card(slug, 'Corner boards', 'corners', 'Two pine boards that meet in an inside corner, 27 in each way, on three steel brackets.', 'Turns the corner for under $40.', 'Pine board, 1x10, on bought steel brackets', 'two saw cuts, joined with mending plates, oiled', {'one': z},
         DRILL + 'Does the job of the laser-cut corner shelves. Three posts, front faces 1.7 in from their wall: two on the main wall, centered 1.2 and 25.9 in from the corner, and one on the second wall, centered 25.9 in from the corner. '
         'It needs 27 in clear on both walls. In our room a column is in the way at the desk corner. Put the short board on last, then screw the plates on from below. For a longer run, use longer boards and one more bracket for each post. ' + SHARE, fit='bolt-on')


# ---------- hanging things ----------
def hook_board():
    slug, sizes = 'hook-board', {}
    for bay, n in ((32, 5), (37, 6)):
        L = bay + 1; s = Store(slug, str(bay), -4, 6, bay); x = bay / 2; w = ib(-L / 2, L / 2, -T, 0, 0, 3.5); zs = (.85, 2.65)
        for q in (-x, x):
            for z in zs: w = w.cut(ring('y', (q, z), .14, -2, 1)).cut(ring('y', (q, z), .33, -2, -T + .2))
        s.board('board', w.edges('|X and <Y').fillet(3), '1x4', L); P = (bay - 5) / (n - 1)
        h = ib(-.4, .4, -T - .1, -T, .5, 3.1).union(ib(-.2, .2, -T - 1.6, -T - .05, .6, .85)).union(ib(-.2, .2, -T - 1.6, -T - 1.35, .6, 1.5)).union(ib(-.2, .2, -T - 2.6, -T - .05, 2.4, 2.65)).union(ib(-.2, .2, -T - 2.6, -T - 2.35, 2.4, 3.6))
        s.put('hook', shift(h, (-(bay - 5) / 2) * I, 0, 0), 'bought', GRAY, at=[[round(i * P, 4), 0, 0] for i in range(n)])
        hw(s, (B34, 4), ('washer-1/4', 4), ('coat-hook', n, 'Coat and hat hook with its screws (Everbilt or like it)'))
        sizes[str(bay)] = s.done(numbers=dict(hooks=n, load_lb=10 * n, back_on_edge=beam(10 * n, bay, T, 3.5), top_bolt_pull_lb=pull(10 * n, 3, 1.8)), tests=dict(bolts_reach_slot=s.bolts(w, -x, zs) and s.bolts(w, x, zs)))
    card(slug, 'Hook board', 'rail', 'A pine strip across the bay with store-bought coat hooks.', 'Hang it up, cheaply.', 'Pine board, 1x4, with bought hooks', 'one saw cut, oiled', sizes,
         'Does the job of the laser-cut rail and its hooks. Any screw-on hook works, so pick the look you like. Drill four 9/32 in holes on the post lines, then a 5/8 in recess in front, 1/5 in deep, so the bolts reach the slot. The sums assume 10 lb a hook. ' + SHARE, fit='bolt-on')


def conduit_bar():
    slug, sizes = 'conduit-bar', {}
    for bay in (32, 37):
        s = Store(slug, str(bay), -4, 4, bay); x = bay / 2; arm = bar_y(-x, 0, 0, -4)
        s.put('arm', arm, 'bar-1010', BAR, at=[[0, 0, 0], [bay, 0, 0]], length_in=4)
        up, dn = inside((-x, 0, .5), NY, Z), inside((-x, 0, -.5), NY, NZ)
        s.put('bracket-top', up, 'bought', ZINC, at=[[0, 0, 0], [bay, 0, 0]]); s.put('bracket-low', dn, 'bought', ZINC, at=[[0, 0, 0], [bay, 0, 0]])
        zc = .5 + .353; L = bay + 1
        s.put('conduit', ring('x', (-3.2, zc), .353, -L / 2, L / 2).cut(ring('x', (-3.2, zc), .311, -L, L)), 'bought', ZINC)
        st = ring('x', (-3.2, zc), .42, -x - .3, -x + .3).cut(ring('x', (-3.2, zc), .354, -x - 1, -x + 1)).cut(ib(-x - 1, -x + 1, -5, 0, -1, .5)).cut(ib(-x - 1, -x + 1, -3.2, 0, 0, zc)).union(ib(-x - .3, -x + .3, -3.2 + .354, -3.2 + .42, .5, zc)).union(ib(-x - .3, -x + .3, -3.2 + .354, -2.05, .5, .566))
        st = st.cut(ring('z', (-x, -2.45), .14, 0, 1)); s.put('strap', st, 'bought', GRAY, at=[[0, 0, 0], [bay, 0, 0]])
        hw(s, ('corner-bracket-10s', 4), ('conduit-1/2-10ft', round(L / 120, 2), '1/2 in EMT conduit, a share of a 10 ft stick'), ('conduit-strap-1/2', 2, 'One-hole strap for 1/2 in EMT conduit'), (B12, 2), ('end-cap-10s', 2))
        sizes[str(bay)] = s.done(front=5.4, numbers=dict(bar_from_wall_in=round(WALL + 3.2, 1), load_lb=20, conduit_stress_psi=round(20 * bay / 8 * .353 / (math.pi / 4 * (.353 ** 4 - .311 ** 4)))), tests=dict(bolts_reach_slot=s.bolts(up, -x, (1.08,)) and s.bolts(dn, -x, (-1.08,))))
    card(slug, 'Conduit bar', 'bars', 'A steel conduit bar on two short T-slot arms, for towels or light clothes.', 'Electrical aisle, meet towel rail.', '1/2 in EMT conduit and T-slot bar', 'saw cuts only', sizes,
         'Does the job of the long bar with laser-cut ends. Deburr both ends of the conduit with a file. The straps bolt to the top slot of each arm. For more weight or a longer span use 3/4 in conduit and its straps. The sum uses 20 lb. ', 'Not for pull-ups or climbing.', fit='bolt-on')


def tv_rails():
    slug, sizes = 'tv-rails', {}
    for key, bay, gap, wide, tall in (('32', 32, 8, 26, 9), ('37', 37, 8, 30, 9), ('32-monitor', 32, 0, 4.7, 4.7)):
        L = bay - 1.0; s = Store(slug, key, -6, gap + 6, bay); x = bay / 2; zs = [0, gap] if gap else [0]; at = [[0, 0, z] for z in zs]
        s.put('rail', shift(bar_x(L, 0), 0, 0, 0), 'bar-1010', BAR, at=at, length_in=L)                # between the posts, flush with their front faces
        for n, q, a in (('bracket-left', -1, X), ('bracket-right', 1, NX)): s.put(n, inside((q * (x - .5), .5, -.5), a, NZ), 'bought', ZINC, at=at)
        m = ib(-wide / 2, wide / 2, -.1, 0, gap / 2 - tall / 2, gap / 2 + tall / 2)
        if gap: m = m.cut(ib(-wide / 2 + 1, wide / 2 - 1, -1, 1, gap / 2 - tall / 2 + 1.1, gap / 2 + tall / 2 - 1.1))
        m = m.edges('|Y').fillet(4)
        for h in zs:
            for q in (-wide / 2 + .9, wide / 2 - .9): m = m.cut(ring('y', (q, h), .14, -1, 1))
        s.put('mount-stand-in', m, 'bought', FOAM)
        hw(s, ('corner-bracket-10s', 2 * len(zs)), (B12, 4 if gap else 2), ('washer-1/4', 4 if gap else 2),
           ('tv-mount-fixed', 1, "Fixed TV wall mount, rated for twice your TV's weight, with a wall plate that reaches both bars") if gap else ('monitor-mount-vesa', 1, 'Fixed or tilting monitor wall mount for 75 and 100 mm VESA holes'))
        sizes[key] = s.done(numbers=dict(bars=len(zs), bars_apart_in=gap, bar_sag_with_50_lb_in=round(50 / len(zs) * bay ** 3 / (48 * 10e6 * .044), 3)), tests=dict(narrower_than_bay=L <= bay - 1))
    card(slug, 'TV and monitor rails', 'screens', 'T-slot bars between two posts that take any store-bought TV or monitor wall mount.', 'Any mount. Any screen.', 'T-slot bar and a bought wall mount', 'bars cut square, nothing else', sizes,
         'Does the job of the laser-cut TV mount and screen bars. The bars sit flush with the front of the posts, so the mount bolts on as if they were studs. Slide the bars to suit the slots in your mount. '
         'The bought mount comes with its own rating and screen screws; the bars and brackets do not have one from us. Design B already uses this idea for its TV. The stiffness of the bar is the usual catalog figure for 10 series, 0.044 in4. ',
         'Use a fixed mount. A swing-arm mount puts the weight in front of the feet and can tip the wall. Anchor the wall to studs first.', fit='bolt-on')


def guitar_hanger():
    slug = 'guitar-hanger'; s = Store(slug, 'one', -10, 8); w = ib(-1.75, 1.75, -T, 0, -4, 4).edges('|Y').fillet(8); zs = (-3.2, 3.2)
    for z in zs: w = w.cut(ring('y', (0, z), .14, -2, 1)).cut(ring('y', (0, z), .33, -2, -T + .2))
    s.board('back', w, '1x4', 8)
    b = ib(-.875, .875, -2 * T, -T, -2, 2).edges('|Y').fillet(5); s.put('block-stand-in', b, 'bought', '#6b4a32')
    y = ring('y', (0, 0), .2, -3.4, -2 * T).union(ib(-1.3, 1.3, -3.6, -3.2, -.2, .2))
    for q in (-1, 1): y = y.union(ib(*sorted((q * .9, q * 1.35)), -5.6, -3.2, -.25, .25)).union(ib(*sorted((q * .9, q * 1.35)), -5.6, -5.2, -.25, .6))
    s.put('yoke-stand-in', y, 'bought', FOAM)
    hw(s, ('guitar-hanger', 1, 'Wood-block guitar wall hanger (String Swing CC01 or like it)'), (B34, 2), ('washer-1/4', 2), ('screw-wood-10x1-1/4', 2, '#10 x 1 1/4 in wood screw'))
    z = s.done(numbers=dict(load_lb=20, top_bolt_pull_lb=bolt_pull(20, 4.5, 6.4), bolts_apart_in=6.4), tests=dict(bolts_reach_slot=s.bolts(w, 0, zs)))
    card(slug, 'Guitar hanger', 'music', 'A store-bought guitar hanger on a short pine block that bolts to one post.', 'The boring one. It works.', 'Bought hanger on a 1x4 pine block', 'one saw cut', {'one': z},
         'Does the job of the rock horns hand without the two laser-cut steel pieces. The hanger bought here turns to suit crooked headstocks. Screw it to the block with screws no longer than 1 1/4 in, since the ones it comes with are for a wall. Keep both bolts tight. '
         'The body of the guitar rests on the post: add felt there. Some guitar finishes react with rubber, so check what the hanger says. Yoke sizes in the drawing are from the seller: about 5 1/2 in long and 1 7/8 in between the arms.')


# ---------- bar things ----------
def bottle(w, d, body, total, rn, rc):
    b = ib(-w / 2, w / 2, -d / 2, d / 2, 0, body).edges('|Z').fillet(rc * I).faces('>Z').edges().fillet(min(rc, .75) * I)
    n = cyl('z', (0, 0), rn * I, (body - .1) * I, (total - 1.) * I)
    b = b.union(shift(rev([(rn * 2.1 * I, 0), (rn * 1.4 * I, .35 * I), (rn * I, .75 * I)]), 0, 0, (body - .02) * I))
    return b.union(n).union(cyl('z', (0, 0), (rn + .1) * I, (total - 1.2) * I, total * I)).clean()


def crate(s, size, H, bay, kind, rail, deep=T):
    """A floor board on two brackets, a back and front strip, and two ends. Returns inner width and depth, and the bracket."""
    d = WIDE[size]; L = bay - .06; x = bay / 2; f = WIDE[rail]
    s.board('floor', ib(-L / 2, L / 2, -d - .05, -.05, 0, T), size, L)
    s.board('front', ib(-L / 2, L / 2, -d - .05 - T, -d - .05, 0, f).edges('|X and <Y').fillet(4), rail, L)
    s.board('back', ib(-L / 2, L / 2, -deep - .05, -.05, T, 2 * T + 1.5 - deep), '1x2', L)
    s.board('end', ib(-L / 2, -L / 2 + T, -d - .05, -deep - .05, T, T + H), rail, d - deep, at=[[0, 0, 0], [L - T, 0, 0]])
    k = under(-x, 0, kind); s.put('bracket', k, 'bought', GRAY, at=[[0, 0, 0], [bay, 0, 0]])
    return L - 2 * T, d - deep, k


def bottle_bunk():
    slug, sizes = 'bottle-bunk', {}
    for bay in (32, 37):
        for k_, size, bt, lb, ship, rail in (('small', '1x6', (3.4, 3.2, 6.1, 9.2, .6, .6), 3.0, 4.0, '1x4'), ('large', '1x8', (4.8, 4.5, 7.6, 12.9, .72, .8), 6.15, 5.92, '1x6')):
            key = f'{bay}-{k_}'; s = Store(slug, key, -9, 15, bay); W, dp, br = crate(s, size, WIDE[rail] - T, bay, '8', rail, 1.5); p = bt[0] + .35; n = int(W / p); m = int(W / ship)
            y0 = -1.55; yc = y0 - dp / 2; xs = [(i - (n - 1) / 2) * p for i in range(n)]
            q = shift(bottle(*bt), xs[0] * I, yc * I, (T + .002) * I); s.put('bottle-stand-in', q, 'bought', '#cbb996', at=[[round(x - xs[0], 4), 0, 0] for x in xs])
            hw(s, (BKT8[0], 2, BKT8[1]), (B12, 4), ('screw-wood-8x1-5/8', 14, '#8 x 1 5/8 in wood screw'), ('screw-wood-8x5/8', 4, '#8 x 5/8 in wood screw'), ('mat-non-slip', 1, 'Thin non-slip rubber drawer liner, cut to fit the floor'))
            hold = WIDE[rail] - T; lean = math.degrees(math.atan((dp - bt[1]) / hold)); tip = math.degrees(math.atan(bt[1] / 2 / (bt[3] * .42))); ld = n * lb
            sizes[key] = s.done(numbers=dict(bottles=n, room_front_to_back_in=round(dp, 2), front_strip_above_floor_in=hold, full_bottle_lb=lb, load_lb=round(ld, 1), floor=beam(round(ld, 1), bay, WIDE[size]), top_bolt_pull_lb=pull(ld, -yc, 5.75),
                                lean_forward_deg=round(lean, 1), would_tip_past_deg=round(tip, 1), load_center_from_wall_in=round(WALL - yc, 2)),
                                tests=dict(stays_behind_front_strip=hold >= 2.7, fits_front_to_back=bt[1] < dp, stops_before_tipping=lean < tip, bolts_reach_slot=s.bolts(br, -bay / 2, [-v for v in HOLES['8']])))
    card(slug, 'Bottle bunk', 'kitchen', "A pine shelf with a raised front that stands Maker's Mark bottles in a row.", 'Everyone gets a bunk. Nobody falls out.', 'Pine boards on bought steel brackets', 'saw cuts, glue and screws, oiled', sizes,
         DRILL + 'This replaces a folded aluminum version that cost about ten times as much. The bottles now stand side by side behind one front strip, where before each had its own opening. '
         'Small takes the 750 ml bottle and large the 1.75 l one. The bottles in the drawing (3.4 x 3.2 x 9.2 in and 4.8 x 4.5 x 12.9 in) are our estimate, so measure yours. Glue and screw the strips to the floor. Line the floor with non-slip liner so the bottles do not slide, and push them back against the back strip. ' + SHARE,
         'Full glass bottles are heavy and break. Check that all four bolts are tight before you load it. Do not put it over a bed, a seat or a doorway, and keep it out of reach of children.', fit='bolt-on')


def dram_rail():
    slug, sizes = 'dram-rail', {}
    nose = rev([(1.0 * I, 0), (1.0 * I, .15 * I), (.55 * I, .55 * I), (.95 * I, .95 * I), (1.25 * I, 1.65 * I), (1.15 * I, 2.4 * I), (.9 * I, 3.5 * I), (.88 * I, 4.5 * I)]); rock = rev([(1.375 * I, 0), (1.8125 * I, 3.875 * I)])
    nose = nose.cut(rev([(.8 * I, .85 * I), (1.17 * I, 1.65 * I), (1.07 * I, 2.4 * I), (.82 * I, 3.5 * I), (.8 * I, 4.6 * I)])); rock = rock.cut(rev([(1.32 * I, .6 * I), (1.73 * I, 3.9 * I)]))
    for bay, nr, nn in ((32, 4, 5), (37, 5, 5)):
        s = Store(slug, str(bay), -9, 7, bay); W, dp, br = crate(s, '1x6', 1.75, bay, '8', '1x3'); yc = -T - .05 - dp / 2; gap = (W - nr * 3.625 - nn * 2.5) / (nr + nn); x = -W / 2 + gap / 2; xr, xn = [], []
        for i in range(nr): xr.append(x + 1.8125); x += 3.625 + gap
        for i in range(nn): xn.append(x + 1.25); x += 2.5 + gap
        for nm, g, xs in (('rocks', rock, xr), ('nosing', nose, xn)): s.put(nm + '-glass-stand-in', shift(g, xs[0] * I, yc * I, (T + .065) * I), 'bought', '#c9dbe0', at=[[round(v - xs[0], 4), 0, 0] for v in xs])
        hw(s, (BKT8[0], 2, BKT8[1]), (B12, 4), ('screw-wood-8x1-5/8', 14, '#8 x 1 5/8 in wood screw'), ('screw-wood-8x5/8', 4, '#8 x 5/8 in wood screw'), ('cork-sheet', 1, 'Self-stick cork sheet, 1/16 in thick, cut to fit the floor'))
        ld = nr * 1.6 + nn * .8
        sizes[str(bay)] = s.done(numbers=dict(rocks_glasses=nr, nosing_glasses=nn, space_between_glasses_in=round(gap, 2), front_strip_above_floor_in=1.75, load_lb=round(ld, 1), floor=beam(round(ld, 1), bay, 5.5)), tests=dict(glasses_do_not_touch=gap > .15, bolts_reach_slot=s.bolts(br, -bay / 2, [-v for v in HOLES['8']])))
    card(slug, 'Dram rail', 'kitchen', 'A pine shelf with a low front strip that stands rocks glasses and nosing glasses in a row.', 'The bottles brought friends.', 'Pine boards on bought steel brackets', 'saw cuts, glue and screws, oiled', sizes,
         DRILL + 'Matches the Bottle bunk, and replaces a folded aluminum version with an opening for each glass. Glass sizes: Libbey 12 oz rocks glasses are listed at 3 1/2 to 3 5/8 in across the rim, and the Glencairn nosing glass at 2 1/2 in at its widest. Loads are our estimate. ' + SHARE,
         'Glass breaks. Check that all four bolts are tight, and do not put it over a bed, a seat or a doorway.', fit='bolt-on')


def candle_holder():
    slug, sizes = 'candle-holder', {}; yc = -10.3
    for key, dia, tall, lb in (('jar', 4.0, 6.6, 3.5), ('pillar', 3.0, 6.0, 1.7)):
        s = Store(slug, key, -4, 12); s.put('arm', bar_y(0, 0, 0, -12.5), 'bar-1010', BAR, length_in=12.5, file=f'{slug}-arm')
        up, dn = inside((0, 0, .5), NY, Z), inside((0, 0, -.5), NY, NZ); s.put('bracket-top', up, 'bought', ZINC, file=f'{slug}-bracket-top'); s.put('bracket-low', dn, 'bought', ZINC, file=f'{slug}-bracket-low')
        pan = ring('z', (0, yc), 3.05, .5, 2.5).cut(ring('z', (0, yc), 3, .55, 3)).union(ring('z', (0, yc), 3.5, 2.45, 2.5).cut(ring('z', (0, yc), 3.02, 0, 3)))
        for v in (-1.5, 1.5): pan = pan.cut(ring('z', (0, yc + v), .14, 0, 1))
        s.put('pan', pan, 'bought', '#c3c7cb', file=f'{slug}-pan')
        s.put('sand', ring('z', (0, yc), 2.98, .56, 1.3), 'bought', '#d8c8a4', file=f'{slug}-sand')
        c = ring('z', (0, yc), dia / 2, 1.301, 1.301 + tall).edges().fillet(3); s.put('candle-stand-in', c, 'bought', '#efe6d2', file=f'{slug}-{key}-candle-stand-in')
        hw(s, ('corner-bracket-10s', 2), (B12, 2), ('washer-1/4', 2), ('end-cap-10s', 0), ('cake-pan-6x2-round', 1, 'Round aluminum cake pan with straight sides, 6 in across and 2 in deep. Bare or anodized, never non-stick coated'), ('sand-play', 1, 'Dry play sand, about 2 lb'))
        s.hw = [h for h in s.hw if h['qty']]
        sizes[key] = s.finish(front=round(WALL - yc + 3.5, 2), numbers=dict(candle_in=[dia, tall], sand_deep_in=.75, candle_lb_estimate=lb, load_assumed_lb=10, candle_center_from_wall_in=round(WALL - yc, 2), bracket_bolts_apart_in=2.16, top_bolt_pull_lb=bolt_pull(10, -yc, 2.16), clear_space_above_candle_in=39, clear_space_around_candle_in=12),
                              tests=dict(bolts_reach_slot=s.bolts(up, 0, (1.08,)) and s.bolts(dn, 0, (-1.08,)), candle_12_in_from_wall_at_center=WALL - yc >= 12, no_wood_foam_or_print=all(d['f']['material'] in ('bought', 'bar-1010') for d in s.p)))
    card(slug, 'Candle holder', 'everyday', 'A T-slot arm with a deep metal pan of sand that holds one jar or pillar candle well out from the post.', 'A little glow, at arm\u2019s length.', 'T-slot bar with a bought aluminum pan', 'one saw cut; pan drilled with two 9/32 in holes', sizes,
         'This replaces a laser-cut steel arm and ring. Everything near the flame is metal or sand: no wood, foam, print or plastic end cap belongs here. Two brackets, above and below, hold the arm to the post. Bolt the pan to the top slot of the arm with a washer under each head, then pour in 3/4 in of dry sand and work the candle down a little, so it cannot slide. '
         'The sand also catches drips. A 22 oz Yankee Candle large jar is listed at 4 in across and 6.6 in tall. The pan is a common 6 x 2 in straight-sided cake pan. The sums use 10 lb, to allow for a knock. '
         'Clearance figures: Cheshire Fire and Rescue Service (UK) says at least one meter (three feet) between a candle and any surface above it, and never under a shelf. The U.S. Fire Administration says at least 12 in from anything that burns. The National Candle Association says to stop when 1/2 in of wax is left in a jar, or 2 in of a pillar.',
         'Open flame. Fit it only with open space above: at least 3 ft 3 in (1 meter), and never under a shelf. Keep 12 in clear all round from anything that burns. Never leave it lit alone, and keep it from children and pets.')


# ---------- wear and sport ----------
def cap_ladder():
    slug = 'cap-ladder'; N, P = 5, 7.; s = Store(slug, 'one', -6, N * P); yc = -4.1
    pad = ib(-2.75, 2.75, -7.9, -.05, 0, T).edges('|Z and <Y').fillet(40).edges('|Z and >Y').fillet(6); at = [[0, 0, i * P] for i in range(N)]
    oval = lambda rx, ry, z0, z1: cq.Workplane('XY').center(0, yc * I).ellipse(rx * I, ry * I).extrude((z1 - z0) * I).translate((0, 0, z0 * I))
    rg = oval(2.6, 3.2, T, T + .6).cut(oval(2.32, 2.92, 0, 3)).edges('>Z').fillet(2.5)
    for q in (-1, 1):
        for y in (yc - 2.2, yc + 2.2): c = (q * 1.79, y); rg = rg.cut(ring('z', c, .05, T - .1, T + .45)); pad = pad.cut(ring('z', c, .09, -1, 2))
    s.board('pad', pad, '1x6', 7.85, at=at); s.put('ring', rg, 'print-petg', '#d8a14a', at=at, fill=.5)
    k = under(0, 0, '4'); s.put('brace', k, 'bought', ZINC, at=at)
    dome = lambda c: cq.Workplane('XY').center(0, yc * I).ellipse((3.45 - c) * I, (4.1 - c) * I).workplane(offset=2.6 * I).ellipse((3.1 - c) * I, (3.7 - c) * I).workplane(offset=(2.1 - c) * I).ellipse(1.2 * I, 1.5 * I).loft(combine=True)
    cap = shift(dome(0).cut(shift(dome(.1), 0, 0, -.5)), 0, 0, (T + .01) * I)
    cap = shift(cap, 0, -.25 * I, 0); bill = cq.Workplane('XY').center(0, (yc - 1.1) * I).ellipse(3.3 * I, 5.7 * I).extrude(3).cut(cq.Workplane('XY').center(0, (yc - .25) * I).ellipse(3.4 * I, 4.0 * I).extrude(9)).intersect(ib(-4, 4, -14, yc - 1.9, 0, 1))
    cap = cap.union(shift(bill, 0, 0, (T + .01) * I)); big = max(cap.solids().vals(), key=lambda v: v.Volume()); cap = cq.Workplane(obj=big)
    s.put('cap-stand-in', cap, 'bought', '#8fa3b5', at=at)
    hw(s, (BRACE4[0], N, BRACE4[1]), (B12, 2 * N), ('screw-wood-8x5/8', 2 * N, '#8 x 5/8 in wood screw'), ('screw-wood-6x1', 4 * N, '#6 x 1 in wood screw'))
    z = s.done(numbers=dict(caps=N, shelf_spacing_in=P, room_above_cap_in=round(P - T - 4.7, 2), load_assumed_lb=5, top_bolt_pull_lb=bolt_pull(5, 4.1, 1.9)), tests=dict(bolts_reach_slot=s.bolts(k, 0, (-1.4, -3.3)), lift_clears_ring=P - T - 4.7 > .6, ring_under_250_mm=True))
    card(slug, 'Cap ladder', 'everyday', 'Five small pine shelves up one post, each holding one baseball cap by its rim.', 'Every cap keeps its shape.', 'Pine offcuts on bought corner braces, with printed rings', 'saw cuts, oiled; rings printed', {'one': z},
         'This replaces laser-cut and bent aluminum shelves. All five pads come out of 40 in of 1x6. Use as many as you like, 7 in apart or more. Open two holes in each brace to 9/32 in for the bolts: 4 in braces vary, so check that two holes fall on a straight line. '
         'The cap stands on its rim over a low ring, so nothing pushes on the crown. Lift it about 3/4 in and pull it toward you. Sizes used: caps 22 to 23 7/8 in around. The cap in the drawing is a plain stand-in. Plastic share: 50%. ' + SHARE,
         'Bills stick out about 13 in from the wall. Mount the shelves where nobody walks into them.')


def mat_cradle():
    slug = 'mat-cradle'; N, P = 2, 12.; s = Store(slug, 'one', -9, 22); d = 7.25; at = [[0, 0, 0], [0, 0, P]]
    s.board('floor', ib(-6, 6, -d - .05, -.05, 0, T), '1x8', 12, at=at); s.board('lip', ib(-6, 6, -d - .05 - T, -d - .05, 0, 2.5).edges('|X and <Y').fillet(5), '1x3', 12, at=at)
    k = under(0, 0, '8'); s.put('bracket', k, 'bought', GRAY, at=at)
    r = 2.9; s.put('mat-stand-in', ring('x', (-3.6, T + r + .01), r, -12, 12).cut(ring('x', (-3.6, T + r), .4, -13, 13)), 'bought', '#8d7fb0', at=at)
    hw(s, (BKT8[0], N, BKT8[1]), (B12, 2 * N), ('screw-wood-8x5/8', 2 * N, '#8 x 5/8 in wood screw'), ('screw-wood-8x1-5/8', 3 * N, '#8 x 1 5/8 in wood screw'))
    z = s.done(numbers=dict(cradles=N, spacing_in=P, largest_roll_in=7, lip_above_floor_in=1.75, load_assumed_lb=10, top_bolt_pull_lb=bolt_pull(10, 3.7, 5.75)), tests=dict(bolts_reach_slot=s.bolts(k, 0, [-v for v in HOLES['8']])))
    card(slug, 'Mat cradle', 'gear', 'A short pine shelf with a front lip holds a rolled yoga mat, foam roller or blanket on one post.', 'Roll it up, set it down.', 'Pine boards on bought steel brackets', 'saw cuts, screws, oiled', {'one': z},
         DRILL + 'This replaces a laser-cut and bent aluminum cradle. It takes rolls up to 7 in across. Set the roll down centered on the post: a 24 in mat sticks out 6 in at each end. Round the edges of the wood so foam does not snag. The sum assumes 10 lb. ' + SHARE,
         'Rolls stick out past the cradle and can be knocked off. Do not mount it over a bed or a doorway, and do not put hard or heavy rolls in it, such as weights.')


def hook_bars(s, x, z, L, tip, side=1):
    """Names and shapes for an arm of T-slot bar with an upright tip and the flat plate that joins them."""
    pts = [(-L, z - .5), (-L + 3, z - .5), (-L + 3, z + .5), (-L + 1, z + .5), (-L + 1, z + 2.5), (-L, z + 2.5)]
    return bar_y(x, z, 0, -L), bar_z(x, -L + .5, z + .5, z + .5 + tip), plate(x + side * .5, side, pts)


def golf_hook():
    slug, sizes = 'golf-hook', {}; s = Store(slug, 'bag', -40, 6); L = 3.5
    arm, tip, pl = hook_bars(s, 0, 0, L, 2); s.put('arm', arm, 'bar-1010', BAR, length_in=L); s.put('tip', tip, 'bar-1010', BAR, length_in=2); s.put('tip-plate', pl, 'bought', ZINC)
    pp = plate(-.5, -1, [(1, .5), (-2, .5), (-2, -.5), (0, -.5), (0, -2.5), (1, -2.5)]); s.put('post-plate', pp, 'bought', ZINC)
    dn = inside((0, 0, -.5), NY, NZ); s.put('bracket-low', dn, 'bought', ZINC)
    sl = ib(-.6, .6, -L + 1.0, -.02, .5, .6); s.put('saddle-pad', sl, 'bought', FOAM)
    zr, A = -18., 2.6; st = bar_y(0, zr, 0, -A); s.put('rest-arm', st, 'bar-1010', BAR, length_in=A); s.put('rest-bar', bar_x_at(12.4, -A - 1, zr), 'bar-1010', BAR, length_in=12.4)
    for n, z0, c in (('rest-bracket-top', zr + .5, Z), ('rest-bracket-low', zr - .5, NZ)): s.put(n, inside((0, 0, z0), NY, c), 'bought', ZINC)
    for n, q, a in (('bar-bracket-left', -1, NX), ('bar-bracket-right', 1, X)): s.put(n, inside((q * .5, -A, zr), a, Y), 'bought', ZINC)
    s.put('horn', bar_y(-5.7, zr, -A - 1, -A - 4), 'bar-1010', BAR, length_in=3, at=[[0, 0, 0], [11.4, 0, 0]])
    s.put('horn-bracket', inside((-5.2, -A - 1, zr), X, NY), 'bought', ZINC); s.put('horn-bracket-right', inside((5.2, -A - 1, zr), NX, NY), 'bought', ZINC)
    Rb = 5.; bc = -A - 1 - .4 - Rb; bag = ring('z', (0, bc), Rb, -33, 1.5).union(ring('x', (-1.9, 1.02), .35, -2, 2))
    for q in (-1, 1): bag = bag.union(ib(*sorted((q * 1.5, q * 2.)), bc + 4, -1.6, .75, 1.3))
    s.put('bag-stand-in', bag.cut(ib(-7, 0, bc - 6, bc + Rb - 1.0, -40, 3)).cut(ib(-7, 0, bc + Rb - 1.05, -A - 1.3, -40, .7)), 'bought', '#5f7a68')      # half a bag, so the hook shows
    hw(s, ('corner-bracket-10s', 7), ('corner-plate-10s', 2), (TUBE[0], 2, TUBE[1]), ('end-cap-10s', 6))
    W = 50; seat = 1.5
    f = uni([arm, tip, pl, sl]); ok = max(vol(shift(bag, 0, a * I, b * I).intersect(f)) for a, b in ((0, 1), (0, 2.2), (-1, 2.2), (-2.5, 2.2))) < 1e-2
    sizes['bag'] = s.finish( numbers=dict(load_case_lb=W, handle_room_front_to_back_in=L - 1, tip_above_arm_in=2, lift_to_release_in=2.2, arm_bending_stress_psi=round(W * seat * .5 / .044), share_of_6063_T5_yield=round(W * seat * .5 / .044 / 21000, 3),
                            published_10_series_corner_bracket_lb=325, published_10_series_flat_plate_lb=175, bag_11_in_centre_from_wall_in=round(WALL - bc + .5, 1), lower_bar_below_hook_in=18), tests=dict(bolts_reach_slot=s.bolts(dn, 0, (-1.08,)), bag_lifts_off=ok, center_inside_feet=WALL - bc + .5 < 13.95))
    s = Store(slug, 'loose-clubs', -28, 5); w = ib(-5.5, 5.5, -5.55, -.05, 0, T); xs = [-4., -1.35, 1.35, 4.]
    for x in xs: w = w.cut(ring('z', (x, -2.9), .375, -1, 2)).cut(ib(x - .375, x + .375, -6, -2.9, -1, 2))
    s.board('rack', w, '1x6', 11); k = under(0, 0, '4'); s.put('brace', k, 'bought', ZINC)
    cl = ring('z', (0, -2.9), .2, -24, 1.3).union(ring('z', (0, -2.9), .44, -24, -14)).union(ib(-.35, .35, -5.6, -2.5, 1.0, 1.9).edges('|X').fillet(4)).union(ring('z', (0, -2.9), .5, T + .01, 1.3))
    s.put('club-stand-in', shift(cl, xs[0] * I), 'bought', '#9aa3ab', at=[[round(x - xs[0], 4), 0, 0] for x in xs])
    hw(s, (BRACE4[0], 1, BRACE4[1]), (B12, 2), ('screw-wood-8x5/8', 2, '#8 x 5/8 in wood screw'), ('felt-self-stick-1/8', 1, 'Self-stick felt, to line the slots'))
    sizes['loose-clubs'] = s.done(numbers=dict(clubs=4, slot_in=.75, load_case_lb=8, top_bolt_pull_lb=bolt_pull(8, 2.9, 1.9)), tests=dict(bolts_reach_slot=s.bolts(k, 0, (-1.4, -3.3))))
    card(slug, 'Golf bag hook', 'gear', 'A hook made of T-slot bar takes the bag by its top handle, and a padded bar lower down keeps it from swinging.', 'Nineteenth hole, zero floor space.', 'T-slot bar, standard plates and brackets, foam pipe cover', 'saw cuts only', sizes,
         'This replaces a laser-cut steel hook and rest. The arm is the same bar as the wall, held by a flat plate on the side of the post and a bracket below. Wrap the arm, the lower bar and its two horns in foam pipe cover so nothing rubs the bag. '
         'Set the lower bar about 18 in below the hook. Mount the hook at least 40 in off the floor so a 36 in bag hangs clear. To take the bag, lift it about 2 1/2 in and pull it toward you. That is a full bag, so use two hands. '
         'Load case: 50 lb, the most a bag maker (Vessel) gives for a loaded tour bag. A T-slot catalog (TSLOTS) gives direct loads on 10 series bar of 175 lb for a flat joining plate and 325 lb for a corner bracket. Those are other bolts, so read them only as a rough size. Tighten the bolts well and check them for creep. '
         'The hook takes a handle up to about 1 3/4 in thick. The lower bar stands out on its own short arm, so the bag hangs clear of the tip. Measure yours. A tip 2 in high stops a bumped bag. The bag in the drawing is a plain stand-in. '
         'Size "loose-clubs" is a short pine board with four slots. Line the slots with felt.',
         'A full golf bag is heavy. Anchor the wall to studs before you hang one, and do not let children pull on it.')


def rifle_rest():
    slug, sizes = 'rifle-rest', {}
    for bay in (32, 37):
        L = bay - 1.; s = Store(slug, str(bay), -7, 7, bay); x = bay / 2; s.put('bar', bar_x(L, 0), 'bar-1010', BAR, length_in=L)
        for n, q, a in (('end-bracket-left', -1, X), ('end-bracket-right', 1, NX)): s.put(n, inside((q * (x - .5), .5, -.5), a, NZ), 'bought', ZINC)
        D = 4.; c0 = -8.5; at = [[0, 0, 0], [17, 0, 0]]; arm, tip, pl = hook_bars(s, c0, 0, D, 2)
        s.put('arm', arm, 'bar-1010', BAR, at=at, length_in=D); s.put('tip', tip, 'bar-1010', BAR, at=at, length_in=2); s.put('tip-plate', pl, 'bought', ZINC, at=at)
        for n, q, a in (('arm-bracket-left', -1, NX), ('arm-bracket-right', 1, X)): s.put(n, inside((c0 + q * .5, 0, 0), a, NY), 'bought', ZINC, at=at)
        s.put('pad', ib(c0 - .6, c0 + .6, -D + 1, -.02, .5, .875), 'bought', FOAM, at=at)
        eye = ib(-1.5, 1.5, -.1, 0, -.5, .5).edges('|Y').fillet(8).cut(ring('y', (-1.1, 0), .14, -1, 1)).cut(ring('y', (1.1, 0), .14, -1, 1)); lp = ring('z', (0, -.1), .65, -.125, .125).cut(ring('z', (0, -.1), .4, -1, 1)).intersect(ib(-2, 2, -3, -.05, -1, 1))
        s.put('steel-eye', eye.union(lp), 'bought', GRAY)
        yc = -1.5; z = .875 + .6; g = ring('x', (yc, z), .4, -16, -11.6).union(ring('x', (yc, z), .6, -11.7, 1.3)).union(ib(1.2, 8.1, yc - .6, yc + .6, z - .59, z + 1.3)).union(ring('x', (yc, z), .58, 8, 15)).union(slab([(v * I, h * I) for v, h in ((11, z - .55), (16, z - 2.4), (16, z + .7), (11, z + .7))], 'XZ', (yc - .6) * I, (yc + .6) * I))
        g = g.union(slab([(v * I, h * I) for v, h in ((5.6, z - .5), (7, z - .5), (7.4, z - 4), (6, z - 4))], 'XZ', (yc - .5) * I, (yc + .5) * I))
        s.put('rifle-stand-in', g, 'bought', '#4a4f57')
        hw(s, ('corner-bracket-10s', 6), ('corner-plate-10s', 2), (TUBE[0], 1, TUBE[1]), ('pad-eye-3x1', 1, 'Stainless pad eye, about 3 x 1 in, loop at least 3/4 in inside'), ('bolt-1/4-20x1/2-pin+nut', 2, '1/4-20 x 1/2 in pin-in (tamper-resistant) button head bolt with slide-in nut'), ('end-cap-10s', 4), ('cable-gun-lock-14-in', 1, 'Cable gun lock, about 15 in'))
        fixed = uni([arm, tip, pl, shift(arm, 17 * I), shift(tip, 17 * I), shift(pl, 17 * I)])
        path = [(0, .8), (0, 2.4), (-2, 2.4), (-5, 2.4)]; hit = max(vol(shift(g, 0, a * I, b * I).intersect(fixed)) for a, b in path)
        sizes[str(bay)] = s.done(numbers=dict(cradles_apart_in=17, room_front_to_back_in=3, tip_above_arm_in=2, load_case_lb=10, arm_bending_stress_psi=round(5 * 1.5 * .5 / .044), lift_out_overlap_mm3=round(hit, 2)), tests=dict(lifts_out=hit < 1e-2, narrower_than_bay=L <= bay - 1))
    card(slug, 'Rifle rest', 'gear', 'Two padded T-slot arms on a level bar hold one unloaded AR-15 pattern rifle, with a steel eye for a cable lock.', 'Level, padded, locked.', 'T-slot bar, standard plates and brackets, foam pipe cover', 'saw cuts only', sizes,
         'This replaces laser-cut cradles and a laser-cut lock plate. The bar sits between two posts, flush with their front faces. Slide the two arms along it until they meet the handguard and the stock, clear of the magazine and the controls. Wrap the arms and tips in foam pipe cover. '
         'The gap is 3 in from bar to tip, less the foam. Lift the rifle about 2 1/2 in and bring it toward you. Run the cable lock through the action and the steel eye. Use tamper-resistant bolts on the eye. The rifle in the drawing is a plain stand-in, and its sizes are our estimate. The load case is 10 lb. ',
         'An open rest for one unloaded, locked rifle. It is not a safe, and the lock only slows someone down. Where children live or visit, use a locked cabinet. Follow your local storage law.', fit='bolt-on')


def bat_rack():
    import build_new_sport as sp
    slug, sizes = 'bat-rack', {}; ay = -2.9; dz = -24.; top = A125 / I                      # the bat and cup are drawn to sit on a plate whose top is at 1/8 in
    def knob(w, x): w = w.cut(ring('z', (x, ay), .71, -2, 2)).cut(ib(x - .71, x + .71, -7, ay, -2, 2)); return w
    bt = sp.bat(ay * I); cup = shift(sp.collar(ay * I), 0, 0, A125)
    def peg(x): return ring('y', (x, dz + .8), .25, -5.5, -.02)
    for key, bay, n in (('one-bat', None, 1), ('32', 32, 7), ('37', 37, 8)):
        s = Store(slug, key, -31, 4, bay); W = (bay - .06) if bay else 5.5; p = 4.; xs = [(i - (n - 1) / 2) * p for i in range(n)]; px = [x + q for x in xs[:1] for q in (-1.9, 1.9)] + [x + 2 for x in xs[1:]] if n > 1 else [-1.7, 1.7]
        if n > 1: px = [xs[0] - 2] + [x + 2 for x in xs]
        w = ib(-W / 2, W / 2, -5.55, -.05, top - T, top)
        for x in xs: w = knob(w, x)
        s.board('knob-board', w, '1x6', W)
        r = ib(-W / 2, W / 2, -T, 0, dz, dz + 2.5); bx = bay / 2 if bay else 0; zs = (dz + .8, dz + 1.7) if not bay else (dz + 1.25,)
        if not bay: px = [-1.7, 1.7]; zs = (dz + .5, dz + 2.)
        r = ib(-(bay + 1) / 2, (bay + 1) / 2, -T, 0, dz, dz + 2.5) if bay else r
        for q in ((-bx, bx) if bay else (0,)):
            for z in zs: r = r.cut(ring('y', (q, z), .14, -2, 1)).cut(ring('y', (q, z), .33, -2, -T + .2))
        for x in px: r = r.cut(ring('y', (x, dz + .8), .25, -2, 2))
        s.board('peg-rail', r, '1x3', bay + 1 if bay else W)
        s.put('peg', peg(px[0]), 'bought', '#b98b55', at=[[round(x - px[0], 4), 0, 0] for x in px])
        s.put('knob-cup', shift(cup, xs[0] * I), 'print-petg', WARM, fill=.6, at=[[round(x - xs[0], 4), 0, 0] for x in xs], file=f'{slug}-knob-cup' + ('-row' if bay else ''))
        s.put('bat-stand-in', shift(bt, xs[0] * I), 'bought', '#d9b27c', at=[[round(x - xs[0], 4), 0, 0] for x in xs])
        kd = '8' if bay else '2'; k = shift(under(-bx, 0, kd), 0, 0, (top - T) * I); s.put('bracket', k, 'bought', GRAY, at=[[0, 0, 0], [bay, 0, 0]] if bay else None)
        f = uni([w, shift(cup, xs[0] * I), peg(px[0]), peg(px[1]), r]); b0 = shift(bt, xs[0] * I); out = max(vol(shift(b0, 0, a, z).intersect(f)) for a, z in ((0, 6), (0, 19), (-15, 19), (-30, 19), (-60, 19), (-110, 19)))
        bb_ = BKT8 if bay else BRACE2
        hw(s, (bb_[0], 2 if bay else 1, bb_[1]), (B12, 4 if bay else 2), (B34, 2), ('washer-1/4', 2), ('screw-wood-6x1', 3 * n, '#6 x 1 in wood screw'), ('screw-wood-8x5/8', 4, '#8 x 5/8 in wood screw'), ('dowel-1/2-per-ft', round(len(px) * .46, 1), '1/2 in hardwood dowel, by the foot'))
        sizes[key] = s.done(numbers=dict(bats=n, bat_spacing_in=p, load_case_lb=3 * n if bay else 10, gap_between_pegs_in=round(px[1] - px[0] - .5, 2)), tests=dict(bat_lifts_out=out < 1e-2, barrel_2_75_fits_between_pegs=px[1] - px[0] - .5 >= 2.85, bolts_reach_slot=s.bolts(k, -bx, [top - T - v for v in HOLES[kd]]) and s.bolts(r, -bx, zs)))
    card(slug, 'Bat rack', 'gear', 'Bats hang by the knob in a dished cup on a pine board, with pegs lower down that keep the barrels from swinging.', 'On deck, off the floor.', 'Pine boards, dowels and bought brackets, with printed knob cups', 'saw cuts and holes, glued pegs, oiled; cups printed', sizes,
         DRILL + 'This replaces two laser-cut and bent aluminum shelves. One post, or a full row across a bay: 7 bats at 32 in, 8 at 37 in. Cut the slots with a 1 3/8 in hole saw or spade bit and two saw cuts each. Glue the 1/2 in pegs into the lower rail. '
         'To take a bat, lift it about 3/4 in and pull it toward you. A bat that is only bumped stays in the dish. Sizes used: barrels to 2 3/4 in, knobs 1 1/2 to 2 1/4 in. Axe-shaped knobs do not fit. '
         'The pegs are drawn 24 in below the board, for bats from about 28 to 34 in. Slide them to suit. Load cases: 10 lb on the one-bat board, 3 lb a bat on the rows. Cups print flat side down, 60% fill. ' + SHARE,
         'Not for pulling, climbing or hanging on: a tugged bat lifts out. A bat that is dropped can hurt a foot or a child. Hang it where small children cannot reach.', fit='bolt-on', also_fits=['one-post'])


def watch_bar():
    slug = 'watch-bar'; s = Store(slug, 'one', -4, 5); L, A = 20.5, 3.
    st = bar_y(0, 0, 0, -A); s.put('arm', st, 'bar-1010', BAR, length_in=A); cb = bar_x_at(L, -A - 1, 0); s.put('cross-bar', cb, 'bar-1010', BAR, length_in=L)
    up, dn = inside((0, 0, .5), NY, Z), inside((0, 0, -.5), NY, NZ); s.put('post-bracket-top', up, 'bought', ZINC); s.put('post-bracket-low', dn, 'bought', ZINC)
    s.put('bar-bracket-left', inside((-.5, -A, 0), NX, Y), 'bought', ZINC); s.put('bar-bracket-right', inside((.5, -A, 0), X, Y), 'bought', ZINC)
    x0, x1, yb = 1.55, L / 2, -A - .5; fo = tube(x0, x1, yb, 0); s.put('foam-right', fo, 'bought', FOAM); s.put('foam-left', fo.mirror('YZ'), 'bought', FOAM)
    gap = .03; rr = .875 + gap; loop = 7.25; h = (loop - math.pi * 2 * rr) / 2
    o = lambda r, a, b: ring('x', (yb, 0), r, a, b).union(ring('x', (yb, -h), r, a, b)).union(ib(a, b, yb - r, yb + r, -h, 0))
    w = o(rr + .11, -.39, .39).cut(o(rr, -1, 1)).union(ring('y', (0, -.1), .83, yb - rr - .5, yb - rr - .05)).union(ring('x', (yb - rr - .28, -.1), .12, .78, .95)); P = 2.1
    xs = [x0 + .95 + i * P for i in range(4)]; w = shift(w, xs[0] * I); s.put('watch', w, 'bought', '#b4b9bf', at=[[round(x - xs[0], 4), 0, 0] for x in xs] + [[round(-x - xs[0], 4), 0, 0] for x in xs])
    hw(s, ('corner-bracket-10s', 4), ('end-cap-10s', 2), (TUBE[0], 1.5, TUBE[1]), ('velvet-sheet-adhesive', 1, 'Self-adhesive velvet or felt sheet, about 8 x 12 in, to cover the foam. Optional'))
    z = s.done(numbers=dict(watches_held=8, room_for_each_watch_in=P, roll_around_in=round(math.pi * 1.75, 2), loop_drawn_in=loop, load_lb=3.2, root_with_10_lb_tug_psi=round(10 * 4 * .5 / .044)), tests=dict(bolts_reach_slot=s.bolts(up, 0, (1.08,)) and s.bolts(dn, 0, (-1.08,)), last_watch_stays_on=xs[-1] + .5 < x1))
    card(slug, 'Watch bar', 'everyday', 'A T-slot bar in foam pipe cover with two open ends that shows eight watches face out.', 'Pick a favorite. Change your mind.', 'T-slot bar, standard brackets, foam pipe cover', 'two saw cuts', {'one': z},
         'This replaces a laser-cut and bent plate with printed rolls. Holds 8 watches, four on each side. Foam made for 1 in pipe comes slit along its length: open it, wrap the bar and stick it shut. That gives a roll about 5.5 in around, which takes loops of about 6 to 7 1/4 in. '
         'Slide a closed bracelet or buckled strap on from either end. A wrap of velvet grips better, looks better and keeps dark foam off light straps. Watch sizes: cases of 36 to 44 mm, each with 2.1 in of room. Push an end cap into each end.',
         'Do not hang bags or coats on the arms. A knock from below can lift a watch off, so do not put it where people brush past.')


def sunglasses_rail():
    slug, N, P = 'sunglasses-rail', 5, 3.5; H = N * P + .5; s = Store(slug, 'one', -3, H + 1); zs = (.5, P * 2 + .35, H - .45)
    w = ib(-1.25, 1.25, -T, 0, 0, H).edges('|Y').fillet(9)
    for z in zs: w = w.cut(ring('y', (0, z), .14, -2, 1)).cut(ring('y', (0, z), .33, -2, -T + .2))
    zn = [1.9 + i * P for i in range(N)]
    for z in zn: w = w.cut(ring('y', (0, z - .1), .09, -2, 1))
    s.board('strip', w, '1x3', H); y0, y1 = -T, -T - 2.1
    n = slab([(-5, 3), (5, 3), (8.2, -1), (9, -7), (10, -12), (-10, -12), (-9, -7), (-8.2, -1)], 'XZ', y1 * I, y0 * I).edges('|Y').fillet(1.6).union(slab([(-5, 1), (5, 1), (8, 0), (7, 9), (4, 12), (-4, 12), (-7, 9), (-8, 0)], 'XZ', y1 * I, y1 * I + 4).edges('|Y').fillet(1.2))
    n = n.cut(ring('y', (0, -.1), .055, y0 - .8, y0 + .1)); nose = shift(n, 0, 0, zn[0] * I); at = [[0, 0, round(z - zn[0], 4)] for z in zn]
    s.put('nose', nose, 'print-petg', '#6b5344', at=at, fill=.5, lay='x')
    half = [(9, 0), (10.5, -9), (15, -24), (26, -34), (52, -34), (65, -22), (71, 6), (72, 14), (12, 14), (8, 10)]
    g = slab(half + [(-x, z) for x, z in reversed(half)], 'XZ', 0, 4).cut(slab([(9.01, 0), (-9.01, 0), (-10.5, -9), (-15, -24), (-26, -34.1), (26, -34.1), (15, -24), (10.5, -9)], 'XZ', -1, 5)).union(B(66, 72, 3.9, 20, 5, 12)).union(B(-72, -66, 3.9, 20, 5, 12)).union(B(-66.1, 66.1, 16, 20, 5, 12))
    g = shift(g, 0, y1 * I + 6, zn[0] * I + 3.1); s.put('sunglasses', g, 'bought', '#4a4f57', at=at)
    hw(s, (B34, 3), ('washer-1/4', 3), ('screw-wood-6x1-1/4', N, '#6 x 1 1/4 in wood screw, from behind into each nose'), ('velvet-sheet-adhesive', 1, 'Self-adhesive velvet or felt sheet, under 1 mm thick'))
    f = uni([w, nose, shift(nose, 0, 0, P * I)]); hit = max(vol(shift(g, 0, a, b).intersect(f)) for a, b in ((0, 2), (0, 9.5), (-10, 9.5), (-25, 9.5), (-60, 9.5)))
    z = s.done(numbers=dict(pairs_held=N, spacing_in=P, lift_to_clear_lip_mm=9.5), tests=dict(bolts_reach_slot=s.bolts(w, 0, zs), lifts_out=hit < .01))
    card(slug, 'Sunglasses rail', 'everyday', 'A pine strip with five soft noses, each holding one pair by the bridge.', 'Five noses, no faces.', 'Pine board, 1x3, with printed noses', 'one saw cut, oiled; noses printed', {'one': z},
         'This replaces a laser-cut aluminum strip with five bent tongues. Holds 5 pairs. Screw each nose on from behind before you bolt the strip to the front slot of one post. Recess the three bolts 1/5 in so they reach the slot. Each pair rests on its bridge, so the lenses hang in the air. '
         'Lift about 3/8 in and pull forward to take one. Fits pairs about 144 mm wide with a bridge of 14 to 24 mm. Very wrapped sport shields with no bridge gap will not fit. Stick velvet on the top and sides of each nose. Plastic share: 50%. ' + SHARE,
         'The noses stick out about 3 in at eye height. Do not put the rail on a post people walk close to.')


PARTS = {f.__name__.replace('_', '-'): f for f in (board_shelf, plant_board, picture_ledge, corner_board, hook_board, conduit_bar, tv_rails, guitar_hanger, bottle_bunk, dram_rail, candle_holder, cap_ladder, mat_cradle, golf_hook, rifle_rest, bat_rack, watch_bar, sunglasses_rail)}
if __name__ == '__main__': main(PARTS)
