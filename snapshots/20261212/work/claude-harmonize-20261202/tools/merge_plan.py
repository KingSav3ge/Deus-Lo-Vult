"""Plan the region merge: which settlements stay and which fold into a neighbour.
usage: merge_plan.py DATA_DIR INVENTORY.json SECTOR_NPY TARGET OUT_DIR
Rules
 * a region only folds into a land neighbour with the same owner (rebels into rebels), so no faction gains land
 * protected (never folded, may absorb): faction capitals (first settlement in each faction block), settlements with a
   named character, landmark and great-works cities, settlements named in campaign_script/win conditions as settlement
   names, every city or larger, islands with no same-owner neighbour, a faction's last settlement
 * folding order: lowest level first (village, town, large_town), smaller regions first; the keeper is the neighbour
   with the highest level, then the longest shared border; a keeper absorbs at most 3 regions and the merged region
   may not exceed AREA_CAP tiles
 * sweep order centre, east, west, north, south; each sector is cut by the same share so the total hits TARGET"""
import sys, re, json, collections, os
import numpy as np
D, INV, SNPY, TARGET, OUT = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]
os.makedirs(OUT, exist_ok=True)
inv = json.load(open(INV)); E = {e['region']: e for e in inv['entries']}
S = D + '/world/maps/campaign/imperial_campaign/'
st = open(S + 'descr_strat.txt', encoding='latin-1').read()
SECS = sorted(['centre', 'east', 'west', 'north', 'south']); ORDER = ['centre', 'east', 'west', 'north', 'south']
sec = np.load(SNPY)
LV = {'village': 0, 'town': 1, 'large_town': 2, 'city': 3, 'large_city': 4, 'huge_city': 5}
live = [e for e in inv['entries'] if e.get('owner') and e.get('city')]
for e in live:
    x, y = e['city']; e['sector'] = SECS[sec[y, x]]; e['lv'] = LV.get(e['level'], 0)
city_at = {tuple(e['city']): e['region'] for e in live}
prot = collections.defaultdict(list)
# capitals: first settlement per faction block
fac = None; seen = set()
for m in re.finditer(r'^faction\s+(\w+)|^settlement\b[^{]*\{(.*?)^\}', st, re.M | re.S):
    if m.group(1): fac = m.group(1); continue
    rg = re.search(r'^\s*region\s+(\S+)', m.group(2), re.M)
    if rg and fac not in seen and fac != 'slave':
        seen.add(fac); prot[rg.group(1)].append('capital of ' + fac)
for nm, x, y in re.findall(r'^character\s+([^,]+),\s*named character[^\n]*?x\s+(\d+)\s*,\s*y\s+(\d+)', st, re.M):
    r = city_at.get((int(x), int(y)))
    if r: prot[r].append('named character ' + nm.strip())
# landmark / great works cities (display names) via names file
names = {}
for l in open(D + '/text/english/imperial_campaign_regions_and_settlement_names.txt', encoding='utf-16', errors='ignore'):
    m = re.match(r'\{(\S+)\}\s*(.*)', l.strip())
    if m: names[m.group(1)] = m.group(2).strip()
disp = {}
for e in live: disp.setdefault(names.get(e['settlement'], e['settlement']).lower(), []).append(e['region'])
B = D + '/../../../../Documents' if False else None
LM = 'Canterbury;Rome;Santiago de Compostela;Cologne;Aachen;Durham;Pisa;Palermo;Jerusalem;Novgorod;Kiev;Vladimir;Kutaisi;Tur;Faras;Ani;Ras;Thessalonica;Damascus;Cairo;Kairouan;Fez;Marrakesh;Medina;Bukhara;Isfahan;Tus;Tripoli;Kerak;Zaragoza;Prague;Erfurt;Goslar;Aleppo;Alexandria;Athens;Istakhr;Baalbek;Tadmur;Qus;Cahokia;Chichen Itza;London;Constantinople;Baghdad;Mecca;Venice;Paris;Cordoba;Moscow'
GW = 'Seville;Paris;Chartres;Rouen;Reims;Toledo;Granada;Bari;London;Cologne;Florence;Prague;Milan;Frankfurt;Lisbon'
missing = []
for tag, lst in (('landmark', LM), ('great work', GW)):
    for n in lst.split(';'):
        rs = disp.get(n.lower()) or [e['region'] for e in live if e['settlement'].lower() == n.lower().replace(' ', '_')]
        if not rs: missing.append(tag + ':' + n)
        for r in rs: prot[r].append(tag + ' ' + n)
