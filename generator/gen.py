# One generator for the four shelving variants. Run:  python -I gen.py <D|A|B|C> <root>/project [model|try|costs|all]
# It writes Partdown files (and the two tabs) into the project folder given. It reads nothing from the handoff pack.
import sys, os, json, glob, math, random

V = sys.argv[1]
P = sys.argv[2].replace('\\', '/').rstrip('/') + '/'
WHAT = sys.argv[3] if len(sys.argv) > 3 else 'model'
TITLE = {'D': 'Shelving D: showpiece', 'A': 'Shelving A: bare bones', 'B': 'Shelving B: stands on its own', 'C': 'Shelving C: folded steel mix'}[V]
TSLOT = V != 'D'            # TNUTZ four-slot posts that stand on the floor
OFF = 0.7                   # post back face off the wall (A, B, C)
FRONT = OFF + 1
FB = 14.25                  # B: length of the floor bars, in
written = set()


def w(n, s):
    open(P + n + '.txt', 'w', newline='\n').write(s.strip('\n') + '\n')
    written.add(n + '.txt')


g = lambda v: f'{round(v, 4):g}'
AL = '#bfc4c8'; SH = '#d6d9db'; ZN = '#9fa5aa'; GV = '#aeb4b6'; PLYC = '#d8b98c'; BIRCH = '#e0c79c'
A6063 = 'material "6063 aluminum" (density: 0.0975 lb/in3, modulus: 10000000 psi, yield: 25000 psi, ultimate: 30000 psi)'
A5052 = 'material "5052 aluminum" (density: 0.097 lb/in3, modulus: 10200000 psi, yield: 28000 psi, ultimate: 33000 psi)'
GALV = 'material "Galvanized steel" (density: 0.284 lb/in3, modulus: 29000000 psi, yield: 33000 psi, ultimate: 45000 psi)'
STEEL = 'material "zinc-plated steel" (density: 7850 kg/m3, modulus: 29000000 psi, yield: 36000 psi, ultimate: 58000 psi)'
PLY = 'material "Sanded plywood" (density: 34 lb/ft3, modulus: 1200000 psi, yield: 3000 psi, ultimate: 4500 psi)'
BIR = 'material "Birch butcher block" (density: 42 lb/ft3, modulus: 1500000 psi, yield: 5000 psi, ultimate: 8000 psi)'
BAR_NAME = '1 in T-slot bar, 10 series, four slots, clear finish, {length:inch} in long (TNUTZ EX-1010 or equal)' if TSLOT else '1 in T-slot bar, 10 series, one smooth face, clear finish, {length:inch} in long (80/20 1003 or equal)'


# ---------------------------------------------------------------- the bar's cross-section
def slots(y, four):
    pts = [(.51, -.128), (.51, .128), (.413, .128), (.413, .292), (.355, .292), (.17, .118), (.17, -.118), (.355, -.292), (.413, -.292), (.413, -.128)]
    f = lambda q: 'polygon([' + ', '.join(f'[{a:g} inch, {b:g} inch]' for a, b in q) + '])'
    r = [(a, b + y) for a, b in pts]; l = [(-a, b + y) for a, b in pts]; k = [(-b, a + y) for a, b in pts]
    h = [(b, -a + y) for a, b in (pts if four else pts[3:9])]
    return f(r), f(l), f(k), f(h)


def section(y, four):
    r, l, k, h = slots(y, four)
    why = ('  // why: four open slots, so arms, plates and shelves can bolt on from any side' if four else
           '  // why: the smooth face looks into the room, and the slots are on the other three')
    return f'''  // rough: a plain T-slot shape that matches the maker's weight per inch, not their drawing. Its slots suit 1/4-20 hardware for 10 series
{why}
  sketch section on xy {{
    right_slot = {r}
    left_slot = {l}
    back_slot = {k}
    {'front_slot' if four else 'hollow'} = {h}
    core = circle(d: 0.2 inch, center: [0, {y:g} inch])
    outline = rect(1 inch, 1 inch, center: [0, {y:g} inch]) - right_slot - left_slot - back_slot - {'front_slot' if four else 'hollow'} - core
  }}'''


