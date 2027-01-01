# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Racks: a rifle rest on a level bar, a ladder of cap shelves and a mat cradle.
Usage: python -I build_new_racks.py [--shots <folder>] [slug ...]   Modelled in millimetres, frames follow NEW-PARTS.md."""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *
import kit

B38, B12 = 'bolt-1/4-20x3/8+nut', 'bolt-1/4-20x1/2+nut'
CLEAR = 3.56                     # radius of a 1/4 in bolt hole


def bar_bolts(w, bar, xs, z=0., th=A125, ends=None):
    """A 1/4 in bolt at each x goes through the hole and into the level bar's front slot, and its head lands on metal."""
    f = -.25 * I
    return all(vol(w.intersect(cyl('y', (x, z), 3.18, f - 30, f))) < 1e-3 and vol(bar.intersect(cyl('y', (x, z), 3.18, f, f + 7))) < 1e-3
               and vol(w.intersect(cyl('y', (x, z), 5.6, f - th, f))) > 100 for x in xs)


def outline_xz(pts, r):
    """Flat shape in x, z, as a tall cutter through every y, with rounded upright corners."""
    return slab(pts, 'XZ', -400, 60).edges('|Y').fillet(r)


# ---------- 1 rifle rest ----------
def rifle_rest():
    slug = 'rifle-rest'; F = -.25 * I; Y0 = F - A125          # bar face, front of the cradle's back plate
    in_ = lambda *v: [x * I for x in v]
    BLOCK, CH, FP, FT = in_(.9, 2.4, .16, .2)                 # back block, channel, front pad, floor pad
    YB = Y0 - BLOCK; YF = YB - CH; YL = YF - FP               # channel back, channel front, inside of the lip
    ZF, ZT, ZL = in_(-2.15, -.86, -.65)                       # pad floor, top of the block, top of the lip
    ZM = ZF - FT                                              # top of the metal floor
    HW, PW = 1.1 * I, 1.625 * I; BX = 1.125 * I; ROW = (0., -.5 * I)
    # sheet: back plate on the bar, floor, front lip
    zt = .45 * I
    cr, fl, nb = fold([(Y0, zt), (Y0, ZM), (YL, ZM), (YL, ZL)], A125, 'YZ', -PW, PW)
    if bb(cr)[3] > F + .01 or bb(cr)[4] > ZM - 1: raise SystemExit('cradle folded the wrong way')
    keep = outline_xz([(-PW, zt), (PW, zt), (PW, -.82 * I), (HW, -1.35 * I), (HW, ZM - 20), (-HW, ZM - 20), (-HW, -1.35 * I), (-PW, -.82 * I)], 7)
    lipcut = B(-HW, HW, YL - 20, YL + 2, ZM - 30, ZL).edges('|Y and >Z').fillet(12)
    cr = cr.intersect(keep).intersect(lipcut.union(B(-99, 99, YL + 1, 60, -200, 99)))
    for x in (-BX, BX):
        for z in ROW: cr = cr.cut(cyl('y', (x, z), CLEAR, Y0 - 1, F + 1))
    SX = .7 * I; ym = (YB + YF) / 2
    for x in (-SX, SX): cr = cr.cut(cyl('z', (x, ym), 2.25, ZM - 20, ZM + 1))
    # soft saddle: back block, floor, front pad, in one print
    g = .3
    prof = [(Y0 - g, ZM), (Y0 - g, ZT), (YB + 5, ZT), (YB, ZT - 5), (YB, ZF + 7.5), (YB - 7.5, ZF), (YF + 7.5, ZF), (YF, ZF + 7.5), (YF, ZL - 6), (YL + g, ZL - 2), (YL + g, ZM + 5.5), (YL + 6, ZM)]
    # the sheet's inside bends are rounded, so the saddle's two low corners are cut back
    prof = [(Y0 - 5.5, ZM), (Y0 - g, ZM + 5.5)] + prof[1:]
    sa = slab(prof, 'YZ', -HW + 1, HW - 1).edges('|Z').fillet(1.5)
    for x in (-SX, SX): sa = sa.cut(cyl('z', (x, ym), 2.25, ZM - 1, ZF + 1)).cut(cyl('z', (x, ym), 4.6, ZM + 2, ZF + 30))
    # lock plate: flat steel, hangs below the bar with one eye
    ez = -1.3 * I
    lp = slab([(-PW, .45 * I), (PW, .45 * I), (PW, -.45 * I), (.72 * I, -.9 * I), (.72 * I, -1.85 * I), (-.72 * I, -1.85 * I), (-.72 * I, -.9 * I), (-PW, -.45 * I)], 'XZ', F - S12, F).edges('|Y').fillet(6)
    for x in (-BX, BX): lp = lp.cut(cyl('y', (x, 0), CLEAR, F - 9, F + 1))
    lp = lp.cut(stadium((-.2 * I, ez), (.2 * I, ez), .6 * I, F - 9, F + 1)).edges('%CIRCLE').chamfer(.4)
    # plain stand-in: a tube and boxes. Bore line at y = yc, z = zb
    yc, zb = ym, ZF + 1. * I + .3
    def gun(x0, out=0., mag=False, cable=False):
        """x0 = muzzle end. out = how far the stock is pulled out."""
        X = lambda a: (x0 + a) * I
        def bx(a, b, w, lo, hi): return B(X(a), X(b), yc - w * I / 2, yc + w * I / 2, zb + lo * I, zb + hi * I)
        w = cyl('x', (yc, zb), .4 * I, X(0), X(4.4)).union(cyl('x', (yc, zb), 1. * I, X(4.3), X(17.35)))
        w = w.union(bx(17.3, 25.3, 1.25, -1.3, 1.35)).union(bx(17.6, 20.3, 1.1, -2.7, -1))      # receiver, magazine well
        w = w.union(cyl('x', (yc, zb), .585 * I, X(25.2), X(32.2)))
        s = slab([(X(26 + out), zb - .85 * I), (X(26 + out), zb + .75 * I), (X(33 + out), zb + .75 * I), (X(33 + out), zb - 3.9 * I), (X(32.2 + out), zb - 3.9 * I), (X(30.6 + out), zb - 1. * I), (X(27 + out), zb - 1. * I)], 'XZ', yc - .85 * I, yc + .85 * I)
        w = w.union(s)
        gr = slab([(X(23.6), zb - 1.2 * I), (X(25.1), zb - 1.2 * I), (X(26.7), zb - 4.6 * I), (X(25.3), zb - 4.8 * I)], 'XZ', yc - .55 * I, yc + .55 * I)
        w = w.union(gr)
        if mag: w = w.union(slab([(X(17.8), zb - 2.6 * I), (X(20.2), zb - 2.6 * I), (X(19.2), zb - 8.6 * I), (X(16.6), zb - 8 * I)], 'XZ', yc - .5 * I, yc + .5 * I))
        return w
    sizes = {}
    for bay in (32, 37):
        s = Size(slug, str(bay), bay_posts(bay, -9 * I, 5 * I))
        L = bay - 1; bar = bar_x(L, -.25)
        s.add('bar', bar, 'bar-1010', '#c9cdd2', length_in=L, file=f'{slug}-bar-{bay}-in')
        x0 = -18.; fx, rx = x0 + 10.4, x0 + 28.9; lx = x0 + 19.
        at = [[fx, 0, 0], [rx, 0, 0]]
        s.add('cradle', cr, 'al5052-0.125', '#2b2f34', at=at, blank=(2 * PW, fl), bends=nb)
        s.add('saddle', sa, 'print-petg', '#6d7580', at=at, fill=.35, lay='y')
        s.add('lock-plate', shift(lp, lx * I, 0, 0), 'steel-0.12', '#c8452d', blank=(2 * PW, 2.3 * I), bends=0)
        r = gun(x0); s.add('rifle-stand-in', r, 'bought', '#a9a49a')
        hw(s, ('corner-bracket-10s', 4), (B12, 4), ('washer-1/4-1/16-thick', 6), ('bolt-1/4-20x1/2-pin-hex-button', 2, '1/4-20 x 1/2 in tamper-resistant button head bolt, hex with a center pin, for the lock plate'), ('nut-1/4-20-slide-in', 2),
           ('screw-m4x12-button', 4), ('nut-m4-lock', 4, 'M4 nylon lock nut'), ('felt-self-stick-1/8', 1, 'Self-stick wool or polyester felt, 1/8 in or thinner, 6 x 12 in'),
           ('cable-gun-lock-14-in', 1, 'Keyed cable gun lock, 14 or 15 in vinyl-covered cable'))
        # clearances: stock in and out, with and without a magazine, straight up then forward
        cs = [shift(w, a[0] * I, 0, 0) for w in (cr, sa) for a in at]; fixed = uni([bar, shift(lp, lx * I, 0, 0)] + cs); posts = s.posts[0].union(s.posts[1])
        worst = 0.
        for o in (0., 3.25):
            for m in (False, True):
                gg = gun(x0, o, m)
                for d in ((0, 0), (0, .5), (0, 1.), (0, 1.6), (-1.5, 1.6), (-3, 1.6)):
                    q = shift(gg, 0, d[0] * I, d[1] * I)
                    if o and d == (0, 0): pass
                    worst = max(worst, vol(q.intersect(fixed)) + vol(q.intersect(posts)))
        lo_x, hi_x = (fx + 1.1), (rx - 1.1)
        Wt, arm = 12., (Y0 - yc) / I; cg = x0 + 19.5
        rear = Wt * (cg - fx) / (rx - fx)
        # the bar as a beam between its ends, whole load at the middle
        Ibar = .044; sag = Wt * L ** 3 / (48 * 10e6 * Ibar)
        z = s.finish(front=round(WALL - .25 - (YL - A125) / I, 2), numbers=dict(
            channel_in=round(CH / I, 2), widest_handguard_in=2.1, lip_above_pad_in=round((ZL - ZF) / I, 2), lift_to_clear_lip_in=1.6,
            cradles_apart_in=round(rx - fx, 1), cradles_can_be_apart_in=[3.4, round(L - 3.4, 1)], bore_line_ahead_of_bar_in=round((F - yc) / I, 2),
            stand_in_in=dict(length_stock_in=33., length_stock_out=36.25, handguard=2.0, receiver_width=1.25),
            front_cradle_to_magazine_well_in=round(x0 + 17.6 - lo_x, 1), rear_cradle_to_back_of_receiver_in=round(hi_x - (x0 + 25.3), 1),
            load_assumed_lb=Wt, front_cradle_lb=round(Wt - rear, 1), rear_cradle_lb=round(rear, 1),
            one_cradle_takes_it_all=bending(Wt, arm, 2.2, .125), pull_on_each_bolt_lb=round(Wt * arm / .5 / 2, 1), bar_sag_in=round(sag, 3),
            bolts_into_slot_in=.31, lock_eye_in=[1.0, .6], cable_in=.22),
            tests=dict(lifts_up_and_out_stock_in_and_out=worst < 1e-2, cradle_bolts_reach_slot=all(bar_bolts(shift(cr, 0, 0, -r_), bar_x(8, -.25), (-BX, BX)) for r_ in ROW),
                       lock_bolts_reach_slot=bar_bolts(lp, bar_x(8, -.25), (-BX, BX), th=S12), heads_clear_saddle=ROW[1] - 7.94 > ZT + .5,
                       cable_passes_eye=vol(lp.intersect(cyl('y', (0, ez), .11 * I + 3, F - 40, F + 30))) < 1e-3))
        sizes[str(bay)] = z
    kit.catalog(slug, 'Rifle rest', 'gear', 'Two padded cradles on a level bar hold one unloaded AR-15 pattern rifle, with a steel eye for a cable lock.', 'Level, padded, locked.',
        '5052 aluminum, 1/8 in, on a 1 in T-slot bar, with a mild steel lock plate', 'laser cut; cradles bent and powder coated; saddles printed and lined with felt', sizes,
        NOTE + 'The bar fits between two posts, with a corner bracket above and below each end. Each cradle bolts to the front slot of the bar with two bolts 2 1/4 in apart, so it slides along to suit the rifle. '
        'Put the front one under the handguard, a few inches ahead of the magazine well, and the back one under the stock or its tube, at least 1 1/2 in behind the receiver. Neither may touch the trigger guard, grip, magazine or charging handle. '
        'The cradles have two rows of holes 1/2 in apart: use the lower row to lift one end. Screw the saddles in and stick felt in the channel before the rifle goes in. To take the rifle out, unlock it, lift it straight up 1.6 in and bring it forward. '
        'To lock it: magazine out, bolt back, slide the red plate behind the magazine well, then pass the cable in through the magazine well, out of the ejection port and through the eye, and lock it. The cable leaves some slack, so the rifle may shift, but it stays tied to the bar. '
        'The lock plate uses tamper-resistant bolts, but someone with tools can still take the bar apart. '
        'Sizes used: 33 in long with the stock in, 36 1/4 in with it out, 7 1/2 in high, 2 1/2 in wide and 9 lb, from a Smith & Wesson M&P15 spec sheet. A Ruger AR-556 is listed at 32 1/4 to 35 1/2 in and 6 1/2 lb. '
        'Handguards: 1.53 in wide (AT3 Tactical) to 2.0 in (Midwest Industries). Stock tubes are 1.15 to 1.17 in. The cable is 14 in long and 0.22 in thick, from the Master Lock 107DSPT page. '
        'The sums assume 12 lb, which allows about 3 lb for a sight and sling. The places of the magazine well, grip and stock, and the way the cable runs, are our estimates: measure the rifle first. Handguards over about 2.1 in wide do not fit once the felt is in. '
        'The block shape in the picture is a plain stand-in. Each 1/2 in bolt takes one thin washer, so it does not bottom out in the slot. If you pull the stock out, slide the back cradle with it. Plastic share: 35%. A soft TPU filament works too.',
        'For one unloaded rifle only. Take the magazine out, open the action, and check the chamber by eye and by touch before it goes on the wall and each time it comes off. Keep it locked with a cable lock through the action, with the key and ammunition kept somewhere else. '
        'This is an open stand, not a safe: it does not stop a child or a thief. Where children live or visit, use a locked cabinet or safe instead. Follow your local storage law. Not load tested.', fit='bolt-on')


