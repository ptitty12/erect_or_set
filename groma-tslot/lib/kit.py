# SPDX-License-Identifier: CERN-OHL-S-2.0
"""What the December 31 mounts share. Shapes, checks and pictures come from build_new_entry.py (millimetres).
This adds bay posts, a catalog writer with any group, simple strength sums and the command line."""
import json, math, sys
from pathlib import Path
import tslot as t
import build_new_entry as e
from build_new_entry import (B, cyl, rev, ball, shift, uni, vol, bb, slab, stadium, words, fold, bar_x, turned, Size,   # noqa: F401
                             hw, one_post, front_bolts, ROOT, I, WALL, AL, ST, NOTE, cq)

A09, A125, S12, S188 = .09 * I, .125 * I, .12 * I, .188 * I
E_AL, E_ST = 10.1e6, 29e6                       # psi
YIELD = {'al5052': 28000, 'steel': 36000}       # psi, book values for 5052-H32 and A36


def bay_posts(bay, z0, z1):
    """The two posts of a bay, bolt-on frame: front face y = -0.25 in, side slot centre y = +0.25 in. z in mm."""
    return [t.post(s * bay / 2, z0 / I, z1 / I, -.25) for s in (-1, 1)]


def side_bolts_ok(w, bay, zs):
    """A 1/4 in bolt through each end panel at y = +0.25 in passes the hole and the post's side slot."""
    ps, W = bay_posts(bay, min(zs) - 40, max(zs) + 40), (bay - 1.12) * I / 2
    out = []
    for s, p in zip((-1, 1), ps):
        for z in zs:
            a, b = sorted((s * (W - 12), s * (bay / 2 * I - .5 * I + 7)))
            pin = cyl('x', (.25 * I, z), 3.18, a, b)
            seat = cyl('x', (.25 * I, z), 7, *sorted((s * (W - 6), s * W)))
            out.append(vol(w.intersect(pin)) < 1e-3 and vol(p.intersect(pin)) < 1e-3 and vol(w.intersect(seat)) > 20)
    return all(out)


def bending(load_lb, arm_in, width_in, thick_in, metal='al5052'):
    """Root stress of a flat cantilever strip, and its share of yield. thick_in is the depth the load bends."""
    s = load_lb * arm_in * 6 / (width_in * thick_in ** 2)
    return dict(stress_psi=round(s), share_of_yield=round(s / YIELD[metal], 2))


def bolt_pull(load_lb, arm_in, spacing_in):
    """Pull on the top bolt of two, when a load hangs arm_in out from the post face."""
    return round(load_lb * arm_in / spacing_in, 1)


def catalog(slug, name, group, line, tag, material, process, sizes, notes, warning=None, fit='one-post', kind='mount', also_fits=()):
    """kind: 'mount' holds or carries something. 'contraption' is a whole gadget with its own show."""
    d = dict(slug=slug, name=name, group=group, kind=kind, line=line, tag=tag, groma=None, original=True, fit=fit, also_fits=list(also_fits),
             material=material, process=process, changes=['Our own design, not a Groma part.'], warning=warning, notes=notes, sizes=sizes)
    (ROOT / 'catalog' / f'{slug}.json').write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding='utf8')


def main(parts):
    """python -I build_new_<area>.py [--shots FOLDER] [slug ...]"""
    a = sys.argv[1:]
    if '--shots' in a:
        i = a.index('--shots'); e.SHOTS = a[i + 1]; Path(a[i + 1]).mkdir(parents=True, exist_ok=True); a = a[:i] + a[i + 2:]
    for k in a or parts: parts[k]()
