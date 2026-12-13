"""Starting clergy and higher agent limits (Ian 2026-12-05).
- Every faction with land (not rebels) gets a priest in each major settlement (city, large city, huge city)
  and in its capital. The senior official sits in a held seat or holy city of the faction's faith
  (dlva_faiths.nut lists), else in the capital. This folds in the cardinals stage: Catholic seniors are
  Cardinals (PriestLevel 2), so the College of Cardinals starts full.
- export_descr_buildings: every agent_limit value doubled (x CFG factor).
- end_date stays 9999 (Ian: play on as long as you like; content support through 1699).
Names: forenames of characters the faction already has in descr_strat (valid for it), cycled.
usage: py -3.13 tools/build_clergy.py    (writes stage/, BASE.json, REPORT.txt)"""
import sys, re, json, hashlib, collections
import numpy as np
from PIL import Image
from pathlib import Path
sys.path.insert(0, r'C:\Users\ian_c\Documents\DLVA\work\claude-reveal-20261205\tools')
import build_reveal as br
FACTOR = 2
GAME = Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War')
D = GAME / 'mods/Deus_Lo_Vult_Ascendance_Beta_1180/data'
STRAT_REL = 'data/world/maps/campaign/imperial_campaign/descr_strat.txt'; EDB_REL = 'data/export_descr_buildings.txt'
ROOT = Path(__file__).resolve().parents[1]; OUT = ROOT / 'stage'
MAJOR = {'city', 'large_city', 'huge_city'}
RANK = {"huge_city": 6, "large_city": 5, "city": 4, "large_town": 3, "town": 2, "village": 1}
# traits: (senior, ordinary). All also get CharacterAges 1 and PriestTurnsAlive 2 (DLV 6.0 style).
TR = {
 'catholic':  ('NaturalPriestSkill 2 , StrongFaith 2 , PriestLevel 2 , PriestCatholicDoctrine 1', 'StrongFaith 1 , PriestLevel 1'),
 'orthodox':  ('NaturalPriestSkill 2 , StrongFaith 2 , PriestLevel 1 , PriestOrthodoxDoctrine 1', 'StrongFaith 1'),
 'oriental':  ('NaturalPriestSkill 2 , StrongFaith 2 , PriestLevel 1', 'StrongFaith 1'),
 'islam':     ('NaturalPriestSkill 2 , StrongFaith 2 , PriestIslamicDoctrine 1', 'StrongFaith 1'),
 'shia':      ('NaturalPriestSkill 2 , StrongFaith 2 , PriestIslamicDoctrine 1', 'StrongFaith 1'),
 'ibadi':     ('NaturalPriestSkill 2 , StrongFaith 2 , PriestIslamicDoctrine 1', 'StrongFaith 1'),
 'pagan':     ('NaturalPriestSkill 2 , StrongFaith 2 , PaganPriest 2', 'StrongFaith 1 , PaganPriest 1'),
 'sun':       ('NaturalPriestSkill 2 , StrongFaith 2 , MesoPriestLevel 1', 'StrongFaith 1'),
 'spirit':    ('NaturalPriestSkill 2 , StrongFaith 2 , NativePriestLevel 1', 'StrongFaith 1'),
 'tengriism': ('NaturalPriestSkill 2 , StrongFaith 2', 'StrongFaith 1'),
 'african':   ('NaturalPriestSkill 2 , StrongFaith 2', 'StrongFaith 1'),
 'protestant':('NaturalPriestSkill 2 , StrongFaith 2', 'StrongFaith 1'),
}
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def faith_sites():
    s = (GAME / 'script/modules/dlva_faiths.nut').read_text(encoding='utf-8')
    out = {}
    for m in re.finditer(r'(\w+)\s*=\s*\{\s*title\s*=\s*"[^"]*"[^}]*?seats\s*=\s*\[([^\]]*)\][^}]*?holy\s*=\s*\[([^\]]*)\]', s, re.S):
        q = lambda t: re.findall(r'"([^"]+)"', t)
        out[m.group(1)] = q(m.group(2)) + [r for r in q(m.group(3)) if r not in q(m.group(2))]
    return out

