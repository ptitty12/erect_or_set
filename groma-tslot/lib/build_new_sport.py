# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Sport and gear mounts: bat rack, golf hook and ball ladder.
Usage: python -I build_new_sport.py [--shots <folder>] [slug ...]
Millimetres. Frames follow SPEC.md and NEW-PARTS.md."""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *
from build_new_entry import B38, B12

DARK, WARM, BALLC = '#2f3a45', '#c98a4b', '#f3efe6'
H = 3.56                                                             # hole radius for a 1/4 in bolt
TRIM = ('edge-trim-1/8', 'Rubber edge trim (U channel) for 1/8 in sheet, about 3 ft')


def tab(w, x0, x1, z0, z1, r=14):
    """Outline of a flange against the post: corners rounded at the far end. Box to intersect with."""
    b = B(x0, x1, -12, 1, min(z0, z1), max(z0, z1))
    return b.edges('|Y and ' + ('>Z' if z1 > z0 else '<Z')).fillet(r)


def drill(w, zs):
    for z in zs: w = w.cut(cyl('y', (0, z), H, -10, 5))
    return w


# ---------- bat rack ----------
KN, WALL_H, LIP = 29., 16., 4.                                       # recess radius, wall height, floor thickness
THROAT, NOTCH = 16.3, 39.5                                           # half the handle opening, half the barrel notch
DROP = -24 * I                                                       # barrel rest below the knob plate


def bat(y):
    """A 33 in wood bat, knob up. Diameters from a published 33 in template, barrel drawn at the full 2 5/8 in."""
    d = [(0, 1.8), (.12, 2), (.62, 2), (.8, 1.7), (1.1, 1.2), (3, 1.1), (6, 1), (12, 1), (15, 1.06), (18, 1.25), (21, 1.75), (24, 2.2), (27, 2.5), (30, 2.62), (32.4, 2.62), (33, 1.7)]
    top = A125 + LIP + .8 * I + 4.1
    return shift(rev([(q / 2 * I, top - z * I) for z, q in d][::-1]), 0, y, 0)


def collar(y):
    c = cyl('z', (0, y), KN + 4, 0, LIP + WALL_H).faces('>Z').edges().chamfer(1.2)
    c = c.cut(cyl('z', (0, y), KN, LIP, 99)).cut(cyl('z', (0, y), THROAT, -1, 99)).cut(B(-THROAT, THROAT, y - 60, y, -1, 99))
    cone = rev([(THROAT, LIP - 2.5), (THROAT + 2.5, LIP)]); c = c.cut(shift(cone, 0, y, 0))
    for x in (-1, 1): c = c.cut(cyl('z', (x * 24.5, y + 4), 1.7, -1, 3.4))
    return c.cut(cyl('z', (0, y + 23.5), 1.7, -1, 3.4))


def collar_holes(w, x, y):
    for dx, dy in ((-24.5, 4), (24.5, 4), (0, 23.5)): w = w.cut(cyl('z', (x + dx, y + dy), 2.25, -1, 10))
    return w


def bat_tests(ay, fixed, cup, plate):
    """Way out: up, then forward. And: a small knob that is only pushed forward must be stopped."""
    b = bat(ay); f = uni(fixed)
    out = [vol(shift(b, 0, 0, z).intersect(f)) for z in (0, 6, 12, 19)] + [vol(shift(b, 0, -y, 19).intersect(f)) for y in (6, 15, 30, 50, 80)]
    k = cyl('z', (0, ay), .75 * I, A125 + LIP + .2, A125 + LIP + 18)
    stop = [vol(shift(k, 0, -15, 0).intersect(cup)) > 1, vol(shift(k, 0, -15, 0).intersect(cup)) > 1 and vol(shift(k, 0, -12, 0).intersect(cup)) < 1e-3]
    stop.append(vol(shift(b, 0, -20, 0).intersect(cup)) > 1)          # the wood bat itself, bumped but not lifted
    return max(out) < 1e-2, all(stop)


def bat_nums():
    return dict(handle_opening_in=round(2 * THROAT / I, 2), knob_recess_in=round(2 * KN / I, 2), lift_to_release_in=[round(WALL_H / I, 2), .75],
                barrel_notch_in=round(2 * NOTCH / I, 2), barrel_notch_with_trim_in=round((2 * NOTCH - 4) / I, 2), room_around_2_75_in_barrel_in=round((2 * NOTCH - 4) / I - 2.75, 2))


def bat_rack():
    slug = 'bat-rack'; sizes = {}
    # one post
    ay = -47.
    s = Size(slug, 'one-bat', posts=[one_post(-760, 200)])
    p, fl, _ = fold([(0, 106), (0, 0), (-92, 0)][::-1], A125, 'YZ', -60, 60)
    p = p.intersect(tab(p, -30, 30, -1, 106).union(cyl('z', (0, ay), 38, -1, 9)).union(B(-30, 30, ay, -9, -1, 9)))
    p = p.cut(cyl('z', (0, ay), 18, -1, 9)).cut(B(-18, 18, -120, ay, -1, 9)); p = collar_holes(p, 0, ay)
    zs = [38, 90]; p = drill(p, zs)
    s.add('knob-plate', p, 'al5052-0.125', DARK, blank=(76, fl), bends=1)
    c = shift(collar(ay), 0, 0, A125); s.add('knob-cup', c, 'print-petg', WARM, fill=.6)
    q, f2, _ = fold([(-92, 0), (0, 0), (0, -84)][::-1], A125, 'YZ', -60, 60)
    q = shift(q, 0, 0, 0)
    R = NOTCH + 14
    q = q.intersect(tab(q, -30, 30, 4, -84).union(cyl('z', (0, ay), R, -9, 9)).union(B(-R, R, ay - 30, ay, -9, 9)).union(B(-30, 30, ay, -9, -9, 9)).intersect(B(-99, 99, ay - 30, 9, -99, 9)))
    q = q.cut(cyl('z', (0, ay), NOTCH, -9, 9).intersect(B(-99, 99, -99, -7, -9, 9))).cut(B(-NOTCH, NOTCH, -120, ay, -9, 9))
    q = q.edges('|Z and <Y').fillet(5)
    z2 = [-20, -71]; q = shift(drill(q, z2), 0, 0, DROP)
    s.add('barrel-rest', q, 'al5052-0.125', DARK, blank=(2 * R, f2), bends=1)
    bt = bat(ay); s.add('bat-stand-in', bt, 'bought', '#d9b27c')
    free, stop = bat_tests(ay, [p, c, q, s.posts[0]], c, p)
    hw(s, (B38, 4), ('screw-m4x10-button', 3, 'M4 x 10 mm button head screw, stainless'), (TRIM[0], 1, TRIM[1]))
    arm = -ay / I
    sizes['one-bat'] = s.finish(numbers=dict(**bat_nums(), load_case_lb=20, bend_at_load=bending(20, arm, 60 / I, .125), top_bolt_pull_lb=bolt_pull(20, arm, 52 / I)),
        tests=dict(bat_lifts_out=free, small_knob_cannot_slide_out=stop, bolts_reach_slot=front_bolts(p, zs) and front_bolts(q, [z + DROP for z in z2])))
    # rows
    for bay, n in ((32, 7), (37, 8)):
        ay = -42.; W = (bay - 1.12) * I; h = W / 2; P = 4 * I; xs = [(i - (n - 1) / 2) * P for i in range(n)]
        s = Size(slug, str(bay), posts=[*bay_posts(bay, -760, 80)])
        def shelf(y0, lip):
            """Plate with a back flange and two end tabs, all folded down. z = top face at A125."""
            T = A125; o, i = 2 * T, T
            a = B(-h, h, -46, 17, 0, T).union(B(-h + 10, h - 10, 0, 25, 0, T)).union(B(-h + 10, h - 10, 25 - T, 25, -lip, T))
            a = a.edges('|X and >Y and >Z').fillet(o)
            for x in (-1, 1):
                e_ = slab([(17, T), (17, -82), (13, -86), (-6, -86), (-46, -24), (-46, T)], 'YZ', *sorted((x * h, x * (h - T))))
                a = a.union(e_)
            a = a.edges('|Y and >Z').edges('>X or <X').fillet(o)
            for x in (-1, 1): a = a.cut(cyl('x', (.25 * I, -21), H, *sorted((x * (h - 9), x * (h + 1))))).cut(cyl('x', (.25 * I, -72), H, *sorted((x * (h - 9), x * (h + 1)))))
            return a.union(B(-h + 7, h - 7, y0, -30, 0, T).edges('|Z and <Y').fillet(8))
        up = shelf(ay - 36, 26)
        for x in xs: up = collar_holes(up.cut(cyl('z', (x, ay), 18, -1, 9)).cut(B(x - 18, x + 18, -120, ay, -1, 9)), x, ay)
        lo = shelf(ay - 30, 26)
        for x in xs: lo = lo.cut(cyl('z', (x, ay), NOTCH, -1, 9)).cut(B(x - NOTCH, x + NOTCH, -120, ay, -1, 9))
        lo = shift(lo, 0, 0, DROP)
        fl = 25 + 26 - ay + 36
        s.add('knob-shelf', up, 'al5052-0.125', DARK, blank=(W + 170, fl), bends=3, file=f'{slug}-knob-shelf-{bay}-in')
        c = shift(collar(ay), 0, 0, A125); at = [[round(x / I, 4), 0, 0] for x in xs]
        s.add('knob-cup-row', c, 'print-petg', WARM, fill=.6, at=at)
        s.add('barrel-comb', lo, 'al5052-0.125', DARK, blank=(W + 170, fl - 6), bends=3, file=f'{slug}-barrel-comb-{bay}-in')
        s.add('bat-stand-in-row', bat(ay), 'bought', '#d9b27c', at=[a for i, a in enumerate(at) if i != n - 2])
        near = B(-55, 55, -200, 60, -800, 100); i0 = n // 2; dx = -xs[i0]
        free, stop = bat_tests(ay, [shift(up, dx).intersect(near), c, shift(lo, dx).intersect(near)], c, up)
        load = 3 * n; b1, t1 = (25 - (ay + 18)) / I, .125; b2, h2 = .125, 26 / I        # strip behind the openings and the back flange
        A = b1 * t1 + b2 * h2; zc = (b1 * t1 * t1 / 2 - b2 * h2 * h2 / 2) / A
        J = b1 * t1 ** 3 / 12 + b1 * t1 * (t1 / 2 - zc) ** 2 + b2 * h2 ** 3 / 12 + b2 * h2 * (h2 / 2 + zc) ** 2
        hw(s, (B38, 8), ('screw-m4x10-button', 3 * n, 'M4 x 10 mm button head screw, stainless'), (TRIM[0], math.ceil(n * 2 / 3), TRIM[1]))
        arm = (.25 * I - ay) / I
        sizes[str(bay)] = s.finish(face=-.25, numbers=dict(bats=n, bat_spacing_in=4, gap_between_2_75_in_barrels_in=1.25, **bat_nums(), load_case_lb=load,
            middle_sag_in=round(5 * load * (W / I) ** 3 / (384 * E_AL * J), 4), arm_from_bolts_in=round(arm, 2), top_bolt_share_lb=round(load / 2 * arm / 2, 1), wall_gap_behind_barrel_in=round((1.45 * I - ay - 1.375 * I) / I, 2)),
            tests=dict(bats_lift_out=free, small_knob_cannot_slide_out=stop, narrower_than_bay=W / I <= bay - 1.1, wall_clear=1.45 * I - 25 > 3,
                       bolts_reach_slot=side_bolts_ok(up, bay, [-21, -72]) and side_bolts_ok(lo, bay, [DROP - 21, DROP - 72])))
    catalog(slug, 'Bat rack', 'gear', 'Bats hang by the knob in a dished cup, with a notch lower down that keeps the barrel from swinging.', 'On deck, off the floor.',
            '5052 aluminum, 1/8 in, with printed knob cups', 'laser cut, bent, powder coated; cups printed', sizes,
            NOTE + 'One post, or a full row across a bay: 7 bats at 32 in, 8 at 37 in. The one-bat plates use the front slot. The rows bolt to the side slots, two bolts an end on each piece. '
            'To take a bat, lift it about 3/4 in and pull it toward you. A bat that is only bumped stays in the dish. '
            'Sizes used: 2 5/8 in barrels, 2 3/4 in for youth big barrels (the usual league limits). A published template for turning a 33 in ash bat gives a 2 in knob, a 1 in handle and a 2 1/2 in barrel (Penn State Industries). '
            'One owner measured a 33 in wood model at 1.95 in across the knob. A grip maker lists 1 1/2 to 1 3/4 in knobs on metal and composite bats. Handles with tape, up to 1 1/4 in, are our estimate. '
            'Knobs under 1 1/2 in, or over 2 1/4 in, and slanted or axe-shaped ones do not fit this cup. A very wide flare under the knob makes the bat sit up to about 3/8 in higher. It is still held, by less. '
            'The lower piece is drawn 24 in below the upper one, for bats from about 28 to 34 in. Slide it to suit. Push rubber trim onto the notch edges. '
            f'Load cases: 20 lb pulled down on the one-bat plate, 3 lb a bat on the rows. A bat weighs about 2 lb. Fit the bolts before the bats. Cups print flat side down, 60% fill. Bats in the picture are stand-ins.',
            warning='Not for pulling, climbing or hanging on: a tugged bat lifts out. A bat that is dropped can hurt a foot or a child. Hang it where small children cannot reach.', fit='bolt-on', also_fits=['one-post'])


# ---------- golf hook ----------
def golf_hook():
    slug = 'golf-hook'; sizes = {}
    s = Size(slug, 'bag', posts=[one_post(-960, 200)])
    T, w2, D, tip = S188, 25.4, 54., 46.
    hk, fl, _ = fold([(0, 146), (0, 0), (-D, 0), (-D, tip)][::-1], T, 'YZ', -w2, w2)
    hk = hk.intersect(B(-w2, w2, -10, 1, 0, 146).edges('|Y and >Z').fillet(14).union(B(-w2, w2, -D - 1, -10, -1, 30)).union(B(-w2, w2, -D - 1, -40, 0, tip).edges('|Y and >Z').fillet(12)))
    zs = [66, 124]; hk = drill(hk, zs); hk = hk.cut(cyl('z', (0, -27), 2.25, -1, 9))
    s.add('hook', hk, 'steel-0.188', DARK, blank=(2 * w2, fl), bends=2)
    # saddle: one outline pushed along y, so it prints standing on its end
    o = cq.Workplane('XZ').moveTo(-30, 0).lineTo(-30, T + 3).threePointArc((0, T + 9), (30, T + 3)).lineTo(30, 0).lineTo(w2 + .3, 0).lineTo(w2 + .3, T + .1).lineTo(-w2 - .3, T + .1).lineTo(-w2 - .3, 0).close()
    y0, y1 = -D + T + .3, -T - .3
    sd = o.extrude(-(y1 - y0)).translate((0, y0, 0))
    for y, k in ((y0, 1), (y1, -1)):                                 # clear the inside of both bends
        sd = sd.cut(slab([(y - k, T - .1), (y + k * 5.3, T - .1), (y - k, T + 6)], 'YZ', -w2 - .3, w2 + .3))
    sd = sd.cut(cyl('z', (0, -27), 1.7, 0, T + 6.6))
    s.add('saddle', sd, 'print-petg', WARM, fill=1, lay='x')
    # rest
    Zr = -18 * I; a = math.radians(25); ya, hw_ = -51.2, 100.
    def vee(y, t_, z0, z1, x=hw_):
        """A V wall: front face at y in the middle, wings run forward at 25 degrees, thickness t_ toward the post."""
        k = math.tan(a); d = t_ / math.cos(a)
        return slab([(-x, y - k * x), (0, y), (x, y - k * x), (x, y - k * x + d), (0, y + d), (-x, y - k * x + d)], 'XY', z0, z1)
    r, f2, _ = fold([(-110, 0), (0, 0), (0, -92)][::-1], S12, 'YZ', -110, 110)
    k = math.tan(a); front = ya + 2.
    out = slab([(-50, 1), (50, 1), (50, -22), (hw_, front - k * hw_ + 27), (hw_, front - k * hw_), (0, front), (-hw_, front - k * hw_), (-hw_, front - k * hw_ + 27), (-50, -22)], 'XY', -9, 9)
    r = r.intersect(out.union(tab(r, -50, 50, -4, -92, 18)))
    rz = [-24, -76]; r = drill(r, rz)
    pad = vee(ya, 15, S12, S12 + 38).edges('|Z').edges('<X or >X').fillet(3)
    sc = [(x, ya - k * abs(x) + 8.6) for x in (-82, -30, 30, 82)]
    for c in sc: r = r.cut(cyl('z', c, 2.25, -9, 9)); pad = pad.cut(cyl('z', c, 1.7, 0, S12 + 9))
    foam = vee(ya - 3.6, 3.2, S12 + 3, S12 + 35, 97)
    r = shift(r, 0, 0, Zr)
    s.add('rest', r, 'steel-0.12', DARK, blank=(200, f2), bends=1)
    s.add('rest-pad', shift(pad, 0, 0, Zr), 'print-petg', WARM, fill=.4)
    s.add('foam-strip', shift(foam, 0, 0, Zr), 'bought', '#1f2326')
    # the bag, touching the foam, handle on the hook
    fa = ya - 3.6; Rb = 5.3 * I; bc = fa - Rb / math.cos(a) - .4; top = T + 9
    bag = cyl('z', (0, bc), Rb, -34.5 * I, 0).union(cyl('z', (0, bc), Rb, 0, 44)).edges('<Z').fillet(18)
    for x, y, hh in ((-60, 30, 250), (-20, 60, 300), (35, 45, 270), (60, -10, 240), (-45, -40, 230), (10, -60, 260)):
        bag = bag.union(cyl('z', (x, bc + y), 6, 30, hh)).union(B(x - 11, x + 11, bc + y - 35, bc + y + 35, hh - 25, hh + 25).edges('|X').fillet(18))
    bag = bag.union(cyl('x', (-27, top + 9.3), 9, -52, 52))
    for x in (-1, 1): bag = bag.union(B(*sorted((x * 38, x * 52)), bc + Rb - 25, -27, top + 2, top + 17))
    half = bag.intersect(B(0, 400, -600, 0, -1000, 500).union(B(-53, 1, bc + Rb - 26, 0, top - 1, top + 30))).cut(B(-60, 0, bc + Rb - 26, -36.5, top - 1, top + 30))
    s.add('bag-stand-in', half, 'bought', '#5f7a68')
    fixed = uni([hk, sd, r, shift(pad, 0, 0, Zr), s.posts[0]]); L = tip - T - 9 + 2.
    path = [(0, 0), (0, 12), (0, 24), (0, L)] + [(-y, L) for y in (10, 25, 40, 70, 120)]
    off = max(vol(shift(bag, 0, y, z).intersect(fixed)) for y, z in path)
    held = vol(shift(bag, 0, -28, 4).intersect(hk)) > 10
    W, seat = 50., 27 / I
    far = lambda R: (-(fa) + R * I / math.cos(a)) / I
    cg = far(5.5); push = W * (cg - seat) / 18
    hw(s, (B12, 2), (B38, 2), ('screw-m4x10-button', 5, 'M4 x 10 mm button head screw, stainless'), ('foam-neoprene-1/8x1-1/4x9', 1, 'Neoprene foam strip with a sticky back, 1/8 in thick, 1 1/4 in wide, 9 in long'))
    sizes['bag'] = s.finish(front=15.4, numbers=dict(load_case_lb=W, handle_room_front_to_back_in=round((D - 2 * T) / I, 2), hook_width_in=2, saddle_width_in=round(60 / I, 2), tip_above_saddle_in=round((tip - top) / I, 2), lift_to_release_in=round(L / I, 2),
        hook_bend_at_load=bending(W, seat, 2, .188, 'steel'), hook_bend_if_dropped_on_twice_load=bending(2 * W, seat, 2, .188, 'steel'), hook_bend_handle_out_at_tip=bending(W, (D - T) / I, 2, .188, 'steel'),
        top_bolt_pull_lb=bolt_pull(W, seat, 58 / I), rest_below_hook_in=18, rest_push_lb=round(push, 1), rest_bend_30_lb_leaned_on_it=bending(30, 3, 100 / I, .12, 'steel'),
        published_10_series_corner_bracket_lb=325, published_10_series_flat_plate_lb=175, load_share_of_flat_plate_figure=round(W / 175, 2),
        bag_11_in_centre_from_post_in=round(cg, 2), bag_11_in_centre_from_wall_in=round(cg + WALL, 2), bag_11_in_front_from_wall_in=round(cg + WALL + 5.5, 2), stand_bag_8_in_centre_from_wall_in=round(far(4) + WALL, 2)),
        tests=dict(bag_lifts_off=off < 1e-2, handle_held_by_tip=held, centre_inside_feet=cg + WALL < 13.95, bolts_reach_slot=front_bolts(hk.cut(B(-30, 30, -60, -40, -1, 60)), zs) and front_bolts(r, [z + Zr for z in rz]),
                   lower_hook_bolt_clears_tip=zs[0] - 7 > tip))
    # loose clubs
    s = Size(slug, 'loose-clubs', posts=[one_post(-700, 120)])
    p, fl, _ = fold([(-122, 0), (0, 0), (0, -92)][::-1], A125, 'YZ', -150, 150)
    p = p.intersect(tab(p, -50, 50, -4, -92, 18).union(slab([(-50, 1), (50, 1), (50, -20), (138, -42), (138, -122), (-138, -122), (-138, -42), (-50, -20)], 'XY', -9, 9)))
    sw = 19.; xs = [-112.5, -45.5, 21.5, 88.5]
    for x in xs:
        p = p.cut(B(x - sw / 2, x + sw / 2, -130, -76, -9, 9)).cut(cyl('z', (x, -76), sw / 2, -9, 9))
        p = p.cut(B(x, x + 24, -76 - sw / 2, -76 + sw / 2, -9, 9)).cut(cyl('z', (x + 24, -76), sw / 2, -9, 9))
    p = p.edges('|Z and <Y').fillet(5); p = drill(p, rz)
    s.add('club-rack', p, 'al5052-0.125', DARK, blank=(276, fl), bends=1)
    cl = cyl('z', (0, 0), 5, -860, 30).union(cyl('z', (0, 0), 11, -860, -600))
    head = slab([(12, 0), (-10, 0), (-70, 6), (-78, 40), (-66, 56), (6, 24)], 'YZ', -8, 8).edges('|X').fillet(3)
    cl = shift(cl.union(shift(head, 0, 0, A125 + .4)), xs[0] + 24, -76, 0)
    s.add('club-stand-in', cl, 'bought', '#9aa3ab', at=[[round((x - xs[0]) / I, 4), 0, 0] for x in xs[1:]] + [[0, 0, 0]])
    path = [(-10, 0, 0), (-24, 0, 0), (-24, -20, 0), (-24, -60, 0)]
    f = p.union(s.posts[0]); ok = max(vol(shift(cl, *d).intersect(f)) for d in path) < 1e-2; stop = vol(shift(cl, 0, -14, 0).intersect(p)) > 1
    hw(s, (B38, 2), (TRIM[0], 2, TRIM[1]))
    sizes['loose-clubs'] = s.finish(numbers=dict(clubs=4, club_spacing_in=round(67 / I, 2), slot_in=round(sw / I, 2), slot_with_trim_in=round((sw - 4) / I, 2), side_step_in=round(24 / I, 2), load_case_lb=20,
        bend_at_load=bending(20, 3, 100 / I, .125), top_bolt_pull_lb=bolt_pull(20, 3, 52 / I)), tests=dict(club_slides_out=ok, club_stopped_by_side_step=stop, bolts_reach_slot=front_bolts(p, rz)))
    catalog(slug, 'Golf bag hook', 'gear', 'A steel hook takes the bag by its top handle, and a padded V lower down keeps it from swinging or twisting.', 'Nineteenth hole, zero floor space.',
            'Mild steel, 3/16 in hook and 0.12 in rest, with printed pads', 'laser cut, 2 bends and 1 bend, powder coated; pads printed', sizes,
            NOTE + 'Both pieces bolt to the front slot of one post, two bolts each. Slide them to suit the bag. Drawn with the rest 18 in below the hook. Mount the hook at least 40 in off the floor so a 36 in bag hangs clear, and leave about 20 in above it for the clubs. '
            'To take the bag, lift it about 1 1/3 in and pull it toward you. That is a full bag, so use two hands. Turn the pockets to the front so the V meets the plain back of the bag. '
            'Load case: 50 lb, the most a bag maker (Vessel) gives for a loaded tour bag. It gives about 30 lb for a loaded cart bag, 8 to 12 in deep and 36 to 38 in tall. '
            'We found no slip test for the plain T-nut joint used here. The nearest is a T-slot catalog (TSLOTS) with direct loads on 10 series bar: 175 lb for a flat joining plate and 325 lb for a corner bracket. Those are other parts and other bolts, so read them only as a rough size. Tighten the bolts well and check them for creep. '
            'Handle sizes are our estimate: the hook takes a handle up to 1 3/4 in thick, with an opening at least 2 1/2 in wide and 1/2 in deep behind the grip. Measure yours. A soft strap ring fits if it passes over the 2 in tip. '
            'The weight of an 11 in bag sits 9.9 in from the wall, inside the front feet at 13.95 in, but the front of the bag reaches past them. '
            'Size "loose-clubs" is a separate plate: four clubs hang by their heads. Slide a shaft in and step it to the side. Irons and putters fit side by side, a driver head takes two places. Put it 48 in or more off the floor. Shaft room of 0.59 in inside the trim is our estimate. Plastic share: saddle solid, rest pad 40%. The bag, clubs and foam strip in the picture are stand-ins, and the bag is drawn cut in half to show the hook and the rest.',
            warning='Heavy. The front of a wide bag reaches 15.4 in from the wall, past the front feet at 13.95 in. Do not hang anything on the front of the bag, pull down on it, or let anyone climb on it. Keep the wall held to the studs before you hang it. A dropped bag or club can hurt.')


# ---------- ball ladder ----------
def ball_ladder():
    slug = 'ball-ladder'; sizes = {}
    Rp, ay, cz_, h = 37.9, -46.5, 32., 15.                           # pocket radius, ball axis, ball centre, rim height
    cup = cyl('z', (0, ay), 36, 0, h).faces('<Z').edges().chamfer(5)
    cup = cup.union(B(-20, 20, ay + 10, -3, 0, h)).cut(ball((0, ay, cz_ + .0), Rp)).cut(cyl('z', (0, ay), 17, -1, 30))
    home = slab([(-30, 0), (30, 0), (30, 62), (0, 90), (-30, 62)], 'XZ', -7, 0).edges('|Y and (not <Z)').fillet(2)
    cup = cup.union(home.cut(ball((0, ay, cz_), Rp + .6)))
    rim_r = math.sqrt(Rp ** 2 - (cz_ - h) ** 2)
    zs = [h + 9, h + 9 + 51.5]
    for z in zs: cup = cup.cut(cyl('y', (0, z), H, -20, 1)).cut(cyl('y', (0, z), 8.4, -40, -3))
    b = ball((0, ay, cz_ - Rp + 1.45 * I + .02), 1.45 * I)
    for n in (3, 6):
        P = 4.4 * I; at = [[0, 0, round(i * P / I, 3)] for i in range(n)]
        s = Size(slug, {3: 'three', 6: 'six'}[n] + '-balls', posts=[one_post(-60, P * n + 40)])
        s.add('cup', cup, 'print-petg', '#27496b', fill=.6, at=at); s.add('ball-stand-in', b, 'bought', BALLC, at=at)
        hw(s, (B12, 2 * n), ('washer-1/4', 2 * n, '1/4 in flat washer, 5/8 in across'))
        up = h - (cz_ - Rp) + 2; other = cup.union(shift(cup, 0, 0, P)).union(s.posts[0]); big = ball((0, ay, cz_), 1.47 * I)
        path = [(0, u) for u in (2, 8, up)] + [(-y, up) for y in (10, 25, 45, 80)]
        hit = max(vol(shift(big, 0, y, z).intersect(other)) for y, z in path)
        # push needed to roll over the rim, as a share of the ball's weight
        push = {d: math.tan(math.asin(rim_r / (d / 2 * I))) for d in (2.86, 2.94)}
        sizes[{3: 'three', 6: 'six'}[n] + '-balls'] = s.finish(numbers=dict(balls=n, spacing_in=4.4, pocket_across_in=round(2 * Rp / I, 2), ball_in=[2.86, 2.94], opening_at_rim_in=round(2 * rim_r / I, 2), rim_above_ball_bottom_in=round((h - cz_ + Rp) / I, 2),
            side_push_to_roll_out_times_ball_weight=round(min(push.values()), 2), room_above_ball_in=round((P - cz_ - 1.47 * I) / I, 2), bolt_into_slot_in=round(.5 - (3 / I + .063), 2), ball_weight_oz=5.25),
            tests=dict(ball_lifts_out=hit < 1e-2, room_over_rim=(P - cz_ - 1.47 * I) > h - cz_ + Rp, bolts_reach_slot=front_bolts(cup, zs)))
    catalog(slug, 'Ball ladder', 'gear', 'Signed and game baseballs climb one post, each in its own cup on a home plate.', 'Every one has a story.',
            'Printed PETG', 'printed upright, no supports', sizes,
            NOTE + 'Each cup is its own piece with two bolts to the front slot, so slide it where you like, add more, or mix them with other parts on the post. One file, printed as many times as you have balls. '
            'Sized for a regulation baseball, 9 to 9 1/4 in around, which is 2.86 to 2.94 in across, about 5 1/4 oz. Softballs are too big. Turn the ball so the signature faces out. '
            'The ball sits in a round dish with the rim more than half an inch above its lowest point. Take the ball out to reach the bolts, and snug them only: this is plastic under a washer. 60% fill, four walls. '
            'Sun fades ink, so keep signed balls out of direct light. The ball in the picture is a stand-in.',
            warning='A hard knock can still throw a ball out. Small children should not reach for these: a baseball is hard and hurts when it falls.')


if __name__ == '__main__':
    main({'bat-rack': bat_rack, 'golf-hook': golf_hook, 'ball-ladder': ball_ladder})