# hidden-resource tags unique to one region (great works use them) -> protect
tagcount = collections.Counter(t.strip() for e in live for t in e['resources'].split(','))
for e in live:
    for t in e['resources'].split(','):
        if tagcount[t.strip()] == 1 and t.strip() not in ('none', ''): prot[e['region']].append('unique tag ' + t.strip())
# settlement names used by scripts
scr = open(S + 'campaign_script.txt', encoding='latin-1').read() + open(S + 'descr_win_conditions.txt', encoding='latin-1').read()
words = set(re.findall(r'\b\w+\b', scr))
for e in live:
    if e['settlement'] in words: prot[e['region']].append('script names settlement')
for e in live:
    if e['lv'] >= 3: prot[e['region']].append('city or larger')
# --- folding
parent = {e['region']: e['region'] for e in live}
def root(r):
    while parent[r] != r: r = parent[r]
    return r
area = {e['region']: e['tiles'] for e in live}
absorbed = collections.defaultdict(list)
owner_count = collections.Counter(e['owner'] for e in live)
AREA_CAP = int(np.percentile([e['tiles'] for e in live], 90) * 2.2)
bysec = collections.defaultdict(list)
for e in live: bysec[e['sector']].append(e)
share = TARGET / len(live)
log = []
for s in ORDER:
    group = bysec[s]; goal = round(len(group) * share); n = len(group)
    cand = sorted([e for e in group if not prot[e['region']]], key=lambda e: (e['lv'], e['tiles']))
    for e in cand:
        if n <= goal: break
        r = e['region']
        if root(r) != r or absorbed[r]: continue          # already merged, or already a keeper of others
        if owner_count[e['owner']] <= 1: continue
        best = None
        for q, border in e.get('adj', {}).items():
            if q not in parent or border < 3: continue
            k = root(q); ke = E[k]
            if k == r or ke.get('owner') != e['owner'] or len(absorbed[k]) >= 3: continue
            if area[k] + area[r] > AREA_CAP: continue
            sc = (LV.get(ke['level'], 0), 1 if prot[k] else 0, border)
            if best is None or sc > best[0]: best = (sc, k)
        if not best: continue
        k = best[1]; parent[r] = k; absorbed[k].append(r); area[k] += area[r]; owner_count[e['owner']] -= 1; n -= 1
        log.append((s, k, r))
    print('%-7s %4d -> %4d (goal %d)' % (s, len(group), n, goal))
keep = [e for e in live if root(e['region']) == e['region']]
plan = {'target': TARGET, 'area_cap': AREA_CAP, 'before': len(live), 'after': len(keep), 'missing_protect_names': missing,
        'merges': [{'sector': s, 'keeper': k, 'absorbed': r} for s, k, r in log],
        'protected': {r: v for r, v in prot.items() if r in parent}}
json.dump(plan, open(OUT + '/PLAN.json', 'w'), indent=1)
with open(OUT + '/kept-merged.csv', 'w', encoding='utf-8') as f:
    f.write('sector,owner,keeper_region,keeper_settlement,keeper_level,absorbed (settlement [region])\n')
    for s in ORDER:
        for e in sorted([e for e in keep if e['sector'] == s], key=lambda e: (e['owner'], e['region'])):
            ab = [x for x in parent if root(x) == e['region'] and x != e['region']]
            f.write('%s,%s,%s,%s,%s,"%s"\n' % (s, e['owner'], e['region'], names.get(e['settlement'], e['settlement']), e['level'],
                    '; '.join('%s [%s]' % (names.get(E[x]['settlement'], E[x]['settlement']), x) for x in ab)))
print('total', len(live), '->', len(keep), '| protected', sum(1 for r in parent if prot[r]), '| missing names', missing)
fc = collections.Counter(e['owner'] for e in keep); fb = collections.Counter(e['owner'] for e in live)
print('big factions', [(f, fb[f], fc[f]) for f, _ in fb.most_common(10)])
