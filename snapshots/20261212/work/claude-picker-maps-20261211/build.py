"""Faction-picker ownership maps for the globe map (Ian 12-11: "faction ownership maps put in where they belong").
The picker's UIP_SELECT_FACTION_MAP piece (ImpCam_choose_faction, 384x275 at 33,200 in menu/mtw2.lnt) shows
world/maps/campaign/imperial_campaign/map_<faction>.tga. The mod ships none, so the picker shows the base game's old
1080 maps or nothing. This renders one per faction that holds land, from the LIVE globe map and descr_strat:
hill-shaded land, ink sea, the faction's own regions in its primary colour, framed on its realm, title from
campaign_descriptions. Size 389x279 32-bit RLE, the format DLV 6.0 shipped for the same piece.
usage: py build.py            -> stage/mods/.../map_<f>.tga, previews/contact.png, MANIFEST.json
"""
import re, os, json, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
G = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
MOD = 'mods/Deus_Lo_Vult_Ascendance_Beta_1180/data'
D = os.path.join(G, MOD)
CAMP = 'world/maps/campaign/imperial_campaign'
HERE = os.path.dirname(os.path.abspath(__file__))
OW, OH, BAND = 389, 279, 40
STRAT = os.environ.get('PICKER_STRAT') or D + '/' + CAMP + '/descr_strat.txt'   # staged strat override
HERE_OUT = os.environ.get('PICKER_OUT') or HERE
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]

# ---- maps
reg = np.asarray(Image.open(D + '/world/maps/base/map_regions.tga').convert('RGB')).astype(np.int32)
H, W = reg.shape[:2]
K = (reg[..., 0] << 16) | (reg[..., 1] << 8) | reg[..., 2]
hgt = np.asarray(Image.open(D + '/world/maps/base/map_heights.tga').convert('L')).astype(np.float32)[1::2, 1::2][:H, :W]
SEA = 0x298ce9
sea = K == SEA
# region colours
dr = [l.split(';')[0].rstrip() for l in open(D + '/world/maps/base/descr_regions.txt', encoding='latin-1').read().splitlines()]
dr = [l for l in dr if l.strip()]
col = {}
for j in range(len(dr) - 6):
    if dr[j].startswith((' ', '\t')): continue
    o = 1 if dr[j + 1].strip().startswith('legion') else 0
    if re.match(r'^\s*\d+\s+\d+\s+\d+\s*$', dr[j + 4 + o]):
        r, g, b = map(int, dr[j + 4 + o].split()); col[dr[j].strip()] = (r << 16) | (g << 8) | b
# owners from live strat settlement blocks
st = open(STRAT, encoding='latin-1').read().replace('\r', '')
st_sha = sha(STRAT)
own = {}; fac = None; insett = False
for l in st.split('\n'):
    if l.startswith('; >>>> start of regions'): break
    m = re.match(r'faction\s+([^\s,]+),', l)
    if m: fac = m.group(1)
    if l.strip() == 'settlement': insett = True
    m = re.match(r'\s*region\s+(\S+)', l)
    if m and insett: own.setdefault(fac, []).append(m.group(1)); insett = False
playable = re.search(r'(?ms)^playable\s*\n(.*?)^end', st).group(1).split()
# colours + titles
sm = open(D + '/descr_sm_factions.txt', encoding='latin-1').read()
pcol = {}
for blk in re.split(r'(?m)^faction\s+', sm)[1:]:
    f = blk.split()[0].rstrip(',')
    m = re.search(r'primary_colour\s+red\s+(\d+),\s*green\s+(\d+),\s*blue\s+(\d+)', blk)
    if m: pcol[f] = tuple(map(int, m.groups()))
cd = open(D + '/text/english/campaign_descriptions.txt', encoding='utf-16').read()
title = {m.group(1).lower(): m.group(2).strip() for m in re.finditer(r'\{IMPERIAL_CAMPAIGN_(\w+)_TITLE\}([^\r\n]*)', cd)}

# ---- base picture: hill-shaded parchment land, ink sea, dark coast
gy, gx = np.gradient(hgt)
shade = np.clip(0.80 + (gx - gy) * 0.035, 0.55, 1.15)
elev = np.clip(hgt / 255.0, 0, 1)
land = np.stack([150 + 50 * elev, 136 + 30 * elev, 96 + 10 * elev], -1) * shade[..., None]
water = np.stack([np.full_like(hgt, 34), np.full_like(hgt, 52), np.full_like(hgt, 88)], -1)
base = np.where(sea[..., None], water, land)
coast = sea & ~np.roll(sea, 1, 0) | sea & ~np.roll(sea, 1, 1) | sea & ~np.roll(sea, -1, 0) | sea & ~np.roll(sea, -1, 1)
base[coast] = (20, 28, 46)
base = np.clip(base, 0, 255).astype(np.uint8)
# region borders (thin dark lines between land regions)
landk = np.where(sea, -1, K)
bord = ((landk != np.roll(landk, 1, 0)) | (landk != np.roll(landk, 1, 1))) & ~sea
base_b = base.copy(); base_b[bord] = (base_b[bord] * 0.78).astype(np.uint8)