# ---------- 2 cap ladder ----------
def cap_ladder():
    slug = 'cap-ladder'; N, PITCH = 5, 6.
    s = Size(slug, posts=[one_post(-100, (N - 1) * PITCH * I + 160)])
    a, b = 4.1 * I, 3.45 * I                                  # half length and half width of a big cap
    yc = -.45 * I - a; TH = A09
    ov = lambda rx, ry, z0, z1: cq.Workplane('XY').ellipse(rx, ry).extrude(z1 - z0).translate((0, yc, z0))
    # shelf top is z = 0, plate hangs down the post
    zs = [-.6 * I, -2.6 * I]; low = -3.05 * I
    front = yc - 3.75 * I - 2
    sh, fl, nb = fold([(front, -TH), (0 - TH, -TH), (0 - TH, low)], TH, 'YZ', -110, 110)
    if abs(bb(sh)[5]) > .01 or bb(sh)[3] > .01: print('  shelf fold', bb(sh))
    # smooth outline: wide under the rim at the back and sides, narrow in front so a curved bill hangs free
    half = [(3.5, .5), (3.35, -.55), (2.65, -1.75), (1.8, -2.9), (.9, -3.55)]
    pts = [(1.75, 3.55), (2.9, 2.2)] + half; pts = pts + [(0, -3.75)] + [(-x, y) for x, y in pts[::-1]]
    egg = cq.Workplane('XY').moveTo(pts[0][0] * I, yc + pts[0][1] * I).spline([(x * I, yc + y * I) for x, y in pts[1:]], includeCurrent=True).close().extrude(60).translate((0, 0, -30))
    top = egg.union(B(-1.5 * I, 1.5 * I, yc, 5, -30, 30))
    keep = top.intersect(B(-200, 200, -400, 10, -5, 5)).union(slab([(-1.5 * I, 8), (1.5 * I, 8), (1.5 * I, -8), (1.0 * I, -1.4 * I), (1. * I, low), (-1. * I, low), (-1. * I, -1.4 * I), (-1.5 * I, -8)], 'XZ', -TH - 4, 3).edges('|Y and <Z').fillet(14))
    sh = sh.intersect(keep)
    for z in zs: sh = sh.cut(cyl('y', (0, z), CLEAR, -12, 5))
    sh = sh.cut(ov(1.6 * I, 2. * I, -20, 10))                # air hole
    # low printed ring that keeps the cap from sliding
    RH = .6 * I; rx, ry = 2.7 * I, 3.3 * I
    rg = ov(rx, ry, 0, RH).cut(ov(rx - 7, ry - 7, -1, RH + 1)).edges('>Z').fillet(3)
    ang = [90 + 38, 90 - 38, 270 + 45, 270 - 45]; pins = []
    for t_ in ang:
        c = math.cos(math.radians(t_)); q = math.sin(math.radians(t_)); pins.append(((rx - 3.5) * c, yc + (ry - 3.5) * q))
    pins = [p for p in pins]
    for x, y in pins:
        sh = sh.cut(cyl('z', (x, y), 1.7, -9, 5)); rg = rg.cut(cyl('z', (x, y), 1.25, -1, 8))
    at = [[0, 0, k * PITCH] for k in range(N)]
    s.add('shelf', sh, 'al5052-0.09', '#2b2f34', at=at, blank=(7.1 * I, fl), bends=nb)
    s.add('ring', rg, 'print-petg', '#d8a14a', at=at, fill=.5)
    # stand-in: shell crown on its rim, and a bill curved to a 4.5 in radius
    H = 4.9 * I
    def dome(k):
        w = cq.Workplane('XY', origin=(0, yc, .2))
        lv = [(0, 1.), (.3, .99), (.55, .92), (.78, .74), (.92, .5), (1., .2)]; z0 = 0
        for h, f in lv:
            w = w.workplane(offset=h * (H - k) - z0).ellipse((b - k) * f, (a - k) * f); z0 = h * (H - k)
        return w.loft(combine=True)
    crown = dome(0).cut(dome(2.5))
    R = 6. * I; zc = 3 + .8 * I - R; front_of = B(-200, 200, yc - 300, yc - 1.75 * I, -60, 60)
    bill = cyl('y', (0, zc), R, yc - 200, yc).cut(cyl('y', (0, zc), R - 2.8, yc - 201, yc + 1))
    bill = bill.intersect(ov(3.45 * I, a + 2.8 * I, -200, 60)).cut(ov(b - 2.5, a - 2.5, -200, 200)).intersect(front_of)
    skirt = ov(b, a, -45, .3).cut(ov(b - 2.5, a - 2.5, -46, 1)).cut(cyl('y', (0, zc), R - 1, yc - 200, yc + 1)).intersect(front_of)   # rim follows the bill
    bill = bill.union(skirt)
    cap = crown.union(bill)
    s.add('cap-stand-in', cap, 'bought', '#8fa3b5', at=at)
    hw(s, (B38, 2 * N), ('screw-m3x10-pan', 4 * N, 'M3 x 10 mm pan head screw for plastic'))
    # each cap lifts and comes forward under the shelf above
    above = shift(sh, 0, 0, PITCH * I).union(shift(rg, 0, 0, PITCH * I)).union(shift(cap, 0, 0, PITCH * I)).union(sh).union(rg).union(s.posts[0])
    way = [(0, 0), (0, .35), (0, .72), (-.6, .72), (-2, .72), (-5, .72), (-9, .72)]
    hit = max(vol(shift(cap, 0, y * I, z * I).intersect(above)) for y, z in way)
    small = 22 / 23.8
    top_max = math.sqrt(6.5 ** 2 - 4.1 ** 2)
    ld = 5.; arm = -yc / I
    z = s.finish(numbers=dict(caps=N, shelf_spacing_in=PITCH, tallest_crown_in=round(top_max, 2), room_to_lift_in=round(PITCH - .09 - top_max, 2), ring_height_in=.6,
        cap_oval_outside_in=[8.2, 6.9], smallest_cap_oval_in=[round(8.2 * small, 1), round(6.9 * small, 1)], ring_oval_in=[round(2 * ry / I, 1), round(2 * rx / I, 1)],
        bill_tip_from_wall_in=round(WALL - yc / I + 4.1 + 2.875, 1), load_assumed_lb=ld, at_the_bend=bending(ld, arm, 3., .09), at_the_lower_width=bending(ld, arm, 2.0 - .28, .09), top_bolt_pull_lb=bolt_pull(ld, arm, 2.)),
        tests=dict(cap_lifts_and_comes_forward=hit < 1e-2, bolts_reach_slot=front_bolts(sh, zs), ring_shorter_than_lift=PITCH - .09 - top_max > .6))
    kit.catalog(slug, 'Cap ladder', 'everyday', 'Five small shelves up one post, each holding one baseball cap by its rim.', 'Every cap keeps its shape.',
        '5052 aluminum, 0.09 in, with printed rings', 'laser cut, 1 bend each, powder coated; rings printed', {'one': z},
        NOTE + 'Each shelf bolts to the front slot of one post with two bolts 2 in apart, so you can use as many as you like, at any height. Keep them 6 in apart or more. '
        'The cap stands on its rim over a low ring, so nothing pushes on the crown. The shelf is narrow at the front, so a curved bill hangs free. To take one cap, lift it about 3/4 in and pull it toward you. The others stay put. '
        'Sizes used: 22 to 23 7/8 in around, 6 1/2 in from button to bill seam measured over the curve, and a 2 5/8 in bill, from the New Era NE209 spec sheet at SanMar. A Port Authority washed cap has a 2 7/8 in bill. '
        'We worked out the oval (8.2 x 6.9 in) and the greatest crown height (5.0 in) from those. Soft, unstructured crowns may sag, as they do on a table. '
        'The bill tip ends about 13 in from the wall, at head height on some walls. The sum assumes 5 lb, a resting hand, not a cap. Undo the cap below to reach a bolt. Plastic share: 50%.',
        'Bills stick out about 13 in from the wall. Mount the shelves where nobody walks into them.')


