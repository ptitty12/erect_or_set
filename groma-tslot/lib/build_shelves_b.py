# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Angled shelves, corners, wall washer and slide-on bookend. Parts (c) the Groma project, changed for T-slot posts.
Usage: python -I build_shelves_b.py <groma folder> [slug ...]    Each slug takes 10 to 60 s."""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tslot as t
import cadquery as cq

SRC = Path(sys.argv[1]) / 'parts'
ROOT = Path(__file__).resolve().parents[1]
MM, STEEL, R = 25.4, 0.2836, 0.158        # lb/in3, inside bend radius in Groma's files
WALL = 1.7                                # post front face to wall
BIG = 60


def r3(v): return round(v, 3)
def bend_loss(th): return 2 * (R + th) - math.pi / 2 * (R + .42 * th)     # 90 degree bend, outside sizes to flat
def symdiff(a, b): return float(t.volume(a.cut(b)) + t.volume(b.cut(a))) if a.solids().size() and b.solids().size() else 99.
def shift(w, dx=0, dy=0, dz=0): return w.translate((dx * MM, dy * MM, dz * MM))


def scale_ends(wp, d, slope=0., x=.15):
    """Move each end out by d (in if negative), taking plain section from beside the middle.
    slope = dz/dx of the deck, so a sloped deck still meets itself. t.resize() ignores the slope.
    x clears the valley's middle bend, which ends at 0.067 in."""
    b = t.bounds(wp); Y = (b[2] - 1, b[3] + 1, b[4] - 1, b[5] + 1)
    out = wp.intersect(t.box(-x, x, *Y))
    for s in (1, -1):
        def side(p, q): return t.box(*sorted((s * p, s * q)), *Y)
        out = out.union(shift(wp.intersect(side(x + max(-d, 0), BIG)), s * d, 0, slope * d))
        if d > 0:
            f = wp.intersect(side(x, x + .02)).faces('<X' if s > 0 else '>X').vals()
            for q in f:
                out = out.union(cq.Workplane(obj=cq.Solid.extrudeLinear(q, cq.Vector(s * d * MM, 0, slope * d * MM))))
    return out.clean()


def sound(w):
    """add_tabs can leave a face the kernel calls invalid, because Groma's sheet is a hair off 0.1875 in. Heal it."""
    return w if all(x.isValid() for x in w.solids().vals()) else cq.Workplane(obj=w.solids().vals()[0].fix())


def deck_slope(w):
    """Rise per inch of the valley deck from the middle to the end. Groma's differs a little from size to size."""
    f = max(w.faces('%PLANE').vals(), key=lambda q: q.Area() * (.05 < abs(q.normalAt().x) < .5)); n = f.normalAt()
    return abs(n.x / n.z)


def same_as_groma(new, old, d):
    """Volume (in3) by which each end, in front of the tab, differs from Groma's after the move. Want 0."""
    x, worst = .16, 0.
    for s in (1, -1):
        def side(p): return t.box(*sorted((s * p, s * BIG)), -BIG, -.6, -BIG, BIG)
        a = new.intersect(side(x + max(d, 0)))
        b = shift(old.intersect(side(x + max(-d, 0))), s * d)
        worst = max(worst, symdiff(a, b))
    return round(worst, 5)


def blank(w, o, th):
    """Rough flat blank from the folded shape: (width, depth)."""
    b = t.bounds(w)
    if o.get('slope'):                                      # valley: develop the section across the bay
        sec = t.volume(w.intersect(t.box(-BIG, BIG, -4.01, -3.99, -BIG, BIG))) / .02 / th
        low = t.bounds(w.intersect(t.box(-BIG, BIG, -4.01, -3.99, -BIG, BIG)))[5]
        return [round(sec + 2 * (b[5] - low), 1), round(b[3] - b[2], 1)]
    dev = t.volume(w.intersect(t.box(5, 5.02, -BIG, BIG, -BIG, BIG))) / .02 / th      # length of the deck, lips flat
    a = math.radians(o['deck']); e = (math.cos(a), math.sin(a))
    sl = w.intersect(t.box(b[1] - .03, b[1] + 1, -BIG, BIG, -BIG, BIG))
    ed = [(p.y / MM, p.z / MM) for k in sl.edges().vals() for p in (k.positionAt(i / 8) for i in range(9))]
    dk = w.intersect(t.box(5, 5.02, *o['back'], -BIG, BIG)); db = t.bounds(dk)
    # top (or outside) of the deck at its back edge
    y0, z0 = db[3], db[5] if o['deck'] >= 0 else db[4]
    n = (e[1], -e[0])
    v = [(y - y0) * n[0] + (z - z0) * n[1] for y, z in ed]; u = [(y - y0) * e[0] + (z - z0) * e[1] for y, z in ed]
    return [round(b[1] - b[0] + 2 * max(abs(max(v)), abs(min(v))) - 2 * bend_loss(th), 1),
            round(max(max(u), 0) + max(dev, -min(u)), 1)]


