# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Bar mounts: bottle bunk, dram rail and candle holder. Millimetres inside, inches where a name says so.
Usage: python -I build_new_bar.py [--shots <folder>] [slug ...]"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *
from kit import I

YB = -.8                    # back edge of both decks, in. Leaves room for bolts and a hex key behind it
GAP = 'Put a 1/16 in washer on each bolt between the part and the post, to fill the 0.06 in gap. '


def ib(*a): return B(*[v * I for v in a])
def ifold(p, th, pl, a, b):
    w, L, n = fold([(x * I, y * I) for x, y in p], th * I, pl, a * I, b * I); return w, L / I


def ends(poly, W, th, zs):
    """The two end panels: flat plates in the y, z plane, with their bolt holes at y = +0.25."""
    p = slab([(y * I, z * I) for y, z in poly], 'YZ', (W / 2 - th) * I, W / 2 * I).edges('|X and >Y').fillet(.3 * I)
    for z in zs: p = p.cut(cyl('x', (.25 * I, z * I), 3.56, 0, W * I))
    return p.union(p.mirror('YZ'))


def tray(W, th, yf, h, top, zs, lip=.9):
    """Lower deck: floor, a lip up at front and back, ends up. Floor underside at z = 0."""
    H = max(h, 1.)
    w, L1 = ifold([(-W / 2, lip), (-W / 2, 0), (W / 2, 0), (W / 2, lip)], th, 'XZ', yf + .3, YB - .3)
    x = W / 2 - .42
    a, La = ifold([(yf, lip), (yf, 0), (yf + .8, 0)], th, 'YZ', -x, x)
    b, Lb = ifold([(YB - .8, 0), (YB, 0), (YB, lip)], th, 'YZ', -x, x)
    e = ends([(yf + .3, .35), (yf + .3, lip), (YB - .3, H), (YB + .08, H), (YB + .08, top), (.65, top), (.65, .05), (YB + .08, .05), (YB + .08, .35)], W, th, zs)
    return w.union(a).union(b).union(e), (L1 + 2 * (top - lip), -yf + YB + 2 * lip + (.65 - YB))


def gate(W, th, yf, h, top, zs, hem=.7):
    """Upper deck: plate with hems and ends turned down, nested inside the tray's ends. Top face at z = h."""
    w, L1 = ifold([(W / 2, .4), (W / 2, h), (-W / 2, h), (-W / 2, .4)], th, 'XZ', yf + .3, YB - .3)
    x = W / 2 - .42
    a, _ = ifold([(yf + .8, h), (yf, h), (yf, h - hem)], th, 'YZ', -x, x)
    b, _ = ifold([(YB, h - hem), (YB, h), (YB - .8, h)], th, 'YZ', -x, x)
    e = ends([(yf + .3, .4), (yf + .3, h - .35), (YB + .08, h - .35), (YB + .08, top), (.65, top), (.65, .05), (YB + .08, .05), (YB + .08, .4)], W, th, zs)
    return w.union(a).union(b).union(e), (L1, -yf + YB + 2 * hem + (.65 - YB))


def channel(P, L, d, th, lip):
    """The tray alone as a beam with an even load P: stress and sag. Leaves out the upper deck, which helps."""
    A1, A2 = d * th, 2 * lip * th; yb = (A1 * th / 2 + A2 * lip / 2) / (A1 + A2)
    J = d * th ** 3 / 12 + A1 * (yb - th / 2) ** 2 + 2 * th * lip ** 3 / 12 + A2 * (lip / 2 - yb) ** 2
    s = P * L / 8 * (lip - yb) / J
    return dict(stress_psi=round(s), share_of_yield=round(s / YIELD['al5052'], 3), sag_in=round(5 * P * L ** 3 / (384 * E_AL * J), 4))


def key_room(w, W, th, zs):
    """A hex key on each bolt: short arm across, long arm straight up (top bolt) or straight down (bottom bolt)."""
    v = 0
    for s in (-1, 1):
        for z, d in ((zs[0], -1), (zs[-1], 1)):
            x0 = s * (W / 2 - 2 * th - .15); x1 = x0 - s * .8
            v += vol(w.intersect(cyl('x', (.25 * I, z * I), 3, *sorted((x0 * I, x1 * I)))))
            v += vol(w.intersect(cyl('z', (x1 * I, .25 * I), 3, *sorted((z * I, (z + d * 3) * I)))))
    return v < 1e-3