# ---------- 3 mat cradle ----------
def mat_cradle():
    slug = 'mat-cradle'; N, PITCH = 2, 10.
    s = Size(slug, posts=[one_post(-90, PITCH * I + 230)])
    W, TH = 12., A125; H2 = W * I / 2
    # floor falls 8 degrees toward the wall, lip leans out
    d = 5.9; dz = d * math.tan(math.radians(8)); lo = -TH; top = 5.4 * I
    p1 = (lo, 0.); p2 = (lo - d * I, dz * I); p3 = (p2[0] - .7 * I, p2[1] + 1. * I)
    cr, fl, nb = fold([(lo, top), p1, p2, p3], TH, 'YZ', -H2, H2)
    keep = outline_xz([(-H2, -30), (H2, -30), (H2, 1.05 * I), (3.2 * I, 1.05 * I), (1.5 * I, 2.4 * I), (1.5 * I, top), (-1.5 * I, top), (-1.5 * I, 2.4 * I), (-3.2 * I, 1.05 * I), (-H2, 1.05 * I)], 12)
    body = cr.intersect(keep.intersect(B(-200, 200, -20, 40, -90, 300)).union(B(-200, 200, -300, -19, -90, 300)))
    lipk = slab([(-H2, -60), (H2, -60), (H2, p3[1] + 9), (-H2, p3[1] + 9)], 'XZ', -300, p2[0] + 6).edges('|Y and >Z').fillet(30)
    body = body.intersect(lipk.union(B(-200, 200, p2[0] + 5, 60, -90, 300)))
    ym = lo - d * I / 2
    for x in (-3.9, 0, 3.9): body = body.cut(cq.Workplane('XY').center(x * I, ym).slot2D(2.9 * I, 2.4 * I, 90).extrude(60).translate((0, 0, -20)))
    zs = [1.75 * I, 4.75 * I]
    for z in zs: body = body.cut(cyl('y', (0, z), CLEAR, -20, 5))
    at = [[0, 0, k * PITCH] for k in range(N)]
    s.add('cradle', body, 'al5052-0.125', '#2f6f6a', at=at, blank=(W * I, fl), bends=nb)
    def roll(D, L):
        """A roll of diameter D in resting on the floor and against the back plate (or its bolt heads)."""
        r = D * I / 2; y = lo - 3.6 - r; th = math.radians(8)
        # height where the circle just touches the sloped floor
        z = (-(y - lo)) * math.tan(th) + r / math.cos(th) + .3
        return cyl('x', (y, z), r, -L * I / 2, L * I / 2), y, z
    m, my, mz = roll(5., 24.); f, fy, fz = roll(6., 18.)
    mat = m.cut(cyl('x', (my, mz), .35 * I, -400, 400))
    s.add('mat-stand-in', mat, 'bought', '#8d7fb0'); s.add('roller-stand-in', shift(f, 0, 0, PITCH * I), 'bought', '#4a4f57')
    hw(s, (B12, 2 * N), ('washer-1/4-1/16-thick', 2 * N), ('edge-trim-1/8', N, 'Rubber edge trim for 1/8 in sheet, 3 ft, for the front lip'))
    worst = 0.; seats = {}
    up = shift(body, 0, 0, PITCH * I)
    for D in (4., 5., 6., 7.):
        w, y, z = roll(D, 26.); need = 0
        path = [(0, 0), (0, .9), (0, 1.5)] + [(-k, 1.5) for k in (1, 2, 4, 6.5)]
        h = max(vol(shift(w, 0, a * I, b * I).intersect(body.union(up).union(s.posts[0]))) for a, b in path)
        h > 1e-2 and print('  roll', D, h, y, z); worst = max(worst, h); seats[f'{D:.0f}'] = round((bb(w)[2] - p2[0]) / I, 2)
    ld = 10.; arm = 3.8
    rollD = lambda t_, L: round(math.sqrt(4 * t_ * L / math.pi), 1)
    z = s.finish(numbers=dict(cradles=N, spacing_in=PITCH, largest_roll_in=7., tightest_roll_1_4x71_in=rollD(.236, 71), tightest_roll_1_2x72_in=rollD(.5, 72), floor_slope_deg=8, bolts_into_slot_in=.31,
        lip_height_in=round((p3[1] - p2[1]) / I, 2), roll_front_to_lip_foot_in=seats, lift_to_clear_lip_in=1.5, load_assumed_lb=ld, at_the_neck=bending(ld, arm, 3. - .28, .125), top_bolt_pull_lb=bolt_pull(ld, arm, 3.),
        off_center_2_in_twist_lb_in=ld * 2),
        tests=dict(rolls_4_to_7_in_lift_out=worst < 1e-2, bolts_reach_slot=front_bolts(body, zs)))
    kit.catalog(slug, 'Mat cradle', 'gear', 'A bent metal cradle on one post holds a rolled yoga mat, foam roller or blanket.', 'Roll it up, set it down.',
        '5052 aluminum, 1/8 in', 'laser cut, 2 bends each, powder coated', {'one': z},
        NOTE + 'Each cradle bolts to the front slot of one post with two bolts 3 in apart, with a thin washer under each head. Use one or several, 10 in apart or more. '
        'The floor falls 8 degrees toward the wall, so a roll settles back instead of creeping out. To take it, lift 1 1/2 in and pull it toward you. Set the roll down centered on the post. The cradle is 12 in wide, so a 24 in mat sticks out 6 in at each end. '
        'It takes rolls from 4 to 7 in across. Sizes used: mats 24 to 28 in wide and 68 to 73 in long; a thin 3 mm mat rolls to about 4 in and an 8 mm one to over 6.3 in (Lazada sports guide); foam rollers 6 in across and 18 or 36 in long (Rogue). '
        'We worked out that a 6 mm mat rolled tight is about 4.6 in and a 1/2 in mat about 6.8 in. Loose rolls are bigger: measure yours. A 36 in roller reaches past the posts of a 32 in bay. '
        'The sums assume 10 lb, more than a heavy mat; that weight is our estimate. Trim the lip and side edges with rubber so foam does not snag. Take the roll out to reach the bolts.',
        'Rolls stick out past the cradle and can be knocked off. Do not mount it over a bed or a doorway, and do not put hard or heavy rolls in it, such as weights.')


if __name__ == '__main__':
    main({'rifle-rest': rifle_rest, 'cap-ladder': cap_ladder, 'mat-cradle': mat_cradle})
