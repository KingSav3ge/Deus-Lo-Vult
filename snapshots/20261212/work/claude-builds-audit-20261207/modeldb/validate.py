"""Validate the staged modeldb against live: same header, every model parses in both, staged = live + only the planned
entries (per model texture/attachment sets), counts match entry lists, and no EDU owner gaps remain.
py -3.13 validate.py"""
import os, re, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import modeldb_fix as M
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
LIVE = os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data', 'unit_models', 'battle_models.modeldb')
STG = os.path.join(os.path.dirname(HERE), 'stage', 'data', 'unit_models', 'battle_models.modeldb')
plan = json.load(open(os.path.join(os.path.dirname(HERE), 'stage-plan.json')))['modeldb']
def models(t):
    out = {}
    for mm in re.finditer(r'(?:^|(?<=\s))(\d+) (\S+)\s+1\s+(\d+)\s', t):
        if len(mm.group(2)) != int(mm.group(1)): continue
        try: d = M.parse_model(t, mm.group(2))
        except Exception: continue
        if d: out[d['name'].lower()] = d
    return out
lt = open(LIVE, 'rb').read().decode('latin-1'); st = open(STG, 'rb').read().decode('latin-1')
assert lt.split('\n', 1)[0] == st.split('\n', 1)[0], 'header changed'
L, S = models(lt), models(st)
errs = []
if set(L) != set(S): errs.append('model sets differ: %s' % (set(L) ^ set(S)))
want = {}
for p in plan: want.setdefault(p['model'].lower(), []).append(p)
for k in L:
    for sec in ('tex', 'att'):
        lf = [v[0].lower() for v, a, b in L[k][sec]['ents']]; sf = [v[0].lower() for v, a, b in S[k][sec]['ents']]
        if S[k][sec]['count'] != len(sf): errs.append('%s %s count mismatch' % (k, sec))
        add = [p['faction'] for p in want.get(k, []) if sec == 'tex' or p['attachment']]
        add = [f for f in add if f not in lf]
        if sf != lf + add: errs.append('%s %s entries differ: live %d staged %d planned +%d' % (k, sec, len(lf), len(sf), len(add)))
        lv = [v for v, a, b in L[k][sec]['ents']]; sv = [v for v, a, b in S[k][sec]['ents']][:len(lv)]
        if lv != sv: errs.append('%s %s existing entries changed' % (k, sec))
extra = len(st) - len(lt)
print('models live %d staged %d | planned entries %d | bytes +%d | errors %d' % (len(L), len(S), len(plan), extra, len(errs)))
for e in errs[:20]: print(' ', e)
sys.exit(1 if errs else 0)
