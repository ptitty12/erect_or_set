# SPDX-License-Identifier: CERN-OHL-S-2.0
"""New parts for the way in and out: key maze, display frame, mail slots, umbrella stand, shoe swing, skyline bookends,
post toppers and slot signals.
Usage: python -I build_new_entry.py [--shots <folder>] [slug ...]
Everything in here is modelled in millimetres. Frames follow NEW-PARTS.md."""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tslot as t
import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
I = 25.4
WALL = 1.7                       # post front face to wall, in
AL, ST = 0.098, 0.2836           # lb/in3
A09, A125, S075 = .09 * I, .125 * I, .075 * I
SHOTS = None
B38, B12, B34, B78 = 'bolt-1/4-20x3/8+nut', 'bolt-1/4-20x1/2+nut', 'bolt-1/4-20x3/4+nut', 'bolt-1/4-20x7/8+nut'
NOTE = 'Nothing here has been built or load tested. '


# ---------- shapes ----------
def B(x0, x1, y0, y1, z0, z1):
    return cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl(axis, c, r, a0, a1):
    """Cylinder along axis from a0 to a1. c is the other two coordinates in x, y, z order."""
    if axis == 'z': return cq.Workplane('XY').center(*c).circle(r).extrude(a1 - a0).translate((0, 0, a0))
    if axis == 'x': return cq.Workplane('YZ').center(*c).circle(r).extrude(a1 - a0).translate((a0, 0, 0))
    return cq.Workplane('XZ').center(*c).circle(r).extrude(a0 - a1).translate((0, a0, 0))


def rev(pts, smooth=False):
    """Solid of revolution about z from (r, z) points, bottom to top. The axis closes it."""
    w = cq.Workplane('XZ').moveTo(0, pts[0][1]).lineTo(*pts[0])
    w = w.spline(pts[1:], includeCurrent=True) if smooth else w.polyline(pts[1:], includeCurrent=True)
    return w.lineTo(0, pts[-1][1]).close().revolve(360, (0, 0, 0), (0, 1, 0))


def ball(c, r): return cq.Workplane('XY').sphere(r).translate(c)
def shift(w, *d): return w.translate(tuple(d) + (0,) * (3 - len(d)))
def uni(ws):
    o = ws[0]
    for w in ws[1:]: o = o.union(w)
    return o
def vol(w): return sum(s.Volume() for s in w.solids().vals())
def bb(w): return [v * I for v in t.bounds(w)]


def slab(pts, plane, a0, a1, smooth=False):
    """Flat shape from 2D points. plane XZ runs y = a0..a1, YZ runs x = a0..a1, XY runs z = a0..a1."""
    w = cq.Workplane(plane)
    w = w.spline(pts, periodic=True).close() if smooth else w.polyline(pts).close()
    if plane == 'XZ': return w.extrude(-(a1 - a0)).translate((0, a0, 0))
    return w.extrude(a1 - a0).translate((a0, 0, 0) if plane == 'YZ' else (0, 0, a0))


def stadium(p, q, w, y0, y1):
    """A slot of width w from p to q in the x, z plane, cut through y0..y1."""
    dx, dz = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dz)
    s = cyl('y', p, w / 2, y0, y1).union(cyl('y', q, w / 2, y0, y1))
    if L > .01:
        n = (-dz / L * w / 2, dx / L * w / 2)
        s = s.union(slab([(p[0] + n[0], p[1] + n[1]), (q[0] + n[0], q[1] + n[1]), (q[0] - n[0], q[1] - n[1]),
                          (p[0] - n[0], p[1] - n[1])], 'XZ', y0, y1))
    return s


def words(s, size, h, x, y, z, turn=0):
    """Raised letters that face the front (-y), centred at x, z, standing from y toward -y by h."""
    w = cq.Workplane('XZ').text(s, size, h, kind='bold', font='Arial', combine=False)
    if turn: w = w.rotate((0, 0, 0), (0, 1, 0), turn)
    return w.translate((x, y, z))


def fold(pts, th, plane, a0, a1, r=None):
    """Bent sheet. pts = the path of one face; the metal lies to its left. Returns (solid, flat length in mm, bends)."""
    r = r or th
    n = len(pts); seg = []
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1]); seg.append(((b[0] - a[0]) / L, (b[1] - a[1]) / L, L))
    off, info, flat = [], [], sum(s[2] for s in seg)
    for i, p in enumerate(pts):
        if i in (0, n - 1):
            d = seg[0 if i == 0 else -1]; off.append((p[0] - d[1] * th, p[1] + d[0] * th)); info.append(None); continue
        a, b = seg[i - 1], seg[i]
        cr = a[0] * b[1] - a[1] * b[0]; ang = math.atan2(cr, a[0] * b[0] + a[1] * b[1])
        m = (-(a[1] + b[1]), a[0] + b[0]); k = th / (-a[1] * m[0] + a[0] * m[1])
        off.append((p[0] + m[0] * k, p[1] + m[1] * k)); info.append(ang)
        out = r + th if ang > 0 else r                      # radius on the path side
        flat += -2 * out * math.tan(abs(ang) / 2) + abs(ang) * (r + .42 * th)
    def walk(path, side):
        q = [('p', path[0])]
        for i in range(1, n - 1):
            ang = info[i]; R = (r + th if (ang > 0) == (side == 0) else r); c = R * math.tan(abs(ang) / 2)
            a, b, p = seg[i - 1], seg[i], path[i]
            s, e = (p[0] - a[0] * c, p[1] - a[1] * c), (p[0] + b[0] * c, p[1] + b[1] * c)
            m = (b[0] - a[0], b[1] - a[1]); ml = math.hypot(*m); g = R / math.cos(ang / 2) - R
            q += [('p', s), ('a', (p[0] + m[0] / ml * g, p[1] + m[1] / ml * g), e)]
        return q + [('p', path[-1])]
    A, C = walk(pts, 0), walk(off, 1)
    w = cq.Workplane(plane).moveTo(*A[0][1])
    for s in A[1:]: w = w.lineTo(*s[1]) if s[0] == 'p' else w.threePointArc(s[1], s[2])
    ends = [s[-1] for s in C]
    w = w.lineTo(*ends[-1])
    for i in range(len(C) - 1, 0, -1):
        w = w.threePointArc(C[i][1], ends[i - 1]) if C[i][0] == 'a' else w.lineTo(*ends[i - 1])
    w = w.close()
    w = w.extrude(-(a1 - a0)).translate((0, a0, 0)) if plane == 'XZ' else \
        w.extrude(a1 - a0).translate((a0, 0, 0) if plane == 'YZ' else (0, 0, a0))
    return w, flat, n - 2


def bar_x(L, face):
    """A level 1 in bar, length L (in), front face at y = face (in), middle at z = 0. Comes back in mm like the rest."""
    p = t.post(0, -L / 2, L / 2, -.5).rotate((0, 0, 0), (0, 1, 0), 90)
    return shift(p, 0, (face + .5) * I, 0)


def turned(w, axis, about, deg):
    return w.rotate(tuple(about), tuple(a + b for a, b in zip(about, axis)), deg)


# ---------- one part, one size ----------
class Size:
    def __init__(s, slug, key='one', posts=()):
        s.slug, s.key, s.posts, s.p, s.hw, s.extra = slug, key, list(posts), [], [], {}

    def add(s, name, w, mat, color, qty=None, at=None, fill=None, blank=None, bends=0, file=None, moves=None, shown=True, lay=None, **k):
        """at: list of inch offsets. fill: share of the volume that is plastic. lay: (axis, deg) that turns a print onto its flat side."""
        many = k.pop('many', False); w = w.clean()
        d = dict(name=name, w=w, many=many, at=at or [[0, 0, 0]], moves=moves, shown=shown, color=color)
        v = vol(w)
        f = dict(path=f'parts/{s.slug}/{file or s.slug + "-" + name}.step', qty=qty or len(d['at']), source='ours', material=mat, color=color)
        if at: f['at'] = at
        if mat.startswith('print'):
            b = bb(w); ext = [b[1] - b[0], b[3] - b[2], b[5] - b[4]]
            if lay: ext = [ext[i] for i in {'x': (0, 2, 1), 'y': (2, 1, 0)}[lay]]
            f['grams'] = round(v / 1000 * 1.27 * fill, 1); f['print_in'] = [round(e / I, 2) for e in ext]
            d['bed'] = max(ext) <= 250
        elif mat.startswith(('al', 'steel')):
            f.update(blank_in=[round(x / I, 2) for x in blank], bends=bends, holes_tapped=0, countersinks=0,
                     weight_lb=round(v / I ** 3 * (AL if mat[0] == 'a' else ST), 2))
        f.update(k)
        if moves: f['moves'] = moves
        if not shown: f['shown'] = False
        d['f'] = f; s.p.append(d); return w

    def pose(s, frac=None, only_shown=True):
        out = []
        for d in s.p:
            if only_shown and not d['shown']: continue
            w = d['w']; m = d['moves']
            if m and frac is not None:
                if 'slide' in m: w = shift(w, *[x * I * frac for x in m['slide']])
                else: w = turned(w, m['axis'], [x * I for x in m['about']], m['from'] + (m['to'] - m['from']) * frac)
            for i, a in enumerate(d['at']): out.append((f"{d['name']}#{i}", shift(w, *[x * I for x in a]), d['color']))
        return out

    def clashes(s, items):
        """Largest overlap between any two pieces, and with the posts, in3."""
        its = [(n, w, bb(w)) for n, w, c in items]; ps = [('post', p, bb(p)) for p in s.posts]
        worst = (0., None); pw = 0.
        for i, (n, w, b) in enumerate(its):
            for m, v, c in its[i + 1:] + ps:
                if all(b[k] < c[k + 1] - 1e-3 and c[k] < b[k + 1] - 1e-3 for k in (0, 2, 4)):
                    o = vol(w.intersect(v)) / I ** 3
                    if m == 'post': pw = max(pw, o)
                    elif o > worst[0]: worst = (o, n + ' / ' + m)
        return worst, pw

    def finish(s, front_y=None, face=0., steps=(None,), numbers=None, tests=None, fast=False, size=None, front=None):
        chk = dict(pieces=len(s.p), valid=all(x.isValid() for d in s.p for x in d['w'].solids().vals()),
                   one_solid_each=all(d['many'] or d['w'].solids().size() == 1 for d in s.p))
        bad = [d['name'] for d in s.p if not d['many'] and d['w'].solids().size() != 1]
        nv = [d['name'] for d in s.p if not all(x.isValid() for x in d['w'].solids().vals())]
        if nv: print('  INVALID', nv, flush=True)
        if bad: print('  NOT ONE SOLID', bad, flush=True)
        ov = []
        for f in steps: ov.append(s.clashes(s.pose(f)))
        chk['post_overlap_in3'] = round(max(o[1] for o in ov), 5)
        w = max((o[0] for o in ov), key=lambda q: q[0]); chk['piece_overlap_in3'] = round(w[0], 5)
        if w[0] > 1e-4: chk['worst_pair'] = w[1]
        if len(steps) > 1: chk['positions_tested'] = len(steps)
        beds = [d['bed'] for d in s.p if 'bed' in d and not d['many']]
        if beds: chk['prints_fit_250_mm'] = all(beds)
        chk.update(numbers or {}); tests = tests or {}
        chk.update(tests)
        chk['ok'] = bool(chk['valid'] and chk['one_solid_each'] and chk['post_overlap_in3'] < 1e-4 and w[0] < 1e-4 and all(beds) and all(tests.values()))
        (ROOT / 'parts' / s.slug).mkdir(parents=True, exist_ok=True)
        for d in s.p:
            q = ROOT / d['f']['path']; cq.exporters.export(d['w'], str(q))
            if q.stat().st_size > 1.5e6: print('  BIG FILE', q.name, q.stat().st_size)
        # overall size leaves out stand-ins and spares
        bs = [bb(w) for (n, w, c) in s.pose() if next(d for d in s.p if d['name'] == n.split('#')[0])['f']['material'] != 'bought']
        lo = [min(b[k] for b in bs) for k in (0, 2, 4)]; hi = [max(b[k] for b in bs) for k in (1, 3, 5)]
        dist = front if front is not None else round(WALL + face - lo[1] / I, 2)
        print(s.slug, s.key, json.dumps(chk), 'front', dist, flush=True)
        if SHOTS: s.shots(steps)
        return dict(files=[d['f'] for d in s.p], size_in=size or [round((h - l) / I, 2) for h, l in zip(hi, lo)],
                    front_from_wall_in=dist, hardware=s.hw, check=chk)

    def shots(s, steps):
        ends = [None] if len(steps) == 1 else [steps[0], steps[-1]]
        for i, f in enumerate(ends):
            its = s.pose(f) + [('post', p, '#b9bec4') for p in s.posts]
            for j, v in enumerate(((-.55, -1, .45), (.8, -.75, -.1 if s.posts else .5))):
                render(its, v, Path(SHOTS) / f'{s.slug}-{s.key}-{i}{j}.png')


