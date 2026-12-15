"""Build the six-fault fix stage from the LIVE DLVA files (2026-12-05).

usage: py -3.13 build.py            -> writes stage/data/... and BASE.json, prints a report
Read-only on the live install. Re-run right before installing if any live base file changed.

Fixes:
 1 music      data/descr_sounds_music.txt: keep only the music types M2EX knows (northern_european,
              eastern_european, southern_european, middle_eastern, mesoamerican); drop ', nativeindian'
              and the DLVA greek/steppe/african blocks that abort the whole file.
              data/world/maps/base/descr_sounds_music_types.txt: greek->southern_european (DLV 6.0 put
              Byzantium there), steppe->middle_eastern, african->middle_eastern (DLV put Moors, Egypt,
              Mongols there); region lists cut to regions painted on map_regions.tga.
 2 standing   data/descr_faction_standing.txt: every 'FactionStanding religion X v' line with X != catholic
              (rejected by M2EX: 'Invalid religion') becomes 'FactionStanding factions { ...all factions
              whose descr_sm_factions religion is X... } v'. Catholic lines are untouched (they parse).
 3 agents     data/text/english/expanded.txt: EMT_<CULTURE>_PRIEST/_1/_2 and <CULTURE> for the five
              cultures that had none (north_african, east_african, african, steppe, nativeindian);
              data/text/english/shared.txt: ST_CULTURE_<CULTURE>.
 4 unit       data/export_descr_unit.txt: Mutatawwi'a soldier model -> Hashishim (Muslim Swordsmen model,
              same 8 owners; Mutatawwi'a has no modeldb entry and no meshes).
 5 picker     data/text/english/campaign_descriptions.txt: IMPERIAL_CAMPAIGN_<ID>_TITLE/_DESCR for every
              playable faction that has none (88 on 2026-12-05).
 (heirs: no change; see REPORT.md)
"""
import os, re, json, hashlib, sys
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
MOD = os.path.join(GAME, r"mods\Deus_Lo_Vult_Ascendance_Beta_1180")
D = os.path.join(MOD, "data")
STAGE = os.path.join(HERE, "stage")
NAMES = r"C:\Users\ian_c\Documents\DLVA\work\claude-faction-placement-20261203\names\faction-names-1180.txt"
sys.path.insert(0, HERE)
from picker_text import DESCR

def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()

