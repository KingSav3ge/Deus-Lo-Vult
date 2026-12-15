"""Audit DLV historic battles against the live DLVA data: factions, unit types and ownership, character names, scripts."""
import os, re, sys, json, collections
S = 'C:/Users/ian_c/Documents/DLVA/Sources/DLV 6.0/DLV 6.0/data/world/maps/battle/custom'
M = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data'
edu = open(M + '/export_descr_unit.txt', encoding='latin-1').read()
own = {}
for blk in re.split(r'(?m)^type\s+', edu)[1:]:
    name = blk.split('\n')[0].strip(); m = re.search(r'(?m)^ownership\s+(.+)$', blk)
    own[name] = {f.strip() for f in m.group(1).split(',')} if m else set()
facs = set(re.findall(r'(?m)^faction\s+(\w+)', open(M + '/descr_sm_factions.txt', encoding='latin-1').read()))
if not facs: facs = set(re.findall(r'"(\w+)"\s*:\s*\{', open(M + '/descr_sm_factions.txt', encoding='latin-1').read()))
names = open(M + '/descr_names.txt', encoding='latin-1').read()
nf = {}
for blk in re.split(r'(?m)^faction:\s*', names)[1:]:
    f = blk.split('\n')[0].strip(); nf[f] = set(re.findall(r'(?m)^\s+(\S+)\s*$', blk))
rep = {}
for b in sorted(os.listdir(S)):
    p = S + '/' + b + '/descr_battle.txt'
    if not os.path.exists(p):
        sub = S + '/' + b + '/' + b + '/descr_battle.txt'
        if os.path.exists(sub): p = sub
        else: continue
    t = open(p, encoding='latin-1').read()
    r = dict(factions={}, missing_units=[], unowned=[], names=[])
    cur = None
    for line in t.split('\n'):
        m = re.match(r'faction\s+(\w+)', line)
        if m: cur = m.group(1); r['factions'][cur] = cur in facs; continue
        m = re.match(r'character\s+([^,]+),', line)
        if m and cur:
            for w in m.group(1).split():
                if w not in nf.get(cur, set()): r['names'].append((cur, w))
        m = re.match(r'unit\s+(.+?)\s+soldiers', line)
        if m and cur:
            u = m.group(1).strip()
            if u not in own: r['missing_units'].append((cur, u))
            elif cur not in own[u] and 'all' not in own[u]: r['unowned'].append((cur, u))
    r['missing_units'] = sorted(set(r['missing_units'])); r['unowned'] = sorted(set(r['unowned'])); r['names'] = sorted(set(r['names']))
    r['files'] = sorted(os.listdir(os.path.dirname(p)))
    rep[b] = r
json.dump(rep, open('battles/audit.json', 'w'), indent=1)
print('factions in DLVA:', len(facs), 'units:', len(own))
for b, r in rep.items():
    print(b, {f: ok for f, ok in r['factions'].items()}, 'missing', len(r['missing_units']), 'unowned', len(r['unowned']), 'names', len(r['names']))
