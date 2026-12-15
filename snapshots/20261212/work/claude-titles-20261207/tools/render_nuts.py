"""Render dlva_titles.nut and dlva_offices.nut only (script-only updates after the data is live).
  python render_nuts.py <live data dir> <out dir>"""
import sys, os, re
D, OUT = sys.argv[1:3]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from offices import G, group
sm = open(os.path.join(D, 'descr_sm_factions.txt'), 'rb').read().decode('latin-1')
fac = [(m.group(1), m.group(2), m.group(3)) for m in re.finditer(r'(?ms)^faction\s+(\w+).*?^\s*culture\s+(\w+).*?^\s*religion\s+(\w+)', sm) if m.group(1) != 'slave']
FG = {f: group(f, c, r) for f, c, r in fac}
os.makedirs(os.path.join(OUT, 'script', 'modules'), exist_ok=True)
nut = open(os.path.join(HERE, 'dlva_offices.nut.in'), encoding='utf-8').read()
nut = nut.replace('@@GROUPS@@', '[' + ', '.join('"%s"' % g for g in G) + ']')
nut = nut.replace('@@FACTION_GROUP@@', '{\n' + ',\n'.join('    %s = "%s"' % (f, g) for f, g in FG.items()) + '\n}')
open(os.path.join(OUT, 'script', 'modules', 'dlva_offices.nut'), 'w', encoding='utf-8', newline='\n').write(nut)
t = open(os.path.join(HERE, 'dlva_titles.nut.in'), encoding='utf-8').read()
open(os.path.join(OUT, 'script', 'modules', 'dlva_titles.nut'), 'w', encoding='utf-8', newline='\n').write(t)
print('rendered 2 nuts,', len(FG), 'factions')