def render(items, view, path):
    import vtk
    ren = vtk.vtkRenderer(); ren.SetBackground(.96, .95, .93)
    for n, w, c in items:
        vs, fs = cq.Compound.makeCompound(w.solids().vals()).tessellate(.25, .3)
        pd = vtk.vtkPolyData(); P = vtk.vtkPoints(); C = vtk.vtkCellArray()
        for v in vs: P.InsertNextPoint(v.x, v.y, v.z)
        for a in fs:
            C.InsertNextCell(3)
            for k in a: C.InsertCellPoint(k)
        pd.SetPoints(P); pd.SetPolys(C)
        nm = vtk.vtkPolyDataNormals(); nm.SetInputData(pd); nm.SetFeatureAngle(25)
        m = vtk.vtkPolyDataMapper(); m.SetInputConnection(nm.GetOutputPort()); m.ScalarVisibilityOff()
        a = vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetColor(*[int(c[k:k + 2], 16) / 255 for k in (1, 3, 5)])
        a.GetProperty().SetAmbient(.25); a.GetProperty().SetDiffuse(.8)
        if len(c) > 7: a.GetProperty().SetOpacity(int(c[7:9], 16) / 255)
        ren.AddActor(a)
    ren.ResetCamera(); cam = ren.GetActiveCamera(); f = cam.GetFocalPoint()
    cam.SetPosition(*[f[k] + view[k] * 1000 for k in range(3)]); cam.SetViewUp(0, 0, 1); cam.SetViewAngle(22); ren.ResetCamera(); cam.Zoom(1.1)
    win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.SetSize(800, 800); win.SetMultiSamples(4); win.AddRenderer(ren); win.Render()
    g = vtk.vtkWindowToImageFilter(); g.SetInput(win); wr = vtk.vtkPNGWriter(); wr.SetFileName(str(path)); wr.SetInputConnection(g.GetOutputPort()); wr.Write()


def catalog(slug, name, line, tag, material, process, sizes, notes, warning=None, fit='one-post', changes=None):
    d = dict(slug=slug, name=name, group='entry', line=line, tag=tag, groma=None, original=True, fit=fit, also_fits=[], material=material,
             process=process, changes=changes or ['Our own design, not a Groma part.'], warning=warning, notes=notes, sizes=sizes)
    (ROOT / 'catalog' / f'{slug}.json').write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding='utf8')


def hw(s, *pairs):
    for id_, q, *b in pairs:
        s.hw.append(dict(id=id_, qty=q, **({'bought_as': b[0]} if b else {})))


def one_post(z0, z1): return shift(t.post(0, z0 / I, z1 / I, 0), 0, 0, 0)


def front_bolts(w, zs, hit=True):
    """True if a 1/4 in bolt at x = 0 passes every hole and reaches the front slot without touching part or post."""
    p = one_post(min(zs) - 40, max(zs) + 40)
    return all(vol(w.intersect(cyl('y', (0, z), 3.18, -60, 0))) < 1e-3 and vol(p.intersect(cyl('y', (0, z), 3.18, 0, 8))) < 1e-3
               and vol(w.intersect(cyl('y', (0, z), 7, -60, 0))) > 20 for z in zs)


# ---------- 1 key maze ----------
def key_maze():
    s = Size('key-maze', posts=[one_post(-60, 400)])
    Y0, Y1 = -11.4 - A125, -11.4; W = 10.4
    def mir(ps): return [(-x, z) for x, z in ps]
    left = [(-102, 300), (-102, 280), (-32, 231), (-95, 187), (0, 120.5), (0, 104)]
    out = [(0, 104), (-80, 48), (-80, 38)]; spur = [(-80, 48), (-104, 64)]
    p = B(-127, 127, Y0, Y1, 0, 330).edges('|Y').fillet(14)
    cuts = []
    for f in (lambda q: q, mir):
        for path in (left, out, spur):
            q = f(path); cuts += [(a, b) for a, b in zip(q, q[1:])]
    for a, b in cuts: p = p.cut(stadium(a, b, W, Y0 - 1, Y1 + 1))
    for x in (-1, 1):
        p = p.cut(cyl('y', (x * 102, 300), 10.2, Y0 - 1, Y1 + 1)).cut(cyl('y', (x * 104, 64), 10.2, Y0 - 1, Y1 + 1))
    holes = [18, 312]
    for z in holes: p = p.cut(cyl('y', (0, z), 3.56, Y0 - 1, Y1 + 1))
    # holes in the cheese, each kept clear of the tracks
    def dist(c):
        m = 99
        for (a, b) in cuts:
            dx, dz = b[0] - a[0], b[1] - a[1]; L = dx * dx + dz * dz
            u = max(0, min(1, ((c[0] - a[0]) * dx + (c[1] - a[1]) * dz) / L)) if L else 0
            m = min(m, math.hypot(c[0] - a[0] - u * dx, c[1] - a[1] - u * dz))
        return m
    cheese = [(-52, 296, 15), (-24, 268, 8), (36, 292, 11), (62, 284, 7), (0, 190, 17), (-22, 163, 6), (30, 262, 6), (0, 240, 9),
              (118, 226, 14), (-116, 150, 13), (92, 138, 9), (0, 52, 14), (-34, 28, 9), (38, 22, 12), (-72, 252, 0), (127, 100, 13), (-127, 238, 13), (60, 0, 11)]
    web = 99
    for x, z, r in cheese:
        if r:
            wb = dist((x, z)) - W / 2 - r; web = min(web, wb); wb < 5 and print('  thin cheese', x, z, r, round(wb, 1)); p = p.cut(cyl('y', (x, z), r, Y0 - 1, Y1 + 1))
    s.add('panel', p, 'al5052-0.125', '#f2b632', blank=(254, 330))
    sp = cyl('y', (0, holes[0]), 11, Y1, 0).cut(cyl('y', (0, holes[0]), 3.6, Y1 - 1, 1))
    s.add('spacer', sp, 'print-petg', '#8a5a1c', at=[[0, 0, 0], [0, 0, (holes[1] - holes[0]) / I]], fill=1)
    # the mouse and its button, drawn at x = 0, z = 0
    b0 = -15.2
    m = shift(cq.Workplane(obj=cq.Workplane('XY').sphere(1).val().transformGeometry(cq.Matrix([[13, 0, 0, 0], [0, 9.5, 0, 0], [0, 0, 20, 0], [0, 0, 0, 1]]))), 0, b0, 0)
    m = m.intersect(B(-40, 40, b0 - 40, b0, -40, 40))
    for x in (-1, 1):
        m = m.union(cyl('y', (x * 9.5, 9), 6, b0 - 6, b0)).cut(cyl('y', (x * 10.5, 9.8), 3.4, b0 - 7, b0 - 4.8))
        m = m.cut(cyl('y', (x * 3.6, 12.4), 1.2, b0 - 10, b0 - 5.6))
    m = m.union(cyl('y', (0, 20), 2.6, b0 - 6.5, b0))
    tail = cyl('y', (0, -24), 8.5, b0 - 5, b0).union(B(-4, 4, b0 - 5, b0, -24, -10)).cut(cyl('y', (0, -24.5), 5, b0 - 9, b0 + 1))
    m = m.union(tail).cut(cyl('y', (0, 0), 1.3, b0 - 6.5, b0 + 1))
    btn = cyl('y', (0, 0), 8.8, -11.1, -8.1).union(cyl('y', (0, 0), 4.7, b0, -11.1)).cut(cyl('y', (0, 0), 1.7, b0 - 1, 0)).cut(cyl('y', (0, 0), 3.1, -9.6, -7))
    A, C = left[1], (-80, 38)
    def at(p0): return [p0[0] / I, 0, p0[1] / I]
    spots = [at(A), at((-C[0], C[1]))]
    s.add('mouse', m, 'print-petg', '#6d7580', at=spots, fill=.6); s.add('button', btn, 'print-petg', '#2f3338', at=spots, fill=1)
    for nm, x, c in (('sign-dishes', -78, '#c8452d'), ('sign-sofa', 78, '#2f7f6f')):
        s.add(nm, B(x - 28, x + 28, Y0 - 2.4, Y0, 92, 107).edges('|Y').fillet(3), 'print-petg', c, fill=.8)
        s.add(nm + '-letters', words(nm[5:].upper(), 9, 1.2, x, Y0 - 2.4, 99.5), 'print-petg', '#f7f4ec', fill=1, many=True)
    # drive the button and mouse down every track
    body = m.union(btn); worst = 0; n = 0
    for path in (left, out, spur, mir(left), mir(out), mir(spur)):
        for a, b in zip(path, path[1:]):
            for k in range(4):
                u = (k + .5) / 4; pos = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
                worst = max(worst, vol(shift(btn, pos[0], 0, pos[1]).intersect(p))); n += 1
                if k == 1: worst = max(worst, vol(shift(body, pos[0], 0, pos[1]).intersect(p.union(s.posts[0]))))
    slopes = [math.degrees(math.atan2(abs(b[1] - a[1]), abs(b[0] - a[0]))) for q in (left, out) for a, b in zip(q, q[1:])]
    hw(s, (B78, 2), ('screw-m3x12-pan', 2, 'M3 x 12 mm pan head screw for plastic'), ('tape-foam-double-sided', 2, 'Double-sided foam tape, about 1 x 2 in'),
       ('key-ring-1in', 2, 'Split key ring, 1 in'))
    lo = min(slopes)
    z = s.finish(numbers=dict(track_positions_tested=n, track_overlap_in3=round(worst / I ** 3, 6), flattest_track_deg=round(lo, 1),
        slides_if_friction_under=round(math.tan(math.radians(lo)) / 1.8, 2), track_width_mm=W, button_neck_mm=9.4, button_mm=17.6, door_mm=20.4,
        thinnest_web_mm=round(web, 1), bolts_into_slot_in=.3),
        tests=dict(mouse_clears_track=worst < 1e-3, webs_ok=web > 5, bolts_reach_slot=front_bolts(p, holes)))
    catalog('key-maze', 'Cheese run', 'Two key mice ride down a slotted cheese and park at the bottom.', 'Hang up your keys. Lose a coin toss.',
            '5052 aluminum, 1/8 in, with printed mice', 'laser cut, spray painted at home yellow; mice, spacers and signs printed', {'one': z},
            NOTE + 'Bolts to the front slot of one post with two bolts. Push a mouse in through a round door at the top and let go. The two tracks join, then split, '
            'and the last drop picks your job for the night: DISHES or SOFA. To take the keys, lift the mouse up the side track to the round door and pull it out. '
            'The tracks drop at 35 degrees or more. That beats a friction of about 0.39 on the mouse, with keys pulling it off balance. Printed plastic on powder coat should be below that, but it is untested: '
            'deburr the tracks and rub them with candle wax. Heavy key bunches may still stick at a corner. The letters are a color change in the last 1.2 mm of each sign. Plastic share: mice 60%, signs 80%, the rest solid.',
            'Small parts. Not for young children.')


