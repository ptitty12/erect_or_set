# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Seven playful parts for a 1 in T-slot wall. Our own designs.
Usage: python -I build_new_play.py [slug ...] [--render <folder>]     Each slug takes up to a minute.
Inside this file most sizes are millimetres; inch parts use t.box. Axes as in tslot.py."""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tslot as t
import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
MM = 25.4
WALL = 1.7
DENS = {'steel': .2836, 'rod-s': .2836, 'al505': .097, 'plywo': .025, 'acryl': .043, 'print': .0459, 'bough': .05}
RENDER = None
LIGHT, DARK, RED, YEL, BLUE, GREEN, WOOD, ALU, CLEAR = '#efe9dc', '#33363b', '#e2492f', '#f4b81f', '#2f6fd0', '#3aa66a', '#d9b98a', '#c3c8cc', '#bfe3ee'


# ------------------------------------------------------------ small helpers (mm)
def bx(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl(ax, r, a0, a1, u, v):
    """Cylinder along ax from a0 to a1. (u, v) are the other two coordinates in x, y, z order."""
    a0, a1 = sorted((a0, a1)); d = {'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}[ax]
    p = {'x': (a0, u, v), 'y': (u, a0, v), 'z': (u, v, a0)}[ax]
    return cq.Workplane(obj=cq.Solid.makeCylinder(r, a1 - a0, cq.Vector(*p), cq.Vector(*d)))


def xz(pts, y0, y1):
    """Polygon in x, z pulled along y."""
    y0, y1 = sorted((y0, y1))
    return cq.Workplane('XZ').polyline(pts).close().extrude(y1 - y0).translate((0, y1, 0))


def yz(pts, x0, x1):
    x0, x1 = sorted((x0, x1))
    return cq.Workplane('YZ').polyline(pts).close().extrude(x1 - x0).translate((x0, 0, 0))


def comp(*w): return cq.Workplane(obj=cq.Compound.makeCompound([s for q in w for s in q.solids().vals()]))
def mv(w, x=0, y=0, z=0): return w.translate((x, y, z))
def bb(w):
    b = cq.Compound.makeCompound(w.solids().vals()).BoundingBox(); return (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax)
def apart(a, b): return any(a[i + 1] <= b[i] + 1e-6 or b[i + 1] <= a[i] + 1e-6 for i in (0, 2, 4))
def ov(a, b): return 0. if apart(bb(a), bb(b)) else t.overlap(a, b)
def dist(w, p, r):
    """Room (mm) between a ball of radius r centred on p and the part. Below 0 it does not fit."""
    v = cq.Vertex.makeVertex(*p); c = cq.Compound.makeCompound(w.solids().vals())
    return c.distance(v) - r
def ball(p, r): return cq.Workplane('XY').sphere(r).translate(p)


class P:
    """One made piece, drawn where it sits. at = inches."""
    def __init__(s, name, wp, mat, color, at=None, fill=None, print_mm=None, file=None, **kw):
        s.file = file or name          # pieces of one shape in several colors share a file
        s.name, s.wp, s.mat, s.color, s.at, s.fill, s.pm, s.kw = name, wp, mat, color, at or [[0, 0, 0]], fill, print_mm, kw
    def all(s): return comp(*[mv(s.wp, *[c * MM for c in a]) for a in s.at])


class Part:
    def __init__(s, slug, **meta):
        s.slug = slug; s.meta = meta; s.sizes = {}; (ROOT / 'parts' / slug).mkdir(parents=True, exist_ok=True)

    def size(s, key, pieces, posts, hardware, extra, pins=(), bolted=None, shared=(), view=(), touch=1e-4, cam=None):
        """Save, reload, check, render one size. pins = bolt shanks that must be clear. bolted = (bay, holes, bracket names)."""
        files = []; A = {}; bad = []; valid = True
        for p in pieces:
            suf = '' if key == 'one' or p.name in shared else f'-{key}-in'
            f = ROOT / 'parts' / s.slug / f'{s.slug}-{p.file}{suf}.step'
            t.save(p.wp, f); q = t.load(f); p.wp = q; A[p.name] = p.all()
            n = q.solids().size(); ok = n == 1 and all(x.isValid() for x in q.solids().vals()); valid &= ok
            if not ok: bad.append(f'{p.name}: {n} solids or not valid')
            v = t.volume(q)
            d = dict(path=f.relative_to(ROOT).as_posix(), qty=len(p.at), source='ours', material=p.mat, color=p.color)
            if len(p.at) > 1 or any(p.at[0]): d['at'] = [[round(c, 4) for c in a] for a in p.at]
            if p.mat.startswith('print'):
                b = bb(q); pm = p.pm or [b[1] - b[0], b[3] - b[2], b[5] - b[4]]
                d['grams'] = round(v * MM ** 3 / 1000 * 1.27 * p.fill); d['grams'] = d['grams'] or 1
                d['print_in'] = [round(c / MM, 2) for c in pm]
                if max(pm) > 250: bad.append(f'{p.name} too big to print')
            else: d['weight_lb'] = round(v * DENS[p.mat[:5]], 3)
            if p.mat[:5] in ('al505', 'steel'): d.update(bends=0, holes_tapped=0, countersinks=0)
            if 'blank_in' not in p.kw and p.mat[:5] in ('plywo', 'acryl', 'al505'):
                e = sorted((round(x, 2) for x in (lambda b: [(b[1] - b[0]) / MM, (b[3] - b[2]) / MM, (b[5] - b[4]) / MM])(bb(q))), reverse=True)
                d['blank_in'] = e[:2]
            d.update(p.kw); files.append(d)
            if f.stat().st_size > 1.5e6: bad.append(f'{p.name} file {f.stat().st_size / 1e6:.1f} MB')
        # pieces against posts, each other and themselves
        hit_post = sum(ov(a, q) for a in A.values() for q in posts); worst = 0; K = list(A)
        for i, a in enumerate(K):
            for b in K[:i]:
                h = ov(A[a], A[b]); worst = max(worst, h)
                if h > touch: bad.append(f'{a} hits {b} {h:.4f} in3')
        for p in pieces:
            I = [mv(p.wp, *[c * MM for c in a]) for a in p.at]
            if len(I) > 1:
                B = [bb(i) for i in I]
                for i in range(len(I)):
                    for j in range(i):
                        if not apart(B[i], B[j]) and t.overlap(I[i], I[j]) > touch: bad.append(f'{p.name} copies {i},{j} meet')
        if hit_post > 1e-4:
            bad.append('hits post: ' + ', '.join(f'{k} {ov(a, q):.4f}' for k, a in A.items() for q in posts if ov(a, q) > 1e-5))
        ph = 0
        for pin in pins:
            for k, a in list(A.items()) + [('post', q) for q in posts]:
                h = ov(pin, a); ph += h
                if h > 1e-4: bad.append(f'bolt hits {k} {h:.4f}')
        c = dict(valid=valid, pieces=sum(len(p.at) for p in pieces), post_overlap_in3=round(hit_post, 5), piece_overlap_in3=round(worst, 5), bolt_overlap_in3=round(ph, 5))
        if bolted:
            bay, holes, names = bolted
            r = t.check_native(comp(*[A[n] for n in names]), bay, holes, solids=len(names))
            c.update(width=r['width'], bolt_overlap_in3=round(ph + r['bolt_overlap_in3'], 5))
            if not r['ok']: bad.append('frame: ' + str(r))
        for k, v in extra.items():
            if isinstance(v, tuple):              # (value, passed)
                c[k] = v[0]
                if not v[1]: bad.append(k)
            else: c[k] = v
        c['failed'] = bad; c['ok'] = not bad
        b = bb(comp(*A.values())); front = WALL + ((-.25 if bolted else 0) - b[2] / MM)
        z = dict(files=files, size_in=[round((b[i + 1] - b[i]) / MM, 2) for i in (0, 2, 4)], front_from_wall_in=round(front, 2), hardware=hardware, check=c)
        s.sizes[key] = z
        print(s.slug, key, json.dumps(c), 'size', z['size_in'], 'front', z['front_from_wall_in'],
              'grams', sum(f.get('grams', 0) * f['qty'] for f in files), 'lb', round(sum(f.get('weight_lb', 0) * f['qty'] for f in files), 2), flush=True)
        if RENDER: render([(A[p.name], p.color, .28 if p.color == CLEAR else 1) for p in pieces] + [(q, '#aab0b5', 1) for q in posts] + list(view), f'{s.slug}-{key}', cam)
        return A

    def write(s):
        m = s.meta
        d = dict(slug=s.slug, name=m['name'], group='play', line=m['line'], tag=m['tag'], groma=None, original=True, fit=m['fit'], also_fits=[],
                 material=m['material'], process=m['process'], changes=['New part.'], warning=m['warning'], notes=m['notes'], sizes=s.sizes)
        (ROOT / 'catalog' / (s.slug + '.json')).write_text(json.dumps(d, indent=1), encoding='utf-8')


def render(items, name, cams=None):
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
    import numpy as np
    ren = vtk.vtkRenderer(); ren.SetBackground(1, 1, 1)
    for wp, col, op in items:
        for sh in wp.vals():
            vs, fs = sh.tessellate(.25, .3)
            pd = vtk.vtkPolyData(); pt = vtk.vtkPoints(); pt.SetData(numpy_to_vtk(np.array([v.toTuple() for v in vs]), deep=True))
            ca = vtk.vtkCellArray(); f = np.hstack([np.full((len(fs), 1), 3), np.array(fs)]).astype(np.int64)
            ca.ImportLegacyFormat(numpy_to_vtkIdTypeArray(f.ravel(), deep=True)); pd.SetPoints(pt); pd.SetPolys(ca)
            cl = vtk.vtkCleanPolyData(); cl.SetInputData(pd)
            nm = vtk.vtkPolyDataNormals(); nm.SetInputConnection(cl.GetOutputPort()); nm.SetFeatureAngle(30); nm.SplittingOn()
            fe = vtk.vtkFeatureEdges(); fe.SetInputConnection(cl.GetOutputPort()); fe.SetFeatureAngle(30); fe.ColoringOff()
            c = [int(col[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            for src, line in ((nm, 0), (fe, 1)):
                mp = vtk.vtkPolyDataMapper(); mp.SetInputConnection(src.GetOutputPort()); mp.ScalarVisibilityOff()
                a = vtk.vtkActor(); a.SetMapper(mp); a.GetProperty().SetColor(*([.15] * 3 if line else c)); a.GetProperty().SetOpacity(op)
                a.GetProperty().SetAmbient(.3); a.GetProperty().SetDiffuse(.75)
                ren.AddActor(a)
    for i, (az, el, zoom) in enumerate(cams or [(-28, 18, 1.35), (38, -14, 1.35)]):
        cam = ren.GetActiveCamera(); cam.SetFocalPoint(0, 0, 0); cam.SetPosition(0, -1, 0); cam.SetViewUp(0, 0, 1)
        cam.Azimuth(az); cam.Elevation(el); ren.ResetCamera(); cam.Zoom(zoom); ren.ResetCameraClippingRange()
        w = vtk.vtkRenderWindow(); w.SetOffScreenRendering(1); w.SetMultiSamples(4); w.SetSize(1000, 1000); w.AddRenderer(ren); w.Render()
        g = vtk.vtkWindowToImageFilter(); g.SetInput(w); g.ReadFrontBufferOff()
        o = vtk.vtkPNGWriter(); o.SetFileName(str(Path(RENDER) / f'{name}-{i}.png')); o.SetInputConnection(g.GetOutputPort()); o.Write()
        w.RemoveRenderer(ren)


def hw(id, qty, bought=None):
    d = dict(id=id, qty=qty)
    if bought: d['bought_as'] = bought
    return d


# ------------------------------------------------------------ hang bolt: a button-head bolt, washer and printed collar in the post's front slot
HANG = [hw('bolt-1/4-20x1/2-button+nut', 1), hw('washer-1/4-1/16-thick', 1)]
def hang_ghost(z):
    return comp(cyl('y', 7.9, -5.2, -3.6, 0, z), cyl('y', 5.6, -8.6, -5.2, 0, z), cyl('y', 3.17, -3.6, 7.4, 0, z))
def hang_pin(z): return cyl('y', 3.17, -3.6, 7.4, 0, z)
def collar(z): return cyl('y', 4.8, -3.6, 0, 0, z).cut(cyl('y', 3.3, -4, 1, 0, z))
def keyhole(w, z):
    """Hangs on a collar at z. Lift 13 mm and it comes off."""
    return w.cut(cyl('y', 8.75, -60, 1, 0, z - 13).intersect(bx(-20, 20, -3.7, 1, z - 40, z + 40)))\
        .cut(bx(-5.1, 5.1, -3.7, 1, z - 13, z)).cut(cyl('y', 5.1, -3.7, 1, 0, z))
def slotkey(z): return bx(-3, 3, -3.2, 2.2, z, z + 22)      # glued in the module, slides in the post's slot
def keycut(w, z): return w.cut(bx(-3.1, 3.1, -3.3, 1, z - .1, z + 22.1))


# ============================================================ 1. marble run
PY = -23.; H = 128.; PITCH = 130.; MR = 8.; MR_BIG = 8.5     # port centre, module height, marble radius: 16 mm, and 17 mm for a fat one

def plate(w, h=H, r=10):
    p = bx(-w, w, -3.2, 0, 0, h).edges('|Y').fillet(r)
    return p

RP = [(-3.2, 3.2), (-26, 0), (-35, 9), (-38, 9), (-30, -3), (-3.2, -1)]     # ramp section: floor leans to the front, 45 degree lip
def ramp(x0, x1, z0, s):
    """Ramp with floor line z0 at x0, slope s = dz/dx."""
    L = x1 - x0
    w = cq.Workplane('YZ').polyline(RP).close().extrude(L).translate((x0, 0, 0))
    m = cq.Matrix([[1, 0, 0, 0], [0, 1, 0, 0], [s, 0, 1, z0 - s * x0], [0, 0, 0, 1]])
    return cq.Workplane(obj=w.val().transformGeometry(m))
def seat(r):
    """Centre of a ball resting on the floor and lip: (y, height over the floor line)."""
    a = math.atan2(3.2, 22.8); n1 = (-math.sin(a), math.cos(a)); n2 = (math.sqrt(.5), math.sqrt(.5))    # normals of floor and lip through (-26, 0)
    # n1.(p) = r, n2.(p) = r
    d = n1[0] * n2[1] - n1[1] * n2[0]
    return -26 + (r * n2[1] - n1[1] * r) / d, (n1[0] * r - r * n2[0]) / d


def zigzag():
    W = 80; s = math.tan(math.radians(8))
    p = plate(W)
    for x, z in [(-60, 108), (-42, 108), (-24, 112), (30, 78), (48, 76), (12, 72), (-6, 69), (-24, 66), (-42, 64), (24, 112), (42, 112), (60, 110), (30, 40), (48, 42), (30, 22), (48, 22), (62, 32), (-40, 10), (-58, 12), (48, 6 + 4)]:
        p = p.cut(cyl('y', 5.5, -4, 1, x, z))
    p = p.union(bx(-W, -W + 3, -38, -3.2, 14, 84)).union(bx(W - 3, W, -38, -3.2, 48, 116))
    p = p.union(ramp(-14, 54, 100 + 14 * s, -s)).union(ramp(-54, W - 1, 65 - 108 * s, s)).union(ramp(-W + 1, -11, 26 + 25 * s, -s))
    p = p.union(bx(-15, -12, -38, -3.2, 100, H))
    # way out: a square well over the port
    well = bx(-14, 14, -38, -9, 0, 24).union(bx(-14, 14, -38, -35, 0, 40)).cut(bx(-11, 11, -35, -12, -1, 60)).cut(bx(-15, -11, -36, -9, 20.2, 60))
    p = p.union(well).union(bx(-14, 14, -9.2, -3.2, 0, 16)).union(bx(11, 14, -38, -3.2, 0, 46))
    p = p.cut(bx(-11, 11, -35, -12, -1, 19))
    p = keycut(keyhole(p, 116), 24)
    p = p.intersect(bx(-W, W, -38, 0, 0, H)).clean()
    path = lambda r: ([(0, PY, z) for z in (127, 118)] + [(x, seat(r)[0], 100 - s * x + seat(r)[1] / math.cos(math.radians(8)) + .3) for x in (0, 15, 30, 45, 53)]
        + [(65.5, seat(r)[0], z) for z in (100, 90, 80)] + [(x, seat(r)[0], 65 + s * (x - 54) + seat(r)[1] / math.cos(math.radians(8)) + .3) for x in (65, 40, 20, 0, -20, -40, -53)]
        + [(-65.5, seat(r)[0], z) for z in (55, 45)] + [(x, seat(r)[0], 26 - s * (x + 54) + seat(r)[1] / math.cos(math.radians(8)) + .3) for x in (-64, -40, -20, -12)]
        + [(0, PY, z) for z in (26, 15, 5, -3)])
    return p, path


HR, HP = 26., 36.           # spiral radius and drop a turn
def spiral():
    ax = PY - HR; ze = 10.; a0 = -32.; turns = 1080. - 28 - a0
    L = HP * turns / 360
    prof = [(13, 2.5), (20, 0), (30, 0), (35, 5), (35, 11), (37.4, 11), (37.4, .5), (13, -23.9)]
    path = cq.Wire.makeHelix(HP, L, HR)
    w = cq.Workplane('XZ').polyline(prof).close().sweep(cq.Workplane(obj=path), isFrenet=True)
    # built climbing anticlockwise from angle 0; the low end sits 28 degrees short of the port
    ang = 90. + 28.      # port is at 90 degrees (toward the post)
    w = w.rotate((0, 0, 0), (0, 0, 1), ang).translate((0, ax, ze + 28 / 360 * HP))
    end = a0             # the top end runs 32 degrees past the port, closed by a stop
    q = plate(26).union(cyl('z', 40, 0, 3, 0, ax)).union(bx(-26, 26, -30, 0, 0, 3))
    q = q.union(cyl('z', 14, 0, H - 4, 0, ax)).union(w.intersect(bx(-60, 60, -110, 0, 0, H)))
    top = ze + 28 / 360 * HP + L
    q = q.union(bx(13, 36.4, -1.5, 1.5, top - 14, H).rotate((0, 0, 0), (0, 0, 1), 90 - a0 + 2 - 2).translate((0, ax, 0)))
    for s in (1, -1):
        q = q.union(bx(s * 21, s * 23.4, -30, -3, 0, H).cut(cyl('z', 36.4, -1, 200, 0, ax)))
    q = q.cut(cyl('z', 12, -1, H - 12, 0, ax))
    q = q.cut(cyl('z', 11, -1, 4, 0, PY))
    q = keycut(keyhole(q, 116), 24)
    def path_(r):
        o = [(0, PY, 127 + r - 8)]
        for k in range(0, 1080 - 27, 30):
            a = math.radians(90 + 1080 - k); z = ze + HP * (1080 - k) / 360
            o.append((HR * math.cos(a), ax + HR * math.sin(a), z + r / math.cos(math.radians(12.4)) + 1.1))
        return o + [(0, PY, z) for z in (14, 8, 0)]
    return q.clean(), path_


def flipflop(angle=-28.):
    W = 62; q = plate(W)
    for x in (-46, 46):
        for z in (100, 84, 68, 52): q = q.cut(cyl('y', 5.5, -4, 1, x, z))
    q = q.union(bx(-W, -W + 3, -36, -3, 6, 120)).union(bx(W - 3, W, -36, -3, 6, 120))
    for s in (1, -1):
        # side ramps lean to the window as well, so the marble keeps off the bolt
        f = xz([(s * 11, 4), (s * 11, 26), (s * 60, 34.6), (s * 60, 30), (s * 14, 21.5), (s * 14, 4)], -36, -3)
        q = q.union(f).union(xz([(s * 11, 0), (s * 14, 0), (s * 14, 23), (s * 11, 23)], -36, -3))
        q = q.union(bx(s * 10.7, s * 13.1, -36, -3, 104, H)).union(cyl('y', 3, -33, -3, s * 13.9, 59.85))
        for z in (12, 114):
            q = q.union(cyl('y', 5, -36, -3, s * 53, z))
            q = q.cut(cyl('y', 1.3, -40, -22, s * 53, z))
    q = q.union(bx(-11.5, 11.5, -12, -3, 0, 14)).union(cyl('y', 3, -34.6, -3, 0, 72)).cut(cyl('y', 1.3, -40, -22, 0, 72))
    q = keycut(keyhole(q, 116), 24).clean()
    win = bx(-W, W, -39.175, -36, 6, 120).edges('|Y').fillet(6)
    for s in (1, -1):
        for z in (12, 114): win = win.cut(cyl('y', 1.7, -45, -30, s * 53, z))
    win = win.cut(cyl('y', 4.2, -45, -30, 0, 72))        # room to reach the rocker's screw
    rk = bx(-26, 26, -33, -11, -1.2, 1.2).union(bx(-1.2, 1.2, -33, -11, 0, 31)).union(cyl('y', 5.6, -33, -11, 0, 0)).cut(cyl('y', 3.35, -40, 0, 0, 0))
    rk = rk.union(cyl('y', 2.2, -33, -11, 0, 31)).clean()
    def at(a): return rk.rotate((0, 0, 0), (0, 1, 0), a).translate((0, 0, 72))
    path = lambda r: [(0, PY, z) for z in (127, 116, 106)] + [(p, PY, z) for p, z in ((44, 60), (44, 52), (45, 43.5 + r - 8 + .2), (30, 40.9 + r - 8 + .2), (17, 38.6 + r - 8 + .2), (0, 30), (0, 15), (0, 0))]
    return q, win, at, path


def funnel():
    cy = -86.
    pts = [(10.5, 45), (14, 55), (24, 67.5), (40, 82.5), (72, 113), (72, H)]
    out = [(74.6, H), (74.6, 112), (41.6, 79.5), (26, 65), (16.6, 53.5), (13, 44.5), (13, 40), (10.5, 40)]
    rv = lambda q: cq.Workplane('XZ').polyline(q).close().revolve(360, (0, 0, 0), (0, 1, 0)).translate((0, cy, 0))
    bowl = rv(pts + out); inside = rv([(0, 39)] + [(10.5, 39)] + pts + [(72, H + 1), (0, H + 1)])
    half = rv([(0, 0), (11, 0), (11, 46), (15, 54), (25, 66), (41, 81), (73, 112.5), (73, H + 1), (0, H + 1)])
    # starter ledge: one third of a turn of helix against the wall. Drop a marble on it and it leaves sideways
    led = cq.Workplane('XZ').polyline([(50, -60), (50, 1), (56, 0), (62, 0), (73, 3), (73, -60)]).close()\
        .sweep(cq.Workplane(obj=cq.Wire.makeHelix(66, 22, 60)), isFrenet=True)
    led = led.translate((0, 0, 94)).rotate((0, 0, 0), (0, 0, 1), 10).translate((0, cy, 0)).intersect(inside)
    q = plate(26).union(bx(-26, 26, -100, 0, 0, 3)).cut(cyl('z', 11, -1, 4, 0, PY))
    # trough: floor falls 11 degrees back to the port
    zf = lambda y: 13 + (PY - 12 - y) * math.tan(math.radians(11))
    fl = yz([(-100, 0), (-100, zf(-100)), (PY - 12, 13), (PY - 12, 0)], -12.5, 12.5)
    walls = bx(-12.9, -10.3, -100, -3, 0, 42).union(bx(10.3, 12.9, -100, -3, 0, 42)).union(bx(-12.9, 12.9, -100, -97, 0, 42))
    walls = walls.cut(yz([(-90 + 24, 60), (-90 + 24, 41.9), (-40, 30), (0, 30), (0, 60)], -20, 20))
    q = q.union(fl).union(walls).union(bx(-12.9, 12.9, -10.6, -3, 0, 26))
    for s in (1, -1): q = q.union(bx(s * 18, s * 20.4, -84, -3, 0, H).cut(half))
    q = q.union(bowl).union(led).cut(bx(-10.3, 10.3, -96.9, -90, 39, 45)).cut(cyl('z', 10.5, 30, 46, 0, cy).intersect(bx(-20, 20, -200, 0, zf(-100) + 1, 60)))
    q = keycut(keyhole(q, 116), 24).clean()
    def path(r):
        o = []
        for (r0, z0), (r1, z1) in list(zip(pts, pts[1:]))[1:4]:          # riding round the bowl
            l = math.hypot(r1 - r0, z1 - z0); rm, zm = (r0 + r1) / 2, (z0 + z1) / 2
            o += [((rm - (z1 - z0) / l * (r + .4)) * math.cos(a), cy + (rm - (z1 - z0) / l * (r + .4)) * math.sin(a), zm + (r1 - r0) / l * (r + .4)) for a in (-.4, -1.2, -2.2)]
        c = math.cos(math.radians(11))
        return o + [(0, cy, z) for z in (60, 45, zf(cy) + r / c + .2)] + [(0, y, zf(y) + r / c + .2) for y in (-75, -60, -45, -36)] + [(0, PY, z) for z in (18, 8, -3)]
    return q, path


def tray():
    X = 86; h = 60; s = math.tan(math.radians(4)); y1, y2, y3, y4 = -13.5, -33, -35.4, -55
    q = plate(24, h).union(bx(-24, 24, y1, 0, 0, 34))
    zb = lambda x: 23 + s * x                          # back lane falls to the left
    zf = lambda x: 15.5 - s * (x + X - 2.4)            # front lane falls to the right
    q = q.union(xz([(-X, 0), (-X, zb(-X)), (14, zb(14)), (14, 0)], y2, y1)).union(xz([(-X, 0), (-X, zf(-X)), (X, zf(X)), (X, 0)], y4, y2 + .01))
    q = q.union(xz([(-X, 0), (-X, zb(-X) + 12), (14, zb(14) + 14), (14, 0)], y1, y1 + 2.4))
    q = q.union(xz([(-X + 28, 0), (-X + 28, zb(-X) + 10), (14, zb(14) + 14), (14, 0)], y3, y2)).union(xz([(14, 0), (14, 26), (X, 14), (X, 0)], y3, y2))
    q = q.union(xz([(-X, 0), (-X, 26), (X, 13.5), (X, 0)], y4 - 2.4, y4))
    q = q.union(bx(-X, -X + 2.4, y4 - 2.4, y1 + 2.4, 0, 28)).union(bx(X - 2.4, X, y4 - 2.4, y2, 0, 15)).union(bx(11.6, 14, y2, y1 + 2.4, 0, 42))
    # corner that turns the marble round
    q = q.union(cq.Workplane('XY').polyline([(-X + 2, y1 + 1), (-X + 2, y1 - 17), (-X + 19, y1 + 1)]).close().extrude(29))
    q = q.intersect(bx(-X, X, y4 - 2.4, 40, -1, h).edges('|Z').fillet(5)).intersect(bx(-X, X, -99, 0, 0, h))
    q = keycut(keyhole(q, 48), 6)
    for i, x in enumerate((X - 2.4 - 8, X - 2.4 - 24.3, X - 2.4 - 40.6)):
        q = q.cut(cq.Workplane('XZ', origin=(x, y4 - 2.4 + .7, 5.6)).text(str(i + 1), 9 - i * .5, 3, kind='bold'))
    path = lambda r: [(0, PY, z) for z in (55, 45, 35)] + [(x, -23.2, zb(x) + r + .2) for x in (0, -20, -40, -55)] + [(x, y, zf(-86) + r + 3) for x, y in ((-72, -33), (-72, -40))] \
        + [(x, -45.2, zf(x) + r + .2) for x in (-70, -40, 0, 40, 60, X - 2.4 - r - .1)]
    return q.clean(), path


def marble_run():
    p = Part('marble-run', name='Marble run', fit='one-post', tag='Gravity does the work. You get the credit.',
        line='Five printed modules hang down one post: a whirlpool bowl, a corkscrew, a zigzag, a flip-flop gate and a finish lane.',
        material='Printed PETG, with one clear acrylic window', process='3D printed in 5 modules, one small laser-cut window',
        warning='Small balls: a choking hazard for young children. A marble on a hard floor is also easy to slip on.',
        notes='For ordinary 16 mm (5/8 in) glass marbles. Every opening was checked with a 17 mm ball too. Bolts to the front slot. Each module hangs on one button-head bolt with a washer and a printed collar, so it lifts 13 mm and comes off with no tool. Start at the top when you take them down. '
              'Every module takes a marble in and lets it out at the same spot, so the middle three can go in any order, or you can print more of them. Bolts are 130 mm (5.12 in) apart, and the tray\'s bolt is 130 mm below the last one. '
              'The rocker in the flip-flop throws each marble the other way from the one before. The first marble home stops at the 1. Glue the small key in the back of each module: it sits in the post\'s slot and stops the module twisting. '
              'Print the zigzag, the flip-flop and the rocker on their backs, the rest standing up. Grams are for 25 percent fill, walls included. Not built yet, so expect to tune it: a drop of candle wax on the rocker pin helps.')
    z = [0, 62, 62 + PITCH, 62 + 2 * PITCH, 62 + 3 * PITCH]
    tr, pt = tray(); ff, win, rk, pf = flipflop(); zz, pz = zigzag(); sp, ps = spiral(); fu, pu = funnel()
    mods = [('tray', tr, pt, 0), ('flip-flop', ff, pf, 1), ('zigzag', zz, pz, 2), ('spiral', sp, ps, 3), ('funnel', fu, pu, 4)]
    ex = {}
    for n, w, path, i in mods:
        ex[f'gap_to_a_17_mm_ball_{n}_mm'] = (lambda m: (round(m, 2), m > 0))(min(dist(w, q, MR_BIG) for q in path(MR_BIG)))
        if RENDER and ex[f'gap_to_a_17_mm_ball_{n}_mm'][0] <= 0:
            print(n, [(tuple(round(c, 1) for c in q), round(dist(w, q, MR_BIG), 2)) for q in path(MR_BIG)])
    # rocker through its travel, and which way it wants to fall
    hits = [round(t.overlap(rk(a), comp(ff, win)), 5) for a in (-27.5, -14, 0, 14, 27.5)]
    r0 = rk(0); c = r0.val().Center(); m = r0.val().Volume() / 1000 * 1.27 * .6
    lean = m * (c.z - 72) * math.sin(math.radians(28)); push = 5.4 * 9.2 * math.cos(math.radians(28)) - 5.4 * 9.2 * math.sin(math.radians(28)) * 0
    ex.update(marble_mm=16, narrowest_opening_mm=19.5, how='a 17 mm ball set just off the floor (0.1 to 0.4 mm) at 95 points down the path', slopes_deg={'funnel trough': 11, 'spiral': round(math.degrees(math.atan(HP / (2 * math.pi * HR))), 1), 'zigzag': 8, 'flip-flop': 10, 'tray': 4},
        rocker_overlap_at_5_angles_in3=(hits, max(hits) < 1e-4), rocker_weight_above_pivot_mm=(round(c.z - 72, 1), c.z > 73),
        marble_push_over_rocker_hold=(round(push / lean, 1), push > 1.8 * lean), hang_lift_mm=13, bolt_into_slot_in=.295)
    keys = [24 + z[i] if i else 6 for i in range(5)]; hz = [48] + [z[i] + 116 for i in range(1, 5)]
    pcs = [P('funnel', mv(fu, z=z[4]), 'print-petg', RED, fill=.4), P('spiral', mv(sp, z=z[3]), 'print-petg', YEL, fill=.35), P('zigzag', mv(zz, z=z[2]), 'print-petg', BLUE, fill=.6),
           P('flip-flop', mv(ff, z=z[1]), 'print-petg', GREEN, fill=.6), P('rocker', mv(rk(-27.5), z=z[1]), 'print-petg', YEL, fill=.6, print_mm=[52, 41, 22],
             moves=dict(axis=[0, 1, 0], about=[0, 0, round((z[1] + 72) / MM, 3)], **{'from': 0, 'to': 55})),
           P('window', mv(win, z=z[1]), 'acrylic-0.125', CLEAR), P('tray', tr, 'print-petg', RED, fill=.4),
           P('slot-key', mv(slotkey(0), z=keys[0]), 'print-petg', DARK, fill=1, at=[[0, 0, (k - keys[0]) / MM] for k in keys]),
           P('collar', collar(hz[0]), 'print-petg', DARK, fill=1, at=[[0, 0, (k - hz[0]) / MM] for k in hz])]
    # ghosts: bolt heads must clear every module and stay out of the marble's way
    gh = [hang_ghost(k) for k in hz]
    ex['bolt_heads_clear_in3'] = (lambda v: (round(v, 5), v < 1e-4))(sum(ov(g, q.wp) for g in gh for q in pcs if q.name != 'collar'))
    balls = [(ball((*q[:2], q[2] + z[i]), 8), '#7fd0ff' if j % 2 else '#ff9de0', 1) for n, w, path, i in mods for j, q in enumerate(path(8.)[::3])]
    p.size('one', pcs, [t.post(0, -1.5, 25, 0)], [hw('bolt-1/4-20x1/2-button+nut', 5), hw('washer-1/4-1/16-thick', 5), hw('screw-m3x8', 5, 'M3 x 8 mm pan head screw, cuts its own thread in the print'),
        hw('washer-m3', 1, 'M3 washer, holds the rocker on its pin'), hw('marble-16mm', 12, '16 mm (5/8 in) glass marbles')], ex, view=balls, cam=[(-30, 16, 1), (40, 25, 1)])
    p.write()
    if RENDER:
        for n, w, path, i in mods:
            extra = [(win, CLEAR, .25), (rk(-28), YEL, 1)] if n == 'flip-flop' else []
            render([(w, '#e9a23b', 1)] + extra + [(ball(q, 8), '#7fd0ff', 1) for q in path(8.)], 'mr-' + n, [(-25, 22, 1.4), (30, 45, 1.4)])


# ============================================================ 2. dice tower
def rotx(w, a, y, z): return w.rotate((0, y, z), (1, y, z), a)

def dice_tower():
    p = Part('dice-tower', name='Drawbridge dice tower', fit='one-post', tag='Lower the bridge. Release the d20.',
        line='A small castle for one post. Dice tumble down inside and roll out over a drawbridge that folds up when the game is over.',
        material='Printed PETG', process='3D printed in 2 pieces, one steel pin',
        warning='Dice and the two small magnets are choking hazards for young children, and swallowed magnets are dangerous. Glue the magnets in.',
        notes='Two bolts in the front slot: one above the battlements, one through the little cave in the rock. Fold the bridge up to reach the lower one with a long hex key. '
              'Made for dice up to 28 mm across the corners: an ordinary 16 mm die is 27.7. Two sloping floors and a ramp turn the dice over three times. The bridge pivots on a 1/8 in steel pin and stops level on two heels. Two 6 x 3 mm magnets hold it shut. '
              'Fix the pin with a drop of glue at one end. Do not lean on the open bridge. Print both pieces standing as drawn, no supports. Grams are for 40 percent of solid, which is about two walls and light fill. A felt sheet, 4.7 x 4.9 in, makes the landing quieter.')
    X = 39.; F = -68.4; RF = -90.
    q = bx(-X, X, RF, 0, 0, 31)
    q = q.union(bx(-X, X, F, 0, 0, 226)).cut(bx(-X + 2.4, X - 2.4, F + 2.4, -4, 31, 300))
    q = q.union(yz([(-4, 20), (-4, 77.4), (F + 2.4, 34), (RF, 31), (RF, 20)], -X + 1, X - 1))
    q = q.cut(xz([(-32, 34), (-32, 62), (0, 94), (32, 62), (32, 34)], F - 1, F + 2.4))
    for (y0, y1), z in (((-3.5, -37), 190), ((F + 2, -33), 138)):
        d = abs(y1 - y0); q = q.union(yz([(y0, z), (y1, z - d), (y1, z - d - 3.4), (y0, z - 3.4)], -X + 1, X - 1))
    # battlements on a corbelled band
    band = xz([(-X, 206), (-X - 4, 210), (-X - 4, 230), (X + 4, 230), (X + 4, 210), (X, 206)], F, 0)
    band = band.intersect(yz([(0, 200), (0, 232), (F - 4, 232), (F - 4, 210), (F, 206), (F, 200)], -60, 60)).union(
        yz([(F, 206), (F - 4, 210), (F - 4, 230), (F, 230)], -X - 4, X + 4).intersect(xz([(-X, 206), (-X - 4, 210), (-X - 4, 230), (X + 4, 230), (X + 4, 210), (X, 206)], F - 5, 0)))
    q = q.union(band.cut(bx(-X + 2.4, X - 2.4, F + 2.4, -4, 100, 300)))
    for x in (-26, 0, 26): q = q.cut(bx(x - 6.5, x + 6.5, F - 10, F + 2.5, 221, 240))
    for y in (-20, -46): q = q.cut(bx(-60, 60, y - 6.5, y + 6.5, 221, 240))
    q = q.union(bx(-22, 22, -4, 0, 200, 248).edges('|Y and >Z').chamfer(12))
    slit = lambda z, h: [(-3.5, z), (-3.5, z + h), (0, z + h + 4), (3.5, z + h), (3.5, z)]
    for x, z in ((-20, 174), (20, 174), (0, 180)): q = q.cut(mv(xz(slit(z, 20), F - 1, F + 2.5), x))
    for y, z in ((-22, 146), (-48, 176), (-22, 92), (-48, 104)):
        q = q.cut(yz([(y + a, b) for a, b in slit(z, 20)], X - 2.4, 60)).cut(yz([(y + a, b) for a, b in slit(z, 20)], -60, -X + 2.4))
    # cave to the lower bolt, bolt holes, hinge
    q = q.cut(xz([(-11, 3), (-11, 12), (-4, 20), (4, 20), (11, 12), (11, 3)], RF - 1, -4))
    for z in (12, 239): q = q.cut(cyl('y', 3.55, -5, 1, 0, z))
    yp, zp = RF + 2.5, 25.
    q = q.cut(cyl('x', 1.65, -60, 60, yp, zp))
    stop = xz([(X, 27), (X + 6, 33), (X + 6, 44), (X, 50)], yp + 11.5, yp + 28)
    stop = stop.union(stop.mirror('YZ')); q = q.union(stop)
    ym = RF - 124.3; zm = zp + (yp - ym)                      # tray magnet, and where it lands when shut
    q = q.union(cyl('y', 6, F - 1.5, F, 0, zm)).cut(cyl('y', 3.05, F - 2, F + 1.6, 0, zm))
    # cut lines that read as stone
    for z in (58, 82, 106, 130, 154, 178, 200): q = q.cut(bx(-X - 1, -X + .6, F - 1, 1, z - .5, z + .5)).cut(bx(X - .6, X + 1, F - 1, 1, z - .5, z + .5))
    q = q.clean()
    W, y0, y1 = 64., RF - .3, RF - 130.3
    tr = bx(-W, W, y1, y0, 19, 42).edges('|Z').fillet(5).cut(bx(-W + 2.4, W - 2.4, y1 + 2.4, y0 - 2.4, 22, 60)).cut(bx(-46, 46, y0 - 2.4, y0 + 1, 22, 60))
    for x in (-40, -13.5, 13.5, 40): tr = tr.cut(bx(x - 6, x + 6, y1 - 1, y1 + 3, 37, 50))
    for y in (-115, -140, -165, -190): tr = tr.cut(bx(-70, 70, y - 6, y + 6, 37, 50))
    tr = tr.union(bx(-7, 7, y1, y1 + 12, 19, 42)).cut(cyl('z', 3.05, 38.8, 50, 0, ym))
    for s in (1, -1):
        ear = yz([(y0 - 8, 19), (y0 - 8, 32), (yp, 32), (yp + 26, 32), (yp + 26, 19)], s * (X + .4), s * (X + 6.4))
        tr = tr.union(ear.cut(xz([(s * X, 26.7), (s * (X + 6), 32.7), (s * (X + 9), 60), (s * X, 60)], yp + 8.7, yp + 40)))
    tr = tr.cut(cyl('x', 1.75, -60, 60, yp, zp)).clean()
    pin = cyl('x', 1.5875, -46, 46, yp, zp)
    hit = [round(t.overlap(rotx(tr, a, yp, zp), q), 5) for a in (0, -10, -30, -50, -70, -90)]
    die = 28 / 2
    path = [(0, -20, 215), (0, -22, 196), (0, -51.5, 152), (0, -45.5, 139.5), (0, -18.5, 103), (0, -20, 86), (0, -55, 60), (0, -78, 47)]
    room = [round(dist(q, c, die), 2) for c in path]
    bolts = [comp(cyl('y', 3.17, -5.6, 7.1, 0, z)) for z in (12, 239)]
    A = p.size('one', [P('tower', q, 'print-petg', '#9aa3ad', fill=.4), P('drawbridge', tr, 'print-petg', '#9c6238', fill=.5, moves=dict(axis=[1, 0, 0], about=[0, round(yp / MM, 3), round(zp / MM, 3)], **{'from': 0, 'to': -90})),
                      P('pin', pin, 'bought', ALU)], [t.post(0, -1, 10.6, 0)],
        [hw('bolt-1/4-20x1/2+nut', 2), hw('washer-1/4-1/16-thick', 2), hw('rod-1/8x3-5/8', 1, '1/8 in steel rod, cut to 92 mm (3-5/8 in)'), hw('magnet-6x3', 2, '6 x 3 mm round neodymium magnets'), hw('dice-set', 1, 'Seven-piece polyhedral dice set')],
        dict(bridge_overlap_at_6_angles_in3=(hit, max(hit) < 1e-4), largest_die_mm=28, room_round_a_28_mm_ball_mm=(room, min(room) > 0), ramp_deg=[45, 45, 35], magnet_gap_mm=.4, bolt_into_slot_in=.28), pins=bolts)
    p.write()
    if RENDER:
        dice = [(bx(-8, 8, -8, 8, -8, 8).edges().fillet(1.5).rotate((0, 0, 0), (0, 0, 1), 30).translate((20, -160, 30.1)), RED, 1), (cq.Workplane('XY').sphere(11).translate((-22, -135, 33.1)), BLUE, 1)]
        render([(q, '#9aa3ad', 1), (tr, '#9c6238', 1), (t.post(0, -1, 10.6, 0), '#aab0b5', 1)] + dice, 'dice-open', [(-32, 25, 1.2), (35, 40, 1.2)])
        render([(q, '#9aa3ad', 1), (rotx(tr, -90, yp, zp), '#9c6238', 1), (t.post(0, -1, 10.6, 0), '#aab0b5', 1)], 'dice-shut', [(-32, 25, 1.2)])
        render([(q.cut(bx(0, 100, -300, 5, -10, 300)), '#9aa3ad', 1)] + [(ball(c, 14), RED, 1) for c in path], 'dice-cut', [(60, 5, 1.2)])


# ============================================================ 3. mini hoop
def mini_hoop():
    p = Part('mini-hoop', name='Breakaway mini hoop', fit='one-post', tag='Dunk it. It bends, then it springs back.',
        line='A 7 in hoop and wooden backboard for a soft ball. The rim tips down on a spring when you dunk, then snaps back level.',
        material='Plywood, 1/2 in, and printed PETG', process='laser or router cut board, 2 printed pieces',
        warning='Foam balls only. Nobody should hang on the rim. The spring side of the rim is a pinch point: keep fingers out while it moves.',
        notes='Two bolts go through the printed mount and the board into the front slot. Fits foam balls of 4 to 5 in. The rim turns on an M5 bolt and a spring on a 1/4-20 bolt pulls it home, like the breakaway rims in real arenas. Tighten the spring bolt to make it stiffer. '
              'Travel is 22 degrees, which drops the front of the rim about 3 in. Tie a net through the twelve holes. Print the rim upside down, flat on its top, and the mount on its back. Grams are for 55 percent of solid: use four walls, since the arms take the bending. Choose a post with nothing fragile near it.')
    T1, T2 = -12.7, -25.4; zp, yp, zs = -54., -32.2, -22.
    brd = xz([(-120, -112), (-178, -40), (-178, 60), (178, 60), (178, -40), (120, -112)], T1, 0).union(
        cyl('y', 195, T1, 0, 0, -10).intersect(bx(-178, 178, -20, 5, 20, 300))).edges('|Y').edges('<Z').fillet(20)
    for s in (1, -1):                                     # stencil corners round the target square, wide open slots
        for z, k in ((58, 1), (140, -1)):
            L = bx(s * 60, s * 53, -20, 5, z, z + k * 26).union(bx(s * 60, s * 34, -20, 5, z, z + k * 7)); brd = brd.cut(L)
    for a in (-62, -46, -30, 30, 46, 62):                 # rays round the top edge
        brd = brd.cut(bx(-3, 3, -20, 5, 142, 168).rotate((0, 0, -10), (0, 1, -10), a))
    for z in (-86, 24): brd = brd.cut(cyl('y', 3.55, -20, 5, 0, z))
    base = bx(-26, 26, T2, T1, -102, 40).edges('|Y').fillet(8)
    for s in (1, -1):
        base = base.union(yz([(T2 + 1, zp - 16), (T2 + 1, zp + 7), (yp - 1, zp + 7), (yp - 7, zp + 2), (yp - 7, zp - 4), (yp - 3, zp - 8)], s * 16.3, s * 26))
    for z in (-86, 24): base = base.cut(cyl('y', 3.55, -40, 5, 0, z)).cut(cyl('y', 9, T2 - 1, T2 + 3.3, 0, z))
    base = base.cut(cyl('x', 2.6, -40, 40, yp, zp)).cut(cyl('y', 3.4, -40, 5, 0, zs))
    base = base.cut(cq.Workplane('XZ', origin=(0, T1 + .01, zs)).polygon(6, 11.35 / math.cos(math.pi / 6)).extrude(5.8))
    cy, R = -157., 90.
    ring = cq.Workplane('XZ').polyline([(R, -8), (R, -1.5), (R + 1.5, 0), (R + 11, 0), (R + 12.5, -1.5), (R + 12.5, -7), (R + 9, -11), (R + 3, -11)]).close().revolve(360, (0, 0, 0), (0, 1, 0)).translate((0, cy, 0))
    rim = bx(-24, 24, T2 - 8.3, T2 - .3, zp + 8, 0).union(bx(-15.9, 15.9, T2 - 8.3, T2 - .3, zp, 0)).union(cyl('x', 6, -15.9, 15.9, yp, zp)).cut(bx(-30, 30, T2 - .3, T2 + 20, -99, 5))
    arm = yz([(T2 - 4, zp + 10), (T2 - 8.3, zp + 10), (-66, -7), (-68, 0), (T2 - 4, 0)], 14, 24)
    rim = rim.union(arm).union(arm.mirror('YZ')).union(ring)
    rim = rim.cut(cyl('z', R, -60, 5, 0, cy)).cut(cyl('x', 2.6, -40, 40, yp, zp)).cut(bx(-3.5, 3.5, -40, -20, zs - 6.5, zs + 6.5).edges('|Y').fillet(3.4))
    for i in range(12):
        a = math.radians(15 + 30 * i); rim = rim.cut(cyl('z', 2, -20, 5, (R + 6.2) * math.cos(a), cy + (R + 6.2) * math.sin(a)))
    rim = rim.clean()
    bolt = cyl('y', 3.17, -57.3, -12.85, 0, zs); head = comp(cyl('y', 8, -58.9, -57.3, 0, zs), cyl('y', 5.6, -62.3, -58.9, 0, zs))
    tip = lambda a: rotx(rim, a, yp, zp)
    hit = [round(t.overlap(tip(a), comp(base, brd, bolt, head)), 5) for a in (0, 5, 10, 16, 22)]
    left = [round(57.3 - (-t.bounds(tip(a).intersect(cyl('y', 6, -56, 0, 0, zs)))[2] * MM), 1) for a in (0, 11, 22)]
    pin = cyl('x', 2.5, -27, 28, yp, zp)
    p.size('one', [P('backboard', brd, 'plywood-0.5', WOOD), P('mount', base, 'print-petg', DARK, fill=.55), P('rim', rim, 'print-petg', '#f0702a', fill=.55, moves=dict(axis=[1, 0, 0], about=[0, round(yp / MM, 3), round(zp / MM, 3)], **{'from': 0, 'to': 22}))],
        [t.post(0, -7, 9, 0)], [hw('bolt-1/4-20x1-1/4-button+nut', 2), hw('washer-1/4-1/16-thick', 3), hw('bolt-1/4-20x1-3/4+hex-nut', 1, '1/4-20 x 1-3/4 in button head bolt with a plain hex nut'),
        hw('spring-1/2x1', 1, 'Compression spring, about 1/2 in outside, 1 in long, 30 to 40 lb/in, squashes to 0.3 in or less, slides over a 1/4 in bolt'), hw('bolt-m5x60+locknut', 1, 'M5 x 60 mm bolt with lock nut'),
        hw('net-mini-hoop', 1, 'Mini basketball hoop net, 12 loops'), hw('ball-foam-4in', 1, 'Foam mini basketball, 4 in')],
        dict(hoop_opening_in=round(2 * R / MM, 2), ball_in=[4, 5], rim_overlap_at_5_angles_in3=(hit, max(hit) < 1e-4), room_left_for_spring_mm=(left, left[-1] >= 7.7), rim_drop_in=round((157 + 102 - 32) * math.sin(math.radians(22)) / MM, 1), bolt_into_slot_in=.317,
             hinge_and_spring_bolts_clear_in3=(lambda v: (round(v, 5), v < 1e-4))(ov(pin, comp(base, rim)) + ov(bolt, comp(base, rim)))),
        pins=[cyl('y', 3.17, -23.7, 8, 0, z) for z in (-86, 24)], view=[(bolt, ALU, 1), (head, ALU, 1), (cyl('y', 6, -57.3, -33.7, 0, zs), '#777777', .5)])
    p.write()
    if RENDER:
        render([(brd, WOOD, 1), (base, DARK, 1), (tip(22), '#f0702a', 1), (bolt, ALU, 1), (head, ALU, 1), (cyl('y', 6, -57.3, -46, 0, zs), '#777777', 1)], 'hoop-down', [(-70, 5, 1.2), (-40, -35, 1.4)])


# ============================================================ helpers for parts across a bay (inches)
def B(*a): return bx(*[c * MM for c in a])
def Cy(ax, r, a0, a1, u, v): return cyl(ax, r * MM, a0 * MM, a1 * MM, u * MM, v * MM)
def Xz(pts, y0, y1): return xz([(a * MM, b * MM) for a, b in pts], y0 * MM, y1 * MM)
def Yz(pts, x0, x1): return yz([(a * MM, b * MM) for a, b in pts], x0 * MM, x1 * MM)
def Mv(w, x=0, y=0, z=0): return w.translate((x * MM, y * MM, z * MM))

def sheet(pts, th, x0, x1):
    """Folded sheet: outline pts in y, z, metal on the left of the path. Corners get inside radius = th."""
    n = len(pts); off = []
    for i, p in enumerate(pts):
        ds = []
        for a, b in ((i - 1, i), (i, i + 1)):
            if 0 <= a and b < n:
                u = (pts[b][0] - pts[a][0], pts[b][1] - pts[a][1]); l = math.hypot(*u); ds.append((-u[1] / l, u[0] / l))
        if len(ds) == 1: m = ds[0]; k = 1
        else:
            m = (ds[0][0] + ds[1][0], ds[0][1] + ds[1][1]); l = math.hypot(*m); m = (m[0] / l, m[1] / l); k = 1 / (m[0] * ds[0][0] + m[1] * ds[0][1])
        off.append((p[0] + m[0] * th * k, p[1] + m[1] * th * k))
    w = Yz(pts + off[::-1], x0, x1)
    def near(p, r):
        nonlocal w
        w = w.edges(cq.selectors.BoxSelector((x0 * MM - 1, p[0] * MM - .3, p[1] * MM - .3), (x1 * MM + 1, p[0] * MM + .3, p[1] * MM + .3), boundingbox=True)).fillet(r * MM)
    for i in range(1, n - 1):
        u, v = [(pts[j + 1][0] - pts[j][0], pts[j + 1][1] - pts[j][1]) for j in (i - 1, i)]
        left = u[0] * v[1] - u[1] * v[0] > 0              # turning toward the metal: offset corner is the inside one
        near(pts[i], 2 * th if left else th); near(off[i], th if left else 2 * th)
    return w

def wing(bay, z0, z1, yb, holes, screws):
    """Pair of angle brackets. Each bolts to a post's side slot and shows a flange, back face of the board at y = yb, with tapped #10-32 holes."""
    w = bay / 2 - .56; th = .125; out = []
    a = B(w - th, w, yb, .65, z0, z1).union(B(w - 1.25, w, yb, yb + th, z0, z1))
    a = a.edges('|Z').edges(cq.selectors.BoxSelector(((w - .01) * MM, (yb - .01) * MM, -1e4), ((w + .01) * MM, (yb + .01) * MM, 1e4))).fillet(.25 * MM)
    a = a.edges('|Z').edges(cq.selectors.BoxSelector(((w - th - .01) * MM, (yb + th - .01) * MM, -1e4), ((w - th + .01) * MM, (yb + th + .01) * MM, 1e4))).fillet(.125 * MM)
    for z in holes: a = a.cut(Cy('x', .14, w - 1, w + 1, .25, z))
    for z in screws: a = a.cut(Cy('y', .08, yb - 1, yb + .3, w - .6, z))
    kw = dict(blank_in=[round(z1 - z0, 2), round(.65 - yb + 1.25 - .23, 2)], bends=1, holes_tapped=len(screws))
    return w, a, a.mirror('YZ'), kw
