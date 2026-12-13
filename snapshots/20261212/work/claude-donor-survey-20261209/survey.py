"""Read-only donor survey (12-09): Tsardoms 3.0.15 Balkan roster -> DLVA, and BCBuff 3.0 'data (1)' unit stats vs DLVA.
py -3.13 survey.py  -> tsardoms_mapping.csv, tsardoms_assets.csv, bcbuff_balance.csv, survey.json"""
import os, re, sys, csv, json, glob, statistics as S, collections
HERE = os.path.dirname(os.path.abspath(__file__))
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')
SRC = r'C:\Users\ian_c\Documents\DLVA\Sources'
T = os.path.join(SRC, 'Tsardoms-3.0.15', 'Tsardoms-3.0', 'data')
BC = os.path.join(SRC, 'data (1)', 'data')
sys.path.insert(0, r'C:\Users\ian_c\Documents\DLVA\work\claude-building-art-20261204\tools')
import packreader
rd = lambda p: open(p, 'rb').read().decode('latin-1')

# ---------- EDU parsing
def edu(path):
    out = {}
    for m in re.finditer(r'(?ms)^type\s+([^\r\n]+?)\s*$.*?(?=^type\s|\Z)', rd(path)):
        b = m.group(0); u = m.group(1).strip()
        f = lambda k: (re.search(r'(?m)^%s\s+([^\r\n]*)' % k, b) or [None, ''])[1].split(';')[0].strip()
        pri = [x.strip() for x in f('stat_pri').split(',')]; sec = [x.strip() for x in f('stat_sec').split(',')]
        arm = [x.strip() for x in f('stat_pri_armour').split(',')]; ment = [x.strip() for x in f('stat_mental').split(',')]
        sold = [x.strip() for x in f('soldier').split(',')]; hp = [x.strip() for x in f('stat_health').split(',')]
        cost = [x.strip() for x in f('stat_cost').split(',')]
        num = lambda a, i: float(a[i]) if len(a) > i and re.match(r'^-?[\d.]+$', a[i]) else 0.0
        missile = len(pri) > 2 and pri[2] not in ('no', '')
        melee = sec if missile else pri
        out[u] = {'type': u, 'dict': f('dictionary').split()[0] if f('dictionary') else '', 'cat': f('category'), 'cls': f('class'),
                  'model': sold[0] if sold else '', 'men': int(num(sold, 1)), 'mount': f('mount'),
                  'officers': [x.split(';')[0].strip() for x in re.findall(r'(?m)^officer\s+([^\r\n]+)', b)],
                  'ug': [x.strip() for x in f('armour_ug_models').split(',') if x.strip()],
                  'owners': [x.strip() for x in f('ownership').split(',') if x.strip()],
                  'attrs': f('attributes'), 'missile': pri[2] if missile else '', 'range': num(pri, 3) if missile else 0,
                  'ammo': num(pri, 4) if missile else 0, 'm_atk': num(pri, 0) if missile else 0,
                  'atk': num(melee, 0), 'chg': num(melee, 1), 'wtype': melee[8] if len(melee) > 8 else '',
                  'armour': num(arm, 0), 'skill': num(arm, 1), 'shield': num(arm, 2), 'hp': num(hp, 0),
                  'morale': num(ment, 0), 'cost': num(cost, 1), 'upkeep': num(cost, 2), 'block': b}
    return out
def power(u):   # rough battle value, same shape as roster-parity ability: offence + defence + morale
    off = max(u['atk'], u['m_atk']) + u['chg'] / 2
    dfn = u['armour'] + u['skill'] + u['shield']
    return round(off + dfn + u['morale'] / 2 + (u['hp'] - 1) * 2, 1)
def role(u):
    mount = 'mounted' if u['cat'] == 'cavalry' else 'foot'
    kind = 'missile' if u['missile'] else ('spear' if u['wtype'] in ('spear',) or 'spear' in u['attrs'] else 'melee')
    if 'gunpowder' in u['attrs'] or any(k in u['missile'] for k in ('bullet', 'gun', 'arquebus', 'musket')): kind = 'gunpowder'
    return '%s %s %s' % (u['cat'], mount if u['cat'] in ('infantry', 'cavalry') else '', kind)

