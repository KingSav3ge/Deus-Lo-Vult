"""EBII ideas rebuilt as DLVA's own systems (Claude, 2026-12-09). Ian approved bringing in EBII material.
  python build_ebii.py <live data dir> <out dir>
 1. Climes: hidden clime labels set each turn by script/modules/dlva_climes.nut from the live tile climate (no region
    indices), acclimatisation traits earned on campaign, Hard Country / Familiar Ground for generals in the field.
 2. Provincial great offices: dlva_province_<key city>, one per province (tools/provinces.py), granted to the governor of
    the key city by script/modules/dlva_provinces.nut and named by the faction's culture group; a Chancellor holding
    one may become Lord Palatine.
Writes EDCT, EDAN, text/english/export_VnVs.txt + export_ancillaries.txt, script/modules/dlva_climes.nut + dlva_provinces.nut."""
import sys, os, re
D, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'claude-titles-20261207', 'tools'))
from provinces import P, WORD
from offices import group
rd = lambda p: open(os.path.join(D, p), 'rb').read().decode('latin-1').replace('\r\n', '\n')
u16 = lambda p: open(os.path.join(D, 'text', 'english', p), 'rb').read().decode('utf-16').replace('\r\n', '\n')
c, a = rd('export_descr_character_traits.txt'), rd('export_descr_ancillaries.txt')
v, at = u16('export_VnVs.txt'), u16('export_ancillaries.txt')
if 'DLVA_Clime_Arid' in c or 'Type dlva_province' in a: sys.exit('EBII stage already in live files')
if 'Palatine_Career' not in c: sys.exit('needs the careers expansion (Palatine_Career) live')

# ---- provinces resolved on display names ----------------------------------------------------------------
reg = re.sub(r';.*', '', rd('world/maps/base/descr_regions.txt'))
L = [l for l in reg.split('\n') if l.strip()]
setts = [L[i + 2].strip() if L[i + 1].strip().startswith('legion') else L[i + 1].strip() for i, l in enumerate(L) if not l[0].isspace()]
disp = dict(re.findall(r'\{([^}]+)\}[ \t]*([^\n]*)', u16('imperial_campaign_regions_and_settlement_names.txt')))
byd = {}
for s in setts: byd.setdefault(disp.get(s, '').strip().lower(), s)
PROV, miss = [], []
for prov, keys in P:
    k = next((byd[x.lower()] for x in keys if x.lower() in byd), None)
    if k and all(k != q[0] for q in PROV): PROV.append((k, prov, disp.get(k, k).strip()))
    else: miss.append(prov)

# ---- EDCT -------------------------------------------------------------------------------------------------
CL = [('Arid', 'Desert', 'the desert', 'desert and dry country'), ('Steppe', 'Steppe', 'the steppe', 'the open steppe'),
      ('Cold', 'Cold', 'the cold north', 'the cold northern forests'), ('Mountain', 'Mountain', 'the mountains', 'mountain country'),
      ('Tropical', 'Tropical', 'the tropics', 'jungle and tropical country')]
ACC = {'Desert': ('Desert Campaigner', 'Desert Veteran'), 'Steppe': ('Steppe Campaigner', 'Steppe Veteran'), 'Cold': ('Winter Campaigner', 'Northern Veteran'),
       'Mountain': ('Mountain Campaigner', 'Mountain Veteran'), 'Tropical': ('Jungle Campaigner', 'Tropical Veteran')}
TR, TXT = ['', ';==== DLVA climes (Claude 2026-12-09, after EBII region labels; work/claude-ebii-careers-20261209) ===='], []
def lvl(name, thr, effs=(), gain=False):
    out = ['    Level ' + name, '        Description %s_desc' % name, '        EffectsDescription %s_effects_desc' % name]
    if gain: out.append('        GainMessage %s_gain_desc' % name)
    return out + ['        Threshold  %d' % thr, ''] + ['        Effect %s %d' % e for e in effs] + ['']
