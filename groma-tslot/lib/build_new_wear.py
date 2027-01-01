# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Everyday mounts for things you wear: a watch winder. The watch bar and sunglasses rail are in build_store.py.
Usage: python -I build_new_wear.py [--shots <folder>] [slug ...]
Millimetres. One post each: front face y = 0, part at y < 0. Frames follow NEW-PARTS.md."""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *

B38 = 'bolt-1/4-20x3/8+nut'
VELVET = ('velvet-sheet-adhesive', 1, 'Self-adhesive velvet or felt sheet, about 8 x 12 in, under 1 mm thick')
BLACK, SOFT, STEEL, GLASS = '#2b2f36', '#6b5344', '#b4b9bf', '#4a4f57'
S = lambda a: math.sin(math.radians(a))
C = lambda a: math.cos(math.radians(a))


def lean(w, a, D):
    """Local frame of a front plate that leans back by a degrees. Local x across, y up the plate, z out of its front.
    z = 0 is the plate's back face, and y = 0 is the fold at (y, z) = (-D, 0)."""
    return shift(w.rotate((0, 0, 0), (1, 0, 0), 90 - a), 0, -D, 0)


def oval(h, d, x0, x1, y=0., z=0.):
    """Stadium section h tall (y) and d thick (z), run along x."""
    e = h / 2 - d / 2
    return cyl('x', (y - e, z), d / 2, x0, x1).union(cyl('x', (y + e, z), d / 2, x0, x1)).union(B(x0, x1, y - e, y + e, z - d / 2, z + d / 2))


def loop_len(h, d): return 2 * (h - d) + math.pi * d


def bracket(a, D, top, half, neck, drop, th):
    """One sheet: flange down the post, shelf forward, plate up and leaning back. Returns solid, flat length."""
    w, fl, _ = fold([(0, -drop), (0, 0), (-D, 0), (-D + top * S(a), top * C(a))], th, 'YZ', -half, half)
    fl_keep = B(-neck, neck, -6, 1, -drop - 1, 1).union(B(-half, half, -D - 60, -6, -30, top + 30)).union(B(-neck, neck, -7, 1, -30, 2))
    w = w.intersect(fl_keep)
    corners = B(-neck, neck, -6, 1, -drop, -drop + 14).cut(B(-neck, neck, -6, 1, -drop, -drop + 15).edges('|Y and <Z').fillet(12))
    return w.cut(corners), fl


def key_clear(s, zs, skip=('bracket', 'frame', 'strip'), r=5.8):
    """A straight 6 in key path, as wide as the bolt head, in front of every bolt touches nothing but the plate it clamps."""
    its = [w for n, w, c in s.pose() if n.split('#')[0] not in skip] + [d['w'].cut(B(-300, 300, -4, 1, -500, 500)) for d in s.p if d['name'] in skip]
    return all(vol(w.intersect(cyl('y', (0, z), r, -160, -4))) < 1e-3 for z in zs for w in its)