LIVE = edu(os.path.join(D, 'export_descr_unit.txt'))
fac = {}; cur = None
for l in open(os.path.join(D, 'descr_sm_factions.txt'), encoding='latin-1'):
    w = l.split(';')[0].split()
    if len(w) > 1 and w[0] == 'faction': cur = w[1].rstrip(','); fac[cur] = None
    elif len(w) > 1 and w[0] == 'culture' and cur and fac[cur] is None: fac[cur] = w[1]
CULT = set(fac.values())
def owners(u):
    o = set()
    for x in u['owners']:
        x = x.rstrip(',')
        o |= {f for f, c in fac.items() if c == x} if x in CULT else {x}
    return o
for u in LIVE.values(): u['own'] = owners(u)

# ---------- 1. Tsardoms
TS = edu(os.path.join(T, 'export_descr_unit.txt'))
MAP = {'hungary': ['hungary'], 'croatia': ['hungary'], 'bosnia': ['bosnia'], 'serbia': ['serbia', 'duklja'], 'shadow_serbia': ['serbia'],
       'albania': ['duklja', 'byzantine_empire'], 'bulgaria': ['bulgaria'], 'wallachia': ['bulgaria', 'cumans'], 'moldova': ['cumans'],
       'byzantium': ['byzantine_empire'], 'kantakouzenos': ['byzantine_empire'], 'achaia': ['byzantine_empire'], 'ragusa': ['duklja']}
NOTE = {'croatia': 'Croatia in personal union with Hungary since 1102', 'wallachia': 'Vlachs: the Asen rising of 1185 (Bulgaria); north of the Danube Cuman land',
        'moldova': 'Cuman land in 1180', 'albania': 'Arbanon: Byzantine/Dukljan sphere in 1180', 'ragusa': 'Ragusa: Byzantine city, Dukljan coast',
        'achaia': 'Frankish Achaia is post-1204; Greek kit only'}
def tmodels():
    t = rd(os.path.join(T, 'unit_models', 'battle_models.modeldb'))
    return t
LATE_KW = ('plate', 'gun', 'arquebus', 'handgun', 'pavise', 'halberd', 'gothic', 'musket', 'zweihander', 'stradiot', 'stradioti')
cands = []
for u in TS.values():
    if u['cat'] in ('ship', 'siege', 'handler') or 'general_unit' in u['attrs'] and 'bodyguard' not in u['type'].lower(): pass
    src = [o for o in u['owners'] if o.rstrip(',') in MAP]
    if not src or u['cat'] in ('ship', 'siege', 'handler'): continue
    if 'mercenary_unit' in u['attrs'] and not any(o in MAP for o in u['owners']): continue
    tgt = sorted({f for o in src for f in MAP[o.rstrip(',')]})
    late = any(k in (u['type'] + ' ' + u['model'] + ' ' + u['missile']).lower() for k in LATE_KW) or role(u).endswith('gunpowder')
    # nearest live unit of the same role among units the targets own
    r = role(u); best = None
    for v in LIVE.values():
        if role(v) != r or not (v['own'] & set(tgt)): continue
        d = abs(power(v) - power(u)) + 3 * abs(v['armour'] - u['armour']) / 3 + abs(v['chg'] - u['chg']) / 2
        if best is None or d < best[0]: best = (d, v)
    if best and best[0] <= 4:
        v = best[1]; shared = sorted(v['own'] - set(tgt) - {'slave'})
        act = 'replace art' if not shared else 'new record (art variant of a shared unit)'
        edu_delta = 0 if not shared else 1
    else:
        v = best[1] if best else None; act = 'new unit'; edu_delta = 1
    if late and act != 'replace art': act += ' (late era, 1350+)'
    cands.append({'tsardoms_unit': u['type'], 'tsardoms_factions': ' '.join(src), 'dlva_factions': ' '.join(tgt),
                  'role': r, 'power': power(u), 'era': 'late' if late else 'early/high',
                  'closest_dlva_unit': v['type'] if v else '', 'closest_power': power(v) if v else '', 'distance': round(best[0], 1) if best else '',
                  'action': act, 'edu_delta': edu_delta, 'model': u['model'], 'mount': u['mount'], 'dict': u['dict'], 'note': '; '.join(NOTE[o.rstrip(',')] for o in src if o.rstrip(',') in NOTE)})
