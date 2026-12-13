"""Rebuild every descr_regions `religions { }` line for the 1180 faith map.
usage: python region_faiths.py IN_descr_regions.txt SETTLEMENTS.csv OUT_descr_regions.txt REPORT.csv
SETTLEMENTS.csv: claude-faction-placement tools/audit.py output with region,settlement,sname,lon,lat.
Rules (in order): wrong-zone keys are renamed to the zone's native faith (pagan/heretic in the Americas -> sun or
spirit; pagan in Africa -> african; pagan on the steppe -> tengriism, in Siberia -> spirit; orthodox in Armenia,
Nubia, Ethiopia -> oriental), then local minority/majority targets are blended in (Shia, Ibadi, Oriental,
Nestorian, Jewish, heretic). Every line sums to 100 and lists all keys in descr_religions order.
Regions without a settlement row (orphan entries) only get the new keys at 0.
"""
import sys, re, csv
KEYS = ['catholic', 'orthodox', 'islam', 'pagan', 'heretic', 'judaism', 'shia', 'oriental', 'tengriism', 'spirit',
        'sun', 'protestant', 'african', 'ibadi', 'nestorian']

def box(lo, la, x0, x1, y0, y1): return x0 <= lo <= x1 and y0 <= la <= y1

def zone(lo, la):
    if lo < -25:
        if box(lo, la, -106, -86, 13, 23.5) or box(lo, la, -92, -83, 8, 22): return 'meso'
        if box(lo, la, -82, -63, -35, 6) and not box(lo, la, -70, -63, -12, 6): return 'andes'
        return 'americas'
    if box(lo, la, 42.3, 60, 12, 30): return 'arabia'
    if box(lo, la, 36, 42.3, 8, 15.5): return 'ethiopia'
    if box(lo, la, 29, 35, 15, 22.2): return 'nubia'
    if la < 16.5 and -20 < lo < 52: return 'africa'
    if la < 13 and lo < 52: return 'africa'
    if box(lo, la, -19, -13, 27, 29.5): return 'africa'      # Canaries (Guanche)
    if lo > 55 and la > 55: return 'siberia'
    if lo > 50 and la > 57: return 'siberia'
    if box(lo, la, 47, 53.5, 53, 56.6): return 'volga_bulgaria'
    if box(lo, la, 28, 60, 44, 50.5) or box(lo, la, 44, 50, 42.5, 48) or box(lo, la, 50, 95, 40, 56): return 'steppe'
    if box(lo, la, 27.5, 50, 50.5, 61): return 'rus'
    if box(lo, la, 34.3, 36.6, 36.4, 38.3) or box(lo, la, 40.5, 46.5, 38.4, 41.1): return 'armenia'
    return 'other'

