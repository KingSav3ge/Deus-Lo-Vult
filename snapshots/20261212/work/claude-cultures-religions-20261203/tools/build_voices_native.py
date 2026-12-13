"""Native voices stage: bring Kingdoms' recorded Native accent into DLVA for the American peoples.
usage: python build_voices_native.py OUT
- sounds/Voice.dat + Voice.idx (new): Kingdoms' mod voice pack (SND.PACK v5, holds the 739 Native_* recordings). The engine
  already looks for mods/<mod>/data/sounds/Voice and logs "loading error" while it is missing.
- export_descr_sounds_units_voice.txt / _stratmap_voice.txt (live, from the voices stage): append Kingdoms' 'accent Native' section.
- export_descr_sounds_soldier_voice.txt (new): M2EX base file + 'accent Native' section.
- descr_sounds_accents.txt (live): new 'accent Native' holding every mesoamerican and nativeindian faction (moved off Mongolian).
Kingdoms' Irish/Welsh/Jerusalem/Antioch accents only re-use English/Scottish/French recordings, so they are not carried.
"""
import sys, os, re, json, shutil, hashlib
LIVE = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
BASE = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\data'
KU = r'C:\Users\ian_c\Documents\DLVA\Medieval 2 Total War Modding\vanilla_kingdoms_uncompromised\data'
OUT = sys.argv[1]; CR = '\r\n'
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def rd(p): return open(p, encoding='latin-1', newline='').read().replace('\r\n', '\n')
def native_block(t):
    m = re.search(r'(?m)^[ \t]*accent Native[ \t]*$', t); assert m
    rest = t[m.start():]; n = re.search(r'(?m)^[ \t]*accent \w+', rest[20:])
    return (rest[:20 + n.start()] if n else rest).rstrip('\n')
base, new_files, rep = {}, [], {}
os.makedirs(OUT + '/data/sounds', exist_ok=True)
for n in ('Voice.dat', 'Voice.idx'):
    if os.path.exists(LIVE + '/sounds/' + n): sys.exit('live already has sounds/' + n)
    shutil.copy2(KU + '/sounds/' + n, OUT + '/data/sounds/' + n); new_files.append('/sounds/' + n)
for f, src in [('units_voice', LIVE), ('stratmap_voice', LIVE), ('soldier_voice', BASE)]:
    name = '/export_descr_sounds_%s.txt' % f; t = rd(src + name)
    if re.search(r'(?m)^\s*accent Native\s*$', t): sys.exit('already has Native: ' + name)
    blk = native_block(rd(KU + name))
    out = t.rstrip('\n') + '\n' + blk + '\n'
    open(OUT + '/data' + name, 'w', encoding='latin-1', newline='').write(out.replace('\n', CR))
    if src == LIVE: base[name] = sha(LIVE + name)
    else:
        if os.path.exists(LIVE + name): sys.exit('live already has ' + name)
        new_files.append(name)
    rep[f] = {'native_lines': blk.count('\n') + 1, 'files': len(set(re.findall(r'(?m)^\s*(\S+\.(?:wav|mp3))\s*$', blk)))}
# accents
sm = open(LIVE + '/descr_sm_factions.txt', encoding='latin-1').read()
amer = [m.group(1) for m in re.finditer(r'"faction"\s*:\s*"(\w+)".*?"culture"\s*:\s*"(\w+)"', sm, re.S) if m.group(2) in ('mesoamerican', 'nativeindian')]
if not amer:
    amer = [m.group(1) for m in re.finditer(r'(?ms)^faction\s+(\w+).*?^culture\s+(\w+)', sm) if m.group(2) in ('mesoamerican', 'nativeindian')]
P = '/descr_sounds_accents.txt'; lines = rd(LIVE + P).split('\n'); out = []; moved = []
for l in lines:
    m = re.match(r'^(\s*factions\s+)(.*)$', l)
    if m:
        fl = [x.strip() for x in m.group(2).split(',') if x.strip()]
        moved += [x for x in fl if x in amer]; l = m.group(1) + ', '.join(x for x in fl if x not in amer)
    out.append(l)
missing = [x for x in amer if x not in moved]
out = [l for l in out]
while out and not out[-1].strip(): out.pop()
out += ['', '; Cultures thread 2026-12-05: Kingdoms Native recordings (sounds/Voice pack) for mesoamerican + nativeindian factions', 'accent Native', '    factions ' + ', '.join(amer), '']
open(OUT + '/data' + P, 'w', encoding='latin-1', newline='').write(CR.join(out)); base[P] = sha(LIVE + P)
rep['native_factions'] = len(amer); rep['moved_from_other_accents'] = len(moved); rep['were_unmapped'] = missing
json.dump({'base': base, 'new_files': new_files, 'report': rep}, open(OUT + '/BASE.json', 'w'), indent=1)
print(json.dumps(rep, indent=1))
