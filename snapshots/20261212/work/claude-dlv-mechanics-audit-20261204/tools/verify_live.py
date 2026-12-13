"""Static check of traits/ancillaries/text on LIVE (Claude, 2026-12-07). Read only.
  python verify_live.py [data dir]"""
import sys, os, re
D = sys.argv[1] if len(sys.argv) > 1 else r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data"
rd = lambda p: re.sub(r'(?m);.*$', '', open(os.path.join(D, p), 'rb').read().decode('latin-1'))
def txt(p):
    s = open(os.path.join(D, 'text', 'english', p), 'rb').read()
    assert s[:2] == b'\xff\xfe', p
    return {m.group(1): m.group(2) for m in re.finditer(r'(?m)^\{([^}]+)\}([^\r\n]*)', s[2:].decode('utf-16-le'))}
c, a = rd('export_descr_character_traits.txt'), rd('export_descr_ancillaries.txt')
V, AT = txt('export_VnVs.txt'), txt('export_ancillaries.txt')
traits = set(re.findall(r'(?m)^\s*Trait\s+(\w+)\s*$', c.split('\nTrigger', 1)[0]))
anyt = set(re.findall(r'(?m)^\s*Trait\s+(\w+)\s*$', c))
ancs = set(re.findall(r'(?m)^Ancillary\s+(\S+)', a))
types = set(re.findall(r'(?m)^\s*Type\s+(\S+)', a))
P = []
# 1 text keys
for src, body, T, name in (('EDCT', c, V, 'export_VnVs'), ('EDAN', a, AT, 'export_ancillaries')):
    miss = sorted({k for k in re.findall(r'(?m)^\s*(?:Description|EffectsDescription|GainMessage|LoseMessage|EpithetDescription)\s+(\S+)', body) if k not in T})
    P.append(('%s keys missing from %s' % (src, name), miss))
# 2 references
trig_c = re.split(r'(?m)^\s*Trigger\s+', c)[1:]
P.append(('EDCT Affects undefined trait', sorted({t for b in trig_c for t in re.findall(r'Affects\s+(\w+)', b) if t not in anyt})))
P.append(('EDCT condition on undefined trait', sorted({t for b in trig_c for t in re.findall(r'\bTrait\s+(\w+)', b) if t not in anyt})))
P.append(('EDCT names an ancillary (parsed before EDAN)', sorted({x for x in re.findall(r'AncillaryExists\s+([\w-]+)', c)})))
trig_a = re.split(r'(?m)^Trigger\s+', a)[1:]
P.append(('EDAN acquires undefined ancillary', sorted({x for b in trig_a for x in re.findall(r'AcquireAncillary\s+(\S+)', b) if x not in ancs})))
P.append(('EDAN AncillaryExists undefined', sorted({x for x in re.findall(r'AncillaryExists\s+([\w-]+)', a) if x not in ancs})))
P.append(('EDAN condition on undefined trait', sorted({t for b in trig_a for t in re.findall(r'\bTrait\s+(\w+)', b) if t not in anyt})))
P.append(('HasAncType with no such Type', sorted({x for x in re.findall(r'HasAncType\s+(\w+)', c + a) if x not in types})))
P.append(('Excluded/AntiTraits undefined', sorted({x for l in re.findall(r'(?m)^\s*AntiTraits\s+(.+)$', c) for x in re.split(r'[,\s]+', l.strip()) if x and x not in anyt})))
imgs = set(re.findall(r'(?m)^\s*Image\s+(\S+)', a))
P.append(('ancillary images missing in ui/ancillaries', sorted(i for i in imgs if not os.path.exists(os.path.join(D, 'ui', 'ancillaries', i)))))
bad = 0
for k, v in P:
    print('%-48s %d %s' % (k, len(v), ' '.join(v[:15]))); bad += bool(v)
# 3 effects text vs real effects, for this thread's keys
M = {'Command': 'Command', 'TroopMorale': 'Morale', 'HitPoints': 'Hit Points', 'Trading': 'Trading', 'Authority': 'Authority', 'Law': 'Law',
     'Piety': 'Piety', 'LocalPopularity': 'Popularity', 'SiegeDefence': 'Siege Defen', 'BattleSurgery': 'Battle Surgery', 'Fertility': 'Fertility',
     'PersonalSecurity': 'Personal Security', 'Unrest': 'Unrest', 'Squalor': 'Squalor', 'TaxCollection': 'Tax', 'PublicSecurity': 'Public Security'}
mine = re.compile(r'^(dlva_|Past_Prime|Greybeard|Frail_With|Ancient_Years|Aching|Crippled|Saddle_Weary|Worn_By|Gouty|Ruined_By|Hale_For|Life_|Retired1|Not_Retired1|Beyond_Battle|Governor1|General1|Steward_C|Chancellor_C|Captain_Of_H|Marshal_C)')
eff = {}
for b in re.finditer(r'(?ms)^\s*(?:Level|Ancillary)\s+\S+(.*?)(?=^\s*Level\s|^\s*Trait\s|^Ancillary\s|^\s*Trigger\s|\Z)', c + '\n' + a):
    ed = re.search(r'EffectsDescription\s+(\S+)', b.group(1))
    if ed: eff[ed.group(1)] = re.findall(r'(?m)^\s*Effect\s+(\S+)\s+(-?\d+)', b.group(1))
mism = []
for k, e in eff.items():
    if not mine.match(k): continue
    t = V.get(k, AT.get(k, ''))
    for n, v in e:
        if n == 'Subterfuge' and v == '9': continue
        if n == 'MovementPoints':
            want = '%d%%' % abs(int(v) * 5)
        elif n in M:
            want = '%s' % abs(int(v));
        else: continue
        if want not in t: mism.append('%s: %s %s not in "%s"' % (k, n, v, t[:90]))
print('effects text mismatches (this thread):', len(mism)); [print('  ' + x) for x in mism]
sys.exit(1 if bad or mism else 0)
