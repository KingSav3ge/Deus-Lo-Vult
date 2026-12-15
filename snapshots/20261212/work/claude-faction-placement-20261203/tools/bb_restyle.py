"""Battle Balance (BB 4.36) style faction logos.
usage: bb_restyle.py OUT_DIR
For each live faction (bbstyle/live_map.json + bbstyle/live/<id>_big|small.png from live_logo_sheet.py):
  - 'bb'      : BB 4.36 has the faction -> its own art (bbstyle/bb/<KEY>_big|small.png)
  - 'restyle' : circle-framed logo -> inner shield cut out of the ring + a BB-style hanging banner
  - 'keep'    : already shield+banner (DLV art) -> unchanged
Writes OUT/<id>_big.png (68x76) and OUT/<id>_small.png (32x32), OUT/plan.json and OUT/preview.png."""
import sys, os, json, math, colorsys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from dering import dering
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageEnhance
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
fac = json.load(open('bbstyle/live_map.json'))
BIG, SMALL = (68, 76), (32, 32)

# BB key -> live faction ids that take BB's own art
BB = {'ARMENIA': ['cilicia'], 'BYZANTIUM': ['byzantine_empire'], 'DENMARK': ['denmark'], 'EGYPT': ['ayyubids'],
      'ELO': ['jerusalem'], 'ENGLAND': ['england'], 'FLANDERS': ['flanders'], 'FRANCE': ['france'], 'HEDJAZ': ['hejaz'],
      'HRE': ['holy_roman_empire'], 'HUNGARY': ['hungary'], 'IRELAND': ['ireland'], 'KIEV': ['kyiv'], 'LIT': ['lithuania'],
      'MILAN': ['lombard_league'], 'MONGOLS': ['mongols'], 'MOORS': ['almohads'], 'NORWAY': ['norway'],
      'PAPAL_STATES': ['papal_states'], 'POLAND': ['poland'], 'PORTUGAL': ['portugal'], 'RUSSIA': ['russia', 'moscow'],
      'SCOTLAND': ['scotland'], 'SICILY': ['sicily'], 'SLAVE': ['slave'], 'SPAIN': ['spain'], 'TEUTONS': ['teutonic_order'],
      'TIMURID': ['georgia'], 'VENICE': ['venice']}
BBOF = {f: k for k, v in BB.items() for f in v}
CIRCLE = [f for f in json.load(open('bbstyle/circle_ids.json')) if f not in
          ('austria', 'brandenburg', 'carinthia', 'hainaut', 'holy_roman_empire')] + ['kalmar_union', 'ilkhanate', 'wales']