# ---------------------------------------------------------------- parts
def parts():
    if not TSLOT:
        w('post.part', f'''
partdown 3
part "Wall post" {{
  {A6063}
  color "{AL}"
  bought
  designation "1 in T-slot post, 10 series, one smooth face, clear finish, {{length:inch}} in long (80/20 1003 or equal)"

  param length = 78 inch in 12..96 inch "Length"
  // why: many screws share the pull, so no single one holds the shelves up
  param screws: count = 6 in 2..10 "Wall screws"
  param inset = 2 inch in 1..6 inch "End screws from the ends"

{section(-.5, False)}
  post = extrude(section, length)
  // Straight through the middle and into the stud
  screw_holes = hole(post.front, at: row(from: [0, inset], to: [0, length - inset], count: screws), d: 0.27 inch)
  frame foot = place(origin: [0, 0, 0], z: [0, 0, 1])
  frame seats = axis(screw_holes, at: post.front)
}}''')
    else:
        def post(name, title, ties, length):
            hs = ['tie_low', 'tie_high'][:ties]
            pr = {0: '', 1: '  // why: one small screw only stops the post tipping. The floor carries the weight\n  param tie_low = 15 inch in 4..90 inch "Tie screw, from the foot"\n',
                  2: '  // why: these two small screws only stop the post tipping. The floor carries the weight\n  param tie_low = 35 inch in 4..90 inch "Low tie screw, from the foot"\n  param tie_high = 75 inch in 4..95 inch "High tie screw, from the foot"\n'}[ties]
            cut = ''
            if ties:
                cut = ('  // why: drilled straight through the middle, front to back, for the tie screws\n  sketch tie_plan on xz { ties = ' + ' + '.join(f'circle(d: 0.2 inch, center: [0, {h}])' for h in hs) + ' }\n  tie_holes = cut(tie_plan)\n')
                for i, h in enumerate(hs):
                    cut += f'  frame tie_{i + 1} = place(origin: [0, -0.5 inch, {h}], z: [0, -1, 0], x: [1, 0, 0])\n  frame back_{i + 1} = place(origin: [0, 0.5 inch, {h}], z: [0, 1, 0], x: [1, 0, 0])\n'
            w(name, f'''
partdown 3
part "{title}" {{
  {A6063}
  color "{AL}"
  bought
  designation "1 in T-slot post, 10 series, four slots, clear finish, {{length:inch}} in long (TNUTZ EX-1010 or equal)"

  // why: it stands on the floor, so the floor carries the shelves and the wall only steadies it
  param length = {length} inch in 12..96 inch "Length"
{pr}
{section(0, True)}
  post = extrude(section, length)
{cut}  frame foot = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
        if V == 'B':
            post('post.part', 'Floor post', 0, 80.75)
        else:
            post('post.part', 'Floor post', 2, 81.5)
            post('short_post.part', 'Post under the TV', 1, 24.5)
    w('bar.part', f'''
partdown 3
part "{'T-slot bar' if TSLOT else 'Desk bar'}" {{
  {A6063}
  color "{AL}"
  bought
  designation "{BAR_NAME}"

  // {'Cut to length by the seller. The same bar makes arms, legs and rails' if TSLOT else "The same bar as the wall posts, cut short for the desk's legs and rails"}
  param length = {11 if TSLOT else 26.5} inch in 2..96 inch "Length"

{section(0, TSLOT)}
  bar = extrude(section, length)
  frame foot = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
    # ---- folded shelves that bolt to the sides of the posts (D in aluminum, C in galvanized steel)
    if V in 'DCB':
        steel = V == 'C'
        MAT = GALV if steel else A5052
        COL = GV if steel else SH
        s_panel, s_slim = (0.048, 0.048) if steel else (0.09, 0.08)
        slot = 0.5 if V == 'D' else OFF + 0.5
        why_sheet = ('thin galvanized steel is the cheap option. It is about three times as stiff as aluminum, but nobody has load tested this size' if steel
                     else 'thinner metal bent too far and was weak at the front corners in the load test')
        HEAD = lambda title, ends, why, sheet: f'''
partdown 3
part "{title}" {{
  {MAT}
  color "{COL}"
  made by laser then bend
  or made by shear then bend

  // why: leaves a hair of room between two posts 32 in apart
  param width = 30.88 inch in 14..40 inch "Width"
  param depth = 12 inch in 6..16 inch "Depth"
  // why: {why}
  param ends = {ends} inch in 2.5..9 inch "Height of the ends"
  // why: {why_sheet}
  param sheet = {sheet} inch in 0.04..0.13 inch "Metal thickness"
  // why: without these folds the shelf would sag. They do most of the work
  param lip = 1 inch in 0.6..1.5 inch "Front and back folds"
  // why: the bolt holes must meet the slot in the side of the post, and this is how far that slot is from the wall
  param slot = {g(slot)} inch in 0.4..2 inch "Bolt holes from the wall"
  // Room behind the shelf for cables
  let gap = 0.12 inch
'''

        def shelf(name, title, ends, why, ang, extra, trim, holes, sheet):
            hl = ', '.join(f'[0, -slot, {h}]' for h in holes)
            w(name, HEAD(title, ends, why, sheet) + f"""
  // Four folds in one flat sheet, with small notches where they meet, so a shop can cut and bend it as drawn
  // rough: the inside radius of the bends. The shop may use its own
  let bend = {g(max(sheet, 0.06))} inch
  let notch = 0.18 inch
  sketch deck_plan on xy(-sheet) {{ deck = rect(width, depth - gap, center: [0, -(depth + gap) / 2]) }}
  deck = extrude(deck_plan, sheet)
  // why: these corners can be at head height over the desk, so they're rounded
  front = flange(deck.front, lip, angle: -90 deg, radius: bend, flush: true, inset: notch, corner: 0.5 inch)
  back = flange(deck.back, lip, angle: -90 deg, radius: bend, flush: true, inset: notch)
  left_end = flange(deck.left, ends{extra}, angle: {ang} deg, radius: bend, flush: true, inset: notch, wider: notch)
  right_end = flange(deck.right, ends{extra}, angle: {ang} deg, radius: bend, flush: true, inset: notch, wider: notch)
{trim}
  // These line up with the slot in the side of each post
  left_holes = hole(left_end.end, at: [{hl}], d: 0.28 inch, depth: sheet)
  right_holes = hole(right_end.end, at: [{hl}], d: 0.28 inch, depth: sheet)

  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
  frame left_bolts = axis(left_holes, at: left_end.end)
  frame right_bolts = axis(right_holes, at: right_end.end)
}}""")
        PANEL = ("""  // why: the side panels are full height at the wall and slope down to a low, rounded nose, so the shelf looks lighter and its front corners sit low
  param nose = 1.5 inch in 0.8..3 inch "Panel height at the front"
  // why: the flat stretch at the wall keeps both bolts in full-height metal
  let heel = slot + 1.6 inch
  let r_top = 1.5 inch
  // why: these front corners can sit near eye level, so they're well rounded
  let r_nose = 0.75 inch
  let slope = atan((ends - nose) / (depth - heel))
  let t_top = r_top * tan(slope / 2)
  let t_nose = r_nose * tan((90 deg - slope) / 2)
  sketch taper_plan on yz { away = path([-heel + t_top, ends + 1 inch], line([-heel + t_top, ends]), arc([-heel - t_top * cos(slope), ends - t_top * sin(slope)], radius: r_top, way: ccw), line([-depth + t_nose * cos(slope), nose + t_nose * sin(slope)]), arc([-depth, nose - t_nose], radius: r_nose, way: ccw), line([-depth - 1 inch, nose - t_nose]), line([-depth - 1 inch, ends + 1 inch])) }
  taper = cut(taper_plan)""")
        shelf('panel_shelf.part', 'Side panel shelf', 6, "tall enough at the wall to hold a row of books in, and it spreads the bolts apart", 90, ' + sheet',
              PANEL, ['1 inch', 'ends - 1 inch'], s_panel)
        if V == 'B':
            shelf('pot_shelf.part', 'Pot shelf', 6, "the same ends as the side panel shelf, so the two can swap places on the posts", 90, ' + sheet',
                  PANEL + """
  // rough: the hole size is a guess. A 6 in nursery pot should drop in until its rim rests on the edge. Measure your pots before you order
  param pot = 5.5 inch in 3..6 inch "Pot holes"
  // why: the holes are spread so the metal between them and beside them is the same, about 3.6 in, with about 3.2 in left at the front and the back
  let pitch = (width - 3 * pot) / 4 + pot
  let mid = -(depth + gap) / 2
  // Have the shop deburr these edges: a pot rim rests on them, and so may a hand
  sketch pot_plan on xy { rings = circle(d: pot, center: [-pitch, mid]) + circle(d: pot, center: [0, mid]) + circle(d: pot, center: [pitch, mid]) }
  pots = cut(pot_plan)""", ['1 inch', 'ends - 1 inch'], s_panel)
        if V != 'B':
            shelf('slim_shelf.part', 'Slim shelf', 3.2, "the ends fold down out of sight, and this is how far apart they can set the bolts", -90, '',
              """  // The ends are only deep at the wall, so from the room you see a thin edge
  let heel = slot + 2.7 inch
  sketch heel_plan on yz { away = path([-heel, -2 * ends], line([-heel, -lip - 0.9 inch]), arc([-heel - 0.9 inch, -lip], radius: 0.9 inch, way: ccw), line([-2 * depth, -lip]), line([-2 * depth, -2 * ends])) }
  heels = cut(heel_plan)
  // why: rounds the front corners of the ends, which can be at head height
  let r = 0.5 inch
  sketch right_nose on yz(width / 2) { corner = rect(2 * r, 2 * r, center: [-depth, -lip]) - circle(r: r, center: [-depth + r, -lip + r]) - rect(2 * r, 4 * r, center: [-depth + 2 * r, -lip]) - rect(4 * r, 2 * r, center: [-depth, -lip + 2 * r]) }
  sketch left_nose on yz(-width / 2) { corner = rect(2 * r, 2 * r, center: [-depth, -lip]) - circle(r: r, center: [-depth + r, -lip + r]) - rect(2 * r, 4 * r, center: [-depth + 2 * r, -lip]) - rect(4 * r, 2 * r, center: [-depth, -lip + 2 * r]) }
  right_soft = cut(right_nose, 0.15 inch, both: true)
  left_soft = cut(left_nose, 0.15 inch, both: true)""", ['-0.75 inch', '-ends + 0.55 inch'], s_slim)
    # ---- flush folded trays (B in aluminum, C in galvanized steel)
    if V == 'C':
        steel = True
        notch_b = False
        w('tray.part', f'''
partdown 3
part "Flush tray" {{
  {GALV if steel else A5052}
  color "{GV if steel else SH}"
  made by laser then bend
  or made by shear then bend

  // why: it drops between two arms with a hair of room, so its top sits level with theirs
  param width = 30.9 inch in 14..40 inch "Width"
  param depth = {11.7 if steel else 12.4} inch in 6..16 inch "Depth"
  // rough: nobody has load tested a tray this thin and this wide. The four folds do most of the work
  param sheet = {0.048 if steel else 0.063} inch in 0.04..0.13 inch "Metal thickness"
  // why: 1 in folds reach the middle of the arm's side slot
  param lip = 1 inch in 0.8..1.5 inch "Folded edges"
  // Room behind the tray for cables
  param back = 0.3 inch in 0.1..2 inch "Gap at the wall"
  // why: the end folds bolt into the arms' side slots, which start this far from the wall
  param reach = {g(FRONT)} inch in 1..3 inch "Arms start from the wall"
{"""  // why: the flat plate that joins the arm on the left to its post sticks out here, so this corner is cut back to clear it and its bolt heads
  let plate_x = 0.45 inch
  let plate_y = reach + 2.2 inch
""" if notch_b else ''}
  // rough: the inside radius of the bends. The shop may use its own
  let bend = 0.06 inch
  let notch = 0.18 inch
  // why: a tray can be at head height over the desk, so the corners of its top are rounded like the fold below them
  let ease = 0.3 inch
  sketch deck_plan on xy(-sheet) {{ deck = rect(width, depth, center: [0, -back - depth / 2], corner: ease){' - rect(2 * plate_x, 2 * (plate_y - back), center: [-width / 2, -back])' if notch_b else ''} }}
  deck = extrude(deck_plan, sheet)
  // why: all four edges fold down, so the front shows a clean 1 in band and no sharp sheet edge
  front = flange(deck.front, lip, angle: -90 deg, radius: bend, flush: true, inset: notch, corner: 0.3 inch)
  rear = flange(deck.back, lip, angle: -90 deg, radius: bend, flush: true, inset: notch)
  left_end = flange(deck.left, lip, angle: -90 deg, radius: bend, flush: true, inset: notch)
  right_end = flange(deck.right, lip, angle: -90 deg, radius: bend, flush: true, inset: notch)
  // Two bolts at each end go through the fold into slide-in nuts in the arm's side slot
  left_holes = hole(left_end.end, at: [[0, -reach - {3.2 if notch_b else 2} inch, -0.5 inch], [0, -back - depth + 2 inch, -0.5 inch]], d: 0.28 inch, depth: sheet)
  right_holes = hole(right_end.end, at: [[0, -reach - 2 inch, -0.5 inch], [0, -back - depth + 2 inch, -0.5 inch]], d: 0.28 inch, depth: sheet)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
    if V == 'A':
        w('board.part', f'''
partdown 3
part "Shelf board" {{
  {PLY}
  color "{PLYC}"
  made by saw
  or made by cnc_router

  // why: 1/4 in shorter than the post spacing, so the hold-down bolt passes between two boards over each arm
  param width = 31.75 inch in 14..40 inch "Width"
  // why: two rows of these fit beside the desk top on one 4 ft sheet, and four rows on the other, so two sheets give both tops and all 16 boards
  param depth = 11.3 inch in 6..16 inch "Depth"
  param thick = 0.75 inch in 0.5..1 inch "Thickness"
  // rough: the store cuts these. Ask for the corners to be eased, or sand them
  sketch plan on xy {{ outline = rect(width, depth, corner: 0.25 inch) }}
  board = extrude(plan, thick)
  frame under = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
    if V == 'B':
        w('steel_shelf.part', '''
partdown 3
part "Bought steel shelf" {
  material "Painted steel" (density: 0.284 lb/in3, modulus: 29000000 psi, yield: 30000 psi, ultimate: 45000 psi)
  color "#f3f3f0"
  bought
  designation "IKEA BOAXEL shelf, metal, white, 80 x 40 cm (31 1/2 x 15 3/4 in)"

  // rough: a plain folded-rim shape from the listed size, not IKEA's drawing. Measure one before you trust the fit on the arms
  param width = 31.5 inch in 20..40 inch "Width"
  param depth = 15.75 inch in 10..20 inch "Depth"
  param thick = 0.75 inch in 0.5..1.5 inch "Rim height"
  sketch plan on xy { outline = rect(width, depth, corner: 0.2 inch) }
  box = extrude(plan, thick)
  hollow = shell(open: box.bottom, wall: 0.04 inch)
  frame under = place(origin: [0, 0, 0], z: [0, 0, 1])
}''')
        w('seam_strip.part', f'''
partdown 3
part "Seam strip" {{
  material "PETG"
  color "#d9dcdd"
  made by print(walls: 3, infill: 20)
  or made by print, material "PLA"

  // why: a bought shelf is 1/2 in narrower than the post spacing and only rests 1/4 in on each arm. This strip fills the gap, so a shelf can't slide off its arm, and its two bolts with wide washers hold the shelf edges down
  param long = 13 inch in 6..16 inch "Length"
  param wide = 0.46 inch in 0.3..0.6 inch "Width"
  // why: level with the top of the shelves, so the washers press on both shelf edges
  param tall = 0.75 inch in 0.5..1 inch "Height"
  sketch plan on xy {{ strip = rect(wide, long, center: [0, -long / 2], corner: 0.1 inch) }}
  strip = extrude(plan, tall)
  // rough: the two bolts and their wide washers are drawn on. They are 1/4-20 x 1 1/8 in bolts into slide-in nuts in the arm's top slot
  sketch washer_plan on xy(tall) {{ washers = circle(d: 1.25 inch, center: [0, -2 inch]) + circle(d: 1.25 inch, center: [0, -long + 2 inch]) }}
  washers = extrude(washer_plan, 0.06 inch)
  sketch head_plan on xy(tall + 0.06 inch) {{ heads = circle(d: 0.44 inch, center: [0, -2 inch]) + circle(d: 0.44 inch, center: [0, -long + 2 inch]) }}
  heads = extrude(head_plan, 0.13 inch)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
        w('bumper.part', '''
partdown 3
part "Wall bumper" {
  material "PETG"
  color "#d9dcdd"
  made by print(walls: 3, infill: 20)
  or made by print, material "TPU"

  // why: the post leans on the wall through this, so nothing is screwed in to carry weight. Stick a felt pad on its face
  param thick = 0.7 inch in 0.4..1.5 inch "Thickness"
  sketch plan on xy { pad = rect(1 inch, 2 inch, corner: 0.2 inch) }
  pad = extrude(plan, thick)
  // Two prongs grip the post's back slot
  sketch key_plan on pad.bottom { key = rect(0.24 inch, 1.6 inch) }
  key = extrude(key_plan, 0.08 inch)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}''')
        w('tether.part', f'''
partdown 3
part "Anti-tip tether" {{
  {STEEL}
  color "{ZN}"
  bought
  designation "Steel corner brace, 1 1/2 in, with a #10 x 2 1/2 in wood screw and a 1/4-20 x 1/2 in bolt"

  // why: it carries no shelf weight. It is meant to stop the wall of shelves tipping forward if someone pulls or climbs on it
  // rough: a typical hardware-store brace, not one maker's drawing. The post's top end is tapped 1/4-20 for its bolt
  let t = 0.08 inch
  sketch side on yz(-0.375 inch) {{ side = polygon([[0, 0], [-1.5 inch, 0], [-1.5 inch, t], [-t, t], [-t, 1.5 inch], [0, 1.5 inch]]) }}
  brace = extrude(side, 0.75 inch)
  sketch screw_plan on xz(t) {{ screw = circle(d: 0.36 inch, center: [0, 1 inch]) }}
  screw = extrude(screw_plan, 0.1 inch)
  sketch bolt_plan on xy(t) {{ bolt = circle(d: 0.44 inch, center: [0, -1.2 inch]) }}
  bolt = extrude(bolt_plan, 0.12 inch)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
    w('bolt.part', f'''
partdown 3
part "Bolt and slot nut" {{
  {STEEL}
  color "{ZN}"
  bought
  designation "1/4-20 x {{long:inch}} in flanged button head bolt with slide-in slot nut, 10 series"

  // rough: a typical bolt and nut, not the maker's drawing
  // why: 3/8 in for shelves and 1/2 in for the thicker brackets, so each fills its nut without touching the bottom of the slot
  param long = 0.375 inch in 0.25..1.5 inch "Bolt length"
  // why: thin metal needs a washer under the head, to spread the pressure
  param washer = 0.08 inch in 0.01..0.2 inch "Washer"
  // From the washer's underside to the inside of the slot
  param grip = 0.21 inch in 0.1..1 inch "Grip"
  param wide = 0.62 inch in 0.5..1.5 inch "Washer diameter"
  sketch half on xz {{ half = path([0, washer - long], line([0.12 inch, washer - long]), line([0.12 inch, 0]), line([wide / 2, 0]), line([wide / 2, washer]), line([0.22 inch, washer]), arc([0.1 inch, washer + 0.13 inch], radius: 0.2 inch, way: ccw), line([0, washer + 0.13 inch])) }}
  bolt = revolve(half, axis: y)
  sketch nut_plan on xz {{ nut = polygon([[-0.25 inch, -grip], [0.25 inch, -grip], [0.25 inch, -grip - 0.05 inch], [0.17 inch, -grip - 0.13 inch], [-0.17 inch, -grip - 0.13 inch], [-0.25 inch, -grip - 0.05 inch]]) }}
  nut = extrude(nut_plan, 0.6 inch, both: true)
  sketch key_plan on xy(washer + 0.13 inch) {{ key = ngon(6, across: 0.156 inch) }}
  key = cut(key_plan, depth: 0.08 inch)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
    if V == 'D':
        w('wall_screw.part', f'''
partdown 3
part "Wall screw" {{
  material "zinc-plated steel" (density: 7850 kg/m3, modulus: 29000000 psi, yield: 90000 psi, ultimate: 110000 psi)
  color "{ZN}"
  bought
  designation "1/4 in structural wood screw, 2 7/8 in long, wide flat head"
  // why: 1 in of post and 1/2 in of wallboard leave about 1 3/8 in in the stud. Longer ones could reach pipes or wires
  param long = 2.875 inch in 2.5..3.5 inch "Length"
  sketch half on xz {{ half = polygon([[0, -long], [0.1 inch, -long + 0.25 inch], [0.115 inch, 0], [0.28 inch, 0], [0.24 inch, 0.09 inch], [0, 0.09 inch]]) }}
  screw = revolve(half, axis: y)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
        w('screw_cap.part', f'''
partdown 3
part "Screw cap" {{
  material "PLA"
  color "{AL}"
  made by print(walls: 3, infill: 20)
  or made by print, material "PETG"

  // Pushes over a wall screw's head, so the post's face looks clean
  param across = 0.8 inch in 0.6..1 inch "Diameter"
  // rough: measure your screw's head, and leave about 0.01 in for a snug push fit
  param head = 0.57 inch in 0.4..0.75 inch "Screw head"
  let tall = 0.18 inch
  sketch disc on xy {{ disc = circle(d: across) }}
  cap = extrude(disc, tall)
  soft = fillet(edges(cap.top, cap.sides), 0.06 inch)
  pocket = hole(cap.bottom, at: [0, 0], d: head, depth: 0.11 inch)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
    if V in 'AC':
        w('tie_screw.part', f'''
partdown 3
part "Tie screw" {{
  {STEEL}
  color "{ZN}"
  bought
  designation "#10 x 3 1/2 in pan head wood screw with a washer"
  // why: 1 in of post, the spacer and 1/2 in of wallboard leave about 1 1/4 in in the stud. It only stops the post tipping, and carries no shelf weight
  // rough: check what is inside the wall before drilling. Longer screws could reach pipes or wires
  param long = 3.5 inch in 2..4 inch "Length"
  sketch half on xz {{ half = polygon([[0, -long], [0.07 inch, -long + 0.2 inch], [0.095 inch, 0], [0.25 inch, 0], [0.25 inch, 0.05 inch], [0.19 inch, 0.05 inch], [0.15 inch, 0.15 inch], [0, 0.15 inch]]) }}
  screw = revolve(half, axis: y)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
    if V in 'AC':
        w('spacer.part', f'''
partdown 3
part "Wall spacer" {{
  material "PETG"
  color "#d9dcdd"
  made by print(walls: 3, infill: 20)
  or made by print, material "PLA"

  // why: fills the gap that the baseboard leaves between post and wall, so the tie screw pulls the post against something solid
  param thick = {g(OFF)} inch in 0.4..1.5 inch "Thickness"
  sketch plan on xy {{ block = rect(1 inch, 1.5 inch, corner: 0.15 inch) }}
  block = extrude(plan, thick)
  bore = hole(block.top, at: [0, 0], d: 0.22 inch)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
    cy = 0 if TSLOT else -0.5
    w('end_cap.part', f'''
partdown 3
part "{'End cap' if TSLOT else 'Post cap'}" {{
  material "PLA"
  color "{AL}"
  made by print(walls: 3, infill: 20)
  or made by print, material "PETG"
  // Covers the sharp cut end of a {'bar' if TSLOT else 'post'}
  param tall = 0.12 inch in 0.08..0.3 inch "Thickness"
  sketch plan on xy {{ plan = rect(1 inch, 1 inch, center: [0, {cy:g} inch], corner: {0.12 if TSLOT else 0.06} inch) }}
  cap = extrude(plan, tall)
  // why: this peg pushes into the hole in the {'bar' if TSLOT else 'post'}'s middle
  sketch peg_plan on cap.bottom {{ peg = circle(d: 0.19 inch, center: [0, {-cy:g} inch]) }}
  peg = extrude(peg_plan, 0.4 inch)
  soft = fillet(edges(cap.top, cap.sides), 0.05 inch)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
    heads = TSLOT
    w('corner_plate.part', f'''
partdown 3
part "Corner plate" {{
  {A6063}
  color "{AL}"
  bought
  designation "10 series flat 90 degree plate, four holes, about 3 x 3 in{' (TNUTZ JP-010-G or equal), with four 1/4-20 x 1/2 in bolts and slide-in nuts' if heads else ''}"
  // rough: a typical plate, not the maker's drawing
  param arm = 3 inch in 2..5 inch "Arm"
  let t = 0.188 inch
  sketch plan on xy {{ plan = polygon([[0, 0], [arm, 0], [arm, -1 inch], [1 inch, -1 inch], [1 inch, -arm], [0, -arm]], corner: 0.08 inch) }}
  plate = extrude(plan, t)
''' + ('''  // rough: the four button-head bolts are drawn on. Each goes into a slide-in nut in the bar's slot
  sketch head_plan on xy(t) { heads = circle(d: 0.44 inch, center: [0.5 inch, -1.45 inch]) + circle(d: 0.44 inch, center: [0.5 inch, -arm + 0.5 inch]) + circle(d: 0.44 inch, center: [1.45 inch, -0.5 inch]) + circle(d: 0.44 inch, center: [arm - 0.5 inch, -0.5 inch]) }
  heads = extrude(head_plan, 0.12 inch)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}''' if heads else '''  leg_holes = hole(plate.top, at: [[0.5 inch, -1.45 inch], [0.5 inch, -arm + 0.5 inch]], d: 0.28 inch)
  rail_holes = hole(plate.top, at: [[1.45 inch, -0.5 inch], [arm - 0.5 inch, -0.5 inch]], d: 0.28 inch)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
  frame leg_bolts = axis(leg_holes, at: plate.top)
  frame rail_bolts = axis(rail_holes, at: plate.top, x: [0, 1, 0])
}'''))
    w('small_bracket.part', f'''
partdown 3
part "Small bracket" {{
  {A6063}
  color "{AL}"
  bought
  designation "10 series inside corner bracket, two holes, 1 in ({'TNUTZ CB-010-B' if TSLOT else '80/20 4119'} or equal){', with one bolt, one slide-in nut and one #10 x 5/8 in wood screw' if heads else ''}"
  let t = 0.188 inch
  // why: holds the desk top down on its frame{'' if V == 'C' else ', and ties two tops to one rail'}
  sketch side on yz(-0.5 inch) {{ side = polygon([[0, 0], [1 inch, 0], [1 inch, -t], [t, -t], [t, -1 inch], [0, -1 inch]]) }}
  bracket = extrude(side, 1 inch)
''' + ('''  // rough: the bolt into the bar's slot is drawn on. A wood screw goes up through the other hole into the desk top
  sketch head_plan on xz(-t) { head = circle(d: 0.44 inch, center: [0, -0.5 inch]) }
  bolt_head = extrude(head_plan, 0.12 inch, down: true)
  screw_hole = hole(bracket.top, at: [[0, 0.6 inch]], d: 0.2 inch)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}''' if heads else '''  bolt_hole = hole(bracket.back.near([0, t, -0.56 inch]), at: [[0, 0.188 inch, -0.5 inch]], d: 0.28 inch)
  screw_hole = hole(bracket.top, at: [[0, 0.6 inch]], d: 0.2 inch)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
  frame bolt = place(origin: [0, t, -0.5 inch], z: [0, 1, 0], x: [0, 0, 1])
}'''))
    if TSLOT:
        w('corner_bracket.part', f'''
partdown 3
part "Corner bracket" {{
  {A6063}
  color "{AL}"
  bought
  designation "10 series inside corner bracket, two holes, 1 in (TNUTZ CB-010-B or equal), with two 1/4-20 x 1/2 in bolts and slide-in nuts"
  let t = 0.188 inch
  // why: sits in the corner under an arm, or where two bars cross, and stops the joint turning
  sketch side on yz(-0.5 inch) {{ side = polygon([[0, 0], [1 inch, 0], [1 inch, t], [t, t], [t, 1 inch], [0, 1 inch]]) }}
  bracket = extrude(side, 1 inch)
  // rough: the two button-head bolts are drawn on. Each goes into a slide-in nut in a bar's slot
  sketch head_a_plan on xy(t) {{ head = circle(d: 0.44 inch, center: [0, 0.6 inch]) }}
  head_a = extrude(head_a_plan, 0.12 inch)
  sketch head_b_plan on xz(-t) {{ head = circle(d: 0.44 inch, center: [0, 0.6 inch]) }}
  head_b = extrude(head_b_plan, 0.12 inch, down: true)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
    w('foot.part', f'''
partdown 3
part "Leveling foot" {{
  material "zinc-plated steel" (density: 7850 kg/m3)
  color "#55595d"
  bought
  designation "{'Leveling foot, M6 stud (TNUTZ LF-010-A or equal)' if TSLOT else 'Leveling foot, 1/4-20 stud, about 1 1/2 in wide'}"
  // rough: a typical foot, not the maker's drawing. Measure its pad before you set the posts' distance from the wall
  param tall = 1 inch in 0.5..2 inch "Height"
  param pad = {1.25 if TSLOT else 1.5} inch in 0.8..2 inch "Pad diameter"
  param stud = 0.7 inch in 0.2..1 inch "Stud above the nut"
  sketch half on xz {{ half = polygon([[0, 0], [pad / 2, 0], [pad / 2, 0.2 inch], [0.3 inch, 0.45 inch], [0.3 inch, tall], [0.095 inch, tall], [0.095 inch, tall + stud], [0, tall + stud]]) }}
  foot = revolve(half, axis: y)
  frame head = place(origin: [0, 0, tall], z: [0, 0, 1])
}}''')
    wood = V in 'AB'
    w('desk_top.part', f'''
partdown 3
part "Desk top" {{
  // {'A workbench top that will get dinged: plain plywood, cut by the store from one 4 x 8 ft sheet' if wood else 'Solid birch butcher block, sold in these sizes so nothing needs cutting'}
  {PLY if wood else BIR}
  color "{PLYC if wood else BIRCH}"
  {'made by saw' if wood else 'bought'}
  {'or made by cnc_router' if wood else 'designation "Unfinished birch butcher block countertop, {length:inch} x {depth:inch} x 1 1/2 in"'}

  param length = {70.75 if wood else 74} inch in 36..98 inch "Length"
  param depth = 25 inch in 20..30 inch "Depth"
  param thick = {0.75 if wood else 1.5} inch in 0.5..2 inch "Thickness"

  // rough: {'ask the store to ease the corners, or sand them' if wood else 'the real corners are nearly square. Sand them round where knees pass'}
  sketch plan on xy {{ outline = rect(length, depth, corner: {0.25 if wood else 0.1} inch) }}
  board = extrude(plan, thick)
  frame under = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
    if V == 'D':
        w('desk_arm.part', f"""
partdown 3
part "Desk arm" {{
  {A5052}
  color "{SH}"
  made by laser then bend

  // Bolts to a wall post and carries the back of the desk
  param reach = 10 inch in 6..16 inch "Reach"
  param tall = 4 inch in 2.5..6 inch "Height at the wall"
  // why: 1/8 in metal twisted and bent too far when someone leaned on the back of the desk
  param sheet = 0.187 inch in 0.12..0.25 inch "Metal thickness"
  param shelf = 1.2 inch in 1..3 inch "Width under the desk"
  let gap = 0.12 inch
  let heel = 3.4 inch
  // why: the flat top stops short of the post, which stands in its way
  let start = 1.3 inch
  // why: a deeper nose stops the arm twisting, since the desk sits to one side of it
  param nose = 2.2 inch in 0.8..3 inch "Height at the tip"
  // rough: the inside radius of the bend. The shop may use its own
  let bend = 0.19 inch
  sketch side_plan on yz {{ side = path([-gap, 0], line([-gap, -tall]), line([-heel, -tall]), line([-heel, -nose - 1 inch]), arc([-heel - 1 inch, -nose], radius: 1 inch, way: ccw), line([-reach, -nose]), line([-reach, 0])) }}
  side = extrude(side_plan, sheet)
  top = flange(side.top, shelf, radius: bend, flush: true, width: reach - start, at: [0, -(reach + start) / 2, 0], corner: 0.3 inch)
  bolt_holes = hole(side.end, at: [[0, -0.5 inch, -0.7 inch], [0, -0.5 inch, -tall + 0.6 inch]], d: 0.28 inch, depth: sheet)
  // Wood screws go up through these
  screw_holes = hole(top.end, at: [[shelf - 0.45 inch, -2.5 inch, 0], [shelf - 0.45 inch, -5.5 inch, 0], [shelf - 0.45 inch, -reach + 1 inch, 0]], d: 0.2 inch, depth: sheet)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
  frame bolts = axis(bolt_holes, at: side.end)
}}""")
    if V == 'C':
        w('leg.part', '''
partdown 3
part "Screw-on leg" {
  material "Painted steel" (density: 0.284 lb/in3, modulus: 29000000 psi, yield: 30000 psi, ultimate: 45000 psi)
  color "#f3f3f0"
  bought
  designation "IKEA ADILS leg, white, 27 1/2 in, with its five screws"
  mass 2 lb
  // rough: a plain tube and plate from the listed size, not IKEA's drawing. Its foot screws out about 1 in to level the desk
  param tall = 27.5 inch in 26..29 inch "Height"
  sketch plate_plan on xy(tall - 0.12 inch) { plate = circle(d: 4 inch) }
  plate = extrude(plate_plan, 0.12 inch)
  sketch tube_plan on xy { tube = circle(d: 1.6 inch) }
  tube = extrude(tube_plan, tall - 0.1 inch)
  frame top = place(origin: [0, 0, tall], z: [0, 0, 1])
}''')
        w('mending_plate.part', f'''
partdown 3
part "Joining plate" {{
  {A6063}
  color "{AL}"
  bought
  designation "10 series straight plate, two holes, 1 x 2 in (TNUTZ JP-010-A or equal), with two #10 x 1 in wood screws"
  // why: ties the jut to the main top from underneath, so the two tops move as one
  // rough: a typical plate, not the maker's drawing. Its two wood screws are drawn on
  let t = 0.188 inch
  sketch plan on xy(-t) {{ plate = rect(1 inch, 2 inch, corner: 0.1 inch) }}
  plate = extrude(plan, t)
  sketch head_plan on xy(-t) {{ heads = circle(d: 0.36 inch, center: [0, -0.5 inch]) + circle(d: 0.36 inch, center: [0, 0.5 inch]) }}
  heads = extrude(head_plan, 0.1 inch, down: true)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
        w('slot_cover.part', '''
partdown 3
part "Slot cover" {
  material "PVC" (density: 1400 kg/m3)
  color "#2b2d2f"
  bought
  designation "10 series slot cover, black, cut from 78 in pieces with scissors"
  // why: fills the open front slot, so the post shows one clean line and dust stays out
  // rough: a plain strip that sits in the slot's mouth, not the maker's drawing
  param length = 20 inch in 0.5..96 inch "Length"
  sketch plan on xy { strip = rect(0.24 inch, 0.07 inch, center: [0, 0.04 inch]) }
  strip = extrude(plan, length)
  frame foot = place(origin: [0, 0, 0], z: [0, 0, 1])
}''')
    if V == 'A':
        w('seam_bolt.part', f'''
partdown 3
part "Hold-down bolt" {{
  {STEEL}
  color "{ZN}"
  bought
  designation "1/4-20 x 1 1/8 in button head bolt with a 1 1/4 in wide washer and a slide-in slot nut, 10 series"
  // why: it passes between two boards over an arm. Its wide washer holds both edges down, and the bolt stops them sliding sideways
  // rough: check that the bolt reaches its nut without touching the bottom of the slot
  param long = 1.125 inch in 0.75..1.5 inch "Bolt length"
  param grip = 0.838 inch in 0.5..1.2 inch "Board and slot lip"
  let washer = 0.06 inch
  sketch half on xz {{ half = path([0, washer - long], line([0.12 inch, washer - long]), line([0.12 inch, 0]), line([0.625 inch, 0]), line([0.625 inch, washer]), line([0.22 inch, washer]), arc([0.1 inch, washer + 0.13 inch], radius: 0.2 inch, way: ccw), line([0, washer + 0.13 inch])) }}
  bolt = revolve(half, axis: y)
  sketch nut_plan on xz {{ nut = polygon([[-0.25 inch, -grip], [0.25 inch, -grip], [0.25 inch, -grip - 0.05 inch], [0.17 inch, -grip - 0.13 inch], [-0.17 inch, -grip - 0.13 inch], [-0.25 inch, -grip - 0.05 inch]]) }}
  nut = extrude(nut_plan, 0.6 inch, both: true)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}}''')
    # ---- the TV's own mount
    onbar = V == 'B'
    w('tv_mount.part', f'''
partdown 3
part "TV wall mount" {{
  material "1018 steel"
  color "#4a4d50"
  bought
  designation "Fixed TV wall mount {'with a wall plate up to 30 in wide' if onbar else 'for 16 in studs, with a wall plate up to 30 in wide'}, rated for twice your TV's weight"
  mass 5 lb
  // rough: a typical low-profile mount, not one maker's drawing
  param wide = 26.5 inch in 18..34 inch "Wall plate width"
  param tall = {10 if onbar else 15} inch in 6..18 inch "Wall plate height"
  param arm = 17 inch in 9..24 inch "Arm height"
  param studs = 16 inch in 12..24 inch "{'Between the bolts into the crossbar' if onbar else 'Between studs'}"
  // why: {"the plate's top rail bolts to the crossbar and its bottom rail to a short spacer bar on the post behind, so the TV sits on the middle" if onbar else "the TV hangs over a post, so its plate slides over to reach that stud and the next one"}
  param off = {0 if onbar else 6} inch in -7..7 inch "TV's middle from the plate's middle"
  let lag_mid = {'off' if onbar else 'off - 8 inch'}
  let bar = 2 inch

  sketch plate_plan on xz {{
    outline = repeat(rect(wide, bar), at: [[0, -tall / 2 + bar / 2], [0, tall / 2 - bar / 2]]) + repeat(rect(1.5 inch, tall), at: [[-wide / 2 + 0.75 inch, 0], [wide / 2 - 0.75 inch, 0]])
  }}
  plate = extrude(plate_plan, 0.1 inch)
  // The arms bolt to the TV and hook over the plate
  sketch arm_plan on xz(0.1 inch) {{ arms = repeat(rect(1.2 inch, arm), at: [[off - 5.9 inch, 0], [off + 5.9 inch, 0]]) }}
  arms = extrude(arm_plan, 0.9 inch)
  lags = hole(plate.front.near([0, -0.1 inch, tall / 2 - bar / 2]), at: [[lag_mid - studs / 2, tall / 2 - bar / 2], [lag_mid + studs / 2, tall / 2 - bar / 2], {'[lag_mid, -tall / 2 + bar / 2]' if onbar else '[lag_mid - studs / 2, -tall / 2 + bar / 2], [lag_mid + studs / 2, -tall / 2 + bar / 2]'}], d: 0.33 inch, depth: 0.1 inch)
  frame middle = place(origin: [off, 0, 0], z: [0, 0, 1])
}}''')


# ---------------------------------------------------------------- assemblies, with a count of everything used
ASM = {}


class Asm:
    def __init__(s, name, title, head=''):
        s.name, s.title, s.b, s.uses = name, title, head, []
        ASM[name] = s

    def note(s, text):
        s.b += f'  // {text}\n'

    def raw(s, text):
        s.b += text

    def put(s, name, file, x, y, z, frame, o='z: [0, 0, 1]', args='', tag=None, L=None, mirror=False):
        kind = 'assembly' if file.endswith('.asm') else 'part'
        a = (', ' + args if args else '') + (', mirror: yz' if mirror else '')
        s.b += f'  use {name} = {kind}("{file}"{a})\n  frame {name}_at = place(origin: [{x}, {y}, {z}], {o})\n  joint {name}_fix = fixed({name}_at, {name}.{frame}, same_way: true)\n'
        s.uses.append((file, 1, tag, L, name))

    def on(s, owner, frames, file, n=1, args='', tag=None, seat='seat', name=None):
        for f in frames:
            nm = name or f'{owner}_{f}'
            a = (', ' + args if args else '') + (f', copies: {n}' if n > 1 else '')
            s.b += f'  use {nm} = part("{file}"{a})\n  joint {nm}_fix = fixed({owner}.{f}, {nm}.{seat}, same_way: true)\n'
            s.uses.append((file, n, tag, None, nm))

    def write(s):
        w(s.name + '.asm', f'partdown 3\nassembly "{s.title}" {{\n{s.b.rstrip(chr(10))}\n}}')


def count(name='main', mult=1, tag=None, out=None):
    """every part used, as (file, tag, length) -> how many"""
    out = {} if out is None else out
    for file, n, t, L, nm in ASM[name].uses:
        t2 = tag or t or ('desk' if name == 'desk' else None)
        if file.endswith('.asm'):
            count(file[:-4], mult * n, t2, out)
        else:
            k = (file[:-5], t2 or 'wall', L)
            out[k] = out.get(k, 0) + mult * n
    return out


Z = 'z: [0, 0, 1]'
FWD = 'z: [0, -1, 0], x: [1, 0, 0]'      # a bar that runs from the wall into the room
ALONG = 'z: [1, 0, 0], x: [0, 1, 0]'     # a bar that runs along the wall


def leg_frame(name, title, two):
    """two legs and a rail in the plane of X and Z, centred on x = 0, y = 0. `two` adds plates on the other face"""
    a = Asm(name, title, '''  param high = 27.5 inch in 24..34 inch "Height"
  param span = 21 inch in 14..70 inch "Leg to leg"
  let foot = 1 inch
''')
    bolt = 'grip: 0.276 inch, washer: 0.01 inch, long: 0.5 inch'
    for sd, x in (('left', '-span / 2'), ('right', 'span / 2')):
        a.put(f'{sd}_foot', 'foot.part', x, 0, 'foot', 'head')
        a.put(f'{sd}_leg', 'bar.part', x, 0, 'foot', 'foot', f'z: [0, 0, 1], x: [0, {-1 if sd == "left" else 1}, 0]' if two and not TSLOT else Z, 'length: high - foot', L=26.5)
    a.put('rail', 'bar.part', '-span / 2 + 0.5 inch', 0, 'high - 0.5 inch', 'foot', ALONG, 'length: span - 1 inch', L=20)
    # plates sit on the +Y side. Their z looks along +Y, so x runs toward -X
    a.put('right_plate', 'corner_plate.part', 'span / 2 + 0.5 inch', '0.5 inch', 'high', 'seat', 'z: [0, 1, 0], x: [-1, 0, 0]')
    a.put('left_plate', 'corner_plate.part', '-span / 2 - 0.5 inch', '0.5 inch', 'high', 'seat', 'z: [0, 1, 0], x: [-1, 0, 0]', mirror=True)
    if not TSLOT:
        a.on('right_plate', ['leg_bolts', 'rail_bolts'], 'bolt.part', 2, bolt)
        a.on('left_plate', ['leg_bolts', 'rail_bolts'], 'bolt.part', 2, bolt)
    if two:
        a.note('why: this frame stands alone at the free end, so it has plates on both faces to stop it swaying')
        a.put('right_back', 'corner_plate.part', 'span / 2 + 0.5 inch', '-0.5 inch', 'high', 'seat', 'z: [0, -1, 0], x: [1, 0, 0]', mirror=True)
        a.put('left_back', 'corner_plate.part', '-span / 2 - 0.5 inch', '-0.5 inch', 'high', 'seat', 'z: [0, -1, 0], x: [1, 0, 0]')
        if not TSLOT:
            for n in ('right_back', 'left_back'):
                a.on(n, ['leg_bolts', 'rail_bolts'], 'bolt.part', 2, bolt)
    a.raw('  frame seat = place(origin: [0, 0, high], z: [0, 0, 1])\n  frame floor = place(origin: [0, 0, 0], z: [0, 0, 1])\n')
    return a


def tie(a, n, x, y, way, tag='desk'):
    """a small bracket that holds a top down. `way` is where it points from the bar it bolts to: +y, -y or +x"""
    o = {'+y': 'z: [0, 0, 1], x: [1, 0, 0]', '-y': 'z: [0, 0, 1], x: [-1, 0, 0]', '+x': 'z: [0, 0, 1], x: [0, -1, 0]', '-x': 'z: [0, 0, 1], x: [0, 1, 0]'}[way]
    a.put(n, 'small_bracket.part', x, y, 'high', 'seat', o, tag=tag)
    if not TSLOT:
        a.on(n, ['bolt'], 'bolt.part', 1, 'grip: 0.276 inch, washer: 0.01 inch, long: 0.5 inch', tag=tag)


def arm(a, n, x, ztop, L, plate=False, cap=True, tag=None):
    """a bar arm butted to the front of a post, with its corner bracket underneath"""
    a.put(n, 'bar.part', x, '-front', f'{ztop} - 0.5 inch', 'foot', FWD, f'length: {g(L)} inch', tag=tag, L=L)
    a.put(n + '_under', 'corner_bracket.part', x, '-front', f'{ztop} - 1 inch', 'seat', 'z: [0, 0, -1], x: [1, 0, 0]', tag=tag)
    if plate:
        a.put(n + '_plate', 'corner_plate.part', f'{x} + 0.5 inch', '-off', ztop, 'seat', 'z: [1, 0, 0], x: [0, 0, -1]', tag=tag)
    if cap:
        a.put(n + '_tip', 'end_cap.part', x, f'-front - {g(L)} inch', f'{ztop} - 0.5 inch', 'seat', FWD, tag=tag)


def xs(i):
    return '0 inch' if i == 0 else ('bay' if i == 1 else f'{g(i)} * bay')


# ------------------------------------------------ D: the handoff's wall-hung posts and bolt-on shelves
def model_D():
    def post(a, n, x, length, screws, L):
        a.put(f'post_{n}', 'post.part', x, 0, 'foot', 'foot', Z, f'length: {length}, screws: {screws}', L=L)
        a.on(f'post_{n}', ['seats'], 'wall_screw.part', screws, name=f'screws_{n}')
        a.on(f'post_{n}', ['seats'], 'screw_cap.part', screws, name=f'caps_{n}')
        a.put(f'top_{n}', 'end_cap.part', x, 0, f'foot + {length}', 'seat')

    def sh(a, name, kind, x, z):
        s = 0.09 if kind == 'panel' else 0.08
        a.put(name, f'{kind}_shelf.part', x, 0, z, 'seat', Z, 'width: bay - 1.12 inch, depth: deep')
        a.on(name, ['left_bolts', 'right_bolts'], 'bolt.part', 2, f'grip: {s + .06 + .088:g} inch, washer: 0.05 inch', tag='shelfbolt')
    SZ = '''  // why: every post lands on a stud, and studs are 16 in apart
  param bay = 32 inch in 16..36 inch "Post to post"
  // why: starts just above the baseboard
  param foot = 4.5 inch in 0..12 inch "Posts above the floor"
  param deep = 12 inch in 6..16 inch "Shelf depth"
'''
    a = Asm('desk_wall', 'Shelves over the desk', SZ + '''  param tall = 78 inch in 48..96 inch "Post length"
  param row_1 = 46 inch in 40..54 inch "Low row"
  param row_2 = 59 inch in 50..68 inch "Middle row"
  // why: about as high as you can reach over the desk, so keep light things here
  param row_3 = 72 inch in 62..80 inch "Top row"
''')
    for i in range(3):
        post(a, i + 1, xs(i), 'tall', 6, 78)
    for i, c in enumerate('ab'):
        x = f'{i + .5:g} * bay'
        sh(a, f'low_{c}', 'slim', x, 'row_1'); sh(a, f'mid_{c}', 'panel', x, 'row_2'); sh(a, f'high_{c}', 'slim', x, 'row_3')
    a.raw('  frame first = place(origin: [0, 0, 0], z: [0, 0, 1])\n')
    a = Asm('media_wall', 'Shelves around the TV', SZ + '''  // why: ends level with the top of the TV
  param tall = 58.5 inch in 40..96 inch "Post length"
  // why: this one stops under the TV
  param short = 20 inch in 16..26 inch "Post under the TV"
  param row_1 = 8 inch in 6..12 inch "Bottom row"
  // why: records stand on the row below with room to spare
  param row_2 = 24 inch in 22..26 inch "Second row"
  // why: nothing is higher than this, so the fire alarm on this wall stays clear
  param row_3 = 42 inch in 36..46 inch "Third row"
''')
    post(a, 1, 'bay', 'short', 3, 20)
    for i in (2, 3, 4):
        post(a, i, xs(i), 'tall', 5, 58.5)
    for i, c in enumerate('abcd'):
        x = f'{i + .5:g} * bay'
        sh(a, f'low_{c}', 'panel', x, 'row_1'); sh(a, f'mid_{c}', 'slim', x, 'row_2')
    sh(a, 'high_c', 'panel', '2.5 * bay', 'row_3'); sh(a, 'high_d', 'panel', '3.5 * bay', 'row_3')
    a.raw('  frame first = place(origin: [0, 0, 0], z: [0, 0, 1])\n')
    leg_frame('leg_frame', 'Desk leg frame', False)
    leg_frame('end_frame', 'Jut end frame', True)
    a = Asm('desk', 'Desk', '''  // Two birch tops make one desk: along the main wall, and a jut into the room from its far end
  param high = 27.5 inch in 24..34 inch "Underside height"
  // Just past the corner column
  param start = 17.2 inch in 0.5..40 inch "Start from the window wall"
  // The first post, measured from the window wall, and the spacing between posts
  param first = 22 inch in 1..60 inch "First post"
  param bay = 32 inch in 16..36 inch "Post to post"
  // why: the true sizes of the 6 ft and 4 ft butcher blocks, so nothing needs cutting
  param long = 74 inch in 48..98 inch "Length along the wall"
  param jut = 50 inch in 36..74 inch "Jut length"
  param deep = 25 inch in 20..30 inch "Desk depth"
  // why: the posts stand out 1 in from the wall, and cables drop down behind
  let back = 1.2 inch
  let seam = back + deep + 0.05 inch
  let far = start + long
''')
    a.put('main_top', 'desk_top.part', 'start + long / 2', '-back - deep / 2', 'high', 'under', Z, 'length: long, depth: deep', L=74)
    a.put('jut_top', 'desk_top.part', 'far - deep / 2', '-seam - 0.05 inch - jut / 2', 'high', 'under', 'z: [0, 0, 1], x: [0, 1, 0]', 'length: jut, depth: deep', tag='jut', L=50)
    a.note("why: there is no top under the windows any more, so the main top's free end gets its own frame, turned so its legs stay out of the way of your knees")
    a.put('left_end', 'leg_frame.asm', 'start + 1.5 inch', '-back - deep / 2', 0, 'floor', 'z: [0, 0, 1], x: [0, 1, 0]', 'high: high')
    a.note('why: this frame sits right under the joint, so it carries both tops there')
    a.put('near', 'leg_frame.asm', 'far - deep / 2', '-seam', 0, 'floor', Z, 'high: high')
    a.put('far_end', 'end_frame.asm', 'far - deep / 2', '-seam - jut + 8 inch', 0, 'floor', Z, 'high: high', tag='jut')
    EL = 'far - deep / 2'
    tie(a, 'tie_1', 'start + 2 inch', '-back - deep / 2 - 6 inch', '+x'); tie(a, 'tie_2', 'start + 2 inch', '-back - deep / 2 + 6 inch', '+x')
    tie(a, 'tie_3', EL + ' - 6 inch', '-seam + 0.5 inch', '+y'); tie(a, 'tie_4', EL + ' + 6 inch', '-seam + 0.5 inch', '+y')
    tie(a, 'tie_5', EL + ' - 6 inch', '-seam - 0.5 inch', '-y', 'jut'); tie(a, 'tie_6', EL + ' + 6 inch', '-seam - 0.5 inch', '-y', 'jut')
    ye = '-seam - jut + 8 inch + 0.5 inch'
    tie(a, 'tie_7', EL + ' - 6 inch', ye, '+y', 'jut'); tie(a, 'tie_8', EL + ' + 6 inch', ye, '+y', 'jut')
    a.note('The back of the main top rests on arms bolted to the wall posts. That also ties the whole desk to the wall')
    for n, x, m in (('arm_1', 'first + 0.505 inch', False), ('arm_2', 'first + bay + 0.505 inch', False), ('arm_3', 'first + 2 * bay - 0.505 inch', True)):
        a.put(n, 'desk_arm.part', x, 0, 'high', 'seat', Z, mirror=m)
        a.on(n, ['bolts'], 'bolt.part', 2, 'grip: 0.276 inch, washer: 0.01 inch, long: 0.5 inch')
    a.raw('  frame corner = place(origin: [0, 0, 0], z: [0, 0, 1])\n')
    m = main_head()
    m.put('over_desk', 'desk_wall.asm', 'first', 0, 0, 'first', Z, 'bay: bay')
    m.put('media', 'media_wall.asm', 'first + 2 * bay', 0, 0, 'first', Z, 'bay: bay')
    m.put('desk', 'desk.asm', 0, 0, 0, 'corner', Z, 'start: column + 0.6 inch, first: first, bay: bay')
    m.note('The TV hangs over the short post. Its mount screws to that stud and the one beside it')
    m.put('tv_mount', 'tv_mount.part', 'first + 3 * bay', 0, 'screen', 'middle', tag='tv')


def main_head():
    return Asm('main', TITLE, '''  // The main wall is the back wall, and the windows are on the left. Everything is measured from that corner.
  // why: the column in the corner sticks out about this far along the main wall. Measure yours
  param column = 16.6 inch in 0..36 inch "Corner column"
  // why: slide the whole run until every post sits on the middle of a stud
  param first = 22 inch in 1..60 inch "First post"
  param bay = 32 inch in 16..36 inch "Post to post"
  param screen = 49 inch in 44..60 inch "Middle of the TV"

''')


# ------------------------------------------------ A, B, C: four-slot posts that stand on the floor
def wall_head(desk, tall, short=None):
    foot = 1.75 if V == 'B' else 1
    h = f'''  // why: every post lands on a stud, and studs are 16 in apart
  param bay = 32 inch in 16..36 inch "Post to post"
  // why: the posts stand on the floor, just clear of the baseboard. Measure yours
  param off = {g(OFF)} inch in 0.5..1.5 inch "Posts off the wall"
'''
    if V == 'C':
        h += '  param deep = 12 inch in 6..16 inch "Shelf depth"\n'
    if desk:
        h += f'''  param tall = {g(tall)} inch in 48..95 inch "Post length"
  param row_1 = 46 inch in 40..54 inch "Low row"
  param row_2 = 59 inch in 50..68 inch "Middle row"
  // why: about as high as you can reach over the desk, so keep light things here
  param row_3 = 72 inch in 62..80 inch "Top row"
'''
    else:
        h += f'''  // why: ends level with the top of the TV
  param tall = {g(tall)} inch in 40..95 inch "Post length"
'''
        if short:
            h += f'  // why: this one stops under the TV\n  param short = {g(short)} inch in 23..30 inch "Post under the TV"\n'
        h += '''  param row_1 = 8 inch in 6..12 inch "Bottom row"
  // why: records stand on the row below with room to spare
  param row_2 = 24 inch in 22..26 inch "Second row"
  // why: nothing is higher than this, so the fire alarm on this wall stays clear
  param row_3 = 42 inch in 36..46 inch "Third row"
'''
        if V == 'B':
            h += '  // why: the crossbar that carries the TV sits behind the top rail of its mount\n  param tv_bar = 53 inch in 44..62 inch "TV crossbar height"\n'
    if V == 'B' and not desk:
        h = h.replace('  // why: every post lands on a stud, and studs are 16 in apart\n  param bay = 32 inch in 16..36 inch "Post to post"\n',
                      '  // why: a bought shelf is 36 in wide and drops between two arms, so these posts stand 37 in apart. Measure a shelf before you cut any bar\n'
                      '  // rough: these posts are not on studs. Only the tether straps need a stud, and they may reach sideways to one\n'
                      '  param bay = 37 inch in 16..40 inch "Post to post"\n')
        h = h.replace('  // why: ends level with the top of the TV\n', '  // why: these posts end just above the crossbar that carries the TV, so the wall above stays open\n')
        h = h.replace('  // why: nothing is higher than this, so the fire alarm on this wall stays clear\n  param row_3 = 42 inch in 36..46 inch "Third row"\n',
                      '  // why: the last post only carries the two low rows, so it stops just above them. Nothing is high near the fire alarm on this wall\n'
                      '  param low = 25.25 inch in 23..40 inch "Last post"\n')
        assert 'param low' in h and '37 inch' in h and 'crossbar that carries' in h
    h += f'  let foot = {g(foot)} inch\n  let front = off + 1 inch\n'
    return h


def floor_post(a, n, x, length, L, ties, short=False):
    """A and C: a post on a leveling foot, tied back by small screws through printed spacers"""
    yc = '-off - 0.5 inch'
    a.put(f'foot_{n}', 'foot.part', x, yc, 'foot', 'head')
    targs = (f'length: {length}, tie_low: {g(ties[0])} inch' + (f', tie_high: {g(ties[1])} inch' if len(ties) > 1 else ''))
    a.put(f'post_{n}', 'short_post.part' if short else 'post.part', x, yc, 'foot', 'foot', Z, targs, L=L)
    for i in range(len(ties)):
        a.on(f'post_{n}', [f'back_{i + 1}'], 'spacer.part', 1, 'thick: off')
        a.on(f'post_{n}', [f'tie_{i + 1}'], 'tie_screw.part', 1)
    a.put(f'top_{n}', 'end_cap.part', x, yc, f'foot + {length}', 'seat')


def covers(a, n, x, top, blocked):
    """C: black slot covers down the front slot, between everything that sits on that face (heights from the floor)"""
    z = 1.0
    k = 0
    for lo, hi in sorted(blocked) + [(top, top)]:
        if lo - z > 0.6:
            k += 1
            a.put(f'cover_{n}_{k}', 'slot_cover.part', x, '-front', f'{g(z)} inch', 'foot', Z, f'length: {g(lo - z)} inch', L=lo - z)
        z = max(z, hi)


def model_A():
    a = Asm('desk_wall', 'Shelves over the desk', wall_head(True, 81.5))
    for i in range(3):
        floor_post(a, i + 1, xs(i), 'tall', 81.5, (35, 75))
    a.note('why: one arm per post per row. Two neighbouring boards share it, and the hold-down bolts pass between them')
    for r in (1, 2, 3):
        for i in range(3):
            n = f'arm_{r}_{i + 1}'
            arm(a, n, xs(i), f'row_{r} - 0.75 inch', 11)
            for k, y in ((1, 3), (2, 9.5)):
                a.put(f'{n}_bolt_{k}', 'seam_bolt.part', xs(i), f'-front - {g(y)} inch', f'row_{r}', 'seat')
    for i, c in enumerate('ab'):
        for r, nm in ((1, 'low'), (2, 'mid'), (3, 'high')):
            a.put(f'{nm}_{c}', 'board.part', f'{i + .5:g} * bay', '-front - 0.05 inch - 5.65 inch', f'row_{r} - 0.75 inch', 'under', Z, 'width: bay - 0.25 inch')
    a.raw('  frame first = place(origin: [0, 0, 0], z: [0, 0, 1])\n')
    a = Asm('media_wall', 'Shelves around the TV', wall_head(False, 62, 24.5))
    floor_post(a, 1, 'bay', 'short', 24.5, (15,), short=True)
    for i in (2, 3, 4):
        floor_post(a, i, xs(i), 'tall', 62, (31, 57))
    a.note('why: the first arms of the two low rows are on the last post of the desk bays, which this run shares')
    for r, posts in ((1, range(5)), (2, range(5)), (3, (2, 3, 4))):
        for i in posts:
            n = f'arm_{r}_{i}'
            arm(a, n, xs(i), f'row_{r} - 0.75 inch', 11)
            for k, y in ((1, 3), (2, 9.5)):
                a.put(f'{n}_bolt_{k}', 'seam_bolt.part', xs(i), f'-front - {g(y)} inch', f'row_{r}', 'seat')
    for i, c in enumerate('abcd'):
        for r, nm in ((1, 'low'), (2, 'mid')) + ((((3, 'high'),)) if c in 'cd' else ()):
            a.put(f'{nm}_{c}', 'board.part', f'{i + .5:g} * bay', '-front - 0.05 inch - 5.65 inch', f'row_{r} - 0.75 inch', 'under', Z, 'width: bay - 0.25 inch')
    a.raw('  frame first = place(origin: [0, 0, 0], z: [0, 0, 1])\n')
    leg_frame('leg_frame', 'Desk leg frame', False)
    leg_frame('end_frame', 'Jut end frame', True)
    a = desk_head('Two plywood tops make one desk: along the main wall, and a jut into the room from its far end', 70.75, 48,
                  'why: the store cuts both tops from one 4 x 8 ft sheet: the jut across its width, and this one from what is left')
    desk_tops(a)
    a.note("why: the main top's free end gets its own frame, turned so its legs stay out of the way of your knees")
    a.put('left_end', 'leg_frame.asm', 'start + 1.5 inch', '-back - deep / 2', 0, 'floor', 'z: [0, 0, 1], x: [0, 1, 0]', 'high: high')
    a.note('why: this frame sits right under the joint, so it carries both tops there')
    a.put('near', 'leg_frame.asm', 'far - deep / 2', '-seam', 0, 'floor', Z, 'high: high')
    a.put('far_end', 'end_frame.asm', 'far - deep / 2', '-seam - jut + 8 inch', 0, 'floor', Z, 'high: high', tag='jut')
    desk_ties(a)
    a.note('The back of the main top rests on bar arms off the posts, like the shelves')
    for i in range(3):
        arm(a, f'arm_{i + 1}', f'first + {xs(i)}' if i else 'first', 'high', 11, cap=False, tag='desk')
        tie(a, f'tie_arm_{i + 1}', (f'first + {xs(i)}' if i else 'first') + ' + 0.5 inch', '-front - 6 inch', '+x')
    a.raw('  frame corner = place(origin: [0, 0, 0], z: [0, 0, 1])\n')
    finish_main()


def desk_head(what, long, jut, why_long):
    return Asm('desk', 'Desk', f'''  // {what}
  param high = 27.5 inch in 24..34 inch "Underside height"
  // Just past the corner column
  param start = 17.2 inch in 0.5..40 inch "Start from the window wall"
  // The first post, measured from the window wall, and the spacing between posts
  param first = 22 inch in 1..60 inch "First post"
  param bay = 32 inch in 16..36 inch "Post to post"
  // {why_long}
  param long = {g(long)} inch in 48..98 inch "Length along the wall"
  param jut = {g(jut)} inch in 36..74 inch "Jut length"
  param deep = 25 inch in 20..30 inch "Desk depth"
  param off = {g(OFF)} inch in 0.5..1.5 inch "Posts off the wall"
  let front = off + 1 inch
  // why: the top stops just in front of the posts, and cables drop down behind
  let back = front + 0.2 inch
  let seam = back + deep + 0.025 inch
  let far = start + long
''')


def desk_tops(a):
    wood = V in 'AB'
    a.put('main_top', 'desk_top.part', 'start + long / 2', '-back - deep / 2', 'high', 'under', Z, 'length: long, depth: deep', L=70.75 if wood else 74)
    a.put('jut_top', 'desk_top.part', 'far - deep / 2', '-seam - 0.025 inch - jut / 2', 'high', 'under', 'z: [0, 0, 1], x: [0, 1, 0]', 'length: jut, depth: deep', tag='jut', L=48 if wood else 50)


def desk_ties(a):
    EL = 'far - deep / 2'
    tie(a, 'tie_1', 'start + 2 inch', '-back - deep / 2 - 6 inch', '+x'); tie(a, 'tie_2', 'start + 2 inch', '-back - deep / 2 + 6 inch', '+x')
    tie(a, 'tie_3', EL + ' - 6 inch', '-seam + 0.5 inch', '+y'); tie(a, 'tie_4', EL + ' + 6 inch', '-seam + 0.5 inch', '+y')
    tie(a, 'tie_5', EL + ' - 6 inch', '-seam - 0.5 inch', '-y', 'jut'); tie(a, 'tie_6', EL + ' + 6 inch', '-seam - 0.5 inch', '-y', 'jut')
    ye = '-seam - jut + 8 inch + 0.5 inch'
    tie(a, 'tie_7', EL + ' - 6 inch', ye, '+y', 'jut'); tie(a, 'tie_8', EL + ' + 6 inch', ye, '+y', 'jut')


def finish_main():
    m = main_head()
    m.put('over_desk', 'desk_wall.asm', 'first', 0, 0, 'first', Z, 'bay: bay')
    if V == 'B':
        m.raw('  // why: the bays by the TV are wider, for the bought 36 in shelf\n  param wide = 37 inch in 16..40 inch "Post to post by the TV"\n')
    m.put('media', 'media_wall.asm', 'first + 2 * bay', 0, 0, 'first', Z, 'bay: wide, tv_bar: screen + 4 inch' if V == 'B' else 'bay: bay')
    m.put('desk', 'desk.asm', 0, 0, 0, 'corner', Z, 'start: column + 0.6 inch, first: first, bay: bay')
    if V == 'B':
        m.note('why: nothing here screws into the wall to carry weight, so the TV hangs on a crossbar bolted across three posts')
        m.put('tv_mount', 'tv_mount.part', 'first + 2 * bay + wide', f'-{g(FRONT + 1)} inch', 'screen', 'middle', tag='tv')
    else:
        m.note('The TV hangs over the short post, on its own mount. That screws to that stud and the one beside it')
        m.put('tv_mount', 'tv_mount.part', 'first + 3 * bay', 0, 'screen', 'middle', tag='tv')


def parts_B():
    """B only: the bought steel shelf and the display shelf, and no clamp strip"""
    if os.path.exists(P + 'seam_strip.part.txt'):
        os.remove(P + 'seam_strip.part.txt')
    w('steel_shelf.part', """
partdown 3
part "Steel shelf" {
  material "Painted steel" (density: 0.284 lb/in3, modulus: 29000000 psi, yield: 30000 psi, ultimate: 45000 psi)
  color "#5d6166"
  bought
  designation "Tri-Boro S1236 flange shelf, 36 x 12 in, 20 ga, dark gray"

  // rough: a plain stand-in from the seller's listed sizes, not the maker's drawing. Measure one before you cut any bar: other makers' 36 in shelves are 35 13/16 in wide
  param width = 35.81 inch in 30..37 inch "Width"
  param depth = 12 inch in 10..14 inch "Depth"
  // rough: all four edges turn down about this far
  param drop = 1.25 inch in 1..1.5 inch "Edge height"
  // 20 gauge steel
  let sheet = 0.036 inch
  // rough: each end turns back in about this far at the bottom, and the front and back turn in less
  let turn = 0.625 inch
  let small = 0.375 inch
  sketch plan on xy(-drop) { outline = rect(width, depth, center: [0, -depth / 2], corner: 0.1 inch) }
  box = extrude(plan, drop)
  hollow = shell(open: box.bottom, wall: sheet)
  // The strips that turn in under the four edges
  sketch under_plan on xy(-drop) { strips = rect(width, depth, center: [0, -depth / 2], corner: 0.1 inch) - rect(width - 2 * turn, depth - 2 * small, center: [0, -depth / 2]) }
  returns = extrude(under_plan, sheet)
  // rough: the maker does not publish where its own corner holes are. These two at each end are level with the slot in the side of an arm, 1/2 in below the top. Drill them 9/32 in where the bought holes do not line up
  sketch hole_plan on yz { pair = circle(d: 0.28 inch, center: [-2 inch, -0.5 inch]) + circle(d: 0.28 inch, center: [-depth + 2 inch, -0.5 inch]) }
  bolt_holes = cut(hole_plan)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
}""")
    w('display_shelf.part', f"""
partdown 3
part "Display shelf" {{
  {A5052}
  color "{SH}"
  made by laser then bend
  or made by shear then bend

  // why: leaves a hair of room between two posts 32 in apart
  param width = 30.88 inch in 14..40 inch "Width"
  // rough: the next four sizes are guesses for records and books shown face out. Try them with a cardboard mock-up before you order
  param tall = 9 inch in 5..12 inch "Back panel"
  param lean = 15 deg in 5..30 deg "Lean"
  param ledge = 3 inch in 1.5..5 inch "Ledge"
  param lip = 0.75 inch in 0.4..1.5 inch "Front lip"
  // why: a 12 in record leaning this far back needs about 3.2 in behind its foot, or its top would touch the wall
  param foot = 3.75 inch in 3..6 inch "Foot of the panel from the wall"
  param sheet = 0.09 inch in 0.04..0.13 inch "Metal thickness"
  // why: the bolt holes must meet the slot in the side of the post, and this is how far that slot is from the wall
  param slot = {g(OFF + 0.5)} inch in 0.4..2 inch "Bolt holes from the wall"
  // rough: the inside radius of the bends. The shop may use its own
  let bend = 0.09 inch
  // Room behind the side panels for cables
  let gap = 0.2 inch
  sketch ledge_plan on xy(-sheet) {{ base = rect(width, ledge, center: [0, -foot - ledge / 2]) }}
  base = extrude(ledge_plan, sheet)
  // why: the lip is meant to stop a record sliding off. Its corners can be at head height over the desk, so they are rounded. Have the shop break its top edge
  front = flange(base.front, lip, angle: 90 deg, radius: bend, flush: true, corner: 0.3 inch)
  // why: the panel leans back so a record or a book rests on it face out. A hand reaches past its top corners, so they are rounded
  back = flange(base.back, tall, angle: 90 deg - lean, radius: bend, flush: true, corner: 0.5 inch)
  // why: a side panel folds back from each end of the leaning panel, out of sight, and carries the two bolts into the post
  // why: each side panel stops short of the rounded corner above it and of the bend below it
  left_end = flange(back.side(left), foot, angle: -90 deg, radius: bend, flush: true, inset: 0.6 inch)
  right_end = flange(back.side(right), foot, angle: -90 deg, radius: bend, flush: true, inset: 0.6 inch)
  // The side panels stop short of the wall, and level with the underside of the ledge
  sketch trim_plan on yz {{ away = polygon([[-gap, -3 inch], [3 inch, -3 inch], [3 inch, 15 inch], [-gap, 15 inch]]) + polygon([[-foot + 0.45 inch, -sheet], [3 inch, -sheet], [3 inch, -5 inch], [-foot + 0.45 inch, -5 inch]]) }}
  trim = cut(trim_plan)
  // why: both bolts are low, where there is room behind the panel for a hand and a short hex key from below
  left_holes = hole(left_end.end, at: [[0, -slot, 1.25 inch], [0, -slot, 4.5 inch]], d: 0.28 inch, depth: sheet)
  right_holes = hole(right_end.end, at: [[0, -slot, 1.25 inch], [0, -slot, 4.5 inch]], d: 0.28 inch, depth: sheet)

  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1])
  frame left_bolts = axis(left_holes, at: left_end.end)
  frame right_bolts = axis(right_holes, at: right_end.end)
}}""")


def model_B():
    def post(a, n, x, L, tether, tall='tall'):
        yc = '-off - 0.5 inch'
        a.put(f'post_{n}', 'post.part', x, yc, 'foot', 'foot', Z, f'length: {tall}', L=L)
        # the foot bar lies on two leveling feet and runs forward from the wall
        a.put(f'foot_bar_{n}', 'bar.part', x, '-off', 'foot - 0.5 inch', 'foot', FWD, f'length: {g(FB)} inch', L=FB)
        a.put(f'foot_bar_{n}_tip', 'end_cap.part', x, f'-off - {g(FB)} inch', 'foot - 0.5 inch', 'seat', FWD)
        for k, y in (('back', 1.5), ('front', FB - 1)):
            a.put(f'foot_{n}_{k}', 'foot.part', x, f'-off - {g(y)} inch', 'foot - 1 inch', 'head', Z, 'tall: 0.75 inch, stud: 0.3 inch')
        a.put(f'foot_plate_{n}_a', 'corner_plate.part', f'{x} + 0.5 inch', '-off', 'foot - 1 inch', 'seat', 'z: [1, 0, 0], x: [0, -1, 0]')
        a.put(f'foot_plate_{n}_b', 'corner_plate.part', f'{x} - 0.5 inch', '-off', 'foot - 1 inch', 'seat', 'z: [-1, 0, 0], x: [0, 0, 1]')
        a.put(f'bumper_{n}', 'bumper.part', x, '-off', f'foot + {tall} - 5 inch', 'seat', 'z: [0, 1, 0], x: [1, 0, 0]')
        if tether:
            a.put(f'tether_{n}', 'tether.part', x, 0, f'foot + {tall}', 'seat')
        else:
            a.put(f'top_{n}', 'end_cap.part', x, yc, f'foot + {tall}', 'seat')
    a = Asm('desk_wall', 'Shelves over the desk', wall_head(True, 77.25))
    a.note('why: each post stands on a foot bar and leans on the wall through a padded bumper, so no screw carries any weight')
    a.note(f'why: the foot bars are {g(FB)} in long, the shortest that puts the middle of the front foot at or past the front of the deepest shelf')
    a.note('why: the posts stop 1 in above the side panels of the top row. The first and last of these three have a tether strap to a stud, which is meant to stop the wall tipping')
    for i in range(3):
        post(a, i + 1, xs(i), 77.25, i in (0, 2))
    a.note('why: all three kinds of folded shelf bolt straight to the sides of the posts with the same four bolts, so any of them can swap places later')
    a.note('why: the shallow display shelf has the lowest row, where a deep shelf would be at head height over the desk')

    def sh(name, file, x, z):
        a.put(name, file, x, 0, z, 'seat', Z, 'width: bay - 1.12 inch, slot: off + 0.5 inch')
        a.on(name, ['left_bolts', 'right_bolts'], 'bolt.part', 2, 'grip: 0.238 inch, washer: 0.05 inch', tag='shelfbolt')
    for i, c in enumerate('ab'):
        x = f'{i + .5:g} * bay'
        sh(f'low_{c}', 'display_shelf.part', x, 'row_1'); sh(f'mid_{c}', 'panel_shelf.part', x, 'row_2'); sh(f'high_{c}', 'pot_shelf.part', x, 'row_3')
    a.raw('  frame first = place(origin: [0, 0, 0], z: [0, 0, 1])\n')
    a = Asm('media_wall', 'Shelves around the TV', wall_head(False, 53.25))
    post(a, 1, xs(1), 53.25, False)
    post(a, 2, xs(2), 53.25, True)
    post(a, 3, xs(3), 25.25, False, 'low')
    a.note('rough: the tether on the post at the end of the crossbar reaches sideways to the nearest stud. Find your studs first')
    a.note('why: a bought steel shelf drops between two arms and bolts through its end flanges into the slots in the sides of the arms, two bolts an end, so nothing clamps or hooks. Neighbours share an arm')
    a.note('why: an arm is as long as a shelf is deep, so its capped tip sits just behind the front edge of the shelf and never sticks out past it')
    a.note('The first arms of both rows are on the last post of the desk bays')
    for r in (1, 2):
        for i in range(4):
            arm(a, f'arm_{r}_{i}', xs(i), f'row_{r}', 12)
    for i, c in enumerate('abc'):
        for r, nm in ((1, 'low'), (2, 'mid')):
            a.put(f'{nm}_{c}', 'steel_shelf.part', f'{i + .5:g} * bay', '-front - 0.15 inch', f'row_{r}', 'seat', Z, 'width: bay - 1.19 inch')
    a.note('why: the TV hangs on this bar, which is bolted across three posts with a corner bracket above and below at each')
    a.put('crossbar', 'bar.part', '-0.5 inch', '-front - 0.5 inch', 'tv_bar', 'foot', ALONG, 'length: 2 * bay + 1 inch', tag='tv', L=75)
    for i in range(3):
        a.put(f'cross_over_{i}', 'corner_bracket.part', xs(i), '-front', 'tv_bar + 0.5 inch', 'seat', 'z: [0, 0, 1], x: [-1, 0, 0]', tag='tv')
        a.put(f'cross_under_{i}', 'corner_bracket.part', xs(i), '-front', 'tv_bar - 0.5 inch', 'seat', 'z: [0, 0, -1], x: [1, 0, 0]', tag='tv')
    a.note("why: a short piece of the same bar on the middle post, so the bottom rail of the TV's mount has something to bolt to at the same depth")
    a.put('tv_spacer', 'bar.part', 'bay - 1.5 inch', '-front - 0.5 inch', 'tv_bar - 8 inch', 'foot', ALONG, 'length: 3 inch', tag='tv', L=3)
    a.put('tv_spacer_under', 'corner_bracket.part', 'bay', '-front', 'tv_bar - 8.5 inch', 'seat', 'z: [0, 0, -1], x: [1, 0, 0]', tag='tv')
    a.raw('  frame first = place(origin: [0, 0, 0], z: [0, 0, 1])\n')
    a = desk_head('Two plywood tops on a T-slot frame that bolts to three posts, so the desk also steadies the posts', 70.75, 48,
                  'why: the store cuts both tops from one 4 x 8 ft sheet: the jut across its width, and this one from what is left')
    a.raw('  let foot = 1 inch\n  // why: the jut frame ends this far short of the free end, so toes and chair wheels clear its legs\n  let tuck = 8 inch\n')
    desk_tops(a)
    a.note('Three long arms run from the posts to a front rail under the joint between the two tops')
    side = lambda n, x, y, zdir, xdir, tag='desk': a.put(n, 'corner_bracket.part', x, y, 'high - 0.5 inch', 'seat', f'z: [0, {zdir}, 0], x: [0, 0, {xdir}]', tag=tag)
    for i in range(3):
        x = 'first' if i == 0 else f'first + {xs(i)}'
        a.put(f'arm_{i + 1}', 'bar.part', x, '-front', 'high - 0.5 inch', 'foot', FWD, 'length: seam - 0.5 inch - front', L=24.725)
        a.put(f'arm_{i + 1}_under', 'corner_bracket.part', x, '-front', 'high - 1 inch', 'seat', 'z: [0, 0, -1], x: [1, 0, 0]')
        a.put(f'arm_{i + 1}_plate', 'corner_plate.part', f'{x} + 0.5 inch', '-off', 'high', 'seat', 'z: [1, 0, 0], x: [0, 0, -1]')
        s = -1 if i == 2 else 1
        side(f'arm_{i + 1}_tip', f'{x} {"+" if s > 0 else "-"} 0.5 inch', '-seam + 0.5 inch', 1, s)
    a.put('front_rail', 'bar.part', 'first - 0.5 inch', '-seam', 'high - 0.5 inch', 'foot', ALONG, 'length: 2 * bay + 1 inch', L=65)
    a.note('why: the legs stand 2 in in from the ends of the rails, so their plates clear the arms')
    for n, x, mir in (('front_left', 'first + 2 inch', False), ('front_right', 'first + 2 * bay - 2 inch', True)):
        a.put(n + '_leg', 'bar.part', x, '-seam', 'foot', 'foot', Z, 'length: high - 1 inch - foot', L=25.5)
        a.put(n + '_foot', 'foot.part', x, '-seam', 'foot', 'head')
        a.put(n + '_plate', 'corner_plate.part', f'{x} {"+" if mir else "-"} 0.5 inch', '-seam + 0.5 inch', 'high', 'seat', 'z: [0, 1, 0], x: [-1, 0, 0]' , mirror=not mir)
    a.note('The jut has its own two rails, an end rail and two legs')
    yend = '-seam - jut + tuck'
    for n, x, s in (('jut_left', 'first + 2 * bay - 21 inch', 1), ('jut_right', 'first + 2 * bay', -1)):
        a.put(n + '_rail', 'bar.part', x, '-seam - 0.5 inch', 'high - 0.5 inch', 'foot', FWD, 'length: jut - tuck - 1 inch', tag='jut', L=39)
        side(n + '_near', f'{x} {"+" if s > 0 else "-"} 0.5 inch', '-seam - 0.5 inch', -1, -s, 'jut')
        side(n + '_far', f'{x} {"+" if s > 0 else "-"} 0.5 inch', f'{yend} + 0.5 inch', 1, s, 'jut')
    a.put('end_rail', 'bar.part', 'first + 2 * bay - 21.5 inch', yend, 'high - 0.5 inch', 'foot', ALONG, 'length: 22 inch', tag='jut', L=22)
    for n, x, mir in (('end_left', 'first + 2 * bay - 19 inch', False), ('end_right', 'first + 2 * bay - 2 inch', True)):
        a.put(n + '_leg', 'bar.part', x, yend, 'foot', 'foot', Z, 'length: high - 1 inch - foot', tag='jut', L=25.5)
        a.put(n + '_foot', 'foot.part', x, yend, 'foot', 'head', tag='jut')
        a.put(n + '_plate', 'corner_plate.part', f'{x} {"+" if mir else "-"} 0.5 inch', f'{yend} + 0.5 inch', 'high', 'seat', 'z: [0, 1, 0], x: [-1, 0, 0]', tag='jut', mirror=not mir)
    a.note('Small brackets hold the tops down on the frame')
    tie(a, 'tie_1', 'first + 10 inch', '-seam + 0.5 inch', '+y'); tie(a, 'tie_2', 'first + bay + 10 inch', '-seam + 0.5 inch', '+y'); tie(a, 'tie_3', 'first + 2 * bay - 10 inch', '-seam + 0.5 inch', '+y')
    tie(a, 'tie_4', 'first + 0.5 inch', '-front - 8 inch', '+x'); tie(a, 'tie_5', 'first + 2 * bay - 0.5 inch', '-front - 8 inch', '-x')
    for k, y in ((6, 10), (7, 30)):
        tie(a, f'tie_{k}', 'first + 2 * bay - 20.5 inch', f'-seam - {y} inch', '+x', 'jut')
        tie(a, f'tie_{k + 2}', 'first + 2 * bay - 0.5 inch', f'-seam - {y} inch', '-x', 'jut')
    a.raw('  frame corner = place(origin: [0, 0, 0], z: [0, 0, 1])\n')
    finish_main()


def model_C():
    def sh(a, name, kind, x, z):
        a.put(name, f'{kind}_shelf.part', x, 0, z, 'seat', Z, 'width: bay - 1.12 inch, depth: deep, slot: off + 0.5 inch')
        a.on(name, ['left_bolts', 'right_bolts'], 'bolt.part', 2, 'grip: 0.196 inch, washer: 0.05 inch', tag='shelfbolt')

    def tray(a, name, x, z):
        a.put(name, 'tray.part', x, 0, z, 'seat', Z, 'width: bay - 1.1 inch, depth: deep - 0.3 inch, reach: front')
    AL_ = 10.3
    a = Asm('desk_wall', 'Shelves over the desk', wall_head(True, 81.5))
    for i in range(3):
        floor_post(a, i + 1, xs(i), 'tall', 81.5, (35, 75))
        covers(a, i + 1, xs(i), 82.5, [(25.5, 27.5), (44, 46), (70, 72), (35.6, 36.4), (75.6, 76.4)])
    a.note('why: the low and top rows are flush trays on short bar arms, and the middle row is a side-panel shelf for books')
    for r in (1, 3):
        for i in range(3):
            arm(a, f'arm_{r}_{i + 1}', xs(i), f'row_{r}', AL_)
    for i, c in enumerate('ab'):
        x = f'{i + .5:g} * bay'
        tray(a, f'low_{c}', x, 'row_1'); sh(a, f'mid_{c}', 'panel', x, 'row_2'); tray(a, f'high_{c}', x, 'row_3')
    a.raw('  frame first = place(origin: [0, 0, 0], z: [0, 0, 1])\n')
    a = Asm('media_wall', 'Shelves around the TV', wall_head(False, 62, 24.5))
    floor_post(a, 1, 'bay', 'short', 24.5, (15,), short=True)
    covers(a, 1, 'bay', 25.5, [(15.6, 16.4)])
    for i in (2, 3, 4):
        floor_post(a, i, xs(i), 'tall', 62, (31, 57))
        covers(a, i, xs(i), 63, [(40, 42), (31.6, 32.4), (57.6, 58.4)])
    for i in (2, 3, 4):
        arm(a, f'arm_3_{i}', xs(i), 'row_3', AL_)
    for i, c in enumerate('abcd'):
        x = f'{i + .5:g} * bay'
        sh(a, f'low_{c}', 'panel', x, 'row_1'); sh(a, f'mid_{c}', 'slim', x, 'row_2')
    tray(a, 'high_c', '2.5 * bay', 'row_3'); tray(a, 'high_d', '3.5 * bay', 'row_3')
    a.raw('  frame first = place(origin: [0, 0, 0], z: [0, 0, 1])\n')
    a = desk_head('Two birch tops make one desk: along the main wall, and a jut into the room from its far end', 74, 50,
                  'why: the true sizes of the 6 ft and 4 ft butcher blocks, so nothing needs cutting')
    desk_tops(a)
    a.note('why: bought screw-on legs are the cheap way to hold up the front. The jut stands on four of its own, and one more holds the free corner of the main top')
    a.put('leg_1', 'leg.part', 'start + 3 inch', '-back - deep + 3 inch', 'high', 'top', Z, 'tall: high')
    for k, (x, y) in enumerate((('far - deep + 3 inch', '-seam - 3 inch'), ('far - 3 inch', '-seam - 3 inch'), ('far - deep + 3 inch', '-seam - jut + 3 inch'), ('far - 3 inch', '-seam - jut + 3 inch'))):
        a.put(f'leg_{k + 2}', 'leg.part', x, y, 'high', 'top', Z, 'tall: high', tag='jut')
    a.put('join_1', 'mending_plate.part', 'far - deep + 8 inch', '-seam', 'high', 'seat', Z, tag='jut')
    a.put('join_2', 'mending_plate.part', 'far - 8 inch', '-seam', 'high', 'seat', Z, tag='jut')
    a.note('The back of the main top rests on bar arms off the posts')
    for i in range(3):
        x = 'first' if i == 0 else f'first + {xs(i)}'
        arm(a, f'arm_{i + 1}', x, 'high', AL_, cap=False, tag='desk')
        tie(a, f'tie_arm_{i + 1}', x + ' + 0.5 inch', '-front - 6 inch', '+x')
    a.raw('  frame corner = place(origin: [0, 0, 0], z: [0, 0, 1])\n')
    finish_main()


def model():
    for f in glob.glob(P + '*.part.txt') + glob.glob(P + '*.asm.txt'):
        os.remove(f)
    parts()
    if V == 'B':
        parts_B()
    {'D': model_D, 'A': model_A, 'B': model_B, 'C': model_C}[V]()
    for a in ASM.values():
        a.write()
    c = count()
    by = {}
    for (f, t, L), n in sorted(c.items(), key=lambda kv: (kv[0][0], str(kv[0][2]))):
        by[f] = by.get(f, 0) + n
    json.dump({'by_part': by, 'detail': [[f, t, L, n] for (f, t, L), n in sorted(c.items(), key=lambda kv: (kv[0][0], kv[0][1], str(kv[0][2])))]},
              open(os.path.dirname(os.path.abspath(__file__)) + f'/counts-{V}.json', 'w'), indent=1)
    print(V, 'bodies', sum(by.values()), by)
    return c


if __name__ == '__main__':
    if WHAT in ('model', 'all'):
        model()
    if WHAT in ('try', 'costs', 'all'):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import tabs
        tabs.run(V, P, WHAT, sys.modules[__name__])