# de-dup: per (dlva faction set, role, closest unit) keep the best-power candidate for 'replace art'; the rest skip
seen = {}
for c in sorted(cands, key=lambda c: -c['power']):
    if c['action'] != 'replace art': continue
    k = (c['dlva_factions'], c['closest_dlva_unit'])
    if k in seen: c['action'] = 'skip (duplicate of %s)' % seen[k]; c['edu_delta'] = 0
    else: seen[k] = c['tsardoms_unit']
# new units: skip close duplicates among themselves (same factions, role, power within 2)
kept = collections.defaultdict(list)
for c in sorted(cands, key=lambda c: -c['power']):
    if not c['action'].startswith('new'): continue
    k = (c['dlva_factions'], c['role'], c['era'])
    if any(abs(c['power'] - p) <= 2 for p, n in kept[k]):
        n = next(n for p, n in kept[k] if abs(c['power'] - p) <= 2)
        c['action'] = 'skip (duplicate of %s)' % n; c['edu_delta'] = 0
    else: kept[k].append((c['power'], c['tsardoms_unit']))

# assets per candidate that is not skipped
class Tok:
    def __init__(s, t, p): s.t, s.p = t, p
    def ws(s):
        while s.p < len(s.t) and s.t[s.p] in ' \t\r\n': s.p += 1
    def num(s):
        s.ws(); m = re.compile(r'-?[\d.]+(?:e-?\d+)?').match(s.t, s.p)
        if not m: raise ValueError('num at %d' % s.p)
        s.p = m.end(); return m.group(0)
    def st(s):
        n = int(s.num())
        if n == 0: return ''
        v = s.t[s.p + 1:s.p + 1 + n]; s.p += 1 + n; return v
def parse_model(t, p):
    k = Tok(t, p); m = {'name': k.st(), 'scale': k.num()}
    m['lods'] = [(k.st(), k.num())[0] for _ in range(int(k.num()))]
    for sec in ('tex', 'att'): m[sec] = [[k.st() for _ in range(4)] for _ in range(int(k.num()))]
    m['mounts'] = []
    for _ in range(int(k.num())):
        ty, s1, s2 = k.st(), k.st(), k.st()
        w1 = [k.st() for _ in range(int(k.num()))]; w2 = [k.st() for _ in range(int(k.num()))]
        m['mounts'].append({'type': ty, 'skel': s1, 'skel2': s2, 'w': w1 + w2})
    k.num(); [k.num() for _ in range(6)]; m['end'] = k.p; return m
def all_models(path):
    t = rd(path); out = {}; bad = 0
    starts = [mm.start() + 1 for mm in re.finditer(r'\n(\d+) (\S+)\s+([\d.]+)\s+(\d+)\s*\r?\n', t) if len(mm.group(2)) == int(mm.group(1))]
    pos = starts[0]
    while pos < len(t) - 2:
        try: md = parse_model(t, pos)
        except Exception:
            nxt = [s for s in starts if s > pos]; bad += 1
            if not nxt: break
            pos = nxt[0]; continue
        out[md['name'].lower()] = md; pos = md['end']
        k = Tok(t, pos); k.ws(); pos = k.p
    return out, bad
