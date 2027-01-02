"""Carries order-list.csv everywhere else it shows: the 3D project's "What's bought" tab and part names, and the website's room page.

To mark something bought, change its Status in order-list.csv and run:  python -I design/update.py
Status is one of: To buy, Wait, Bought, Arrived, Print.

After a change to the 3D project, export its mesh first (the 3D Builds command: model.export with a .json file) and run:
  python -I design/update.py EXPORT.json
"""
import base64, collections, csv, html, json, os, re, shutil, struct, sys
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(H, 'project'); ROOM = os.path.join(H, '..', 'website', 'site', 'room')
MODEL = os.path.join(H, 'model-parts.json')
read = lambda *p: open(os.path.join(*p), encoding='utf-8-sig').read()
def write(s, *p): open(os.path.join(*p), 'w', encoding='utf8', newline='\n').write(s)

if len(sys.argv) > 1:   # body name: [part file, longest side in inches, grams]
    d = json.load(open(sys.argv[1], encoding='utf8')); long = {}
    for k, s in d['shapes'].items():
        b = base64.b64decode(s['positions']); v = struct.unpack(f'<{len(b) // 4}f', b); long[k] = round(max(max(v[i::3]) - min(v[i::3]) for i in range(3)) / 25.4, 3)
    bolts = {}   # a bolt's drawn size includes its head, so take its length from the assemblies
    for a in os.listdir(P):
        if a.endswith('.asm.txt'):
            for n, args in re.findall(r'use (\w+) = part\("bolt\.part"(.*)\)', read(P, a)): bolts[n] = float((re.search(r'long: ([\d.]+) inch', args) or [0, .375])[1])
    m = {}
    for b in d['bodies']:
        n, f = b['id'].split('#')[1], b['file'].removesuffix('.part')
        m[n] = [f, bolts[re.sub(r'\[\d+\]$', '', n.split('.')[-1])] if f == 'bolt' else long[b['shape']], round(b['grams'], 2)]
    write('{\n' + ',\n'.join(f'{json.dumps(k)}: {json.dumps(v)}' for k, v in m.items()) + '\n}\n', MODEL)
model = json.load(open(MODEL, encoding='utf8')); rows = list(csv.DictReader(read(H, 'order-list.csv').splitlines()))

# which bodies each row covers, checked against its count
SHOW = {'Arrived': '#0b5d2e', 'Bought': '#2e9e4f', 'To buy': '#ff8a00', 'Wait': '#d62839', 'Print': '#1e88e5'}
left, status = dict(model), {}
for r in rows:
    assert r['Status'] in SHOW, r; got = []
    for t in r['In the model'].split():
        t, _, most = t.partition('@'); f, _, size = t.partition(':')
        hit = [n for n, (g, L, _) in left.items() if g == f and (not size or abs(L - float(size)) < .02)][:int(most) if most else None]; assert hit, (r['Item'], t)
        for n in hit: del left[n]; status[n] = r['Status']
        got += hit
    each = {'M6 econ': 1, '1/4-20 x': 0}.get(r['Item'][:8], 1)
    if got and r['Need'] and each and not r['Item'].startswith(('1/4-20', 'Bracket CB', 'Steel angle', 'Sanded', 'M6')): assert len(got) == int(r['Need']), (r['Item'], r['Length (in)'], len(got), r['Need'])
assert not left, sorted({v[0] for v in left.values()})

count = collections.Counter(r['Status'] for r in rows); bars = sum(int(r['Need']) for r in rows if r['Group'] == 'Bars')
SAY = {'Arrived': 'Here, ready to build with.', 'Bought': 'Ordered and paid for, on the way. The 64 bars cannot be changed or returned, so every bar length, thread and counterbore is fixed now.',
       'To buy': 'Nothing holds these up. Shops and counts are on the order list.', 'Wait': 'Each waits for a measurement or a choice. The reason is on the order list.', 'Print': 'Printed at home.'}
