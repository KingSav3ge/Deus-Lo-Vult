"""usage: check_swap.py LIVE_dir NEW_dir  (each with descr_regions.txt and export_descr_buildings.txt)
Shows that only people tags and people effect lines differ, and lists the regions whose regiment changes."""
import re, sys, collections, csv, os
sys.stdout.reconfigure(encoding='utf-8')
L, N = sys.argv[1:3]; rd = lambda d, n: open(os.path.join(d, n), encoding='latin-1', newline='').read()
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
P = list(csv.DictReader(open(os.path.join(D, 'peoples.csv'), encoding='utf-8'))); R = {r['key']: r for r in csv.DictReader(open(os.path.join(D, 'regions.csv'), encoding='utf-8'))}
a, b = rd(L, 'descr_regions.txt').split('\n'), rd(N, 'descr_regions.txt').split('\n'); assert len(a) == len(b)
strip = lambda s: re.sub(r'\brc[gs]_\d+', '#', s); assert all(strip(x) == strip(y) for x, y in zip(a, b)); print('regions: only tags differ, lines changed', sum(x != y for x, y in zip(a, b)))
a, b = rd(L, 'export_descr_buildings.txt').split('\n'), rd(N, 'export_descr_buildings.txt').split('\n'); assert len(a) == len(b)
pat = re.compile(r'^(\s*)[a-z_]+ (?:bonus )?\d+( requires hidden_resource rcg_\d+ and hidden_resource rcs_\d+\s*)$')
ch = [(x, y) for x, y in zip(a, b) if x != y]; assert all(pat.sub(r'\1#\2', x) == pat.sub(r'\1#\2', y) and pat.match(x) for x, y in ch); print('buildings: only effect words differ, lines changed', len(ch))
def tags(t):
    out, cur = {}, None
    for l in t.split('\n'):
        if re.match(r'[^\s;]', l): cur = l.split(';')[0].strip()
        g, s = re.findall(r'\brcg_(\d+)', l), re.findall(r'\brcs_(\d+)', l)
        if g or s: assert len(g) == len(s) == 1 and cur not in out, cur; out[cur] = (int(g[0]) - 1) * 9 + int(s[0]) - 1
    return out
o, n = tags(rd(L, 'descr_regions.txt')), tags(rd(N, 'descr_regions.txt')); print('one tag pair each:', len(n))
unit = {}
for m in re.finditer(r'recruit_pool "([^"]+)"[^\n]*and hidden_resource rcg_(\d+) and hidden_resource rcs_(\d+)', rd(N, 'export_descr_buildings.txt')): unit.setdefault((int(m[2]) - 1) * 9 + int(m[3]) - 1, set()).add(m[1])
u = lambda i: ' + '.join(sorted(unit.get(i, []))) or 'none'
c = collections.Counter(); rows = []
for k in n:
    if o[k] != n[k]:
        x, y = u(o[k]), u(n[k]); c['gains one' if x == 'none' != y else 'loses one' if y == 'none' != x else 'same unit' if x == y else 'other unit'] += 1
        rows.append([k, R[k]['region'], P[o[k]]['key'], P[n[k]]['key'], x, y])
print('people changed', len(rows), dict(c)); print('peoples without a regiment:', [p['key'] for i, p in enumerate(P) if i not in unit])
if len(sys.argv) > 3:
    w = csv.writer(open(sys.argv[3], 'w', newline='', encoding='utf-8'), lineterminator='\n'); w.writerow('key region people_before people_now regiment_before regiment_now'.split()); w.writerows(rows)
