"""Religious War art for the DLVA campaign panels (Faiths, Victories, Technology, Realm).
Same bronze relief and faith glyphs as the front end (rw_faiths.py = work/fe-palette-20261205/faiths.py),
on the calm sepia / dark umber palette. Writes PNGs to stage/data/ui_hd/dlva_panels/.
usage: py -3.13 tools/make_art.py"""
import os, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rw_faiths as F
F.BRONZE = [(0.0, (74, 46, 14)), (0.35, (156, 108, 38)), (0.6, (214, 166, 76)), (0.85, (248, 216, 140)), (1.0, (255, 246, 210))]

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen_gold'); os.makedirs(OUT, exist_ok=True)
SS = F.SS
rng = np.random.default_rng(1180)


def down(rgba_ss, w, h):
    return Image.fromarray(np.clip(rgba_ss, 0, 255).astype(np.uint8), 'RGBA').resize((w, h), Image.LANCZOS)


def relief(mask, depth=6.0, blur=3.0):
    return F.emboss(mask, depth, blur)


def grain(w, h, base, spread=10, blur=1.2):
    n = rng.normal(0, 1, (h, w)).astype(np.float32)
    n = np.asarray(Image.fromarray(((n * 40) + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255 - 0.5
    fib = rng.normal(0, 1, (h, w // 8 + 1)).astype(np.float32)               # faint horizontal fibres
    fib = np.asarray(Image.fromarray(((fib * 40) + 128).clip(0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255 - 0.5
    v = n * 1.0 + fib * 0.6
    return np.clip(np.array(base, np.float32)[None, None, :] + v[..., None] * spread * 2, 0, 255)


def over(dst, rgba):
    """alpha-composite PIL RGBA image onto PIL RGBA dst in place-ish."""
    return Image.alpha_composite(dst, rgba)


# ------------------------------------------------------------------ 9-slice window frame
def panel9(size=256, border=56, name='panel9.png'):
    s = size
    field = grain(s, s, (74, 54, 32), spread=7)
    # soft vignette towards the edge
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    d = np.minimum(np.minimum(xx, s - 1 - xx), np.minimum(yy, s - 1 - yy)) / border
    field *= (0.72 + 0.28 * np.clip(d, 0, 1))[..., None]
    img = Image.fromarray(np.dstack([field, np.full((s, s), 222, np.float32)]).astype(np.uint8), 'RGBA')
    # bronze double rule + corner bosses, drawn supersampled
    S = s * SS; m = Image.new('L', (S, S), 0); dr = ImageDraw.Draw(m)
    o1, o2, t = 10 * SS, 22 * SS, 4 * SS
    dr.rectangle([o1, o1, S - o1, S - o1], outline=255, width=t)
    dr.rectangle([o2, o2, S - o2, S - o2], outline=255, width=SS * 2)
    for cx, cy in ((o1, o1), (S - o1, o1), (o1, S - o1), (S - o1, S - o1)):
        r = 15 * SS
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    bronze = down(relief(np.asarray(m, np.float32) / 255, 5.0, 2.5), s, s)
    # corner glyphs: cross top-left/bottom-right, crescent top-right/bottom-left (the faiths facing each other)
    g = 22
    for fn, (x, y) in ((F.latin_cross, (10 - g // 2 + 0, 10 - g // 2)), (F.crescent, (s - 10 - g // 2, 10 - g // 2)),
                       (F.crescent, (10 - g // 2, s - 10 - g // 2)), (F.latin_cross, (s - 10 - g // 2, s - 10 - g // 2))):
        gm = np.asarray(fn(g * SS), np.float32) / 255
        dark = np.dstack([np.zeros_like(gm), np.zeros_like(gm), np.zeros_like(gm), gm * 200])
        bronze.alpha_composite(down(dark, g, g), (x, y))
    img = Image.alpha_composite(img, bronze)
    img.save(os.path.join(OUT, name))


# ------------------------------------------------------------------ button plaque (9-slice) and states
def plaque(w=128, h=40, name='plaque9.png', tone=(52, 38, 26), rim=1.0):
    field = grain(w, h, tone, spread=6, blur=0.8)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    field *= (1.08 - 0.22 * yy)[..., None]
    img = Image.fromarray(np.dstack([field, np.full((h, w), 255, np.float32)]).astype(np.uint8), 'RGBA')
    S = (w * SS, h * SS); m = Image.new('L', S, 0); dr = ImageDraw.Draw(m)
    dr.rounded_rectangle([SS, SS, S[0] - SS, S[1] - SS], radius=6 * SS, outline=255, width=int(3 * SS * rim))
    rim_img = down(relief(np.asarray(m, np.float32) / 255, 4.0, 1.5), w, h)
    img = Image.alpha_composite(img, rim_img)
    # round the outer corners
    am = Image.new('L', (w * SS, h * SS), 0); ImageDraw.Draw(am).rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], radius=6 * SS, fill=255)
    img.putalpha(Image.fromarray(np.minimum(np.asarray(img.getchannel('A')), np.asarray(am.resize((w, h), Image.LANCZOS)))))
    img.save(os.path.join(OUT, name))


# ------------------------------------------------------------------ medallions
def crown(s):
    im = Image.new('L', (s, s), 0); d = ImageDraw.Draw(im); c = s / 2
    base, top = s * 0.66, s * 0.3
    pts = [(s * .22, base), (s * .22, top + s * .1), (s * .34, s * .46), (c, top), (s * .66, s * .46), (s * .78, top + s * .1), (s * .78, base)]
    d.polygon(pts, fill=255)
    d.rectangle([s * .22, base, s * .78, base + s * .08], fill=255)
    for x, y in ((s * .22, top + s * .06), (c, top - s * .05), (s * .78, top + s * .06)):
        r = s * .045; d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    for x in (s * .34, c, s * .66):
        r = s * .03; d.ellipse([x - r, base + s * .01, x + r, base + s * .07], fill=0)
    return im


def astrolabe(s):
    im = Image.new('L', (s, s), 0); d = ImageDraw.Draw(im); c = s / 2; r = s * .27; t = max(2, int(s * .04))
    d.ellipse([c - r, c - r, c + r, c + r], outline=255, width=t)
    d.ellipse([c - r * .62, c - r * .62, c + r * .62, c + r * .62], outline=255, width=max(1, t // 2))
    for k in range(12):
        a = k * math.pi / 6
        d.line([(c + r * .82 * math.cos(a), c + r * .82 * math.sin(a)), (c + r * math.cos(a), c + r * math.sin(a))], fill=255, width=max(1, t // 2))
    a = math.radians(-35)
    d.line([(c - r * .95 * math.cos(a), c - r * .95 * math.sin(a)), (c + r * .95 * math.cos(a), c + r * .95 * math.sin(a))], fill=255, width=t)
    d.ellipse([c - t * 1.3, c - t * 1.3, c + t * 1.3, c + t * 1.3], fill=255)
    d.ellipse([c - s * .05, c - r - s * .1, c + s * .05, c - r + s * .0], outline=255, width=t)     # hanging ring
    return im


def scales(s):
    im = Image.new('L', (s, s), 0); d = ImageDraw.Draw(im); c = s / 2; t = max(2, int(s * .04))
    d.line([(c, s * .22), (c, s * .72)], fill=255, width=t)
    d.line([(s * .24, s * .32), (s * .76, s * .32)], fill=255, width=t)
    d.polygon([(c - s * .14, s * .78), (c + s * .14, s * .78), (c + s * .06, s * .7), (c - s * .06, s * .7)], fill=255)
    for x in (s * .27, s * .73):
        d.line([(x, s * .32), (x - s * .1, s * .52)], fill=255, width=max(1, t // 2))
        d.line([(x, s * .32), (x + s * .1, s * .52)], fill=255, width=max(1, t // 2))
        d.chord([x - s * .12, s * .44, x + s * .12, s * .6], 0, 180, fill=255)
    r = s * .035; d.ellipse([c - r, s * .2 - r, c + r, s * .2 + r], fill=255)
    return im


def cross_and_crescent(s):
    a = np.asarray(F.crossed_swords(s), np.float32)
    b = np.asarray(F.latin_cross(int(s * .55)).resize((int(s * .55),) * 2), np.float32)
    cm = np.asarray(F.crescent(int(s * .55)), np.float32)
    out = a * 0.55
    k = int(s * .55); y = int(s * .05)
    out[y:y + k, int(s * .02):int(s * .02) + k] = np.maximum(out[y:y + k, int(s * .02):int(s * .02) + k], b)
    out[y:y + k, s - k - int(s * .02):s - int(s * .02)] = np.maximum(out[y:y + k, s - k - int(s * .02):s - int(s * .02)], cm)
    return Image.fromarray(out.astype(np.uint8))


def medallion(fn, px, name, ring=True, field=True):
    s = px * SS
    m = np.asarray(fn(s), np.float32) / 255
    if ring: m = np.maximum(m, np.asarray(F.roundel(s), np.float32) / 255)
    rel = relief(m, 6.0, 2.5)
    img = Image.new('RGBA', (px, px), (0, 0, 0, 0))
    if field:   # dark enamel disc behind the relief
        dm = Image.new('L', (s, s), 0); ImageDraw.Draw(dm).ellipse([s * .04, s * .04, s * .96, s * .96], fill=255)
        disc = np.dstack([np.full((s, s), 26), np.full((s, s), 20), np.full((s, s), 15), np.asarray(dm, np.float32) * 0.92])
        img = Image.alpha_composite(img, down(disc, px, px))
    sh = down(np.dstack([np.zeros_like(m), np.zeros_like(m), np.zeros_like(m), m * 255]), px, px).filter(ImageFilter.GaussianBlur(1.5))
    img.alpha_composite(sh, (1, 2))
    img = Image.alpha_composite(img, down(rel, px, px))
    img.save(os.path.join(OUT, name))


def coptic_cross(s):
    im = Image.new('L', (s, s), 0); d = ImageDraw.Draw(im); c = s / 2; t = s * .07; L = s * .26
    d.rectangle([c - t, c - L, c + t, c + L], fill=255); d.rectangle([c - L, c - t, c + L, c + t], fill=255)
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        x, y = c + dx * L, c + dy * L; r = s * .07
        d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    return im


def spirit(s):
    im = Image.new('L', (s, s), 0); d = ImageDraw.Draw(im); c = s / 2; t = max(2, int(s * .045))
    for k in range(3):   # triple spiral-ish arcs
        a0 = k * 120
        r = s * .16
        cx, cy = c + s * .1 * math.cos(math.radians(a0 + 90)), c + s * .1 * math.sin(math.radians(a0 + 90))
        d.arc([cx - r, cy - r, cx + r, cy + r], a0, a0 + 250, fill=255, width=t)
    return im


def tengri(s):
    im = Image.new('L', (s, s), 0); d = ImageDraw.Draw(im); c = s / 2; t = max(2, int(s * .05)); r = s * .25
    d.ellipse([c - r, c - r, c + r, c + r], outline=255, width=t)       # sky dome
    d.line([(c - r, c), (c + r, c)], fill=255, width=t)
    d.line([(c, c - r), (c, c + r)], fill=255, width=t)
    for k in range(4):
        a = math.radians(45 + k * 90)
        d.line([(c + r * 1.1 * math.cos(a), c + r * 1.1 * math.sin(a)), (c + r * 1.35 * math.cos(a), c + r * 1.35 * math.sin(a))], fill=255, width=t)
    return im


def frieze(w=1024, h=64, name='frieze.png'):
    """Faiths in roundels with crossed swords between: the Religious War band under each window title."""
    glyphs = [F.latin_cross, F.orthodox_cross, coptic_cross, F.crescent, F.menorah, tengri, F.sun_wheel, F.dharma_wheel]
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    S = h * SS
    n = len(glyphs) * 2 - 1; step = w / (n + 1)
    # a bronze rule through the band
    rm = Image.new('L', (w * SS, S), 0); ImageDraw.Draw(rm).rectangle([0, S // 2 - SS * 2, w * SS, S // 2 + SS * 2], fill=255)
    img = Image.alpha_composite(img, down(relief(np.asarray(rm, np.float32) / 255, 3.0, 1.0), w, h))
    for i in range(n):
        fn = glyphs[i // 2] if i % 2 == 0 else F.crossed_swords
        sz = h if i % 2 == 0 else int(h * 0.7)
        m = np.asarray(fn(sz * SS), np.float32) / 255
        if i % 2 == 0: m = np.maximum(m, np.asarray(F.roundel(sz * SS), np.float32) / 255)
        disc = Image.new('RGBA', (sz, sz), (0, 0, 0, 0))
        if i % 2 == 0:
            dm = Image.new('L', (sz * SS, sz * SS), 0); ImageDraw.Draw(dm).ellipse([SS * 2, SS * 2, sz * SS - SS * 2, sz * SS - SS * 2], fill=255)
            disc = down(np.dstack([np.full(m.shape, 26), np.full(m.shape, 20), np.full(m.shape, 15), np.asarray(dm, np.float32)]), sz, sz)
        disc = Image.alpha_composite(disc, down(relief(m, 5.0, 2.0), sz, sz))
        x = int(step * (i + 1) - sz / 2); y = (h - sz) // 2
        img.alpha_composite(disc, (x, y))
    img.save(os.path.join(OUT, name))


def rule(w=512, h=14, name='rule.png'):
    S = (w * SS, h * SS); m = Image.new('L', S, 0); d = ImageDraw.Draw(m); c = S[1] // 2
    d.rectangle([SS * 6, c - SS, S[0] - SS * 6, c + SS], fill=255)
    cx = S[0] // 2; r = h * SS * 0.42
    d.polygon([(cx - r * 1.6, c), (cx, c - r), (cx + r * 1.6, c), (cx, c + r)], fill=255)
    down(relief(np.asarray(m, np.float32) / 255, 3.0, 1.0), w, h).save(os.path.join(OUT, name))


def bar9(w=64, h=16, name='bar9.png'):
    """Progress bar trough: recessed dark channel with a bronze lip (9-slice, 6 px)."""
    field = grain(w, h, (18, 14, 10), spread=4, blur=0.6)
    img = Image.fromarray(np.dstack([field, np.full((h, w), 255, np.float32)]).astype(np.uint8), 'RGBA')
    S = (w * SS, h * SS); m = Image.new('L', S, 0)
    ImageDraw.Draw(m).rounded_rectangle([SS, SS, S[0] - SS, S[1] - SS], radius=4 * SS, outline=255, width=2 * SS)
    img = Image.alpha_composite(img, down(relief(np.asarray(m, np.float32) / 255, 3.0, 1.0), w, h))
    img.save(os.path.join(OUT, name))


panel9()
plaque(tone=(92, 66, 36))
plaque(name='plaque9_hot.png', tone=(132, 94, 44))
plaque(name='plaque9_on.png', tone=(176, 132, 58), rim=1.3)
plaque(name='plaque9_off.png', tone=(60, 48, 34), rim=0.6)
plaque(w=256, h=72, name='plaque9_gold.png', tone=(196, 150, 66), rim=1.4)
plaque(w=256, h=72, name='plaque9_gold_hot.png', tone=(226, 182, 92), rim=1.4)
bar9()
rule()
frieze()
for fn, nm in ((cross_and_crescent, 'tab_faiths'), (crown, 'tab_victories'), (astrolabe, 'tab_tech'), (scales, 'tab_realm')):
    medallion(fn, 96, nm + '.png')
for fn, nm in ((F.latin_cross, 'faith_catholic'), (F.orthodox_cross, 'faith_orthodox'), (coptic_cross, 'faith_oriental'),
               (F.crescent, 'faith_islam'), (F.menorah, 'faith_judaism'), (tengri, 'faith_tengriism'), (F.sun_wheel, 'faith_pagan'),
               (F.dharma_wheel, 'faith_dharmic'), (spirit, 'faith_spirit')):
    medallion(fn, 96, nm + '.png')
print('\n'.join(sorted(os.listdir(OUT))))

# 9-slice art goes out as nine plain images each (ROBJ_IMAGE is proven on this build; ROBJ_9RECT is not)
for n, b in (('panel9', 56), ('plaque9', 10), ('plaque9_hot', 10), ('plaque9_on', 10), ('plaque9_off', 10), ('bar9', 6), ('plaque9_gold', 14), ('plaque9_gold_hot', 14)):
    im = Image.open(os.path.join(OUT, n + '.png')); W, H = im.size
    xs = [0, b, W - b, W]; ys = [0, b, H - b, H]
    for j, rn in enumerate('tmb'):
        for i, cn in enumerate('lcr'):
            im.crop((xs[i], ys[j], xs[i + 1], ys[j + 1])).save(os.path.join(OUT, '%s_%s%s.png' % (n, rn, cn)))
    pass  # keep the whole sheet too (launcher)