def lifts(items, decks, steps):
    return round(max(vol(shift(q, 0, 0, h * I).intersect(decks)) for q in items for h in steps) / I ** 3, 5)


# ---------- 1 bottle bunk ----------
def bottle(w, d, body, total, rn, rc):
    b = ib(-w / 2, w / 2, -d / 2, d / 2, 0, body).edges('|Z').fillet(rc * I).faces('>Z').edges().fillet(min(rc, .75) * I)
    n = cyl('z', (0, 0), rn * I, (body - .1) * I, (total - 1.) * I)
    b = b.union(shift(rev([(rn * 2.1 * I, 0), (rn * 1.4 * I, .35 * I), (rn * I, .75 * I)]), 0, 0, (body - .02) * I))
    return b.union(n).union(cyl('z', (0, 0), (rn + .1) * I, (total - 1.2) * I, total * I)).clean()


def bottle_bunk():
    slug, th = 'bottle-bunk', .125; sizes = {}
    #        opening x, y   web   h    bottle w, d, body, total, neck r, corner r   lb
    spec = {'small': (4.1, 4.1, .5, 3.1, (3.4, 3.2, 6.1, 9.2, .6, .6), 3.0, 4.0, 9.3),
            'large': (6.0, 5.3, .5, 3.7, (4.8, 4.5, 7.6, 12.9, .72, .8), 6.15, (5.92, 5.17), 13.73)}
    for bay in (32, 37):
        for k, (ox, oy, web, h, bt, lb, ship, tall) in spec.items():
            W = bay - 1.12; n = int((W - 1.3) / (ox + web)); pitch = ox + .6
            yf = YB - oy - .7; yc = (YB + yf) / 2; zs = (.5, h - .5); top = h + .02
            xs = [(i - (n - 1) / 2) * pitch for i in range(n)]
            s = Size(slug, f'{bay}-{k}', bay_posts(bay, -100, 260))
            tr, bl = tray(W, th, yf, h, top, zs)
            for m in [xs[0] - pitch / 2 + th / 2] + [x + pitch / 2 + th / 2 for x in xs]:    # low dividers, cut from the floor on three sides and bent up
                tr = tr.cut(ib(m - .25, m + .72, yc - .85, yc + .85, -1, .3))
                tr = tr.union(ifold([(m - .4, 0), (m, 0), (m, .9)], th, 'XZ', yc - .75, yc + .75)[0].edges('|X and >Z').fillet(.25 * I))
            g, bg = gate(W - 2 * th, th, yf, h, top, zs)
            for x in xs: g = g.cut(ib(x - ox / 2, x + ox / 2, yc - oy / 2, yc + oy / 2, h - .3, h + .3).edges('|Z').fillet(.35 * I))
            s.add('tray', tr, 'al5052-0.125', '#2e3338', blank=(bl[0] * I, bl[1] * I), bends=4 + n + 1, file=f'{slug}-tray-{bay}-{k}')
            s.add('gate', g, 'al5052-0.125', '#b8793f', blank=(bg[0] * I, bg[1] * I), bends=4, file=f'{slug}-gate-{bay}-{k}')
            q = shift(bottle(*bt), xs[0] * I, yc * I, (th + .002) * I)
            s.add('bottle-stand-in', q, 'bought', '#cbb996', at=[[round(x - xs[0], 4), 0, 0] for x in xs], file=f'{slug}-bottle-stand-in-{k}-{bay}')
            hw(s, ('bolt-1/4-20x5/8+nut', 4), ('washer-1/4-1/16-thick', 4), ('mat-non-slip', 1, 'Thin non-slip rubber drawer liner, cut to fit the floor'))
            decks = tr.union(g); P = n * lb; arm = .25 - yc
            both = lifts([q], decks, (0, 1, 2, h, h + 2))
            # largest body that still goes down each opening: the shipping box size of the bottle
            sw, sd = ship if isinstance(ship, tuple) else (ship, ship)
            big = ib(xs[0] - sw / 2, xs[0] + sw / 2, yc - sd / 2, yc + sd / 2, th + .002, 6).edges('|Z').fillet(.35 * I)
            room = lifts([big], g, (0, 1, 3)); base = sw < pitch - th and sd < -yf + YB - 2 * th
            deg = lambda q: math.degrees(math.atan(q))
            # worst case: the base has slid one way and the body leans the other
            lean = [deg(((room - v) / 2 + (o - v) / 2) / (h - th)) for room, o, v in ((pitch - th, ox, bt[0]), (YB - yf - 2 * th, oy, bt[1]))]
            tip = [deg(v / 2 / (tall * .42)) for v in bt[:2]]
            sizes[f'{bay}-{k}'] = s.finish(face=-.25, numbers=dict(bottles=n, opening_in=[ox, oy], drawn_bottle_in=[bt[0], bt[1], bt[3]],
                largest_bottle_checked_in=[sw, sd, tall], full_bottle_lb=lb, load_lb=round(P, 1), tray_as_a_beam=channel(P, W, -yf + YB, th, .9),
                load_each_end_lb=round(P / 2, 1), bolts_apart_in=round(zs[1] - zs[0], 2), extra_shear_on_each_bolt_lb=bolt_pull(P / 2, arm, zs[1] - zs[0]),
                load_center_from_wall_in=round(WALL - .25 - yc, 2), bottle_held_up_to_in=h, front_lip_in=.9, worst_lean_sideways_then_forward_deg=[round(v, 1) for v in lean], would_tip_past_deg=[round(v, 1) for v in tip],
                headroom_to_lift_out_in=round(h + tall, 1), lift_overlap_in3=both, bolts_into_slot_in=round(.625 - 2 * th - .0625, 3)),
                tests=dict(largest_bottle_goes_in=room < 1e-4 and base, lifts_straight_out=both < 1e-4, bolts_reach_slot=side_bolts_ok(tr, bay, [z * I for z in zs]) and vol(g.intersect(cyl('x', (.25 * I, zs[0] * I), 3.18, 0, 1000))) < 1e-3,
                           two_bolts_2_in_apart=zs[1] - zs[0] >= 2, hex_key_reaches=key_room(decks, W, th, zs), stops_before_tipping=all(a < b for a, b in zip(lean, tip))))
    catalog(slug, 'Bottle bunk', 'kitchen', "A bay-wide shelf that stands Maker's Mark bottles upright, each in its own opening.", 'Everyone gets a bunk. Nobody falls out.',
        '5052 aluminum, 1/8 in', 'laser cut, bent, powder coated', sizes,
        NOTE + "Two sizes for two bottles, in 32 and 37 in bays. Small takes the 750 ml bottle: 6 across a 32 in bay, 7 across 37. Large takes the 1.75 l bottle: 4 or 5. "
        "Bottle sizes: we found no maker's drawing. Target's shipping sizes are 4 x 4 x 9.3 in and 3 lb for the 750 ml, and 5.92 x 5.17 x 13.73 in and 6.15 lb for the 1.75 l. A bottle can't be bigger than its box, so the openings clear those. "
        'The bottles in the drawing (3.4 x 3.2 x 9.2 in and 4.8 x 4.5 x 12.9 in) are our estimate, so expect a loose fit. Measure yours before you order. Line the openings with felt tape for a closer fit. '
        'Lower the bottle through the opening until it stands on the floor. The upper deck goes round the glass body, the lips and dividers keep the base in place, and nothing touches the neck or the wax. Lift it straight up to take it out: '
        'leave about 12.5 in clear above the shelf floor for small bottles and 17.5 in for large. The laser shop bends the dividers up from the floor; ask if they can do inside tabs. '
        'The upper deck sits inside the ends of the tray, and the same two bolts an end go through both. Fit them from behind the shelf, before the bottles go in. ' + GAP + 'Cut non-slip liner for the floor. '
        'The sums count the tray alone. They leave out bumps, and they are not a rating.',
        'Full glass bottles are heavy and break. Check that all four bolts are tight before you load it. Do not put it over a bed, a seat or a doorway, and keep it out of reach of children.', fit='bolt-on')