TM, tbad = all_models(os.path.join(T, 'unit_models', 'battle_models.modeldb'))
DM, _ = all_models(os.path.join(D, 'unit_models', 'battle_models.modeldb'))
SKEL = {x.lower() for x in re.findall(r'(?m)^\s*type\s+(\S+)', rd(os.path.join(D, 'descr_skeleton.txt')))}
TSKEL_T = rd(os.path.join(T, 'descr_skeleton.txt'))
MOUNTS = {x.strip().lower() for x in re.findall(r'(?m)^type\s+([^\r\n;]+)', rd(os.path.join(D, 'descr_mount.txt')))}
def tfile(p):
    p = p.replace('\\', '/')
    q = p[5:] if p.lower().startswith('data/') else p
    return os.path.exists(os.path.join(T, q)) or os.path.exists(os.path.join(T, q[:-8] + '.dds')) if q.endswith('.texture') else os.path.exists(os.path.join(T, q))
def dhas(p):
    q = p.replace('\\', '/'); q = q[5:] if q.lower().startswith('data/') else q
    return os.path.exists(os.path.join(D, q)) or os.path.exists(os.path.join(G, 'data', q))
assets = []; sizes = 0
cards = {(sub, f.lower(), n.lower()) for sub in ('units', 'unit_info') if os.path.isdir(os.path.join(T, 'ui', sub))
         for f in os.listdir(os.path.join(T, 'ui', sub)) if os.path.isdir(os.path.join(T, 'ui', sub, f))
         for n in os.listdir(os.path.join(T, 'ui', sub, f))}
for c in cands:
    if c['action'].startswith('skip'): continue
    u = TS[c['tsardoms_unit']]
    ms = [u['model']] + u['officers'] + u['ug']
    need_m, need_f, miss_skel, missing = [], set(), set(), []
    for mn in dict.fromkeys(ms):
        md = TM.get(mn.lower())
        if not md: missing.append('model %s not in Tsardoms modeldb' % mn); continue
        if mn.lower() not in DM: need_m.append(mn)
        for p in md['lods'] + [e[1] for e in md['tex']] + [e[2] for e in md['tex']] + [x for e in md['att'] for x in e[1:3]]:
            if p and not dhas(p):
                if tfile(p): need_f.add(p)
                else: missing.append('file not in Tsardoms either: %s' % p)
        for x in md['mounts']:
            for s in [x['skel'], x['skel2']] + x['w']:
                if s and s.lower() not in SKEL: miss_skel.add(s)
    for f in need_f:
        q = f[5:] if f.lower().startswith('data/') else f
        for cand in (os.path.join(T, q), os.path.join(T, q[:-8] + '.dds') if q.endswith('.texture') else ''):
            if cand and os.path.exists(cand): sizes += os.path.getsize(cand); break
    tf = [o.rstrip(',') for o in u['owners'] if o.rstrip(',') in MAP]
    have_cards = [f for f in tf if ('units', f, ('#%s.tga' % u['dict']).lower()) in cards]
    have_info = [f for f in tf if ('unit_info', f, ('%s_info.tga' % u['dict']).lower()) in cards]
    c['models_to_add'] = len(need_m); c['files_to_copy'] = len(need_f); c['skeletons_missing_in_dlva'] = ' '.join(sorted(miss_skel))
    c['mount_missing_in_dlva'] = u['mount'] if u['mount'] and u['mount'].lower() not in MOUNTS else ''
    c['card'] = 'yes' if have_cards else 'no'; c['info_pic'] = 'yes' if have_info else 'no'
    assets.append({'tsardoms_unit': u['type'], 'models_new_to_dlva': ' '.join(need_m), 'files_to_copy': len(need_f),
                   'skeletons_missing': ' '.join(sorted(miss_skel)), 'mount': u['mount'], 'mount_missing': c['mount_missing_in_dlva'],
                   'card_factions': ' '.join(have_cards), 'info_factions': ' '.join(have_info), 'problems': '; '.join(missing[:3])})
cols = ['tsardoms_unit', 'tsardoms_factions', 'dlva_factions', 'role', 'era', 'power', 'closest_dlva_unit', 'closest_power', 'distance',
        'action', 'edu_delta', 'models_to_add', 'files_to_copy', 'skeletons_missing_in_dlva', 'mount', 'mount_missing_in_dlva', 'card', 'info_pic', 'model', 'dict', 'note']