class TextFile:
    """Keeps encoding, BOM and line endings of the original."""
    def __init__(self, rel):
        self.rel = rel; self.path = os.path.join(D, rel)
        b = open(self.path, 'rb').read(); self.base = hashlib.sha256(b).hexdigest()
        if b[:2] == b'\xff\xfe': self.enc = 'utf-16-le'; self.bom = b'\xff\xfe'; t = b[2:].decode('utf-16-le')
        elif b[:3] == b'\xef\xbb\xbf': self.enc = 'utf-8'; self.bom = b'\xef\xbb\xbf'; t = b[3:].decode('utf-8')
        else:
            self.bom = b''
            try: t = b.decode('utf-8'); self.enc = 'utf-8'
            except UnicodeDecodeError: t = b.decode('cp1252'); self.enc = 'cp1252'
        self.crlf = '\r\n' in t
        self.text = t.replace('\r\n', '\n')
    def write(self):
        out = self.text.replace('\n', '\r\n') if self.crlf else self.text
        p = os.path.join(STAGE, 'data', self.rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(self.bom + out.encode(self.enc))
        return p

report = OrderedDict(); base = OrderedDict()

def rd_live(rel):
    b = open(os.path.join(D, rel), 'rb').read()
    return b.decode('utf-16') if b[:2] in (b'\xff\xfe', b'\xfe\xff') else b.decode('utf-8-sig', 'replace')

# ---------- faction data
smf = rd_live('descr_sm_factions.txt')
FREL = OrderedDict(); FCULT = {}
for blk in re.split(r'^faction\s+', smf, flags=re.M)[1:]:
    fid = blk.split()[0].strip(',')
    m = re.search(r'^religion\s+(\w+)', blk, re.M); FREL[fid] = m.group(1) if m else None
    m = re.search(r'^culture\s+(\w+)', blk, re.M); FCULT[fid] = m.group(1) if m else None

# ---------- 1 music
KNOWN = ['northern_european', 'eastern_european', 'southern_european', 'middle_eastern', 'mesoamerican']
REMAP = {'greek': 'southern_european', 'steppe': 'middle_eastern', 'african': 'middle_eastern', 'nativeindian': 'mesoamerican'}
mf = TextFile('descr_sounds_music.txt'); base[mf.rel] = mf.base
t = mf.text
t, n1 = re.subn(r'(music_type\s+mesoamerican)\s*,\s*nativeindian', r'\1', t)
cut = t.find(';;;;;;;;;;;;;;;;;;;;; DLVA: GREEK, STEPPE AND AFRICAN MUSIC')
assert cut > 0, 'DLVA extra music header not found'
dropped = re.findall(r'music_type\s+(\w+)', t[cut:])
t = t[:cut].rstrip('\n') + '\n'
types_left = re.findall(r'music_type\s+([\w, ]+)', t)
for line in types_left:
    for ty in [x.strip() for x in line.split(',')]:
        assert ty in KNOWN, f'unknown music type left: {ty}'
mf.text = t; mf.write()
report['music file'] = dict(nativeindian_removed=n1, blocks_dropped=dropped, types_left=types_left)

# painted regions
from PIL import Image
import numpy as np
dr = rd_live(r'world\maps\base\descr_regions.txt')
reg_col = OrderedDict(); cur = None; got = False
for line in dr.splitlines():
    s = line.split(';')[0]
    if not s.strip(): continue
    if not s[0].isspace():
        cur = s.strip(); got = False; continue
    m = re.match(r'\s+(\d+)\s+(\d+)\s+(\d+)\s*$', s)
    if cur and not got and m:
        reg_col[cur] = tuple(int(x) for x in m.groups()); got = True
img = np.array(Image.open(os.path.join(D, r'world\maps\base\map_regions.tga')).convert('RGB'))
cols = set(map(tuple, np.unique(img.reshape(-1, 3), axis=0).tolist()))
painted = [r for r, c in reg_col.items() if c in cols]

mt = TextFile(r'world\maps\base\descr_sounds_music_types.txt'); base[mt.rel] = mt.base
blocks = OrderedDict(); order = []
curt = None; header = []
for line in mt.text.split('\n'):
    m = re.match(r'music_type\s+(\w+)', line)
    if m:
        curt = REMAP.get(m.group(1), m.group(1))
        if curt not in blocks: blocks[curt] = dict(regions=[], factions=[]); order.append(curt)
        continue
    if curt is None:
        header.append(line); continue
    m = re.match(r'\s+regions\s+(.*)', line)
    if m: blocks[curt]['regions'] += m.group(1).split(); continue
    m = re.match(r'\s+factions\s+(.*)', line)
    if m: blocks[curt]['factions'] += [x.strip(',') for x in m.group(1).split()]; continue
pset = set(painted); seen = set(); dropped_r = []
for ty in order:
    rr = []
    for r in blocks[ty]['regions']:
        if r in pset and r not in seen: rr.append(r); seen.add(r)
        elif r not in pset: dropped_r.append(r)
    blocks[ty]['regions'] = rr
    ff = []
    for f in blocks[ty]['factions']:
        if f not in ff: ff.append(f)
    blocks[ty]['factions'] = ff
missing_r = [r for r in painted if r not in seen]
out = [l for l in header]
while out and not out[-1].strip(): out.pop()
out += ['; 2026-12-05 six-fault fix: only the five music types M2EX knows; greek->southern_european,',
        ';   steppe and african->middle_eastern; regions cut to those painted on map_regions.tga.', '']
for ty in order:
    out.append(f'music_type {ty}')
    rr = blocks[ty]['regions']
    for i in range(0, len(rr), 8): out.append('\tregions ' + ' '.join(rr[i:i + 8]))
    ff = blocks[ty]['factions']
    for i in range(0, len(ff), 12): out.append('\tfactions ' + ' '.join(ff[i:i + 12]))
    out.append('')
mt.text = '\n'.join(out); mt.write()
report['music types'] = dict(types=order, regions_kept=len(seen), regions_dropped=len(dropped_r),
                             painted=len(painted), painted_without_type=missing_r,
                             factions=sum(len(b['factions']) for b in blocks.values()))

# ---------- 2 faction standing
fs = TextFile('descr_faction_standing.txt'); base[fs.rel] = fs.base
REL_F = {}
for f, r in FREL.items():
    if f == 'slave': continue
    REL_F.setdefault(r, []).append(f)
cnt = {}
def rep_rel(m):
    rel = m.group(2)
    if rel == 'catholic': return m.group(0)
    fl = REL_F.get(rel)
    assert fl, f'no faction has religion {rel}'
    cnt[rel] = cnt.get(rel, 0) + 1
    return f"{m.group(1)}FactionStanding factions {{ {' '.join(fl)} }} {m.group(3)}"
fs.text = re.sub(r'^([ \t]*)FactionStanding\s+religion\s+(\w+)\s+(-?[\d.]+)[ \t]*$', rep_rel, fs.text, flags=re.M)
left = re.findall(r'^\s*FactionStanding\s+religion\s+(\w+)', fs.text, re.M)
fs.write()
report['faction standing'] = dict(rewritten=cnt, total=sum(cnt.values()), religion_lines_left=sorted(set(left)),
                                  faiths={r: len(v) for r, v in REL_F.items()})

# ---------- 3 agent culture titles
TITLES = {
    'north_african': ('North African', 'Imam', 'Great Imam', 'Grand Imam'),
    'east_african': ('East African', 'Cleric', 'Senior Cleric', 'High Cleric'),
    'african': ('West African', 'Cleric', 'Senior Cleric', 'High Cleric'),
    'steppe': ('Steppe', 'Cleric', 'Senior Cleric', 'High Cleric'),
    'nativeindian': ('Native American', 'Shaman', 'Elder Shaman', 'High Shaman'),
}
ex = TextFile(r'text\english\expanded.txt'); base[ex.rel] = ex.base
have = set(k.upper() for k in re.findall(r'^\{([^}]+)\}', ex.text, re.M))
add = []
for c, (nm, p0, p1, p2) in TITLES.items():
    C = c.upper()
    for k, v in ((C, nm), (f'EMT_{C}_PRIEST', p0), (f'EMT_{C}_PRIEST_1', p1), (f'EMT_{C}_PRIEST_2', p2)):
        if k not in have: add.append(f'{{{k}}}{v}')
if add:
    ex.text = ex.text.rstrip('\n') + '\n' + '\n'.join(add) + '\n'
ex.write()
sh = TextFile(r'text\english\shared.txt'); base[sh.rel] = sh.base
haves = set(k.upper() for k in re.findall(r'^\{([^}]+)\}', sh.text, re.M))
adds = [f'{{ST_CULTURE_{c.upper()}}}{v[0]}' for c, v in TITLES.items() if f'ST_CULTURE_{c.upper()}' not in haves]
if adds: sh.text = sh.text.rstrip('\n') + '\n' + '\n'.join(adds) + '\n'
sh.write()
report['agent titles'] = dict(expanded_added=add, shared_added=adds)

# ---------- 4 Mutatawwi'a
eu = TextFile('export_descr_unit.txt'); base[eu.rel] = eu.base
pat = re.compile(r"(^type\s+Mutatawwi'a\s*\n(?:(?!^type\s).*\n)*?^soldier\s+)Mutatawwi'a(\s*,)", re.M)
eu.text, n4 = pat.subn(r'\1Hashishim\2', eu.text)
assert n4 == 1, n4
eu.write()
report['unit'] = dict(mutatawwia_soldier_to_hashishim=n4)

# ---------- 5 picker text
cd = TextFile(r'text\english\campaign_descriptions.txt'); base[cd.rel] = cd.base
ck = set(k.upper() for k in re.findall(r'^\{([^}]+)\}', cd.text, re.M))
strat = rd_live(r'world\maps\campaign\imperial_campaign\descr_strat.txt')
playable = re.search(r'^playable(.*?)^end', strat, re.M | re.S).group(1).split()
formal = {}
for l in open(NAMES, encoding='utf-8'):
    if l.startswith('#') or '|' not in l: continue
    p = l.rstrip('\n').split('|'); formal[p[0]] = p[2]
new = []; nodesc = []
for f in playable:
    U = f.upper()
    tk, dk = f'IMPERIAL_CAMPAIGN_{U}_TITLE', f'IMPERIAL_CAMPAIGN_{U}_DESCR'
    if dk in ck and tk in ck: continue
    if f not in DESCR: nodesc.append(f); continue
    if tk not in ck: new.append(f'{{{tk}}}{formal[f]}')
    if dk not in ck: new.append('{' + dk + '}' + DESCR[f].replace('\n', '\\n'))
assert not nodesc, f'no description written for {nodesc}'
cd.text = cd.text.rstrip('\n') + '\n' + '\n'.join(new) + '\n'
cd.write()
report['picker'] = dict(entries_added=len(new), factions=len(new) // 2)

# ---------- base hashes + stage hashes
stage_h = OrderedDict()
for rel in base:
    stage_h[rel] = sha(os.path.join(STAGE, 'data', rel))
json.dump(dict(built='2026-12-05', mod=MOD, base=base, stage=stage_h), open(os.path.join(HERE, 'BASE.json'), 'w'), indent=1)
json.dump(report, open(os.path.join(HERE, 'BUILD-REPORT.json'), 'w'), indent=1)
print(json.dumps(report, indent=1)[:6000])
for rel in base: print(f'{rel}: {base[rel][:8]} -> {stage_h[rel][:8]}')
