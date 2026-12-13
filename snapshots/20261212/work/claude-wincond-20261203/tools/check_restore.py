"""Validate stage-restore trigger references against live (and the stage's own EDB/EDA)."""
import re, sys, os
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
M = os.path.join(GAME, r'mods\Deus_Lo_Vult_Ascendance_Beta_1180\data')
ST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'stage-restore', 'data')
def rd(p):
    b = open(p, 'rb').read()
    if b[:2] in (b'\xff\xfe', b'\xfe\xff'): return b.decode('utf-16')
    return b.decode('latin-1')
def nocom(t): return re.sub(r';[^\n]*', '', t)
edb = nocom(rd(os.path.join(ST, 'export_descr_buildings.txt')))
levels = set()
for m in re.findall(r'(?m)^\s*levels\s+(.+)$', edb): levels.update(m.split())
smf = rd(os.path.join(M, 'descr_sm_factions.txt'))
facs = set(re.findall(r'(?m)^faction\s+(\w+)', smf)); cults = set(re.findall(r'(?m)^\s*culture\s+(\w+)', smf))
rels = set(re.findall(r'(?m)^\s*(\w+)\s*$', nocom(rd(os.path.join(M, 'descr_religions.txt')))))
cs = rd(os.path.join(M, r'world\maps\campaign\imperial_campaign\campaign_script.txt'))
types = set(re.findall(r'(?mi)^\s*Type\s+(\w+)', rd(os.path.join(ST, 'export_descr_ancillaries.txt'))))
CHECKS = [(r'(?:SettlementBuildingExists|GovernorBuildingExists)\s*>=?\s*(\w+)', levels, 'building level'),
          (r'SettlementBuildingFinished\s*=?\s*(\w+)', levels, 'building level'),
          (r'(?:FactionType|CharFactionType|TargetFactionType|GeneralFoughtFaction)\s+(\w+)', facs, 'faction'),
          (r'GeneralFoughtCulture\s+(\w+)', cults, 'culture'),
          (r'(?:CharacterReligion|FactionReligion)\s+(\w+)', rels, 'religion'),
          (r'HasAncType\s+(\w+)', types, 'ancillary type')]
bad = 0
for f in ('export_descr_character_traits.txt', 'export_descr_ancillaries.txt'):
    t = rd(os.path.join(ST, f)); tr = t[t.index('DLVA 2026-12-05 triggers'):]
    for rx, pool, what in CHECKS:
        for v in sorted(set(re.findall(rx, tr))):
            if v not in pool: print('%s: unknown %s %s' % (f, what, v)); bad += 1
    for c in sorted(set(re.findall(r'I_EventCounter\s+(\w+)', tr))):
        print('%s: counter %s %s' % (f, c, 'set by campaign_script' if re.search(r'\b%s\b' % c, cs) else 'NOT SET'))
print('problems:', bad)
