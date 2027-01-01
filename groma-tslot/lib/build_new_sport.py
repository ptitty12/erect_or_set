# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Ball ladder, and the bat and knob cup that build_store.py uses for its bat rack.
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
    main({'ball-ladder': ball_ladder})