GAP = ('There is 0.06 in of air between each end and the post. A 1/16 in washer on each bolt, between shelf and post, '
       'fills it so the bolts do not bend the ends outward. ')
SPAN = 'The 37 in size is wider than anything Groma offers. Its sag and strength have not been checked. '
LOAD = 'Nothing here has been built or load tested. '
SH = {
 'tilted-shelf': dict(name='Tilted shelf', line='A shelf that slopes down to a front lip, for shoes and magazines.', deck=20, back=(-1, 0),
    bends=3, tab=(-8.4, .5), holes=(-7.75, 0), group='shelves', notes='The bolts go in from under the shelf.'),
 'display-shelf': dict(name='Display shelf', line='A face that leans back 15 degrees, with a ledge, for books and records shown cover out.', deck=75, back=(-3, 0),
    bends=3, tab=(-7.3, 1.4), holes=(-6.5, .75), group='shelves',
    notes='The bolts sit behind the leaning face. Reach the top ones from above and the bottom ones from below, with a short L key. A shelf close above will block the top ones, so fit this one first.'),
 'ridge-shelf': dict(name='Ridge shelf', line='A ridge that holds a magazine or an open book over it.', deck=-45, back=(-1.5, 0),
    bends=3, tab=(-3.4, .6), holes=(-2.9, .1), group='shelves', notes='Bolts are 3 in apart, because the end panels are short.'),
 'valley-shelf': dict(name='Valley shelf', line='A deck that dips to the middle, so books lean together without bookends.', deck=0, back=(-1, 0), slope=True,
    bends=3, tab=(-5.4, .8), holes=(-4.9, .3), group='shelves', th=.25, material='Mild steel, 1/4 in',
    notes='The dip keeps Groma\'s slope of about 1 in 8. The bolt is 5/8 in long and needs the 1/16 in washer: without it the tip may touch the bottom of the slot.'),
 'wall-washer': dict(name='Wall washer', line='A trough for a light bar that lights the wall above it.', deck=0, back=(-1, 0), rear=1,
    bends=4, tab=(-5.4, .6), holes=(-4.9, .1), group='lights',
    notes='Drawn open side down. Bolt it the other way up to light the wall above. The light, its power supply and the foam tape are Groma\'s picks: 26, 20 and 8 in bars for the 32, 24 and 16 in bays. No bar was picked for 37 in; the 26 in one fits with room left over.'),
}


def write(slug, d):
    (ROOT / 'catalog').mkdir(exist_ok=True)
    (ROOT / 'catalog' / (slug + '.json')).write_text(json.dumps(d, indent=1), encoding='utf-8')