# ---------- 2 dram rail ----------
def dram_rail():
    slug, th = 'dram-rail', .09; sizes = {}; h, top = 1.55, 3.0; zs = (.45, 2.6)
    nose = rev([(1.0 * I, 0), (1.0 * I, .15 * I), (.55 * I, .55 * I), (.95 * I, .95 * I), (1.25 * I, 1.65 * I), (1.15 * I, 2.4 * I), (.9 * I, 3.5 * I), (.88 * I, 4.5 * I)])
    rock = rev([(1.375 * I, 0), (1.8125 * I, 3.875 * I)])
    nose = nose.cut(rev([(.8 * I, .85 * I), (1.17 * I, 1.65 * I), (1.07 * I, 2.4 * I), (.82 * I, 3.5 * I), (.8 * I, 4.6 * I)]))
    rock = rock.cut(rev([(1.32 * I, .6 * I), (1.73 * I, 3.9 * I)]))
    RN, RR = 1.375, 1.95
    for bay, nr, nn in ((32, 4, 4), (37, 5, 4)):
        W = bay - 1.12; yf = YB - 2 * RR - .8; yc = (YB + yf) / 2
        free = W - 1.0 - nr * 2 * RR - nn * 2 * RN; w = free / (nr + nn)
        xs = []; x = -W / 2 + .5 + w / 2
        for r in [RR] * nr + [RN] * nn: xs.append((x + r, r)); x += 2 * r + w
        s = Size(slug, str(bay), bay_posts(bay, -100, 260))
        tr, bl = tray(W, th, yf, h, top, zs, lip=.75); g, bg = gate(W - 2 * th, th, yf, h, top, zs, hem=.5)
        for x, r in xs: g = g.cut(cyl('z', (x * I, yc * I), r * I, 0, 100))
        s.add('tray', tr, 'al5052-0.09', '#2e3338', blank=(bl[0] * I, bl[1] * I), bends=4, file=f'{slug}-tray-{bay}-in')
        s.add('gate', g, 'al5052-0.09', '#b8793f', blank=(bg[0] * I, bg[1] * I), bends=4, file=f'{slug}-gate-{bay}-in')
        z = (th + 1 / 16 + .002) * I; q = []
        for nm, w0, sel in (('rocks-glass-stand-in', rock, xs[:nr]), ('nosing-glass-stand-in', nose, xs[nr:])):
            q.append(shift(w0, sel[0][0] * I, yc * I, z))
            s.add(nm, q[-1], 'bought', '#c9dbe0', at=[[round(x - sel[0][0], 4), 0, 0] for x, r in sel], file=f'{slug}-{nm}-{bay}')
        hw(s, ('bolt-1/4-20x1/2+nut', 4), ('washer-1/4-1/16-thick', 4), ('cork-sheet', 1, 'Self-stick cork sheet, 1/16 in thick, cut to fit the floor'))
        # a straight-sided 3.625 in glass is the widest that is claimed to go in
        fat = cyl('z', (xs[0][0] * I, yc * I), 1.8125 * I, z, 100)
        decks = tr.union(g); P = nr * 1.6 + nn * .8; up = lifts(q + [fat], decks, (0, .5, 1, 2)); arm = .25 - yc
        clear = min(b[0] - a[0] - 2 * min(1.8125, r) for a, b in zip(xs, xs[1:]) for r in [max(1.25 if a[1] == RN else 1.8125, 1.25 if b[1] == RN else 1.8125)] if a[1] == b[1])
        sizes[str(bay)] = s.finish(face=-.25, numbers=dict(rocks_glasses=nr, nosing_glasses=nn, rocks_opening_in=2 * RR, nosing_opening_in=2 * RN, metal_between_openings_in=round(w, 2),
            space_between_glasses_in=round(clear, 2), glass_held_up_to_in=round(h - th - 1 / 16, 2), rocks_glass_above_deck_in=round(3.875 + th + .0625 - h, 2), nosing_glass_above_deck_in=round(4.5 + th + .0625 - h, 2),
            load_lb=round(P, 1), tray_as_a_beam=channel(P, W, -yf + YB, th, .75), bolts_apart_in=round(zs[1] - zs[0], 2), extra_shear_on_each_bolt_lb=bolt_pull(P / 2, arm, zs[1] - zs[0]),
            load_center_from_wall_in=round(WALL - .25 - yc, 2), headroom_to_lift_out_in=round(h + 4.5, 1), lift_overlap_in3=up, bolts_into_slot_in=round(.5 - 2 * th - .0625, 3)),
            tests=dict(glasses_lift_out=up < 1e-4, glasses_do_not_touch=clear > .1, bolts_reach_slot=side_bolts_ok(tr, bay, [v * I for v in zs]) and vol(g.intersect(cyl('x', (.25 * I, zs[0] * I), 3.18, 0, 1000))) < 1e-3,
                       two_bolts_2_in_apart=zs[1] - zs[0] >= 2, hex_key_reaches=key_room(decks, W, th, zs)))
    catalog(slug, 'Dram rail', 'kitchen', 'A bay-wide rack that stands rocks glasses and nosing glasses upright, each in its own round opening.', 'The bottles brought friends.',
        '5052 aluminum, 0.090 in', 'laser cut, bent, powder coated', sizes,
        NOTE + 'Holds 4 rocks glasses and 4 nosing glasses in a 32 in bay, or 5 and 4 in a 37 in bay. It matches the Bottle bunk. '
        'Glass sizes: Libbey 12 oz rocks glasses are listed at 3 1/2 to 3 5/8 in across the rim, 2 3/4 in across the base and 3 3/4 to 3 7/8 in tall, and a 13.5 oz one at 3 3/8 x 4 1/4 in. The Glencairn nosing glass is listed at 2 1/2 in at its widest and 4 1/2 in tall. '
        'The foot and neck of the nosing glass in the drawing, and the loads (1.6 lb for a full rocks glass, 0.8 lb for a full nosing glass), are our estimate. '
        'Openings are 3.9 in and 2.75 in, so anything wider will not go in. Each glass stands on cork, with the upper deck round its lower part and a lip in front. Lift it 1 1/2 in and it is free; leave about 6 in clear above. '
        'Glasses stand rim up, so wipe out the dust. The two decks share two bolts an end. Fit them from behind, before the glasses go in. ' + GAP + 'The sums are not a rating.',
        'Glass breaks. Check that all four bolts are tight, and do not put it over a bed, a seat or a doorway.', fit='bolt-on')


