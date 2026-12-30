"""Uprights only, no shelves yet: the posts that fill the wall right of the TV, and the legs for a short desk return under the first window.
Run: python build_uprights.py (needs cadquery). Writes uprights.step, cut-list.csv and layout.json next to this file.
Inches. x runs along the main wall from the window wall, y = 0 is the main wall with the room at -y, z is up: the same frame as Design B.
Sizes and hardware are Design B's own (project/post, bar, foot, corner_plate, bumper, tether, end_cap)."""
import csv, json, os
import cadquery as cq
HERE = os.path.dirname(os.path.abspath(__file__))
OFF, FOOT, BAR = 0.7, 1.75, 14.25          # post off the wall, floor to post bottom, floor bar length
TALL = 77.25                               # same as the posts over the desk, so the tops line up at 79 in
RIGHT = [160.0, 197.0, 222.0]              # new posts. The first two replace Design B's 53.25 and 25.25 in ones
KEPT = [(22.0, TALL), (54.0, TALL), (86.0, TALL), (123.0, 53.25)]     # Design B posts that stay as they are
UNDER, LEG_FOOT = 27.5, 1.0                # desk underside, leveling foot
LEG = UNDER - 1 - LEG_FOOT                 # the rail on top of a leg is 1 in tall
SHARED = (24.0, -26.925)                   # Design B's front left desk leg, also the inside corner of the wrap
WINDOW = (-23.0, -54.0)                    # the first window, nearest the main wall
COVER = 2 / 3                              # how much of it the desk crosses. A standing desk keeps the space past that
END = round(WINDOW[0] + COVER * (WINDOW[1] - WINDOW[0]), 1)
MAIN_X, MAIN_Y = 18.1, -26.9               # left end and front edge of Design B's main desk top
# the return is one board, notched around the corner of the main top so there is no gap beside the column
WRAP = [(1.5, -19.1), (MAIN_X - .05, -19.1), (MAIN_X - .05, MAIN_Y - .05), (26.5, MAIN_Y - .05), (26.5, END), (1.5, END)]
X_BACK, X_FRONT, Y_END = 4.0, 24.0, round(END + 2, 1)
LEGS = [('back corner', X_BACK, -21.5), ('back end', X_BACK, Y_END), ('front end', X_FRONT, Y_END)]
SLOT = [(.51, -.128), (.51, .128), (.413, .128), (.413, .292), (.355, .292), (.17, .118), (.17, -.118), (.355, -.292), (.413, -.292), (.413, -.128)]
def box(x0, x1, y0, y1, z0, z1): return cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
def bar(L):
    b = cq.Workplane('XY').rect(1, 1).extrude(L).cut(cq.Workplane('XY').circle(.1).extrude(L))
    s = cq.Workplane('XY').polyline(SLOT).close().extrude(L)
    for k in range(4): b = b.cut(s.rotate((0, 0, 0), (0, 0, 1), 90 * k))
    return b
def foot(tall): return cq.Workplane('XZ').polyline([(0, 0), (.625, 0), (.625, .2), (.3, .45), (.3, tall), (0, tall)]).close().revolve(360, (0, 0, 0), (0, 1, 0))
def cap(): return cq.Workplane('XY').rect(1, 1).extrude(.12).edges('|Z').fillet(.12)
def plate():
    """Flat 90 degree plate joining the post to its floor bar. Its inside corner points up and forward; x = 0 is the post's side."""
    p = cq.Workplane('YZ').polyline([(0, 0), (-3, 0), (-3, 1), (-1, 1), (-1, 3), (0, 3)]).close().extrude(.188)
    return p.union(cq.Workplane('YZ', origin=(.188, 0, 0)).pushPoints([(-1.45, .5), (-2.5, .5), (-.5, 1.45), (-.5, 2.5)]).circle(.22).extrude(.12))
def wall_post(x, L, tether=True):
    """One post on its floor bar, as a list of (part, solid)"""
    y = -OFF - .5; P = plate().translate((0, -OFF, FOOT - 1))
    o = [('post', bar(L).translate((x, y, FOOT))), ('floor bar', bar(BAR).rotate((0, 0, 0), (1, 0, 0), 90).translate((x, -OFF, FOOT - .5))),
         ('floor bar cap', cap().rotate((0, 0, 0), (1, 0, 0), 90).translate((x, -OFF - BAR, FOOT - .5))),
         ('back foot', foot(.75).translate((x, -OFF - 1.5, 0))), ('front foot', foot(.75).translate((x, -OFF - 13.25, 0))),
         ('plate right', P.translate((x + .5, 0, 0))), ('plate left', P.mirror('YZ').translate((x - .5, 0, 0))),
         ('bumper', box(x - .5, x + .5, -OFF, 0, FOOT + L - 6, FOOT + L - 4))]
    if tether: o.append(('tether', box(x - .375, x + .375, -1.5, 0, FOOT + L, FOOT + L + .08).union(box(x - .375, x + .375, -.08, 0, FOOT + L, FOOT + L + 1.5))))
    return o
