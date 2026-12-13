"""Convert DLV historic battles to DLVA: rename factions, swap units the faction cannot field for its closest owned unit
(same category+class, general units for general units, closest primary attack/defence), map unknown name words to the
faction's own names (close match first). Writes battles/out/world/maps/battle/custom/<battle>/ and battles/changes.csv."""
import os, re, csv, shutil, difflib
S = 'C:/Users/ian_c/Documents/DLVA/Sources/DLV 6.0/DLV 6.0/data/world/maps/battle/custom'
M = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data'
OUT = 'battles/out/world/maps/battle/custom'
REN = {'egypt': 'ayyubids', 'hre': 'holy_roman_empire', 'milan': 'lombard_league', 'moors': 'almohads', 'turks': 'rum', 'aztecs': 'mexica'}
PER = {'Tannenberg': {'hre': 'teutonic_order'}}
edu = open(M + '/export_descr_unit.txt', encoding='latin-1').read(); U = {}
for blk in re.split(r'(?m)^type\s+', edu)[1:]:
    n = blk.split('\n')[0].strip()
    g = lambda k: (re.search(r'(?m)^%s\s+(.+)$' % k, blk) or [None, ''])[1].strip()
    sp = [int(x) for x in re.findall(r'-?\d+', g('stat_pri'))[:2]] or [0, 0]
    sa = [int(x) for x in re.findall(r'-?\d+', g('stat_pri_armour'))[:3]] or [0, 0, 0]
    U[n] = dict(own={f.strip() for f in g('ownership').split(',') if f.strip()}, cat=g('category'), cls=g('class'),
                gen='general_unit' in g('attributes'), atk=sp[0], dfn=sum(sa), men=int((re.findall(r'\d+', g('soldier')) or [0, 0])[1]) if g('soldier') else 0)
nm = open(M + '/descr_names.txt', encoding='latin-1').read(); NF = {}
for blk in re.split(r'(?m)^faction:\s*', nm)[1:]:
    f = blk.split('\n')[0].strip(); sec = {}; cur = None
    for line in blk.split('\n')[1:]:
        s = line.strip()
        if s in ('characters', 'surnames', 'women'): cur = s; sec[cur] = []; continue
        if s and cur and not s.startswith(';'): sec[cur].append(s)
    NF[f] = sec
def owned(u, f): return f in U[u]['own'] or 'all' in U[u]['own']
def swap(u, f):
    o = U.get(u); c = [n for n in U if owned(n, f)]
    if not o or not c: return None
    def score(n):
        x = U[n]; s = 0
        s += 0 if x['cat'] == o['cat'] else 100
        s += 0 if x['cls'] == o['cls'] else 30
        s += 0 if x['gen'] == o['gen'] else 200
        s += abs(x['atk'] - o['atk']) * 2 + abs(x['dfn'] - o['dfn']) * 2
        s += 0 if ('Dismounted' in n) == ('Dismounted' in u) else 15
        gun = re.compile(r'Gunner|Shooter|Arquebus|Musket|Handgun|Cannon|Bombard|Culverin|Serpentine|Ribault|Grenad', re.I)
        if gun.search(n) and not gun.search(u): s += 400
        order = re.compile(r'Templar|Hospital|Sepulch|Teutonic|Santiago|Calatrava|Lazar|Order|Canons', re.I)
        if order.search(n) and not order.search(u): s += 400
        if x['cat'] == 'siege' and o['cat'] != 'siege': s += 400
        if x['cat'] != o['cat'] and o['cat'] == 'cavalry': s += 200
        return s
    return min(c, key=score)
