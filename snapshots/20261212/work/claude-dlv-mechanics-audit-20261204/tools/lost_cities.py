"""List SettlementName references in traits/ancillaries that are not on the live map,
with the internal->display map and merge history. Read only.
  python lost_cities.py <data dir> <out.json>"""
import sys, os, re, json, csv
D = sys.argv[1]
rd = lambda p: open(os.path.join(D, p), 'rb').read().decode('latin-1')
def u16(p):
    b = open(os.path.join(D, p), 'rb').read()
    return b[2:].decode('utf-16-le') if b[:2] == b'\xff\xfe' else b.decode('latin-1')
def strip(t): return '\n'.join(l.split(';')[0].rstrip() for l in t.replace('\r', '').split('\n'))

lines = [l.strip() for l in strip(rd(r'world\maps\base\descr_regions.txt')).split('\n')]
lines = [l for l in lines if l]
# region block: name, settlement, faction, rebels, r g b, resources, farm, religions...
regions, settlements = {}, set()
for i, l in enumerate(lines):
    if re.fullmatch(r'\d+\s+\d+\s+\d+', l) and i >= 4:
        sett = lines[i - 3]
        reg = lines[i - 5] if lines[i - 4].startswith('legion:') else lines[i - 4]
        if re.fullmatch(r'[\w-]+', reg) and re.fullmatch(r'[\w-]+', sett):
            regions[reg] = sett; settlements.add(sett)
names = {}
for m in re.finditer(r'^\{([^}]+)\}([^\r\n]*)', u16(r'text\english\imperial_campaign_regions_and_settlement_names.txt'), re.M):
    names[m.group(1)] = m.group(2).strip()
disp2int = {}
for s in settlements:
    disp2int.setdefault(names.get(s, s).lower(), s)
merged = {}
kp = os.path.join(os.path.dirname(__file__), r'..\..\claude-harmonize-20261202\merge2\kept-merged.csv')
for r in csv.DictReader(open(kp, encoding='utf-8')):
    for part in (r['absorbed (settlement [region])'] or '').split(';'):
        part = part.strip()
        if part:
            merged[part.split('[')[0].strip().lower()] = r['keeper_settlement']

refs = {}
for f in ('export_descr_character_traits.txt', 'export_descr_ancillaries.txt'):
    t = strip(rd(f))
    for m in re.finditer(r'^Trigger\s+(\S+)(.*?)(?=^Trigger\s|\Z)', t, re.M | re.S):
        for v in re.findall(r'SettlementName\s+([\w-]+)', m.group(2)):
            if v not in settlements:
                refs.setdefault(v, []).append((f[7:12], m.group(1)))
out = {}
for v, w in sorted(refs.items()):
    k = v.replace('_', ' ').lower()
    if k in disp2int: res = ('display name', disp2int[k])
    elif k in merged and merged[k].lower() in disp2int: res = ('merged into ' + merged[k], disp2int[merged[k].lower()])
    else: res = None
    out[v] = {'uses': len(w), 'triggers': [x[1] for x in w][:8], 'auto': res}
json.dump({'settlements': len(settlements), 'lost': out}, open(sys.argv[2], 'w'), indent=1)
print('settlements', len(settlements), 'lost', len(out), 'auto', sum(1 for x in out.values() if x['auto']))
for v, x in out.items():
    if not x['auto']: print(' ', v, x['uses'])
with open(os.path.join(os.path.dirname(sys.argv[2]) or '.', 'live_settlements.tsv'), 'w', encoding='utf-8') as f:
    for reg, s in sorted(regions.items()):
        f.write('%s\t%s\t%s\t%s\n' % (reg, names.get(reg, ''), s, names.get(s, s)))