def desk_leg(x, y): return [('leg', bar(LEG).translate((x, y, LEG_FOOT))), ('foot', foot(LEG_FOOT).translate((x, y, 0)))]
def new_parts():
    return [(f'post at {x:g} in', wall_post(x, TALL)) for x in RIGHT] + [(f'desk leg {n}', desk_leg(x, y)) for n, x, y in LEGS]
# prices are Design B's: TNUTZ, December 29, 2026, before tax and freight. The last four are estimates
STOCK = lambda L: .26 * L + .50
n, m = len(RIGHT), len(LEGS)
CUTS = [('T-slot post, 1 in, 10 series (EX-1010)', TALL, n, STOCK(TALL), 'Right of the TV'), ('T-slot floor bar (EX-1010)', BAR, n, STOCK(BAR), 'Right of the TV'), ('T-slot desk leg (EX-1010)', LEG, m, STOCK(LEG), 'Desk return'),
        ('Flat 90 degree plate (JP-010-G) with 4 bolts and nuts', '', 2 * n, 4.20 + 4 * .31, 'Right of the TV'), ('Leveling foot (LF-010-A) with a slot nut', '', 2 * n, 1.75 + .16, 'Right of the TV'),
        ('Leveling foot (LF-010-A), with the leg end tapped M6', '', m, 1.75 + .75, 'Desk return'), ('Anti-tip tether to a stud (estimate)', '', n, 2.50, 'Right of the TV'), ('Padded wall bumper (estimate)', '', n, 1.00, 'Right of the TV'), ('End cap (estimate)', '', n, .35, 'Right of the TV')]
if __name__ == '__main__':
    asm = cq.Assembly(name='uprights'); flat = []
    for g, ps in new_parts():
        a = cq.Assembly(name=g.replace(' ', '_'))
        for k, s in ps: a.add(s, name=(g + ' ' + k).replace(' ', '_') + '_part', color=cq.Color(.79, .8, .82)); flat.append((g, k, s.val()))
        asm.add(a, name=a.name)
    bad = [(g, k) for g, k, s in flat if not s.isValid()]; hits = []
    for i in range(len(flat)):
        for j in range(i + 1, len(flat)):
            A, B = flat[i][2].BoundingBox(), flat[j][2].BoundingBox()
            if min(A.xmax, B.xmax) - max(A.xmin, B.xmin) > .001 and min(A.ymax, B.ymax) - max(A.ymin, B.ymin) > .001 and min(A.zmax, B.zmax) - max(A.zmin, B.zmin) > .001:
                v = flat[i][2].intersect(flat[j][2]).Volume()
                if v > 1e-4: hits.append((flat[i][:2], flat[j][:2], round(v, 4)))
    print(len(flat), 'pieces; invalid:', bad, 'overlaps:', hits)
    asm.export(os.path.join(HERE, 'uprights.step'))
    with open(os.path.join(HERE, 'cut-list.csv'), 'w', newline='', encoding='utf8') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(['Part', 'Length (in)', 'Qty', 'Each ($)', 'Total ($)', 'For'])
        for p, L, q, c, z in CUTS: w.writerow([p, L, q, f'{c:.2f}', f'{q * c:.2f}', z])
    t = {z: round(sum(q * c for _, _, q, c, y in CUTS if y == z), 2) for z in ('Right of the TV', 'Desk return')}
    # what Design B already counted for the posts at 160 and 197 in: two shorter posts, two sets of hardware, and one tether
    had = STOCK(53.25) + STOCK(25.25) + 2 * (STOCK(BAR) + 2 * 5.44 + 2 * 1.91 + 1.35) + 2.50
    print(t, 'all', round(sum(t.values()), 2), 'added to Design B', round(sum(t.values()) - had, 2))
    json.dump(dict(right=RIGHT, tall=TALL, legs=LEGS, leg=LEG, wrap=WRAP, end=END, cost=t, added=round(sum(t.values()) - had, 2)), open(os.path.join(HERE, 'layout.json'), 'w'), indent=1)