def shelf(slug):
    o = SH[slug]; th = o.get('th', .1875); s = o.get('slope', 0.); src = SRC / slug
    out = ROOT / 'parts' / slug; out.mkdir(parents=True, exist_ok=True); sizes = {}
    for bay in (32, 24, 16, 37):
        base = min(bay, 32)
        g = t.load(src / f'{slug}-{base}-in.step')
        if t.bounds(g)[3] > 1:
            g = g.rotate((0, 0, 0), (0, 0, 1), 180)         # tilted 16 in is drawn turned round
        b = t.bounds(g); d = (bay - 1.12 - (b[1] - b[0])) / 2
        old = t.strip_hooks(g)
        s = deck_slope(old) if o.get('slope') else 0.
        n = shift(scale_ends(old, d, s), 0, 0, -s * d)     # keep the ends at Groma's height; a sloped deck's middle moves instead
        step = n.faces().size() - old.faces().size()       # 0 = every face still runs through the joint, so no step was made
        n = sound(t.add_tabs(n, *o['tab'], o['holes'], thick=th))
        p = out / f'{slug}-{bay}-in.step'; t.save(n, p); n = t.load(p)          # check the file, not the model in memory
        c = t.check_native(n, bay, o['holes'])
        c['ends_differ_from_groma_in3'] = same_as_groma(n, old, d)
        c['extra_faces_at_joint'] = step
        # the bolt head and washer (0.56 in across) lie flat on the inside of the tab
        c['bolt_head_overlap_in3'] = round(sum(t.overlap(n, cq.Workplane('YZ').center(.25 * MM, z * MM).circle(.28 * MM).extrude(.2 * MM)
              .translate(((k * ((bay - 1.12) / 2 - th) - (.201 if k > 0 else -.001)) * MM, 0, 0))) for k in (1, -1) for z in o['holes']), 5)
        c['ok'] = bool(c['ok'] and step == 0 and c['ends_differ_from_groma_in3'] < .002 and c['bolt_head_overlap_in3'] < 1e-4)
        b = t.bounds(n); front = round(WALL - .25 - b[2], 1)
        sizes[str(bay)] = dict(files=[dict(path=p.relative_to(ROOT).as_posix(), qty=1, source='ours', material=f"steel-{'0.25' if s else '0.188'}",
            blank_in=blank(n, o, th), bends=o['bends'], holes_tapped=0, countersinks=0, weight_lb=round(t.volume(n) * STEEL, 1))],
            size_in=[round(b[1] - b[0], 2), round(b[3] - b[2], 2), round(b[5] - b[4], 2)], front_from_wall_in=front,
            hardware=[dict(id='bolt-1/4-20x5/8+nut' if s else 'bolt-1/4-20x1/2+nut', qty=4), dict(id='washer-1/4-1/16-thick', qty=4)]
              + ([dict(id='led-bar-%d-in' % {32: 26, 24: 20, 16: 8, 37: 26}[bay], qty=1), dict(id='led-supply-plug-in', qty=1), dict(id='foam-tape-1/2-in', qty=1)] if slug == 'wall-washer' else []),
            check=c)
        print(slug, bay, d, c, sizes[str(bay)]['files'][0]['blank_in'], 'front', front, flush=True)
    write(slug, dict(slug=slug, name=o['name'], group=o['group'], line=o['line'], groma=slug, fit='bolt-on', also_fits=['hook-strip'],
        material=o.get('material', 'Mild steel, 3/16 in'), process=f"laser cut, {o['bends']} bends, zinc plated",
        changes=['Hooks cut off.', 'Each end panel carries back beside the post, with two bolt holes.',
                 f"Narrowed by {0.4 if s else 0.34} in so it drops between the posts" + (', along its slope.' if s else '.'), 'Added a 37 in size.'],
        warning=LOAD + SPAN.strip(), notes=GAP + o['notes'] + ' On the hook strip, use Groma\'s own file. That works for 32, 24 and 16 in bays only.', sizes=sizes))


# ---------------------------------------------------------------- corners
# Groma draws corners with the main wall along x and the second wall's slotted plate 0.1875 in along x, facing +x.
def to2(w):   # a part drawn for the main wall, turned onto the second wall
    return shift(w.rotate((0, 0, 0), (0, 0, 1), 90), .1875, 0, 0)
def from2(w): return shift(w, -.1875, 0, 0).rotate((0, 0, 0), (0, 0, 1), -90)
TAB, HOLES = (-5.4, .6), (-4.9, .1)
PANEL = 23.8125        # the plain arm is drawn with its panel this far down the second wall


def arm_tab(a):
    """a = arm in main-wall position, panel centred on x = 0."""
    a = t.strip_hooks(a)
    tab = t.box(-.09375, .09375, -.6, .65, *TAB).edges('|X and >Y').fillet(.25 * MM)
    for z in HOLES:
        tab = tab.cut(cq.Workplane('YZ').center(.25 * MM, z * MM).circle(t.HOLE / 2 * MM).extrude(4 * MM, both=True))
    return a.union(tab).clean()


def pins(xface, side):
    """Bolt shanks through a panel whose post-side face is at xface; side = +1 when the post is at larger x."""
    x0, x1 = sorted((xface - side * .19, xface + side * .3125))
    return [cq.Workplane('YZ').center(.25 * MM, z * MM).circle(.125 * MM).extrude((x1 - x0) * MM).translate((x0 * MM, 0, 0)) for z in HOLES]


