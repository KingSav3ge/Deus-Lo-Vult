"""Clear the painted "Deus lo Vult" lettering from the campaign radar bar of DLV's culture
stratpage_01 art, where the engine writes the season icon and the date.
usage: python clear_bar.py <in.tga> <style> <out.tga> [preview.png]
styles: dark (eastern/northern/southern european), greek (scroll sign), light (african/middle_eastern/steppe)
Only the rectangle named for the style changes; every other pixel is copied unchanged.
"""
import sys
from PIL import Image

# style: (erase x0, x1, y0, y1, source x0, x1)  art pixels of the 512x512 page
STYLES = {
    'dark':  (72, 190, 11, 44, 212, 228),   # lettering; mirrored tiles of the plain stone right of the seal
    'greek': (142, 237, 22, 40, 84, 108),   # scroll sign interior; tiles of plain plank between '-' and the bolt
    'light': (124, 238, 19, 33, 0, 0),      # the carved script course the date sits on; rows of the plain course above
}

def tile_fill(px, x0, x1, y0, y1, s0, s1):
    w = s1 - s0
    for y in range(y0, y1):
        for x in range(x0, x1):
            k = (x - x0) % (2 * w)
            sx = s0 + (k if k < w else 2 * w - 1 - k)   # mirrored tiling
            px[x, y] = px[sx, y]

def row_fill(px, x0, x1, y0, y1, ref_rows):
    """fill each column from clean rows of the same column (for horizontal grain: wood, stone courses)"""
    for x in range(x0, x1):
        for y in range(y0, y1):
            ry = ref_rows[(y - y0) % len(ref_rows)]
            px[x, y] = px[x, ry]

def feather(px, orig, x0, x1, y0, y1, n=3):
    for y in range(y0, y1):
        for i in range(n):
            a = (i + 1) / (n + 1)
            for x in (x0 + i, x1 - 1 - i):
                o = orig[x, y]; f = px[x, y]
                px[x, y] = tuple(int(o[c] * (1 - a) + f[c] * a) for c in range(4))

def main(src, style, dst, preview=None):
    im = Image.open(src); mode = im.mode
    im = im.convert('RGBA'); orig = im.copy(); px = im.load(); op = orig.load()
    x0, x1, y0, y1, s0, s1 = STYLES[style]
    if style == 'dark':
        tile_fill(px, x0, x1, y0, y1, s0, s1)
    elif style == 'greek':
        tile_fill(px, x0, x1, y0, y1, s0, s1)
    else:
        row_fill(px, x0, x1, y0, y1, list(range(12, 19)))
    feather(px, op, x0, x1, y0, y1, 3 if style != 'greek' else 1)
    out = im if mode == 'RGBA' else im.convert(mode)
    out.save(dst)
    if preview:
        def strip(i):
            c = i.crop((0, 0, 280, 50)); bg = Image.new('RGB', c.size, (255, 0, 255)); bg.paste(c, mask=c.split()[-1])
            return bg.resize((840, 150), Image.NEAREST)
        p = Image.new('RGB', (840, 300)); p.paste(strip(orig), (0, 0)); p.paste(strip(im), (0, 150)); p.save(preview)

if __name__ == '__main__':
    main(*sys.argv[1:5])