# (name, box x0 x1 y0 y1, {key: target share}) targets are blended: the key is raised to the target, taken
# proportionally from the other faiths except the ones also named in the rule.
LOCAL = [
    ('Bahrain-Qatif-Hasa', (48, 51.5, 24, 27.5), {'shia': 65}),
    ('Kufa-Hilla-Karbala', (43.5, 45.6, 31.4, 33.0), {'shia': 60}),
    ('Baghdad', (44.0, 44.8, 33.0, 33.7), {'shia': 25, 'judaism': 6, 'nestorian': 5}),
    ('Qom-Kashan-Rayy', (50.0, 52.2, 33.5, 35.9), {'shia': 55}),
    ('Alamut-Daylam', (49.0, 51.0, 35.9, 37.6), {'shia': 70}),
    ('Nizari Syria (Masyaf)', (35.9, 36.6, 34.7, 35.4), {'shia': 45}),
    ('Jabal Amil-Tripoli', (35.1, 36.0, 33.0, 34.6), {'shia': 30}),
    ('Aleppo', (36.8, 37.5, 35.9, 36.5), {'shia': 25, 'judaism': 4, 'oriental': 8}),
    ('Zaydi Yemen', (43.0, 45.0, 15.0, 17.8), {'shia': 60}),
    ('Khurasan', (56.0, 64.0, 34.0, 38.0), {'shia': 10}),
    ('Oman', (55.0, 60.5, 20.0, 26.6), {'ibadi': 75}),
    ('Jabal Nafusa', (10.0, 13.5, 31.0, 32.6), {'ibadi': 70}),
    ('Mzab-Ouargla', (2.5, 6.0, 31.5, 33.2), {'ibadi': 75}),
    ('Djerba', (10.6, 11.2, 33.5, 34.0), {'ibadi': 55}),
    ('Zanzibar-Pemba', (39.0, 40.0, -6.5, -4.8), {'ibadi': 10}),
    ('Cilicia', (34.3, 36.6, 36.4, 38.3), {'oriental': 50}),
    ('Armenian highlands', (40.5, 46.5, 38.4, 41.1), {'oriental': 40}),
    ('Egypt', (25.0, 35.0, 22.2, 31.6), {'oriental': 15}),
    ('Upper Mesopotamia', (37.5, 44.5, 35.4, 38.0), {'oriental': 15, 'nestorian': 8}),
    ('Mosul', (42.8, 43.6, 36.0, 36.7), {'nestorian': 12, 'judaism': 4}),
    ('Urmia-Hakkari', (43.5, 46.0, 37.0, 38.6), {'nestorian': 20}),
    ('Fars-Khuzestan', (48.0, 54.0, 29.0, 32.5), {'nestorian': 4, 'judaism': 3}),
    ('Merv-Samarkand', (61.0, 68.0, 37.0, 41.0), {'nestorian': 6}),
    ('Syria-Palestine Christians', (34.2, 36.8, 31.0, 34.6), {'oriental': 6}),
    ('Languedoc', (0.5, 4.5, 42.6, 44.3), {'heretic': 15}),
    ('Lombardy', (8.5, 11.5, 44.6, 46.0), {'heretic': 8}),
    ('Bosnia', (16.0, 19.6, 43.0, 45.2), {'heretic': 20}),
    ('Bogomil Bulgaria-Macedonia', (21.0, 26.0, 41.0, 43.5), {'heretic': 10}),
]
# Named fixes for wrong live majorities (settlement display name -> targets)
NAMED = {'halych': {'orthodox': 85}, 'minsk': {'orthodox': 80}, 'vladimir': {'orthodox': 88}, 'polotsk': {'orthodox': 82},
         'ladoga': {'orthodox': 60}, 'nidaros': {'catholic': 95}, 'vagar': {'catholic': 80}, 'tromsoy': {'catholic': 50},
         'mageroy': {'catholic': 30}, 'turku': {'pagan': 70, 'catholic': 25}, 'moksha': {'pagan': 85},
         'burtas': {'pagan': 85}, 'khlynov': {'pagan': 70}, 'volodymyr': {'orthodox': 90}, 'tarbatu': {'pagan': 75}}
# Jewish communities c.1180 (settlement display or internal name, case-insensitive, word match) -> share
JEWS = {'toledo': 8, 'cordoba': 5, 'seville': 5, 'granada': 6, 'barcelona': 5, 'zaragoza': 5, 'tudela': 6,
        'narbonne': 6, 'montpellier': 4, 'marseille': 4, 'troyes': 3, 'paris': 2, 'rouen': 3, 'mainz': 4,
        'worms': 4, 'speyer': 4, 'cologne': 3, 'koln': 3, 'regensburg': 3, 'prague': 3, 'london': 2, 'york': 2,
        'norwich': 2, 'lincoln': 2, 'rome': 3, 'palermo': 4, 'salerno': 3, 'thessaloniki': 4, 'salonika': 4,
        'constantinople': 3, 'thebes': 4, 'alexandria': 5, 'cairo': 5, 'fustat': 5, 'damascus': 5,
        'jerusalem': 3, 'tiberias': 6, 'tyre': 4, 'acre': 3, 'mosul': 4, 'basra': 4, 'isfahan': 5, 'hamadan': 6,
        'aden': 6, 'sanaa': 5, "sana'a": 5, 'fez': 6, 'tlemcen': 4, 'kairouan': 4, 'tunis': 4, 'marrakesh': 3,
        'kyiv': 2, 'kiev': 2, 'samarkand': 3, 'bukhara': 3, 'herat': 2, 'tabriz': 3}

def parse(line):
    return {a: int(b) for a, b in re.findall(r'(\w+)\s+(\d+)', line.split('{', 1)[1])}

def blend(p, targets):
    fixed = set(targets)
    for k, v in targets.items():
        if p.get(k, 0) >= v: continue
        need = v - p.get(k, 0)
        pool = {o: s for o, s in p.items() if o not in fixed and s > 0}
        tot = sum(pool.values())
        if tot <= 0: continue
        need = min(need, tot)
        for o, s in pool.items(): p[o] = s - need * s / tot
        p[k] = p.get(k, 0) + need
    return p

