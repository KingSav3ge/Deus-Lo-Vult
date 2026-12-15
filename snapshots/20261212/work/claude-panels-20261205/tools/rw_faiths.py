"""Religious War dressing for the front-end backdrop (_m2_border.tga), drawn as embossed bronze to match
the DLV title lettering, on the calmer sepia palette.

- Bottom band: a frieze of the 1180 faiths in roundels, crossed swords between each pair.
    Latin cross | Orthodox cross | pagan sun-wheel | x | crossed swords | x | menorah | crescent | dharma wheel
  (menorah, not the hexagram, for Judaism: the period emblem.)
- Credit line under the frieze: "A T!DEMARCH Studios Revival Project, No personal credit owed or desired".
All drawn at 4x and reduced, so edges stay soft.
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SS = 4  # supersample
XS = 0.75  # the front end stretches 1024x768 to 16:9 (x2.5, y1.875): pre-narrow so shapes land round

BRONZE = [(0.0, (38, 25, 12)), (0.35, (96, 66, 32)), (0.6, (160, 118, 62)), (0.85, (214, 172, 104)), (1.0, (240, 214, 156))]


def _ramp(v):
    xs = [s[0] for s in BRONZE]
    return np.stack([np.interp(v, xs, [s[1][c] for s in BRONZE]) for c in range(3)], -1)


def emboss(mask, depth=6.0, blur=3.0):
    """mask: float 0..1 (HxW, supersampled). Returns RGBA float image of bronze relief."""
    m = Image.fromarray((mask * 255).astype(np.uint8))
    hmap = np.asarray(m.filter(ImageFilter.GaussianBlur(blur * SS / 2)), np.float32) / 255.0
    gy, gx = np.gradient(hmap * depth)
    lx, ly, lz = -0.55, -0.65, 0.52                       # light from top-left
    n = np.sqrt(gx ** 2 + gy ** 2 + 1)
    shade = (-gx * lx - gy * ly + lz) / n
    shade = np.clip(0.15 + 0.95 * shade, 0, 1)
    rgb = _ramp(shade)
    return np.dstack([rgb, mask * 255])


def _canvas(s):
    im = Image.new('L', (s, s), 0)
    return im, ImageDraw.Draw(im)


def roundel(s):
    im, d = _canvas(s)
    w = max(2, s // 22)
    d.ellipse([w, w, s - w, s - w], outline=255, width=w)
    d.ellipse([w * 3, w * 3, s - w * 3, s - w * 3], outline=255, width=max(1, w // 2))
    return im


def latin_cross(s):
    im, d = _canvas(s); c = s / 2; t = s * 0.085
    d.rectangle([c - t, s * 0.2, c + t, s * 0.82], fill=255)
    d.rectangle([s * 0.3, s * 0.36 - t, s * 0.7, s * 0.36 + t], fill=255)
    return im


def orthodox_cross(s):
    im, d = _canvas(s); c = s / 2; t = s * 0.07
    d.rectangle([c - t, s * 0.17, c + t, s * 0.84], fill=255)
    d.rectangle([s * 0.4, s * 0.27 - t * .8, s * 0.6, s * 0.27 + t * .8], fill=255)
    d.rectangle([s * 0.29, s * 0.4 - t, s * 0.71, s * 0.4 + t], fill=255)
    a = math.radians(-18); L = s * 0.17
    p = [(c - L * math.cos(a), s * 0.68 - L * math.sin(a)), (c + L * math.cos(a), s * 0.68 + L * math.sin(a))]
    d.line(p, fill=255, width=int(t * 1.7))
    return im


def sun_wheel(s):
    im, d = _canvas(s); c = s / 2; r = s * 0.28; t = int(s * 0.07)
    d.ellipse([c - r, c - r, c + r, c + r], outline=255, width=t)
    d.line([(c, c - r), (c, c + r)], fill=255, width=t); d.line([(c - r, c), (c + r, c)], fill=255, width=t)
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        d.line([(c + r * 1.15 * math.cos(a), c + r * 1.15 * math.sin(a)),
                (c + r * 1.38 * math.cos(a), c + r * 1.38 * math.sin(a))], fill=255, width=max(1, t // 2))
    return im


def crescent(s):
    im, d = _canvas(s); c = s / 2; r = s * 0.29
    d.ellipse([c - r - s * .04, c - r, c + r - s * .04, c + r], fill=255)
    r2 = r * 0.82
    d.ellipse([c - r2 + s * .07, c - r2 - s * .01, c + r2 + s * .07, c + r2 - s * .01], fill=0)
    sx, sy, R = c + s * 0.17, c, s * 0.085                 # five-point star in the hollow
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5; rr = R if k % 2 == 0 else R * 0.42
        pts.append((sx + rr * math.cos(a), sy + rr * math.sin(a)))
    d.polygon(pts, fill=255)
    return im


def menorah(s):
    im, d = _canvas(s); c = s / 2; t = max(2, int(s * 0.045)); top = s * 0.3; base = s * 0.66
    d.line([(c, top), (c, base)], fill=255, width=t)
    for k, rx in enumerate((0.09, 0.17, 0.25)):
        r = s * rx
        d.arc([c - r, top - r, c + r, top + r], 0, 180, fill=255, width=t)
    for x in (-0.25, -0.17, -0.09, 0, 0.09, 0.17, 0.25):         # seven cups
        X = c + s * x
        d.ellipse([X - t * 0.9, top - t * 1.9, X + t * 0.9, top - t * 0.2], fill=255)
    d.polygon([(c - s * .05, base), (c + s * .05, base), (c + s * .15, s * 0.76), (c - s * .15, s * 0.76)], fill=255)
    return im


def dharma_wheel(s):
    im, d = _canvas(s); c = s / 2; r = s * 0.25; t = int(s * 0.05)
    d.ellipse([c - r, c - r, c + r, c + r], outline=255, width=t)
    d.ellipse([c - s * .05, c - s * .05, c + s * .05, c + s * .05], fill=255)
    for k in range(8):
        a = k * math.pi / 4
        d.line([(c, c), (c + r * math.cos(a), c + r * math.sin(a))], fill=255, width=max(1, t // 2 + 1))
        d.ellipse([c + r * 1.18 * math.cos(a) - t * .8, c + r * 1.18 * math.sin(a) - t * .8,
                   c + r * 1.18 * math.cos(a) + t * .8, c + r * 1.18 * math.sin(a) + t * .8], fill=255)
    return im


def crossed_swords(s):
    im, d = _canvas(s); c = s / 2; t = max(2, int(s * 0.05))
    for sgn in (1, -1):
        a = math.radians(45 * sgn); dx, dy = math.sin(a), -math.cos(a)
        tip = (c + dx * s * .40, c + dy * s * .40); pom = (c - dx * s * .34, c - dy * s * .34)
        d.line([pom, tip], fill=255, width=t)
        g = (c - dx * s * .2, c - dy * s * .2); px, py = -dy, dx      # crossguard
        d.line([(g[0] - px * s * .1, g[1] - py * s * .1), (g[0] + px * s * .1, g[1] + py * s * .1)], fill=255, width=t)
        d.ellipse([pom[0] - t, pom[1] - t, pom[0] + t, pom[1] + t], fill=255)
    return im


def _mask(im):
    return np.asarray(im, np.float32) / 255.0


def medallion(fn, size, ring=True):
    s = size * SS
    m = _mask(fn(s))
    if ring:
        m = np.maximum(m, _mask(roundel(s)))
    return m


def paste(dst, rgba_ss, x, y, shadow=True):
    """Reduce a supersampled RGBA float and composite at layout pixel (x, y) (top-left) on dst uint8 RGB."""
    h, w = rgba_ss.shape[:2]
    im = Image.fromarray(np.clip(rgba_ss, 0, 255).astype(np.uint8), 'RGBA').resize((max(1, int(w * XS / SS)), h // SS), Image.LANCZOS)
    a = np.asarray(im, np.float32)
    if shadow:
        sh = Image.fromarray(a[..., 3].astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.5))
        sa = np.asarray(sh, np.float32)[..., None] / 255.0 * 0.75
        y2, x2 = y + 2, x + 2
        reg = dst[y2:y2 + a.shape[0], x2:x2 + a.shape[1]].astype(np.float32)
        dst[y2:y2 + a.shape[0], x2:x2 + a.shape[1]] = (reg * (1 - sa)).astype(np.uint8)
    al = a[..., 3:4] / 255.0
    reg = dst[y:y + a.shape[0], x:x + a.shape[1]].astype(np.float32)
    dst[y:y + a.shape[0], x:x + a.shape[1]] = (a[..., :3] * al + reg * (1 - al)).astype(np.uint8)


def text_mask(text, font_path, px, tracking=0.0):
    f = ImageFont.truetype(font_path, px * SS)
    widths = [f.getlength(ch) for ch in text]
    W = int(sum(widths) + tracking * px * SS * len(text)) + px * SS
    im = Image.new('L', (W, int(px * SS * 1.5)), 0); d = ImageDraw.Draw(im); x = px * SS // 2
    for ch, w in zip(text, widths):
        d.text((x, int(px * SS * 0.15)), ch, font=f, fill=255); x += w + tracking * px * SS
    bb = im.getbbox(); im = im.crop((bb[0] - SS * 4, bb[1] - SS * 4, bb[2] + SS * 4, bb[3] + SS * 4))
    return _mask(im)


FRIEZE = [latin_cross, orthodox_cross, sun_wheel, None, menorah, crescent, dharma_wheel]
FONT = r'C:\Windows\Fonts\timesbd.ttf'
CREDIT = 'A T!DEMARCH Studios Revival Project, No personal credit owed or desired'


def dress(border_rgb):
    """border_rgb: recoloured 1024x768 backdrop (uint8). Returns a dressed copy."""
    out = border_rgb.copy()
    # bottom frieze, centred on y ~ 690
    R, SW, gap = 58, 36, 16
    items = []
    for fn in FRIEZE:
        items.append(('r', fn) if fn else ('c', None))
    seq = []
    for i, it in enumerate(items):
        if i: seq.append(('s', None))
        seq.append(it)
    sizes = {'r': R, 's': SW, 'c': int(R * 1.15)}
    total = int(sum(sizes[k] for k, _ in seq) * XS) + gap * (len(seq) - 1)
    x = (1024 - total) // 2; yc = 694     # between the picker's option boxes (to ~655) and Back/Start (~742)
    for k, fn in seq:
        sz = sizes[k]
        if k == 'r':
            m = medallion(fn, sz)
        elif k == 's':
            m = medallion(crossed_swords, sz, ring=False)
        else:   # the centre: crossed swords in a double roundel - the war itself
            m = np.maximum(medallion(crossed_swords, sz), _mask(roundel(sz * SS).resize((sz * SS, sz * SS))))
        paste(out, emboss(m), x, yc - sz // 2)
        x += int(sz * XS) + gap
    # credit line
    tm = text_mask(CREDIT, FONT, 13, tracking=0.06)
    rgba = emboss(tm, depth=3.0, blur=1.2)
    w = int(tm.shape[1] * XS / SS)
    paste(out, rgba, (1024 - w) // 2, 727, shadow=True)
    # (no top roundels: the faction picker's shields fill the whole top band)
    return out