def fit(parts, posts, bolts, screws):
    """Every pair of bodies must share no metal, every bolt must be clear, every part must be one sound body."""
    keys = list(parts); P = list(parts.values()); r = {}
    r['valid'] = all(len(p.solids().vals()) == 1 and p.solids().vals()[0].isValid() for p in P)
    r['post_overlap_in3'] = round(sum(t.overlap(p, q) for p in P for q in posts), 5)
    r['post_to_post_overlap_in3'] = round(sum(t.overlap(p, q) for i, p in enumerate(posts) for q in posts[:i]), 5)
    r['part_overlap_in3'] = round(sum(t.overlap(p, q) for i, p in enumerate(P) for q in P[:i]), 5)
    r['bolt_overlap_in3'] = round(sum(t.overlap(b, q) for b in bolts for q in P + posts), 5)
    r['bolts'] = len(bolts)
    r['screw_overlap_arm_in3'] = round(sum(t.overlap(b, p) for b in screws for k, p in zip(keys, P) if k != 'shelf'), 5)
    r['screws'] = len(screws)
    r['ok'] = r['valid'] and all(v < 1e-3 for k, v in r.items() if k.endswith('in3'))
    return r


def screw(x, y): return cq.Workplane('XY').center(x * MM, y * MM).circle(2.0).extrude(.5 * MM).translate((0, 0, .5 * MM))


