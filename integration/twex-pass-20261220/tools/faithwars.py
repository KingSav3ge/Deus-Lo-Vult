"""Wars, cross-faith share and same-faith wars per preset from raw sim runs.
python3 -I faithwars.py RAWDIR PRESET [PRESET ...]"""
import glob, json, re, statistics as st, sys
txt = open('/home/user/work/final/data/descr_sm_factions.txt', encoding='latin-1').read()
rel, cur = {}, None
for line in txt.splitlines():
    m = re.match(r'\s*faction\s+(\S+)', line)
    if m: cur = m.group(1).rstrip(',')
    m = re.match(r'\s*religion\s+(\S+)', line)
    if m and cur: rel[cur] = m.group(1).rstrip(',')
d = sys.argv[1]
for p in sys.argv[2:]:
    rows = []
    for f in sorted(glob.glob(f'{d}/{p}_s*_t60.json')):
        r = json.load(open(f))
        w = [e for e in r['events'] if e.get('type') == 'war' and e.get('against') in rel and e.get('faction') in rel]
        cross = sum(rel[e['faction']] != rel[e['against']] for e in w)
        rows.append((len(w), cross, len(w) - cross, r['event_counts'].get('peace', 0), r['event_counts'].get('conquest', 0)))
    if rows:
        m = [st.median(c) for c in zip(*rows)]
        print(f'{p:16} wars {m[0]:6} cross {m[1]:6} same {m[2]:6} share {round(m[1]/max(1,m[0]),3):6} peace {m[3]:6} conquest {m[4]:7}  runs {len(rows)}')