tab = {'title': "What's bought", 'about': 'Which parts are bought, still to buy, or waiting', 'show': 'model', 'format': '4.162',
       'headline': f"{count['Bought'] + count['Arrived']} of {sum(v for k, v in count.items() if k != 'Print')} lines bought", 'note': 'Click a row to see those parts. Nuts, washers and screws that are not drawn are on the order list only.', 'look': 'home', 'faint': 'rest',
       'rows': [{'name': {'Print': 'Print at home'}.get(s, s), 'value': '{parts.count} parts', 'parts': [n for n in model if status[n] == s], 'color': c, 'note': SAY[s]} for s, c in SHOW.items() if s in status.values()]}
write(json.dumps(tab, indent=1, ensure_ascii=False), P, 'bought.tab.txt')

# "BOUGHT" on a part's name in the project's own shopping list, once every copy of it is
for f in sorted({v[0] for v in model.values()}):
    s = read(P, f + '.part.txt'); done = all(status[n] in ('Bought', 'Arrived') for n, v in model.items() if v[0] == f)
    t = re.sub(r'designation "(?:BOUGHT: )?', 'designation "' + 'BOUGHT: ' * done, s, count=1)
    if t != s: write(t, P, f + '.part.txt')

# the website's room page
cost = json.loads(read(P, 'costs.tab.txt')); v = {'jut': 1.0}; grams = {f: g for f, _, g in model.values()}; todo = dict(cost['let'])
# grams of filament in each hung piece, as the 3D Builds kernel weighs them with their walls and infill
grams |= dict(cradle_hand_top=84.5, cradle_hand_palm=61.1, perch_head=141, perch_face=35.9, perch_glasses=2.91, perch_bow_tie=15.7, perch_knot=2.75, hoop_mount=74.5, hoop_rim=138, rest_ledge=99, rest_hook=134, rest_ledge_pad=55, rest_hook_pad=17.5)
while todo:
    for k, e in list(todo.items()):
        e = re.sub(r'(\w+)\.mass', lambda m: repr(grams[m[1]] / 1000), e).replace(' kg', ''); assert re.fullmatch(r'[\w\s.+*/()]+', e), e
        try: v[k] = eval(e, {'__builtins__': {}}, v); del todo[k]
        except NameError: pass
money = [(r['name'], v[re.search(r'\{(\w+)', r['value'])[1]]) for r in cost['rows'] if 'value' in r]; assert abs(sum(c for _, c in money) - v['total']) < .01
E_ = lambda s: html.escape(str(s), quote=False)
def table(head, body, foot=''): return '<table><thead><tr>' + ''.join(f'<th{" class=n" if i else ""}>{h}</th>' for i, h in enumerate(head)) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td{" class=n" if i else ""}>{c}</td>' for i, c in enumerate(r)) + '</tr>' for r in body) + '</tbody>' + foot + '</table>'
def item(r): return E_(r['Item']) + (f"<br><small>{E_(r['Note'])}</small>" if r['Note'] else '')
def lines(s): return [(item(r), r['Order'] or '') for r in rows if r['Status'] == s and r['Group'] != 'Bars']
def badge(s): return f'<span class="st" style="--c:{SHOW[s]}">{s}</span>'
parts = ''.join(f'<h3>{badge(s)}</h3>' + table(('Item', 'Order'), lines(s)) for s in ('Arrived', 'Bought', 'To buy', 'Wait') if lines(s))
bar = [r for r in rows if r['Group'] == 'Bars']
new = dict(COST=table(('Part of the build', 'Cost'), [(E_(a), f'${c:,.0f}') for a, c in money], f"<tfoot><tr><td>Total</td><td class=n>${v['total']:,.0f}</td></tr></tfoot>"),
           CUTS=''.join(f'<h3>{badge(s)}</h3>' for s in SHOW if any(r['Status'] == s for r in bar)) + table(('Bar', 'Qty'), [(f"{r['Length (in)']} in<br><small>{E_(r['Note'])}</small>", r['Order']) for r in bar]), BUY=parts)
s = read(ROOM, 'index.html')
for k, t in new.items():
    s, n = re.subn(f'<!--{k}-->.*?<!--/{k}-->', lambda _: f'<!--{k}-->{t}<!--/{k}-->', s, flags=re.S); assert n == 1, k
write(s, ROOM, 'index.html')
for f in ('order-list.csv', 'design.step'): shutil.copy(os.path.join(H, f), ROOM)
print(dict(count), 'bars', bars, 'about $%.0f' % v['total'])
