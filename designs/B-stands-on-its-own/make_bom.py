"""Writes bom.csv and the tables on the website's room page, from this design's own cost and build tabs.
Run: python -I make_bom.py PARTS_LIST, where PARTS_LIST is the kernel's list of parts and sizes."""
import csv, html, json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); PAGE = os.path.join(H, '..', '..', 'website', 'site', 'room', 'index.html')
load = lambda n: json.load(open(os.path.join(H, 'project', n), encoding='utf8'))
# grams of filament in each hung piece, as the kernel weighs them with their walls and infill
G = dict(cradle_hand_top=84.5, cradle_hand_palm=61.1, perch_head=141, perch_face=35.9, perch_glasses=2.91, perch_bow_tie=15.7, perch_knot=2.75, hoop_mount=74.5, hoop_rim=138, rest_ledge=99, rest_hook=134, rest_ledge_pad=55, rest_hook_pad=17.5)
cost = load('costs.tab.txt'); v = {'jut': 1.0}
for k, e in cost['let'].items():
    e = re.sub(r'(\w+)\.mass', lambda m: str(G[m[1]] / 1000), e).replace('1 kg', '1.0'); assert re.fullmatch(r'[\w\s.+*/()]+', e), e; v[k] = eval(e, {'__builtins__': {}}, v)
rows = [(r['name'], v[re.search(r'\{(\w+)', r['value'])[1]], r['note']) for r in cost['rows'] if 'value' in r]; assert abs(sum(r[1] for r in rows) - v['total']) < .01
parts = {}
for l in open(sys.argv[1], encoding='utf8'):
    m = re.match(r'(\w+)\.part (\d+) (\{.*\})', l)
    if m: parts[m[1]] = (int(m[2]), eval(m[3], {'__builtins__': {}}))
long = lambda s: max(float(x) for x in re.findall(r'([\d.]+) in', s))
cuts = {}
for k, what in (('post', 'Post'), ('bar', 'Bar')):
    for s, n in parts[k][1].items(): cuts[(what, long(s))] = cuts.get((what, long(s)), 0) + n
cuts = sorted(((w, L, n) for (w, L), n in cuts.items()), key=lambda c: -c[1]); assert sum(c[2] for c in cuts) == parts['post'][0] + parts['bar'][0]
NAMES = dict(corner_bracket='Corner bracket, 10 series, one hole a side', corner_plate='Flat 90 degree plate, four holes', corner_gusset='Corner gusset, 10 series, two holes', small_bracket='Small bracket for the desk tops', foot='Leveling foot, M6', tether='Anti-tip tether, with a screw into a stud', steel_shelf='Steel shelf, 36 x 12 in (Tri-Boro S1236)', tv_mount='Fixed TV wall mount, rated for twice the TV', lock_eye='Stainless pad eye, 3 x 1 in', bolt='1/4-20 bolt with slide-in nut, for the made shelves, acrylic, cradle and rest',
    pot_shelf='Pot shelf, bent aluminum', display_shelf='Display shelf, bent aluminum', acrylic_panel='Acrylic panel, 30.6 x 10.5 in', pegboard='Pegboard, 33 x 13 in', conduit='1/2 in conduit, 33 in', cradle_bracket='Guitar cradle bracket, 3/16 in steel', cradle_fork='Guitar cradle fork, 3/16 in steel', hoop_board='Hoop backboard, 1/2 in birch plywood', desk_top='Desk top, 3/4 in plywood', desk_return='Desk return, 3/4 in plywood')
buy = [(n, parts[k][0]) for k, n in NAMES.items()] + [('Plywood sheet, 4 x 8 ft, 3/4 in, for all three desk tops', 1)] + [(b['name'].replace('\u00d7', 'x'), b.get('count', '')) for b in load('build_it.tab.txt')['buy'] if '{' not in b['name'] and 'backboard' not in b.get('note', '')]
printed = sum(n for k, (n, _) in parts.items() if k in G or k in ('bumper', 'end_cap', 'arm_nose', 'saddle', 'rail_cap')); buy.append(('3D printed pieces: caps, bumpers, saddles and the hung pieces', printed))
known = set(NAMES) | set(G) | {'bumper', 'end_cap', 'arm_nose', 'saddle', 'rail_cap', 'post', 'bar'}; assert set(parts) <= known, set(parts) - known
with open(os.path.join(H, 'bom.csv'), 'w', newline='', encoding='utf8') as f:
    w = csv.writer(f, lineterminator='\n'); w.writerow(['Section', 'Item', 'Length (in)', 'Qty', 'Cost ($)', 'Note'])
    for a, L, n in cuts: w.writerow(['Cut list', a + ', 1 in T-slot (EX-1010)', f'{L:g}', n, '', ''])
    for a, n in buy: w.writerow(['Buy and make', a, '', n, '', ''])
    for a, c, n in rows: w.writerow(['Cost', a, '', '', f'{c:.2f}', n])
    w.writerow(['Cost', 'Total, before tax and most freight', '', '', f"{v['total']:.2f}", ''])
E_ = html.escape
def table(head, body, foot=''): return '<table><thead><tr>' + ''.join(f'<th{" class=n" if i else ""}>{h}</th>' for i, h in enumerate(head)) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td{" class=n" if i else ""}>{E_(str(c))}</td>' for i, c in enumerate(r)) + '</tr>' for r in body) + '</tbody>' + foot + '</table>'
s = open(PAGE, encoding='utf8').read()
for tag, t in (('COST', table(('Part of the build', 'Cost'), [(a, f'${c:,.0f}') for a, c, _ in rows], f"<tfoot><tr><td>Total</td><td class=n>${v['total']:,.0f}</td></tr></tfoot>")), ('CUTS', table(('Bar', 'Length', 'Qty'), [(a, f'{L:g} in', n) for a, L, n in cuts])), ('BUY', table(('Item', 'Qty'), buy))):
    s, k = re.subn(f'<!--{tag}-->.*?<!--/{tag}-->', lambda m: f'<!--{tag}-->{t}<!--/{tag}-->', s, flags=re.S); assert k == 1, tag
open(PAGE, 'w', encoding='utf8', newline='\n').write(s); print('total', round(v['total'], 2), 'bars', sum(c[2] for c in cuts), 'feet of bar', round(sum(c[1] * c[2] for c in cuts) / 12, 1), 'buy rows', len(buy))
