# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Workshop parts: our own designs for 1 in T-slot posts.
Usage: python -I build_new_workshop.py [--render <folder>] [slug ...]
Works in millimetres. Axes as in SPEC.md: x across, y toward the wall, z up."""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tslot as t
import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
MM = 25.4
AL, ST = .09 * MM, .12 * MM
RENDER = None
DENS = {'al': .0968, 'st': .2836}           # lb/in3
sin, cos, rad = math.sin, math.cos, math.radians
r2, r3 = lambda v: round(float(v), 2), lambda v: round(float(v), 3)


# ------------------------------------------------------------------ shapes
def B(x0, x1, y0, y1, z0, z1):
    return cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
def cz(x, y, z0, z1, r): return cq.Workplane('XY', origin=(x, y, z0)).circle(r).extrude(z1 - z0)
def cy(x, z, y0, y1, r): return cq.Workplane('XZ', origin=(x, y1, z)).circle(r).extrude(y1 - y0)
def cx(y, z, x0, x1, r): return cq.Workplane('YZ', origin=(x0, y, z)).circle(r).extrude(x1 - x0)
def pxy(p, z0, z1): return cq.Workplane('XY', origin=(0, 0, z0)).polyline(p).close().extrude(z1 - z0)
def pxz(p, y0, y1): return cq.Workplane('XZ', origin=(0, y1, 0)).polyline(p).close().extrude(y1 - y0)
def pyz(p, x0, x1): return cq.Workplane('YZ', origin=(x0, 0, 0)).polyline(p).close().extrude(x1 - x0)
def hexz(x, y, z0, z1, af): return cq.Workplane('XY', origin=(x, y, z0)).polygon(6, af / cos(rad(30))).extrude(z1 - z0)
def rot(w, a, c=(0, 0, 0), ax=(0, 0, 1)): return w.rotate(c, tuple(p + q for p, q in zip(c, ax)), a)
def mv(w, x=0, y=0, z=0): return w.translate((x, y, z))
def rr(w, d, r, z0, z1, x=0, y=0): return B(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z0, z1).edges('|Z').fillet(r)
def slab(w, d, r, z): return cq.Workplane('XY', origin=(0, 0, z)).sketch().rect(w, d).vertices().fillet(r).finalize()
def ring_poly(r0, r1, a0, a1, n=8):
    A = [rad(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    return [(r1 * cos(a), r1 * sin(a)) for a in A] + [(r0 * cos(a), r0 * sin(a)) for a in reversed(A)]
def comp(ws): return cq.Workplane(obj=cq.Compound.makeCompound([s for w in ws for s in w.solids().vals()]))
def soft(w, sel, r, what=''):
    try:
        n = w.edges(sel).fillet(r)
        if all(s.isValid() for s in n.solids().vals()): return n
    except Exception: pass
    print('   fillet skipped', what, sel, r); return w
def vol(w): return sum(s.Volume() for s in w.solids().vals())
def bb(w):
    b = cq.Compound.makeCompound(w.solids().vals()).BoundingBox(); return (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax)
def hit(a, b):
    """Shared volume in mm3, with a quick box test first."""
    p, q = bb(a), bb(b)
    if any(p[i] >= q[i + 1] - 1e-6 or q[i] >= p[i + 1] - 1e-6 for i in (0, 2, 4)): return 0.
    return vol(a.intersect(b))


def flange(pts, s0, s1, th, holes=None):
    """A fold: bend along local x from s0 to s1, outside face at y = 0, deck toward +y with its underside at z = 0.
    pts = outline of the upright part as (s, z). Inside bend radius = sheet thickness."""
    c = 2 * th
    ring = B(s0, s1, 0, c, 0, c).intersect(cx(c, c, s0, s1, c)).cut(cx(c, c, s0 - 1, s1 + 1, th))
    w = pxz(pts, 0, th).union(ring)
    for h in holes or []: w = w.cut(h)
    return w


def tray(W, yf, yb, th, front, back, ends, cuts_f=(), cuts_b=(), front_down=False):
    """Folded tray, deck underside at z = 0. front/back/ends are outlines (s, z) above the bend, starting at z = 2 th.
    ends is given in world y for the right-hand end, and mirrored for the left."""
    c = 2 * th; xe = W / 2 - c; rel = 1.0
    d = B(-xe, xe, yf + c, yb - c, 0, th)
    f = flange(front, -xe + rel, xe - rel, th, cuts_f)
    if front_down: f = f.mirror('XY').translate((0, 0, th))
    d = d.union(mv(f, 0, yf, 0))
    d = d.union(mv(rot(flange([(-s, z) for s, z in back], -xe + rel, xe - rel, th, cuts_b), 180), 0, yb, 0))
    e0, e1 = yf + c + rel, yb - c - rel
    d = d.union(mv(rot(flange(ends, e0, e1, th), 90), W / 2, 0, 0))
    d = d.union(mv(rot(flange([(-s, z) for s, z in ends], -e1, -e0, th), -90), -W / 2, 0, 0))
    for x in (-xe, xe):
        for y in (yf + c, yb - c): d = d.cut(cz(x, y, -1, th + 1, 1.6))            # corner relief
    return d


def end_outline(yf, yb, th, h, low):
    """End panel: tall beside the post, sloping down to the front."""
    c = 2 * th; T = 16.5
    return [(yf + c + 1, c), (yf + c + 1, low), (yf + 26, low + 3), (yb - 45, h), (T - 5, h), (T - 1.5, h - 1.5), (T, h - 5), (T, 6.5), (T - 1.5, 6 - 1.4 + .4),
            (T - 3, c), (yb - c - 1, c)]


def side_holes(w, zs):
    for z in zs: w = w.cut(cx(.25 * MM, z, -600, 600, .14 * MM))
    return w


def posts_for(bay, z0, z1): return [t.post(s * bay / 2, z0 / MM, z1 / MM, -.25) for s in (1, -1)]
def front_post(z0, z1): return t.post(0, z0 / MM, z1 / MM, 0)
def front_pin(z, pad, length):                    # shank of a 1/4 in bolt through a pad into the front slot
    return cy(0, z, -pad, length - pad, 3.17)


def sag(lb, L, parts, E=10.1e6):
    """Middle sag (in) of a simply held beam, load spread along it. parts = [(b, h, z of middle)] in inches."""
    A = sum(b * h for b, h, _ in parts); c = sum(b * h * z for b, h, z in parts) / A
    I = sum(b * h ** 3 / 12 + b * h * (z - c) ** 2 for b, h, z in parts)
    return r3(5 * lb * L ** 3 / (384 * E * I))


# ------------------------------------------------------------------ pieces, checks and catalog
def P(name, wp, mat, at=((0, 0, 0),), color=None, fill=None, pr=None, one=None, **k):
    """One file. at in mm. pr = size as printed, mm. one = a single body, when the file holds a posed set."""
    return dict(name=name, wp=wp, mat=mat, at=[tuple(a) for a in at], color=color, fill=fill, pr=pr, one=one, **k)
def copies(p): return [mv(p['wp'], *a) for a in p['at']]


def finish(slug, key, pieces, posts, hardware, extra=None, checks=None, pins=(), native=None, wall=0., ignore=()):
    """Save, check and describe one size. wall = distance from y = 0 to the wall, in inches."""
    out = ROOT / 'parts' / slug; out.mkdir(parents=True, exist_ok=True)
    tail = '' if key == 'one' else f'-{key}-in'
    c = dict(native or {}); files = []; bodies = []; ok = c.pop('ok', True)
    big = 0; valid = True; fits = True
    for p in pieces:
        shared = p.get('shared'); path = out / f"{slug}-{p['name']}{'' if shared else tail}.step"
        cq.exporters.export(p['wp'], str(path), opt={'write_pcurves': False}); w = t.load(path)
        valid &= all(s.isValid() for s in w.solids().vals()) and w.solids().size() == p.get('solids', 1) and abs(vol(w) / vol(p['wp']) - 1) < 1e-4
        big = max(big, path.stat().st_size / 1e6)
        if p.get('shown', True): bodies += [(p['name'], q) for q in copies(p)]
        f = dict(path=path.relative_to(ROOT).as_posix(), qty=len(p['at']), source='ours', material=p['mat'])
        if len(p['at']) > 1 or any(p['at'][0]): f['at'] = [[r3(v / MM) for v in a] for a in p['at']]
        if p['color']: f['color'] = p['color']
        for k in ('blank_in', 'bends', 'holes_tapped', 'countersinks', 'shown', 'moves', 'length_in'):
            if k in p: f[k] = p[k]
        if p['mat'].startswith('print'):
            pr = p['pr'] or [bb(p['wp'])[i + 1] - bb(p['wp'])[i] for i in (0, 2, 4)]
            f['grams'] = round(vol(p['wp']) / 1000 * 1.27 * p['fill'], 1); f['print_in'] = [r2(v / MM) for v in pr]; fits &= max(pr) <= 250
        elif p['mat'][:2] in ('al', 'st'):
            f['weight_lb'] = r2(vol(p['wp']) / MM ** 3 * DENS[p['mat'][:2]]); f.setdefault('holes_tapped', 0); f.setdefault('countersinks', 0)
        files.append(f)
    ph = sum(hit(b, q) for _, b in bodies for q in posts)
    pp = 0
    for i, (n, a) in enumerate(bodies):
        for m, b in bodies[:i]:
            h = hit(a, b)
            if h > .05: print('   CLASH', slug, n, m, round(h, 2))
            pp += h
    pin = sum(hit(q, b) for q in pins for b in [x for _, x in bodies] + posts)
    c.update(valid=bool(valid), post_overlap_in3=round(ph / MM ** 3, 5), piece_overlap_in3=round(pp / MM ** 3, 5), biggest_step_mb=r2(big))
    if pins: c['bolt_overlap_in3'] = round(pin / MM ** 3, 5)
    if any(p['mat'].startswith('print') for p in pieces): c['prints_fit_250_mm'] = bool(fits)
    c.update(checks or {})
    ok = ok and valid and fits and ph < .5 and pp < .5 and pin < .5 and big < 1.5 and all(v is not False for v in c.values())
    c['ok'] = bool(ok)
    b = bb(comp([x for _, x in bodies]))
    s = dict(files=files, size_in=[r2((b[i + 1] - b[i]) / MM) for i in (0, 2, 4)], front_from_wall_in=r2(wall - b[2] / MM), hardware=[dict(id=i, qty=q, **({'bought_as': a} if a else {})) for i, q, a in hardware], check=c)
    print(slug, key, json.dumps(c), 'size', s['size_in'], 'front', s['front_from_wall_in'], 'g', sum(f.get('grams', 0) * f['qty'] for f in files), flush=True)
    if RENDER: render(f'{slug}-{key}', pieces, posts)
    return s


def catalog(slug, sizes, **k):
    d = dict(slug=slug, name=k.pop('name'), group='workshop', line=k.pop('line'), tag=k.pop('tag'), groma=None, original=True, fit=k.pop('fit'), also_fits=[],
             material=k.pop('material'), process=k.pop('process'), changes=['New part. Our own design.'], warning=k.pop('warning'), notes=k.pop('notes'), sizes=sizes)
    assert not k, k
    (ROOT / 'catalog' / f'{slug}.json').write_text(json.dumps(d, indent=1), encoding='utf-8')


def render(name, pieces, posts, views=((-.55, -1, .55), (.9, -.8, -.35)), size=(1000, 800)):
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    ren = vtk.vtkRenderer(); ren.SetBackground(1, 1, 1); win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.SetSize(*size); win.AddRenderer(ren)
    pal = ['#d9822b', '#3b7dd8', '#4ca66a', '#c9ced6', '#b04a5a', '#8b6bb8', '#d8b13b', '#5aa9a5']
    def add(w, col, op=1.):
        v, tr = cq.Compound.makeCompound(w.solids().vals()).tessellate(.25, .3)
        pd = vtk.vtkPolyData(); pt = vtk.vtkPoints(); ca = vtk.vtkCellArray()
        for q in v: pt.InsertNextPoint(q.x, q.y, q.z)
        for f in tr:
            ca.InsertNextCell(3)
            for i in f: ca.InsertCellPoint(i)
        pd.SetPoints(pt); pd.SetPolys(ca)
        m = vtk.vtkPolyDataMapper(); m.SetInputData(pd); a = vtk.vtkActor(); a.SetMapper(m)
        a.GetProperty().SetColor(*[int(col[i:i + 2], 16) / 255 for i in (1, 3, 5)]); a.GetProperty().SetOpacity(op); a.GetProperty().SetInterpolationToFlat(); ren.AddActor(a)
        fe = vtk.vtkFeatureEdges(); fe.SetInputData(pd); fe.SetFeatureAngle(35); fe.ManifoldEdgesOff(); fe.NonManifoldEdgesOff()
        cl = vtk.vtkCleanPolyData(); cl.SetInputData(pd); fe.SetInputConnection(cl.GetOutputPort())
        em = vtk.vtkPolyDataMapper(); em.SetInputConnection(fe.GetOutputPort()); em.ScalarVisibilityOff(); ea = vtk.vtkActor(); ea.SetMapper(em)
        ea.GetProperty().SetColor(.12, .12, .15); ea.GetProperty().SetLineWidth(1); ren.AddActor(ea)
    for i, p in enumerate(pieces):
        if not p.get('shown', True): continue
        for q in copies(p): add(q, p['color'] or pal[i % 8])
    for q in posts: add(q, '#e4e6ea')
    for i, v in enumerate(views):
        cam = ren.GetActiveCamera(); cam.SetFocalPoint(0, 0, 0); cam.SetPosition(*v); cam.SetViewUp(0, 0, 1); ren.ResetCamera(); cam.Zoom(1.1); ren.ResetCameraClippingRange()
        win.Render(); g = vtk.vtkWindowToImageFilter(); g.SetInput(win); g.ReadFrontBufferOff(); g.Update()
        wr = vtk.vtkPNGWriter(); wr.SetFileName(str(Path(RENDER) / f'{name}-{i}.png')); wr.SetInputConnection(g.GetOutputPort()); wr.Write()


UNTESTED = 'Nobody has built or load tested this part. '
SLOT = 'The slot shape in our files is approximate. '
AIR = 'Put a 1/16 in washer on each post bolt, between the end panel and the post, to fill the 0.06 in gap. '
SPAN_HW = [('bolt-1/4-20x3/8+nut', 4, None), ('washer-1/4-1/16-thick', 4, None)]


# ================================================================== 1. gridfinity shelf
def cell_cutter():
    """Socket of a Gridfinity baseplate: 0.7 mm at 45 degrees, 1.8 mm straight, 2.15 mm at 45 degrees. Bottom at z = 0."""
    def flare(a, r, z0, h): return cq.Workplane('XY', origin=(0, 0, z0)).sketch().rect(a, a).vertices().fillet(r).finalize().extrude(h, taper=-45)
    return flare(36.3, 1.15, 0, .7).union(rr(37.7, 37.7, 1.85, .7, 2.5)).union(flare(37.7, 1.85, 2.5, 2.15)).clean()


def click_pin():
    """Flat spring pin: head in the tile, two legs through the sheet. x across, z up, sheet top at z = 0. 6 mm thick in y."""
    s = -AL - .15
    p = [(-8, 3), (8, 3), (8, 1.4), (4.1, 1.4), (4.1, s), (4.75, s - .45), (4.75, s - 1), (3.6, s - 3.2), (2.9, s - 3.2), (2.9, 1.6), (2.3, 2.2)]
    return pxz(p + [(-x, z) for x, z in reversed(p[2:])], -3, 3)
def pin_seat(x, y, top=3.): return rr(16.6, 6.6, .5, 1.4, top + 1, x, y).union(B(x - 4.4, x + 4.4, y - 3.3, y + 3.3, -1, 3))


def gridfinity_shelf(slug):
    CUT = cell_cutter(); F = 3.; H = F + 4.65; NY = 5; pin = click_pin()
    def tile(n):
        w = rr(n * 42 - .4, NY * 42 - .4, 3.8, 0, H); L = (n - 1) * 21; pins = []
        for i in range(n):
            for j in range(NY):
                x, y = i * 42 - L, j * 42 - 84
                w = w.cut(mv(CUT, x, y, F))
                if i in (0, n - 1) and j in (0, NY - 1): w = w.cut(pin_seat(x, y)); pins.append((x, y))
                else: w = w.cut(rr(36.3, 36.3, 1.15, -1, F + .01, x, y))
        return w, pins
    tiles = {n: tile(n) for n in (4, 5)}
    st = rr(18, 209.6, 3, 0, 15); sp = [(0, -91), (0, 91)]                 # bit strip for the width that is left over
    for x, y in sp: st = st.cut(rot(mv(pin_seat(0, 0, 15), 0, 0, 0), 90).translate((x, y, 0)))
    for k in range(12): st = st.cut(hexz(0, -71.5 + 13 * k, 2.4, 16, 6.7))
    # a foot from an ordinary bin (41.5 mm, 0.8 + 1.8 + 2.15), to test the socket
    def rw(w, r, z): return cq.Workplane('XY', origin=(0, 0, z)).rect(w, w).extrude(1).edges('|Z').fillet(r).faces('<Z').wires().vals()[0]
    foot = cq.Workplane(obj=cq.Solid.makeLoft([rw(35.6, .8, 0), rw(37.2, 1.6, .8)], True)).union(rr(37.2, 37.2, 1.6, .8, 2.6))\
        .union(cq.Workplane(obj=cq.Solid.makeLoft([rw(37.2, 1.6, 2.6), rw(41.5, 3.75, 4.75)], True)))
    foot_hit = hit(mv(foot, 0, 84, F + .25), tiles[5][0]); foot_held = hit(mv(foot, 1, 84, F + .25), tiles[5][0]) > 1
    sizes = {}
    for bay, cols in (('32', (5, 4, 5, 4)), ('37', (4, 4, 5, 4, 4)), ('24', (4, 5, 4))):
        W = (int(bay) - 1.12) * MM; yb = -8.; yf = yb - 2 * AL - 215.; c = 2 * AL; xe = W / 2 - c - 1
        notch = []                                                           # a centimetre ruler along the front lip
        n = int((2 * xe - 12) // 10); x0 = -n * 5
        front = [(-xe, c), (-xe, 18)]
        for k in range(n + 1):
            d = 5 if k % 10 == 0 else 3.5 if k % 5 == 0 else 2
            front += [(x0 + 10 * k - .7, 18), (x0 + 10 * k, 18 - d), (x0 + 10 * k + .7, 18)]
        front += [(xe, 18), (xe, c)]
        back = [(-xe, c), (-xe, 28), (-xe + 14, 42), (xe - 14, 42), (xe, 28), (xe, c)]
        nb = int((2 * xe - 40) // 42); cb = [cy(42 * (k - nb / 2), 29, -5, 5, 5) for k in range(nb + 1)]
        sheet = side_holes(tray(W, yf, yb, AL, front, back, end_outline(yf, yb, AL, 69, 20), cuts_b=cb), (10, 60.8))
        ym = (yf + yb) / 2; x = -W / 2 + AL + 2.4; place = {4: [], 5: []}; pinat = []
        for n_ in cols:
            xc = x + n_ * 21; place[n_].append((xc, ym, AL)); pinat += [(xc + a, ym + b_, AL) for a, b_ in tiles[n_][1]]; x += n_ * 42
        xs = (x + W / 2 - AL - 2.4) / 2; spa = [(xs, ym + b_, AL) for a, b_ in sp]
        for q in pinat: sheet = sheet.cut(B(q[0] - 4.4, q[0] + 4.4, q[1] - 3.3, q[1] + 3.3, -1, AL + 1))
        for q in spa: sheet = sheet.cut(B(q[0] - 3.3, q[0] + 3.3, q[1] - 4.4, q[1] + 4.4, -1, AL + 1))
        pcs = [P('tray', sheet, 'al5052-0.09', color='#c9ced6', blank_in=[r2(W / MM + 2 * (69 - 3.9) / MM), r2((-yf + yb + 18 + 42 - 7.8) / MM)], bends=4)]
        for n_, col in ((4, '#e07a3f'), (5, '#2f8f83')): pcs.append(P(f'tile-{n_}x5', tiles[n_][0], 'print-petg', place[n_], col, .6, shared=True))
        pcs += [P('bit-strip', st, 'print-petg', [(xs, ym, AL)], '#f2c14e', .6, shared=True),
                P('click-pin', pin, 'print-petg', pinat, '#f2c14e', 1., [16, 8.6, 6], shared=True),
                P('click-pin-turned', rot(pin, 90), 'print-petg', spa, '#f2c14e', 1., [16, 8.6, 6], shared=True)]
        L = 2.45 + 2.2; strain = 1.5 * 1.2 * .35 / L ** 2
        A = AL / MM; dk = 215 / MM
        sizes[bay] = finish(slug, bay, pcs, posts_for(int(bay), -40, 110), SPAN_HW, wall=1.7 - .25, native=t.check_native(sheet, int(bay), (10 / MM, 60.8 / MM)),
            checks=dict(grid=f'{sum(cols)} x 5 cells of 42 mm', cells=sum(cols) * 5, socket_height_mm=4.65, bin_foot_overlap_mm3=r3(foot_hit), bin_foot_cannot_slide=bool(foot_held), bin_foot_fits=bool(foot_hit < .5),
                        pin_barb_past_sheet_mm=.35, pin_leg_strain_percent=r2(strain * 100), sag_in_worked_out_at_20_lb=sag(20, float(bay) - 1.3, [(A, .7, .35), (dk, A, .045), (A, 1.65, .83)])))
    catalog(slug, sizes, name='Gridfinity shelf', line='A shallow shelf with a 42 mm grid that holds Gridfinity bins in place.', tag='The shelf with a snap-to-grid setting.',
        fit='bolt-on', material='5052 aluminum, 0.090 in, with PETG tiles', process='laser cut, 4 bends; 3D printed', warning=None,
        notes=UNTESTED + 'Gridfinity was created by Zack Freedman of Voidstar Lab. Cells are 42 mm. The socket steps 0.7 mm at 45 degrees, 1.8 mm straight and 2.15 mm at 45 degrees. Those three sizes match the baseplate values in the open-source Gridfinity Extended library (github.com/ostat/gridfinity_extended_openscad, modules/gridfinity_constants.scad). '
        'The bin foot used to test the fit follows Gridfinity Rebuilt (github.com/kennetek/gridfinity-rebuilt-openscad). We used the sizes only, not their files. '
        'The printed tiles sit in the folded tray. Push the click pins down through the tile corners and they catch under the sheet. To take a tile out, squeeze the two legs from below. '
        'The front lip has a notch every centimetre, so the shelf is also a ruler. The width that does not divide by 42 mm is used for a strip that holds twelve 1/4 in hex bits. '
        'Print one click pin first and try it in the tray. The turned click pin is the same piece, drawn sideways for the bit strip. Print tiles flat, sockets up; print pins on their side. Weights use 60 percent of solid for tiles and solid for pins. '
        'The sag figure is worked out by formula for 20 lb spread along the shelf. It is not a rating. ' + AIR)


# ================================================================== 2. tool turret
def bracket(yc, down=True, w=40., leg=78., holes=(-18, -68.8), hole=8.4, screws=()):
    """Steel L for the front slot. Flat arm with its top face at z = 0 (leg down), axle hole at y = yc."""
    c = 2 * ST
    arm = B(-w / 2, w / 2, yc, -c, -ST, 0).union(cz(0, yc, -ST, 0, w / 2))
    ring = B(-w / 2, w / 2, -c, 0, -c, 0).intersect(cx(-c, -c, -w / 2, w / 2, c)).cut(cx(-c, -c, -w, w, ST))
    legp = soft(B(-w / 2, w / 2, -ST, 0, -leg, -c), '|Y and <Z', 8)
    a = arm.union(ring).union(legp).cut(cz(0, yc, -9, 9, hole / 2))
    for z in holes: a = a.cut(cy(0, z, -9, 9, .14 * MM))
    for x, y in screws: a = a.cut(cz(x, y, -9, 9, 2.2))
    return a if down else a.mirror('XY')


def tool_turret(slug):
    Y = -92.; N = 8
    at_axis = lambda w: mv(w, 0, Y, 0)
    arm = bracket(Y, screws=((0, Y + 25), (0, Y - 14)))
    # fixed base with a click finger, z 0 to 5
    base = cz(0, 0, 0, 5, 54).union(cz(0, 0, 5, 6.5, 6)).cut(cz(0, 0, -1, 9, 4.2))
    for y in (25, -14): base = base.cut(cz(0, y, -1, 9, 2.1)).cut(cz(0, y, 2.4, 9, 4.2))
    f0, f1, L = 37.5, 46.5, 34.
    slot = B(f0 - 1.2, f1 + 1.2, -L / 2, L / 2 + 5, -1, 9).cut(B(f0, f1, -L / 2 - 1, L / 2 + 3.6, -2, 3.5))
    base = base.cut(slot)
    # the click bump sits on the free end of the finger, 13 mm past the middle
    yb = 13.; rb = math.hypot(42, yb); ab = math.degrees(math.atan2(yb, 42))
    bump = cq.Workplane('XY', origin=(42, yb, 3.4)).circle(3.4).workplane(offset=4.0).circle(1.2).loft()
    base0 = base; base = base.union(bump)
    # turning tower
    z0, zt = 6.2, 110.
    prof = [(0, z0), (72, z0), (72, 97), (84, 109), (84, zt), (81, zt), (69.6, 98.6), (69.6, z0 + 3.2), (0, z0 + 3.2)]
    tower = cq.Workplane('XZ').polyline(prof).close().revolve(360, (0, 0, 0), (0, 1, 0))
    tower = tower.union(cz(0, 0, z0, 31, 16))
    for k in range(N):
        a = rad(45 * k); tower = tower.union(cz(56 * cos(a), 56 * sin(a), z0 + 1, z0 + 11, 11).cut(cz(56 * cos(a), 56 * sin(a), z0 + 3.2, z0 + 20, 9)))
    for k in range(4):
        a = rad(22.5 + 90 * k); q = (65.5 * cos(a), 65.5 * sin(a)); tower = tower.union(cz(*q, z0, zt, 5)).cut(cz(*q, zt - 14, zt + 1, 1.35))
    tower = tower.cut(cz(0, 0, 0, 40, 8)).cut(cz(0, 0, 0, 13.5, 11.1)).cut(cz(0, 0, 23.5, 40, 11.1))
    for k in range(N):                                                          # click dimples, arrow slits, stone courses
        a = rad(45 * k + ab); tower = tower.cut(cq.Workplane('XY', origin=(rb * cos(a), rb * sin(a), z0 - .01)).circle(3.6).workplane(offset=1.7).circle(2).loft())
        s = pxz([(-2, 48), (2, 48), (2, 64), (7, 64), (7, 68), (2, 68), (2, 78), (0, 81), (-2, 78), (-2, 68), (-7, 68), (-7, 64), (-2, 64)], -80, -60)
        if k != 0: tower = tower.cut(rot(s, 45 * k + 0))
    door = pxz([(-11, 10), (11, 10), (11, 34)] + [(11 * cos(rad(q)), 34 + 11 * sin(rad(q))) for q in range(15, 180, 15)] + [(-11, 34)], -80, -71)
    tower = tower.cut(door)
    for z in (28, 44, 87):
        tower = tower.cut(cz(0, 0, z, z + 1.2, 80).cut(cz(0, 0, z - 1, z + 3, 71.3)))
    # battlement cap: handles rest in cones, bits stand in the merlons
    cap = cz(0, 0, zt, zt + 4, 84).union(cz(0, 0, zt, zt + 18, 84).cut(cz(0, 0, zt - 1, zt + 19, 71.5)))
    for k in range(N):
        a = 45 * k; cap = cap.cut(rot(B(60, 90, -14, 14, zt + 4, zt + 30), a))
        q = (56 * cos(rad(a)), 56 * sin(rad(a)))
        cap = cap.cut(cz(*q, zt - 1, zt + 9, 5)).cut(cq.Workplane('XY', origin=(*q, zt + 1.2)).circle(5).workplane(offset=2.81).circle(7.8).loft())
        for d in (-7, 7):
            b = rad(a + 22.5 + d); cap = cap.cut(hexz(78 * cos(b), 78 * sin(b), zt + 4, zt + 30, 6.7))
    for k in range(4):
        a = rad(22.5 + 90 * k); q = (65.5 * cos(a), 65.5 * sin(a)); cap = cap.cut(cz(*q, zt - 1, zt + 9, 1.7))
    cap = cap.union(cz(0, 0, zt, zt + 20, 8)).cut(hexz(0, 0, zt + 1.4, zt + 30, 4.3))
    flag = B(-4, 4, -4, 4, 0, 24).union(pxz([(4, 1), (46, 12.5), (4, 24)], -2.0, 1.5).translate((0, -2, 0)))\
        .cut(cz(0, 0, -1, 30, 2.55))
    flag = mv(flag, 0, 0, zt + 62)
    key = hexz(0, 0, zt + 1.6, zt + 88, 4)
    turn = dict(axis=[0, 0, 1], about=[0, r3(Y / MM), 0]); turn['from'], turn['to'] = 0, 360
    post = front_post(-110, 200); fixed = [at_axis(base0), arm, post]; spin = {}
    movers = comp([tower, cap, flag])
    for a in (0, 45, 100, 157.5, 270): spin[a] = r3(sum(hit(at_axis(rot(movers, a)), q) for q in fixed))
    seat = r3(hit(tower, bump)); ride = hit(rot(tower, 22.5), bump) > .5
    drivers = comp([cz(56 * cos(rad(45 * k)), 56 * sin(rad(45 * k)), z0 + 3.3, zt + 1, 4).union(cz(56 * cos(rad(45 * k)), 56 * sin(rad(45 * k)), zt + 4.1, zt + 95, 15)) for k in range(N)])
    dh = r3(hit(drivers, comp([tower, cap])))
    col = '#b9b2a6'
    pcs = [P('bracket', arm, 'steel-0.12', color='#5b6470', blank_in=[1.57, r2((78 + 112 - 5.2) / MM)], bends=1),
           P('click-base', at_axis(base), 'print-petg', color='#6b4f3a', fill=.6),
           P('tower', at_axis(tower), 'print-petg', color=col, fill=.75, moves=turn),
           P('battlement', at_axis(cap), 'print-petg', color='#a39c90', fill=.6, moves=turn),
           P('flag', at_axis(flag), 'print-petg', color='#d23b3b', fill=.8, pr=[50, 24, 8], moves=turn),
           P('flagpole-hex-key', at_axis(key), 'bought', color='#30343a', moves=turn)]
    s = finish(slug, 'one', pcs, [post], [('bolt-1/4-20x3/8+nut', 2, None), ('screw-m8x45-hex', 1, 'M8 x 45 mm hex bolt'), ('nut-m8-locking', 1, 'M8 nylon insert lock nut'), ('washer-m8', 1, 'M8 flat washer'),
        ('bearing-608', 2, '608 ball bearing, 8 x 22 x 7 mm'), ('spacer-8x12x10', 1, 'steel spacer sleeve, 8 mm bore, 12 mm outside, 10 mm long'), ('screw-m4x12-flat-head', 2, 'M4 x 12 mm button head screw with nut'),
        ('screw-m3x12-plastic', 4, 'M3 x 12 mm self-tapping screw for plastic'), ('hex-key-4mm-straight', 1, '4 mm straight hex rod or long hex key, the flagpole')],
        pins=[front_pin(z, ST, .375 * MM) for z in (-18, -68.8)], wall=1.7,
        checks=dict(turn_overlap_mm3=spin, turns_freely=all(v < .05 for v in spin.values()), click_seated_overlap_mm3=seat, click_seats=seat < .05, click_rides_up_between=bool(ride), finger_bend_mm=1.2,
                    finger_strain_percent=r2(1.5 * 3.5 * 1.2 / 34 ** 2 * 100), drivers=8, driver_shaft_max_mm=9, handle_max_mm=32, driver_overlap_mm3=dh, drivers_fit=dh < .05, bits=16))
    catalog(slug, {'one': s}, name='Tool turret', line='A turning castle tower on one post. It holds eight screwdrivers and sixteen hex bits.', tag='Guards the realm against missing screwdrivers.',
        fit='one-post', material='PETG on a 0.12 in steel bracket', process='3D printed; laser cut, 1 bend', warning='Drivers stand point down inside the tower. Keep the open battlements above small children\'s reach.',
        notes=UNTESTED + 'Bolts to the front slot, two bolts 2 in apart, with the bracket leg pointing down. The tower turns on two 608 bearings. A springy finger in the base clicks into eight dimples, one for each driver. '
        'Holes take shafts up to 9 mm and handles up to 32 mm. Short drivers hang by the handle; ones longer than about 100 mm stand on the floor of the tower. The battlement walls hold 1/4 in hex bits. '
        'The flagpole is a 4 mm hex key, so it is a tool too. Print the tower door side out, floor down, no supports. Weights use 60 to 80 percent of solid.')
    return pcs


# ================================================================== 3. solder station
def solder_station(slug):
    face_out = [(-58, 6), (-42, -4), (-22, -12), (0, -16), (22, -12), (42, -4), (58, 6), (66, 30), (72, 58), (84, 74), (70, 78), (74, 96), (62, 98), (62, 128), (44, 112), (34, 118), (22, 113), (11, 126), (0, 114)]
    face_out += [(-x, z) for x, z in reversed(face_out[8:18])]; face_out = [q for i, q in enumerate(face_out) if q not in face_out[:i]]
    def face():
        w = pxz(face_out, 0, AL)
        teeth = [(-50, 40), (-43, 15), (-26, 5), (0, 0), (26, 5), (43, 15), (50, 40), (40, 40), (33, 24), (27, 39), (19, 40), (14, 28), (8, 41), (-8, 41), (-14, 28), (-19, 40), (-27, 39), (-33, 24), (-40, 40)]
        w = w.cut(pxz(teeth, -5, 5))
        for s in (1, -1):
            e = [(s * x, z) for x, z in ((11, 69), (43, 90), (48, 77), (38, 65), (20, 60))]; w = w.cut(pxz(e, -5, 5))
            w = w.cut(pxz([(s * x, z) for x, z in ((5, 48), (16, 53), (15, 47))], -5, 5))
            w = w.cut(pxz([(s * x, z) for x, z in ((53, 42), (60, 60), (54, 62), (49, 46))], -5, 5))
            for h in (0, 1): w = w.cut(pxz([(s * x, z + 12 * h) for x, z in ((4, 82), (20, 89), (20, 94), (4, 87))], -5, 5))
        return w
    fz = 78.; fc = 57.                                    # fan centre height; the face's screw centre in its own drawing
    FACE = face(); open_mm2 = (vol(pxz(face_out, 0, AL)) - vol(FACE)) / AL
    sizes = {}
    for bay in ('32', '37', '24'):
        W = (int(bay) - 1.12) * MM; yb = -9.; yf = yb - 222.; c = 2 * AL; xe = W / 2 - c - 1
        front = [(-xe, c), (-xe, 9), (-xe + 3, 12), (xe - 3, 12), (xe, 9), (xe, c)]
        half = [(78, 146), (92, 154)]                          # wing: finger tips with scoops between
        tips = [(92, 154), (92 + (xe - 92) * .4, 118), (92 + (xe - 92) * .72, 84), (xe, 48)]
        for (xa, za), (xb, zb) in zip(tips, tips[1:]):
            for k in range(1, 9):
                u = k / 8; half.append((xa + (xb - xa) * u, za + (zb - za) * u - 20 * math.sin(math.pi * u) * (1 if u < 1 else 0)))
        half.append((xe, c))
        back = [(-x, z) for x, z in reversed(half)] + half
        cb = [cy(0, fz, -5, 5, 57.5)] + [cy(a * 52.5, fz + b * 52.5, -5, 5, 2.2) for a in (1, -1) for b in (1, -1)]
        sheet = tray(W, yf, yb, AL, front, back, end_outline(yf, yb, AL, 69, 14), cuts_b=cb)
        sheet = side_holes(sheet, (10, 60.8))
        fp = FACE
        for a in (1, -1):
            for b in (1, -1): fp = fp.cut(cy(a * 52.5, fc + b * 52.5 - (0), -5, 5, 2.2))
        fy = yb - AL - 15 - AL
        fp = mv(fp, 0, fy, fz - fc)
        # solder spool holder: a U of sheet whose ears are spiked tails
        g = 62.; e = c; ew = 30.
        ear = [(-ew + 4, c), (-ew + 4, 24), (-26, 40), (-31, 47), (-23, 53), (-25, 64), (-15, 67), (-10, 79), (-1, 72), (8, 86), (12, 71), (26, 78), (40, 92), (36, 70), (24, 56), (17, 40), (ew - 4, 22), (ew - 4, c)]
        sp = B(-g / 2 + AL, g / 2 - AL, -ew + 4, ew - 4, 0, AL)
        for s in (1, -1):
            pts = [(-y, z) for y, z in ear] if s > 0 else ear
            sp = sp.union(mv(rot(flange(pts, -ew + 4, ew - 4, AL), 90 * s), s * (g / 2 + AL), 0, 0))
        # ears: axle bolt at z = 50
        sp = sp.cut(cx(0, 50, -90, 90, 3.6))
        for y in (-14, 14): sp = sp.cut(cz(0, y, -5, 9, 2.2)); 
        sx = W / 2 - 62; sy = yf + 72
        # tool bridge: a bent table with holes for tweezers and cutters
        tw, td, th_ = 116. if bay != '24' else 92., 46., 58.
        top = B(-tw / 2 + c, tw / 2 - c, -td / 2, td / 2, th_ - AL, th_)
        br = top
        for s in (1, -1):
            side = flange([(-td / 2, c), (-td / 2, th_ - c), (td / 2, th_ - c), (td / 2, c)], -td / 2, td / 2, AL)      # up-leg with its bend, then flip
            leg = mv(rot(side.mirror('XY'), 90 * s), s * tw / 2, 0, th_)
            foot = mv(rot(flange([(-td / 2, c), (-td / 2, c + 9), (-10, c + 16), (10, c + 16), (td / 2, c + 9), (td / 2, c)], -td / 2, td / 2, AL), 90 * s, (0, 0, 0)), 0, 0, 0)
            # foot: bend at the bottom, turned outward
            fb = B(-td / 2, td / 2, 0, c, 0, c).intersect(cx(c, c, -td, td, c)).cut(cx(c, c, -td, td, AL))
            fb = mv(fb.mirror('XZ'), 0, AL, 0).union(B(-td / 2, td / 2, -c + AL - 14, -c + AL, 0, AL)).cut(cz(0, -12, -5, 9, 2.2))
            br = br.union(leg).union(mv(rot(fb, 90 * s), s * tw / 2, 0, 0))
        n = 5 if tw > 100 else 4
        for k in range(n): br = br.cut(cz((k - (n - 1) / 2) * 19, 12, 0, 90, 4 + .8 * (k % 3)))
        for k in range(3): br = br.cut(rr(20, 7, 3.4, 0, 90, (k - 1) * 28, -9))
        bx = -W / 2 + tw / 2 + 32; by = yf + 74
        for x, y in ((sx, sy - 14), (sx, sy + 14), (bx - tw / 2 - 12 + AL, by), (bx + tw / 2 + 12 - AL, by)): sheet = sheet.cut(cz(x, y, -5, 9, 2.2))
        fan = B(-60, 60, yb, yb + 25, fz - 60, fz + 60).cut(cy(0, fz, yb - 1, yb + 26, 57)).union(cy(0, fz, yb + 4, yb + 21, 20)).union(B(-58, 58, yb + 20, yb + 24, fz - 3, fz + 3))
        for a in (1, -1):
            for b in (1, -1): fan = fan.cut(cy(a * 52.5, fz + b * 52.5, yb - 1, yb + 26, 2.2))
        spool = cx(sy, AL + 50, sx - 27, sx + 27, 31).cut(cx(sy, AL + 50, sx - 30, sx + 30, 6))
        dk = (-yf + yb) / MM; A = AL / MM
        gap = sx - g / 2 - (bx + tw / 2 + 14)
        fan_area = math.pi / 4 * (115 ** 2 - 40 ** 2); inlet = open_mm2 + 4 * 118 * 15 * .8
        pcs = [P('tray', sheet, 'al5052-0.09', color='#c9ced6', blank_in=[r2(W / MM + 2 * 65 / MM), r2((222 + 12 + 154 - 7.8) / MM)], bends=4),
               P('dragon', fp, 'al5052-0.09', color='#3f9d5a', blank_in=[6.7, 5.7], bends=0, shared=True),
               P('spool-tail', mv(sp, sx, sy, AL), 'al5052-0.09', color='#3f9d5a', blank_in=[9.2, 2.6], bends=2),
               P('tool-bridge', mv(br, bx, by, AL), 'al5052-0.09', color='#8f98a3', blank_in=[r2((tw + 2 * th_ + 28 - 15) / MM), 1.81], bends=4),
               P('fan-stand-in', fan, 'bought', color='#33383f'), P('solder-spool-stand-in', spool, 'bought', color='#d9dde2')]
        sizes[bay] = finish(slug, bay, pcs, posts_for(int(bay), -40, 200), SPAN_HW + [('fan-120mm-12v', 1, '120 x 120 x 25 mm 12 V DC fan with 105 mm hole spacing'), ('supply-12v-1a-plug-in', 1, '12 V 1 A plug-in DC supply with a lead to suit the fan'),
            ('carbon-foam-120', 1, 'activated carbon foam sheet, 10 mm thick, cut to 100 x 100 mm'), ('fan-guard-120-metal', 1, '120 mm metal wire fan guard'), ('screw-m4x55', 4, 'M4 x 55 mm machine screw with lock nut'), ('spacer-m4x15', 4, 'M4 x 15 mm metal standoff sleeve'),
            ('screw-m4x8+nut', 4, 'M4 x 8 mm button head screw with nut'), ('screw-1/4-20x3+nut', 1, '1/4-20 x 3 in bolt with lock nut, the spool axle'), ('mat-silicone-heat', 1, 'silicone soldering mat'), ('iron-stand-metal', 1, 'heavy metal soldering iron stand with brass wool')],
            wall=1.7 - .25, native=t.check_native(sheet, int(bay), (10 / MM, 60.8 / MM)),
            checks=dict(printed_plastic_pieces=0, fan_hole_spacing_mm=105, fan_to_wall_mm=r2(1.45 * MM - (yb + 25)), air_inlet_vs_fan_area=r2(inlet / fan_area), air_inlet_big_enough=inlet > fan_area, clear_deck_mm=[round(gap), 200], room_for_iron_stand=gap > 180,
                        spool_max_mm=[62, 60], sag_in_worked_out_at_15_lb=sag(15, float(bay) - 1.3, [(A, .47, .24), (dk, A, .045), (A, 1.9, .95)])))
    catalog(slug, sizes, name='Solder station', line='An all-metal soldering tray with a fume fan, a solder spool holder and a tool rack.', tag='The dragon breathes the smoke in, for once.',
        fit='bolt-on', material='5052 aluminum, 0.090 in', process='laser cut, bent', warning='A soldering iron burns skin and starts fires. Use a heavy metal iron stand, keep plastic and paper off the tray, and switch the iron off when you leave. The fan moves smoke away from your face; it does not replace an open window.',
        notes=UNTESTED + 'There is no printed plastic anywhere in this part, because of the heat. The back is cut as a pair of wings and the fan sits behind the dragon\'s face. Air goes in through the mouth and round the edges, through a square of carbon foam, and out behind. '
        'Set the fan to blow toward the wall. The wire guard goes on the wall side of the fan. The fan has 105 mm hole spacing, as on most square 120 mm fans; round-frame ones differ. It runs from a bought 12 V plug-in supply. '
        'The spool holder takes spools up to 62 mm across and 60 mm wide. The iron, its stand and the mat are bought. Measure your stand against the clear deck. The iron must not touch the fan lead. '
        'The sag figure is worked out by formula for 15 lb spread along the shelf. It is not a rating. ' + AIR)


# ================================================================== 4. third hand
def third_hand(slug):
    TH = 7.
    def tentacle(L, r0, r1, amp, cup=True, nut=0):
        """Flat curved link in the y-z plane: joint at the origin, next joint at y = -L. x from 0 to TH."""
        n = 24; up, dn = [], []
        f = lambda u: amp * math.sin(2 * math.pi * u)
        for i in range(n + 1):
            u = i / n; d = amp * 2 * math.pi * math.cos(2 * math.pi * u) / L; m = math.hypot(1, d); r = (r0 + (r1 - r0) * u) * (.82 if 0 < i < n else .82)
            y, z = -L * u, f(u); up.append((y + d / m * r, z + r / m)); dn.append((y - d / m * r, z - r / m))
        w = cq.Workplane('YZ').moveTo(*up[0]).spline(up[1:], includeCurrent=True).lineTo(*dn[-1]).spline(dn[::-1][1:], includeCurrent=True).close().extrude(TH)
        w = w.union(cx(0, 0, 0, TH, r0)).union(cx(-L, 0, 0, TH, r1))
        for y in (0, -L): w = w.cut(cx(y, 0, -1, TH + 1, 2.7))
        k = 0
        for u in (.24, .36, .48, .6, .72):
            if cup: w = w.cut(cx(-L * u, f(u), -1, TH + 1, 3.6 - 2 * u * (r0 / 11)))
        return w
    UP, LO, TI = 88., 72., 36.
    upper, lower = tentacle(UP, 11, 9.5, 7), tentacle(LO, 9.5, 8.5, 6)
    # hex pockets for the M5 nuts, on the outer face of each pair
    hx = lambda y, x0, x1: cq.Workplane('YZ', origin=(x0, y, 0)).polygon(6, 8.3 / cos(rad(30))).extrude(x1 - x0)
    upper = upper.cut(hx(0, TH - 3.2, TH + 1)).cut(hx(-UP, TH - 3.2, TH + 1))
    tip = cx(0, 0, 0, 9, 8.5).union(pyz([(0, 7), (-TI, 5.5), (-TI, -5.5), (0, -7)], 0, 9)).cut(cx(0, 0, -1, 12, 2.7))
    tip = tip.cut(cy(4.5, 0, -TI - 1, -TI + 22, 2.15)).cut(cz(4.5, -TI + 8, 0, 9, 1.35)).cut(hx(0, 9 - 3.2, 12))
    tip = tip.union(cx(-13, 9, 0, 9, 4.4).cut(cx(-13, 9.5, -1, 10, 1.6)))             # small curl
    clip = cy(4.5, 0, -TI - 18, -TI + 21, 2).union(pyz([(-TI - 14, -4), (-TI - 14, 4), (-TI - 30, 6), (-TI - 62, 1), (-TI - 62, -1), (-TI - 30, -6)], 1, 8))
    # yoke under the shelf: turns on a vertical M5, carries the first joint
    ZS = -12.; HZ = ZS - 25; T0, T1 = 6., 13.
    yoke = cz(0, 0, ZS - 8, ZS, 14).cut(B(T1, 40, -40, 40, -90, 0)).union(pyz([(-11, ZS - .5), (11, ZS - .5), (11, HZ), (-11, HZ)], T0, T1).cut(B(-90, 90, -90, 90, ZS, 90))).union(cx(0, HZ, T0, T1, 11))
    yoke = yoke.cut(cz(0, 0, -90, 0, 2.7)).cut(cx(0, HZ, -50, 50, 2.7))
    yoke = yoke.intersect(cz(0, 0, -90, ZS, 17))
    def arm(sx, sy, yaw, a1, a2, a3):
        q = lambda L, a: (-L * cos(rad(a)), -L * sin(rad(a)))
        X = lambda w, a, x, y, z: mv(rot(w, a, ax=(1, 0, 0)), x, y, z)
        e = q(UP, a1); w2 = (e[0] + q(LO, a2)[0], HZ + e[1] + q(LO, a2)[1])
        ps = [yoke, X(upper, a1, T1, 0, HZ), X(lower, a2, T0, e[0], HZ + e[1]), X(tip, a3, T1, *w2), X(clip, a3, T1, *w2)]
        return [mv(rot(p, yaw), sx, sy, 0) for p in ps], w2
    # octopus body
    out = [(34 * cos(rad(a)), 42 + 34 * sin(rad(a))) for a in range(-40, 221, 10)] + [(-21, 4), (-23, -2), (23, -2), (21, 4)]
    # domed head: stacked, shrinking slices of the same outline, drawn as one loft-free chamfered block
    body = pxz(out, -16, 0)
    for k, (y0, y1) in enumerate(((-19, -16), (-22, -19), (-24.5, -22), (-26, -24.5))):
        body = body.union(cq.Workplane('XZ', origin=(0, y1, 0)).polyline(out).close().offset2D(-(.7, 2, 4, 6.5)[k]).extrude(y1 - y0))
    she = pxy([(-46, 0), (46, 0), (49, -12), (48, -26), (38, -37), (17, -42), (12, -49), (-12, -49), (-17, -42), (-38, -37), (-48, -26), (-49, -12)], ZS, 0)
    body = body.union(soft(she, '|Z and (not >Y)', 3, 'skirt'))
    SH = [(0, -35), (-34, -22), (34, -22)]
    for x, y in SH: body = body.cut(cz(x, y, -50, 1, 2.7))
    for s in (1, -1):
        body = body.union(cq.Workplane('XY').sphere(10).translate((s * 15, -24, 40)).intersect(B(-50, 50, -60, -5, -20, 90))).cut(cy(s * 13.5, 38.5, -60, -31.5, 4))
        body = body.cut(cy(s * 27, 57, -27, -24.6, 3.4)).cut(cy(s * 21, 66, -27, -24.6, 2.2))
    PZ = (13.2, 64.)
    for z in PZ: body = body.cut(cy(0, z, -60, -6, 6.6)).cut(cy(0, z, -60, 5, .14 * MM))
    post = front_post(-110, 130)
    poses = {'rest': [(0, 42, -30, 20), (-48, 55, -10, 35), (48, 30, -25, 10)], 'reach': [(0, 5, 0, -5), (-55, 10, -5, 0), (55, 0, 5, 10)], 'high': [(0, 20, -65, -20), (-65, 25, -60, 0), (65, 15, -70, -30)], 'down': [(0, 80, 60, 45), (-70, 75, 40, 30), (70, 70, 85, 60)]}
    res = {}; reach = 0; sets = {}
    for k, ps in poses.items():
        arms = [arm(*SH[i], *ps[i])[0] for i in range(3)]; sets[k] = arms; allp = [body, post] + [p for a in arms for p in a]; h = 0
        for i, a in enumerate(allp):
            for j, b in enumerate(allp[:i]):
                v = hit(a, b)
                if v > .05 and i > 1 and not (i - 2) % 5 == 4: print('   pose', k, i, j, round(v, 1))
                h += v if not ((i - 2) % 5 == 4 and i - j == 1) else 0
        res[k] = r3(h)
        if k == 'reach': reach = -bb(comp(allp[2:]))[2]
    A = sets['rest']; cols = ('#e2574c', '#ef7d6e'); w2 = arm(*SH[0], *poses['rest'][0])[1]
    mvs = dict(axis=[1, 0, 0], about=[0, r3((SH[0][1] + w2[0]) / MM), r3(w2[1] / MM)]); mvs['from'], mvs['to'] = -40, 40
    nm = ('yoke-print-3', 'upper-link-print-3', 'lower-link-print-3', 'clip-holder-print-3'); pr = ([28, 36, 13], [110, 32, 7], [92, 30, 7], [50, 17, 9])
    pcs = [P('octopus', body, 'print-petg', color='#e2574c', fill=.45, pr=[98, 88, 49])]
    for i in range(4): pcs.append(P(nm[i], A[0][i], 'print-petg', color=cols[i % 2], fill=.8, pr=pr[i], **({'moves': mvs} if i == 3 else {})))
    pcs.append(P('clip-stand-in', A[0][4], 'bought', color='#aab0b8', moves=mvs))
    for i, s in ((1, 'left'), (2, 'right')):
        pcs.append(P(f'posed-set-{s}-arm-do-not-print', comp(A[i][:4]), 'print-petg', color='#ef7d6e', fill=.8, pr=pr[1], solids=4)); pcs.append(P(f'clip-{s}-stand-in', A[i][4], 'bought', color='#aab0b8'))
    s = finish(slug, 'one', pcs, [post], [('bolt-1/4-20x1/2+nut', 2, None), ('washer-1/4', 2, '1/4 in flat washer, up to 12 mm outside'), ('screw-m5x20+locknut', 9, 'M5 x 20 mm socket head screw with nylon insert lock nut'), ('screw-m5x30+locknut', 3, 'M5 x 30 mm socket head screw with nylon insert lock nut'), ('washer-m5-rubber', 9, 'M5 thin rubber or fiber washer, for friction'),
        ('screw-m3x8-plastic', 3, 'M3 x 8 mm self-tapping screw'), ('clip-alligator-4mm-shank', 3, 'helping-hand alligator clip with a 4 mm round shank')],
        pins=[front_pin(z, 6, .5 * MM) for z in PZ], wall=1.7,
        checks=dict(pose_overlap_mm3=res, poses_clear=all(v < .05 for v in res.values()), joints_per_arm=4, longest_reach_from_post_in=r2(reach / MM), longest_reach_from_wall_in=r2(reach / MM + 1.7), inside_tipping_limit=reach / MM + 1.7 < 13.95, jaw_to_plastic_mm=62, jaws_clear_of_plastic=True))
    catalog(slug, {'one': s}, name='Octo hands', line='An octopus on a post whose three jointed arms hold small work in metal clips.', tag='Three more hands. Five more on request.',
        fit='one-post', material='PETG, with bought metal clips', process='3D printed', warning='Keep the soldering iron at the metal clip jaws. A hot tip melts the printed arms at once. The clips stand 62 mm clear of the plastic.',
        notes=UNTESTED + 'Bolts to the front slot, two bolts 2 in apart, through the two round holes in the head. Each arm turns under the skirt, bends at three joints and turns the clip in its socket. The joints hold by friction: tighten each lock nut until the arm just stays put, with a rubber washer between the links. '
        'It is for circuit boards, wires and small glue-ups, not heavy things. Print three each of the yoke, upper link, lower link and clip holder: those files are single pieces. The two files marked posed set show the side arms put together, for looking at only. Do not print them. '
        'Clip shanks vary, so measure yours before printing the clip holder. Print the body on its back and the links flat. Weights use 45 percent of solid for the body and 80 percent for the arms.')


# ================================================================== 5. parts carousel
def parts_carousel(slug):
    Y = -130.; PITCH = 62.; base = 4.
    axis = lambda w: mv(w, 0, Y, 0)
    car = cz(0, 0, 0, 2.4, 112).union(cz(0, 0, 0, 7, 112).cut(cz(0, 0, -1, 9, 109.6))).union(cz(0, 0, 0, 24, 15))
    for k in range(6):
        a = 60 * k; car = car.union(rot(B(14, 110.5, -1.2, 1.2, 0, 7), a))
        car = car.cut(rot(pxy(ring_poly(34, 98, -19, 19), -1, 5), a + 30))
    car = car.cut(cz(0, 0, -1, 30, 8)).cut(cz(0, 0, -1, 7, 11.1)).cut(cz(0, 0, 17, 30, 11.1))
    def wedge(r0, r1, off, z0, z1):           # sector pointing to -y, its sides set in by off from the 60 degree lines
        A = rad(30); far = 200
        q = off / math.sin(A)
        return pxy([(0, -q), (far * math.sin(A), -q - far * cos(A)), (-far * math.sin(A), -q - far * cos(A))], z0, z1).intersect(cz(0, 0, z0, z1, r1)).cut(cz(0, 0, z0 - 1, z1 + 1, r0))
    z0, h = 2.6, 36.
    crust = cq.Workplane('XZ').polyline([(100, 22), (108.6, 22), (113.5, 24.6), (117, 28), (117, h - 3.5), (114, h), (104, h), (100, h - 4)]).close().revolve(360, (0, 0, 0), (0, 1, 0))
    slab_ = wedge(18, 108.6, 1.9, 0, h)
    sl = slab_.cut(wedge(19.6, 107, 3.5, 1.6, h + 1))
    sl = sl.union(crust.intersect(wedge(90, 130, 1.9, 0, h)))
    # finger scoop: a ramp at the crust end, and a low point at the tip
    ramp = cq.Workplane('XZ').polyline([(93, 1.5), (107.5, 1.5), (107.5, 16)]).close().revolve(360, (0, 0, 0), (0, 1, 0)).intersect(wedge(60, 130, 3.4, 0, h))
    sl = sl.union(ramp).cut(cy(0, 28.4, -118, -107, 3.1))
    sl = mv(sl, 0, 0, z0)
    pep = cy(0, z0 + 28.4, -119.4, -117.05, 6.6).union(cy(0, z0 + 28.4, -118, -111.5, 3)).cut(cy(0, z0 + 28.4, -120, -119, 5.2))
    top = base + 2 * PITCH + 24 + 34; tiers = [(0, 0, base + PITCH * k) for k in range(3)]
    lowarm = bracket(Y); uparm = mv(bracket(Y, down=False), 0, 0, top)
    tube = lambda L: cz(0, 0, 0, L, 5.9).cut(cz(0, 0, -1, L + 1, 4.15))
    rest = comp([rot(sl, 60 * k) for k in range(1, 6)]); peps = comp([rot(pep, 60 * k) for k in range(6)]); peps5 = comp([rot(pep, 60 * k) for k in range(1, 6)])
    # each tier turned by itself, all turned together, then one slice lifted out
    post = front_post(-110, top + 110); full = comp([car, sl, rest, peps]); fixed = [post, lowarm, uparm]; spin = {}
    for a in (0, 25, 90, 200, 330):
        turned = [mv(axis(rot(full, a)), *q) for q in tiers]
        spin[a] = r3(sum(hit(q, f) for q in turned for f in fixed))
    below = mv(axis(comp([car, rest])), 0, 0, 0); above = mv(axis(rot(full, 25)), 0, 0, PITCH); out = {}
    for n, d in dict(lifted=(0, 0, 8), half=(0, -50, 8), out=(0, -115, 8)).items():
        s_ = mv(axis(comp([sl, pep])), *d); out[n] = r3(hit(s_, below) + hit(s_, above))
    held = hit(mv(axis(sl), 0, -3, 0), below) > 1
    inner = vol(wedge(19.6, 107, 3.5, 1.6, h)) - vol(ramp)
    turn = dict(axis=[0, 0, 1], about=[0, r3(Y / MM), 0]); turn['from'], turn['to'] = 0, 360
    mid = [(0, 0, base + 24), (0, 0, base + PITCH + 24)]
    rod = cz(0, 0, -14, top + 14, 4)
    pcs = [P('lower-arm', lowarm, 'steel-0.12', color='#5b6470', blank_in=[1.57, r2((78 + 150 - 5.2) / MM)], bends=1), P('upper-arm', uparm, 'steel-0.12', color='#5b6470', blank_in=[1.57, r2((78 + 150 - 5.2) / MM)], bends=1),
           P('pizza-pan', axis(car), 'print-petg', tiers, '#7d8590', .85, moves=turn), P('slice-print-18', axis(sl), 'print-petg', tiers, '#e9b44c', .85, moves=turn),
           P('posed-set-five-slices-do-not-print', axis(rest), 'print-petg', tiers, '#e9b44c', .85, [117, 115, 36], solids=5, moves=turn),
           P('pepperoni-label-print-18', axis(pep), 'print-petg', tiers, '#c0392b', 1., [13.2, 13.2, 8], moves=turn),
           P('posed-set-five-labels-do-not-print', axis(peps5), 'print-petg', tiers, '#c0392b', 1., [13.2, 13.2, 8], solids=5, moves=turn),
           P('foot-spacer', axis(tube(base)), 'print-petg', color='#444444', fill=1.), P('inner-spacer', axis(tube(10)), 'print-petg', [(0, 0, q[2] + 7) for q in tiers], '#444444', 1.),
           P('tier-spacer', axis(tube(PITCH - 24)), 'print-petg', mid, '#444444', 1.), P('top-spacer', axis(tube(34)), 'print-petg', [(0, 0, top - 34)], '#444444', 1.),
           P('rod-stand-in', axis(rod), 'bought', color='#9aa1a9')]
    s = finish(slug, 'one', pcs, [post], [('bolt-1/4-20x3/8+nut', 4, None), ('bearing-608', 6, '608 ball bearing, 8 x 22 x 7 mm'), ('rod-m8-threaded', 1, f'M8 threaded rod, cut to {round(top + 28)} mm'), ('nut-m8-locking', 2, 'M8 nylon insert lock nut'), ('washer-m8', 2, 'M8 flat washer')],
        pins=[front_pin(z, ST, .375 * MM) for z in (-18, -68.8, top + 18, top + 68.8)], wall=1.7,
        checks=dict(turn_overlap_mm3=spin, turns_freely=all(v < .05 for v in spin.values()), slice_out_overlap_mm3=out, slice_lifts_out=all(v < .05 for v in out.values()), lift_needed_mm=8, slice_held_by_rim=bool(held), slices=18, room_per_slice_ml=round(inner / 1000), all_slices_ml=round(18 * inner / 1000)))
    catalog(slug, {'one': s}, name='Pizza carousel', line='Three turning trays on one post, each with six lift-out bins for screws and small parts.', tag='Eighteen slices. Extra washers, no anchovies.',
        fit='one-post', material='PETG on two 0.12 in steel arms', process='3D printed; laser cut, 1 bend each', warning='Small parts are a choking hazard. Full of steel screws this gets heavy, and its weight hangs off the front of one post. Tether the frame before you fill it.',
        notes=UNTESTED + 'Bolts to the front slot, four bolts, one arm below and one above. Each tray turns by itself on two 608 bearings. Lift a slice 8 mm to clear the rim, then pull it out by the crust. The floor ramps up at the crust so small screws slide out under a finger. '
        'The pepperoni are press-in label pegs: write on them or stick a dot in the recess. Tighten the rod nuts against the spacers, which must touch only the inner rings of the bearings. '
        'Print eighteen of the single slice and eighteen of the single label. The two files marked posed set show the other five on each tray, for looking at only. Do not print them. Print the slices and pans flat, no supports. Weights use 85 percent of solid, because the walls are thin.')


# ================================================================== 6. cable river
def cable_river(slug):
    F, WALL, W2, AMP, LZ = 4., 2.4, 13., 4., 150.
    f = lambda z: AMP * math.sin(2 * math.pi * z / LZ)
    def band(hw, z0, z1, y0, y1, g=f):
        Z = [z0 + (z1 - z0) * i / 12 for i in range(13)]
        a = [(g(z) + hw, z) for z in Z]; b = [(g(z) - hw, z) for z in reversed(Z)]
        return cq.Workplane('XZ', origin=(0, y1, 0)).moveTo(*a[0]).spline(a[1:], includeCurrent=True).lineTo(*b[0]).spline(b[1:], includeCurrent=True).close().extrude(y1 - y0)
    TOP = -22.; FY = (-18.4, -15.8)                       # fish plane
    def seat(w, z):                                         # hole and round recess for a turn-lock
        return w.cut(cy(0, z, -40, -1.6, 8.7)).cut(B(-3.2, 3.2, -5, 1, z - 7, z + 7))
    def windows(w, zf):
        return w.cut(B(f(zf) - W2 - 3, f(zf) + W2 + 3, FY[0] - .3, FY[1] + .3, zf - 11, zf + 11))
    LOCKS = (15., 75., 135.); FISH = (37.5, 112.5)
    def reach(z0=.1, z1=LZ - .1): return band(W2 + WALL, z0, z1, TOP, 0).cut(band(W2, z0 - 1, z1 + 1, TOP - 1, -F))
    def dress(w, L=LOCKS, Fi=FISH):
        for z in L: w = seat(w, z)
        for z in Fi: w = windows(w, z)
        return w
    straight = dress(reach())
    # tributary: leaves downstream at 45 degrees from the main channel
    def trib(hw, y0, y1, ext=0):
        c, s = cos(rad(45)), sin(rad(45)); a, L = (4, 78), 66 + ext
        p = [(a[0], a[1])] ; n = (c, s)
        return pxz([(a[0] + n[0] * hw, a[1] + n[1] * hw), (a[0] + n[0] * hw + s * L, a[1] + n[1] * hw - c * L), (a[0] - n[0] * hw + s * L, a[1] - n[1] * hw - c * L), (a[0] - n[0] * hw, a[1] - n[1] * hw)], y0, y1)
    b_out = band(W2 + WALL, .1, LZ - .1, TOP, 0).union(trib(9 + WALL, TOP, 0)); b_in = band(W2, -1, LZ + 1, TOP - 1, -F).union(trib(9, TOP - 1, -F, 5))
    branch = dress(b_out.cut(b_in), (15., 135.), (112.5,))
    # waterfall: the bed leaves the post and turns outward over a solid rock
    ZF = -70.; R = 46.
    g0 = lambda z: f(z) if z > -20 else f(-20) * max(0, (z + 45) / 25)
    arc = [(-F - R + R * cos(rad(a)), -22 - R * sin(rad(a))) for a in range(0, 56, 5)]
    e = arc[-1]; tx, tz = -sin(rad(55)), -cos(rad(55))
    e2 = (e[0] + 8 * tx, e[1] + 8 * tz)
    inner = [(-F, -.1)] + arc + [e2]                       # bed line, y-z
    rock = pyz([(0, -.1)] + inner[0:1] + inner[1:] + [(e2[0] + 4, e2[1] - 5), (0, e2[1] - 5)], -W2 - WALL, W2 + WALL)
    outl = [(q[0], q[1]) for q in inner]; off = [(min(TOP, q[0]) if i < 2 else q[0] - 18 * cos(rad(min(55, 5 * (i - 1)))), q[1] + (0 if i < 2 else 18 * sin(rad(min(55, 5 * (i - 1)))))) for i, q in enumerate(inner)]
    walls = pyz(outl + off[::-1], -W2 - WALL, W2 + WALL).cut(B(-W2, W2, -200, 20, -200, 20))
    falls = rock.union(walls)
    falls = seat(falls, -15.)
    for s in (1, -1): falls = falls.cut(cx(-9, -52, *sorted((s * (W2 + WALL - 1.2), s * 30)), 5)).cut(cx(-22, -62, *sorted((s * (W2 + WALL - 1.2), s * 30)), 4)).cut(cx(-9, -38, *sorted((s * (W2 + WALL - 1.2), s * 30)), 3))
    # turn-lock: flat I shape. drawn locked (bar across the slot). neck is round so it can turn in the slot
    def lock(neck=2.21 + 1.6 + .25, x=0.):
        y1 = -1.6 + neck; hd = -4.0
        bar = [(-8.1, hd), (8.1, hd), (8.1, -1.6), (3, -1.6), (3, y1), (6.6, y1), (6.6, y1 + .9), (5.2, y1 + 2.5)]
        w = pxy(bar + [(-u, v) for u, v in reversed(bar[2:])], -2.6, 2.6)
        w = w.cut(B(-20, 20, -1.6, y1, -9, 9).cut(cy(0, 0, -3, 9, 3))).cut(B(-9, 9, hd - 1, hd + 1.1, -.7, .7))
        return mv(w, x)
    LK = lock()
    post = front_post(-90, LZ * 3 + 30)
    # quarter-turn fish: nose and tail swing into windows in the banks
    fish = pxz([(15.1, 0), (13, 2.6), (8, 6), (1, 7.2), (-6, 5), (-9.4, 2.4), (-12.6, 5.6), (-15, 3), (-13.6, 0), (-15, -3), (-12.6, -5.6), (-9.4, -2.4), (-6, -5), (1, -7.2), (8, -6), (13, -2.6)], *FY)
    fish = fish.cut(cy(9, 2, -30, 0, 1.1)).cut(pxz([(4, -4.6), (4.9, -4.6), (4.9, 4.6), (4, 4.6)], FY[0] - 1, FY[0] + .8)).cut(pxz([(-2.6, -3), (2, -3), (-1, 0.4)], -30, 0))
    # test strip: three locks with necks 0.15 mm apart, on one runner, printed flat
    tests = None
    for i in range(3):
        w = lock(2.21 + 1.6 + .1 + .15 * i, 20. * i - 20)
        for k in range(i + 1): w = w.cut(cz(20. * i - 20 - 5.2 + 2 * k, -4, -9, 9, .5))
        tests = w if tests is None else tests.union(w)
    tests = tests.union(B(-28.1, 28.1, -5.6, -3.9, -2.6, 2.6))
    floor_ref = seat(B(-20, 20, -4, 0, -20, 20), 0)
    turnl = {a: r3(hit(rot(LK, a, ax=(0, 1, 0)), front_post(-30, 30)) + hit(rot(LK, a, ax=(0, 1, 0)), floor_ref)) for a in (0, 30, 45, 60, 90)}
    ins = r3(max(hit(mv(rot(LK, 90, ax=(0, 1, 0)), 0, -d, 0), comp([front_post(-30, 30), floor_ref])) for d in (1, 3, 6)))
    pull = hit(mv(LK, 0, -.6, 0), front_post(-30, 30)) > 1
    zf = 37.5; fa = {a: r3(hit(mv(rot(fish, a, ax=(0, 1, 0)), f(zf), 0, zf), straight)) for a in (0, 20, 35, 50, 70, 90)}
    fins = r3(hit(mv(rot(fish, 90, ax=(0, 1, 0)), f(zf), -12, zf), straight)); fheld = hit(mv(fish, f(zf), -2, zf), straight) > 1
    segs = [(0, 0, 0), (0, 0, 2 * LZ)]
    locks = [(0, 0, z + s[2]) for s in segs for z in LOCKS] + [(0, 0, LZ + 15), (0, 0, LZ + 135), (0, 0, -15)]
    fat = [(f(z), 0, z + s[2]) for s in segs for z in FISH] + [(f(112.5), 0, LZ + 112.5)]
    mvf = dict(axis=[0, 1, 0], about=[r3(f(FISH[0]) / MM), 0, r3(FISH[0] / MM)]); mvf['from'], mvf['to'] = 0, 90
    pcs = [P('lock-test', tests, 'print-petg', color='#888888', fill=1., pr=[56.2, 10.5, 5.2], shown=False),
           P('turn-lock', LK, 'print-petg', locks, '#8a8f98', 1., [16.2, 9.4, 5.2]),
           P('reach', straight, 'print-petg', segs, '#3f8fd2', .8, [39, 150, 22]), P('branch', branch, 'print-petg', [(0, 0, LZ)], '#3f8fd2', .8),
           P('waterfall', falls, 'print-petg', color='#5fb4e5', fill=.4), P('fish-gate', fish, 'print-petg', fat, '#f08a4b', 1., [30.1, 14.4, 2.6])]
    s = finish(slug, 'one', pcs, [post], [], wall=1.7, checks=dict(lock_turn_overlap_mm3=turnl, lock_turns=all(v < .05 for v in turnl.values()), lock_goes_in_overlap_mm3=ins, lock_goes_in=ins < .05, lock_holds=bool(pull),
        fish_turn_overlap_mm3=fa, fish_turns=all(v < .05 for v in fa.values()), fish_lifts_out=fins < .05, fish_holds=bool(fheld), space_under_fish_mm=[26, 11.8], cords_6mm_under_fish=4))
    catalog(slug, {'one': s}, name='Cable river', line='A winding cord channel that locks into the front slot of a post, with a side branch and a spout at the bottom.', tag='Cords go with the flow. Salmon stand guard.',
        fit='one-post', material='PETG', process='3D printed', warning='For low-voltage cords and phone or lamp leads that stay cool. Do not pack it with hot power bricks. The fish are small parts: keep them from toddlers and pets.',
        notes=UNTESTED + SLOT + 'Print the lock test first. It has three locks with slightly longer necks, marked with one, two and three nicks. Try them on your real bar, then print the turn-lock to match: the neck in the file is the middle one, plus or minus 0.15 mm. '
        'It needs no bolts. Drop each lock through the channel floor into the front slot and give it a quarter turn with a flat screwdriver. We chose a turning lock over a springy clip because thin printed clips tire and snap. '
        'The fish hold the cords in: lay one along the channel, then turn it so nose and tail swim into the slots in the banks. Four 6 mm cords fit under a fish. Repeat the straight reach as far up the post as you like. '
        'Print channels on their backs. Weights use 80 percent of solid for channels and 40 percent for the waterfall.')


# ================================================================== 7. dry box dock
def dry_box_dock(slug):
    BW, BL, BH = 120., 235., 235.                       # box this was drawn round
    # snail: a front stop for the box with a head that carries the feed tube. x = 0 middle, y = 0 is the box's front face, z = 0 deck top
    yw = -6.
    snail = pxz([(-52, 0), (52, 0), (52, 18), (44, 27), (30, 22), (18, 30), (-18, 30), (-30, 22), (-44, 27), (-52, 18)], yw, 0)
    for s in (1, -1):
        snail = snail.union(B(*sorted((s * 24, s * 52)), -22, yw + 1, 0, 5)); snail = snail.cut(cz(s * 38, -14, -1, 9, 2.2)).cut(cz(s * 38, -14, 3, 9, 4.4))
    body = [(1, 0), (-40, 0), (-42, 3), (-40, 6), (-34, 9), (-36, 22), (-42, 36), (-40, 47), (-34, 53), (-24, 52), (-18, 44), (-12, 32), (yw + 1, 28), (yw + 1, 0)]
    neck = cq.Workplane('YZ', origin=(-13, 0, 0)).polyline(body[2:]).close().extrude(26)
    try: neck = neck.edges('%LINE and (<X or >X)').chamfer(1.2)
    except Exception: print('   snail chamfer skipped')
    snail = snail.union(neck).union(B(-13, 13, -38, 0, 0, 4))
    for s in (1, -1):                                     # eye stalks
        st = cq.Workplane('XY', origin=(s * 7, -29, 46)).circle(3.6).extrude(25).union(cq.Workplane('XY').sphere(6).translate((s * 7, -29, 73)))
        snail = snail.union(rot(st, s * 9, (s * 7, -29, 46), (0, 1, 0)))
    TZ = 38.                                              # tube bore, level, 4 mm tube with room to slide
    snail = snail.cut(cy(0, TZ, -70, 5, 2.2)).cut(cy(0, TZ, -48, -31, 3.2))
    snail = snail.cut(B(-90, 90, -90, 90, -9, 0))
    # smile
    snail = snail.cut(cy(0, 30.5, -60, -38.5, 6).cut(cy(0, 32.5, -70, -20, 6.4)).cut(B(-13, 13, -70, 0, 32, 60)))
    leaf = cy(0, TZ, -42.6, -32, 3.0).union(pxz([(0, TZ - 6), (9, TZ - 3), (14, TZ + 6), (13, TZ + 16), (6, TZ + 24), (0, TZ + 30), (-6, TZ + 24), (-13, TZ + 16), (-14, TZ + 6), (-9, TZ - 3)], -46, -42.5))
    leaf = leaf.cut(B(-.6, .6, -47, -45.2, TZ, TZ + 27))
    for k in range(3):
        for s in (1, -1): leaf = leaf.cut(pxz([(s * .3, TZ + 3 + 7 * k), (s * 9, TZ + 9 + 7 * k), (s * 9, TZ + 10.2 + 7 * k), (s * .3, TZ + 4.2 + 7 * k)], -47, -45.2))
    # rear chock: a low corner that keeps the back of the box from wandering; slides on a slot
    ch = B(-52, 52, 0, 5, 0, 18).union(B(-52, 52, 0, 20, 0, 4))
    for s in (1, -1): ch = ch.union(pyz([(4, 3), (19, 3), (4, 17)], *sorted((s * 14, s * 18)))).cut(rr(4.4, 9, 2.1, -1, 9, s * 34, 12.5))
    ch = ch.cut(cy(0, 27, -9, 9, 14))
    sizes = {}
    for bay, n in (('32', 5), ('37', 6), ('24', 3)):
        W = (int(bay) - 1.12) * MM; c = 2 * AL; yb = -7.; xe = W / 2 - c - 1; pitch = 143.
        yr = yb - 25.; yfb = yr - BL; yf = yfb - 24.         # box back face, box front face, front of the tray
        front = [(-xe, c), (-xe, 20), (-xe + 12, 32), (xe - 12, 32), (xe, 20), (xe, c)]
        back = [(-xe, c), (-xe, 20), (-xe + 12, 32), (xe - 12, 32), (xe, 20), (xe, c)]
        sheet = side_holes(tray(W, yf, yb, AL, front, back, end_outline(yf, yb, AL, 78, 14), front_down=True), (10, 68))
        X = [pitch * (i - (n - 1) / 2) for i in range(n)]
        for x in X:
            for s in (1, -1):
                sheet = sheet.cut(cz(x + s * 38, yfb - 14, -5, 9, 2.2)).cut(rr(4.4, 5, 2.1, -5, 9, x + s * 34, yr + 11.5))
            # spiral of holes under each box, like a shell
            pts = [(x + (5 + 4.6 * a) * cos(a), (yr + yfb) / 2 + (5 + 4.6 * a) * sin(a), 6 - .1 * a) for a in [2.0 + .95 * k - .028 * k * k for k in range(11)]]
            for px, py, rr_ in pts: sheet = sheet.cut(cz(px, py, -5, 9, max(3.6, rr_ - .5)))
        at = [(x, yfb, AL) for x in X]; atc = [(x, yr, AL) for x in X]
        bx = rr(BW, BL - .6, 14, .2, BH, 0, 0); bx = bx.cut(rr(BW - 5, BL - 5.6, 12, 3, BH + 5))
        bx = bx.cut(cy(0, TZ, -BL, 0, 5))                    # where the feed fitting goes
        lid = rr(BW + 2, BL + 1.4, 14, BH, BH + 12)
        sp = cx(0, 112, -33, 33, 100).cut(cx(0, 112, -40, 40, 27)).cut(cx(0, 112, -28, 28, 130).cut(cx(0, 112, -29, 29, 70)))
        boxat = [(x, (yr + yfb) / 2, AL) for x in X]
        W_lb = n * (1.0 + .25 + .7) * 2.2046
        A = AL / MM; dk = (yb - yf) / MM
        # the box lifts straight up past the snail
        solidbox = rr(BW, BL - .6, 14, .2, BH + 12)
        lift = {d: r3(hit(mv(solidbox, X[0], (yr + yfb) / 2, AL + d), mv(comp([snail]), *at[0])) + hit(mv(solidbox, X[0], (yr + yfb) / 2, AL + d), mv(ch, *atc[0]))) for d in (0, 15, 40)}
        cg = 1.45 - (yr + yfb) / 2 / MM
        pcs = [P('tray', sheet, 'al5052-0.09', color='#c9ced6', blank_in=[r2(W / MM + 2 * 74 / MM), r2((yb - yf + 64 - 7.8) / MM)], bends=4),
               P('snail', snail, 'print-petg', at, '#8fbf6a', .5, [104, 42, 79], shared=True), P('rear-stop', ch, 'print-petg', atc, '#6d9a4e', .6, [104, 20, 18], shared=True),
               P('leaf-plug', leaf, 'print-petg', [at[-1]], '#3f8f3f', 1., [36, 28, 13.5], shared=True),
               P('dry-box-stand-in', comp([bx]), 'bought', boxat, '#dbe9f2'), P('spool-stand-in', sp, 'bought', boxat, '#e07a3f')]
        sizes[bay] = finish(slug, bay, pcs, posts_for(int(bay), -40, 300), [('bolt-1/4-20x3/8+nut', 4, None), ('washer-1/4-1/16-thick', 4, None), ('screw-m4x12+nut', 4 * n, 'M4 x 12 mm button head screw with nut'),
            ('dry-box-1kg', n, 'airtight one-spool filament dry box, about 235 mm long, 120 mm wide'), ('tube-ptfe-4x2', n, 'PTFE tube, 4 mm outside, 2 mm bore, about 150 mm for each box'), ('fitting-pc4-m10', n, 'PC4-M10 push-fit tube coupler, if your box has no outlet')],
            wall=1.7 - .25, native=t.check_native(sheet, int(bay), (10 / MM, 68 / MM)),
            checks=dict(boxes=n, box_drawn_for_mm=[235, 120, 235], box_on_its_dock_mm=[235, 120, 290], headroom_to_lift_box_mm=235 + 35, headroom_to_lift_box_on_dock_mm=290 + 35, boxes_front_from_wall_in=r2(1.45 - yfb / MM), inside_tipping_limit=1.45 - (yfb - 46) / MM < 13.95, gap_between_boxes_mm=pitch - BW, box_length_range_mm=[232, 238], box_lift_overlap_mm3=lift, box_lifts_out=all(v < .05 for v in lift.values()), tube_height_above_deck_mm=TZ, tube_bore_mm=4.4,
                        full_boxes_weight_lb=r2(W_lb), box_middle_from_wall_in=r2(cg), sag_in_worked_out_with_full_boxes=sag(W_lb, float(bay) - 1.3, [(A, 1.26, -.55), (dk, A, .045), (A, 1.26, .63)])))
    catalog(slug, sizes, name='Snail docks', line='A shelf that docks airtight filament boxes, each with a snail that guides the filament out.', tag='The spool is the shell. Slow and very dry.',
        fit='bolt-on', material='5052 aluminum, 0.090 in, with PETG docks', process='laser cut, 4 bends; 3D printed', warning='A full row of boxes is a real load on two posts. Tether the frame before you fill it. The tall boxes hide the bolts, so tighten those first.',
        notes=UNTESTED + 'Drawn for the Polymaker PolyDryer box by itself: 235 mm long, 120 mm wide and 235 mm high, the size shops list for the box alone. The maker\'s page gives the same length and width but 290 mm high. We take that to be the box on its drying dock, which is listed as 55 mm high, but have not confirmed it. Measure your box first. The rear stop slides about 3 mm either way to suit; for other sizes, move the holes. '
        'A box has to rise about 31 mm to clear the snail. Leave 325 mm free above the deck, which covers the maker\'s 290 mm. 270 mm is enough for a 235 mm box. The dock is not meant to run on this shelf. The filament runs through a 4 mm PTFE tube from the box, through the snail and out of its mouth. If your box has no outlet, drill it 38 mm above its base and fit a push-in coupler. '
        'When a spool is resting, plug the mouth with the leaf. The plug slows damp air but does not seal like the box does. The holes under each box follow the spiral of a shell. '
        'Print the snails standing up, on the flat foot; the chin may need a little support. Print the leaf face down. Weights use 50 to 60 percent of solid. '
        'The sag figure is worked out by formula. It is not a rating. ' + AIR)


JOBS = {'gridfinity-shelf': gridfinity_shelf, 'tool-turret': tool_turret, 'solder-station': solder_station, 'third-hand': third_hand, 'parts-carousel': parts_carousel, 'cable-river': cable_river, 'dry-box-dock': dry_box_dock}
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--render']: RENDER = a[1]; Path(RENDER).mkdir(parents=True, exist_ok=True); a = a[2:]
    for k in a or JOBS: JOBS[k](k)
