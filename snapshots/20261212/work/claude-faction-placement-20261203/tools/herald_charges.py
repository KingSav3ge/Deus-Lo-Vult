"""Heraldic charge masks (white = charge) at 256x256, extracted from 128px DLV strat symbols / live logos
or drawn geometrically. usage: herald_charges.py OUTDIR  -> OUTDIR/<name>.png + _sheet.png"""
import sys, os, math
from PIL import Image, ImageDraw, ImageFilter, ImageChops
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
H = 'herald/src/'; LV = 'bbstyle/live/'
S = 256

def ext(path, rgb, tol, box=None, circle=True, keep_largest=0):
    """charge = pixels far from the field colour (most common colour) inside the symbol; rgb unused except
    when given as a hint: if rgb is a 3-tuple and tol<0, select pixels NEAR rgb instead."""
    im = Image.open(path).convert('RGBA')
    if box: im = im.crop(box)
    w, h = im.size; px = im.load()
    cx, cy, r = w / 2, h / 2, min(w, h) * (0.37 if circle else 0.75)
    inside = [(x, y) for x in range(w) for y in range(h) if px[x, y][3] > 128 and (x - cx) ** 2 + (y - cy) ** 2 <= r * r]
    from collections import Counter
    q = Counter((px[x, y][0] // 24, px[x, y][1] // 24, px[x, y][2] // 24) for x, y in inside)
    fq = q.most_common(1)[0][0]
    fc = [0, 0, 0]; n = 0
    for x, y in inside:
        p = px[x, y]
        if (p[0] // 24, p[1] // 24, p[2] // 24) == fq: fc[0] += p[0]; fc[1] += p[1]; fc[2] += p[2]; n += 1
    fc = [v / n for v in fc]
    m = Image.new('L', (w, h), 0); mp = m.load()
    for x, y in inside:
        R, G, B, A = px[x, y]
        if rgb == 'white':
            ok = min(R, G, B) > 175 and max(R, G, B) - min(R, G, B) < 50
        elif rgb == 'black':
            ok = max(R, G, B) < 70
        elif tol < 0:
            ok = (R - rgb[0]) ** 2 + (G - rgb[1]) ** 2 + (B - rgb[2]) ** 2 <= tol * tol
        else:
            ok = (R - fc[0]) ** 2 + (G - fc[1]) ** 2 + (B - fc[2]) ** 2 > tol * tol
        if ok: mp[x, y] = 255
    m = m.filter(ImageFilter.MedianFilter(3))
    bb = m.getbbox(); m = m.crop(bb)
    k = (S * 0.9) / max(m.size); m = m.resize((max(1, int(m.width * k)), max(1, int(m.height * k))), Image.LANCZOS)
    c = Image.new('L', (S, S), 0); c.paste(m, ((S - m.width) // 2, (S - m.height) // 2)); return c.point(lambda v: 255 if v > 110 else 0)

def canvas():
    c = Image.new('L', (S, S), 0); return c, ImageDraw.Draw(c)

def star(n=5, inner=0.42, r=110, cx=128, cy=128, rot=-90):
    pts = []
    for i in range(n * 2):
        rr = r if i % 2 == 0 else r * inner; a = math.radians(rot + i * 180 / n)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts

D = {}
def drawn(name):
    def deco(f): D[name] = f; return f
    return deco

@drawn('crescent')
def _():
    c, d = canvas(); d.ellipse((28, 28, 228, 228), fill=255); d.ellipse((70, 14, 250, 194), fill=0); return c
@drawn('crescent_star')
def _():
    c, d = canvas(); d.ellipse((20, 30, 200, 210), fill=255); d.ellipse((58, 20, 222, 184), fill=0)
    d.polygon(star(5, 0.42, 42, 182, 96), fill=255); return c
@drawn('star')
def _():
    c, d = canvas(); d.polygon(star(5, 0.42, 120), fill=255); return c
@drawn('star6')
def _():
    c, d = canvas(); d.polygon(star(6, 0.55, 118), fill=255); return c
@drawn('star8')
def _():
    c, d = canvas(); d.polygon(star(8, 0.5, 120, rot=-90), fill=255); return c
@drawn('cross')
def _():
    c, d = canvas(); d.rectangle((104, 10, 152, 246), fill=255); d.rectangle((10, 90, 246, 138), fill=255); return c
@drawn('cross_pattee')
def _():
    c, d = canvas()
    for a in range(4):
        t = math.radians(a * 90 - 90)
        def p(r, off): return (128 + r * math.cos(t) - off * math.sin(t), 128 + r * math.sin(t) + off * math.cos(t))
        d.polygon([p(0, -18), p(0, 18), p(118, 52), p(118, -52)], fill=255)
    return c
@drawn('cross_potent')
def _():
    c, d = canvas(); d.rectangle((110, 30, 146, 226), fill=255); d.rectangle((30, 110, 226, 146), fill=255)
    for x0, y0, x1, y1 in ((84, 14, 172, 40), (84, 216, 172, 242), (14, 84, 40, 172), (216, 84, 242, 172)): d.rectangle((x0, y0, x1, y1), fill=255)
    return c
@drawn('cross_pomme')
def _():
    c, d = canvas(); d.rectangle((112, 30, 144, 226), fill=255); d.rectangle((30, 112, 226, 144), fill=255)
    for cx, cy in ((128, 22), (128, 234), (22, 128), (234, 128)):
        for dx, dy in ((0, 0), (-22, 0), (22, 0)) if cy in (22, 234) else ((0, 0), (0, -22), (0, 22)):
            d.ellipse((cx + dx - 13, cy + dy - 13, cx + dx + 13, cy + dy + 13), fill=255)
    return c
@drawn('cross_occitan')
def _():
    c = D['cross_pattee']()
    d = ImageDraw.Draw(c)
    for cx, cy in ((128, 10), (128, 246), (10, 128), (246, 128)):
        for k in (-36, 0, 36):
            x, y = (cx + k, cy) if cy in (10, 246) else (cx, cy + k); d.ellipse((x - 11, y - 11, x + 11, y + 11), fill=255)
    return c
@drawn('cross_patriarchal')
def _():
    c, d = canvas(); d.rectangle((112, 10, 144, 246), fill=255); d.rectangle((60, 60, 196, 86), fill=255); d.rectangle((36, 118, 220, 146), fill=255); return c
@drawn('saltire_ragged')
def _():
    c, d = canvas()
    d.line((30, 30, 226, 226), fill=255, width=34); d.line((226, 30, 30, 226), fill=255, width=34)
    for t in (0.25, 0.5, 0.75):
        for sx, sy, dx in ((30, 30, 1), (226, 30, -1)):
            x = sx + dx * 196 * t; y = sy + 196 * t; d.rectangle((x - 30, y - 6, x - 14, y + 6), fill=255) if dx > 0 else d.rectangle((x + 14, y - 6, x + 30, y + 6), fill=255)
    return c
@drawn('escarbuncle')
def _():
    c, d = canvas(); d.ellipse((100, 100, 156, 156), fill=255)
    for a in range(8):
        t = math.radians(a * 45); x, y = 128 + 104 * math.cos(t), 128 + 104 * math.sin(t)
        d.line((128, 128, x, y), fill=255, width=16); d.ellipse((x - 16, y - 16, x + 16, y + 16), fill=255)
    return c
@drawn('sun')
def _():
    c, d = canvas(); d.ellipse((72, 72, 184, 184), fill=255)
    for a in range(16):
        t = math.radians(a * 22.5); t2 = math.radians(a * 22.5 + 8); t3 = math.radians(a * 22.5 - 8)
        d.polygon([(128 + 120 * math.cos(t), 128 + 120 * math.sin(t)), (128 + 66 * math.cos(t2), 128 + 66 * math.sin(t2)), (128 + 66 * math.cos(t3), 128 + 66 * math.sin(t3))], fill=255)
    return c
@drawn('zia')
def _():
    c, d = canvas(); d.ellipse((84, 84, 172, 172), fill=255); d.ellipse((104, 104, 152, 152), fill=0)
    for k in range(4):
        for j in (-24, -8, 8, 24):
            if k == 0: d.rectangle((128 + j - 4, 16, 128 + j + 4, 84), fill=255)
            if k == 1: d.rectangle((128 + j - 4, 172, 128 + j + 4, 240), fill=255)
            if k == 2: d.rectangle((16, 128 + j - 4, 84, 128 + j + 4), fill=255)
            if k == 3: d.rectangle((172, 128 + j - 4, 240, 128 + j + 4), fill=255)
    return c
@drawn('tower')
def _():
    c, d = canvas(); d.rectangle((70, 70, 186, 236), fill=255)
    for x in (64, 104, 144): d.rectangle((x, 30, x + 28, 72), fill=255)
    d.rectangle((60, 66, 196, 84), fill=255); d.pieslice((104, 168, 152, 216), 180, 360, fill=0); d.rectangle((104, 192, 152, 236), fill=0)
    d.rectangle((92, 100, 106, 130), fill=0); d.rectangle((150, 100, 164, 130), fill=0); return c
@drawn('mountain')
def _():
    c, d = canvas(); d.polygon([(10, 220), (90, 70), (128, 130), (170, 40), (246, 220)], fill=255); return c
@drawn('pyramid')
def _():
    c, d = canvas()
    for i in range(5): d.rectangle((28 + i * 20, 200 - i * 36, 228 - i * 20, 232 - i * 36), fill=255)
    d.rectangle((112, 40, 144, 232), fill=255); return c
@drawn('tree')
def _():
    c, d = canvas(); d.rectangle((116, 170, 140, 244), fill=255)
    for i, (w, y) in enumerate(((100, 170), (80, 120), (58, 74))): d.polygon([(128 - w, y + 30), (128 + w, y + 30), (128, y - 50)], fill=255)
    return c
@drawn('palm')
def _():
    c, d = canvas(); d.polygon([(118, 244), (138, 244), (134, 90), (124, 90)], fill=255)
    for a in (-160, -125, -90, -55, -20):
        t = math.radians(a); x, y = 128 + 110 * math.cos(t), 92 + 90 * math.sin(t) + 40
        d.line((128, 92, x, y), fill=255, width=18)
    return c
@drawn('turtle')
def _():
    c, d = canvas(); d.ellipse((58, 48, 198, 214), fill=255); d.ellipse((104, 6, 152, 60), fill=255)
    for x, y in ((48, 70), (208, 70), (48, 190), (208, 190)): d.ellipse((x - 26, y - 18, x + 26, y + 18), fill=255)
    d.polygon([(118, 210), (138, 210), (128, 250)], fill=255)
    for x0, y0, x1, y1 in ((98, 96, 158, 166),): d.polygon([(128, y0), (x1, (y0 + y1) / 2), (128, y1), (x0, (y0 + y1) / 2)], fill=0)
    return c
@drawn('spiral')
def _():
    c, d = canvas(); pts = []
    for i in range(400):
        t = i / 400 * 6 * math.pi; r = 8 + t * 6; pts.append((128 + r * math.cos(t), 128 + r * math.sin(t)))
    d.line(pts, fill=255, width=20, joint='curve'); return c
@drawn('feather')
def _():
    c, d = canvas(); d.ellipse((92, 10, 164, 220), fill=255); d.line((128, 30, 128, 250), fill=0, width=8); d.line((128, 210, 128, 252), fill=255, width=10)
    for y in (70, 120, 170): d.polygon([(92, y), (110, y - 6), (96, y + 14)], fill=0); d.polygon([(164, y), (146, y - 6), (160, y + 14)], fill=0)
    return c
@drawn('crown')
def _():
    c, d = canvas(); d.polygon([(30, 190), (30, 80), (80, 140), (128, 60), (176, 140), (226, 80), (226, 190)], fill=255)
    for x, y in ((30, 72), (128, 50), (226, 72)): d.ellipse((x - 16, y - 16, x + 16, y + 16), fill=255)
    d.rectangle((30, 200, 226, 226), fill=255); return c
@drawn('three_crowns')
def _():
    c, d = canvas(); cr = D['crown']().resize((110, 110), Image.LANCZOS)
    for x, y in ((14, 18), (132, 18), (73, 132)): c.paste(cr, (x, y), cr)
    return c
@drawn('roundels')
def _():
    c, d = canvas()
    for x, y in ((68, 70), (188, 70), (128, 180)): d.ellipse((x - 46, y - 46, x + 46, y + 46), fill=255)
    return c
@drawn('lozenge')
def _():
    c, d = canvas(); d.polygon([(128, 20), (236, 128), (128, 236), (20, 128)], fill=255); d.ellipse((90, 90, 166, 166), fill=0); d.ellipse((106, 106, 150, 150), fill=255); return c
@drawn('sphere')
def _():
    c, d = canvas(); d.ellipse((30, 30, 226, 226), outline=255, width=16); d.arc((30, 80, 226, 176), 0, 360, fill=255, width=12)
    d.line((60, 60, 196, 196), fill=255, width=14); d.line((128, 30, 128, 226), fill=255, width=12); return c
@drawn('ship')
def _():
    c, d = canvas(); d.polygon([(20, 160), (236, 160), (200, 220), (56, 220)], fill=255); d.rectangle((122, 30, 134, 162), fill=255)
    d.polygon([(140, 40), (140, 150), (220, 150)], fill=255); d.polygon([(116, 50), (116, 150), (50, 150)], fill=255); return c
@drawn('fish')
def _():
    c, d = canvas(); d.ellipse((30, 80, 200, 176), fill=255); d.polygon([(180, 128), (246, 70), (246, 186)], fill=255); d.ellipse((60, 110, 80, 130), fill=0); return c
@drawn('hand_eye')
def _():
    c, d = canvas(); d.rounded_rectangle((60, 100, 196, 240), 30, fill=255)
    for i, x in enumerate((64, 98, 132, 166)): d.rounded_rectangle((x, 20 + (i % 3) * 10, x + 28, 120), 12, fill=255)
    d.polygon([(64, 160), (14, 120), (28, 100), (70, 130)], fill=255)
    d.ellipse((96, 150, 160, 196), fill=0); d.ellipse((116, 160, 140, 186), fill=255); return c
@drawn('cross_circle')
def _():
    c, d = canvas(); d.ellipse((20, 20, 236, 236), outline=255, width=22); d.rectangle((116, 40, 140, 216), fill=255); d.rectangle((40, 116, 216, 140), fill=255); return c
@drawn('bow')
def _():
    c, d = canvas(); d.arc((40, 20, 200, 236), 270, 90, fill=255, width=18); d.line((120, 32, 120, 224), fill=255, width=6)
    d.line((20, 128, 236, 128), fill=255, width=12); d.polygon([(236, 128), (206, 108), (206, 148)], fill=255); return c
@drawn('tamga')
def _():
    c, d = canvas(); d.line((128, 30, 128, 230), fill=255, width=24); d.arc((40, 40, 216, 180), 180, 360, fill=255, width=24)
    d.line((60, 230, 196, 230), fill=255, width=24); return c
@drawn('wolf')
def _():
    return None

def _key():
    k = Image.new('L', (S, S), 0); dk = ImageDraw.Draw(k)
    dk.rectangle((120, 50, 136, 196), fill=255); dk.ellipse((98, 180, 158, 240), fill=255); dk.ellipse((116, 198, 140, 222), fill=0)
    dk.rectangle((136, 50, 170, 66), fill=255); dk.rectangle((136, 84, 164, 100), fill=255); dk.rectangle((154, 50, 170, 100), fill=255)
    return k
@drawn('keys')
def _():
    k = _key(); return ImageChops.lighter(k.rotate(35, resample=Image.BICUBIC), k.transpose(Image.FLIP_LEFT_RIGHT).rotate(-35, resample=Image.BICUBIC))
@drawn('castle')
def _():
    c, d = canvas()
    d.rectangle((40, 120, 216, 236), fill=255)
    for x0 in (30, 100, 170):
        h0 = 40 if x0 == 100 else 70; d.rectangle((x0, h0, x0 + 56, 130), fill=255)
        for k in range(3): d.rectangle((x0 + k * 22 - 2, h0 - 18, x0 + k * 22 + 14, h0), fill=255)
    d.rectangle((110, 170, 146, 236), fill=0); d.ellipse((110, 152, 146, 188), fill=0)
    for x0 in (52, 122, 192): d.rectangle((x0, 84 if x0 != 122 else 60, x0 + 10, 108 if x0 != 122 else 84), fill=0)
    return c
@drawn('triskele')
def _():
    c, d = canvas(); d.ellipse((102, 102, 154, 154), fill=255)
    for i in range(3):
        L = Image.new('L', (S, S), 0); dl = ImageDraw.Draw(L)
        dl.line((128, 128, 128, 50), fill=255, width=26); dl.line((128, 50, 196, 30), fill=255, width=24); dl.ellipse((116, 38, 140, 62), fill=255)
        dl.polygon([(196, 14), (230, 24), (204, 46)], fill=255)
        c = ImageChops.lighter(c, L.rotate(i * 120, resample=Image.BICUBIC, center=(128, 128)))
    return c

def stack(m, n=3):
    c = Image.new('L', (S, S), 0); s = m.resize((S // 2, S // 2), Image.LANCZOS)
    for x, y in ((8, 4), (120, 4), (64, 124))[:n]: c.paste(s, (x, y), s)
    return c

E = {
 'eagle': (H + 'poland.png', None, 90),
 'eagle2': (H + 'byzantium.png', (215, 175, 60), 70),
 'lion': (H + 'flanders.png', 'black', 0),
 'lion2': (H + 'bohemia.png', 'white', 0),
 'lion_passant': (H + 'armenia.png', (150, 30, 40), 60),
 'winged_lion': (H + 'venice.png', (215, 150, 50), 70),
 'three_lions': (H + 'denmark.png', (40, 70, 140), 75),
 'fleur1': (H + 'france.png', None, 90, (44, 62, 86, 108), False),
 'harp': (H + 'ireland.png', (220, 190, 60), -80),
 'knight': (H + 'lit.png', None, 95),
 'serpent': (H + 'milan.png', 'white', 0),
 'bull': (H + 'slaves.png', 'white', 0),
 'swords': (H + 'rebels.png', 'white', 0),
 'calligraphy': (H + 'egypt.png', None, 90),
 'bear': (H + 'russia.png', 'black', 0, (14, 30, 62, 112), False),
 'wheel': (H + 'mainz.png', 'white', 0),
 'horse': (LV + 'khwarezm_big.png', (225, 195, 40), -90, (14, 8, 56, 60), False),
 'bird': (LV + 'abenaki_communities_big.png', 'white', 0, (16, 12, 54, 56), False),
 'hand': (LV + 'apachean_big.png', (180, 30, 30), -80, (16, 10, 54, 60), False),
 'dragon': (LV + 'wales_big.png', (190, 30, 30), -80, (16, 10, 54, 60), False),
}
masks = {}
for k, v in E.items():
    path, rgb, tol = v[:3]; box = v[3] if len(v) > 3 else None; circ = v[4] if len(v) > 4 else (box is None)
    masks[k] = ext(path, rgb, tol, box, circ)
masks['fleur'] = masks['fleur1']; del masks['fleur1']
for k, f in D.items():
    r = f()
    if r is not None: masks[k] = r
masks['three_lions_passant'] = masks['three_lions']
masks['fleurs3'] = stack(masks['fleur'])
masks['eagles3'] = stack(masks['eagle'])
masks['stars3'] = stack(masks['star'])
masks['crescents3'] = stack(masks['crescent'])
for k, m in masks.items(): m.save('%s/%s.png' % (OUT, k))
ks = sorted(masks); W = Image.new('L', (10 * 70, ((len(ks) + 9) // 10) * 80), 60); d = ImageDraw.Draw(W)
for i, k in enumerate(ks):
    x, y = (i % 10) * 70, (i // 10) * 80; W.paste(masks[k].resize((64, 64)), (x + 3, y + 2)); d.text((x + 2, y + 67), k[:11], fill=255)
W.save(OUT + '/_sheet.png'); print(len(ks), 'charges')
