# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Everyday mounts by the TV: remote dock and controller dock.
Usage: python -I build_new_media.py [--shots <folder>] [slug ...]     Millimetres. Frames follow NEW-PARTS.md."""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *

B58, WASH = 'bolt-1/4-20x5/8+nut', 'washer-1/4-1/16-thick'
SEAT = 6.35                                     # plastic under each washer
STICK = round(5 / 8 - (SEAT / I + 1 / 16), 3)   # bolt past the post face, in


def bolt_hole(w, x, z, front=-300.):
    """Clearance hole, a round well for head and washer from y = front, and a slim hole for the hex key beyond it."""
    return w.cut(cyl('y', (x, z), 3.56, -300, 5)).cut(cyl('y', (x, z), 9, front, -SEAT)).cut(cyl('y', (x, z), 4.2, -300, -SEAT))


def key_reaches(spots, things, y0=0.):
    """A straight hex key, 7 mm of room, reaches each bolt head from the front."""
    return all(vol(cyl('y', (x, z), 3.5, y0 - 250, y0 - SEAT - 1.6).intersect(w)) < 1e-3 for x, z in spots for w in things)


# ---------- remote dock ----------
def remote_dock():
    slug = 'remote-dock'; A = 14.; P, C = 54., 15.           # lean, pocket pitch, half width of the middle column
    V = 17.; TH, UP, DP, LIP = 3.2, 98., 39., 16.            # trough slope, wall, tray height, pocket depth, lip height
    W = C + 2 * P; RISE = P / 2 * math.tan(math.radians(V))
    mids = [s * (C + P * k) for s in (-1, 1) for k in (.5, 1.5)]
    # leaned frame: y = 0 is the bottom of the troughs, front is -y, z = 0 the floor
    Y0, Z0 = -31., 11.                                       # where that corner sits on the part
    lean = lambda w: shift(turned(w, (1, 0, 0), (0, 0, 0), -A), 0, Y0, Z0)
    xs = [-W] + [m + d for m in sorted(mids) for d in (0, P / 2)]
    front = [(-W, -RISE)]
    for m in sorted(mids): front += [(m - P / 2, -RISE), (m, 0), (m + P / 2, -RISE)]
    front = [p for i, p in enumerate(front) if i == 0 or p != front[i - 1]]
    back = [(x, y + TH) for x, y in front]
    tray = slab(front + back[::-1], 'XY', -30, UP)
    tray = tray.union(slab(front + [(W, -DP - 3), (-W, -DP - 3)], 'XY', -30, 0))                             # sloped floor
    lip = B(-W, W, -DP - 3, -DP, -30, LIP)
    for m in mids: lip = lip.cut(cyl('y', (m, LIP + 14), 22, -DP - 9, -DP + 5))                              # a dip shows the low buttons
    tray = tray.union(lip)
    for m in mids:
        for k in (-1, 1):                                                                                   # crumb holes in the corners
            a, b = sorted((m + k * 13, m + k * 23.5)); tray = tray.cut(B(a, b, -DP + 4, -RISE - 1, -40, 5).edges('|Z').fillet(3))
    tray = lean(tray)
    # ribs and bolt blocks go straight back to the post
    hull = lean(slab(front + [(W, 200), (-W, 200)], 'XY', -30, UP))
    ribs = uni([B(-C, C, -90, 0, 0, 200)] + [B(k * (C + P) - 11, k * (C + P) + 11, -90, 0, 0, 200) for k in (-1, 1)]
               + [B(*sorted((k * W, k * (W - 3))), -90, 0, 0, 200) for k in (-1, 1)] + [B(-W, W, -90, 0, 0, 3)])
    top = bb(tray)[5]
    w = tray.union(ribs.intersect(hull)).intersect(B(-W, W, -200, 0, 0, top - 1.2))
    zt, zl = 80., 25.
    spots, bar_spots = [(0, zl), (0, zt)], [(-C - P, zt), (C + P, zt)]
    for x, z in spots + bar_spots: w = bolt_hole(w, x, z, -55)
    w = w.union(B(-2.9, 2.9, -1, 2, 38, 62))                                                                # key in the post slot
    # real remotes: width, thickness, length
    R = dict(apple=(35, 9.25, 136), lg=(41, 15, 174), receiver=(50.8, 25.4, 228.6), roku=REM_ROKU, samsung=REM_SAM)
    def remote(d, m, up=0.):
        bw, bt, bl = d; off = bw / 2 * math.tan(math.radians(V)) + .05
        r = B(m - bw / 2, m + bw / 2, -off - bt, -off, .05 + up, bl + up)
        return lean(r.edges('|Y').fillet(min(8, bw / 5)))
    fits = {}
    room = one_post(-60, 420)
    for k, d in R.items():
        hit = 0
        for m in mids:
            for up in (0, 40, 110): r = remote(d, m, up); hit = max(hit, vol(r.intersect(w)) + vol(r.intersect(room)))
        far = bb(remote(d, 42))[3]
        cg = d[2] / 2 * math.tan(math.radians(A)) - d[1] / 2                                                # behind the back edge, so it leans in
        fits[k] = (hit < 1e-2 and far < WALL * I - 5, cg, far)
    num = dict(remotes=4, lean_deg=A, pocket_pitch_in=round(P / I, 2), widest_remote_in=round((P - 2) / I, 2),
               thickest_at_widest_in=round((DP - (P - 2) / 2 * math.tan(math.radians(V)) - 1) / I, 2),
               tried_sizes_mm={k: list(v) for k, v in R.items()}, side_play_in=0.0, leans_in_by_mm={k: round(v[1], 1) for k, v in fits.items()},
               gap_to_wall_behind_tallest_in=round(WALL - max(v[2] for v in fits.values()) / I, 2),
               shortest_shows_above_tray_in=round((136 - UP) / I, 2), bolt_past_post_face_in=STICK, bolt_spacing_in=round((zt - zl) / I, 2),
               load_assumed_lb=2.0, top_bolt_pull_lb=bolt_pull(2, 2, (zt - zl) / I))
    tests = dict(all_remotes_fit_and_lift_out=all(v[0] for v in fits.values()), all_lean_back=all(v[1] > 3 for v in fits.values()))
    sizes = {}
    names = ('one', '32', '37')
    show = [('remote-slim', remote(R['apple'], mids[2]), '#d5d7da'), ('remote-big', remote(R['receiver'], mids[1]), '#3b3e44')]
    for key in names:
        bay = 0 if key == 'one' else int(key); F = -.25 * I if bay else 0.
        s = Size(slug, key, bay_posts(bay, -80, 260) if bay else [one_post(-60, 260)])
        if bay: s.add('bar', shift(bar_x(bay - 1, -.25), 0, 0, zt), 'bar-1010', '#c9cdd2', length_in=bay - 1, file=f'{slug}-bar-{bay}-in')
        ww = shift(w, 0, F, 0)
        name = 'tray'
        # same print for both. For the bay it is drawn 1/4 in further forward, on the bar
        s.add(name, ww, 'print-petg', '#8ea38f', fill=.35, file=f'{slug}-tray' + ('-on-bar' if bay else ''))
        for n, r, c in show: s.add(n, shift(r, 0, F, 0), 'bought', c, file=f'{slug}-{n}' + ('-on-bar' if bay else ''))
        hw(s, (B58, 2), (WASH, 2))
        if bay: hw(s, ('corner-bracket-10s', 4))
        sp = bar_spots if bay else spots
        if bay:
            br = s.p[0]['w']
            ok = all(vol(ww.intersect(cyl('y', (x, z), 3.18, -200, F))) < 1e-3 and vol(br.intersect(cyl('y', (x, z), 3.18, F, F + 7.9))) < 1e-3 for x, z in sp)
            n = {k: v for k, v in num.items() if k not in ('top_bolt_pull_lb',)}
            n.update(bolt_spacing_in=round(2 * (C + P) / I, 2), pull_on_each_bar_bolt_lb=round(2 * 2 / .5 / 2, 1),
                     slides_each_way_in=round((bay - 1) / 2 - W / I, 1), tallest_above_bar_in=round((bb(remote(R['receiver'], 42))[5] - zt - 12.7) / I, 1))
        else: ok, n = front_bolts(w, [zl, zt]), num
        sizes[key] = s.finish(face=F / I, numbers=n,
                              tests=dict(tests, bolts_reach_slot=ok, hex_key_reaches=key_reaches(sp, [ww], F)))
    catalog(slug, 'Remote dock', 'everyday', 'Four remotes lean back in shallow troughs, on one post or along a level bar.', 'So that is where the remote was.',
            '3D printed PETG', '3D printed in one piece, standing on its base', sizes, NOTE +
            'On one post, two bolts go into the front slot through the middle of the tray. Under or beside a TV, the same print goes on a level T-slot bar with the two outer holes, and slides along it. '
            'The bar has a corner bracket above and below each end. '
            'Each trough is a wide, shallow V, so a remote of any width rests on both sides, centers itself and has no side play. '
            'The floor slopes back, the front lip dips so low buttons show, and the corners of each pocket are open for crumbs. Lift a remote straight up. The signal end is up and uncovered. '
            'Sizes used, wide x thick x long: Apple TV remote 35 x 9.25 x 136 mm (Apple support page). LG AI Magic Remote 41 x 15 x 174 mm (LG UK shop page). '
            'Yamaha receiver remote 2 x 1 x 9 in (replacementremotes.com, rounded by the shop). ' + REM_TEXT +
            'It takes remotes up to 2.05 in wide. An older curved remote with a deep belly may sit less neatly. '
            'With tall remotes, leave 7 in clear above the bar, so set it that far below the TV. Load assumed: 2 lb for four remotes. '
            'Print it with no supports. Grams are at 35 percent fill.')


# ---------- controller dock ----------
def controller_dock():
    slug = 'controller-dock'; A = 25.; ca, sa = math.cos(math.radians(A)), math.sin(math.radians(A)); X = 20.
    P0 = (-34., 0.)
    at = lambda u, v: (P0[0] + u * sa - v * ca, P0[1] + u * ca + v * sa)                     # u up the back, v out along the ledge
    D, LIP = 48., 13.
    # side profile of the cradle, drawn (y, z)
    w = cq.Workplane('YZ').moveTo(0, -36).lineTo(0, 58).lineTo(*at(64, 0)).lineTo(*P0).lineTo(*at(0, D)).lineTo(*at(LIP, D)).lineTo(*at(LIP, D + 7)) \
        .lineTo(*at(-3, D + 7)).threePointArc((-42, -13), (-9.5, -31)).lineTo(-9.5, -36).close().extrude(2 * X).translate((-X, 0, 0))
    def rnd(w, y, z, r):
        return w.edges(cq.selectors.BoxSelector((-X - 1, y - 1.5, z - 1.5), (X + 1, y + 1.5, z + 1.5))).edges('|X').fillet(r)
    for q, r in ((at(LIP, D), 3.2), (at(LIP, D + 7), 3.2), (at(-3, D + 7), 6), (at(0, D), 4), (P0, 6), ((-9.5, -36), 4), (at(64, 0), 3)): w = rnd(w, *q, r)
    w = w.cut(cyl('x', (-17, 4), 8, -X - 1, X + 1))                                            # round window, saves plastic
    zs = [-22., 37.]
    for z in zs: w = bolt_hole(w, 0, z, -62)
    # cable notches in the two wings beside the post, open at the side
    for k in (-1, 1):
        a, b = sorted((k * 15.6, k * (X + 1)))
        w = w.cut(cyl('y', (k * 16., 51), 2.4, -60, 5)).cut(B(a, b, -60, 5, 51 - 1.9, 51 + 1.9))
    w = w.union(B(-2.9, 2.9, -1, 2, -10, 22))
    tilt = lambda g: shift(turned(g, (1, 0, 0), (0, 0, 0), -A), 0, *P0)
    for k in (-1, 1):                                                                          # narrow lip, clear of the thumbsticks
        w = w.cut(tilt(slab([(k * 21, .5), (k * 20, .5), (k * 12, 8.5), (k * 12, 30), (k * 21, 30)], 'XZ', -D - 12, -D + 3)))
    # headset hanger
    h = cq.Workplane('YZ').moveTo(0, -42).lineTo(0, 46).lineTo(-9.5, 46).lineTo(-9.5, 9).lineTo(-58, 12).lineTo(-58, 23).lineTo(-65, 23).lineTo(-65, 6) \
        .threePointArc((-36, -10), (-9.5, -36)).lineTo(-9.5, -42).close().extrude(2 * X).translate((-X, 0, 0))
    for q, r in (((-58, 23), 3.2), ((-65, 23), 3.2), ((-65, 6), 5), ((-58, 12), 5), ((-9.5, 9), 5), ((-9.5, 46), 4), ((-9.5, -42), 4)): h = rnd(h, *q, r)
    crown = cyl('y', (0, 11 - 60), 60, -57.5, -10).union(B(-X, X, -57.5, -10, -50, 5))           # the band sits on a gentle arch
    h = h.cut(B(-X - 1, X + 1, -57.5, -10, 0, 60).cut(crown).intersect(B(-30, 30, -57.5, -10, 0, 13)))
    hz = [-29., 33.]
    for z in hz: h = bolt_hole(h, 0, z)
    h = h.union(B(-2.9, 2.9, -1, 2, -12, 12))
    # plain stand-in controller, (x, z) outline in the leaned frame, underside at z = 0
    half = [(0, 62), (40, 63), (62, 58), (74, 40), (80, 5), (79, -28), (70, -42), (57, -36), (44, -8), (32, 0), (0, 0)]
    o = cq.Workplane('XZ').moveTo(0, 62).spline(half[1:9], includeCurrent=True).lineTo(32, 0.2).lineTo(0, 0.2).close().extrude(34).translate((0, -7.5, 0.4))
    g = o.union(o.mirror('YZ')).clean()
    try: g = g.faces('<Y or >Y').edges().fillet(5)
    except Exception as e_: print('  no fillet', e_)
    for x, z in ((-24, 18), (24, 18)): g = g.union(cyl('y', (x, z), 8.5, -50, -38))
    pad = tilt(g)
    R1 = 165.; R2 = 440.
    # stand-in headset: band and two cups, hung on the arch
    cy = -33.; top = 11.2
    band = cyl('y', (0, 0), 88, cy - 14, cy + 14).cut(cyl('y', (0, 0), 82, cy - 20, cy + 20)).intersect(B(-100, 100, -90, 20, 0, 100))
    band = band.union(B(82, 88, cy - 14, cy + 14, -75, .1)).union(B(-88, -82, cy - 14, cy + 14, -75, .1))
    cup = lambda k: cyl('x', (cy, -70), 42, *sorted((k * 60, k * 86))).edges().fillet(6)
    head = shift(band.union(cup(1)).union(cup(-1)), 0, 0, top - 82)
    s = Size(slug, posts=[one_post(-80, R2 + 80)])
    s.add('cradle', w, 'print-petg', '#3f6f8f', at=[[0, 0, 0], [0, 0, R1 / I]], fill=.4, lay='y')
    s.add('headset-hook', shift(h, 0, 0, R2), 'print-petg', '#3f6f8f', fill=.4, lay='y')
    s.add('controller', pad, 'bought', '#d5d7da', at=[[0, 0, 0], [0, 0, R1 / I]])
    s.add('headset', shift(head, 0, 0, R2), 'bought', '#3b3e44')
    hw(s, (B58, 6), (WASH, 6), ('charging-cable-usb-c', 2, 'USB-C charging cable, thin, 6 ft (use the charger you have)'))
    post = s.posts[0]
    # ways out: controller up then forward, headset up then forward
    free = 0
    for k in range(1, 7):
        up = min(k, 3) * 10; out = max(0, k - 3) * 30; m = shift(pad, 0, -out, up)
        free = max(free, vol(m.intersect(w)), vol(m.intersect(post)), vol(m.intersect(shift(w, 0, 0, R1))))
        q = shift(head, 0, -out, min(k, 3) * 6); free = max(free, vol(q.intersect(h)))
    # the biggest listed envelope, 178 mm wide, still clears the next thing up; plug and cable room
    cable = cyl('z', (12.7 - 2.6, 12.7), 2, -80, R2 + 80); side = vol(cable.intersect(post)) + vol(cable.intersect(w)) + vol(cable.intersect(shift(h, 0, 0, R2)))
    notch = cyl('y', (16., 51), 2, -60, 12); side += vol(notch.intersect(w)) + vol(notch.intersect(post))
    plug = tilt(B(-6, 6, -29, -21, 62.5, 62.5 + 40)); blocked = vol(plug.intersect(w)) + vol(plug.intersect(shift(pad, 0, 0, R1))) + vol(plug.intersect(shift(w, 0, 0, R1)))
    gap = bb(shift(head, 0, 0, R2))[4] - bb(shift(pad, 0, 0, R1))[5]
    arm = 38 / I; root = bending(1, arm, 2 * X / I, 16 / I)['stress_psi']
    hroot = bending(1, 27 / I, 2 * X / I, 20 / I)['stress_psi']
    tests = dict(bolts_reach_slot=front_bolts(w, zs) and front_bolts(h, hz), hex_key_reaches=key_reaches([(0, z) for z in zs], [w]) and key_reaches([(0, z) for z in hz], [h]),
                 things_lift_out=free < 1e-2, cable_path_clear=side < 1e-3, plug_room_clear=blocked < 1e-3)
    z = s.finish(numbers=dict(controllers=2, lean_deg=A, saddle_width_in=round(2 * X / I, 2), ledge_depth_in=round(D / I, 2), lip_in=round(LIP / I, 2), lip_width_at_top_in=round(24 / I, 2), stick_to_lip_mm=3.5,
        stand_in_controller_mm=[160, 105, 46], gap_between_grips_assumed_mm=64, gap_each_side_of_saddle_mm=12, cradle_spacing_in=round(R1 / I, 2),
        plug_room_above_controller_in=round(40 / I, 2), headset_gap_above_controller_in=round(gap / I, 2), headband_room_in=round((57.5 - 10) / I, 2),
        cable_up_to_mm=4, bolt_spacing_in=round((zs[1] - zs[0]) / I, 2), hook_bolt_spacing_in=round((hz[1] - hz[0]) / I, 2), bolt_past_post_face_in=STICK,
        load_assumed_lb_each=1.0, cradle_root_stress_psi=root, hook_root_stress_psi=hroot, top_bolt_pull_lb=bolt_pull(1, 60 / I, (zs[1] - zs[0]) / I)), tests=tests)
    catalog(slug, 'Controller dock', 'everyday', 'Two game controllers and a headset on one post, with charging cables tucked in the side slot.', 'Player two, your seat is ready.',
            '3D printed PETG', '3D printed, each piece on its side', {'one': z}, NOTE +
            'Three pieces bolt to the front slot of one post, two bolts each: two cradles that are the same print, and a headset hook. Set them at any height. The picture has the cradles 6.5 in apart and the hook 10.8 in above the upper one. '
            'A controller stands on a 1.6 in wide saddle, one grip on each side of it, and leans back 25 degrees. Lift it up a little and forward. '
            'The common pads have the charging socket in the middle of the top edge, so leave the cable end there. Press the cable into either side slot of the post, bring it out at the notch in the side of the cradle, and over to the plug. '
            'The side slot is used because the bolts block the front one. The slot takes a cable up to about 4 mm thick, not the plug, so press it in from the side. It must have no other bolts in the way: on a post shared with a shelf, use the free side. '
            'Sizes used, wide x tall x thick: PlayStation 5 DualSense 160 x 106 x 66 mm (Sony figures at hd-report.com), Switch Pro Controller 152 x 106 x 60 mm, 246 g (Nintendo), Xbox 178 x 140 x 69 mm (dimensions.com, which looks like it is rounded up). '
            'The gap between the grips, 64 mm, and the body thickness of 34 mm at the bottom edge are our estimates. The ledge takes up to 48 mm. The lip is only 0.94 in wide at the top so it sits between the thumbsticks. Measure your pad between the grips first: it needs 42 mm or more. '
            'The headset hook has 1.9 in of room for the band. Load assumed: 1 lb on each piece. Leave 4 in clear each side of the post. Print each piece on its side so the layers run along the arm. Grams are at 40 percent fill.')


REM_ROKU, REM_SAM, REM_TEXT = (42, 20, 140), (36, 13, 165), 'Roku voice remote 42 x 20 x 140 mm (B&H). The slim Samsung remote, 36 x 13 x 165 mm, is our estimate. '
PARTS = {'remote-dock': remote_dock, 'controller-dock': controller_dock}
if __name__ == '__main__': main(PARTS)