def corner(slug):
    src = SRC / slug; out = ROOT / 'parts' / slug; out.mkdir(parents=True, exist_ok=True)
    plain = arm_tab(shift(from2(t.load(src / 'corner-arm.step')), PANEL))           # flange toward +x
    post = lambda x: t.post(x, -8, 3, -.25)
    asm = {}; bolts = []; posts = []
    outside = slug.endswith('outside')
    if outside:
        g = t.load(src / 'corner-outside.step'); mirr = arm_tab(t.load(src / 'corner-arm-mirrored.step'))
        asm = {'shelf': g, 'a': shift(plain, -24), 'b': shift(mirr, -1.25), 'c': to2(shift(plain, 1.4375)), 'd': to2(shift(mirr, 24.1875))}
        for x, side, two in ((-24, -1, 0), (-1.25, -1, 0), (1.4375, 1, 1), (24.1875, 1, 1)):
            f = x + side * .09375; m = to2 if two else (lambda w: w)
            posts.append(m(post(f + side * .56))); bolts += [m(q) for q in pins(f, side)]
        screws = [screw(-23.252, -5.098), screw(-1.998, -5.098), screw(5.286, 2.186), screw(5.286, 23.439)]
        files = [('shelf', g, 1, 2, 4, 'groma'), ('arm', to2(shift(plain, -PANEL)), 2, 1, 0, 'ours'), ('arm-mirrored', mirr, 2, 1, 0, 'ours')]
        differ = None
    else:
        old = t.strip_hooks(t.load(src / ('corner-l.step' if slug.endswith('-l') else 'corner-deep.step')))
        g = t.add_tabs(old, *TAB, HOLES); b = t.bounds(g)
        front = t.box(-BIG, BIG, -BIG, -.6, -BIG, BIG)
        asm = {'shelf': g, 'a': to2(shift(plain, -PANEL))}
        posts = [post(b[0] - .56), post(b[1] + .56), to2(post(-PANEL - .09375 - .56))]
        bolts = pins(b[0], -1) + pins(b[1], 1) + [to2(q) for q in pins(-PANEL - .09375, -1)]
        screws = [screw(5.286, -23.064)]
        files = [('shelf', g, 1, 3, 1, 'ours'), ('arm', asm['a'], 1, 1, 0, 'ours')]
        differ = round(symdiff(g.intersect(front), old.intersect(front)), 5)
    c = fit(asm, posts, bolts, screws)
    if differ is not None:
        c['front_differs_from_groma_in3'] = differ; c['ok'] = c['ok'] and differ < .002
    L = bend_loss(.1875); rows = []
    for nm, w, q, bends, taps, who in files:
        b = t.bounds(w); p = out / f'{slug}-{nm}.step'
        if who == 'ours': t.save(w, p); assert all(x.isValid() for x in t.load(p).solids().vals()); path = p.relative_to(ROOT).as_posix()
        else: path = f'groma/parts/{slug}/corner-outside.step'
        if 'arm' in nm: bl = [round(8.07 + .906, 1), round(1.236 + 6.516 - L, 1)]
        elif outside: bl = [32.6, 32.6]             # rear flanges unfold inside the L's outline
        else: bl = [round(b[1] - b[0] + 2 * (6.704 - L), 1), round(23.906 - .256 + 1.375 - L, 1)]
        rows.append(dict(path=path, qty=q, source=who, material='steel-0.188', blank_in=bl, bends=bends, holes_tapped=taps, countersinks=0,
                         weight_lb=round(t.volume(w) * STEEL, 1)))
    allb = [t.bounds(w) for w in asm.values()]
    size = [r3(max(b[1] for b in allb) - min(b[0] for b in allb)), r3(max(b[3] for b in allb) - min(b[2] for b in allb)), 6.7]
    print(slug, c, size, [r['blank_in'] for r in rows], [(round((p.val().Center().x) / MM, 3), round(p.val().Center().y / MM, 3)) for p in posts], flush=True)
    room = 'In our room the corner column (about 16.6 in along the main wall and 17.4 in out, read off a photo) is in the way: '
    if outside:
        notes = ('Four posts, two on each wall, front faces 1.7 in from the wall. Post centres are 0.64 in and 23.4 in from the wall corner, along each wall, so each wall must run at least 23.9 in from the corner. '
                 'Posts stand on the far side of each arm; the two nearest the corner would run into each other on the near side. ' + room +
                 'its two faces are shorter than that, so this shelf does not fit round it as drawn. Use it on a longer outside corner, or have the two legs redrawn shorter. ')
        ch = ['The shelf itself is Groma\'s file, unchanged.', 'Hooks cut off all four arms. Each arm carries back beside its post, with two bolt holes.']
        nb = 8
    else:
        notes = ('Three posts, front faces 1.7 in from their wall. Main wall: post centres 1.2 in and 25.9 in from the second wall. Second wall: one post, centred 25.9 in from the main wall. '
                 'Any second post you add there to steady that side must stay clear of the shelf. ' + room +
                 'the nooks beside it are only 17.4 and 16.6 in deep and this needs 26.4 in clear on both walls. It suits a plain corner, such as the far end of the wall, once that is measured. ')
        ch = ['Hooks cut off the shelf and its arm.', 'Both shelf ends and the arm carry back beside the posts, with two bolt holes each.']
        nb = 6
    write(slug, dict(slug=slug, name={'l': 'Corner shelf, L', 'p': 'Corner shelf, deep', 'e': 'Corner shelf, outside'}[slug[-1]], group='corners',
        line={'l': 'An L-shaped shelf for an inside corner, 24 in each way.', 'p': 'An inside corner shelf, 24 in each way, cut straight across the front.',
              'e': 'A shelf that goes round an outside corner, 24 in each way.'}[slug[-1]],
        groma=slug, fit='bolt-on', also_fits=['hook-strip'], material='Mild steel, 3/16 in', process='laser cut, bent, zinc plated', changes=ch,
        warning=LOAD + 'The posts on the second wall need their own floor bars and tethers. How the two frames steady each other has not been checked.',
        notes=GAP + notes + 'The shelf is fixed to each arm by an M4 screw from below, as in Groma. Groma\'s own files also hang on the hook strip, with the posts about half an inch from these places.',
        sizes={'one': dict(files=rows, size_in=size, front_from_wall_in=round(WALL - .25 + 8.327, 1),
            hardware=[dict(id='bolt-1/4-20x1/2+nut', qty=nb), dict(id='washer-1/4-1/16-thick', qty=nb), dict(id='screw-m4x8-button', qty=4 if outside else 1)], check=c)}))
    return asm, posts