# ---------- 2 split-flap frame ----------
def split_flap():
    sizes = {}
    slug = 'split-flap-frame'; F = -.25 * I                       # bar face
    PV = (F - 45, 0)                                             # pivot y, z
    LO, HI, BK = -82, 160, F - 28                                # ledge underside, cheek top, back of cradle
    DP = 112                                                     # ledge depth
    # right hand side. Outer face of the slider's arm at x = 0, cradle to its left
    face, fl, nb = fold([(0, F - 74), (0, F), (-62, F)], A125, 'XY', -40, 58)
    arm = [(F - 30, -40), (F - 60, -30), (F - 74, -8), (F - 74, 26), (F - 62, 46), (F - 40, 58), (F, 58), (F, -40)]
    sl = face.intersect(slab(arm, 'YZ', -200, 200).union(B(-200, -A125 * 2, F - 6, F + 1, -12.7, 12.7)))
    for x in (-50, -18): sl = sl.cut(cyl('y', (x, 0), 3.56, F - 90, F + 5))
    R = 36
    def pt(a, r=R): return (PV[0] + r * math.cos(math.radians(a)), PV[1] + r * math.sin(math.radians(a)))
    base = 97                                                     # lock bolt sits at this angle from the pivot when upright
    # tilting the face down moves the bolt toward the front: angle grows
    T0, T1 = -8, 20
    arc = [pt(base + T0 + (T1 - T0) * k / 8) for k in range(9)]
    for q in arc[::1]: sl = sl.cut(cyl('x', q, 3.5, -5, 5))
    ring = cyl('x', PV, R + 3.5, -5, 5).cut(cyl('x', PV, R - 3.5, -6, 6)).intersect(slab([PV, pt(base + T0, 90), pt(base + 6, 90), pt(base + T1, 90)], 'YZ', -6, 6))
    sl = sl.cut(ring).cut(cyl('x', PV, 3.56, -5, 5)).cut(cyl('x', (F - 14, -24), 6, -5, 5))
    # cheek: side plate with a ledge bent in at the bottom and a stop bent in at the back
    x1 = -A125 - 1.0; ck = B(x1 - A125, x1, BK - DP, BK, LO, HI)
    prof = [(BK, LO), (BK, HI), (BK - 34, HI), (BK - 46, HI - 14), (BK - 46, 20), (BK - 60, -20), (BK - DP, -58), (BK - DP, LO)]
    ck = B(x1 - A125, x1, -400, 400, -400, 400).intersect(slab(prof, 'YZ', -100, 100))
    led, f1, _ = fold([(x1 - 58, LO), (x1, LO), (x1, LO + 24)], A125, 'XZ', BK - DP, BK - 10)
    bck, f2, _ = fold([(x1, BK - 24), (x1, BK), (x1 - 22, BK)], A125, 'XY', LO + 12, HI)
    ck = ck.cut(B(x1 - A125, x1 + 1, -400, 400, LO - 1, LO + 12)).cut(B(x1 - A125, x1 + 1, BK - 12, BK + 1, LO - 1, 400)).union(led).union(bck)
    for q in ((PV[0], PV[1]), pt(base)): ck = ck.cut(cyl('x', q, 3.56, x1 - 10, x1 + 5))
    ck = ck.cut(slab([(BK - 33.5, 52), (BK - 33.5, HI - 12), (BK - 26.5, HI - 12), (BK - 26.5, 52)], 'YZ', x1 - 10, x1 + 5))     # height slot
    for y0, y1, xx in ((BK - DP + 12, BK - 26, x1 - 34),):
        ck = ck.cut(B(xx - 3.5, xx + 3.5, y0, y1, LO - 1, LO + 5))
    for k in range(3): ck = ck.cut(cyl('x', (BK - 64 - 14 * k, LO + 26 - 0 * k), 4.2 - .6 * k, x1 - 10, x1 + 5))
    # stand-in display 16 x 6.5 x 2.6 in, standing on the ledges
    dW, dH, dD = 16 * I, 6.5 * I, 2.6 * I
    zt, yb = LO + A125, BK - A125; hx = dW / 2 + 10 - x1 + A125                 # where x = 0 of a side sits
    foot = B(x1 - 46, x1 - 22, yb - dD - 40, yb - dD - .4, zt, zt + 6).union(B(x1 - 46, x1 - 22, yb - dD - 7, yb - dD - .4, zt, zt + 22))
    foot = foot.edges('|X and >Z').fillet(2.5).cut(B(x1 - 34 - 3.4, x1 - 34 + 3.4, yb - dD - 34, yb - dD - 14, zt - 1, zt + 8))
    ztop = zt + dH + .4
    xa, xb = x1 - A125 - 12, x1 - A125 - .3
    clip = B(xa, xb, yb - dD - 9, BK - 14, ztop, ztop + 18).union(B(xa - 14, xb, yb - dD - 9, yb - dD - .4, ztop - 16, ztop + 18))
    clip = clip.edges('|X and >Z').fillet(3).cut(slab([(yb - dD + 8, ztop + 5.6), (BK - 20, ztop + 5.6), (BK - 20, ztop + 12.4), (yb - dD + 8, ztop + 12.4)], 'YZ', xa - 1, xb + 1))
    kn = cyl('x', (0, 0), 14, 0, 14)
    for k in range(8): kn = kn.cut(cyl('x', (17 * math.cos(k * math.pi / 4), 17 * math.sin(k * math.pi / 4)), 5, -1, 15))
    kn = kn.union(cyl('x', (0, 0), 7, -2, 0)).cut(cyl('x', (0, 0), 3.5, -3, 15)).cut(cq.Workplane('YZ').polygon(6, 12.95).extrude(6).translate((8.2, 0, 0)))
    ql = pt(base); knob = shift(kn, 2.3, ql[0], ql[1])
    mv = lambda: {'axis': [1, 0, 0], 'about': [0, round(PV[0] / I, 4), 0], 'from': T0, 'to': T1}
    sign = B(-118, 118, 4, 8, -164, -126).edges('|Y').fillet(6)
    text = words('PLATFORM: HOME', 18, 1.4, 12, 4, -145)
    ar = [(-108, -145), (-98, -135), (-98, -141.5), (-88, -141.5), (-88, -148.5), (-98, -148.5), (-98, -155)]
    text = text.union(slab(ar, 'XZ', 2.6, 4))
    for x in (-1, 1): sign = sign.cut(cyl('y', (x * 108, -131), 1.8, -5, 12))
    for bay in (32, 37):
        s = Size(slug, str(bay), [t.post(k * bay / 2, -9, 10, -.25) for k in (1, -1)])
        s.add('bar', bar_x(bay - 1, -.25), 'bar-1010', '#c9cdd2', length_in=bay - 1, file=f'{slug}-bar-{bay}-in')
        def side(nm, w, c, mat, m=None, **k):
            r = shift(w, hx, 0, 0); s.add(nm + '-right', r, mat, c, moves=m and mv(), **k); s.add(nm + '-left', r.mirror('YZ'), mat, c, moves=m and mv(), **k)
        side('slider', sl, '#23262b', 'al5052-0.125', blank=(98, fl), bends=1)
        side('cradle', ck, '#23262b', 'al5052-0.125', True, blank=(DP + 22, HI - LO + 56), bends=2)
        side('front-stop', foot, '#e0a51b', 'print-petg', True, fill=.7)
        side('top-clip', clip, '#e0a51b', 'print-petg', True, fill=.7)
        s.add('knob', shift(knob, hx, 0, 0), 'print-petg', '#e0a51b', fill=.8, moves=mv())
        s.add('knob-left', shift(knob, hx, 0, 0).mirror('YZ'), 'print-petg', '#e0a51b', fill=.8, moves=mv())
        s.add('sign-letters', text, 'print-petg', '#f7f4ec', fill=1, many=True)
        s.add('sign-cord', cyl('z', (-108, 6.35), 1, -125.9, -12.8), 'bought', '#30343a', at=[[0, 0, 0], [216 / I, 0, 0]])
        s.add('sign', sign, 'print-petg', '#1f4e9c', fill=.8)
        s.add('display-stand-in', B(-dW / 2, dW / 2, yb - dD, yb, zt, zt + dH), 'bought', '#3a3d42', moves=mv())
        hw(s, ('corner-bracket-10s', 4), (B38, 4), ('bolt-1/4-20x1-hex', 2, '1/4-20 x 1 in hex bolt, for the tilt knobs'), ('bolt-1/4-20x5/8-button', 2, '1/4-20 x 5/8 in button head bolt, for the pivots'),
           ('bolt-1/4-20x3/4-button', 4, '1/4-20 x 3/4 in button head bolt, for the stops and clips'), ('nut-1/4-20-nylon-lock', 6, '1/4-20 nylon lock nut'), ('washer-1/4', 10, '1/4 in flat washer'),
           ('washer-1/4-nylon-1mm', 4, '1/4 in nylon washer, 0.04 in thick'), ('foam-tape-1/8', 1, 'Foam weather strip, 1/8 in thick, 3 ft'), ('cord-2mm', 1, 'Black cord, 2 mm, 2 ft'))
        maxw = 2 * (bay / 2 - .5) - 2 * (2 * .125 + .04) - .8
        tip = B(-1, 1, BK - 20, BK, HI - 5, HI); ahead = bb(tip)[2] - bb(turned(tip, (1, 0, 0), (0, PV[0], 0), T1))[2]
        bolt = max(vol(shift(sl, hx, 0, 0).intersect(turned(cyl('x', (ql[0], ql[1]), 3.1, hx - 3, hx - .2), (1, 0, 0), (0, PV[0], 0), a))) for a in range(T0, T1 + 1, 4))
        fr = min(bb(w)[2] for n, w, c in s.pose(1.))
        z = s.finish(steps=(0., .29, .6, 1.), front=round(WALL - .25 - fr / I, 2), numbers=dict(tilt_down_deg=T1, tilt_up_deg=-T0, widest_display_in=round(maxw, 1), tallest_display_in=round((HI - 12 - 9 - zt) / I, 1),
            shortest_display_in=round((52 + 4 - 9 - zt) / I, 1), deepest_display_in=round((DP - A125 - 14 - 20) / I, 1), top_edge_moves_forward_in=round(ahead / I, 2), stand_in_in=[16, 6.5, 2.6]),
            tests=dict(lock_bolt_stays_in_arc=bolt < 1e-3, faces_down_at_end=ahead > 20))
        sizes[str(bay)] = z
    catalog(slug, 'Departure board frame', 'A tilting cradle for a split-flap display, with ends that slide to fit its width, height and depth.', 'The next train is always the sofa.',
            '5052 aluminum, 1/8 in, on a 1 in T-slot bar', 'laser cut, bent, spray painted at home; stops, knobs and sign printed', sizes,
            NOTE + 'The drawing shows a made-up display 16 x 6.5 x 2.6 in. Measure yours, and weigh it, before you buy anything. '
            'The bar fits between the posts with a corner bracket above and below each end. Slide the two sides along the bar until each is about 3/8 in from the display, which leaves room for the lock nuts. The yellow stops hold its bottom front edge, and the clips hold its top. '
            'It tips 20 degrees down for a high spot and 8 degrees up for a low one. Tighten both knobs. Line the metal with foam tape. The display must have a hard edge of about 1/4 in all round, and its cable needs a gap at the back. The sign hangs from the bar on cord. Change color for the last 1.4 mm to get the letters. Plastic share: 70 to 80%.',
            'Check both knobs and all four stops before you let go of the display. The holding strength is not known.', fit='bolt-on')


# ---------- 3 mail slots ----------
def mail_slots():
    slug = 'mail-slots'; PITCH = 5.9
    s = Size(slug, posts=[one_post(-50, 480)])
    HB, HF, D = 112, 62, 45; HL = 127
    sh, fl, nb = fold([(0, HB), (0, 0), (-D, 0), (-D, HF)][::-1], A09, 'YZ', -HL, HL)
    # the scoop lets a thumb and a hex key in
    sc = B(-34, 34, -D - 5, -D + 6, 20, 80).edges('|Y and <Z').fillet(16)
    sh = sh.cut(sc)
    zs = [36, 98]
    for z in zs: sh = sh.cut(cyl('y', (0, z), 3.56, -10, 5))
    for x in (-1, 1): sh = sh.cut(cyl('z', (x * (HL - 13), -D / 2), 2.3, -2, 5))
    s_at = [[0, 0, 0], [0, 0, PITCH], [0, 0, 2 * PITCH]]
    s.add('pocket', sh, 'al5052-0.09', '#e9e4d8', at=s_at, blank=(2 * HL, fl), bends=2)
    # end cap: old country mailbox seen from the end
    cy, r = -D / 2, D / 2 + 5
    out = slab([(cy - r, -5), (cy + r, -5), (cy + r, 100), (cy - r, 100)], 'YZ', HL - 4, HL + 6).union(cyl('x', (cy, 100), r, HL - 4, HL + 6))
    cap = out.edges('|X and <Z').fillet(4)
    g, _, _ = fold([(.35, HB + 1), (.35, -.35), (-D - .35, -.35), (-D - .35, HF + 1)][::-1], A09 + .7, 'YZ', HL - 5, HL + .3, r=A09 - .35)
    cap = cap.cut(g).union(B(HL - 20, HL - 3, cy - 9, cy + 9, -12, -.35).edges('|X and <Z').fillet(4)).union(B(HL - 5, HL + 6, cy - 9, cy + 9, -12, -5))
    cap = cap.cut(cyl('z', (HL - 13, cy), 1.65, -10.5, 1))
    capL = cap.mirror('YZ')
    # pressed panel lines on the outside, as on the tin ones
    pv = (cy + 2, 66); X = HL + 6; RR = 12.5
    a_up, a_dn = 72, 185                                       # arm angle in the y, z plane: 90 = straight up, 180 = forward
    T = a_dn - a_up; pa = 250                                  # stop screw sits at pa, seen from the pivot
    def pol(a, rr): return (pv[0] + rr * math.cos(math.radians(a)), pv[1] + rr * math.sin(math.radians(a)))
    capR = cap.cut(cyl('x', pv, 1.65, X - 9, X + 1)).cut(cyl('x', pol(pa, RR), 1.65, X - 9, X + 1))
    s.add('end-left', capL, 'print-petg', '#3f6f8f', at=s_at, fill=.5); s.add('end-right', capR, 'print-petg', '#3f6f8f', at=s_at, fill=.5)
    # flag, drawn with its arm straight up, then leaned back to the up stop. The panel faces the room when up, the ceiling when down
    y, z = pv; f0, f1 = X + .4, X + 4.4; off = 90 - a_up
    fl_ = cyl('x', pv, 18, f0, f1).union(B(f0, f1, y - 5, y + 5, z, z + 76))
    fl_ = fl_.union(slab([(f0, z + 46), (f0 + 34, z + 46), (f0 + 26, z + 61), (f0 + 34, z + 76), (f0, z + 76)], 'XZ', y - 5, y - 2))
    rng = [pa - T + off + (T * k / 8) for k in range(9)]
    gr = cyl('x', pv, RR + 2.3, f0 - 1, f1 + 1).cut(cyl('x', pv, RR - 2.3, f0 - 2, f1 + 2)).intersect(slab([pv] + [pol(a, 40) for a in rng], 'YZ', f0 - 1, f1 + 1))
    for a in (rng[0], rng[-1]): gr = gr.union(cyl('x', pol(a, RR), 2.3, f0 - 1, f1 + 1))
    fl_ = fl_.cut(gr).cut(cyl('x', pv, 2.25, f0 - 1, f1 + 1))
    flag = turned(fl_, (1, 0, 0), (0, y, z), -off)
    mv = {'axis': [1, 0, 0], 'about': [0, round(y / I, 4), round(z / I, 4)], 'from': 0, 'to': T}
    s.add('flag', flag, 'print-petg', '#d8322a', fill=1, moves=mv)
    stop = cyl('x', pol(pa, RR), 2, f0, f1); stop_hit = max(vol(stop.intersect(turned(flag, (1, 0, 0), (0, y, z), T * k / 6))) for k in range(7))
    # the copies: turn about their own pivots, so each is its own line in the file list
    for k in (1, 2):
        m2 = dict(mv, about=[0, mv['about'][1], round(z / I + PITCH * k, 4)])
        s.add(f'flag-{k + 1}', shift(flag, 0, 0, k * PITCH * I), 'print-petg', '#d8322a', fill=1, moves=m2, file=f'{slug}-flag-{k + 1}')
    lt = []
    for k, (w, c) in enumerate((('NOW', '#d8322a'), ('SOON', '#e0a51b'), ('NOPE', '#6d7580'))):
        q = B(-112, -42, -D - 2.4, -D, 22, 48).edges('|Y').fillet(3)
        s.add('label-' + w.lower(), shift(q, 0, 0, k * PITCH * I), 'print-petg', c, fill=.8)
        lt.append(words(w, 15, 1.4, -77, -D - 2.4, 35 + k * PITCH * I))
    s.add('label-letters', cq.Workplane(obj=cq.Compound.makeCompound([q for w in lt for q in w.solids().vals()])), 'print-petg', '#f7f4ec', fill=1, many=True)
    def cg(w): c = cq.Shape.centerOfMass(w.val()) if hasattr(cq.Shape, 'centerOfMass') else w.val().Center(); return c
    up, dn = cg(flag).y - y, cg(turned(flag, (1, 0, 0), (0, y, z), a_dn - a_up)).y - y
    hw(s, (B38, 6), ('screw-m4x10-pan', 6, 'M4 x 10 mm pan head screw for plastic'), ('screw-m4x12-pan', 6, 'M4 x 12 mm pan head screw for plastic, for the flags'), ('washer-m4', 6, 'M4 washer'), ('tape-foam-double-sided', 3, 'Double-sided foam tape, about 1 x 2 in'))
    z_ = s.finish(steps=(0., .33, .66, 1.), numbers=dict(inside_width_in=round(2 * (HL - 4) / I, 2), envelope_in=9.5, inside_depth_in=round((D - 2 * A09) / I, 2), flag_turn_deg=a_dn - a_up,
                  flag_weight_behind_pivot_mm=round(up, 1), flag_weight_ahead_of_pivot_mm=round(-dn, 1)),
                  tests=dict(flag_clears_stop_screw=stop_hit < 1e-3, flag_stays_up=up > 3, flag_stays_down=dn < -5, envelope_fits=2 * (HL - 4) / I > 9.6, bolts_reach_slot=front_bolts(sh, zs)))
    catalog(slug, 'Mail sorter', 'Three letter pockets with red mailbox flags that flip up and stay up.', 'Now, soon, nope.',
            '5052 aluminum, 0.09 in, with printed ends', 'laser cut, 2 bends, spray painted at home; ends, flags and labels printed', {'one': z_},
            NOTE + 'Three pockets on one post, each bolted to the front slot with two bolts. A business envelope, 9 1/2 in long, lies flat in each. Reach the lower bolt with a hex key through the thumb scoop. '
            'The flags need no spring. Up, each leans 18 degrees past upright and faces the room. Flip it forward and it lies flat, out of sight, held by its own weight. A stop screw runs in a curved slot in the flag. Leave both flag screws loose enough to turn. '
            'The ends slide onto the metal and one screw locks each. Print them with the outside face down, and the flags with the arm flat and the panel standing up. Change color for the last 1.4 mm of the labels to get the letters. Plastic share: ends 50%, labels 80%, flags solid.')


