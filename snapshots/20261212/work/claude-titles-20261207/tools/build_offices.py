"""Military offices (Claude, 2026-12-07). Ian: military offices are a route for placing historical nobles
(Marshal, General of the Army, Constable, Megas Domestikos, Atabeg, Amir al-Jaysh ...); culture/faith-aware
names, one holder per faction office.
  python build_offices.py <live data dir> <out dir>
Writes <out>/export_descr_ancillaries.txt, <out>/text/english/export_ancillaries.txt,
<out>/script/modules/dlva_offices.nut and <out>/OFFICE-NAMES.csv (per faction, for descr_strat placement)."""
import sys, os, re, csv, json
D, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from offices import OFFICES, G, EFFECTS, EFF_TEXT, DESC, group
rd = lambda p: open(os.path.join(D, p), 'rb').read().decode('latin-1')

t = rd('export_descr_ancillaries.txt')
if 'Type dlva_office' in t: sys.exit('offices already in EDAN')
A = [';==== DLVA military offices (work/claude-titles-20261207): appointed by script/modules/dlva_offices.nut ====']
for g, names in G.items():
    for o in OFFICES:
        k = 'dlva_office_%s_%s' % (o, g)
        A += ['Ancillary ' + k, '    Type dlva_office_%s' % o, '    Transferable  0', '    Image tokus_marshall.tga',
              '    Description dlva_office_%s_desc' % o, '    EffectsDescription dlva_office_%s_effects_desc' % o]
        A += ['    Effect %s  %d' % e for e in EFFECTS[o]] + ['']
i = re.search(r'(?m)^Trigger[ \t]', t).start()
t = t[:i] + '\r\n'.join(A) + '\r\n' + t[i:]
os.makedirs(os.path.join(OUT, 'text', 'english'), exist_ok=True)
open(os.path.join(OUT, 'export_descr_ancillaries.txt'), 'wb').write(t.encode('latin-1'))

b = open(os.path.join(D, 'text', 'english', 'export_ancillaries.txt'), 'rb').read(); s = b[2:].decode('utf-16-le')
if '{dlva_office_commander_desc}' in s: sys.exit('office text already present')
nl = '\r\n' if '\r\n' in s else '\n'
add = []
for o in OFFICES: add += ['{dlva_office_%s_desc}\t%s' % (o, DESC[o]), '{dlva_office_%s_effects_desc}\t%s' % (o, EFF_TEXT[o])]
for g, names in G.items():
    for o, n in zip(OFFICES, names): add.append('{dlva_office_%s_%s}\t%s' % (o, g, n))
s = s.rstrip('\r\n') + nl + nl.join(add) + nl
open(os.path.join(OUT, 'text', 'english', 'export_ancillaries.txt'), 'wb').write(b'\xff\xfe' + s.encode('utf-16-le'))

sm = rd('descr_sm_factions.txt')
fac = [(m.group(1), m.group(2), m.group(3)) for m in re.finditer(r'(?ms)^faction\s+(\w+).*?^\s*culture\s+(\w+).*?^\s*religion\s+(\w+)', sm) if m.group(1) != 'slave']
FG = {f: group(f, c, r) for f, c, r in fac}
nut = open(os.path.join(HERE, 'dlva_offices.nut.in'), encoding='utf-8').read()
nut = nut.replace('@@GROUPS@@', '[' + ', '.join('"%s"' % g for g in G) + ']')
nut = nut.replace('@@FACTION_GROUP@@', '{\n' + ',\n'.join('    %s = "%s"' % (f, g) for f, g in FG.items()) + '\n}')
os.makedirs(os.path.join(OUT, 'script', 'modules'), exist_ok=True)
open(os.path.join(OUT, 'script', 'modules', 'dlva_offices.nut'), 'w', encoding='utf-8', newline='\n').write(nut)
with open(os.path.join(OUT, 'OFFICE-NAMES.csv'), 'w', encoding='utf-8', newline='') as fh:
    w = csv.writer(fh); w.writerow(['faction', 'office', 'ancillary', 'shown_as'])
    for f, g in FG.items():
        for o, n in zip(OFFICES, G[g]): w.writerow([f, o, 'dlva_office_%s_%s' % (o, g), n])
print('offices: %d groups x 3 = %d ancillaries, %d factions mapped' % (len(G), len(G) * 3, len(FG)))
