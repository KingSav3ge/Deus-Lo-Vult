"""Distinct DLV art for 11 building levels that currently show stand-ins (sources-reuse buildings.csv).
For every live culture folder that has a file for one of these levels (#<c>_<lvl>.tga, #<c>_<lvl>_constructed.tga,
construction/#<c>_<lvl>[_constructed].tga), take the same file from DLV 6.0 / DLV BB 4.36 / 4.35 (same culture first,
else the same level from another culture, renamed). Replacements only: BASE.json records live hashes for install.py.
Skips a file when the source image is identical to the live one or its size differs."""
import os, json, hashlib, shutil, io, collections
from PIL import Image
U = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data\ui'
S = r'C:\Users\ian_c\Documents\DLVA\Sources'
SRC = [('dlv60', os.path.join(S, 'DLV 6.0', 'DLV 6.0', 'data', 'UI')),
       ('bb436', os.path.join(S, 'DLVBB4.36', 'DLVBB4.6', 'data', 'UI')),
       ('bb435', os.path.join(S, 'DLVBB4.35', 'DLVBB4.35', 'data', 'UI'))]
LV = ['hermit_anchorit', 'monast_anchorit', 'abbey_anchorit', 'hermit_cenobit', 'monast_cenobit', 'abbey_cenobit',
      'scholarium', 'm_synagogue', 'temple_velnias_mongols', 'm_temple_velnias_mongols', 'gm_temple_velnias_mongols']
HERE = os.path.dirname(os.path.abspath(__file__)); ST = os.path.join(HERE, 'stage', 'data', 'ui')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def pix(p):
    im = Image.open(p).convert('RGBA'); return im.size, hashlib.md5(im.tobytes()).hexdigest()
FORMS = ['{c}/buildings/#{c}_{l}.tga', '{c}/buildings/#{c}_{l}_constructed.tga',
         '{c}/buildings/construction/#{c}_{l}.tga', '{c}/buildings/construction/#{c}_{l}_constructed.tga']
def ci(root, rel):   # case-insensitive path lookup
    cur = root
    for part in rel.split('/'):
        if not os.path.isdir(cur): return None
        m = [x for x in os.listdir(cur) if x.lower() == part.lower()]
        if not m: return None
        cur = os.path.join(cur, m[0])
    return cur
cultures = [d for d in os.listdir(U) if os.path.isdir(os.path.join(U, d, 'buildings'))]
src_cult = {n: [d for d in os.listdir(r) if os.path.isdir(os.path.join(r, d, 'buildings'))] for n, r in SRC}
if os.path.isdir(os.path.join(HERE, 'stage')): shutil.rmtree(os.path.join(HERE, 'stage'))
base = {}; plan = []; skipped = collections.Counter(); nosrc = collections.defaultdict(list)
for c in sorted(cultures):
    for l in LV:
        for form in FORMS:
            rel = form.format(c=c, l=l); live = ci(U, rel)
            if not live: continue
            lsize, lhash = pix(live); got = None
            for sc in [c] + [x for x in (['middle_eastern', 'greek', 'eastern_european', 'southern_european', 'northern_european'] if c in ('african', 'steppe', 'middle_eastern') else ['greek', 'eastern_european', 'southern_european', 'northern_european', 'middle_eastern']) if x != c]:
                for n, r in SRC:
                    if sc not in src_cult[n]: continue
                    p = ci(r, form.format(c=sc, l=l))
                    if p:
                        ssize, shash = pix(p)
                        if ssize != lsize: skipped['size differs %s' % n] += 1; continue
                        got = (n, sc, p, shash); break
                if got: break
            if not got: nosrc[l].append(rel); continue
            if got[3] == lhash: skipped['already the DLV art'] += 1; continue
            out = os.path.join(ST, *rel.split('/')); os.makedirs(os.path.dirname(out), exist_ok=True)
            shutil.copyfile(got[2], out)
            lrel = os.path.relpath(live, os.path.dirname(U)).replace(os.sep, '/')   # live spelling, e.g. ui/greek/...
            assert lrel.lower() == ('ui/' + rel).lower()
            base[lrel] = sha(live)
            plan.append({'file': lrel, 'level': l, 'from': '%s:%s' % (got[0], got[1])})
json.dump(base, open(os.path.join(HERE, 'BASE.json'), 'w'), indent=1)
json.dump({'plan': plan, 'skipped': skipped, 'no_source': nosrc}, open(os.path.join(HERE, 'distinct-plan.json'), 'w'), indent=1)
by = collections.Counter(p['level'] for p in plan)
L = ['# Distinct DLV art for 11 building levels (replacements of stand-ins)', '',
     '| level | files replaced |', '|---|---|'] + ['| %s | %d |' % (l, by[l]) for l in LV] + \
    ['', 'Total %d replacements; skipped: %s' % (len(plan), dict(skipped)), '', '## Live files with no DLV source'] + \
    ['- %s: %d files (e.g. %s)' % (l, len(v), v[0]) for l, v in nosrc.items()]
open(os.path.join(HERE, 'REPORT.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('\n'.join(L))