# ---------- watch winder ----------
def watch_winder():
    slug, A, D, TH = 'watch-winder', 25, 95., A09
    HX, U, L = 56., 54., 104.                                      # head spacing from the middle, shaft height up the plate, plate length
    s = Size(slug, posts=[one_post(-110, 150)])
    zs = [-18, -18 - 2 * I]
    br, fl = bracket(A, D, L, 112, 32, 82, TH)
    trim = lean(B(-112, 112, -30, L, -4, 9).edges('|Z and >Y').fillet(10), A, D)
    br = br.intersect(trim.union(B(-112, 112, -D + 8, 1, -100, 8)).union(B(-112, 112, -D - 6, -D + 9, -10, 6)))
    for z in zs: br = br.cut(cyl('y', (0, z), 3.56, -8, 2))
    B0 = U - 8                                                      # middle of the motor body: the shaft sits 8 mm above it
    for x in (-HX, HX):
        br = br.cut(lean(cyl('z', (x, U), 6, -2, 9), A, D))
        for e in (-17.5, 17.5): br = br.cut(lean(cyl('z', (x + e, B0), 2.2, -2, 9), A, D))
    for x in (-100, 100): br = br.cut(cyl('z', (x, -14), 1.7, -9, 3))
    s.add('frame', br, 'al5052-0.09', BLACK, blank=(224, fl), bends=2)
    at2 = [[0, 0, 0], [round(2 * HX / I, 5), 0, 0]]
    def put(w, up=0.): return lean(shift(w, -HX, U, TH + up), A, D)      # local z = 0 on the front of the plate, shaft at x = y = 0
    # collar: holds the bearing, clamped by the motor's own two screws
    col = cyl('z', (0, 0), 25, 0, 10).edges('>Z').chamfer(1).cut(cyl('z', (0, 0), 14.5, -1, 11)).cut(cyl('z', (0, 0), 21.05, 3.6, 11)).cut(cyl('z', (0, 0), 19, 3, 11))
    for e in (-17.5, 17.5):
        cone = cq.Workplane('XY').circle(2.2).workplane(offset=2.2).circle(4.4).loft().translate((e, -8, .8))
        col = col.cut(cyl('z', (e, -8), 2.2, -1, 4)).cut(cone).cut(cyl('z', (e, -8), 4.4, 3, 3.61))
    s.add('collar', put(col), 'print-petg', BLACK, at=at2, fill=1)
    brg = cyl('z', (0, 0), 21, 3.6, 10.6).cut(cyl('z', (0, 0), 15, 3, 11))
    s.add('bearing-stand-in', put(brg), 'bought', '#c8ccd0', at=at2)
    mot = cyl('z', (0, -8), 14, -TH - 20, -TH - .05).union(B(-8.75, 8.75, -25, -8, -TH - 20, -TH - .05))
    ears = B(-17.5, 17.5, -11.5, -4.5, -TH - 1.05, -TH - .05)
    for e in (-17.5, 17.5): ears = ears.union(cyl('z', (e, -8), 3.5, -TH - 1.05, -TH - .05))
    mot = mot.union(ears).union(cyl('z', (0, 0), 4.5, -TH - .05, -TH + 1.2).cut(cyl('z', (0, 0), 2.6, -TH, 5)))
    for e in (-17.5, 17.5): mot = mot.cut(cyl('z', (e, -8), 2.1, -TH - 3, 0))
    sh = cyl('z', (0, 0), 2.5, -TH + .05, 8 - TH + 2)
    sh = sh.intersect(B(-1.5, 1.5, -5, 5, -TH + 3, 20).union(cyl('z', (0, 0), 3, -5, -TH + 3.2)))
    s.add('motor-stand-in', put(mot), 'bought', '#9aa3a8', at=at2)
    # turning cup: tip on the shaft flats, spigot in the bearing, a drum with one wide slot
    R, F0, HT = 47., 14.4, 42.
    cup = cyl('z', (0, 0), R, F0, F0 + HT).edges('<Z').chamfer(2.5).edges('>Z').fillet(1.5)
    hub = cyl('z', (0, 0), 22, 11.4, F0).union(cyl('z', (0, 0), 17, 10.65, 12)).union(cyl('z', (0, 0), 14.9, 3.7, 12)).union(cyl('z', (0, 0), 13, 1.4, 4))
    fl0 = F0 + 4; seat = fl0 + 10; CW = 51.
    slot = B(-26, 26, -60, 60, fl0, 99).intersect(cyl('z', (0, 0), 44.4, fl0, 99))
    ledge = B(-26, 26, -60, 60, fl0, seat).cut(B(-21, 21, -60, 60, 0, 99)).intersect(cyl('z', (0, 0), 44.4, 0, 99))
    cup = cup.cut(slot).union(ledge)
    bore = cyl('z', (0, 0), 2.6, 1, 11.5).intersect(B(-1.6, 1.6, -9, 9, 0, 12)).union(cyl('z', (0, 0), 2.8, 1, 2.2)).union(cyl('z', (0, 0), 5, 0, 1.9))
    hub = hub.cut(bore)
    for a3 in (90, 210, 330):                                      # three screws from inside the cup, down into the hub
        q = (10 * C(a3), 10 * S(a3))
        cup = cup.cut(cyl('z', q, 1.7, 0, 30)).cut(cq.Workplane('XY').circle(1.7).workplane(offset=1.8).circle(3.4).loft().translate((*q, fl0 - 1.79)))
        hub = hub.cut(cyl('z', q, 1.3, F0 - 8, F0 + 1))
    ax = [0, -C(A), S(A)]; P = [-HX, -D + U * S(A), U * C(A)]
    mv = dict(axis=[round(v, 6) for v in ax], about=[round(v / I, 5) for v in P], **{'from': 0, 'to': 360})
    s.add('motor-shaft-stand-in', put(sh), 'bought', '#c8ccd0', at=at2, moves=dict(mv))
    s.add('hub', put(hub), 'print-petg', BLACK, at=at2, fill=1, moves=dict(mv))
    s.add('cup', put(cup), 'print-petg', '#efe9dc', at=at2, fill=.25, moves=dict(mv))
    # cushion: a springy C, open at the back where the clasp sits
    ch, cd, wl = 66., 44., 2.
    zc = seat + cd / 2 + .3
    cu = oval(ch, cd, -CW / 2, CW / 2, 0, zc).cut(oval(ch - 2 * wl, cd - 2 * wl, -30, 30, 0, zc)).cut(B(-30, 30, -13, 13, seat - 1, zc - 5))
    s.add('cushion', put(cu), 'print-petg', SOFT, at=at2, fill=1, moves=dict(mv), lay='y')
    d = 1.; band = oval(ch + 6, cd + 6, -10, 10, 0, zc).cut(oval(ch + d, cd + d, -11, 11, 0, zc))
    zt = zc + cd / 2 + d / 2
    case = cyl('z', (0, 0), 21, zt, zt + 11).edges('>Z').chamfer(1.5).union(cyl('x', (0, zt + 5), 3, 20, 24))
    wt = band.union(case).union(B(-10, 10, -18, 18, zc - cd / 2 - 8, zc - cd / 2 - 2))
    s.add('watch', put(wt), 'bought', STEEL, at=at2, moves=dict(mv))
    # cover
    def sec(o, x0, x1):
        yb = -6.5 - o; k = S(A) / C(A); zt_ = 97 - o
        fr = lambda z: -D + z * k + .4 / C(A)
        return slab([(yb, .3), (yb, 78 - o), (yb - 19, zt_), (fr(zt_), zt_), (fr(7), 7), (fr(.3) + 6, .3)], 'YZ', x0, x1)
    cv = sec(0, -111, 111).cut(slab([(-6.5 - 2.4, -5), (-6.5 - 2.4, 77.), (-26.5, 94.6), (-300, 94.6), (-300, -5)], 'YZ', -108.6, 108.6))
    for x in (-1, 1):
        bx = sorted((x * 95, x * 109)); cv = cv.union(B(*bx, -20, -8, .3, 14)).cut(cyl('z', (x * 100, -14), 1.3, 0, 12))
    cv = cv.cut(B(34, 46, -10, 0, 0, 8))
    s.add('cover', cv, 'print-petg', '#efe9dc', fill=.8, lay='x')
    elec = [('esp32', B(-92, -36, -56, -26, 1, 16)), ('uln-a', B(-28, 8, -56, -22, 1, 18)), ('uln-b', B(14, 50, -56, -22, 1, 18))]
    ins = s.pose(); room = max(vol(w.intersect(b)) for n, w, c in ins for _, b in elec)
    # lift the watch and cushion straight out
    out = 0; cw = cu.union(wt)
    for k in (2, 10, 25, 45): out = max(out, vol(shift(cw, 0, 0, k).intersect(cup)))
    # numbers
    HALF = 64 * 63.68395; rpm = 60 / (HALF * .0018); each = 8; day = 48
    tpd = {f'{n}_each_way': n * 2 * day for n in (7, 8, 9)}
    run = each * 2 * HALF * .0018
    off = .012; tq = .2 * 9.81 * off * C(A) * 1000
    hw(s, (B38, 2), ('stepper-28byj-48-5v', 2, '28BYJ-48 5 V geared stepper motor with ULN2003 driver board'), ('controller-esp32', 1, 'ESP32 development board with USB'),
       ('usb-supply-5v', 1, '5 V 2 A USB power supply and cable'), ('bearing-6806', 2, '6806ZZ thin ball bearing, 30 x 42 x 7 mm'), ('screw-m4x12-flat', 4, 'M4 x 12 mm flat head screw'),
       ('screw-m3x10-flat', 6, 'M3 x 10 mm flat head screw for plastic'), ('nut-m4-lock', 4, 'M4 nylon lock nut'), ('screw-m3x8-pan', 2, 'M3 x 8 mm pan head screw for plastic'), ('tape-foam-double-sided', 3, 'Double-sided foam tape, about 1 x 2 in'), VELVET)
    lb = 1.9 + 2 * .44; arm = 4.2
    z = s.finish(steps=tuple(k / 8 for k in range(9)), numbers=dict(watches_held=2, tilt_deg=A, turning_circle_mm=2 * R, gap_between_cups_mm=2 * HX - 2 * R,
        rpm=round(rpm, 1), half_steps_a_turn=round(HALF), turns_each_way_every_30_min=each, turns_a_day=each * 2 * day, choices_turns_a_day=tpd, run_seconds_each_half_hour=round(run),
        percent_of_day_running=round(run / 18, 1), pull_of_gravity_kept_at_this_tilt=round(C(A), 2), torque_needed_mNm=round(tq, 1), motor_torque_mNm=29.4, torque_margin=round(29.4 / tq, 1),
        torque_assumes='200 g watch, 12 mm off centre', shaft_grip_mm=round(8 - TH - 2.2, 1), cushion_around_in=round(loop_len(ch, cd) / I, 2), cushion_squeezed_in=round((loop_len(ch, cd) - 22) / I, 2),
        clasp_room_mm=10, load_lb=round(lb, 1), root=bending(lb, arm, 64 / I, .09), root_with_10_lb_tug=bending(10, arm, 64 / I, .09), top_bolt_pull_lb=bolt_pull(lb, arm, 2), electronics_overlap_mm3=round(room, 2)),
        tests=dict(bolts_reach_slot=front_bolts(br, zs), key_path_clear=key_clear(s, zs), electronics_fit=room < .01, watch_lifts_out=out < .01, turns_in_range=650 <= each * 2 * day <= 900, torque_ok=29.4 > 1.2 * tq))
    (ROOT / 'parts' / slug / f'{slug}.ino').write_text(INO, encoding='utf8')
    catalog(slug, 'Watch winder', 'everyday', 'Two turning cups keep two automatic watches wound, from a 5 V USB supply.', 'Keeps ticking on your days off.',
            '5052 aluminum, 0.090 in, with printed cups, cushions and cover', 'one laser cut piece, 2 bends, spray painted at home; the rest printed', {'one': z},
            NOTE + 'Bolts to the front slot of one post, with both bolts under the shelf where a hex key goes straight in. '
            'Each cup sits on a hub, held by three screws reached from inside the cup. The hub is turned by a 28BYJ-48 geared stepper motor and runs on a 30 x 42 x 7 mm ball bearing, so the small motor shaft does not carry the weight. '
            'Motor sizes used: body 28 mm wide and 20 mm deep, shaft 5 mm with 3 mm flats and 8 mm long (protosupplies.com). The 35 mm hole spacing and 8 mm shaft offset are the usual figures for this motor; we could not read them off a drawing, so measure yours. Torque is 300 gf cm (maker data sheet). '
            'The program parts/watch-winder/watch-winder.ino runs on the ESP32 board: every 30 minutes each head makes 8 turns one way and 8 back, one head after the other, then rests with the motors off. '
            'That is 768 turns a day. Change one number for 672 or 864. Most automatics want 650 to 900 a day. This program winds both ways; a watch that winds one way only gets about half, so look yours up and set ONE_WAY if needed. The program has not been run on a real board. '
            'To load: squeeze the cushion, slip it through the closed bracelet with the opening at the clasp, and drop it into the cup with the dial facing out. The cups lean back 25 degrees, so gravity holds the cushion in. '
            'The bare cushion is 7.1 in around and is meant to squeeze to about 6.3 in; that squeeze is worked out, not tested. For a loose bracelet, wrap it in foam. For a small one, print it smaller. '
            'The rest of the parts list goes under the cover: tape the three boards to the shelf and run the USB cable out through the notch. Print each cup on its flat back and each hub on its flange. Put velvet on the cushion and in the slot. Cover the live pins of the boards so they do not touch the metal. Plastic share: collars, hubs and cushions solid, cover 80%, cups 25%.',
            'Turning parts: keep hair, cords and small fingers away. Use a 5 V USB supply only, no mains wiring. Keep the boards off the bare metal. Not for hand-wound or quartz watches.')