def fit(im, size, valign='center'):
    bb = im.getbbox(); im = im.crop(bb) if bb else im
    im = im.copy(); im.thumbnail(size, Image.LANCZOS)
    c = Image.new('RGBA', size, (0, 0, 0, 0))
    y = (size[1] - im.height) // 2
    c.alpha_composite(im, ((size[0] - im.width) // 2, y)); return c

# inner shield of the circle template (68x76 frame)
POLY = [(34, 1), (50, 4), (57, 7), (58, 34), (55, 46), (48, 56), (40, 63), (34, 69), (28, 63), (20, 56), (13, 46), (11, 34), (11, 7), (18, 4)]
def shield_mask(size):
    m = Image.new('L', (size[0] * 4, size[1] * 4), 0)
    ImageDraw.Draw(m).polygon([(x * 4, y * 4) for x, y in POLY], fill=255)
    return m.resize(size, Image.LANCZOS)

def banner(src, w=27, h=46):
    """BB-like hanging banner: shield content on cloth with folds, dark rod with gold finials, pointed hem."""
    inner = src.crop((15, 8, 55, 52)).resize((w, h - 6), Image.LANCZOS)
    cloth = Image.new('RGBA', (w, h), (0, 0, 0, 0)); cloth.paste(inner, (0, 3))
    # folds: vertical brightness modulation, edges darker
    px = cloth.load()
    for x in range(w):
        k = 0.82 + 0.18 * math.cos((x / w) * math.pi * 3) - 0.25 * (abs(x - w / 2) / (w / 2)) ** 3
        for y in range(h):
            r, g, b, a = px[x, y]
            if a: px[x, y] = (min(255, int(r * k)), min(255, int(g * k)), min(255, int(b * k)), a)
    # pointed hem: three points like BB
    m = Image.new('L', (w * 4, h * 4), 0); d = ImageDraw.Draw(m)
    hem = h * 4 - 1; top = 3 * 4; body = (h - 7) * 4
    d.polygon([(0, top), (w * 4, top), (w * 4, body), (w * 4 * 5 // 6, hem - 8), (w * 4 * 2 // 3, body), (w * 2, hem),
               (w * 4 // 3, body), (w * 4 // 6, hem - 8), (0, body)], fill=255)
    m = m.resize((w, h), Image.LANCZOS)
    cloth.putalpha(ImageChops.multiply(cloth.getchannel('A'), m))
    d = ImageDraw.Draw(cloth)
    d.rectangle((0, 1, w - 1, 3), fill=(52, 40, 30, 255)); d.line((0, 1, w - 1, 1), fill=(120, 100, 70, 255))
    for x in (0, w - 2): d.rectangle((x, 0, x + 1, 4), fill=(214, 178, 82, 255))
    return cloth

def cuman_src():
    """Cumans: Khwarezm's horse shield recoloured - black field to steppe sky blue, gold horse kept."""
    im = Image.open('bbstyle/live/khwarezm_big.png').convert('RGBA'); px = im.load()
    for x in range(im.width):
        for y in range(im.height):
            r, g, b, a = px[x, y]
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if a and v < 0.38 and s < 0.5:
                k = 0.35 + v * 1.7
                px[x, y] = (int(40 * k), int(110 * k), int(200 * k), a)
    return im

def restyle(f):
    big = cuman_src() if f == 'cumans' else Image.open('bbstyle/live/%s_big.png' % f).convert('RGBA')
    if big.size != BIG: big = fit(big, BIG)
    sh = Image.new('RGBA', BIG, (0, 0, 0, 0)); sh.paste(big, (0, 0), shield_mask(BIG))
    sh = sh.crop(sh.getbbox())
    ban = banner(big)
    W = Image.new('RGBA', (70, 60), (0, 0, 0, 0))
    W.alpha_composite(ban, (40, 7))
    s = sh.resize((int(sh.width * 56 / sh.height), 56), Image.LANCZOS)
    shadow = Image.new('RGBA', s.size, (0, 0, 0, 0)); shadow.putalpha(s.getchannel('A').point(lambda v: v * 0.55))
    W.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(1)), (3, 3)); W.alpha_composite(s, (1, 1))
    small = fit(s, SMALL)
    return fit(W, BIG), small

plan = {}; outs = {}
for f in sorted(fac):
    if f in BBOF:
        k = BBOF[f]; b = fit(Image.open('bbstyle/bb/%s_big.png' % k).convert('RGBA'), BIG)
        sp = 'bbstyle/bb/%s_small.png' % k
        s = fit(Image.open(sp).convert('RGBA'), SMALL) if os.path.exists(sp) else fit(b, SMALL); plan[f] = 'bb:' + k
    elif f in CIRCLE:
        b, s = restyle(f); plan[f] = 'restyle'
    else:
        b = fit(dering(Image.open('bbstyle/live/%s_big.png' % f)), BIG); s = fit(dering(Image.open('bbstyle/live/%s_small.png' % f)), SMALL); plan[f] = 'dering'
    b.save('%s/%s_big.png' % (OUT, f)); s.save('%s/%s_small.png' % (OUT, f)); outs[f] = (b, s)
json.dump(plan, open(OUT + '/plan.json', 'w'), indent=0)
# preview: before -> after for bb + restyle groups, then the kept ones
from PIL import ImageFont
order = sorted(fac)
cols = 6; cw, ch = 190, 100
P = Image.new('RGBA', (cols * cw, ((len(order) + cols - 1) // cols) * ch + 4), (66, 56, 46, 255)); d = ImageDraw.Draw(P)
for i, f in enumerate(order):
    x, y = (i % cols) * cw, (i // cols) * ch
    P.alpha_composite(fit(Image.open('bbstyle/live/%s_big.png' % f).convert('RGBA'), BIG), (x + 4, y + 4))
    d.text((x + 76, y + 36), '>', fill=(230, 210, 160))
    P.alpha_composite(outs[f][0], (x + 86, y + 4)); P.alpha_composite(outs[f][1], (x + 156, y + 26))
    d.text((x + 4, y + 84), f[:28], fill='white')
P.save(OUT + '/preview.png')
print({k: sum(1 for v in plan.values() if v.split(':')[0] == k) for k in ('bb', 'restyle', 'dering')})