# ---------------------------------------------------------------- slide-on bookend
def bookend(_):
    g = t.load(SRC / 'slide-on-bookend/slide-on-bookend.step')
    two = t.load(SRC / 'two-way-shelf/two-way-shelf-32-in.step')
    two = t.add_tabs(t.resize(t.strip_hooks(two), 30.88), -5.0, .5, (-4.25, -.25))
    def test(w, sh, front, under):
        """Overlap when seated, and overlap when pushed 0.05 in down, up and back: each must hit, so it is held."""
        r = dict(solids=w.solids().size(), valid=all(s.isValid() for s in w.solids().vals()), shelf_overlap_in3=round(t.overlap(w, sh), 5))
        for k, d in dict(down=(0, 0, -.05), up=(0, 0, .05), back=(0, .05, 0)).items():
            r[f'held_{k}'] = bool(t.overlap(shift(w, *d), sh) > 1e-4)
        r['ok'] = bool(r['valid'] and r['solids'] == 1 and r['shelf_overlap_in3'] < 1e-4 and all(v for k, v in r.items() if k.startswith('held')))
        return r
    c = test(g, two, 0, 0); b = t.bounds(g); print('bookend 3/16', c, flush=True)
    bl = [round(5.947 + .372 + 2.647, 1), 7.4]
    base = dict(name='Slide-on bookend', group='shelves', groma='slide-on-bookend', fit='as-is', also_fits=['hook-strip'], material='Mild steel, 3/16 in',
                process='laser cut, 1 bend, zinc plated')
    def row(path, w, src, bl):
        return dict(files=[dict(path=path, qty=1, source=src, material='steel-0.188', blank_in=bl, bends=1, holes_tapped=0, countersinks=0, weight_lb=round(t.volume(w) * STEEL, 1))],
                    size_in=[r3(t.bounds(w)[i + 1] - t.bounds(w)[i]) for i in (0, 2, 4)], front_from_wall_in=10.7, hardware=[])
    write('slide-on-bookend', dict(base, slug='slide-on-bookend', line='Slides onto the front edge of a plain shelf and holds up a row of books.',
        changes=['None. Groma\'s file is used as it is.'], warning='Nothing here has been built or load tested.',
        notes='It grips 3/16 in steel with a plain front edge, with about 0.025 in of slack. Checked on our two-way shelf. The wall distance is for that shelf. For our 0.090 in shelves use the tall-grip version.',
        sizes={'one': dict(row('groma/parts/slide-on-bookend/slide-on-bookend.step', g, 'groma', bl), check=c)}))
    # taller grip: our 0.090 in shelves fold down 1 in at the front, so the foot must pass under that fold
    e = 1.0 + .0245 - (1.2126 - 1.0009); cut = 1.18
    lo = g.intersect(t.box(-1, 5, -BIG, BIG, -5, cut)); hi = g.intersect(t.box(-1, 5, -BIG, BIG, cut, 20))
    n = hi.union(shift(lo, 0, 0, -e))
    f = lo.intersect(t.box(-1, 5, -BIG, BIG, cut - .01, cut)).faces('>Z').vals()
    for q in f: n = n.union(cq.Workplane(obj=cq.Solid.extrudeLinear(q, cq.Vector(0, 0, -e * MM))))
    n = n.clean(); out = ROOT / 'parts/slide-on-bookend-tall-grip'; out.mkdir(parents=True, exist_ok=True)
    t.save(n, out / 'slide-on-bookend-tall-grip.step')
    res = {}
    for k in ('base_shelf', 'pot_shelf'):
        s = shift(t.load(ROOT.parent / 'shop-files' / f'{k}.step'), 0, 12 - 8.327, 1.2036)      # front edge and top where Groma's are
        res[k] = test(shift(n, 3 if k == 'pot_shelf' else 0), s, 0, 0); print('tall grip on', k, res[k], flush=True)
    c = dict(res['base_shelf'], pot_shelf=res['pot_shelf'], grip_opening_in=1.0245); c['ok'] = all(v['ok'] for v in res.values())
    r = row('parts/slide-on-bookend-tall-grip/slide-on-bookend-tall-grip.step', n, 'ours', [round(bl[0] + e, 1), 7.4]); r['front_from_wall_in'] = 12.9
    write('slide-on-bookend-tall-grip', dict(base, slug='slide-on-bookend-tall-grip', name='Slide-on bookend, tall grip', also_fits=[],
        line='The same bookend with a taller grip, for our 0.090 in folded shelves.',
        changes=['The strip down the front is 0.81 in longer, so the foot passes under the shelf\'s 1 in front fold.'],
        warning='Nothing here has been built or load tested.',
        notes='Fits base_shelf and pot_shelf in shop-files. It touches the folded edge from below in one line, not over a flat face, so it holds less firmly than Groma\'s. It does not fit the display shelf. On the pot shelf, keep it clear of the holes.',
        sizes={'one': dict(r, check=c)}))


JOBS = {**{k: shelf for k in SH}, 'corner-shelf-l': corner, 'corner-shelf-deep': corner, 'corner-shelf-outside': corner, 'slide-on-bookend': bookend}
if __name__ == '__main__':
    for k in sys.argv[2:] or JOBS:
        JOBS[k](k)
