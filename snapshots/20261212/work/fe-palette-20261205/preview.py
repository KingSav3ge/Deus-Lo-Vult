"""Preview the calmer palette on Ian's own screenshots (2560x1440).

The front end stretches the 1024x768 layout to the screen (x 2.5, y 1.875). Each screenshot pixel that
matches the stretched _m2_border.tga is background: it gets the same colour change the texture will
get. Text, shields and unit pictures differ from the border and are kept. On the main menu the title
is redrawn with its restored alpha so the orange box goes.
"""
import sys, os
import numpy as np
from PIL import Image
import tga, palette, faiths

HERE = os.path.dirname(os.path.abspath(__file__))
M = r'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/menu/'
W, H = 2560, 1440


def stretched_border():
    b, _ = tga.read(M + '_m2_border.tga')
    return np.asarray(Image.fromarray(b[:, :, :3]).resize((W, H), Image.BILINEAR)).astype(np.int16)


def dressed_border():
    b, _ = tga.read(M + '_m2_border.tga')
    d = faiths.dress(palette.recolour(b[:, :, :3]))
    return np.asarray(Image.fromarray(d).resize((W, H), Image.BILINEAR))


def recolour_shot(shot, border, dressed):
    new_b = dressed.astype(np.int16)
    s = shot.astype(np.int16)
    diff = np.abs(s - border).sum(2)
    w = np.clip(1 - (diff - 12) / 40.0, 0, 1)[..., None]           # 1 = background, 0 = overlay
    # overlays drawn over the border (semi-transparent panels) still carry its orange: recolour
    # them through the same ramp, but more gently, so panels and text keep their own contrast
    over = palette.recolour(shot, gain=0.95, keep=0.35).astype(np.int16)
    orangeish = _orange_mask(shot)[..., None]
    o = w * new_b + (1 - w) * (orangeish * over + (1 - orangeish) * s)
    return np.clip(o, 0, 255).astype(np.uint8)


def _orange_mask(rgb):
    """Pixels that are the menu's flat orange/brown fill (panels), not text, shields or pictures."""
    f = rgb.astype(np.float32)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    mx = f.max(2); mn = f.min(2)
    sat = (mx - mn) / np.maximum(mx, 1)
    hue_ok = (r >= g) & (g >= b) & ((g - b) > 0.25 * (r - b))       # orange to brown
    m = hue_ok & (sat > 0.35) & (mx < 200)                          # leave bright orange text
    return m.astype(np.float32)


def draw_logo(img, logo_rgba, bg):
    """Title at lnt (274,2) 490x171, stretched x2.5 y1.875; alpha restored."""
    x0, y0 = int(274 * 2.5), int(2 * 1.875)
    w, h = int(490 * 2.5), int(171 * 1.875) + 3
    lg = np.asarray(Image.fromarray(logo_rgba[0:172, 0:490]).resize((w, h), Image.BILINEAR)).astype(np.float32)
    a = lg[..., 3:4] / 255.0
    region = bg[y0:y0 + h, x0:x0 + w].astype(np.float32)
    img[y0:y0 + h, x0:x0 + w] = np.clip(a * lg[..., :3] + (1 - a) * region, 0, 255).astype(np.uint8)


def main(out_dir, logo_path, *shots):
    border = stretched_border()
    bg_new = dressed_border()
    logo, _ = tga.read(logo_path)
    for p in shots:
        shot = np.asarray(Image.open(p).convert('RGB'))
        if shot.shape[:2] != (H, W):
            print('skip size', p, shot.shape); continue
        new = recolour_shot(shot, border, bg_new)
        if 'main' in os.path.basename(p).lower():
            draw_logo(new, logo, bg_new)
        name = os.path.splitext(os.path.basename(p))[0]
        both = Image.new('RGB', (W, H * 2))
        both.paste(Image.fromarray(shot), (0, 0)); both.paste(Image.fromarray(new), (0, H))
        both.resize((W // 2, H)).save(os.path.join(out_dir, name + '_before_after.jpg'), quality=88)
        Image.fromarray(new).save(os.path.join(out_dir, name + '_after.jpg'), quality=90)
        print('wrote', name)


if __name__ == '__main__':
    main(*sys.argv[1:])