def shanks(bay, holes): return [Cy('x', .125, *sorted((s * (bay / 2 - .8), s * (bay / 2 - .19))), .25, z) for s in (1, -1) for z in holes]
WING_NOTE = 'Bolt the two side brackets to the posts\' side slots first, with a 1/16 in washer between bracket and post. Then the board screws on from the front, so you never have to reach behind it. '
WING_HW = [hw('bolt-1/4-20x1/2+nut', 4), hw('washer-1/4-1/16-thick', 4)]


# ============================================================ 4. pachinko
def pachinko():
    p = Part('pachinko-panel', name='Pachinko panel', fit='bolt-on', tag='Pull, let go, pretend you aimed.',
        line='A peg board across the bay. A spring plunger fires marbles up the side lane, they rattle down past spinners into scoring columns, and a slide gate sends them back to the launcher.',
        material='Plywood, 1/2 and 3/4 in, clear acrylic front, dowel pegs, 5052 aluminum brackets, printed launcher', process='router or laser cut wood and acrylic, 2 bent brackets, 3D printed small parts',
        warning='Small balls: a choking hazard for young children. Keep fingers off the plunger while someone else is pulling it.',
        notes=WING_NOTE + 'Uses the same 16 mm (5/8 in) glass marbles as our marble run. The gap behind the clear front is 0.75 in, so a marble has 3 mm to spare. Drop a dozen in through the hole at the top and they live inside. '
              'Pips under each column give its score. Marbles stack up, four to a column, held by a row of pegs that pokes through from behind. Pull the handle under the board to the right by 0.6 in and the pegs hide beneath the blocks, so all the marbles roll down the 4 degree gutter to the plunger. '
              'The spinners are shaped like the end of a T-slot bar. Six long screws at the sides go through front, frame and board into the brackets. Glue the frame pieces, blocks and pegs to the board. Print the launcher body and spinners flat on their backs. Grams are for 60 percent of solid. The spring decides how lively it is: start with the one listed.')
    for bay in (32, 37):
        H_ = 24.; scr = (1.4, 12, 22.4); holes = (3, 21); yb = -.75
        w, br, bl, kw = wing(bay, .5, 23.5, yb, holes, scr); hp = w - .1; Xi = hp - .75
        YP, YF, YA = (-1.25, -.75), (-2., -1.25), (-2.125, -2.)
        R = Xi - 1.4; L = -Xi; n = round((R - L) / 3.07); pt = (R - L) / n; sl = math.tan(math.radians(4))
        zg = lambda x: 2.65 + (Xi - .9 - x) * sl
        zp = 5.55; xc = [L + pt * (i + .5) for i in range(n)]
        # frame
        side = B(Xi, hp, *YF, 0, 18.25)
        left = B(-hp, -Xi, *YF, 0, 18.25).union(Xz([(L - .1, 5.75), (L - .1, 9.1), (L, 9.1), (L + pt / 2 - .435, 8.2), (L + pt / 2 - .435, 5.75)], *YF))
        crown = B(-hp, hp, *YF, 18.25, H_).cut(B(-Xi, Xi, -3, 0, 10, 23.25).edges('|Y and >Z').fillet(5 * MM))
        div = B(R, R + .5, *YF, 3.65, 17.9).union(Cy('y', .25, *YF, R + .25, 17.9)).union(Xz([(R + .1, 5.75), (R + .1, 9.1), (R, 9.1), (R - pt / 2 + .435, 8.2), (R - pt / 2 + .435, 5.75)], *YF))
        gut = Xz([(L, 0), (L, zg(L)), (Xi - .9, zg(Xi - .9)), (Xi - .9, 0)], *YF)
        pips = {1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)], 4: [(-1, 1), (1, 1), (-1, -1), (1, -1)], 5: [(-1, 1), (1, 1), (0, 0), (-1, -1), (1, -1)]}
        score = {9: [1, 3, 2, 1, 5, 1, 2, 3, 1], 11: [1, 2, 4, 1, 3, 5, 3, 1, 4, 2, 1]}[n]
        for x, k in zip(xc, score):
            for a, b in pips[k]: gut = gut.cut(Cy('y', .1, -3, 0, x + .33 * a, 1.35 + .33 * b))
        hb = (pt - .87) / 2
        block = Xz([(-hb, 5.75), (-hb, 8.2), (0, 9.1), (hb, 8.2), (hb, 5.75)], *YF)
        blocks = [[round(L + pt * i, 4), 0, 0] for i in range(1, n)]
        # pegs and spinners
        sp = [(L + pt * (.5 * j + (.25 if k % 2 else 0)), 9.9 + 1.2 * k) for j, k in ((4, 3), (n, 5), (2 * n - 5, 3))]
        pegs = []
        for k in range(8):
            for j in range(0, 2 * n + 1):
                x = L + pt * (.5 * j + (.25 if k % 2 else 0)); z = 9.9 + 1.2 * k
                if min(x - L, R - x) < .8 or (k == 0 and j % 2 == 0): continue
                d = min(math.hypot(x - a, z - b) for a, b in sp)
                if 1e-6 < d < 1.95: continue
                pegs.append((x, z))
        dowel = Cy('y', .1245, -1.97, -.72, *pegs[0]); base = pegs[0]
        peg_at = [[round(x - base[0], 4), 0, round(z - base[1], 4)] for x, z in pegs]
        arm = bx(-2, 2, -6, 6, 0, 24).union(bx(-8, 8, -6, 6, 22, 26)); star = cyl('y', 7, -6, 6, 0, 0)
        for a in range(4): star = star.union(arm.rotate((0, 0, 0), (0, 1, 0), 90 * a))
        star = Mv(star.cut(cyl('y', 3.45, -9, 9, 0, 0)).clean(), sp[0][0], -1.625, sp[0][1])
        # board with holes
        allpeg = comp(*[Cy('y', .125, -3, 0, x, z) for x, z in pegs])
        board = B(-hp, hp, *YP, 0, H_).cut(allpeg)
        for x in xc: board = board.cut(B(x, x + .6, -3, 0, zp - .14, zp + .14).union(Cy('y', .14, -3, 0, x, zp)).union(Cy('y', .14, -3, 0, x + .6, zp)))
        glass = B(-hp, hp, *YA, 0, H_).cut(Cy('y', .475, -3, 0, 0, 22.2))
        for q in [(0, 23.62), (-w / 2, .45), (w / 2, .45)]: glass = glass.cut(Cy('y', .08, -3, 0, *q))
        long = comp(*[Cy('y', .1, -3, 0, s * (w - .6), z) for s in (1, -1) for z in scr])
        board, glass, side, left, crown = [q.cut(long) for q in (board, glass, side, left, crown)]
        # gate
        gate = B(xc[0] - .5, xc[-1] + .5, -.72, -.22, zp - .45, zp + .45).union(B(-1.1, 1.1, -.72, -.22, -1.3, zp)).edges('|Y').fillet(.2 * MM).cut(Cy('y', .5, -2, 1, 0, -.6))
        for x in (xc[1] + pt / 2, xc[-2] - pt / 2): gate = gate.cut(B(x - .69, x + .09, -2, 1, zp - .09, zp + .09))
        for x in xc: gate = gate.cut(Cy('y', .125, -2, 1, x, zp))
        gp = Cy('y', .1245, -1.95, -.2, xc[0], zp); gp_at = [[round(x - xc[0], 4), 0, 0] for x in xc]
        # launcher, millimetres
        xl = (Xi - .45) * MM; yl = -1.625 * MM
        def chan(r, z0, z1): return cyl('z', r, z0, z1, xl, yl).union(bx(xl - r, xl + r, -60, yl, z0, z1))
        body = bx(xl - 11.3, xl + 11.3, YF[0] * MM, YF[1] * MM, 0, 66).cut(chan(5.4, -1, 7)).cut(chan(7.7, 6, 56)).cut(chan(5.4, 55, 70))
        rod = cyl('z', 5, -14, 67, xl, yl).union(cyl('z', 7.2, 52, 55.6, xl, yl)).union(cq.Workplane(obj=cq.Solid.makeCone(5, 7.2, 2.2, cq.Vector(xl, yl, 49.8))))
        rod = rod.union(cq.Workplane('XY').polygon(6, 27).extrude(20).edges('|Z').fillet(2).translate((xl, yl, -34)))
        # checks
        G = comp(gate, *[Mv(gp, x - xc[0]) for x in xc]); solid = comp(board, div, left, side, gut, *[Mv(block, *a) for a in blocks])
        ghit = [round(ov(Mv(G, d), solid), 5) for d in (0, .3, .6)]
        def fits(c, st, big=MR_BIG): return dist(st, [a * MM for a in c], big)
        room_shut = min((xc[0] + pt / 2 - .435 - xc[0]) , 9) * MM
        gap_side = .435 * MM - .125 * MM; open_w = (.6 - .125 + .435) * MM
        lane = [fits((Xi - .45, -1.625, z), comp(div, side, body, board, glass, crown, gut)) for z in (2.65 + .36, 6, 12, 17.5)]
        arc = [fits((Xi - 5 + 4.6 * math.cos(a), -1.625, 18.25 + 4.6 * math.sin(a)), comp(div, crown, board, glass)) for a in (0, .4, .8, 1.2, 1.57)]
        ctr = [fits((x, -1.625, zg(x) + .355), comp(gut, div, body)) for x in (L + .5, 0, R - 1, R + .25)]
        near = min(math.hypot(a[0] - b[0], a[1] - b[1]) for i, a in enumerate(pegs) for b in pegs[:i]) - .25
        tosp = min([math.hypot(a[0] - b[0], a[1] - b[1]) for a in pegs for b in sp if math.hypot(a[0] - b[0], a[1] - b[1]) > .01]) - .125 - 27.3 / MM
        towall = min(min(x - L, R - x) for x, z in pegs) - .125
        topeak = min(math.hypot(x - L - pt * i, z - 9.1) for x, z in pegs for i in range(n + 1)) - .125
        ex = dict(marble_mm=16, depth_behind_front_mm=19.05, pegs=len(pegs), columns=n, score=score,
            gaps_mm=(lambda g: (g, min(g.values()) > 18))({k: round(v * MM, 1) for k, v in dict(peg_to_peg=near, peg_to_spinner=tosp, peg_to_wall=towall, peg_to_block=topeak, column=.87).items()}),
            gate_shut_gap_beside_peg_mm=(round(gap_side, 1), gap_side < 14), gate_open_gap_mm=(round(open_w, 1), open_w > 18), gate_overlap_at_3_positions_in3=(ghit, max(ghit) < 1e-4),
            room_round_a_17_mm_ball_mm=(lambda m: (round(m, 2), m > 0))(min(lane + arc + ctr)), gutter_slope_deg=4,
            plunger_overlap_at_3_positions_in3=(lambda h: (h, max(h) < 1e-4))([round(ov(mv(rod, z=-d), comp(body, glass, board)), 5) for d in (0, 12, 25)]),
            spring_energy_mj=153, energy_to_reach_top_mj=round(5.4e-3 * 9.81 * (23 - 2.6) * .0254 * 1000, 0), bolt_into_slot_in=.31)
        kp = dict(fill=.6)
        A = p.size(str(bay), [P('board', board, 'plywood-0.5', '#2b3f73'), P('front', glass, 'acrylic-0.125', CLEAR), P('crown', crown, 'plywood-0.75', RED), P('side-left', left, 'plywood-0.75', RED), P('side-right', side, 'plywood-0.75', RED),
            P('lane-wall', div, 'plywood-0.75', YEL), P('gutter', gut, 'plywood-0.75', RED), P('block', block, 'plywood-0.75', YEL, at=blocks), P('peg', dowel, 'bought', LIGHT, at=peg_at), P('gate', gate, 'plywood-0.5', YEL, moves=dict(slide=[.6, 0, 0])),
            P('gate-peg', gp, 'bought', GREEN, at=gp_at, moves=dict(slide=[.6, 0, 0])), P('spinner', star, 'print-petg', '#5fc3e4', at=[[round(a - sp[0][0], 4), 0, round(b - sp[0][1], 4)] for a, b in sp], print_mm=[52, 52, 12], moves=dict(axis=[0, 1, 0], about=[round(sp[0][0], 3), -1.625, round(sp[0][1], 3)], **{'from': 0, 'to': 360}), **kp),
            P('launcher', body, 'print-petg', DARK, **kp), P('plunger', rod, 'print-petg', RED, moves=dict(slide=[0, 0, -1]), **kp), P('bracket-right', br, 'al5052-0.125', ALU, **kw), P('bracket-left', bl, 'al5052-0.125', ALU, **kw)],
            [t.post(s * bay / 2, -3, 26, -.25) for s in (1, -1)], WING_HW + [hw('screw-10-32x1-1/2', 6), hw('screw-wood-6x3/4', 3), hw('screw-wood-8x3/4-pan+washer', 2), hw('dowel-1/4x1-1/4', len(pegs), '1/4 x 1-1/4 in hardwood dowel pins'),
                hw('dowel-1/4x1-3/4', n, '1/4 in hardwood dowel rod, cut to 1-3/4 in'), hw('spring-14mm-x-50mm', 1, 'Compression spring, 14 to 15 mm outside, over 10.5 mm inside, 50 mm long, about 0.35 N/mm (2 lb/in)'), hw('marble-16mm', 12, '16 mm (5/8 in) glass marbles')],
            ex, bolted=(bay, holes, ['bracket-right', 'bracket-left']), shared=(),
            view=[(ball((x * MM, yl, (zp + .125 + .34 + k * .63) * MM), 8), '#ffffff', 1) for x, m in zip(xc, (1, 3, 0, 2, 1, 2, 0, 1, 0, 1, 2)) for k in range(m)] + [(ball((xl, yl, 75), 8), '#ffffff', 1)],
            cam=[(-22, 12, 1.3), (155, 12, 1.3), (0, 0, 1.4)])
    p.write()