for lab, acc, where, land in CL:
    t = 'DLVA_Clime_' + lab
    TR += [';------------------------------------------', 'Trait ' + t, '    Characters family', '    Hidden', ''] + lvl(t + '_1', 1)
    TXT += [(t + '_1', 'In ' + where, 'This lord is campaigning in %s.' % land, 'Campaigning in %s' % land, None)]
    t = 'DLVA_Acclim_' + acc; n1, n2 = ACC[acc]
    TR += [';------------------------------------------', 'Trait ' + t, '    Characters family', ''] + lvl(t + '_1', 2, gain=True) + lvl(t + '_2', 6, gain=True)
    TXT += [(t + '_1', n1, 'He has learned the ways of %s: where to find water and forage, when to march and when to rest.' % land,
             'Spares his army hardship in %s' % land, 'Seasons of campaigning have taught him how to keep an army whole in %s.' % land),
            (t + '_2', n2, 'Few know %s as he does. His men trust him to lead them through it, and enemies who meet him there fight on his ground.' % land,
             'Spares his army hardship in %s; leads on Familiar Ground there' % land, 'He is now a veteran of %s.' % land)]
if not re.search(r'(?m)^Trait immortality\s*$', c):   # engine looks this trait up at every birth and marriage (12-09 test log)
    TR += [';------------------------------------------', 'Trait immortality', '    Characters family', '    Hidden', ''] + lvl('immortality_1', 1)
    TXT += [('immortality_1', 'Immortality', 'Engine placeholder; never granted.', 'None', None)]
TR += [';------------------------------------------', 'Trait DLVA_Clime_Hardship', '    Characters family', ''] + lvl('DLVA_Clime_Hardship_1', 1, [('TroopMorale', -1)])
TR += [';------------------------------------------', 'Trait DLVA_Clime_Familiar', '    Characters family', ''] + lvl('DLVA_Clime_Familiar_1', 1, [('Command', 1), ('TroopMorale', 1)])
TXT += [('DLVA_Clime_Hardship_1', 'Hard Country', 'Heat, cold, thin air or fever wear on an army led by a man who does not know this land.', '-1 Troop Morale while his army is in a clime he is not used to', None),
        ('DLVA_Clime_Familiar_1', 'Familiar Ground', 'He leads his army through country he knows well, and his men take heart from it.', '+1 Command, +1 Troop Morale while his army is in a clime he knows', None)]
i = c.index('\nTrigger ')
c = c[:i].rstrip('\n') + '\n' + '\n'.join(TR) + '\n' + c[i:]
def trig(name, conds, acts):
    return ['Trigger ' + name, '    WhenToTest CharacterTurnEnd', '', '    Condition ' + conds[0]] + ['          and ' + x for x in conds[1:]] + [''] + \
           ['    Affects %s  %d  Chance  %d' % x for x in acts] + ['', ';------------------------------------------']
T = ['', ';==== DLVA climes and provincial offices (Claude 2026-12-09, work/claude-ebii-careers-20261209) ====', ';------------------------------------------']
for lab, acc, _, _ in CL:
    T += trig('dlva_acclim_' + acc.lower(), ['AgentType = family', 'Trait DLVA_Clime_%s = 1' % lab, 'not EndedInSettlement', 'RandomPercent < 20'], [('DLVA_Acclim_' + acc, 1, 100)])
T += trig('dlva_career_province_governor', ['AgentType = family', 'HasAncType dlva_province', 'Trait Path_Governor < 1', 'Trait Path_General < 1'], [('Path_Governor', 1, 100)])
T += trig('dlva_career_palatine_province', ['AgentType = family', 'HasAncType dlva_province', 'Trait Path_Governor = 3', 'RandomPercent < 8'], [('Path_Governor', 4, 100)])
c = c.rstrip('\n') + '\n' + '\n'.join(T) + '\n'

