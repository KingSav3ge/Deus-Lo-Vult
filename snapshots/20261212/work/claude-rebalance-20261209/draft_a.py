"""Option A draft: split coarse regions (7+ CK3 counties) in two along county clusters; merge adjacent over-fine same-owner pairs."""
import csv, numpy as np
R = {r['region']: r for r in csv.DictReader(open('regions_balance.csv', encoding='utf-8'))}
for r in R.values(): r['ck3'] = int(r['ck3']); r['area'] = int(r['area']); r['lon'] = float(r['lon']); r['lat'] = float(r['lat'])
C = [c for c in csv.DictReader(open('../ck3-reference/ck3_counties_on_dlva_map.csv', encoding='utf-8')) if c['dlva_x']]
AFRICA = lambda r: r['lat'] < 15 or r['region'].startswith('DLVA8_EA_')
old = lambda r: -25 < r['lon'] < 62 and r['lat'] > 12 and not AFRICA(r)
splits = sorted([r for r in R.values() if old(r) and r['ck3'] >= 7 and r['owner'] != 'slave'], key=lambda r: -r['ck3'])
rows = []
for r in splits:
    names = r['counties'].split('|')
    pts = {c['county_name']: (float(c['dlva_x']), float(c['dlva_y'])) for c in C if c['county_name'] in names}
    P = np.array(list(pts.values())); nm = list(pts)
    seat = np.array([float(r['x']), float(r['y'])])
    # 2-means seeded by the seat and the farthest county from it
    far = P[np.argmax(((P - seat) ** 2).sum(1))]; cen = np.array([seat, far])
    for _ in range(20):
        lab = np.argmin(((P[:, None] - cen[None]) ** 2).sum(2), 1)
        cen = np.array([P[lab == i].mean(0) if (lab == i).any() else cen[i] for i in range(2)]); cen[0] = seat
    new = [nm[i] for i in np.where(lab == 1)[0]]
    newseat = min(new, key=lambda n: ((np.array(pts[n]) - cen[1]) ** 2).sum()) if new else ''
    rows.append(['split', r['settlement'], r['owner'], r['ck3'], newseat, ' / '.join(new)])
fine = []
for r in R.values():
    if not old(r) or r['ck3'] > 1 or r['owner'] == 'slave': continue
    for n in r['nbrs'].split('|'):
        q = R.get(n)
        if q and q['owner'] == r['owner'] and q['ck3'] <= 2 and old(q) and r['region'] < q['region'] and r['ck3'] + q['ck3'] <= 3:
            fine.append((r['ck3'] + q['ck3'], r['area'] + q['area'], r, q))
fine.sort(key=lambda t: (t[0], t[1]))
used = set(); merges = []
for s, a, r, q in fine:
    if r['region'] in used or q['region'] in used: continue
    keep, drop = (r, q) if (r['level'], r['ck3']) >= (q['level'], q['ck3']) else (q, r)
    LV = ['village', 'town', 'large_town', 'city', 'large_city', 'huge_city']
    if LV.index(drop['level']) > LV.index(keep['level']): keep, drop = drop, keep
    if LV.index(drop['level']) >= 3: continue          # never fold a city away
    used |= {r['region'], q['region']}
    merges.append(['merge', drop['settlement'], drop['owner'], s, keep['settlement'], f"{drop['level']} into {keep['level']}, area {a}"])
    if len(merges) >= len(rows): break
w = csv.writer(open('draft_a.csv', 'w', newline='', encoding='utf-8'))
w.writerow(['action', 'settlement', 'owner', 'ck3_counties', 'new_seat_or_kept_seat', 'detail']); w.writerows(rows + merges)
print('splits', len(rows), 'merges', len(merges))
for x in rows: print('S', x[1], x[2], x[3], '->', x[4], '|', x[5][:90])
for x in merges: print('M', x[1], '->', x[4], x[2], x[3], x[5])