# ============================================================ 5. wall chess
def chess():
    p = Part('wall-chess', name='Hardware chess', fit='bolt-on', tag='The knight is a corner bracket. Of course it is.',
        line='A chess board that hangs on the wall. The dark squares are windows, and the pieces are cut from the parts drawer: a hex bolt pawn, a T-slot rook, a corner-bracket knight.',
        material='Plywood, 1/2 in, 5052 aluminum ledges and brackets, printed pieces', process='router or laser cut board, 10 bent aluminum pieces, 3D printed pieces',
        warning='The smallest pieces are a choking hazard for young children.',
        notes=WING_NOTE + 'Squares are 2.95 in. Each rank is a ledge that leans back 5 degrees, with a low front lip notched at every square. The ledges run past the board on both sides, and that is where captured pieces wait. '
              'Leave a game up for a week and make one move a day. The dark squares are open, so a light strip behind the board makes them glow. The feet are cut to the same 5 degrees, so every piece stands plumb. Pieces are flat figures on a foot, so they read from across the room: print them lying on their backs, no supports. '
              'You need two sets of 16, in two colors: one light, one dark. Grams are for 40 percent of solid. Fix the ledges with #6 x 1/2 in pan-head wood screws, so they do not come through the back.')
    Pq = 2.95; th = .09; tilt = math.radians(5)
    def foot(): return bx(-17, 17, -22, 0, 0, 9).edges('|Z').fillet(3).edges('<Z and >Y').chamfer(2.4).cut(yz([(5, -5), (5, -5 * math.tan(tilt)), (-30, 30 * math.tan(tilt)), (-30, -5)], -30, 30))
    def slab(w): return foot().union(w.intersect(bx(-40, 40, -12, 0, 5, 80)))
    stem = lambda a, b, h: xz([(-a, 6), (-a, 9), (-b, 16), (-b, h), (b, h), (b, 16), (a, 9), (a, 6)], -12, 0)
    hexa = lambda r, z: cq.Workplane('XZ').polygon(6, 2 * r).extrude(12).translate((0, 0, z))
    slotprof = cq.Workplane(obj=t.post(0, 0, 1, -.5).val().rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 90)).intersect(bx(-20, 20, -12, 0, -20, 20))
    pw = stem(11, 5.2, 34).union(hexa(12.5, 32))
    for z in (19, 22.5): pw = pw.cut(bx(-8, -4.4, -13, 1, z, z + 1.4)).cut(bx(4.4, 8, -13, 1, z, z + 1.4))      # thread
    rk = stem(13, 8, 26).union(mv(slotprof, z=36.5))
    kn = xz([(-13, 6), (-12, 14), (-3, 24), (-3, 31), (-13, 27), (-16.5, 33), (-6, 47), (-2, 55), (2.5, 48.5), (10, 44), (14, 34), (14, 6)], -12, 0).cut(cyl('y', 2.2, -20, 5, -3.5, 40.5)).cut(cyl('y', 3.5, -20, 5, 6, 15)).cut(cyl('y', 3.5, -20, 5, 6, 32))
    bi = stem(13, 5.5, 30).union(xz([(-10, 25), (-12.5, 33), (-9, 43), (0, 54), (9, 43), (12.5, 33), (10, 25)], -12, 0)).union(cyl('y', 3.4, -12, 0, 0, 55))
    bi = bi.cut(bx(-1.7, 1.7, -13, 1, 0, 14).rotate((0, 0, 0), (0, 1, 0), 38).translate((1, 0, 37)))
    qu = stem(14, 7, 34).union(xz([(-9, 30), (-16, 52), (-7.2, 43), (0, 56), (7.2, 43), (16, 52), (9, 30)], -12, 0))
    for x, z in ((-15.2, 51.5), (0, 56), (15.2, 51.5)): qu = qu.union(cyl('y', 3.2, -12, 0, x, z))
    qu = qu.cut(cyl('y', 3.6, -13, 1, 0, 38))
    ki = stem(14, 7.5, 40).union(xz([(-9, 34), (-13, 42), (13, 42), (9, 34)], -12, 0)).union(bx(-2.6, 2.6, -12, 0, 40, 63)).union(bx(-9, 9, -12, 0, 50.5, 55.5)).union(bx(-6, 6, -12, 0, 60, 64))
    for s in (1, -1): ki = ki.union(bx(s * 7.5, s * 11.5, -12, 0, 47, 59))
    sets = dict(pawn=(pw, [1.] , range(8)), rook=(rk, None, (0, 7)), knight=(kn, None, (1, 6)), bishop=(bi, None, (2, 5)), queen=(qu, None, (3,)), king=(ki, None, (4,)))
    for bay in (32, 37):
        holes = (3, 21); scr = (1.2, 11.9, 22.9); yb = -.75
        w, br, bl, kw = wing(bay, .5, 23.5, yb, holes, scr); hp = w - .1
        z0 = .3; yl = -1.25                                      # ledge back
        board = B(-hp, hp, -1.25, -.75, 0, 24.).edges('|Y').fillet(.5 * MM)
        for f_ in range(8):
            for r_ in range(8):
                if (f_ + r_) % 2 == 0:
                    x = (f_ - 3.5) * Pq; z = z0 + r_ * Pq
                    board = board.cut(B(x - Pq / 2 + .25, x + Pq / 2 - .25, -2, 0, z + .75, z + Pq - .3).edges('|Y').fillet(.2 * MM))
        for s in (1, -1):
            for z in scr: board = board.cut(Cy('y', .1, -2, 0, s * (w - .6), z))
        d = 1.2; u = (-math.cos(tilt), math.sin(tilt)); q0 = (yl, z0 - th)
        q1 = (yl + d * u[0], z0 - th + d * u[1]); q2 = (q1[0] - .42 * math.sin(tilt) * 1, q1[1] + .42 * math.cos(tilt))
        led = sheet([q2, q1, q0, (yl, z0 + .62)], th, -hp, hp)
        xs = [i * Pq for i in range(-4, 5)]
        for x in xs: led = led.cut(B(x - .07, x + .07, -4, yl - .5, q2[1] - .16, q2[1] + 1))
        for x in xs[::2] + [-hp + 1.3, hp - 1.3]: led = led.cut(Cy('y', .075, -3, 0, x, z0 + .36))
        led_at = [[0, 0, round(k * Pq, 4)] for k in range(8)]
        yb_ = (yl - th - .02) * MM; ztop = (z0 - th + th / math.cos(tilt) + (th + .02) * math.tan(tilt)) * MM + .05
        pcs = []; com = {}
        order = dict(rook=(0, 7), knight=(1, 6), bishop=(2, 5), queen=(3,), king=(4,), pawn=range(8))
        for name, (sil, _, files) in sets.items():
            m = slab(sil).clean(); c = m.val().Center(); b = bb(m)
            com[name] = round(-c.y - 2.4, 1)
            q = mv(m, 0, yb_, ztop)
            for col, tag, rank in ((LIGHT, 'light', 0), (DARK, 'dark', 7)):
                rr = rank if name != 'pawn' else (1 if rank == 0 else 6)
                pcs.append((name, tag, q, col, [[round((f_ - 3.5) * Pq, 4), 0, round(rr * Pq, 4)] for f_ in files], [b[1] - b[0], b[5] - b[4], b[3] - b[2]]))
        flat = [round(.62 + d + .42 - .3, 2)]
        body = [P('board', board, 'plywood-0.5', WOOD), P('ledge', led, 'al5052-0.09', ALU, at=led_at, blank_in=[round(2 * hp, 2), round(.62 + th + d + .42 - 2 * .15, 2)], bends=2),
                P('bracket-right', br, 'al5052-0.125', ALU, **kw), P('bracket-left', bl, 'al5052-0.125', ALU, **kw)]
        tall = max(x[5][1] for x in pcs) / MM
        body += [P(f'{n_}-{tag}', q, 'print-petg', col, at=a, fill=.4, print_mm=pm, file=n_) for n_, tag, q, col, a, pm in pcs]
        p.size(str(bay), body, [t.post(s * bay / 2, -2, 26, -.25) for s in (1, -1)], WING_HW + [hw('screw-10-32x3/4', 6), hw('screw-wood-6x1/2-pan', 56)],
            dict(square_in=Pq, tallest_piece_in=(round(tall, 2), tall < Pq - .3), balance_margin_mm=(com, min(com.values()) > 1), pieces_in_a_set=16, captured_spaces=(lambda k: (k, k >= 30))(2 * 8 * int((hp - 4 * Pq + .02) / 1.4)), bolt_into_slot_in=.31),
            bolted=(bay, holes, ['bracket-right', 'bracket-left']), cam=[(-25, 14, 1.3), (30, -12, 1.3), (-8, 4, 1.4)])
    p.write()
    if RENDER: render([(mv(q, 45 * i), c, 1) for i, (n_, tag, q, c, a, pm) in enumerate(pcs[::2])], 'chessmen', [(-20, 12, 1.2)])


