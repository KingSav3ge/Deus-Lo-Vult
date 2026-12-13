"""Front-end buttons for the all 187 factions after the Religious War logo restyle (bbstyle/out5).
Source = the live sprites: logo_index / small_logo_index of each faction, cropped from the live pages using the live
strategy.sd.xml / shared.sd.xml rects. symbol48 = full BB logo, symbol24 = shield-only small logo (as in ../bb).
Replaces live buttons (BASE.json live hashes, install.py backs up). Writes stage/, BASE.json, compare.png."""
import os, json, hashlib, shutil, random, xml.etree.ElementTree as ET
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, '..', 'build_stage.py')).read()
exec(src[src.index("VAR = ["):src.index("fac = []")])
exec(src[src.index("def compose"):src.index("live = {}")])
SIZE['24'] = ((32, 41), (28, 30))
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
U = os.path.join(D, 'ui')
IDS = [l.split(';')[0].split()[1].rstrip(',') for l in open(os.path.join(D, 'descr_sm_factions.txt'), encoding='latin-1') if len(l.split(';')[0].split()) > 1 and l.split(';')[0].split()[0] == 'faction']
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
logo, small = {}, {}; cur = None
for l in open(os.path.join(D, 'descr_sm_factions.txt'), encoding='latin-1'):
    w = l.split(';')[0].split()
    if len(w) > 1 and w[0] == 'faction': cur = w[1].rstrip(',')
    elif len(w) > 1 and w[0] == 'logo_index' and cur: logo.setdefault(cur, w[1])
    elif len(w) > 1 and w[0] == 'small_logo_index' and cur: small.setdefault(cur, w[1])
def rects(xmlf):
    r = {}
    for pg in ET.parse(os.path.join(U, xmlf)).getroot().iter('page'):
        for s in pg.iter('sprite'): r[s.get('name')] = (pg.get('file'), *(int(s.get(k)) for k in 'xywh'))
    return r
R = {**rects('strategy.sd.xml'), **{('S', k): v for k, v in rects('shared.sd.xml').items()}}
pages = {}
def crop(rect):
    fn, x, y, w, h = rect
    if fn not in pages: pages[fn] = Image.open(os.path.join(U, fn)).convert('RGBA')
    c = pages[fn].crop((x, y, x + w, y + h)); return c.crop(c.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox())
if os.path.isdir(os.path.join(HERE, 'stage')): shutil.rmtree(os.path.join(HERE, 'stage'))
base = {}; new = 0; problems = {}; made = {}
for f in IDS:
    b, s = R.get(logo.get(f)), R.get(('S', small.get(f)))
    if not b or not s or not logo.get(f, '').startswith('FACTION_LOGO_BB_'): problems[f] = (logo.get(f), small.get(f)); continue
    vs = {'48': variants(crop(b), '48'), '24': variants(crop(s), '24')}; made[f] = vs
    for sz in SIZE:
        for v in VAR:
            rel = 'menu/symbols/fe_buttons_%s/symbol%s_%s%s.tga' % (sz, sz, f, v)
            save_tga(vs[sz][v], os.path.join(HERE, 'stage', 'data', *rel.split('/')))
            live = os.path.join(D, *rel.split('/'))
            if os.path.exists(live): base[rel] = sha(live)
            else: new += 1
json.dump(base, open(os.path.join(HERE, 'BASE.json'), 'w'), indent=1)
random.seed(11); sample = sorted(random.sample(sorted(made), min(36, len(made))))
cols, cw, ch = 3, 230, 80
cs = Image.new('RGBA', (cols * cw, ((len(sample) + cols - 1) // cols) * ch + 14), (46, 42, 38, 255)); dr = ImageDraw.Draw(cs)
dr.text((4, 1), 'each cell: live 48, live 24  |  new 48, new 24', fill=(200, 190, 170, 255))
for i, f in enumerate(sample):
    x, y = (i % cols) * cw + 4, (i // cols) * ch + 14; dr.text((x, y), f[:30], fill=(230, 220, 200, 255))
    for j, sz in enumerate(('48', '24')):
        p = os.path.join(D, 'menu', 'symbols', 'fe_buttons_' + sz, 'symbol%s_%s.tga' % (sz, f))
        if os.path.exists(p): cs.alpha_composite(Image.open(p).convert('RGBA'), (x + [0, 62][j], y + 14))
    cs.alpha_composite(made[f]['48'][''], (x + 110, y + 14)); cs.alpha_composite(made[f]['24'][''], (x + 172, y + 14))
cs.resize((cs.width * 2, cs.height * 2), Image.NEAREST).convert('RGB').save(os.path.join(HERE, 'compare.png'))
print('ids', len(IDS), 'made', len(made), 'files', len(made) * 8, 'replace', len(base), 'new', new, 'problems', problems)
