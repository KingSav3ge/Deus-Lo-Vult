"""FE buttons for the 9 community factions from their new arms (Factions thread, bbstyle/new9, live sm_factions 2fb0d42a).
Same generator and Religious War style as ../rw: symbol48 = full logo (<f>_big.png), symbol24 = shield only (<f>_small.png),
fe_buttons_24 canvas 32x41, fe_buttons_48 canvas 59x59, variants base/_grey/_roll/_select.
Replaces the live buttons (BASE.json = live hashes; install.py backs up). Writes stage/, BASE.json, compare.png.
  py -3.13 build_stage.py"""
import os, json, hashlib, shutil
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, '..', 'build_stage.py')).read()
exec(src[src.index("VAR = ["):src.index("fac = []")])
exec(src[src.index("def compose"):src.index("live = {}")])
SIZE['24'] = ((32, 41), (28, 30))   # as in ../rw
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
ART = os.path.join(HERE, '..', '..', 'claude-faction-placement-20261203', 'bbstyle', 'new9')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
SM = sha(os.path.join(D, 'descr_sm_factions.txt'))
assert SM.startswith('2fb0d42a'), 'descr_sm_factions changed: ' + SM[:8]
NEW9 = sorted(json.load(open(os.path.join(ART, 'plan.json'))))
ids = [l.split(';')[0].split()[1].rstrip(',') for l in open(os.path.join(D, 'descr_sm_factions.txt'), encoding='latin-1')
       if len(l.split(';')[0].split()) > 1 and l.split(';')[0].split()[0] == 'faction']
missing = [f for f in NEW9 if f not in ids]
assert not missing, missing
def load(p):
    im = Image.open(p).convert('RGBA'); return im.crop(im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox())
if os.path.isdir(os.path.join(HERE, 'stage')): shutil.rmtree(os.path.join(HERE, 'stage'))
base, made, new = {}, {}, []
for f in NEW9:
    vs = {'48': variants(load(os.path.join(ART, f + '_big.png')), '48'), '24': variants(load(os.path.join(ART, f + '_small.png')), '24')}
    made[f] = vs
    for sz in SIZE:
        for v in VAR:
            rel = 'menu/symbols/fe_buttons_%s/symbol%s_%s%s.tga' % (sz, sz, f, v)
            save_tga(vs[sz][v], os.path.join(HERE, 'stage', 'data', *rel.split('/')))
            live = os.path.join(D, *rel.split('/'))
            if os.path.exists(live): base[rel] = sha(live)
            else: new.append(rel)
json.dump(base, open(os.path.join(HERE, 'BASE.json'), 'w'), indent=1)
cw, ch = 330, 80
cs = Image.new('RGBA', (cw, len(NEW9) * ch + 14), (46, 42, 38, 255)); dr = ImageDraw.Draw(cs)
dr.text((4, 1), 'live 48, live 24  |  new 48 (base, select)  |  new 24 (base, roll)', fill=(200, 190, 170, 255))
for i, f in enumerate(NEW9):
    x, y = 4, i * ch + 14; dr.text((x, y), f, fill=(230, 220, 200, 255))
    for j, sz in enumerate(('48', '24')):
        p = os.path.join(D, 'menu', 'symbols', 'fe_buttons_' + sz, 'symbol%s_%s.tga' % (sz, f))
        if os.path.exists(p): cs.alpha_composite(Image.open(p).convert('RGBA'), (x + [0, 62][j], y + 14))
    cs.alpha_composite(made[f]['48'][''], (x + 104, y + 14)); cs.alpha_composite(made[f]['48']['_select'], (x + 166, y + 14))
    cs.alpha_composite(made[f]['24'][''], (x + 232, y + 14)); cs.alpha_composite(made[f]['24']['_roll'], (x + 270, y + 14))
cs.resize((cs.width * 2, cs.height * 2), Image.NEAREST).convert('RGB').save(os.path.join(HERE, 'compare.png'))
sizes = {sz: Image.open(os.path.join(HERE, 'stage', 'data', 'menu', 'symbols', 'fe_buttons_' + sz, 'symbol%s_%s.tga' % (sz, NEW9[0]))).size for sz in SIZE}
print('factions', len(made), 'files', len(made) * 8, 'replace', len(base), 'new', len(new), 'sizes', sizes, 'sm', SM[:8])