# ============================================================ 6. arcade deck
def arcade():
    p = Part('arcade-deck', name='Two-player arcade deck', fit='bolt-on', tag='It really takes quarters.',
        line='A sloped control panel for two players, to bolt under a TV or monitor. Holes for standard sticks and buttons, and a coin slot that works.',
        material='5052 aluminum, 1/8 in, plywood cheeks, 3/4 in, printed coin box', process='laser cut, 4 bends, spray painted at home; router cut cheeks; 3D printed coin chute and box',
        warning='Not a handrail or a shelf. Keep hands light, and do not lean on it.',
        notes='Two bolts an end hold the plywood cheeks to the posts\' side slots, with a 1/16 in washer between cheek and post. The deck slopes 8 degrees toward the players. Each player gets eight 30 mm holes and one stick. The middle has four 24 mm holes: two start, one select, one pause. '
              'Stick holes: 24 mm for the shaft and four slots for M4 bolts at 84 x 40 mm, the pattern of common Japanese lever plates such as the Sanwa JLF. The slots allow 2 mm either way, but check your own plate first. Snap-in buttons want a panel of 2 to 4 mm: this one is 3.2 mm. '
              'A US quarter drops down the chute, pushes the wire of a standard 27.8 mm coin microswitch and lands in the box. Wire that switch to the coin input of a USB encoder and the game counts credits. The box slides out to the side for a refund. Everything runs from the USB cable. '
              'Wires hide behind the 2.2 in front lip and leave at the back. Set the deck about 40 in off the floor to play standing, 26 in to play sitting. Grams are for 50 percent of solid.')
    tl = 8.; Yb = -.6; D = 9.1; th = .125
    tip = lambda w: rotx(w, tl, Yb * MM, 0)                    # flat deck frame to the sloped one, hinged on its back edge
    for bay in (32, 37):
        w = bay / 2 - .56; ci = w - .75; half = ci - .02; yf = Yb - D
        xp = (half + 1.55) / 2
        deck = sheet([(yf, -2.2), (yf, 0), (Yb, 0), (Yb, -1.)][::-1], th, -half, half)
        for s_ in (1, -1):                                     # end flanges, short of the corners
            f_ = B(s_ * half, s_ * (half - th), yf + .45, Yb - .45, -.75, 0).union(B(s_ * half, s_ * (half - .3), yf + .45, Yb - .45, -th, 0))
            f_ = f_.edges('|Y').edges(cq.selectors.BoxSelector((s_ * half * MM - .5, -1e4, -.5), (s_ * half * MM + .5, 1e4, .5))).fillet(.25 * MM)
            i_ = s_ * (half - th) * MM
            f_ = f_.edges('|Y').edges(cq.selectors.BoxSelector((i_ - .5, -1e4, -th * MM - .5), (i_ + .5, 1e4, -th * MM + .5))).fillet(.125 * MM)
            for a, b in ((yf - 1, yf + .45), (Yb - .45, Yb + 1)):       # relief: the end strip only exists where it is folded
                deck = deck.cut(B(s_ * (half - .3), s_ * (half + 1), a, b, -5, 1).intersect(B(-50, 50, yf + .3, Yb - .3, -.3, 1)))
            deck = deck.cut(B(s_ * (half - .3), s_ * (half + 1), yf + .45, Yb - .45, -.3, 1)).union(f_)
            for y in (yf + 1.3, yf + 4.4, Yb - 1.3): deck = deck.cut(Cy('x', .1, *sorted((s_ * (half - 1), s_ * (half + 1))), y, -.45))
        ym = (yf + Yb) / 2 * MM - 4                             # middle of the hands, mm
        holes30 = [(16 + x, ym + y - r_ * 38) for x, y in ((-20, 9), (15, 22), (51, 22), (87, 15)) for r_ in (0, 1)]
        ghosts = []; H = []
        for s_ in (-1, 1):
            c0 = s_ * xp * MM - 3
            for x, y in holes30: H.append((15, c0 + x, y))
            H.append((12, c0 - 86, ym - 4))
            for a in (20, -20):
                for b in (42, -42): deck = deck.cut(bx(c0 - 86 + a - 2.2, c0 - 86 + a + 2.2, ym - 4 + b - 4, ym - 4 + b + 4, -10, 5).edges('|Z').fillet(2.1))
            ghosts.append(('stick', c0 - 86, ym - 4, bx(c0 - 86 - 32, c0 - 86 + 32, ym - 4 - 50, ym - 4 + 50, -40, -3.3)))
        for x in (-51, -17, 17, 51): H.append((12, x, (Yb - 1.) * MM))
        for r_, x, y in H: deck = deck.cut(cyl('z', r_, -10, 5, x, y))
        ghosts += [('button', x, y, cyl('z', r_ - .3, -36, -3.3, x, y).union(cyl('z', r_ + 1.7, 0, 3, x, y))) for r_, x, y in H if r_ == 15 or abs(x) < 60]
        cy_ = (yf + 3.6) * MM                                  # coin slot
        deck = deck.cut(bx(-13, 13, cy_ - 1.3, cy_ + 1.3, -10, 5)).cut(comp(*[cyl('z', 1.7, -10, 5, x, cy_) for x in (-21, 21)]))
        deck = deck.clean()
        # chute and coin box, in the flat frame
        T0 = -th * MM
        ch = bx(-25, 25, cy_ - 7, cy_ + 7, T0 - 5, T0).union(bx(-16, 16, cy_ - 4, cy_ + 4, T0 - 40, T0)).cut(bx(-13, 13, cy_ - 1.4, cy_ + 1.4, -80, 5))
        ch = ch.union(xz([(-16, T0 - 13), (-25, T0 - 4), (25, T0 - 4), (16, T0 - 13)], cy_ - 4, cy_ + 4).cut(bx(-14, 14, -999, 999, -80, 5)))
        ch = ch.cut(bx(-13, 13, cy_ - 1.4, cy_ + 1.4, -80, 5)).union(bx(-16, 16, cy_ - 14, cy_ + 14, T0 - 43, T0 - 40).cut(bx(-13, 13, cy_ - 1.4, cy_ + 1.4, -80, 5)))
        for s_ in (1, -1): ch = ch.union(yz([(cy_ + s_ * 4, T0 - 30), (cy_ + s_ * 14, T0 - 40), (cy_ + s_ * 4, T0 - 40)], -16, 16)).cut(cyl('z', 1.25, -20, 0, s_ * 21, cy_))
        for x, z in ((-11.1, T0 - 17), (11.1, T0 - 27.3)): ch = ch.cut(cyl('y', 1.2, cy_ - 9, cy_ - 1.5, x, z))
        ch = ch.cut(bx(-9, 13.05, cy_ - 20, cy_, T0 - 25, T0 - 9).intersect(bx(-9, 6, cy_ - 20, cy_, T0 - 25, T0 - 14)))      # window for the switch wire
        ch = ch.clean()
        z0 = T0 - 43.3
        bxo = bx(-20, 20, cy_ - 19, cy_ + 19, z0 - 36, z0).edges('|Z').fillet(4).cut(bx(-17.6, 17.6, cy_ - 16.6, cy_ + 16.6, z0 - 33.6, z0 + 1))
        rail = bx(-20, 20, cy_ - 19, cy_ - 14.4, z0 - .1, z0 + 3.4).union(yz([(cy_ - 19, z0 + 3.4), (cy_ - 19, z0 + 9.4), (cy_ - 11, z0 + 9.4), (cy_ - 11, z0 + 8.1), (cy_ - 14.4, z0 + 3.4)], -20, 20))
        rail = rail.cut(bx(-30, 30, cy_ - 11.01, cy_, z0, z0 + 20))
        bxo = bxo.union(rail).union(rail.mirror('XZ', (0, cy_, 0))).cut(cyl('y', 6, cy_ - 30, cy_ - 16, 0, z0 - 17)).clean()
        # cheeks
        def dk(y, z):                                          # deck frame to wall frame
            a = math.radians(tl); return (Yb + (y - Yb) * math.cos(a) - z * math.sin(a), (y - Yb) * math.sin(a) + z * math.cos(a))
        nose = dk(yf - .55, .55); low = dk(yf - .3, -2.75)
        c2 = cq.Workplane('YZ').moveTo(.65 * MM, 2.6 * MM).lineTo(-.4 * MM, 2.6 * MM).threePointArc((-2.6 * MM, .75 * MM), (-5.2 * MM, (dk(-5.2, .55)[1] + .02) * MM)) \
            .lineTo(nose[0] * MM, nose[1] * MM).lineTo(low[0] * MM, low[1] * MM).threePointArc((-4.6 * MM, -3.55 * MM), (-1.6 * MM, -5. * MM)).lineTo(.65 * MM, -5. * MM).close().extrude(.75 * MM)
        c2 = c2.edges('|X').edges(cq.selectors.BoxSelector((-1e3, -1e4, -1e4), (1e3, -8 * MM, 1e4))).fillet(.5 * MM)
        ck = Mv(c2, ci)
        bh = (-4.2, 1.8)
        for z in bh: ck = ck.cut(Cy('x', .14, 0, 50, .25, z))
        ck = ck.cut(comp(*[tip(Cy('x', .055, 0, ci + .55, y, -.45)) for y in (yf + 1.3, yf + 4.4, Yb - 1.3)]))
        cl = ck.mirror('YZ')
        G = [(k, tip(g)) for k, x, y, g in ghosts]; dk_, ch_, bo_ = tip(deck), tip(ch), tip(bxo)
        hit = sum(ov(g, q) for k, g in G for q in (dk_, ch_, bo_, ck, cl)); gg = max([ov(G[i][1], G[j][1]) for i in range(len(G)) for j in range(i)])
        near = min(math.hypot(a[1] - b[1], a[2] - b[2]) - a[0] - b[0] for i, a in enumerate(H) for b in H[:i])
        slide = [round(ov(mv(bo_, x), comp(ch_, dk_)), 5) for x in (0, 10, 25, 45)]
        coin = cq.Workplane('XZ').circle(12.13).extrude(1.75).translate((0, cy_ + .875, 0))
        cg = [round(ov(mv(coin, z=z), comp(deck, ch, bxo)), 5) for z in (8, -4, -20, -45, -58)]
        parts = [P('deck', dk_, 'al5052-0.125', DARK, blank_in=[round(2 * half + 2 * .75 - 2 * .23, 2), round(D + 2.2 + 1 - 2 * .23, 2)], bends=4), P('cheek-right', ck, 'plywood-0.75', RED), P('cheek-left', cl, 'plywood-0.75', RED),
                 P('coin-chute', ch_, 'print-petg', YEL, fill=.5, print_mm=[50, 43, 28]), P('coin-box', bo_, 'print-petg', YEL, fill=.5, print_mm=[40, 45.4, 38], moves=dict(slide=[1.8, 0, 0]))]
        def spot(x, y, x0, y0): a = math.radians(tl); return [round((x - x0) / MM, 4), round((y - y0) * math.cos(a) / MM, 4), round((y - y0) * math.sin(a) / MM, 4)]
        def button(r_, x, y):
            return tip(cyl('z', r_ - .3, -33, 0, x, y).union(cyl('z', r_ + 1.7, 0, 2.6, x, y)).union(cyl('z', r_ - 3, 2.6, 5.4, x, y).faces('>Z').edges().fillet(1)))
        b30 = [h for h in H if h[0] == 15]; b24 = [h for h in H if h[0] == 12 and abs(h[1]) < 60]; st = [h for h in H if h[0] == 12 and abs(h[1]) > 60]
        sx, sy = st[0][1:]
        stick = tip(bx(sx - 26, sx + 26, sy - 47, sy + 47, -4.9, -3.3).union(bx(sx - 29, sx + 29, sy - 33, sy + 33, -38, -4.8)).union(cyl('z', 4.8, -6, 48, sx, sy)).union(cyl('z', 10.5, .3, 2, sx, sy)).union(ball((sx, sy, 58), 17.5)))
        parts += [P('button-30-' + n_, button(*b30[0]), 'bought', c_, at=[spot(*h[1:], *b30[0][1:]) for h in b_], file='button-30') for n_, c_, b_ in (('p1', RED, b30[:8]), ('p2', BLUE, b30[8:]))]
        parts += [P('button-24', button(*b24[0]), 'bought', LIGHT, at=[spot(*h[1:], *b24[0][1:]) for h in b24])]
        parts += [P(f'stick-p{i + 1}', stick, 'bought', c_, at=[spot(*h[1:], sx, sy)], file='stick') for i, (c_, h) in enumerate(zip((RED, BLUE), st))]
        view = []
        flush = [Cy('x', .125, *sorted((s_ * (ci), s_ * (ci + .75 + .06 + .25))), .25, z) for s_ in (1, -1) for z in bh]
        p.size(str(bay), parts, [t.post(s_ * bay / 2, -8, 5, -.25) for s_ in (1, -1)],
            [hw('bolt-1/4-20x1-1/8+nut', 4), hw('washer-1/4-1/16-thick', 4), hw('screw-wood-10x5/8-pan', 6), hw('screw-m3x10', 2, 'M3 x 10 mm pan head screw, cuts its own thread in the print'), hw('screw-m4x12+nut', 8, 'M4 x 12 mm button head bolt with nut'),
             hw('arcade-stick', 2, 'Sanwa JLF style 8-way joystick with flat mounting plate'), hw('arcade-button-30mm', 16, '30 mm snap-in arcade button'), hw('arcade-button-24mm', 4, '24 mm snap-in arcade button'),
             hw('microswitch-coin-wire', 1, 'Miniature snap-action microswitch, 27.8 mm body, long wire lever, sold for arcade coin doors'), hw('usb-encoder-2p', 1, 'Two-player USB arcade encoder board with wires')],
            dict(holes_30_mm=16, holes_24_mm='4 buttons, 2 stick shafts', stick_bolts_mm=[84, 40], least_metal_between_holes_mm=(round(near, 1), near >= 5.5), slope_deg=tl,
                 sticks_and_buttons_clear_in3=(round(hit + gg, 5), hit + gg < 1e-4), quarter_falls_clear_in3=(cg, max(cg[:4]) < 1e-4), coin_box_slides_in3=(slide, max(slide) < 1e-4), stick_depth_allowed_mm=40, lip_depth_mm=56, bolt_into_slot_in=.315),
            bolted=(bay, bh, ['cheek-right', 'cheek-left']), pins=flush, view=view, cam=[(-22, 28, 1.3), (30, -25, 1.3), (-75, 8, 1.3)])
    p.write()
    if RENDER: render([(ch, YEL, 1), (bxo, RED, 1), (mv(coin, z=8), ALU, 1)], 'coin', [(-30, 25, 1.1), (30, -25, 1.1), (150, 20, 1.1)])


