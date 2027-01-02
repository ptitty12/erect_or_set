"""Puts the design from the 3D project into the room page's model, in place of the one that is there.

Run: python -I website/tools/room.py EXPORT.json
EXPORT.json is the design's mesh, from the 3D Builds command: model.export with a .json file.
The room itself stays as it is. Standard library only.
"""
import base64, json, math, os, struct, sys
GLB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site', 'room', 'living-room.glb'); OURS = ('frame', 'shelves', 'tops', 'hung')
SHELVES = set('display_shelf pot_shelf arm_nose saddle conduit rail_cap pegboard poly_pegboard steel_shelf'.split()); TOPS = set('desk_top desk_return tv_mount'.split())
METAL = ('#bfc4c8', '#9fa5aa', '#55595d')
# The 3D project colors joints by kind. In the room they are plain metal
PLAIN = {'kit_bracket': '#aeb4b9', 'corner_bracket': '#aeb4b9', 'corner_gusset': '#aeb4b9', 'post_gusset': '#aeb4b9', 'machine_bracket': '#aeb4b9'}
# Left out, as nobody can see them in the room: bolts, what sits inside the slots, and threads inside the bars
HIDDEN = {'bolt', 'end_fastener', 'anchor', 'foot_nut'}
TV = (48.54, 2.91, 27.99)   # Hisense 55A65H, in

raw = open(GLB, 'rb').read(); n = struct.unpack('<I', raw[12:16])[0]; old = json.loads(raw[20:20 + n]); at = 20 + n + 8; data = raw[at:]
d = json.load(open(sys.argv[1], encoding='utf8')); groups = {g: {} for g in OURS}; M = .001
for b in d['bodies']:
    f = b['file'].removesuffix('.part')
    if f in HIDDEN: continue
    where = b['id'].split('#')[1].split('.')[0]
    g = 'shelves' if f in SHELVES else 'tops' if f in TOPS else 'hung' if where == 'extras' else 'frame'
    s = d['shapes'][b['shape']]; m = b['matrix']; un = lambda k, c: struct.unpack(f'<{len(base64.b64decode(s[k])) // 4}{c}', base64.b64decode(s[k]))
    p, i = un('positions', 'f'), un('indices', 'I'); key = PLAIN.get(f, b['color']); P, I, seen = groups[g].setdefault(key, ([], [], {})); ids = []
    for k in range(0, len(p), 3):
        x, y, z = p[k:k + 3]; w = [m[r] * x + m[4 + r] * y + m[8 + r] * z + m[12 + r] for r in range(3)]
        q = (round(w[0] * M, 5), round(w[2] * M, 5), round(-w[1] * M, 5)); j = seen.get(q)   # the page makes its own normals, so points can be shared
        if j is None: j = seen[q] = len(P); P.append(q)
        ids.append(j)
    for k in (3 * t for a, q in zip(s['faces'], b['faces']) if not any(n.endswith('tap') for n in q['features']) for t in range(a['first'], a['first'] + a['count'])):
        t = [ids[a] for a in i[k:k + 3]]
        if len(set(t)) == 3: I.extend(t)
for g in groups.values():   # points that only left-out faces used
    for c, (P, I, _) in g.items():
        used = sorted(set(I)); to = {a: k for k, a in enumerate(used)}; g[c] = ([P[a] for a in used], [to[a] for a in I], {})
mount = [b for b in d['bodies'] if b['file'] == 'tv_mount.part'][0]; s = d['shapes'][mount['shape']]; p = base64.b64decode(s['positions']); p = struct.unpack(f'<{len(p) // 4}f', p); m = mount['matrix']
pts = [[m[r] * p[k] + m[4 + r] * p[k + 1] + m[8 + r] * p[k + 2] + m[12 + r] for r in range(3)] for k in range(0, len(p), 3)]; lo, hi = [min(c) for c in zip(*pts)], [max(c) for c in zip(*pts)]
cx, cz, back = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2, lo[1]; w, t, h = [v * 25.4 for v in TV]
box = [(round(x * M, 5), round(z * M, 5), round(-y * M, 5)) for x in (cx - w / 2, cx + w / 2) for y in (back - t, back) for z in (cz - h / 2, cz + h / 2)]
quads = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]; groups['tops']['#23262b'] = (box, [v for a, b_, c, e in quads for v in (a, c, b_, a, e, c)], {})