with open(os.path.join(HERE, 'tsardoms_mapping.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.DictWriter(fh, cols, extrasaction='ignore'); w.writeheader(); w.writerows(sorted(cands, key=lambda c: (c['dlva_factions'], c['action'], c['role'])))
with open(os.path.join(HERE, 'tsardoms_assets.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.DictWriter(fh, list(assets[0])); w.writeheader(); w.writerows(assets)
tcards = sum(1 for k in cards if k[0] == 'units'); tinfo = sum(1 for k in cards if k[0] == 'unit_info')
tspr = len(glob.glob(os.path.join(T, 'unit_sprites', '*.spr')))

# ---------- 2. BCBuff variant B vs DLVA
BCU = edu(os.path.join(BC, 'export_descr_unit.txt'))
REGION_CULT = {'middle_eastern', 'steppe'}   # plus Caucasus/India factions by name
NE = {f for f, c in fac.items() if c in REGION_CULT} | {'georgia', 'armenia', 'cilicia', 'alania', 'shirvan', 'chauhans', 'ghurids', 'ghaznavids', 'gahadavalas', 'chalukyas', 'cholas', 'sindh', 'kashmir'}
med = collections.defaultdict(list)
for v in LIVE.values():
    if v['cat'] in ('infantry', 'cavalry'): med[role(v)].append(power(v))
MED = {r: S.median(p) for r, p in med.items()}
rows = []
by_dict = {v['dict'].lower(): v for v in LIVE.values()}
for b in BCU.values():
    v = LIVE.get(b['type']) or by_dict.get(b['dict'].lower())
    if not v or not (v['own'] & NE) or v['cat'] not in ('infantry', 'cavalry'): continue
    diffs = {k: (v[k], b[k]) for k in ('atk', 'chg', 'm_atk', 'range', 'ammo', 'armour', 'skill', 'shield', 'hp', 'morale', 'men', 'cost', 'upkeep') if v[k] != b[k]}
    if not diffs: continue
    r = role(v); m = MED.get(r); pv, pb = power(v), power(b)
    within = m and abs(pb - m) <= 0.2 * m
    toward = m and abs(pb - m) < abs(pv - m)
    if within and (toward or abs(pb - pv) <= 2): verdict = 'adopt'
    elif within: verdict = 'adopt with care (moves away from the role median)'
    else: verdict = 'reject (outside DLVA role median +-20%%: %.1f vs %.1f)' % (pb, m) if m else 'reject (no DLVA role median)'
    rows.append({'dlva_unit': v['type'], 'bcbuff_unit': b['type'], 'owners_ne': ' '.join(sorted(v['own'] & NE))[:120], 'role': r,
                 'dlva_power': pv, 'bcbuff_power': pb, 'role_median': m, 'changes': '; '.join('%s %g->%g' % (k, a, c) for k, (a, c) in diffs.items()),
                 'verdict': verdict})
with open(os.path.join(HERE, 'bcbuff_balance.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.DictWriter(fh, list(rows[0]) if rows else ['none']); w.writeheader(); w.writerows(sorted(rows, key=lambda r: (r['verdict'], r['role'])))
summary = {'tsardoms_units': len(TS), 'tsardoms_balkan_candidates': len(cands), 'tsardoms_modeldb_models': len(TM), 'tsardoms_modeldb_parse_skips': tbad,
           'actions': collections.Counter(c['action'].split(' (')[0] for c in cands), 'edu_delta': sum(c['edu_delta'] for c in cands),
           'files_to_copy_mb': round(sizes / 1e6, 1), 'tsardoms_cards': tcards, 'tsardoms_info': tinfo, 'tsardoms_sprites': tspr,
           'skeletons_missing': sorted({s for a in assets for s in a['skeletons_missing'].split() if s}),
           'mounts_missing': sorted({a['mount_missing'] for a in assets if a['mount_missing']}),
           'bc_units': len(BCU), 'bc_matched_changed': len(rows), 'bc_verdicts': collections.Counter(r['verdict'].split(' (')[0] for r in rows)}
json.dump(summary, open(os.path.join(HERE, 'survey.json'), 'w'), indent=1, default=str)
print(json.dumps(summary, indent=1, default=str))