# ============================================================ 7. brick wall
def brick_wall():
    p = Part('brick-wall', name='Building brick wall', fit='bolt-on', tag='The bins are bricks. The clips are bricks. It is bricks all the way down.',
        line='Six 10 in building-brick baseplates on the wall, held by turning clips so any plate lifts off. Below them sit four sorting bins shaped like giant bricks.',
        material='Plywood, 1/2 in, 5052 aluminum shelf and brackets, printed clips and bins', process='router cut board, 3 bent aluminum pieces, 3D printed clips, bins and lids',
        warning='Small bricks are a choking hazard for young children.',
        notes=WING_NOTE + 'For standard 32 x 32 stud baseplates, 10 in or 25.5 cm across. Each plate stands on two printed feet and is held at the top by one brick-shaped catch. Turn the catch a quarter turn and the plate comes off, build and all, to work on at a table. Room is left for plates up to 25.6 cm and 2 mm thick. '
              'The bins are 7.4 in long and copy a 2 x 4 brick at about six times size. The studs on the lid are the handle. The 37 in size adds eight little stud steps at the sides for your figures. '
              'Real plates grip bricks best when they lie flat, so press a big build on at the table. Print the catches on one long side and the feet on their ends. Print lids studs up. Grams are for 45 percent of solid.')
    PL, GAP, PITCHX = 255., 30.5, 10.08 * MM
    def clip():
        c = yz([(0, -9), (-7.4, -9), (-7.4, 4.6), (-4.4, 4.6), (-4.4, 0), (0, 0)], -20, 20).edges('|Y').edges('<Z').fillet(3)
        for x in (-12, 12): c = c.cut(cyl('y', 1.9, -20, 5, x, -4.6)).cut(cq.Workplane(obj=cq.Solid.makeCone(3.7, 1.9, 2, cq.Vector(x, -7.41, -4.6), cq.Vector(0, 1, 0))))
        return c
    def catch():
        c = bx(-15.9, 15.9, -14., -4.4, -7.9, 7.9).union(bx(-7.9, 7.9, -4.5, -.3, -7.9, 7.9).intersect(cyl('y', 9.5, -5, 0, 0, 0)))
        for x in (-12, -4, 4, 12):
            for z in (-4, 4): c = c.union(cyl('y', 2.4, -15.7, -14, x, z))
        return c.cut(cyl('y', 2.2, -20, 1, 0, 0)).cut(cyl('y', 4.2, -20, -10.5, 0, 0)).clean()
    BL, BD, BH = 188., 94., 57.
    def giant():
        b = bx(-BL / 2, BL / 2, -BD, 0, 0, BH).edges('|Z').fillet(3).faces('<Z').edges().chamfer(1.6).cut(bx(-BL / 2 + 2, BL / 2 - 2, -BD + 2, -2, 2.4, BH + 1))
        led = bx(-BL / 2 + 1, BL / 2 - 1, -BD + 1, -1, BH - 8, BH - 2.8)
        hole = cq.Workplane('XY').rect(BL - 4.2, BD - 4.2).workplane(offset=2.6).rect(BL - 9.4, BD - 9.4).loft(combine=True).translate((0, -BD / 2, BH - 8)).union(
            bx(-BL / 2 + 4.7, BL / 2 - 4.7, -BD + 4.7, -4.7, BH - 5.41, BH))
        b = b.union(led.cut(hole)).union(bx(-1, 1, -BD + 1, -1, 1, 38))
        return b.clean()
    def lid():
        l = bx(-BL / 2 + 2.4, BL / 2 - 2.4, -BD + 2.4, -2.4, BH - 2.8, BH - .2)
        for i in range(4):
            for j in range(2):
                x, y = (i - 1.5) * 47, -BD / 2 + (j - .5) * 47
                l = l.union(cyl('z', 14.2, BH - 1, BH + 10.4, x, y).faces('>Z').edges().fillet(1.2))
        return l.clean()
    def step():
        s_ = bx(-30, 30, -18.5, 0, 0, 5).union(yz([(0, 0), (0, -14), (-3, -14), (-14, 0)], -30, 30)).edges('|Z').edges('<Y').fillet(3)
        for i in range(6):
            for j in range(2): s_ = s_.union(cyl('z', 2.4, 4.9, 6.8, (i - 2.5) * 8, -5.2 - 8 * j))
        for x in (-20, 20): s_ = s_.cut(cyl('y', 1.9, -30, 5, x, -8)).cut(cyl('y', 4, -30, -3.5, x, -8))
        return s_.clean()
    for bay in (32, 37):
        holes = (3, 23); scr = (4.2, 14, 25.6); yb = -.75
        w, br, bl, kw = wing(bay, .5, 26.4, yb, holes, scr); hp = w - .1; yF = -1.25 * MM
        z1 = 4.75 * MM; z2 = z1 + PL + GAP; top = z2 + PL + 22
        board = bx(-hp * MM, hp * MM, yF, yb * MM, 0, top).edges('|Y').fillet(10)
        for s_ in (1, -1):
            for z in scr: board = board.cut(Cy('y', .1, -2, 0, s_ * (w - .6), z))
        sh = .09
        shelf = sheet([(-5.35, .55), (-5.35, 0), (-1.25, 0), (-1.25, 1.3)], sh, -hp, hp)
        ns = [i * hp * .4 for i in (-2, -1, 0, 1, 2)]
        for x in ns: shelf = shelf.cut(Cy('y', .08, -2, 0, x, .85))
        X3 = [-PITCHX, 0, PITCHX]
        cp = mv(clip(), X3[0] - 80, yF, z1); cp_at = [[(x + d - X3[0] + 80) / MM, 0, (z - z1) / MM] for z in (z1, z2) for x in X3 for d in (-80, 80)]
        ct0 = catch().rotate((0, 0, 0), (0, 1, 0), 90); zc = PL + 10.6
        ct = mv(ct0, X3[0], yF, z1 + zc); ct_at = [[(x - X3[0]) / MM, 0, (z - z1) / MM] for z in (z1, z2) for x in X3]
        plate_ = bx(-PL / 2, PL / 2, -1.9, -.1, .05, PL).edges('|Y').fillet(2)
        plates = [(x, z) for z in (z1, z2) for x in X3]
        # catch turned open must let the plate past, shut must cover it
        big = bx(-128, 128, -3.8, -.05, .05, 256); openc = mv(catch(), 0, 0, zc); shut = mv(ct0, 0, 0, zc)
        lap = bb(openc)[4], bb(shut)[4]
        gb, ld = giant(), lid(); n = 4; pit = (2 * hp * MM - 4) / 4; y_b = (-1.25 - sh - .06) * MM; zb = (sh + .01) * MM
        xb = [(i - 1.5) * pit for i in range(4)]
        parts = [P('board', board, 'plywood-0.5', WOOD), P('shelf', shelf, 'al5052-0.09', ALU, blank_in=[round(2 * hp, 2), round(.55 + 4.1 + 1.3 - .31, 2)], bends=2), P('bracket-right', br, 'al5052-0.125', ALU, **kw), P('bracket-left', bl, 'al5052-0.125', ALU, **kw),
                 P('foot', cp, 'print-petg', DARK, at=cp_at, fill=.7, print_mm=[14, 7.4, 40]), P('catch', ct, 'print-petg', RED, at=ct_at, fill=.7, print_mm=[32, 15.4, 15.8]),
                 *[P(f'baseplate-{k}', mv(plate_, plates[0][0], yF, plates[0][1]), 'bought', c, file='baseplate', at=[[round((x - plates[0][0]) / MM, 4), 0, round((z - plates[0][1]) / MM, 4)] for x, z in plates[k::2]]) for k, c in enumerate((GREEN, BLUE))]]
        # one file for the four bins and one for the lids, each brick in its own color
        for i, c in enumerate((RED, YEL, BLUE, GREEN)):
            for nm, it, fl in (('bin', gb, .9), ('lid', ld, .45)):
                parts.append(P(f'{nm}-{i}', mv(it, xb[0], y_b, zb), 'print-petg', c, at=[[round((xb[i] - xb[0]) / MM, 4), 0, 0]], fill=fl, file=nm))
        extra = {}
        if bay == 37:
            xs = PITCHX * 1.5 + (hp * MM - PITCHX * 1.5) / 2; zs = [z1 + 40 + k * 135 for k in range(4)]
            parts.append(P('figure-step', mv(step(), -xs, yF, zs[0]), 'print-petg', BLUE, at=[[(x + xs) / MM, 0, (z - zs[0]) / MM] for x in (-xs, xs) for z in zs], fill=.5, print_mm=[60, 18.5, 21]))
        out = [round(ov(mv(gb, 0, 0, dz), mv(ld, 0, 0, 0)), 5) for dz in (0,)]
        p.size(str(bay), parts, [t.post(s_ * bay / 2, -2, 29, -.25) for s_ in (1, -1)], WING_HW + [hw('screw-10-32x3/4', 6), hw('screw-wood-6x1/2-flat', 24), hw('screw-wood-6x1/2-pan', 5 + (16 if bay == 37 else 0)), hw('screw-wood-8x3/4-pan', 6),
                hw('baseplate-32x32', 6, '32 x 32 stud building brick baseplate, 10 x 10 in (25.5 cm)')],
            dict(baseplate_mm=PL, room_for_plate_mm=[round(PITCHX, 1), round(PL + 2.7, 1)], catch_open_clears_plate_mm=(round(lap[0] - 256.05, 1), lap[0] > 256.05), catch_shut_covers_plate_mm=(round(PL - lap[1], 1), PL - lap[1] > 4),
                 catch_shut_over_plate_and_studs_in3=(lambda v: (round(v, 5), v < 1e-4))(ov(shut, big)), feet_over_plate_and_studs_in3=(lambda v: (round(v, 5), v < 1e-4))(ov(clip(), bx(-128, 128, -3.8, -.05, .05, 256))), lid_in_bin_gap_mm=.4, bolt_into_slot_in=.31),
            bolted=(bay, holes, ['bracket-right', 'bracket-left']), cam=[(-25, 16, 1.3), (30, -10, 1.3), (-10, 25, 1.9)])
    p.write()
    if RENDER: render([(catch(), RED, 1), (mv(clip(), 0, 0, -40), DARK, 1), (mv(step(), 60), BLUE, 1)], 'brick-bits', [(-30, 25, 1.2), (150, 20, 1.2)])


JOBS = {'marble-run': marble_run, 'pachinko-panel': pachinko, 'wall-chess': chess, 'dice-tower': dice_tower, 'mini-hoop': mini_hoop, 'arcade-deck': arcade, 'brick-wall': brick_wall}
if __name__ == '__main__':
    a = sys.argv[1:]
    if '--render' in a:
        i = a.index('--render'); RENDER = a[i + 1]; a = a[:i] + a[i + 2:]
    for k in a or JOBS: JOBS[k]()