# ---------- 4 umbrella stand ----------
def umbrella():
    slug = 'umbrella-drip'; Z = -560.
    s = Size(slug, posts=[one_post(Z - 60, 160)])
    D, X3 = 98, 82
    cloud, fl, _ = fold([(0, 82), (0, 0), (-D, 0), (-D, 92)][::-1], A09, 'YZ', -135, 135)
    # front outline: a cloud. back flange: narrow, near the post
    puffs = [(-112, 14, 23), (-78, 36, 30), (-28, 52, 38), (30, 44, 34), (76, 32, 30), (112, 14, 23)]
    out = uni([cyl('y', (x, z), r, -D - 5, -D + 12) for x, z, r in puffs] + [B(-135, 135, -D - 5, -D + 12, -1, 14)])
    keep = out.union(B(-135, 135, -D + 12, -9, -5, 6)).union(B(-60, 60, -9, 1, -5, 82).edges('|Y and >Z').fillet(14))
    cloud = cloud.intersect(keep)
    for x in (-X3, 0, X3): cloud = cloud.cut(cyl('z', (x, -49), 35, -5, 10))
    zs = [17, 69]
    for z in zs: cloud = cloud.cut(cyl('y', (0, z), 3.56, -10, 5))
    # sleepy face
    def arcslot(cx, cz, r, a0, a1, w):
        g = cyl('y', (cx, cz), r + w / 2, -D - 5, -D + 5).cut(cyl('y', (cx, cz), r - w / 2, -D - 6, -D + 6))
        n = 6; f = [(cx, cz)] + [(cx + 60 * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cz + 60 * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
        g = g.intersect(slab(f, 'XZ', -D - 6, -D + 6))
        for a in (a0, a1): g = g.union(cyl('y', (cx + r * math.cos(math.radians(a)), cz + r * math.sin(math.radians(a))), w / 2, -D - 5, -D + 5))
        return g
    for c in ((-24, 52, 8, 200, 340, 3.6), (20, 52, 8, 200, 340, 3.6), (-2, 38, 9, 215, 325, 3.6)): cloud = cloud.cut(arcslot(*c))
    s.add('cloud', cloud, 'al5052-0.09', '#f4f6f8', blank=(270, fl), bends=2)
    tw = 126
    sf, f2, _ = fold([(0, 82), (0, 0), (-131, 0), (-131, 7.5)][::-1], A09, 'YZ', -tw, tw)
    sf = sf.intersect(B(-60, 60, -9, 1, -5, 82).edges('|Y and >Z').fillet(14).union(B(-tw, tw, -140, -9, -5, 20)))
    for z in zs: sf = sf.cut(cyl('y', (0, z), 3.56, -10, 5))
    for x in (-80, 0, 80): sf = sf.cut(B(x - 24, x + 24, -100, -36, -5, 5).edges('|Z').fillet(20))
    s.add('shelf', shift(sf, 0, 0, Z), 'al5052-0.09', '#2f6f8f', blank=(2 * tw, f2), bends=2)
    # the pond: pull-out tray
    z0 = Z + A09 + .2; y0, y1 = -127.5, -4.5; H = 42
    y0 = -131 + A09 + 1
    tr = B(-122, 122, y0, y1, 0, H).edges('|Z').fillet(12).faces('<Z').edges().chamfer(1.8)
    tr = tr.cut(B(-119.6, 119.6, y0 + 2.4, y1 - 2.4, 2.4, H + 1).edges('|Z').fillet(9.6))
    # wavy top at the front, a low spout at one corner
    wv = [(-130, H + 1)] + [(x, H - 3 + 3 * math.cos(x / 122 * math.pi * 5)) for x in range(-122, 123, 6)] + [(130, H + 1), (130, H + 9), (-130, H + 9)]
    tr = tr.cut(slab(wv, 'XZ', y0 - 1, y0 + 14))
    grip = B(-30, 30, y0 - 11, y0 + 1, 27, 31).edges('|Z and <Y').fillet(8).union(slab([(y0 + .5, 16), (y0 - 10.9, 27.1), (y0 + .5, 27.1)], 'YZ', -22, 22))
    tr = tr.union(grip)
    dx, dy = 41, -101
    for a in (55, 125, 235, 305):                            # reeds that keep the duck in its corner
        tr = tr.union(cyl('z', (dx + 26 * math.cos(math.radians(a)), dy + 19.5 * math.sin(math.radians(a))), 2, 2, H - 4))
    s.add('pond', shift(tr, 0, 0, z0), 'print-petg', '#58a9c9', fill=1, moves={'slide': [0, -5.2, .35]})
    s.p[-1]['moves'] = None; s.p[-1]['f'].pop('moves')
    # lily pads carry the tips above the water
    PH = 16; pads = []
    for x in (-X3, 0, X3):
        q = cyl('z', (x, -45), 28, PH, PH + 4).cut(cyl('z', (x, -45), 9, PH + 1.6, PH + 5)).cut(slab([(x, -45 - 11), (x - 9, -80), (x + 9, -80)], 'XY', PH - 1, PH + 5))
        for a in (0, 60, 120, 180): q = q.cut(cyl('z', (x + 18 * math.cos(math.radians(a)), -45 + 18 * math.sin(math.radians(a))), 3, PH - 1, PH + 5))
        for a in (30, 150, 235, 305): q = q.union(cyl('z', (x + 24 * math.cos(math.radians(a)), -45 + 24 * math.sin(math.radians(a))), 2.6, 2.6, PH + .5))
        pads.append(q)
    pad = uni(pads + [B(-X3 + 20, -20, -40, -30, PH, PH + 4), B(20, X3 - 20, -40, -30, PH, PH + 4)])
    s.add('lily-pads', shift(pad, 0, 0, z0), 'print-petg', '#4f9a4a', fill=.9)
    # the duck: hollow, floats, rises with the water
    a, b, c = 20, 16.5, 11.5
    def egg(k, a, b, c, cz):
        return cq.Workplane(obj=cq.Workplane('XY').sphere(1).val().transformGeometry(cq.Matrix([[a, 0, 0, 0], [0, b, 0, 0], [0, 0, c, cz], [0, 0, 0, 1]])))
    hull = egg(0, a, b, c, 8.5)
    body = hull.intersect(B(-50, 50, -50, 50, 0, 50))
    tail = slab([(-10, 12), (-23, 20), (-12, 19)], 'XZ', -4, 4)
    head = ball((8, 0, 24.5), 8.2)
    duck = body.union(tail).union(head).union(cyl('z', (7, 0), 6.5, 14, 24))
    inner = egg(0, a - 1.4, b - 1.4, c - 1.4, 8.5).intersect(B(-50, 50, -50, 50, 3.4, 50)).union(cyl('z', (7, 0), 5, 12, 24)).union(ball((8, 0, 24.5), 6.8).cut(B(14, 30, -9, 9, 0, 50)))
    duck = duck.cut(inner)
    beak = cyl('x', (0, 23), 2, 15.5, 19).union(cq.Workplane('XY').ellipse(4, 3.6).extrude(2.4).translate((19.6, 0, 21.8)))
    duck = duck.cut(cyl('x', (0, 23), 2.1, 15.4, 20)).cut(B(15.4, 23, -4, 4, 21.7, 24.3))
    for y in (-1, 1): duck = duck.union(ball((12.2, y * 6, 27), 1.5))
    g = vol(duck) / 1000 * 1.27
    # waterline by search
    full = duck.union(inner)
    lo, hi = 0., 20.
    for _ in range(12):
        m = (lo + hi) / 2
        if vol(full.intersect(B(-50, 50, -50, 50, -1, m))) / 1000 < g: lo = m
        else: hi = m
    draft = hi; under = full.intersect(B(-50, 50, -50, 50, -1, draft)); V = vol(under)
    sec = full.intersect(B(-50, 50, -50, 50, draft - .1, draft)); sb = bb(sec)
    Iw = math.pi / 4 * (sb[1] - sb[0]) / 2 * ((sb[3] - sb[2]) / 2) ** 3
    GM = under.val().Center().z + Iw / V - duck.val().Center().z
    # facing right and turned a little to the front
    dk = duck.rotate((0, 0, 0), (0, 0, 1), 0); bk = beak
    pos = (dx, dy, z0 + 2.6)
    maxw = H - 8; rise = maxw - 2.4 - draft
    s.add('duck', shift(dk, *pos), 'print-petg', '#f6cf2f', fill=1, moves={'slide': [0, 0, round(rise / I, 3)]})
    s.add('beak', shift(bk, *pos), 'print-petg', '#ec7a1c', fill=1, moves={'slide': [0, 0, round(rise / I, 3)]})
    hw(s, (B38, 4), ('edge-trim-3/32', 1, 'Rubber edge trim for 3/32 in sheet, 3 ft, for the three holes'))
    out_ok = all(vol(shift(tr, 0, -k * 26, z0 + 8.2).intersect(shift(sf, 0, 0, Z).union(s.posts[0]))) < 1e-3 for k in range(6))
    area = vol(tr.union(B(-119, 119, y0 + 3, y1 - 3, 3, 4)).intersect(B(-119, 119, y0 + 3, y1 - 3, 3, 4)))
    fl_ok = GM > 1
    z_ = s.finish(steps=(0., .5, 1.), numbers=dict(hole_in=round(70 / I, 2), hole_above_tray_in=round((-Z) / I, 1), water_when_duck_at_top_cups=round(area * (maxw - 2.4) / 1000 / 236.6, 1), duck_grams=round(g, 1),
                  duck_draft_mm=round(draft, 1), duck_starts_to_float_at_mm=round(draft, 1), duck_rise_mm=round(rise, 1), duck_stability_gm_mm=round(GM, 1), duck_head_above_wall_mm=round(2.6 + 32.7 + rise - (H - 6), 1)),
                  tests=dict(duck_floats_upright=fl_ok, tray_lifts_and_slides_out=out_ok, bolts_reach_slot=front_bolts(cloud, zs)))
    catalog(slug, 'Rain cloud umbrella stand', 'A sleepy cloud holds three umbrellas over a pull-out pond that catches the drips.', 'When the duck looks at you, empty the pond.',
            '5052 aluminum, 0.09 in, with a printed tray', 'laser cut, 2 bends each, spray painted at home; pond, lily pads and duck printed', {'one': z_},
            NOTE + 'Bolts to the front slot of one post, two bolts for the cloud and two for the shelf, 22 in below. Each umbrella stands with its tip in a lily pad, above the water. '
            f'The duck is hollow and floats. As water rises it lifts, up to {rise / I:.1f} in, until its head shows well over the front wall. Then lift the pond over the lip and slide it out. '
            'For full-length umbrellas closed to about 2 1/2 in. Short folding ones will fall through. Print the pond with four walls so it does not weep, fill it once in a sink to test it, and print the duck standing up with no gaps. Reach the lower cloud bolt with the short end of a hex key. Plastic share: solid, lily pads 90%.')


# ---------- 5 shoe swing ----------
def shoe_swing():
    slug = 'shoe-swing'; s = Size(slug, posts=[one_post(-240, 420)])
    X = 133.; HY, HZ = -54., 25.; L = 285.; SL, UP = -38., 95.
    H = 335.
    pl = B(-X, X, -A125, 0, -5, H)
    ear = [(1, -5), (1, 52), (HY + 6, 42), (HY - 13, HZ + 8), (HY - 13, HZ - 8), (HY + 4, -5)]
    brk = pl.edges('|Y').edges('>Z').fillet(10).cut(B(-X - 1, -X + 9, -5, 1, -6, 56)).cut(B(X - 9, X + 1, -5, 1, -6, 56))
    for k in (1, -1):
        c, fe, _ = fold([(X, HY - 13), (X, 0), (X - 25, 0)][::-1], A125, 'XY', -5, 52)
        c = c.intersect(slab(ear, 'YZ', -200, 200))
        brk = brk.union(c if k > 0 else c.mirror('YZ'))
    # the portal: legs, top beam, A braces and a middle strip on the post
    for k in (1, -1):
        brk = brk.cut(slab([(k * 20, 75), (k * 20, 292), (k * 62, 292)], 'XZ', -9, 9).edges('|Y').fillet(5))
        brk = brk.cut(slab([(k * 113, 78), (k * 113, 292), (k * 82, 292), (k * 41, 78)], 'XZ', -9, 9).edges('|Y').fillet(5))
        brk = brk.cut(cyl('y', (k * 122, 312), 2.6, -9, 9))
        brk = brk.cut(cyl('x', (HY, HZ), 3.56, *sorted((k * (X - 9), k * (X + 9)))))
    zs = [18, 312]
    for z in zs: brk = brk.cut(cyl('y', (0, z), 3.56, -9, 9))
    brk = brk.cut(words('SHOES', 1, 1, 0, 0, -999)) if False else brk
    s.add('frame', brk, 'al5052-0.125', '#2c5f8a', blank=(2 * X + 2 * (fe - 25), H + 5), bends=2)
    # deck, drawn level: hinge at u = 0, toe at u = L (forward = -y)
    W = 127.; fz = HZ - 11
    ysec, fw, _ = fold([(-W, fz + 24), (-W, fz), (W, fz), (W, fz + 24)], A09, 'XZ', HY - L, HY + 9)
    lip, fl, _ = fold([(HY - L, fz + 30), (HY - L, fz), (HY - L + 40, fz)], A09, 'YZ', -W + 9, W - 9)
    dk = ysec.cut(B(-W - 1, W + 1, HY - L - 1, HY - L + 7, fz - 1, fz + 40)).union(lip)
    # taper the side walls, keep the hinge and the rope hole
    ru = 215.
    side = slab([(HY + 10, fz - 1), (HY + 10, fz + 24), (HY - 60, fz + 18), (HY - ru, fz + 24), (HY - L + 6, fz + 24), (HY - L - 1, fz + 40), (HY - L - 1, fz - 1)], 'YZ', -200, 200)
    dk = dk.intersect(side)
    for k in (1, -1):
        dk = dk.cut(cyl('x', (HY, HZ), 3.56, *sorted((k * (W - 9), k * (W + 9))))).cut(cyl('x', (HY - ru, fz + 15), 2.6, *sorted((k * (W - 9), k * (W + 9)))))
    # a pair of shoe prints, cut as tread bars
    def sole(k):
        o = [(6, -262), (24, -254), (34, -228), (33, -196), (24, -160), (20, -120), (24, -88), (20, -60), (4, -50), (-14, -58), (-20, -86), (-18, -124), (-24, -160), (-32, -196), (-30, -230), (-16, -254)]
        return slab([(k * (62 + x * 1.0 if k > 0 else 62 + x), y + HY + 26) for x, y in o], 'XY', fz - 1, fz + 6, True)
    for k in (1, -1):
        so = sole(k); cut = []
        for y in (-248, -231, -214, -197, -180, -163): cut.append(slab([(k * 62 - 40, y), (k * 62, y - 6), (k * 62 + 40, y), (k * 62 + 40, y + 9), (k * 62, y + 3), (k * 62 - 40, y + 9)], 'XY', fz - 2, fz + 7))
        for y in (-108, -92, -76, -60): cut.append(B(k * 62 - 40, k * 62 + 40, y, y + 8, fz - 2, fz + 7))
        for q in cut: dk = dk.cut(shift(q, 0, HY + 24, 0).intersect(so))
    ab = (0, HY, HZ)
    down = turned(dk, (1, 0, 0), ab, -SL)                     # + turn about x drops the front
    mv = {'axis': [1, 0, 0], 'about': [0, round(HY / I, 4), round(HZ / I, 4)], 'from': 0, 'to': -(UP - SL)}
    s.add('deck', down, 'al5052-0.09', '#e8dfc8', blank=(fw, L + 9 + fl - 40), bends=3, moves=mv)
    p = turned(cyl('x', (HY - ru, fz + 15), 1, 0, 1), (1, 0, 0), ab, -SL); c = p.val().Center(); a0, a1 = (-A125 / 2, 312.), (c.y, c.z)
    rl = math.hypot(a1[0] - a0[0], a1[1] - a0[1])
    rope = cq.Workplane(cq.Plane(origin=(0, 0, 0), xDir=(1, 0, 0), normal=(0, a1[0] - a0[0], a1[1] - a0[1]))).circle(2).extrude(rl - 9).translate((121, a0[0] - 5, a0[1] - 7))
    for k in (1, -1):
        s.add('rope' + ('' if k > 0 else '-left'), rope if k > 0 else rope.mirror('YZ'), 'bought', '#d9b36c', file=slug + '-rope' + ('' if k > 0 else '-left'))
    bu = B(-8, 8, -A125 - 6, -A125, 300, 308)
    lean = 0
    for d in range(0, 80):                                     # how far past upright it goes before the lip meets a 1/4 in bumper
        w = turned(dk, (1, 0, 0), ab, -(90 + d / 4))
        if bb(w)[3] > -A125 - 6.3: break
        lean = d / 4
    # weight of the folded deck relative to the hinge, + = toward the wall
    s.p[1]['moves']['to'] = s.p[1]['f']['moves']['to'] = -(90 + lean - SL)
    top = turned(dk, (1, 0, 0), ab, -(90 + lean)); com = top.val().Center().y - HY
    # deck through its travel, without the ropes
    worst = 0; tr = 0
    for a in (SL, -20, 0, 30, 60, 90, 90 + lean):
        w = turned(dk, (1, 0, 0), ab, -a); worst = max(worst, vol(w.intersect(brk)) + vol(w.intersect(s.posts[0]))); tr += 1
    fr = round(WALL - bb(down)[2] / I, 2)
    hw(s, (B38, 2), ('bolt-1/4-20x3/4-button', 2, '1/4-20 x 3/4 in button head bolt, for the hinges'), ('nut-1/4-20-nylon-lock', 2, '1/4-20 nylon lock nut'), ('washer-1/4-nylon-1mm', 6, '1/4 in nylon washer, 0.04 in thick'),
       ('cord-paracord-4mm', 1, 'Paracord, 4 mm, 6 ft'), ('bumper-rubber-1/4', 2, 'Stick-on rubber bumper, 1/4 in tall'))
    # shots and the clash test use the open position; ropes go slack when it folds
    keep = s.p; z_ = s.finish(steps=(None,), front=fr, numbers=dict(deck_positions_tested=tr, deck_overlap_in3=round(worst / I ** 3, 5), open_slope_deg=-SL, leans_past_upright_deg=lean, folded_weight_behind_hinge_mm=round(com, 1),
        folded_depth_in=round(-bb(top)[2] / I, 1), rope_between_holes_in=round(rl / I, 1), deck_inside_width_in=round(2 * (W - A09) / I, 1), deck_length_in=round((L + 9) / I, 1)),
        tests=dict(swing_clear=worst < 1e-3, stays_folded=com > 3, under_tipping_line=fr < 13.95, bolts_reach_slot=front_bolts(brk, zs)))
    if SHOTS:
        for j, v in enumerate(((-.55, -1, .45), (.8, -.75, -.1))): render([('f', brk, '#2c5f8a'), ('d', top, '#e8dfc8'), ('p', s.posts[0], '#b9bec4')], v, Path(SHOTS) / f'{slug}-one-1{j}.png')
    catalog(slug, 'Shoe swing', 'A fold-up seat on ropes that holds one pair of shoes, toes down.', 'Shoes get the good seat.',
            '5052 aluminum, 0.09 and 1/8 in, with cord', 'laser cut, 2 and 3 bends, spray painted at home', {'one': z_},
            NOTE + f'Bolts to the front slot of one post with two bolts. The seat slopes down 38 degrees and hangs from two cords, {rl / I:.1f} in between the holes, knotted on both sides. The toes rest on the front lip and the tread cut-outs let water through. '
            f'Lift the front and the seat folds up, {lean:.0f} degrees past upright, where it leans on two rubber bumpers and stays by its own weight. The cords hang in loops when it is folded. '
            f'For a pair up to {2 * (W - A09) / I:.1f} in wide, side by side. Shoes over about 11 1/2 in long stick out at the heel. Hang each one at least 24 in above the next, and the lowest hinge at least 11 in off the floor. Water drips on whatever is below.',
            'The seat drops when it is let go. Mind fingers at the hinge. For shoes only.')


# ---------- 6 skyline bookends ----------
def skyline():
    slug = 'skyline-bookends'; s = Size(slug)
    U = 3.6                                                    # gap from the shelf's front edge to the foot's back
    DY = 128; T = S075
    # left one: city at x < 0, books at x > 0. Shelf top z = 0, shelf front edge y = 0
    foot, f1, _ = fold([(0, 140), (0, 0), (112, 0)], T, 'XZ', 14, DY)
    hook, f2, _ = fold([(60, T), (-4.2, T), (-4.2, -17), (34, -17)], T, 'YZ', 40, 84)
    far = [(14, -1), (14, 104), (34, 104), (34, 124), (46, 124), (46, 140), (78, 140), (78, 118), (98, 118), (98, 92), (112, 92), (112, 74), (DY, 74), (DY, -1)]
    ft = foot.intersect(slab(far, 'YZ', -1, 200)).union(hook)                # a far-off skyline along the top
    for y, z in ((54, 104), (62, 104), (70, 104), (54, 116), (62, 116), (70, 116), (54, 128), (70, 128), (24, 92), (86, 106), (105, 80), (120, 62)): ft = ft.cut(B(-1, 4, y - 2, y + 2, z - 3, z + 3))
    ft = ft.edges('|Z and >X').fillet(8)
    ft = ft.cut(cyl('z', (62, 18), 4.4, -30, -5))                 # press-in nut
    zs = [44, 88]; yc = 66
    for z in zs: ft = ft.cut(cyl('x', (yc, z), 2.2, -5, 5))
    gap = 9 * I                                                    # shown apart
    def right(w): return shift(w.mirror('YZ'), gap, 0, 0)
    s.add('foot-left', ft, 'steel-0.075', '#30343a', blank=(f1, DY + f2 - 60), bends=3)
    s.add('foot-right', right(ft), 'steel-0.075', '#30343a', blank=(f1, DY + f2 - 60), bends=3)
    X0 = -96.
    def base():
        return B(X0, -.3, 12, 128, 0, 8).edges('|Z').fillet(2)
    def peg(b, x, y): return b.union(B(x - 6, x + 6, y - 6, y + 6, 7, 14))
    def dove(g):                                                   # joint at the outer edge, in plan
        return slab([(X0 + 1, 70 - 9 - g), (X0 - 9 - g, 70 - 14 - g), (X0 - 9 - g, 70 + 14 + g), (X0 + 1, 70 + 9 + g)], 'XY', 0, 8)
    lots = [(-20, 66), (-52, 62), (-81, 66)]
    bl = base().union(dove(0))
    br = base().cut(shift(dove(.3).mirror('YZ'), 2 * X0, 0, -1).union(shift(dove(.3).mirror('YZ'), 2 * X0, 0, 1)))
    for b in (0, 1):
        q = bl if b == 0 else br
        for x, y in lots: q = peg(q, x, y)
        # kerb lines and a crossing
        for y in (18.5,):
            for x in range(-90, -6, 12): q = q.cut(B(x, x + 6, y, y + 2, 7.2, 9))
        if b == 0: bl = q
        else: br = q
    def sock(w, i): x, y = lots[i]; return w.cut(B(x - 6.2, x + 6.2, y - 6.2, y + 6.2, 7, 14.6))
    def win(w, x0, x1, y, z0, z1, nx, nz, d=.8, wx=.55, wz=.55):  # recessed windows on the front face at y
        px, pz = (x1 - x0) / nx, (z1 - z0) / nz
        g = cq.Workplane('XZ', origin=(0, y + d, 0)).pushPoints([(x0 + px * (i + .5), z0 + pz * (j + .5)) for i in range(nx) for j in range(nz)]).rect(px * wx, pz * wz).extrude(d + 1)
        return w.cut(g)
    # stepped tower with a mast
    x, y = lots[0]
    dec = uni([B(x - 17, x + 17, y - 30, y + 30, 8, 92), B(x - 13, x + 13, y - 24, y + 24, 92, 116), B(x - 9, x + 9, y - 17, y + 17, 116, 132), B(x - 5, x + 5, y - 10, y + 10, 132, 140),
               cq.Workplane('XY').rect(9, 9).workplane(offset=20).rect(1.8, 1.8).loft().translate((x, y, 140))])
    for zz in (92, 116, 132):                                    # ribs run up past each step
        pass
    dec = win(dec, x - 15, x + 15, y - 30, 24, 88, 4, 7, wz=.6); dec = win(dec, x - 11, x + 11, y - 24, 95, 114, 3, 2); dec = win(dec, x - 7, x + 7, y - 17, 118, 130, 2, 1)
    dec = dec.cut(cyl('y', (x, 15), 4, y - 32, y - 28.6)).cut(B(x - 4, x + 4, y - 32, y - 28.6, 8, 15))
    for zz in (30, 60): dec = dec
    dec = sock(dec, 0)
    for z in zs: dec = dec.cut(cyl('x', (yc, z), 1.65, -12, 0))
    dec = dec.intersect(B(-200, -.3, -200, 300, 0, 300))
    s.add('tower-stepped', dec, 'print-pla', '#e3b778', fill=.25)
    # brick block with a water tank
    x, y = lots[1]
    tk = B(x - 14, x + 14, y - 32, y + 30, 8, 70).cut(B(x - 12.4, x + 12.4, y - 30.4, y + 28.4, 67, 71))
    tk = win(tk, x - 13, x + 13, y - 32, 22, 64, 3, 4); tk = tk.cut(B(x - 9, x + 9, y - 33, y - 31, 10, 17))
    for dx in (-5, 5):
        for dy in (-5, 5): tk = tk.union(B(x + dx - 1.2, x + dx + 1.2, y - 14 + dy - 1.2, y - 14 + dy + 1.2, 66, 78))
    tk = tk.union(shift(rev([(4, 74), (9, 79), (9, 93), (10, 93), (.6, 101)]), x, y - 14)).union(B(x - 6.2, x + 6.2, y - 20.2, y - 7.8, 72.5, 74.5))
    s.add('block-water-tank', sock(tk, 1), 'print-pla', '#b4533a', fill=.25)
    # row of small houses along the outer edge
    x, y = lots[2]; rh = []
    for k, (h, e) in enumerate(((22, 9), (27, 7), (19, 10), (25, 8))):
        y0 = y - 46 + 23 * k
        rh.append(slab([(x - 12, 8), (x + 11, 8), (x + 11, 8 + h), (x - .5, 8 + h + e), (x - 12, 8 + h)], 'XZ', y0, y0 + 23))
        rh.append(B(x + 4, x + 7.5, y0 + 9, y0 + 13, 8 + h - 2, 8 + h + e + 3))
    rw = uni(rh); rw = win(rw, x - 11, x + 10, y - 46, 17, 29, 2, 1, wz=.6); rw = rw.cut(B(x - 3, x + 2, y - 47, y - 45, 8, 16))
    s.add('row-houses', sock(rw, 2), 'print-pla', '#8fb7a5', fill=.3)
    s.add('street-left', bl, 'print-pla', '#5b6068', fill=.6)
    # right half, drawn as a mirror image then moved over
    x, y = lots[0]
    rt = B(x - 17, x + 17, y - 27, y + 27, 8, 130).edges('|Z').fillet(11)
    rt = rt.cut(slab([(x - 30, 98), (x + 30, 131), (x + 30, 160), (x - 30, 160)], 'XZ', -100, 200))
    for z in range(20, 96, 9): rt = rt.cut(B(x - 30, x + 30, y - 40, y + 40, z, z + 3.6).cut(B(x - 16, x + 16, y - 26, y + 26, z - 1, z + 5).edges('|Z').fillet(10)))
    rt = rt.union(B(x + 16.0, -.3, y - 14, y + 14, 8, 126)) ; rt = sock(rt, 0)
    for z in zs: rt = rt.cut(cyl('x', (yc, z), 1.65, -12, 0))
    s.add('tower-slant', right(rt), 'print-pla', '#5f93b8', fill=.25)
    x, y = lots[1]
    fr = B(x - 14, x + 14, y - 30, y + 28, 8, 20)
    for k in range(4): fr = fr.union(B(x - 14, x + 14, y - 30, y + 28, 31 + 13 * k, 34 + 13 * k))
    for dx in (-11.5, 0, 11.5):
        for dy in (-27.5, -9, 9, 25.5): fr = fr.union(B(x + dx - 1.8, x + dx + 1.8, y + dy - 1.8, y + dy + 1.8, 19, 80 if (dy > 0 or dx < 0) else 73))
    fr = fr.cut(B(x - 4.2, x + 4.2, y - 4.2, y + 4.2, 60, 80)).cut(B(x - 9, x + 9, y - 31, y - 29, 9, 17))
    s.add('block-unfinished', right(sock(fr, 1)), 'print-pla', '#c9c4b8', fill=.5)
    cr = B(x - 3.9, x + 3.9, y - 3.9, y + 3.9, 60.2, 110)
    for z in range(76, 104, 9): cr = cr.cut(cyl('y', (x, z), 2.6, y - 9, y + 9)).cut(cyl('x', (y, z), 2.6, x - 9, x + 9))
    jib = slab([(x + 12, 106), (x + 12, 112), (x + 3, 113), (x, 120), (x - 3, 113), (x - 44, 108.5), (x - 44, 106)], 'XZ', y - 3.9, y + 3.9)
    jib = jib.union(B(x + 5, x + 12, y - 3.9, y + 3.9, 99, 107)).union(B(x - 40, x - 38, y - 3.9, y - 1.9, 94, 107)).union(B(x - 43, x - 35, y - 3.9, y + 1, 90, 95))
    s.add('crane', right(cr.union(jib)), 'print-petg', '#f0b323', fill=.9, lay='x')
    x, y = lots[2]
    lb = B(x - 13, x + 11, y - 44, y + 44, 8, 14).union(B(x - 11, x + 9, y - 38, y + 42, 14, 34)).union(slab([(x - 13, 34), (x + 11, 34), (x + 11, 37), (x - 13, 37)], 'XZ', y - 44, y + 44))
    lb = lb.union(slab([(x - 13, 37), (x + 11, 37), (x - 1, 43)], 'XZ', y - 44, y - 32))
    for dx in (-10, -4, 2, 8): lb = lb.union(cyl('z', (x + dx, y - 41), 1.7, 13, 35))
    lb = lb.cut(B(x - 3.4, x + 1.4, y - 40, y - 37, 14, 25))
    s.add('library', right(sock(lb, 2)), 'print-pla', '#efe6d2', fill=.35)
    cx, cy, cz = x - 1, y + 2, 37.2                                 # a giant cat asleep on the library roof
    cat = uni([cq.Workplane(obj=cq.Workplane('XY').sphere(1).val().transformGeometry(cq.Matrix([[11, 0, 0, cx], [0, 19, 0, cy], [0, 0, 11, cz + 5], [0, 0, 0, 1]]))), ball((cx, cy - 19, cz + 8), 8.6)])
    for k in (-1, 1): cat = cat.union(slab([(cx + k * 7.6, cz + 11), (cx + k * 6.6, cz + 20), (cx + k * 1.6, cz + 15)], 'XZ', cy - 22, cy - 17))
    cat = cat.union(cq.Workplane('XY').ellipse(4, 9).extrude(5).translate((cx - 7, cy - 20, cz))).union(cq.Workplane('XY').ellipse(4, 9).extrude(5).translate((cx + 7, cy - 20, cz)))
    cat = cat.intersect(B(-300, 300, -300, 300, cz, 200))
    fy = cy - 19 - 8.6
    for k in (-1, 1): cat = cat.cut(B(cx + k * 3.4 - 1.7, cx + k * 3.4 + 1.7, fy - 2, fy + 2.3, cz + 9.4, cz + 10.4))
    cat = cat.cut(B(cx - .9, cx + .9, fy - 2, fy + 1.2, cz + 6, cz + 7.4))
    s.add('giant-cat', right(cat), 'print-pla', '#33343a', fill=.4)
    s.add('street-right', right(br), 'print-pla', '#5b6068', fill=.6)
    # swapped over, the outer edges lock together: test that joint
    j = shift(br.mirror('YZ'), 2 * X0, 0, 0); jo = vol(j.intersect(bl))
    pull = vol(shift(j, -1.5, 0, 0).intersect(bl))
    # clamp against our shelf: 3/16 in and 0.09 in decks
    deck = B(-300, 500, 0, 200, -.188 * I, 0); dh = vol(deck.intersect(ft.union(bl)))
    hw(s, ('nut-press-1/4-20-0.075', 2, '1/4-20 press-in (self-clinching) steel nut for 0.075 in sheet. The cutting shop can fit it'), ('screw-thumb-1/4-20x3/4', 2, '1/4-20 x 3/4 in thumb screw'),
       ('screw-m4x10-pan', 4, 'M4 x 10 mm low head screw for plastic'), ('pad-felt-3/8', 2, 'Stick-on felt dot, 3/8 in'))
    d = round((17 - T - .188 * I) / I, 2)
    z_ = s.finish(front=round(WALL + 8.33 - .25 + 5 / I + .05, 2), numbers=dict(shown_apart_in=9, joint_overlap_in3=round(jo / I ** 3, 6), joint_pull_blocked_in3=round(pull / I ** 3, 4), shelf_overlap_in3=round(dh / I ** 3, 6), clamp_room_under_3_16_shelf_in=d),
                  tests=dict(halves_lock=jo < 1e-3 and pull > 5, clears_shelf=dh < 1e-3), size=None)
    catalog(slug, 'Skyline bookends', 'A pair of little city blocks that clamp to the front edge of a shelf and hold up books.', 'Beware of the cat.',
            'Mild steel, 0.075 in, with printed buildings', 'laser cut, 3 bends, zinc plated; ten printed pieces', {'one': z_},
            NOTE + 'The steel foot goes under the first book and hooks over the front edge of the shelf. A thumb screw from below locks it, so the bookend cannot slide. It suits our two-way shelf and other plain shelves from 0.09 to 3/16 in thick with a flat front edge and no lip. '
            'Swap the two over and their outer streets lock together with a dovetail. The two halves become one city, standing between two rows of books. The tall towers screw to the steel with two screws each. The rest push onto square pegs. '
            'The city is made up. The wall distance is for the two-way shelf. The drawing shows them 9 in apart. Print the crane on its back. Plastic share: towers and blocks 25 to 50%, streets 60%, crane 90%.', 'Small parts. Not for young children.', fit='as-is')


# ---------- 7 post toppers ----------
SOCK = 14.8
def topper_base():
    c = 12.7
    b = cyl('z', (0, c), 22, 0, 8).edges('>Z').chamfer(1.5)
    for a in (0, 90, 270):
        leg = B(-2.95, 2.95, c - 12.7, c - 5.3, -20, .5).edges('<Z').chamfer(.8)
        b = b.union(leg.rotate((0, c, 0), (0, c, 1), a))
    sk = B(-10, 10, 2 * c + .4, 2 * c + 5.2, -26, .5).edges('|Y and <Z').fillet(6)
    b = b.union(sk).cut(B(-6.05, 6.05, c - 6.05, c + 6.05, 0, 9)).cut(cyl('y', (0, -14), 3.56, 2 * c - 1, 2 * c + 9))
    key = B(-5.95, 5.95, c - 5.95, c + 5.95, .1, 22).edges('>Z or <Z').chamfer(.6)
    return b, key


def socket(w): return w.cut(B(-6.15, 6.15, -6.15, 6.15, -1, SOCK))


def rocket():
    prof = [(9.5, 30), (12.4, 38), (15.2, 50), (16.4, 63), (15.6, 77), (12.9, 90), (10.6, 97)]
    def r(z):
        import numpy as np
        return float(np.interp(z, [p[1] for p in prof], [p[0] for p in prof]))
    smoke = uni([cyl('z', (0, 0), 14, 0, 12)] + [ball((14.2 * math.cos(k * math.pi / 4), 14.2 * math.sin(k * math.pi / 4), 3.5 + (k % 2) * 2), 7.6) for k in range(8)]
                + [ball((8 * math.cos(k * math.pi / 2.5 + .3), 8 * math.sin(k * math.pi / 2.5 + .3), 12), 6) for k in range(5)]).intersect(cyl('z', (0, 0), 40, 0, 17))
    smoke = socket(smoke.union(cyl('z', (0, 0), 4, 14.5, 40)))
    pts = []
    for k in range(48):
        a = k * math.pi / 24; q = 7.4 + 1.2 * math.cos(6 * a); pts.append((q * math.cos(a), q * math.sin(a)))
    flame = cq.Workplane('XY').spline(pts, periodic=True).close().extrude(12.6).translate((0, 0, 17.2)).cut(cyl('z', (0, 0), 4.3, 10, 40))
    body = rev(prof, True).cut(cyl('z', (0, 0), 4.3, 29, 41)).cut(cyl('z', (0, 0), 3.2, 88, 98)).cut(cyl('y', (0, 66), 7.3, -30, -11))
    ring = B(-60, 60, -60, 60, 78, 79.4).cut(rev([(r(78) - .7, 77), (r(79.4) - .7, 80.4)])); body = body.cut(ring)
    collar = rev([(r(z) + 2.2, z) for z in (31, 36, 41, 46, 50)]).cut(rev([(r(z) + .35, z) for z in (29.9, 34, 38, 42, 46, 50, 51)]))
    fin = slab([(11, 32), (22, 19), (27, 17.2), (27, 25), (22, 42), (15.8, 51), (13, 51)], 'XZ', -1.8, 1.8)
    fins = uni([fin.rotate((0, 0, 0), (0, 0, 1), 45 + 90 * k) for k in range(4)]).cut(rev([(r(z) + .35, z) for z in (30, 34, 38, 42, 46, 50, 55)]).union(rev([(9.9, 16), (9.9, 31)])))
    fins = fins.union(collar)
    nose = rev([(10.6, 97.1), (9.6, 104), (7, 112), (3.4, 119), (1.6, 121.5), (1.2, 122)], True).union(ball((0, 0, 123.5), 3)).union(cyl('z', (0, 0), 3, 89, 98))
    skin = rev([(q + .1, z) for q, z in prof], True)
    f = cyl('y', (0, 66), 9.6, -18.6, -10).edges('<Y').chamfer(1).cut(skin).union(cyl('y', (0, 66), 7.1, -17, -11.2)).cut(cyl('y', (0, 66), 7, -21, -17.6))
    f = f.union(cyl('y', (0, 66), 5.4, -18.4, -17))
    for k in (-1, 1): f = f.cut(cyl('y', (k * 1.9, 67.6), .8, -21, -17.6))
    f = f.cut(cyl('y', (0, 65.6), 3, -21, -17.6).cut(cyl('y', (0, 65.6), 2, -22, -16)).cut(B(-9, 9, -30, 0, 65, 80)))
    return [('smoke', smoke, '#dfe3e6', .4), ('flame', flame, '#f28c28', .6), ('body', body, '#f5f1e6', .3), ('fins', fins, '#d23b2f', .9), ('nose', nose, '#d23b2f', .4), ('window', f, '#2f8fc4', .9)], None


def cactus():
    pot = rev([(15.5, 0), (19.6, 25), (22.5, 25.01), (23, 35)]).cut(cyl('z', (0, 0), 19.2, 31.5, 36)).cut(cyl('z', (0, 0), 7.2, 20, 36))
    for k in (-1, 1): pot = pot.cut(cyl('y', (k * 5.2, 16.5), 1.5, -30, -16.2))
    pot = pot.cut(cyl('y', (0, 13.5), 5, -30, -15.6).cut(cyl('y', (0, 13.5), 3.5, -31, -15)).cut(B(-9, 9, -40, 0, 12.4, 30)))
    pot = socket(pot)
    col = uni([cyl('z', (0, 0), 12.4, 31.7, 106)] + [cyl('z', (11.6 * math.cos(k * math.pi / 5), 11.6 * math.sin(k * math.pi / 5)), 3.1, 31.7, 106) for k in range(10)])
    col = col.intersect(rev([(13.4, 31.7), (14.8, 42), (14.8, 84), (13.2, 93), (9.4, 99.5), (5.5, 102)]))
    def arm(k, z, w, h):
        ln = (w - 7) * math.sqrt(2)                              # rises at 45 degrees, then straight up
        q = cq.Workplane(cq.Plane(origin=(k * 7, 0, z), xDir=(0, 1, 0), normal=(k, 0, 1))).circle(5.8).extrude(ln)
        return q.union(ball((k * w, 0, z + w - 7), 5.95)).union(cyl('z', (k * w, 0), 5.75, z + w - 7, z + h)).union(ball((k * w, 0, z + h), 5.9))
    col = col.union(arm(1, 48, 25, 40)).union(arm(-1, 58, 24, 30)).union(cyl('z', (0, 0), 7, 20.5, 32)).cut(cyl('z', (0, 0), 2.7, 95, 103))
    fl = uni([cyl('z', (6 * math.cos(k * math.pi / 3), 6 * math.sin(k * math.pi / 3)), 4.1, 102, 105.4) for k in range(6)] + [cyl('z', (0, 0), 2.5, 96, 103)])
    fl = fl.union(cyl('z', (0, 0), 5, 102, 105.4)).cut(cyl('z', (0, 0), 3.2, 103.5, 107))
    eye = cyl('z', (0, 0), 3, 103.6, 107).edges('>Z').fillet(1.2)
    return [('pot', pot, '#c96f45', .35), ('plant', col, '#4e9a57', .3), ('flower', fl, '#ef6fa2', 1), ('flower-middle', eye, '#f7cf3d', 1)], None


def lighthouse():
    pts = [(21, 0), (17, 12), (6, 20), (-7, 19), (-18, 13), (-22, 1), (-17, -13), (-5, -21), (9, -19), (19, -10)]
    rock = cq.Workplane('XY').polyline(pts).close().workplane(offset=9).polyline([(x * .93, y * .93) for x, y in pts]).close().loft(ruled=True)
    q2 = [(x * .86 + 1, y * .86) for x, y in pts[::2]]
    rock = rock.union(cq.Workplane('XY').polyline(q2).close().workplane(offset=9.5).polyline([(x * .95, y * .95) for x, y in q2]).close().loft(ruled=True).translate((0, 0, 8.5)))
    for k in range(3): rock = rock.union(B(-4, 4, -19.5 + 1.6 * k, -10, 8, 11.4 + 2.2 * k))
    rock = socket(rock.intersect(cyl('z', (0, 0), 21.9, 0, 18)).union(cyl('z', (0, 0), 4.5, 15, 98)))
    out = [('rock', rock, '#6c7178', .4)]
    def R(z): return 15.4 - (z - 18) * 4.6 / 72
    for k in range(4):
        a, b = 18.1 + 18 * k, 18.1 + 18 * (k + 1) - .1
        w = rev([(R(a), a), (R(b), b)]).cut(cyl('z', (0, 0), 4.8, 0, 120))
        if k == 0: w = w.cut(B(-3.2, 3.2, -30, -13.2, 17, 26).union(cyl('y', (0, 26), 3.2, -30, -13.2)))
        if k == 2: w = w.cut(B(-1.8, 1.8, -30, -10.6, 59, 65).union(cyl('y', (0, 65), 1.8, -30, -10.6)))
        out.append((f'band-{k + 1}', w, ('#f7f4ec', '#d23b2f')[k % 2], .5))
    g = rev([(11, 90.1), (16.5, 93), (16.5, 95)]).cut(cyl('z', (0, 0), 4.8, 80, 120))
    for k in range(12): g = g.union(cyl('z', (15 * math.cos(k * math.pi / 6), 15 * math.sin(k * math.pi / 6)), .9, 94.5, 103))
    g = g.union(cyl('z', (0, 0), 16, 102, 103.8).cut(cyl('z', (0, 0), 14, 100, 105)))
    out.append(('gallery', g, '#30343a', .9))
    lan = cq.Workplane('XY').polygon(8, 20).extrude(17).translate((0, 0, 95.1)).cut(cyl('z', (0, 0), 4.8, 90, 99)).cut(cyl('z', (0, 0), 7, 100, 114))
    for k in range(8): lan = lan.union(cyl('z', (9.4 * math.cos(k * math.pi / 4), 9.4 * math.sin(k * math.pi / 4)), 1.1, 95.1, 112.1))
    out.append(('lamp-room', lan, '#ffe27a', .9))
    out.append(('roof', rev([(13, 112.2), (13, 113.5), (2.4, 122), (1.6, 124)]).union(ball((0, 0, 125), 2.6)).union(cyl('z', (0, 0), 6.7, 109, 113)), '#d23b2f', .4))
    return out, None


def knight():
    base = rev([(21.5, 0), (21.5, 5), (19, 7), (19, 9), (20.5, 11), (19, 13.5), (15, 17), (14, 21), (16.5, 23), (16.5, 26)])
    base = socket(base).cut(B(-9.15, 9.15, -4.15, 4.15, 17.5, 27))
    # horse's head in profile, nose to the left. x, z
    P = [(-13, 26.1), (14.5, 26.1), (17, 38), (18.5, 52), (17.5, 66), (13.5, 78), (7, 87), (3.6, 96), (-1.2, 87.5), (-8, 82), (-15, 72), (-22, 61.5), (-26.5, 54.5), (-25.5, 48.5), (-20.5, 46),
         (-15.5, 49), (-10, 52.8), (-4, 54.2), (-3.5, 50), (-8.5, 42), (-12.5, 34)]
    def layer(i, y0, y1):
        w = cq.Workplane('XZ').polyline(P).close()
        if i: w = cq.Workplane('XZ').polyline(P).close().offset2D(-i, 'intersection')
        return w.extrude(y1 - y0).translate((0, -y0, 0))
    h = layer(0, 0, 5.5).union(layer(1.4, 5.4, 7.4)).union(layer(3, 7.3, 9.4))
    h = h.union(cyl('y', (-1, 62), 9.5, -11.4, -5))                                    # cheek
    h = h.cut(cyl('y', (-9.5, 71.5), 3.4, -13, -7.6)).union(cyl('y', (-9.5, 71.5), 2, -9.4, -5))   # eye
    h = h.cut(cyl('y', (-21, 54.8), 1.4, -13, -4))                                     # nostril
    h = h.cut(slab([(-27, 50.4), (-14, 53), (-14, 54.2), (-27, 51.8)], 'XZ', -13, -3.4))   # mouth
    for k, (x, z) in enumerate(((17, 44), (18.2, 53), (17.4, 62), (14.6, 71), (10.5, 79))):      # mane
        a = math.radians(205 - 6 * k); d = (math.cos(a) * 11, math.sin(a) * 11 + 1)
        h = h.cut(slab([(x + 3, z + 2.6), (x + 3, z), (x + d[0], z + d[1])], 'XZ', -13, -3.2))
    h = h.union(B(-9, 9, -4, 0, 18, 27)).cut(cyl('y', (0, 36), 2.1, -4, 1)).cut(cyl('y', (6, 58), 2.1, -4, 1))
    other = h.mirror('XZ')
    pins = cyl('y', (0, 36), 2, -3.8, 3.8)
    return [('base', base, '#23262b', .4), ('half-black', h, '#23262b', .5), ('half-white', other, '#f5f1e6', .5), ('pin', pins, '#8a8f96', 1, [[0, 0, 0], [6 / I, 0, 22 / I]])], None


def ufo():
    pad = rev([(21.5, 0), (21.5, 5), (17, 5.01), (15, 9), (11, 14), (6, 17.5), (3, 18)], False)
    for k, (x, y) in enumerate(((13, -4), (-10, -9), (-12, 6), (6, 11), (4, -12))): pad = pad.union(cq.Workplane('XY').circle(1.6).workplane(offset=7).circle(.5).loft().translate((x, y, 6.5)))
    pad = socket(pad).cut(cyl('z', (0, 0), 1.6, 14, 19))
    beam = cyl('z', (0, 0), 21, 5.1, 8).cut(cyl('z', (0, 0), 17.3, 4, 9)).union(cyl('z', (0, 0), 11.4, 61, 64).cut(cyl('z', (0, 0), 8.8, 60, 65)))
    st = slab([(17.6, 6), (20.7, 6), (11.3, 62), (8.9, 62)], 'XZ', -1.3, 1.3)
    beam = beam.union(uni([st.rotate((0, 0, 0), (0, 0, 1), -60 + 60 * k) for k in range(6)]))
    stem = cyl('z', (0, 0), 1.5, 14.7, 41)
    cz = 38
    cow = B(-8, 6, -3.6, 3.6, cz, cz + 7.6).edges('|X').fillet(1.8)
    cow = cow.union(B(-12.4, -7, -2.8, 2.8, cz + 4, cz + 10)).union(B(-13.6, -12, -2.2, 2.2, cz + 4, cz + 7)).union(B(-9.6, -8, -5, 5, cz + 7.6, cz + 9.2))
    for k in (-1, 1): cow = cow.union(cyl('z', (-8.8, k * 1.9), .7, cz + 9.5, cz + 12))
    for x, d in ((-6.6, -2.6), (4.6, 2.6)):
        for y in (-2.4, 2.4): cow = cow.union(slab([(x - 1.2, cz + 2), (x + 1.2, cz + 2), (x + d + 1, cz - 5), (x + d - 1, cz - 5)], 'XZ', y - 1.1, y + 1.1))
    cow = cow.union(slab([(5, cz + 6), (5, cz + 4.4), (10, cz + 8.4), (10, cz + 10)], 'XZ', -.7, .7))
    cow = shift(cow, 1.2, 0, -cz).val().scale(.8); cow = shift(cq.Workplane(obj=cow), 0, 0, cz).cut(cyl('z', (0, 0), 1.6, cz - 1, cz + 3.3))
    low = rev([(12, 64.1), (20, 67), (30, 72), (35, 77)]).cut(cyl('z', (0, 0), 6.2, 70, 78))
    up = rev([(35, 77.1), (35, 78.5), (31, 82), (22, 86.5), (15.8, 89), (15.8, 91)]).union(cyl('z', (0, 0), 6, 70.3, 78)).cut(cyl('z', (0, 0), 14.4, 89.5, 92))
    ats = [[27.2 * math.cos(k * math.pi / 4) / I, 27.2 * math.sin(k * math.pi / 4) / I, 0] for k in range(8)]
    for a in ats: up = up.cut(cyl('z', (a[0] * I, a[1] * I), 3.1, 79.9, 90))
    li = cyl('z', (0, 0), 2.9, 80, 86).union(ball((0, 0, 86), 2.9))
    dome = cyl('z', (0, 0), 14.1, 89.6, 96).union(ball((0, 0, 96), 14.1)).cut(cyl('z', (0, 0), 12.8, 80, 96).union(ball((0, 0, 96), 12.8))).intersect(B(-50, 50, -50, 50, 89.6, 200))
    for a in ('x', 'y'): dome = dome.cut(cyl(a, (0, 99.5), 7.6, -30, 30))   # four round windows, so the pilot shows
    al = cyl('z', (0, 0), 6.5, 89.6, 92).union(rev([(5.5, 92), (4, 95.5), (3.6, 97.4)])).union(rev([(3, 95), (6, 98), (7.6, 101.5), (6.6, 104.8), (3.2, 106.4)], True))
    for k in (-1, 1): al = al.cut(cq.Workplane('XZ').ellipse(1.5, 2.3).extrude(12).rotate((0, 0, 0), (0, 1, 0), k * 20).translate((k * 3, -4.9, 101.5)))
    al = al.cut(B(-1.6, 1.6, -12, -4.4, 97.6, 98.3))
    return [('field', pad, '#6cab4e', .4), ('beam', beam, '#ffe27a', 1), ('stem', stem, '#ffe27a', 1), ('cow', cow, '#f7f4ec', 1), ('hull-lower', low, '#9aa3ad', .3), ('hull-upper', up, '#c3cad1', .3),
            ('light', li, '#f28c28', 1, ats), ('dome', dome, '#bfe3f2', 1), ('alien', al, '#7ccf52', .8)], None


def post_toppers():
    slug = 'post-toppers'; b, key = topper_base(); sizes = {}
    for nm, fn in (('rocket', rocket), ('cactus', cactus), ('lighthouse', lighthouse), ('knight', knight), ('ufo', ufo)):
        if ONLY and nm not in ONLY: continue
        s = Size(slug, nm, [one_post(-50, 0)])
        s.add('base', b, 'print-petg', '#30343a', fill=.8, file=f'{slug}-base'); s.add('key', key, 'print-petg', '#30343a', fill=.8, file=f'{slug}-key')
        ps, _ = fn(); tot = 0
        for p in ps:
            w = shift(p[1], 0, 12.7, 8.1); s.add(nm + '-' + p[0], w, 'print-petg' if p[0] in ('beam', 'dome', 'stem', 'lamp-room') else 'print-pla', p[2], fill=p[3], at=p[4] if len(p) > 4 else None)
        hw(s, (B12, 1), *([('glue-ca', 1, 'Super glue, a few drops')]))
        tot = sum(d['f']['grams'] * d['f']['qty'] for d in s.p); top = max(bb(w)[5] for n, w, c in s.pose())
        lg = vol(b.intersect(cyl('y', (0, -14), 3.18, 20, 40))) < 1e-3 and vol(s.posts[0].intersect(cyl('y', (0, -14), 3.18, 25.4 - 8, 26))) < 1e-3
        sizes[nm] = s.finish(numbers=dict(grams_total=round(tot, 1), height_above_post_in=round(top / I, 2), leg_mm=5.9, slot_opening_mm=round(2 * t.SLOT_HALF * I, 2), key_clearance_mm=.4, bolt_into_slot_in=round(.5 - 4.8 / I, 2)), tests=dict(bolt_reaches_slot=lg))
    if len(sizes) < 5: return
    catalog(slug, 'Post toppers', 'Finials for the top of a post: a rocket, a smiling cactus, a lighthouse, a chess knight or a flying saucer.', 'Every post needs a hat.',
            'Printed PLA and PETG', '3D printed in colors, glued or pushed together', sizes,
            NOTE + 'The black base drops three legs into the slots of a cut post end and one bolt holds it to the back slot. Turn it so the bolt faces any free slot. The figure stands on a loose square key, so you can lift it off and swap it for another. '
            'The slot shape in our drawings is approximate. Print one base and try it on a real offcut first; sand the legs if they are tight. The legs need the top 1 in of three slots empty. '
            'Print the base upside down. The knight is two flat halves, one black and one white. Print the lamp room in glow-in-the-dark plastic. The saucer dome has four open windows so you can see the pilot. Print the dome with supports inside, and the beam and stem slowly. Plastic share: 30 to 50% for big pieces, up to solid for small ones.',
            'Small parts. Not for young children. The figures are loose on their keys, so keep them where nothing will knock them onto someone below.')


# ---------- 8 slot signals ----------
def slot_signals():
    slug = 'slot-signals'; s = Size(slug, posts=[one_post(-20, 480)])
    G = -.8                                                     # felt under each face
    # key: flat print, square shank through the slot, wide foot behind the lips
    c = 4.4
    key = B(-c / 2, c / 2, G - 4.8, 2.7, -c / 2, c / 2).union(B(-6.8, 6.8, 2.7, 4.2, -c / 2, c / 2)).intersect(cyl('y', (0, 0), 7.1, -10, 10))
    key = key.edges('>Y and |Z').chamfer(.4)
    def tok(w): return w.cut(B(-c / 2 - .1, c / 2 + .1, G - 5, G + 1, -c / 2 - .1, c / 2 + .1))
    TH = 6.4; y0, y1 = G - TH, G
    def disc(r=15.5): return cyl('y', (0, 0), r, y0, y1).edges('<Y').chamfer(1)
    items = []
    # snail that climbs the post
    sn = slab([(-24, -12), (17, -12), (23, -5), (23, 7), (17, 9), (12, 3), (10, -4), (-6, -5), (-16, -8)], 'XZ', y0 + 2, y1).union(cyl('y', (-3, 3), 14.5, y0, y1))
    for r0, r1, a in ((11.6, 10, 0), (7.4, 5.8, 0)): sn = sn.cut(cyl('y', (-3, 3), r0, y0 - 1, y0 + 1.2).cut(cyl('y', (-3, 3), r1, y0 - 2, y0 + 2)))
    sn = sn.cut(B(-3.8, -2.2, y0 - 1, y0 + 1.2, 8, 15.4))
    for x in (15, 21): sn = sn.union(stadium((x, 6), (x + 2.5, 16), 2.4, y0 + 2, y1)).union(cyl('y', (x + 2.5, 16.5), 2.4, y0 + 1, y1))
    sn = sn.cut(B(14, 21, y0, y0 + 3, -3.6, -2.4))
    items.append(('snail', sn, '#c47a3a'))
    # flag on a stub of pole. Slide it up when something needs doing
    fl = slab([(-10, -17), (-5, -17), (-5, -1), (40, -1), (31, 9.5), (40, 20), (-5, 20), (-10, 20)], 'XZ', y0, y1).union(cyl('y', (-7.5, 21), 4, y0, y1)).union(cyl('y', (0, 0), 8, y0, y1))
    items.append(('flag', fl, '#d8322a'))
    bn = slab([(-11, 7), (-8.5, -16), (8.5, -16), (11, 7)], 'XZ', y0, y1).union(B(-13.5, 13.5, y0, y1, 9, 12.5)).union(B(-11, 11, y0 + 1.6, y1, 6, 10)).union(B(-4, 4, y0, y1, 12, 15.5))
    for x in (-5, 0, 5): bn = bn.cut(B(x - .8, x + .8, y0 - 1, y0 + 1.2, -12, 3))
    items.append(('bin', bn, '#4f7d5a'))
    dr = cyl('y', (0, -3.5), 12, y0, y1).union(slab([(-11.1, 1), (0, 22), (11.1, 1)], 'XZ', y0, y1)).edges('<Y').chamfer(.8)
    dr = dr.cut(cyl('y', (0, -3.5), 8, y0 - 1, y0 + 1.2).cut(cyl('y', (0, -3.5), 6, y0 - 2, y0 + 2)).intersect(B(0, 20, -20, 20, -20, -3.5)))
    items.append(('drop', dr, '#3f8fc9'))
    pw = disc().cut(cq.Workplane('XZ').ellipse(6, 4.8).extrude(6).translate((0, y0 + 1.2, -4)))
    for x, z in ((-8, 2), (-3, 6.6), (3, 6.6), (8, 2)): pw = pw.cut(cyl('y', (x, z), 2.1, y0 - 1, y0 + 1.2))
    items.append(('paw', pw, '#e0a51b'))
    for ch in 'MTWFS':
        items.append(('day-' + ch.lower(), disc(12.5), '#f3eee2'))
    zs = dict(snail=440, flag=60, bin=100, drop=145, paw=185); days = {'m': [400], 't': [370, 310], 'w': [340], 'f': [280], 's': [250, 220]}
    zs = dict(snail=430, flag=52, bin=95, drop=135, paw=178)
    allz = []
    for nm, w, col in items:
        z = [zs[nm]] if nm in zs else days[nm[-1]]; allz += z
        s.add(nm, tok(w), 'print-petg', col, at=[[0, 0, round(q / I, 4)] for q in z], fill=.9)
    lt = [words(ch, 15, 1.2, 0, y0, q) for ch in 'MTWFS' for q in days[ch.lower()]]
    s.add('day-letters', cq.Workplane(obj=cq.Compound.makeCompound([q for w in lt for q in w.solids().vals()])), 'print-petg', '#23262b', fill=1, many=True)
    s.add('key', key, 'print-petg', '#30343a', at=[[0, 0, round(q / I, 4)] for q in sorted(allz)], fill=1, lay='x')
    # put in turned a quarter, push home, turn back
    P = one_post(-20, 20); wst = 0
    for a in (0, 15, 30, 45, 60, 75, 90): wst = max(wst, vol(turned(key, (0, 1, 0), (0, 0, 0), a).intersect(P)))
    ins = max(vol(shift(turned(key, (0, 1, 0), (0, 0, 0), 90), 0, -k, 0).intersect(P)) for k in (1, 2, 3, 4))
    hold = vol(shift(key, 0, -1.2, 0).intersect(P))
    hw(s, ('pad-felt-3/4', 12, 'Stick-on felt pad, 3/4 in, 1 mm thick, with a hole punched in the middle'), ('glue-ca', 1, 'Super glue, a few drops'))
    z_ = s.finish(numbers=dict(key_shank_mm=c, slot_opening_mm=round(2 * t.SLOT_HALF * I, 2), key_foot_mm=13.6, slot_inside_mm=round(2 * .292 * I, 2), quarter_turn_overlap_in3=round(wst / I ** 3, 6), pull_out_blocked_in3=round(hold / I ** 3, 5)),
                  tests=dict(goes_in=ins < 1e-3, turns_freely=wst < 1e-3, holds_in_slot=hold > 1))
    catalog(slug, 'Slot signals', 'Little flags, days and a snail that clip into a post slot and slide up and down as reminders.', 'Follow that snail.',
            'Printed PETG', '3D printed', {'one': z_},
            NOTE + 'Goes in the front slot of one post, anywhere along it, with no tools. Hold a piece sideways, push its foot into the slot, and give it a quarter turn. The felt pad behind it gives the grip, so it slides but stays put. '
            'One set: a snail, a flag, a bin, a water drop, a paw and seven days. Slide the snail to today. Raise the flag when something needs doing. Put the paw up when the pet has been fed. '
            'The slot shape in our drawings is approximate. Print one key first and try it on real bar; if it is loose use thicker felt, if tight sand the foot. Print the keys lying flat for strength, then glue them in. Print each letter on its disc by changing color for the last 1.2 mm. Plastic share: 90%, keys solid.',
            'Small parts. Not for young children or pets that chew.')


PARTS = {'key-maze': key_maze, 'split-flap-frame': split_flap, 'mail-slots': mail_slots, 'umbrella-drip': umbrella, 'shoe-swing': shoe_swing, 'skyline-bookends': skyline, 'post-toppers': post_toppers, 'slot-signals': slot_signals}
ONLY = None
if __name__ == '__main__':
    a = sys.argv[1:]
    if '--shots' in a: i = a.index('--shots'); SHOTS = a[i + 1]; a = a[:i] + a[i + 2:]
    ONLY = [x for x in a if x not in PARTS]                    # e.g. "post-toppers ufo" tries one finial and leaves the catalog alone
    for k in [x for x in a if x in PARTS] or PARTS: PARTS[k]()