def normalise(p):
    p = {k: max(0.0, float(p.get(k, 0))) for k in KEYS}
    tot = sum(p.values()) or 1
    raw = {k: v * 100 / tot for k, v in p.items()}
    out = {k: int(v) for k, v in raw.items()}
    rest = 100 - sum(out.values())
    for k in sorted(raw, key=lambda k: raw[k] - out[k], reverse=True)[:rest]: out[k] += 1
    return out

def rename(p, z):
    p = dict(p)
    def mv(src, dst):
        p[dst] = p.get(dst, 0) + p.get(src, 0); p[src] = 0
    if z in ('meso', 'andes'): mv('pagan', 'sun'); mv('heretic', 'sun'); mv('spirit', 'sun') if p.get('sun', 0) else None
    elif z == 'americas': mv('pagan', 'spirit'); mv('heretic', 'spirit'); mv('sun', 'spirit')
    elif z == 'africa': mv('pagan', 'african'); mv('heretic', 'african'); mv('spirit', 'african')
    elif z in ('ethiopia', 'nubia'): mv('orthodox', 'oriental'); mv('catholic', 'oriental'); mv('heretic', 'oriental'); mv('pagan', 'african')
    elif z == 'steppe': mv('pagan', 'tengriism'); mv('heretic', 'tengriism' if p.get('islam', 0) < 50 else 'islam')
    elif z == 'siberia': mv('pagan', 'spirit'); mv('heretic', 'spirit')
    elif z == 'arabia': mv('pagan', 'islam'); mv('heretic', 'islam')
    elif z == 'volga_bulgaria':
        if p.get('islam', 0) < 70: p = blend(p, {'islam': 70})
        mv('orthodox', 'pagan'); mv('heretic', 'pagan')
    elif z == 'rus':
        if p.get('orthodox', 0) > 0 and p.get('pagan', 0) > p.get('orthodox', 0): p = blend(p, {'orthodox': 75})
        mv('islam', 'orthodox') if p.get('islam', 0) <= 20 else None
    elif z == 'armenia': mv('orthodox', 'oriental'); mv('heretic', 'oriental')
    return p

def main(src, scsv, dst, rep):
    rows = list(csv.DictReader(open(scsv, encoding='utf-8')))
    byreg = {r['region']: r for r in rows}
    L = open(src, encoding='utf-8', errors='surrogateescape', newline='').read().split('\n')
    region, out, report, n = None, [], [], 0
    for i, l in enumerate(L):
        s = l.strip()
        if s and not s.startswith(';') and not l[:1].isspace() and not s.startswith('religions'): region = s
        if s.startswith('religions'):
            n += 1
            old = parse(l); p = dict(old)
            r = byreg.get(region)
            z, hits = 'orphan', []
            if r:
                lo, la = float(r['lon']), float(r['lat'])
                z = zone(lo, la); p = rename(p, z)
                for name, (x0, x1, y0, y1), t in LOCAL:
                    if box(lo, la, x0, x1, y0, y1): p = blend(p, t); hits.append(name)
                names = {r.get('sname', '').lower()}   # display names only: internal ids are reused (Minsk = Turku)
                for nm in names:
                    if nm in NAMED: p = blend(p, NAMED[nm]); hits.append('named:' + nm)
                for nm in (names if lo > -25 else ()):
                    for city, v in JEWS.items():
                        if re.search(r'\b%s\b' % re.escape(city), nm.replace('_', ' ')): p = blend(p, {'judaism': v}); hits.append('Jews:' + city); break
            new = normalise(p)
            indent = l[:len(l) - len(l.lstrip())]
            cr = '\r' if l.endswith('\r') else ''
            out.append(indent + 'religions { ' + ' '.join('%s %d' % (k, new[k]) for k in KEYS) + ' }' + cr)
            maj_o = max(old, key=old.get); maj_n = max(new, key=new.get)
            report.append([region, r['sname'] if r else '', z, maj_o, maj_n, ';'.join(hits),
                           ' '.join('%s %d' % (k, v) for k, v in new.items() if v)])
        else:
            out.append(l)
    open(dst, 'w', encoding='utf-8', errors='surrogateescape', newline='').write('\n'.join(out))
    w = csv.writer(open(rep, 'w', newline='', encoding='utf-8'))
    w.writerow(['region', 'settlement', 'zone', 'majority_before', 'majority_after', 'rules', 'shares'])
    w.writerows(report)
    print(n, 'religions lines rewritten')

if __name__ == '__main__': main(*sys.argv[1:5])
