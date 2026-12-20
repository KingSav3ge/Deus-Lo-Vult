"""Gold title lettering, an aureole of light, and a lit background for the DLVA launcher.
Same emboss as rw_faiths (light from top-left), on the gold ramp. usage: python make_extras.py <world-map-review.png>"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rw_faiths as F
import fepalette as P
F.BRONZE = [(0.0, (74, 46, 14)), (0.35, (156, 108, 38)), (0.6, (214, 166, 76)), (0.85, (248, 216, 140)), (1.0, (255, 246, 210))]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen_gold')
SS = F.SS
SERIF_B = '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'
SERIF_I = '/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf'


def down(a, w, h):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA').resize((w, h), Image.LANCZOS)


def lettering(text, font, size, track, name, depth=7.0):
    f = ImageFont.truetype(font, size * SS)
    widths = [f.getbbox(c)[2] - f.getbbox(c)[0] if c != ' ' else size * SS * 0.3 for c in text]
    W = int(sum(widths) + track * SS * (len(text) - 1) + 40 * SS); H = int(size * SS * 1.35)
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m); x = 20 * SS
    for c, cw in zip(text, widths):
        if c != ' ':
            b = f.getbbox(c); d.text((x - b[0], int(size * SS * 0.12)), c, font=f, fill=255)
        x += cw + track * SS
    mm = np.asarray(m, np.float32) / 255
    rel = F.emboss(mm, depth, 2.0)
    w, h = W // SS, H // SS
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    sh = down(np.dstack([np.full(mm.shape, 20), np.full(mm.shape, 12), np.zeros_like(mm), mm * 230]), w, h).filter(ImageFilter.GaussianBlur(2))
    img.alpha_composite(sh, (2, 3))
    img = Image.alpha_composite(img, down(rel, w, h))
    img = img.crop(img.getbbox())
    img.save(os.path.join(OUT, name)); print(name, img.size)


def aureole(s=640, name='aureole.png'):
    """Rays of light from a centre, fading out: the glory behind a saint, behind the title."""
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32); c = s / 2
    r = np.hypot(xx - c, yy - c) / c; a = np.arctan2(yy - c, xx - c)
    rays = 0.5 + 0.5 * np.cos(a * 36)                     # 36 rays
    rays = rays ** 3 * np.clip(1 - r, 0, 1) ** 1.6
    glow = np.clip(1 - r, 0, 1) ** 2.2
    alpha = np.clip(rays * 120 + glow * 120, 0, 255)
    rgb = np.dstack([np.full((s, s), 255), np.full((s, s), 214), np.full((s, s), 140)])
    Image.fromarray(np.dstack([rgb, alpha]).astype(np.uint8), 'RGBA').filter(ImageFilter.GaussianBlur(1.2)).save(os.path.join(OUT, name))


def background(src, name='background.jpg'):
    im = Image.open(src).convert('RGB'); w, h = im.size
    im = im.crop((0, int(h * 0.072), w, int(h * 0.935))); W, H = im.size
    im = im.crop((int(W * 0.34), 0, W, int(H * 0.92)))
    im = im.resize((1600, int(1600 * im.size[1] / im.size[0])), Image.LANCZOS)
    s = P.recolour(np.asarray(im), gain=0.95, keep=0.08).astype(np.float32)
    # warm the sepia toward gold
    s = s * np.array([1.10, 0.98, 0.78], np.float32)
    w, h = im.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    light = np.exp(-(((xx / w - 0.62) / 0.55) ** 2 + ((yy / h - 0.05) / 0.7) ** 2))   # light falls from above
    s = s * (0.45 + 0.75 * light[..., None]) + light[..., None] * np.array([60, 42, 12], np.float32)
    Image.fromarray(s.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5)).save(os.path.join(OUT, name), quality=88)


lettering('DEUS LO VULT', SERIF_B, 64, 10, 'title.png')
lettering('ASCENDANCE', SERIF_B, 26, 14, 'subtitle.png', depth=4.0)
lettering('DEUS LO VULT', SERIF_B, 22, 4, 'title_small.png', depth=3.0)
lettering('PLAY', SERIF_B, 30, 10, 'play_word.png', depth=4.0)
aureole()
background(sys.argv[1])