INO = r'''// SPDX-License-Identifier: CERN-OHL-S-2.0
// Watch winder: two 28BYJ-48 (5 V) motors through ULN2003 boards from an ESP32 dev board.
// Not yet run on a real board.
//
// WIRES   Left board  IN1..IN4 -> GPIO 25, 26, 27, 33
//         Right board IN1..IN4 -> GPIO 16, 17, 18, 19
//         Both boards + -> 5V (VIN), - -> GND, shared with the ESP32
//
// Turns a day = 2 x TURNS x 48 when ONE_WAY is 0.   7 -> 672   8 -> 768   9 -> 864
// With ONE_WAY at 1 or -1 all turns go one way, same total.

const int TURNS = 8;                       // each way, every half hour
const int ONE_WAY[2] = {0, 0};             // left, right head: 0 both ways, 1 or -1 one way only
const uint32_t CYCLE_MS = 30UL * 60UL * 1000UL;
const uint32_t STEP_US = 1800;             // about 8 turns a minute. Raise it if a motor stalls
const long HALF_STEPS = 4076;              // one turn: 64 x 63.684

const int COIL[2][4] = {{25, 26, 27, 33}, {16, 17, 18, 19}};
const uint8_t PHASE[8] = {1, 3, 2, 6, 4, 12, 8, 9};
uint8_t phase[2] = {0, 0};

void coils(int m, uint8_t bits) { for (int i = 0; i < 4; i++) digitalWrite(COIL[m][i], (bits >> i) & 1); }

void turn(int m, int dir, int turns) {
  for (long n = 0; n < HALF_STEPS * turns; n++) {
    phase[m] = (phase[m] + (dir > 0 ? 1 : 7)) & 7;
    coils(m, PHASE[phase[m]]);
    // start gently: the first 200 half steps run slower
    delayMicroseconds(STEP_US + (n < 200 ? (200 - n) * 10 : 0));
    if ((n & 255) == 0) yield();
  }
  coils(m, 0);                             // rest with the motor off and cool
}

void setup() {
  for (int m = 0; m < 2; m++) for (int i = 0; i < 4; i++) { pinMode(COIL[m][i], OUTPUT); digitalWrite(COIL[m][i], LOW); }
}

void loop() {
  uint32_t start = millis();
  for (int m = 0; m < 2; m++) {
    int d = ONE_WAY[m];
    turn(m, d ? d : 1, TURNS);
    delay(2000);
    turn(m, d ? d : -1, TURNS);
    delay(2000);
  }
  while (millis() - start < CYCLE_MS) delay(100);
}
'''


PARTS = {'watch-winder': watch_winder}
if __name__ == '__main__': main(PARTS)