def main():
    rep = []
    STRAT = GAME / 'mods/Deus_Lo_Vult_Ascendance_Beta_1180' / STRAT_REL; EDB = GAME / 'mods/Deus_Lo_Vult_Ascendance_Beta_1180' / EDB_REL
    raw = STRAT.read_bytes().decode('latin-1'); nl = '\r\n' if '\r\n' in raw else '\n'
    regs = br.parse_regions(D / 'world/maps/base/descr_regions.txt'); byname = {r['name']: r for r in regs}
    byrgb = {r['rgb']: r['name'] for r in regs}
    own, leaders, lvl = br.parse_strat(STRAT)
    rel = {k.rstrip(','): v for k, v in br.parse_religion(D / 'descr_sm_factions.txt').items()}
    sites = faith_sites()
    im = np.array(Image.open(D / 'world/maps/base/map_regions.tga').convert('RGB')).astype(np.int64)
    H, W = im.shape[:2]; key = (im[:, :, 0] << 16) | (im[:, :, 1] << 8) | im[:, :, 2]
    city = {}
    for y, x in np.argwhere(key == 0):
        n = [key[yy, xx] for yy, xx in ((y-1, x), (y+1, x), (y, x-1), (y, x+1)) if 0 <= yy < H and 0 <= xx < W]
        for v in set(n):
            if n.count(v) >= 2 and v in byrgb and byrgb[v] not in city: city[byrgb[v]] = (int(x), int(H - 1 - y))
    lines = raw.split(nl)
    fac_at = {}
    for i, l in enumerate(lines):
        m = re.match(r'faction\s+(\w+)\s*,', l)
        if m: fac_at[m.group(1)] = i
    order = sorted(fac_at.items(), key=lambda kv: kv[1])
    inserts, total, seniors = {}, 0, collections.Counter()
    for k, (f, start) in enumerate(order):
        faith = rel.get(f)
        if f == 'slave' or not own.get(f): continue
        if faith not in TR: rep.append('%s: religion %s has no clergy traits, skipped' % (f, faith)); continue
        end = order[k + 1][1] if k + 1 < len(order) else len(lines)
        body = lines[start:end]
        if any(re.match(r'\s*character\b[^;]*\bpriest\b', l) for l in body): rep.append('%s: already has a priest, skipped' % f); continue
        names = [re.match(r'\s*character\s+([^,]+),', l).group(1).strip().split()[0] for l in body if re.match(r'\s*character\s+[^,]+,\s*(named character|general)', l)]
        if not names: rep.append('%s: no character to borrow a name from, skipped' % f); continue
        held = [r for r in own[f] if r in city]
        if not held: rep.append('%s: no city pixel for any settlement, skipped' % f); continue
        if f in leaders:
            lx, ly = leaders[f]; cap = min(held, key=lambda r: (city[r][0] - lx) ** 2 + (city[r][1] - ly) ** 2)
        else: cap = max(held, key=lambda r: RANK.get(lvl.get(r), 0))
        holy = [r for r in sites.get(faith, []) if r in held]
        seat = holy[0] if holy else cap
        where = [seat] + [r for r in sorted(held, key=lambda r: -RANK.get(lvl.get(r), 0)) if r != seat and (r == cap or lvl.get(r) in MAJOR)]
        at = next((start + j for j, l in enumerate(body) if re.match(r'\s*(character_record|relative)\b', l)), end)
        while at > start and lines[at - 1].strip() == '': at -= 1
        add = []
        for j, r in enumerate(where):
            senior = j == 0
            fore = names[(j + 1) % len(names)] if len(names) > 1 else names[0]
            x, y = city[r]
            add += ['', 'character\t%s, priest, male, age %d, x %d, y %d' % (fore, 52 if senior else 38 + (j * 3) % 12, x, y),
                    'traits %s , CharacterAges 1 , PriestTurnsAlive 2   ; DLVA 2026-12-05 %s' % (TR[faith][0 if senior else 1], 'senior cleric' if senior else 'cleric')]
        inserts.setdefault(at, []).extend(add); total += len(where); seniors[faith] += 1
        rep.append('%-24s %-10s senior at %s%s, %d more' % (f, faith, seat, ' (holy seat)' if holy else ' (capital)', len(where) - 1))
    new = []
    for i, l in enumerate(lines):
        if i in inserts: new += inserts[i]
        new.append(l)
    txt = nl.join(new)
    p = OUT / STRAT_REL; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(txt.encode('latin-1'))
    # agent limits
    e = EDB.read_bytes().decode('latin-1'); n = [0]
    def dbl(m): n[0] += 1; return m.group(1) + str(int(m.group(2)) * FACTOR)
    e2 = re.sub(r'(agent_limit\s+\w+\s+)(\d+)', dbl, e)
    q = OUT / EDB_REL; q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(e2.encode('latin-1'))
    json.dump({STRAT_REL: sha(STRAT), EDB_REL: sha(EDB)}, open(ROOT / 'BASE.json', 'w'), indent=1)
    rep += ['', 'priests %d (%s seniors)' % (total, dict(seniors)), 'agent_limit lines x%d: %d' % (FACTOR, n[0]),
            'strat %s -> %s, EDB %s -> %s' % (sha(STRAT)[:8], sha(p)[:8], sha(EDB)[:8], sha(q)[:8])]
    (ROOT / 'REPORT.txt').write_text('\n'.join(rep) + '\n', encoding='utf-8'); print('\n'.join(rep[-6:]))
main()
