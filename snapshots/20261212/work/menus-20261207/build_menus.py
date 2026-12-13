"""Menu theme pass 2 (Ian 12-07: "Dive into the menus and improve them to go with the theme").

Builds, from the live mod and the base game, into stage/:
  menu/textures/fe_texture1.TGA  title wordmark (0,0-490,171): orange -> the faith frieze's bronze ramp. Icons untouched.
  menu/m2_border.tga             base game sheet (silver-blue menu bars, headers, scrolls) -> bronze.
  menu/textures/fe_texture3.tga  base game grey stone grid -> bronze-tinted umber stone.
  menu/textures/fe_texture4.tga  base game buttons (bars, ticks, crosses, chevrons, boxes) -> bronze;
                                 the menu-bar crosshatch becomes a darker ink band so the orange labels read.
  menu/_m2_border.tga            Religious War backdrop rebuilt with the ink device at 20% (was 30%), so it
                                 sits quieter under the faction picker's text.
Alpha is kept byte for byte except the bar crosshatch (alpha 38 -> 70).
  py -3.13 build_menus.py            (writes stage/ and previews)
"""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
FE = os.path.join(HERE, '..', 'fe-palette-20261205'); sys.path.insert(0, FE)
import tga, faiths, bbtheme

GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
MOD = os.path.join(GAME, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')
BASE = os.path.join(GAME, 'data')
STAGE = os.path.join(HERE, 'stage')
LOOK = os.path.join(HERE, 'preview')


def luma(rgb):
    return rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114


def bronze(rgba, box=None, lo=2, hi=99.5, gamma=0.9, keep=0.0):
    """Luminance -> faiths.BRONZE ramp inside box (x0,y0,x1,y1); alpha untouched."""
    out = rgba.copy()
    x0, y0, x1, y1 = box or (0, 0, rgba.shape[1], rgba.shape[0])
    reg = out[y0:y1, x0:x1].astype(np.float32)
    vis = reg[..., 3] > 8
    if not vis.any():
        return out
    L = luma(reg[..., :3])
    a, b = np.percentile(L[vis], lo), np.percentile(L[vis], hi)
    v = np.clip((L - a) / max(b - a, 1), 0, 1) ** gamma
    col = faiths._ramp(v)
    col = col * (1 - keep) + reg[..., :3] * keep
    reg[..., :3] = np.where(vis[..., None], col, reg[..., :3])
    out[y0:y1, x0:x1] = np.clip(reg, 0, 255).astype(np.uint8)
    return out


def ink_band(rgba, box, ink=(52, 34, 20), alpha=70):
    """The menu-bar crosshatch (faint, alpha < 60): recolour to ink and darken a little."""
    x0, y0, x1, y1 = box
    reg = rgba[y0:y1, x0:x1]
    m = (reg[..., 3] > 0) & (reg[..., 3] < 60)
    L = luma(reg[..., :3].astype(np.float32)) / 255.0
    shade = (0.75 + 0.5 * L)[..., None] * np.array(ink, np.float32)
    reg[..., :3] = np.where(m[..., None], np.clip(shade, 0, 255), reg[..., :3]).astype(np.uint8)
    reg[..., 3] = np.where(m, np.minimum(255, (reg[..., 3].astype(int) * alpha) // 38), reg[..., 3]).astype(np.uint8)
    return rgba


def title(live):
    a, info = tga.read(live)
    return bronze(a, (0, 0, 490, 171), gamma=1.05), info['bpp']


def m2_border(src):
    a, info = tga.read(src)
    unused = (a[..., :3] == 205).all(-1)                 # flat grey filler outside every region
    a2 = a.copy(); a2[unused, 3] = 0
    out = bronze(a2, gamma=1.2); out[unused] = a[unused]
    out[..., :3] = (out[..., :3].astype(np.float32) * 0.85).astype(np.uint8)
    return out, info['bpp']


def fe3(src):
    a, info = tga.read(src)
    out = bronze(a, gamma=1.0)
    out[..., :3] = (out[..., :3].astype(np.float32) * 0.62).astype(np.uint8)   # dark stone, not bright brass
    return out, info['bpp']


def fe4(src):
    a, info = tga.read(src)
    out = a.copy()
    # whole sheet bronze except the GameSpy logo block (top right, unused)
    out = bronze(out, gamma=1.3)
    out[..., :3] = (out[..., :3].astype(np.float32) * 0.82).astype(np.uint8)   # aged bronze: white labels must read on the bars
    out[0:50, 290:500] = a[0:50, 290:500]
    # the long anchor bar (main-menu buttons): crosshatch -> ink band
    out = ink_band(out, (40, 160, 365, 210))
    # the 2x5 crosshatch tiles at top left (list/table backgrounds)
    out = ink_band(out, (0, 0, 290, 140))
    return out, info['bpp']


def backdrop():
    bb, _ = tga.read(bbtheme.BB)
    f = bbtheme.lift_plate(bb[..., :3])
    f = bbtheme.ink_device(f, strength=0.20)
    f = bbtheme.calm(f).astype(np.uint8)
    return faiths.dress(f), 24


JOBS = {
    r'menu\textures\fe_texture1.TGA': lambda: title(os.path.join(MOD, r'menu\textures\fe_texture1.TGA')),
    r'menu\m2_border.tga': lambda: m2_border(os.path.join(BASE, r'menu\m2_border.tga')),
    r'menu\textures\fe_texture3.tga': lambda: fe3(os.path.join(BASE, r'menu\textures\fe_texture3.tga')),
    r'menu\textures\fe_texture4.tga': lambda: fe4(os.path.join(BASE, r'menu\textures\fe_texture4.tga')),
    r'menu\_m2_border.tga': backdrop,
}


def sheet(rel, arr):
    im = Image.fromarray(arr if arr.shape[2] == 4 else np.dstack([arr, np.full(arr.shape[:2], 255, np.uint8)]))
    bg = Image.new('RGBA', im.size, (70, 60, 48, 255)); bg.alpha_composite(im)
    bg.convert('RGB').save(os.path.join(LOOK, rel.replace('\\', '_') + '.png'))


if __name__ == '__main__':
    os.makedirs(LOOK, exist_ok=True)
    for rel, job in JOBS.items():
        arr, bpp = job()
        dst = os.path.join(STAGE, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
        if arr.shape[2] == 3:
            arr = np.dstack([arr, np.full(arr.shape[:2], 255, np.uint8)])
        tga.write(dst, arr, bpp=bpp)
        sheet(rel, arr)
        print('staged', rel, arr.shape, bpp)
