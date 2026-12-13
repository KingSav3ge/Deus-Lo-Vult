"""Front-end faction buttons: menu/symbols/fe_buttons_24/symbol24_<f>[_grey|_roll|_select].tga (32x41) and
fe_buttons_48/symbol48_<f>[...].tga (59x59), 32-bit RGBA TGA like the existing ones.
Generated from each faction's strategy logo (logo_index sprite in the mod's strategy.sd.xml). Add-only: a name that
exists loose (any case/extension .tga) or in the base packs is left alone. Writes stage/, FE-BUTTONS-REPORT.md,
contact_sheet.png."""
import os, sys, glob, json, collections, xml.etree.ElementTree as ET
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw
sys.path.insert(0, r'C:\Users\ian_c\Documents\DLVA\work\claude-building-art-20261204\tools')
import packreader
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')
U = os.path.join(D, 'ui')
HERE = os.path.dirname(os.path.abspath(__file__)); ST = os.path.join(HERE, 'stage', 'data', 'menu', 'symbols')
VAR = ['', '_grey', '_roll', '_select']
SIZE = {'24': ((32, 41), (28, 37)), '48': ((59, 59), (46, 52))}   # canvas, max logo box

fac = []; logo = {}; cur = None
for l in open(os.path.join(D, 'descr_sm_factions.txt'), encoding='latin-1'):
    w = l.split(';')[0].split()
    if len(w) > 1 and w[0] == 'faction': cur = w[1].rstrip(','); fac.append(cur)
    elif len(w) > 1 and w[0] == 'logo_index' and cur: logo.setdefault(cur, w[1])

# sprite -> page image crop
sprites = {}
for pg in ET.parse(os.path.join(U, 'strategy.sd.xml')).getroot().iter('page'):
    for s in pg.iter('sprite'):
        sprites[s.get('name')] = (pg.get('file'), int(s.get('x')), int(s.get('y')), int(s.get('w')), int(s.get('h')))
pages = {}
def page(fn):
    if fn not in pages:
        for p in (os.path.join(U, fn), os.path.join(U, 'southern_european', 'interface', fn)):
            if os.path.exists(p): pages[fn] = Image.open(p).convert('RGBA'); break
        else: pages[fn] = None
    return pages[fn]
def logo_img(f):
    s = sprites.get(logo.get(f))
    if not s: return None, 'logo_index %s not in strategy.sd.xml' % logo.get(f)
    im = page(s[0])
    if im is None: return None, 'page %s missing' % s[0]
    c = im.crop((s[1], s[2], s[1] + s[3], s[2] + s[4]))
    a = c.getchannel('A')
    if a.getextrema()[1] < 40 or sum(1 for v in a.getdata() if v > 40) < 0.15 * s[3] * s[4]:
        return None, 'sprite %s is blank on %s' % (logo[f], s[0])
    bb = a.point(lambda v: 255 if v > 8 else 0).getbbox()
    return c.crop(bb), None

def compose(lg, size):
    (W, H), (bw, bh) = SIZE[size]
    k = min(bw / lg.width, bh / lg.height)
    l = lg.resize((max(1, round(lg.width * k)), max(1, round(lg.height * k))), Image.LANCZOS)
    x, y = (W - l.width) // 2, (H - l.height) // 2 - (1 if size == '48' else 0)
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    m = Image.new('L', (W, H), 0); m.paste(l.getchannel('A'), (x + 1, y + 2))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(1.6)).point(lambda v: int(v * 0.75)))
    base = sh.copy(); base.alpha_composite(l, (x, y))
    return base, l, (x, y), sh
def variants(lg, size):
    base, l, (x, y), sh = compose(lg, size)
    out = {'': base}
    g = ImageEnhance.Brightness(l.convert('LA').convert('RGBA')).enhance(1.25); g.putalpha(l.getchannel('A'))
    gr = sh.copy(); gr.alpha_composite(g, (x, y)); out['_grey'] = gr
    r = ImageEnhance.Brightness(l).enhance(1.22); r.putalpha(l.getchannel('A'))
    ro = sh.copy(); ro.alpha_composite(r, (x, y)); out['_roll'] = ro
    W, H = base.size
    m = Image.new('L', (W, H), 0); m.paste(l.getchannel('A'), (x, y))
    glow_m = m.filter(ImageFilter.MaxFilter(5 if size == '48' else 3)).filter(ImageFilter.GaussianBlur(2.2 if size == '48' else 1.5))
    col = (150, 185, 255) if size == '48' else (255, 255, 235)
    glow = Image.new('RGBA', (W, H), col + (0,)); glow.putalpha(glow_m.point(lambda v: min(255, int(v * 1.6))))
    se = glow; se.alpha_composite(l, (x, y)); out['_select'] = se
    return out

