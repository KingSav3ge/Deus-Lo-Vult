"""Settlement titles (Claude, 2026-12-07). Ian: every settlement needs a "lord of" ancillary whose title follows
the culture and faith in charge.
One ancillary per live settlement, dlva_title_<settlement>, Type dlva_title. Its text in export_ancillaries is a
neutral fallback ("Lord of X"). The script module dlva_titles.nut grants it to the settlement's governor and
renames the record live (displayName, description, image) for the owner's culture, faith and the settlement's
size, e.g. Count of Paris, Emir of Aleppo, Archon of Nicaea, Knyaz of Novgorod, Bek of Sarai, Tlatoani of Texcoco.
One record per settlement has one holder at a time, so renaming the shared record is safe.
  python build_titles.py <live data dir> <out dir>
Writes <out>/export_descr_ancillaries.txt, <out>/text/english/export_ancillaries.txt, <out>/script/modules/dlva_titles.nut"""
import sys, os, re, json
D, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
rd = lambda p: open(os.path.join(D, p), 'rb').read().decode('latin-1')
def u16(p):
    b = open(os.path.join(D, p), 'rb').read(); assert b[:2] == b'\xff\xfe', p
    return b[2:].decode('utf-16-le')

# --- live settlements (descr_regions block: region, [legion:], settlement, faction, rebels, r g b)
lines = [l.split(';')[0].strip() for l in rd(r'world\maps\base\descr_regions.txt').replace('\r', '').split('\n')]
lines = [l for l in lines if l]
setts = []
for i, l in enumerate(lines):
    if re.fullmatch(r'\d+\s+\d+\s+\d+', l) and i >= 4:
        s = lines[i - 3]
        if re.fullmatch(r'[\w-]+', s) and s not in setts: setts.append(s)
names = {m.group(1): m.group(2).strip() for m in re.finditer(r'(?m)^\{([^}]+)\}([^\r\n]*)', u16(r'text\english\imperial_campaign_regions_and_settlement_names.txt'))}
assert len(setts) > 800, len(setts)

# --- EDAN
p = os.path.join(D, 'export_descr_ancillaries.txt')
t = rd('export_descr_ancillaries.txt')
if 'Type dlva_title' in t: sys.exit('titles already in EDAN')
nl = '\r\n'
A = [';==== DLVA settlement titles (work/claude-titles-20261207): granted and renamed by script/modules/dlva_titles.nut ====']
for s in setts:
    k = 'dlva_title_' + s
    A += ['Ancillary ' + k, '    Type dlva_title', '    Transferable  0', '    Image court_noble.tga',
          '    Description %s_desc' % k, '    EffectsDescription dlva_title_effects_desc',
          '    Effect Loyalty  1', '    Effect Law  1', '']
# ruler and heir titles, one pair per faction
sys.path.insert(0, HERE)
from ruler_titles import ruler_titles
sm = rd('descr_sm_factions.txt')
fac = [(m.group(1), m.group(2), m.group(3)) for m in re.finditer(r'(?ms)^faction\s+(\w+).*?^\s*culture\s+(\w+).*?^\s*religion\s+(\w+)', sm) if m.group(1) != 'slave']
exp = {m.group(1): m.group(2).strip() for m in re.finditer(r'(?m)^\{([^}]+)\}([^\r\n]*)', u16(r'text\english\expanded.txt'))}
RT = []
for f, cu, re_ in fac:
    realm = exp.get(f.upper(), f.replace('_', ' ').title())
    r, h = ruler_titles(f, cu, re_, realm)
    RT.append((f, r, h, realm))
    img = 'muslim_man_noble.tga' if re_ in ('islam', 'shia', 'ibadi') else 'court_noble.tga'
    for kind, eff in (('ruler', ('Authority', 1)), ('heir', ('Loyalty', 1))):
        k = 'dlva_%s_%s' % (kind, f)
        A += ['Ancillary ' + k, '    Type dlva_%s_title' % kind, '    Transferable  0', '    Image ' + img,
              '    Description %s_desc' % k, '    EffectsDescription dlva_%s_effects_desc' % kind, '    Effect %s  %d' % eff, '']
i = re.search(r'(?m)^Trigger[ \t]', t).start()
t = t[:i] + nl.join(A) + nl + t[i:]
os.makedirs(os.path.join(OUT, 'text', 'english'), exist_ok=True)
open(os.path.join(OUT, 'export_descr_ancillaries.txt'), 'wb').write(t.encode('latin-1'))

# --- text (fallback names; the script overrides them per owner)
b = open(os.path.join(D, 'text', 'english', 'export_ancillaries.txt'), 'rb').read(); s = b[2:].decode('utf-16-le')
if '{dlva_title_effects_desc}' in s: sys.exit('title text already present')
tn = '\r\n' if '\r\n' in s else '\n'
add = ['{dlva_title_effects_desc}\t+1 Loyalty, +1 Law']
for x in setts:
    disp = names.get(x, x.replace('_', ' '))
    add += ['{dlva_title_%s}\tLord of %s' % (x, disp),
            '{dlva_title_%s_desc}\tHe holds %s and its lands in his liege\'s name, answering for its rents, its justice and its walls.' % (x, disp)]
add += ['{dlva_ruler_effects_desc}\t+1 Authority', '{dlva_heir_effects_desc}\t+1 Loyalty']
for f, r, h, realm in RT:
    add += ['{dlva_ruler_%s}\t%s' % (f, r), '{dlva_ruler_%s_desc}\tThe rule of %s, held by its sovereign and passed to his successor.' % (f, realm),
            '{dlva_heir_%s}\t%s' % (f, h), '{dlva_heir_%s_desc}\tThe acknowledged successor to the rule of %s.' % (f, realm)]
s = s.rstrip('\r\n') + tn + tn.join(add) + tn
import csv
with open(os.path.join(OUT, 'TITLE-NAMES.csv'), 'w', encoding='utf-8', newline='') as fh:
    w = csv.writer(fh); w.writerow(['kind', 'ancillary', 'faction_or_settlement', 'shown_as'])
    for f, r, h, realm in RT: w.writerow(['ruler', 'dlva_ruler_' + f, f, r]); w.writerow(['heir', 'dlva_heir_' + f, f, h])
    for x in setts: w.writerow(['settlement', 'dlva_title_' + x, x, 'Lord of %s (renamed in game for the owner)' % names.get(x, x)])
open(os.path.join(OUT, 'text', 'english', 'export_ancillaries.txt'), 'wb').write(b'\xff\xfe' + s.encode('utf-16-le'))

# --- script module
os.makedirs(os.path.join(OUT, 'script', 'modules'), exist_ok=True)
nut = open(os.path.join(HERE, 'dlva_titles.nut.in'), encoding='utf-8').read()
open(os.path.join(OUT, 'script', 'modules', 'dlva_titles.nut'), 'w', encoding='utf-8', newline='\n').write(nut)
json.dump({'settlements': len(setts), 'ancillaries': len(setts)}, open(os.path.join(OUT, 'BUILD.json'), 'w'), indent=1)
print('titles: %d settlements -> %d ancillaries, %d text keys' % (len(setts), len(setts), len(add)))