# ---------- 3 candle holder ----------
def candle_holder():
    slug = 'candle-holder'; sizes = {}; yc = -10.8; th = .188; zt = 5.0; rh = .075
    x = -1.0
    # one plate, two bends: a flange on the post, a blade standing on edge, a seat under the pan
    a, L1 = ifold([(1, 0), (x, 0), (x, -14)], th, 'XY', -1, 6)
    b, L2 = ifold([(1., zt), (x, zt), (x, -1)], th, 'XZ', yc - 2.85, yc + 2.85)
    y0, y1 = yc - 2.85, yc + 2.85
    a = a.intersect(slab([(v * I, z * I) for v, z in [(1, 0), (1, 4.4), (y1 + .1, 4.4), (y1 + .1, zt - .45), (y0, zt - .45), (y0, zt - .9), (y0 + .35, zt - 1.25), (-.6, 0)]], 'YZ', -100, 100))
    b = b.intersect(ib(-2, 2, y0, y1, zt - .6, zt + 1))
    arm = a.union(b).clean()
    arm = arm.edges(cq.selectors.BoxSelector((.9 * I, -.3 * I, -.2 * I), (1.1 * I, .1 * I, 4.6 * I))).edges('|Y').fillet(.3 * I)
    arm = arm.edges(cq.selectors.BoxSelector((.9 * I, -14 * I, 4.7 * I), (1.1 * I, -7 * I, 5.1 * I))).edges('|Z').fillet(.4 * I)
    for v, z, r in ((-2.1, 2.7, .95), (-4.4, 3.05, .75), (-6.4, 3.3, .58)): arm = arm.cut(cyl('x', (v * I, z * I), r * I, -50, 0))
    zs = (.6, 3.8); by = (yc - 2.45, yc + 2.45)
    for z in zs: arm = arm.cut(cyl('y', (0, z * I), 3.56, -30, 10))
    for v in by: arm = arm.cut(cyl('z', (0, v * I), 3.56, 100, 200))
    tw = .05; pan = cyl('z', (0, 0), 3.05 * I, 0, 2 * I).faces('<Z').edges().fillet(.2 * I).cut(cyl('z', (0, 0), 3. * I, tw * I, 3 * I).faces('<Z').edges().fillet(.15 * I))
    pan = pan.union(cyl('z', (0, 0), 3.5 * I, (2 - tw) * I, 2 * I).cut(cyl('z', (0, 0), 3.02 * I, 0, 3 * I)))
    pan = shift(pan, 0, yc * I, zt * I).clean()
    for v in by: pan = pan.cut(cyl('z', (0, v * I), 3.56, 100, 200))
    zf = zt + tw + .002
    heads = uni([cyl('z', (0, v * I), .22 * I, zf * I, (zf + .14) * I) for v in by])
    def ring(hole, rise, vents):
        d = cyl('z', (0, 0), 2.85 * I, (rise - rh) * I, rise * I)
        for k in range(3):
            A = 120 * k; leg = ifold([(2.72, 0), (2.72, rise), (2.2, rise)], rh, 'YZ', -.4, .4)[0]
            d = d.cut(turned(ib(-.47, .47, 2.5, 4, 0, 3), (0, 0, 1), (0, 0, 0), A - 90)).union(turned(leg, (0, 0, 1), (0, 0, 0), A - 90))
        d = d.cut(cyl('z', (0, 0), hole / 2 * I, -10, 100))
        for k in range(vents):
            A = math.radians(360 / vents * (k + .5)); d = d.cut(cyl('z', (2.08 * math.cos(A) * I, 2.08 * math.sin(A) * I), .24 * I, 0, 100))
        return shift(d.clean(), 0, yc * I, zf * I)
    for key, hole, dia, tall, lb, vents in (('jar', 4.2, 4.0, 6.6, 3.5, 0), ('pillar', 3.25, 3.0, 6.0, 1.7, 9)):
        s = Size(slug, key, [one_post(-60, 330)]); rise = 1.4
        s.add('arm', arm, 'steel-0.188', '#2b2d30', blank=(6.9 * I, 15.4 * I), bends=2, file=f'{slug}-arm')
        s.add('pan', pan, 'bought', '#c3c7cb', file=f'{slug}-pan')
        r = ring(hole, rise, vents); s.add('ring', r, 'steel-0.075', '#c39a45', blank=(8.2 * I, 8.2 * I), bends=3, file=f'{slug}-ring-{key}')
        c = shift(cyl('z', (0, 0), dia / 2 * I, 0, tall * I).edges().fillet(.15 * I), 0, yc * I, (zf + .001) * I)
        c = c.union(cyl('z', (0, yc * I), .06 * I, (zf + tall - .1) * I, (zf + tall + .4) * I)) if key == 'pillar' else c
        s.add('candle-stand-in', c, 'bought', '#efe6d2', file=f'{slug}-{key}-candle-stand-in')
        hw(s, ('bolt-1/4-20x1/2+nut', 2), ('bolt-1/4-20x1/2-button', 2, '1/4-20 x 1/2 in button head bolt, steel, for the pan'), ('locknut-1/4-20-all-metal', 2, '1/4-20 all-metal lock nut, no nylon'),
           ('cake-pan-6x2-round', 1, 'Round aluminum cake pan with straight sides, 6 in across and 2 in deep. Bare or anodized, never non-stick coated'))
        if key == 'pillar': hw(s, ('glass-hurricane-5x8-open', 1, 'Clear glass hurricane shade, open at both ends, 5 in across and 8 in tall. Optional'))
        lift = max(vol(shift(c, 0, 0, h * I).intersect(r.union(pan))) for h in (0, .7, 1.5, 3)) + max(vol(shift(r, 0, 0, h * I).intersect(pan)) for h in (0, .5, 1, 2))
        n, L = 10., -yc
        sizes[key] = s.finish(front=round(WALL - yc + 3.5, 2), numbers=dict(candle_in=[dia, tall], ring_opening_in=hole, ring_holds_candle_at_in=rise, pan_walls_in=2.0, candle_lb_estimate=lb, load_assumed_lb=n,
                candle_center_from_post_in=-yc, candle_center_from_wall_in=round(WALL - yc, 2), candle_edge_from_wall_in=round(WALL - yc - dia / 2, 2),
                arm_at_post_downward=bending(n, L, th, 4.4, 'steel'), arm_at_post_sideways=bending(n, L, 4.4, th, 'steel'),
                top_bolt_pull_lb=bolt_pull(n, L, zs[1] - 0), bolts_apart_in=round(zs[1] - zs[0], 2), lean_possible_deg=round(math.degrees(math.atan((hole - dia) / rise)), 1),
                would_tip_past_deg=round(math.degrees(math.atan(dia / tall)), 1), overlap_on_lift_in3=round(lift / I ** 3, 5), clear_space_above_candle_in=39, clear_space_around_candle_in=12, bolts_into_slot_in=round(.5 - th, 3)),
            tests=dict(candle_and_ring_lift_out=lift < 1e-2, pan_bolts_clear_ring_and_candle=vol(heads.intersect(r.union(c))) < 1e-3, bolts_reach_slot=front_bolts(arm, [z * I for z in zs]),
                hex_key_reaches=all(vol(arm.union(pan).intersect(cyl('y', (0, z * I), 4, -200, -5))) < 1e-3 for z in zs),
                nut_driver_reaches=all(vol(arm.intersect(cyl('z', (0, v * I), .32 * I, (zt - 3) * I, (zt - th) * I))) < 1e-3 for v in by),
                candle_12_in_from_wall_at_center=WALL - yc >= 12, all_metal=all(d['f']['material'].startswith(('steel', 'bought')) for d in s.p)))
    catalog(slug, 'Candle holder', 'everyday', 'A steel arm with a deep metal pan that holds one jar candle or one pillar candle well out from the post.', 'A little glow, at arm’s length.',
        'Mild steel, 3/16 in arm and 0.075 in ring, with a bought aluminum pan', 'laser cut, bent, zinc plated; pan drilled with two 9/32 in holes', sizes,
        NOTE + 'Bolts to the front slot of one post with two bolts. Everything here is metal: no print, wood, foam or tape belongs in it. Leave the steel plated, since paint near the pan could smell or mark. '
        'The jar size has a ring with a 4.2 in opening. A 22 oz Yankee Candle large jar is listed at 4 in across and 6.6 in tall. The pillar size has a 3.25 in opening for a common 3 x 6 in pillar. '
        'The candle stands on the floor of the 2 in deep pan, inside the ring, 1.4 in up. The pan catches the drips. Lift the candle and ring out to clean it. '
        'For the pillar you can add a clear glass hurricane, open at both ends, 5 in across and 8 in tall (At Home sells one that size). It stands on the ring inside the pan wall, and the small holes in the ring let air in from below. Fit one only with the pillar. '
        "The pan is a common 6 x 2 in straight-sided cake pan; the listed one is 7 in across its rolled rim. Measure yours. Candle weights are our estimate: 3.5 lb for the jar and 1.7 lb for the pillar. The sums use 10 lb, to allow for a knock. They are not a rating. "
        'Clearance figures: Cheshire Fire and Rescue Service (UK) says at least one meter (three feet) between a candle and any surface above it, and never under a shelf. The U.S. Fire Administration says at least 12 in from anything that burns. '
        'The National Candle Association says to stop when 1/2 in of wax is left in a jar, or 2 in of a pillar.',
        'Open flame. Fit it only with open space above: at least 3 ft 3 in (1 meter) between the candle and anything over it (Cheshire Fire and Rescue Service). Never fit it under a shelf or near curtains. '
        'Keep everything that can burn at least 12 in away on every side (U.S. Fire Administration), including things on nearby posts. Never leave it burning alone. Put it out before you leave the room or sleep. '
        'The pan, ring, arm and any glass get hot: let them cool before you touch them. Keep children and pets away, and do not fit it where people walk past. The pan rim reaches about 16 in from the wall, so do not lean or hang anything on it. '
        'An LED candle avoids all of this.')


if __name__ == '__main__':
    main({'bottle-bunk': bottle_bunk, 'dram-rail': dram_rail, 'candle-holder': candle_holder})
