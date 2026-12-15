"""Loading screens 1-42: lift each painting off the old map frame and fade it onto the parchment book
used by screens 43-84 (their median, centre re-toned), same vignette style."""
import sys, json, os
import numpy as np
from PIL import Image
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'fe-palette-20261205')); import tga
LS = r'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/loading_screen/'
BOXES = {int(k): v for k, v in json.load(open(os.path.join(HERE, 'boxes2.json'))).items()}
INSET = 3                                   # trim the plate's own edge


def book():
    med = np.load(os.path.join(HERE, 'book.npy')).astype(np.float32)
    H, W = med.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]
    e = ((xx - 525) / 300.0) ** 2 + ((yy - 400) / 250.0) ** 2
    m = ndimage.gaussian_filter(np.clip((1.25 - e) / 0.5, 0, 1), 20)[..., None]
    ring = (e > 1.6) & (e < 2.2) & (xx > 60) & (xx < 960) & (yy > 60) & (yy < 700)
    lum = med.mean(2, keepdims=True)
    ratio = (med[ring] / np.maximum(med[ring].mean(1, keepdims=True), 1)).mean(0)
    base = np.full_like(lum, lum[ring].mean())
    # grain: high-pass of a clean lower-left page patch, tiled
    patch = lum[560:700, 80:300]; hp = patch - ndimage.gaussian_filter(patch, (6, 6, 0))
    reps = (H // hp.shape[0] + 1, W // hp.shape[1] + 1, 1)
    grain = np.tile(hp, reps)[:H, :W]
    tone = (base + grain + 0.35 * (ndimage.gaussian_filter(lum, (40, 40, 0)) - base)) * ratio
    return np.clip(med * (1 - m) + tone * m, 0, 255)


def vignette(w, h, feather):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = np.minimum(xx, w - 1 - xx); dy = np.minimum(yy, h - 1 - yy)
    d = np.minimum(dx, dy)
    a = np.clip(d / feather, 0, 1)
    rough = ndimage.gaussian_filter(np.random.RandomState(7).rand(h, w).astype(np.float32), 9)
    rough = (rough - rough.mean()) / (rough.std() + 1e-6)
    a = np.clip(a + 0.10 * rough * (a < 1), 0, 1)
    return a ** 1.4


def compose(i, page):
    src = tga.read(LS + 'loading_screen_%d.tga' % i)[0][..., :3].astype(np.float32)
    x0, y0, x1, y1 = BOXES[i]
    art = src[y0 + INSET:y1 - INSET, x0 + INSET:x1 - INSET]
    # fit inside the open spread like 43-84: max 600 x 530, centred on (515, 375)
    ah, aw = art.shape[:2]; s = min(680 / aw, 530 / ah, 1.15)
    nw, nh = int(aw * s), int(ah * s)
    art = np.asarray(Image.fromarray(art.astype(np.uint8)).resize((nw, nh), Image.LANCZOS), np.float32)
    # printed-on-parchment look: slight warm tone, lifted blacks
    grey = art.mean(2, keepdims=True)
    art = 0.85 * art + 0.15 * grey * np.array([1.10, 1.0, 0.80])
    art = 18 + art * (1 - 18 / 255.0)
    out = page.copy()
    cx, cy = 515, 375; ox, oy = cx - nw // 2, cy - nh // 2
    a = vignette(nw, nh, feather=max(28, int(min(nw, nh) * 0.09)))[..., None]
    reg = out[oy:oy + nh, ox:ox + nw]
    mult = reg * art / 235.0                   # parchment shows through in the fade
    mixed = art * a + (mult * 0.3 + reg * 0.7) * (1 - a) * np.clip(a * 3, 0, 1) + reg * (1 - a) * (1 - np.clip(a * 3, 0, 1))
    out[oy:oy + nh, ox:ox + nw] = mixed
    return np.clip(out, 0, 255).astype(np.uint8)


if __name__ == '__main__':
    page = book()
    Image.fromarray(page.astype(np.uint8)).save(os.path.join(HERE, 'look', 'book_final.png'))
    ids = [int(a) for a in sys.argv[1:]] or [1, 8, 24, 36]
    os.makedirs(os.path.join(HERE, 'preview'), exist_ok=True)
    for i in ids:
        Image.fromarray(compose(i, page)).save(os.path.join(HERE, 'preview', 'ls_%d.jpg' % i), quality=88)