# ---- EDAN + ancillary text --------------------------------------------------------------------------------
A = [';==== DLVA provincial great offices (Claude 2026-12-09, work/claude-ebii-careers-20261209): granted and named by script/modules/dlva_provinces.nut ====']
AT = ['{dlva_province_effects_desc}\t+1 Authority, +1 Law, +5% Tax Collection']
for k, prov, city in PROV:
    A += ['Ancillary dlva_province_' + k, '    Type dlva_province', '    Transferable  0', '    Image court_noble.tga',
          '    Description dlva_province_%s_desc' % k, '    EffectsDescription dlva_province_effects_desc',
          '    Effect Authority  1', '    Effect Law  1', '    Effect TaxCollection  5', '']
    AT += ['{dlva_province_%s}\tDuke of %s' % (k, prov),
           '{dlva_province_%s_desc}\tThe great office of %s, held from %s. Its holder answers for the whole province: its lesser lords, its courts, its levies and its revenues.' % (k, prov, city)]
i = re.search(r'(?m)^Trigger[ \t]', a).start()
a = a[:i] + '\n'.join(A) + '\n' + a[i:]
at = at.rstrip('\n') + '\n' + '\n'.join(AT) + '\n'
V = []
for k, name, desc, eff, gain in TXT:
    if '{%s}' % k in v: sys.exit('VnVs key exists: ' + k)
    V += ['{%s}\t%s' % (k, name), '{%s_desc}\t%s' % (k, desc), '{%s_effects_desc}\t%s' % (k, eff)] + (['{%s_gain_desc}\t%s' % (k, gain)] if gain else [])
v = v.rstrip('\n') + '\n' + '\n'.join(V) + '\n'

# ---- scripts ----------------------------------------------------------------------------------------------
sm = rd('descr_sm_factions.txt')
fac = [(m.group(1), m.group(2), m.group(3)) for m in re.finditer(r'(?ms)^faction\s+(\w+).*?^\s*culture\s+(\w+).*?^\s*religion\s+(\w+)', sm) if m.group(1) != 'slave']
tbl = lambda d: '{\n' + ',\n'.join('    %s = "%s"' % kv for kv in d) + '\n}'
cl = open(os.path.join(HERE, 'dlva_climes.nut.in'), encoding='utf-8').read().replace('@@FACTION_CULTURE@@', tbl([(f, cu) for f, cu, _ in fac]))
pv = open(os.path.join(HERE, 'dlva_provinces.nut.in'), encoding='utf-8').read()
pv = pv.replace('@@PROV@@', '[\n' + ',\n'.join('    ["%s", "%s"]' % (k, prov) for k, prov, _ in PROV) + '\n]')
pv = pv.replace('@@WORD@@', tbl(sorted(WORD.items()))).replace('@@FACTION_GROUP@@', tbl([(f, group(f, cu, r)) for f, cu, r in fac]))
for o in ('text/english', 'script/modules'): os.makedirs(os.path.join(OUT, o), exist_ok=True)
w = lambda p, s: open(os.path.join(OUT, p), 'wb').write(s.replace('\n', '\r\n').encode('latin-1'))
w('export_descr_character_traits.txt', c); w('export_descr_ancillaries.txt', a)
for p, s in (('export_VnVs.txt', v), ('export_ancillaries.txt', at)):
    open(os.path.join(OUT, 'text', 'english', p), 'wb').write(b'\xff\xfe' + s.replace('\n', '\r\n').encode('utf-16-le'))
for n, s in (('dlva_climes.nut', cl), ('dlva_provinces.nut', pv)):
    open(os.path.join(OUT, 'script', 'modules', n), 'w', encoding='utf-8', newline='\n').write(s)
with open(os.path.join(OUT, 'PROVINCES.csv'), 'w', encoding='utf-8') as fh:
    fh.write('ancillary,province,key_city\n' + ''.join('dlva_province_%s,%s,%s\n' % x for x in PROV))
print('EBII stage: 12 clime traits, %d provinces (%d not on the map: %s), EDCT +%d triggers, VnVs +%d, ancillary text +%d'
      % (len(PROV), len(miss), ', '.join(miss), sum(1 for x in T if x.startswith('Trigger')), len(V), len(AT)))
