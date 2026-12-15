"""Structure-audit restore (2026-12-05): files DLVA lacks so the engine falls back to VANILLA (not Kingdoms).
Source: DLV 6.0 (DLVA's lineage: its descr_building_battle, descr_climates, descr_effects, descr_mount are byte-identical).
  - data/descr_campaign_db.xml : live file + the 32 settings DLV 6.0 sets and live lacks (DLV 6.0 values);
                                 bare attribute values quoted (bool=false -> bool="false")
  - data/descr_missions.txt    : DLV 6.0 (the Kingdoms missions file with DLV's larger rewards)
  - data/descr_area_effects.xml, descr_battle_map_movement_modifiers.txt, descr_ik_controller_db.txt,
    descr_building_battle_enums.txt, descr_particle.txt : DLV 6.0 battle-engine files
  - data/world/maps/base/descr_disasters.txt : DLV 6.0 disasters
usage: python build_structfix.py OUTDIR"""
import sys, os, re, json, hashlib, shutil
import xml.etree.ElementTree as ET
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = os.path.join(GAME, r'mods\Deus_Lo_Vult_Ascendance_Beta_1180\data')
SRC = r'C:\Users\ian_c\Documents\DLVA\Sources\DLV 6.0\DLV 6.0\data'
OUT = sys.argv[1]
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None
def fix(s): return re.sub(r'(<\w+\s+\w+)=([^"\s/>]+)', r'\1="\2"', s)
COPY = ['descr_missions.txt', 'descr_area_effects.xml', 'descr_battle_map_movement_modifiers.txt', 'descr_ik_controller_db.txt',
        'descr_building_battle_enums.txt', 'descr_particle.txt', r'world\maps\base\descr_disasters.txt']
base, report = {}, []
for f in COPY:
    live = os.path.join(D, f)
    if os.path.exists(live): sys.exit('%s now exists on live: review before overwriting' % f)
    dst = os.path.join(OUT, 'data', f); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(os.path.join(SRC, f), dst)
    base['data/' + f.replace('\\', '/')] = None; report.append('new  %s  (DLV 6.0 %s)' % (f, sha(dst)[:8]))
# campaign db merge
lp = os.path.join(D, 'descr_campaign_db.xml'); raw = open(lp, 'rb').read().decode('latin-1'); nl = '\r\n' if '\r\n' in raw else '\n'
src = ET.fromstring(fix(open(os.path.join(SRC, 'descr_campaign_db.xml'), encoding='latin-1').read()))
liv = ET.fromstring(fix(raw))
have = {(s.tag, c.tag) for s in liv for c in s}
txt = fix(raw); added = []
# forts keep the behaviour the game has now (buildable, empty ones dismantled); DLV 6.0 had both off - Ian's call
OVERRIDE = {('settlement', 'can_build_forts'): {'bool': 'true'}, ('settlement', 'destroy_empty_forts'): {'bool': 'true'}}
for s in src:
    for c in s:
        if (s.tag, c.tag) in have or list(c): continue
        attrs = ' '.join('%s="%s"' % kv for kv in OVERRIDE.get((s.tag, c.tag), c.attrib).items())
        line = '      <%s %s/>' % (c.tag, attrs)
        m = re.search(r'(?m)^([ \t]*)</%s>' % re.escape(s.tag), txt)
        if not m: sys.exit('section %s not in live' % s.tag)
        txt = txt[:m.start()] + line + ('   <!-- kept at the engine default; DLV 6.0 had false -->' if (s.tag, c.tag) in OVERRIDE else '   <!-- DLV 6.0, restored 2026-12-05 -->') + nl + txt[m.start():]
        added.append('%s/%s %s' % (s.tag, c.tag, attrs))
ET.fromstring(txt)   # must parse
dst = os.path.join(OUT, 'data', 'descr_campaign_db.xml'); open(dst, 'wb').write(txt.encode('latin-1'))
base['data/descr_campaign_db.xml'] = sha(lp)
report.append('patch descr_campaign_db.xml %s -> %s: %d settings added' % (sha(lp)[:8], sha(dst)[:8], len(added)))
report += ['   + ' + a for a in added]
json.dump(base, open(os.path.join(OUT, 'BASE.json'), 'w'), indent=1)
open(os.path.join(OUT, 'REPORT.txt'), 'w').write('\n'.join(report) + '\n')
print('\n'.join(report))