def save_tga(im, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    im.save(p, format='TGA', compression=None)   # 32-bit uncompressed, like the existing files

live = {}
for sz in SIZE:
    d = os.path.join(D, 'menu', 'symbols', 'fe_buttons_' + sz)
    live[sz] = {n.lower() for n in os.listdir(d)} if os.path.isdir(d) else set()
inpack = set()
for p in sorted(glob.glob(os.path.join(G, 'packs', 'data_*.pack'))):
    for k in packreader.Pack(p).entries:
        if '/fe_buttons_' in k: inpack.add(k.split('/')[-1].lower())
# real source art staged by the sources-reuse thread wins over generated buttons; base data folder counts as present
for m in json.load(open(r'C:\Users\ian_c\Documents\DLVA\work\sources-reuse-20261205\fe-buttons\manifest.json')):
    inpack.add(m['path'].split('/')[-1].lower())
for sz in SIZE:
    gd = os.path.join(G, 'data', 'menu', 'symbols', 'fe_buttons_' + sz)
    if os.path.isdir(gd): inpack |= {n.lower() for n in os.listdir(gd)}
if os.path.isdir(os.path.join(HERE, 'stage')):
    import shutil; shutil.rmtree(os.path.join(HERE, 'stage'))
stats = collections.Counter(); nologo = {}; made = []; sheet = []
for f in fac:
    need = [(sz, v) for sz in SIZE for v in VAR
            if ('symbol%s_%s%s.tga' % (sz, f, v)).lower() not in live[sz] | inpack]
    stats['have'] += 8 - len(need)
    if not need: continue
    lg, why = logo_img(f)
    if lg is None: nologo[f] = why; stats['no_logo_files'] += len(need); continue
    vs = {sz: variants(lg, sz) for sz in SIZE}
    for sz, v in need:
        save_tga(vs[sz][v], os.path.join(ST, 'fe_buttons_' + sz, 'symbol%s_%s%s.tga' % (sz, f, v)))
        made.append('menu/symbols/fe_buttons_%s/symbol%s_%s%s.tga' % (sz, sz, f, v)); stats['staged'] += 1
    sheet.append((f, vs))
stats['needed'] = len(fac) * 8 - stats['have']

# contact sheet: per faction, 48 x4 then 24 x4, scaled 2x, on the dark menu grey
cw, ch, cols = 2 * (4 * 62 + 4 * 34) + 10, 2 * 62 + 16, 3
rows = (len(sheet) + cols - 1) // cols
cs = Image.new('RGBA', (cols * cw, rows * ch), (46, 42, 38, 255)); dr = ImageDraw.Draw(cs)
for i, (f, vs) in enumerate(sheet):
    ox, oy = (i % cols) * cw, (i // cols) * ch
    dr.text((ox + 4, oy + 1), f, fill=(230, 220, 200, 255)); x = ox + 4
    for sz, step in (('48', 62), ('24', 34)):
        for v in VAR:
            im = vs[sz][v]; im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
            cs.alpha_composite(im, (x, oy + 14)); x += 2 * step
cs.convert('RGB').save(os.path.join(HERE, 'contact_sheet.png'))
L = ['# Front-end faction buttons stage', '',
     'Naming checked against the live mod and data_1.pack: fe_buttons_24/symbol24_<faction>.tga (32x41) and '
     'fe_buttons_48/symbol48_<faction>.tga (59x59), each with _grey, _roll, _select; 32-bit RGBA TGA.', '',
     'Made from the faction logo sprite (logo_index in descr_sm_factions, crop from the mod strategy.sd.xml pages): '
     'normal = logo with a soft drop shadow; grey = desaturated and lightened; roll = brightened; select = logo with an outer glow '
     '(pale blue on 48, warm white on 24, matching the base set).', '',
     '| | files |', '|---|---|', '| factions | %d |' % len(fac), '| total names (x8) | %d |' % (len(fac) * 8),
     '| already present (loose or pack) | %d |' % stats['have'], '| missing | %d |' % stats['needed'],
     '| staged | %d |' % stats['staged'], '| left missing (no usable logo) | %d |' % stats['no_logo_files'], '',
     '## Factions with no usable logo (%d)' % len(nologo)] + ['- %s: %s' % kv for kv in sorted(nologo.items())]
open(os.path.join(HERE, 'FE-BUTTONS-REPORT.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
json.dump({'stats': stats, 'no_logo': nologo, 'staged': made}, open(os.path.join(HERE, 'fe-buttons-plan.json'), 'w'), indent=1)
print(dict(stats)); print('no logo:', nologo)