# write the room's own meshes again, then ours
new = dict(asset=old['asset'], scene=0, scenes=[{'nodes': []}], nodes=[], meshes=[], materials=old['materials'], accessors=[], bufferViews=[], buffers=[]); out = bytearray(); mats = {m['name']: k for k, m in enumerate(new['materials'])}
def view(blob, target):
    while len(out) % 4: out.append(0)
    new['bufferViews'].append(dict(buffer=0, byteOffset=len(out), byteLength=len(blob), target=target)); out.extend(blob); return len(new['bufferViews']) - 1
def carry(a, target):
    a = dict(old['accessors'][a]); v = old['bufferViews'][a['bufferView']]; size = {5126: 4, 5125: 4, 5123: 2, 5121: 1}[a['componentType']] * {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]; assert v.get('byteStride', size) == size
    o = v.get('byteOffset', 0) + a.pop('byteOffset', 0); a['bufferView'] = view(data[o:o + size * a['count']], target); new['accessors'].append(a); return len(new['accessors']) - 1
def node(name, prims): new['meshes'].append({'primitives': prims}); new['nodes'].append({'name': name, 'mesh': len(new['meshes']) - 1}); return len(new['nodes']) - 1
def parent(name, kids, keep={}): new['nodes'].append({**keep, 'name': name, 'children': kids}); new['scenes'][0]['nodes'].append(len(new['nodes']) - 1)
lin = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
def material(c):
    if c not in mats: mats[c] = len(new['materials']); new['materials'].append({'name': c, 'pbrMetallicRoughness': {'baseColorFactor': [lin(int(c[k:k + 2], 16) / 255) for k in (1, 3, 5)] + [1], 'metallicFactor': .1 if c in METAL else 0, 'roughnessFactor': .45 if c in METAL else .85}})
    return mats[c]
for r in old['scenes'][0]['nodes']:
    g = old['nodes'][r]
    if g['name'] in OURS: continue
    kids = []
    for c in g['children']:
        c = old['nodes'][c]; assert set(c) == {'name', 'mesh'}
        kids.append(node(c['name'], [{**p, 'attributes': {k: carry(v, 34962) for k, v in p['attributes'].items()}, 'indices': carry(p['indices'], 34963)} for p in old['meshes'][c['mesh']]['primitives']]))
    parent(g['name'], kids)
for g in OURS:
    kids = []
    for c, (P, I, _) in groups[g].items():
        big = len(P) > 65535; i = view(struct.pack(f'<{len(I)}{"I" if big else "H"}', *I), 34963); p = view(struct.pack(f'<{len(P) * 3}f', *(v for q in P for v in q)), 34962)
        new['accessors'] += [dict(bufferView=p, componentType=5126, count=len(P), type='VEC3', min=[min(c) for c in zip(*P)], max=[max(c) for c in zip(*P)]), dict(bufferView=i, componentType=5125 if big else 5123, count=len(I), type='SCALAR')]
        kids.append(node(f'{g} {c}', [{'attributes': {'POSITION': len(new['accessors']) - 2}, 'indices': len(new['accessors']) - 1, 'material': material(c)}]))
    parent(g, kids)
while len(out) % 4: out.append(0)
new['buffers'] = [{'byteLength': len(out)}]; j = json.dumps(new, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
open(GLB, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(out)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(out), b'BIN\0') + out)
print(len(new['nodes']), 'nodes', round((28 + len(j) + len(out)) / 1e6, 2), 'MB', 'TV', [round(v / 25.4, 1) for v in (cx, back, cz)])