FT = ImageFont.truetype(r'C:\Windows\Fonts\georgiab.ttf', 19)
FT2 = ImageFont.truetype(r'C:\Windows\Fonts\georgiab.ttf', 15)
OUT = os.path.join(HERE_OUT, 'stage', MOD, CAMP); os.makedirs(OUT, exist_ok=True)
PRE = os.path.join(HERE_OUT, 'previews'); os.makedirs(PRE, exist_ok=True)
man = {'strat': st_sha, 'regions': sha(D + '/world/maps/base/map_regions.tga'), 'files': {}, 'skipped': []}
thumbs = []
for f in sorted(own):
    if f == 'slave': continue
    keys = [col[r] for r in own[f] if r in col]
    mask = np.isin(K, keys)
    # seat pixels (black/white city/port markers) next to owned land count as owned for the picture
    if not mask.any(): man['skipped'].append(f); continue
    ys, xs = np.nonzero(mask)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    if x1 - x0 > W * 0.6:  # realm wraps the dateline edge / spans the world: show whole map width
        x0, x1 = 0, W - 1
    cw, ch = (x1 - x0) * 1.6 + 60, (y1 - y0) * 1.6 + 60
    cw = max(cw, 380.0); ch = max(ch, 380.0 * (OH - BAND) / OW)
    ar = OW / (OH - BAND)
    if cw / ch < ar: cw = ch * ar
    else: ch = cw / ar
    cw, ch = min(cw, W), min(ch, H)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + ch * 0.04
    L0 = int(np.clip(cx - cw / 2, 0, W - cw)); T0 = int(np.clip(cy - ch / 2, 0, H - ch))
    box = (L0, T0, int(L0 + cw), int(T0 + ch))
    pc = np.array(pcol.get(f, (200, 170, 60)), np.float32)
    img = base_b[box[1]:box[3], box[0]:box[2]].astype(np.float32)
    m = mask[box[1]:box[3], box[0]:box[2]]
    img[m] = img[m] * 0.35 + pc * 0.65
    pim = Image.fromarray(img.astype(np.uint8)).resize((OW, OH - BAND), Image.LANCZOS)
    # bright realm outline at output scale
    mm = Image.fromarray((m * 255).astype(np.uint8)).resize((OW, OH - BAND), Image.BILINEAR)
    edge = np.asarray(mm.filter(ImageFilter.FIND_EDGES)) > 60
    pa = np.asarray(pim).copy(); light = np.clip(pc * 0.5 + 140, 0, 255)
    pa[edge] = light.astype(np.uint8)
    canvas = Image.new('RGBA', (OW, OH), (22, 18, 14, 255))
    canvas.paste(Image.fromarray(pa), (0, 0))
    d = ImageDraw.Draw(canvas)
    # band: dark leather with bronze rule
    d.rectangle((0, OH - BAND, OW, OH), fill=(30, 24, 18, 255))
    d.line((0, OH - BAND, OW, OH - BAND), fill=(170, 128, 62, 255), width=2)
    d.rectangle((0, 0, OW - 1, OH - 1), outline=(120, 90, 46, 255), width=2)
    d.rectangle((OW - 30, OH - BAND + 10, OW - 12, OH - 12), fill=tuple(int(c) for c in pc) + (255,), outline=(170, 128, 62, 255))
    t = title.get(f, f.replace('_', ' ').title())
    fnt = FT if d.textlength(t, font=FT) < OW - 56 else FT2
    while d.textlength(t, font=fnt) > OW - 56: t = t[:-2].rstrip() + '…' if not t.endswith('…') else t[:-3].rstrip() + '…'
    d.text((12, OH - BAND / 2 + 1), t, font=fnt, fill=(226, 190, 112, 255), anchor='lm')
    p = os.path.join(OUT, 'map_%s.tga' % f)
    canvas.save(p, compression='tga_rle')
    man['files'][f] = {'sha': sha(p), 'regions': len(keys), 'box': box, 'playable': f in playable}
    thumbs.append((f, canvas))
json.dump(man, open(os.path.join(HERE_OUT, 'MANIFEST.json'), 'w'), indent=1)
# contact sheet of playable
pl = [(f, c) for f, c in thumbs if f in playable]
cols = 8; rows = (len(pl) + cols - 1) // cols
sheet = Image.new('RGB', (cols * 196, rows * 141), (0, 0, 0))
for i, (f, c) in enumerate(pl): sheet.paste(c.convert('RGB').resize((194, 139)), ((i % cols) * 196, (i // cols) * 141))
sheet.save(os.path.join(PRE, 'contact.png'))
for f in ('england', 'byzantine_empire', 'ghurids', 'qara_khitai', 'kilwa', 'northern_plains_communities', 'mongols,', 'cahokia'):
    if f in dict(thumbs): dict(thumbs)[f].save(os.path.join(PRE, f + '.png'))
print(len(man['files']), 'maps;', sum(v['playable'] for v in man['files'].values()), 'playable; skipped', man['skipped'], '; playable w/o map', [f for f in playable if f not in man['files']])
