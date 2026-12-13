"""DLVA's own Religious War backdrop on DLV:BB's style (Ian 12-05: "our own retheme based off of the BB style").

Base: DLV:BB 4.36's open-book parchment backdrop (Sources/DLVBB4.36/.../menu/_m2_border.tga), BB's blood
splash kept on the left page. Changes:
- the armourer plate on the right page is lifted out (menu buttons sit over it and were hard to read);
  the page is refilled with its own parchment and grain;
- a faint ink device on the right page: Cross and Crescent facing across crossed swords in a roundel;
- the parchment is dimmed and slightly cooled so white and orange menu text read on it;
- faiths.dress(): the bronze faith frieze and the T!DEMARCH credit line along the foot of the book.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
import tga, faiths

BB = r'C:/Users/ian_c/Documents/DLVA/Sources/DLVBB4.36/DLVBB4.6/data/menu/_m2_border.tga'
PLATE = (600, 100, 940, 660)          # x0, y0, x1, y1 of the plate (1024x768 layout)
DIM = 0.70
COOL = 0.12                           # pull toward neutral grey-brown


def _soft_box(shape, box, feather):
    m = np.zeros(shape, np.float32)
    x0, y0, x1, y1 = box
    m[y0:y1, x0:x1] = 1
    return ndimage.gaussian_filter(m, feather)


def lift_plate(rgb):
    f = rgb.astype(np.float32)
    hard = np.zeros(f.shape[:2], np.float32); x0, y0, x1, y1 = PLATE; hard[y0:y1, x0:x1] = 1
    # low-frequency fill: per row, blend linearly between the clean page just left and right of the plate
    L = ndimage.gaussian_filter(f[:, x0 - 14:x0 - 4].mean(1), (6, 0))
    R = ndimage.gaussian_filter(f[:, x1 + 4:x1 + 14].mean(1), (6, 0))
    t = np.linspace(0, 1, f.shape[1])[None, :, None]
    t = np.clip((t * f.shape[1] - x0) / (x1 - x0), 0, 1)
    smooth = L[:, None, :] * (1 - t) + R[:, None, :] * t
    smooth = np.stack([ndimage.gaussian_filter(smooth[..., c], 10) for c in range(3)], -1)
    # parchment grain: high-pass of a clean strip of the left page, tiled with mirroring
    src = f[590:700, 70:470]       # left page below the blood: plain parchment
    grain = src - np.stack([ndimage.gaussian_filter(src[..., c], 6) for c in range(3)], -1)
    gh, gw = grain.shape[:2]
    H, W = f.shape[:2]
    tile = np.concatenate([grain, grain[::-1]], 0); tile = np.concatenate([tile, tile[:, ::-1]], 1)
    reps = (H // tile.shape[0] + 1, W // tile.shape[1] + 1, 1)
    g = np.tile(tile, reps)[:H, :W]
    fill = smooth + g * 0.9
    a = _soft_box(f.shape[:2], (x0 + 2, y0 + 2, x1 - 2, y1 - 2), 16)[..., None]
    return np.clip(f * (1 - a) + fill * a, 0, 255)


def ink_device(rgb, cx=760, cy=390, size=300, strength=0.30):
    """Faint brown-ink engraving: Latin cross and crescent facing across crossed swords, in a double roundel."""
    S = faiths.SS; s = size * S
    m = np.zeros((s, s), np.float32)
    m = np.maximum(m, faiths._mask(faiths.roundel(s)))
    inner = int(s * 0.5)
    for fn, ox in ((faiths.latin_cross, 0.08), (faiths.crescent, 0.42)):
        im = fn(inner)
        mm = np.zeros((s, s), np.float32); x = int(s * ox); y = int(s * 0.25)
        mm[y:y + inner, x:x + inner] = faiths._mask(im)
        m = np.maximum(m, mm)
    sw = faiths._mask(faiths.crossed_swords(int(s * 0.36)))
    k = sw.shape[0]; y = int(s * 0.60); x = (s - k) // 2
    m[y:y + k, x:x + k] = np.maximum(m[y:y + k, x:x + k], sw)
    small = Image.fromarray((m * 255).astype(np.uint8)).resize((int(size * faiths.XS), size), Image.LANCZOS)
    a = np.asarray(small, np.float32)[..., None] / 255.0 * strength
    ink = np.array([52, 34, 20], np.float32)
    h, w = a.shape[:2]; y0 = cy - h // 2; x0 = cx - w // 2
    reg = rgb[y0:y0 + h, x0:x0 + w]
    rgb[y0:y0 + h, x0:x0 + w] = reg * (1 - a) + ink * a
    return rgb


def calm(f):
    grey = f.mean(2, keepdims=True) * np.array([1.04, 0.98, 0.90])
    return np.clip(((1 - COOL) * f + COOL * grey) * DIM, 0, 255)


def build():
    bb, _ = tga.read(BB)
    f = lift_plate(bb[..., :3])
    f = ink_device(f)
    f = calm(f).astype(np.uint8)
    return faiths.dress(f)


if __name__ == '__main__':
    import sys
    Image.fromarray(build()).save(sys.argv[1] if len(sys.argv) > 1 else 'bb/backdrop_preview.png')