def fixname(words, f):
    """Forename: exact, close match, or a name with the same initial. Surname (the rest, joined): exact/close or dropped."""
    sec = NF.get(f, {}); fore = sec.get('characters', []); sur = sec.get('surnames', [])
    norm = lambda x: x.replace('_', ' ').lower()
    w0 = words[0]
    if w0 in fore: a = w0
    else:
        m = difflib.get_close_matches(w0, fore, 1, 0.75)
        a = m[0] if m else next((n for n in sorted(fore) if n[:1].lower() == w0[:1].lower()), sorted(fore)[0] if fore else w0)
    rest = ' '.join(words[1:])
    if not rest: return [a]
    cands = {norm(x): x for x in sur}
    m = difflib.get_close_matches(norm(rest), list(cands), 1, 0.75)
    if not m: m = difflib.get_close_matches(norm(words[-1]), list(cands), 1, 0.8)
    return [a] + ([cands[m[0]]] if m else [])
rows = []
if os.path.exists('battles/out'): shutil.rmtree('battles/out')
for b in sorted(os.listdir(S)):
    src = S + '/' + b
    if not os.path.exists(src + '/descr_battle.txt') and os.path.exists(src + '/' + b + '/descr_battle.txt'): src = src + '/' + b
    if not os.path.exists(src + '/descr_battle.txt'): continue
    dst = OUT + '/' + b; os.makedirs(dst, exist_ok=True)
    ren = dict(REN); ren.update(PER.get(b, {}))
    for fn in os.listdir(src):
        p = src + '/' + fn
        if os.path.isdir(p): continue
        if not fn.lower().endswith('.txt'): shutil.copy2(p, dst + '/' + fn); continue
        t = open(p, encoding='latin-1', newline='').read()
        # faction tokens everywhere (sections, alliances, armies, scripts)
        for a, z in ren.items(): t = re.sub(r'(?<![\w])%s(?![\w])' % a, z, t)
        if fn.lower() == 'descr_battle.txt':
            out = []; cur = None
            for line in t.split('\n'):
                m = re.match(r'faction\s+(\w+)', line)
                if m: cur = m.group(1)
                m = re.match(r'(character\s+)((?:sub_faction\s+\w+,\s*)?)([^,]+)(,.*)', line, re.S)
                if m and cur and cur != 'slave':
                    words = m.group(3).split(); new = fixname(words, cur)
                    if new != words: rows.append(dict(battle=b, faction=cur, kind='name', old=' '.join(words), new=' '.join(new)))
                    line = m.group(1) + m.group(2) + ' '.join(new) + m.group(4)
                m = re.match(r'(unit\s+)(.+?)(\s+soldiers.*)', line, re.S)
                if m and cur:
                    u = m.group(2).strip()
                    if u in U and not owned(u, cur):
                        z = swap(u, cur)
                        if z: rows.append(dict(battle=b, faction=cur, kind='unit', old=u, new=z)); line = m.group(1) + z + '\t\t\t\t' + m.group(3).lstrip()
                    elif u not in U: rows.append(dict(battle=b, faction=cur, kind='unit MISSING', old=u, new=''))
                out.append(line)
            t = '\n'.join(out)
        open(dst + '/' + fn, 'w', encoding='latin-1', newline='').write(t)
# second pass: character renames into every other text file of the battle (scripts test I_CharacterExists <name>)
for r in [r for r in rows if r['kind'] == 'name']:
    d = OUT + '/' + r['battle']
    for fn in os.listdir(d):
        if fn.lower().endswith('.txt') and fn.lower() != 'descr_battle.txt':
            t = open(d + '/' + fn, encoding='latin-1', newline='').read()
            t2 = re.sub(r'(?<![\w])%s(?![\w])' % re.escape(r['old']), r['new'], t)
            if t2 != t: open(d + '/' + fn, 'w', encoding='latin-1', newline='').write(t2); r['new'] += ' (+' + fn + ')'
with open('battles/changes.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['battle', 'faction', 'kind', 'old', 'new']); w.writeheader(); w.writerows(rows)
from collections import Counter
print(Counter(r['kind'] for r in rows)); print('battles', len(os.listdir(OUT)))
