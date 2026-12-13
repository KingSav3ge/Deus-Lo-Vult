"""Battle Balance-style front-end buttons for every faction (Ian's logo standard, 12-05).
symbol48 (59x59): the BB big logo (shield + banner, 70x60) fitted, centred, no ring.
symbol24 (32x41): the BB small logo (shield only, 32x32) - the banner version leaves the shield ~14 px wide, unreadable.
Same variants as ../build_stage.py (grey, roll, select glow). Replaces every live button (backed up via BASE.json);
names not loose in the mod are added. Writes stage/, BASE.json, compare.png, REPORT.md."""
import os, json, hashlib, shutil, random
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, '..', 'build_stage.py')).read()
exec(src[src.index("VAR = ["):src.index("fac = []")])
exec(src[src.index("def compose"):src.index("live = {}")])
SIZE['24'] = ((32, 41), (28, 30))
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
O2 = r'C:\Users\ian_c\Documents\DLVA\work\claude-faction-placement-20261203\bbstyle\out2'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
fac = []
for l in open(os.path.join(D, 'descr_sm_factions.txt'), encoding='latin-1'):
    w = l.split(';')[0].split()
    if len(w) > 1 and w[0] == 'faction': fac.append(w[1].rstrip(','))
if os.path.isdir(os.path.join(HERE, 'stage')): shutil.rmtree(os.path.join(HERE, 'stage'))
base = {}; new = 0; missing = []; made = {}
def load(p):
    im = Image.open(p).convert('RGBA'); return im.crop(im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox())
for f in fac:
    pb, ps = os.path.join(O2, f + '_big.png'), os.path.join(O2, f + '_small.png')
    if not (os.path.exists(pb) and os.path.exists(ps)): missing.append(f); continue
    vs = {'48': variants(load(pb), '48'), '24': variants(load(ps), '24')}; made[f] = vs
    for sz in SIZE:
        for v in VAR:
            rel = 'menu/symbols/fe_buttons_%s/symbol%s_%s%s.tga' % (sz, sz, f, v)
            save_tga(vs[sz][v], os.path.join(HERE, 'stage', 'data', *rel.split('/')))
            live = os.path.join(D, *rel.split('/'))
            if os.path.exists(live): base[rel] = sha(live)
            else: new += 1
json.dump(base, open(os.path.join(HERE, 'BASE.json'), 'w'), indent=1)
# contact sheet: 40 factions, live 48/24 then new 48/24
random.seed(5); sample = sorted(random.sample(sorted(made), min(40, len(made))))
cols = 4; cw, ch = 230, 80
cs = Image.new('RGBA', (cols * cw, ((len(sample) + cols - 1) // cols) * ch + 14), (46, 42, 38, 255)); dr = ImageDraw.Draw(cs)
dr.text((4, 1), 'each cell: live 48, live 24  |  new 48, new 24', fill=(200, 190, 170, 255))
for i, f in enumerate(sample):
    x, y = (i % cols) * cw + 4, (i // cols) * ch + 14; dr.text((x, y), f[:30], fill=(230, 220, 200, 255))
    for j, (sz, im) in enumerate([('48', None), ('24', None)]):
        p = os.path.join(D, 'menu', 'symbols', 'fe_buttons_' + sz, 'symbol%s_%s.tga' % (sz, f))
        if os.path.exists(p): cs.alpha_composite(Image.open(p).convert('RGBA'), (x + [0, 62][j], y + 14))
    cs.alpha_composite(made[f]['48'][''], (x + 110, y + 14)); cs.alpha_composite(made[f]['24'][''], (x + 172, y + 14))
    dr.line((x + 100, y + 14, x + 100, y + 72), fill=(120, 110, 100, 255))
cs = cs.resize((cs.width * 2, cs.height * 2), Image.NEAREST).convert('RGB'); cs.save(os.path.join(HERE, 'compare.png'))
R = ['# BB-style front-end buttons', '', 'factions %d, with BB art %d, staged files %d (replace %d live, new %d)' %
     (len(fac), len(made), len(made) * 8, len(base), new), 'symbol24 uses the shield-only small logo; symbol48 the shield+banner.',
     '', 'No out2 PNG: ' + (', '.join(missing) or 'none')]
open(os.path.join(HERE, 'REPORT.md'), 'w').write('\n'.join(R) + '\n'); print('\n'.join(R))
