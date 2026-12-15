"""Re-engrave the light (african/middle_eastern/steppe) campaign bar's lower stone course:
the old carved "Deus lo Vult" becomes "DEUS LO VULT: ASCENDANCE" (Times New Roman Bold caps,
wide tracking, carved: dark letters with a 1 px light lower edge), across the course under the
zoom buttons and the date. usage: python engrave_light.py <in.tga> <out.tga> [preview.png]"""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
TEXT = 'DEUS LO VULT: ASCENDANCE'
X0, X1, Y0, Y1 = 6, 242, 35, 48        # the lower course (art px)
CLEAR = (124, 241, 35, 48, 60, 92)     # old engraving; mirrored tiles of plain stone at x 60-92
SS = 4
INK, LIGHT = (104, 66, 34, 255), (250, 238, 214, 210)

def tile(px, x0, x1, y0, y1, s0, s1):
    w = s1 - s0
    for y in range(y0, y1):
        for x in range(x0, x1):
            k = (x - x0) % (2 * w); px[x, y] = px[s0 + (k if k < w else 2 * w - 1 - k), y]

def text_mask(w, h):
    f = None
    for size in range(60, 10, -1):           # supersampled font size
        font = ImageFont.truetype('C:/Windows/Fonts/timesbd.ttf', size)
        track = size * 0.18
        widths = [font.getlength(c) for c in TEXT]
        total = sum(widths) + track * (len(TEXT) - 1)
        asc = font.getbbox('H')
        if total <= (w - 4) * SS and (asc[3] - asc[1]) <= (h - 4) * SS: f = (font, track, widths, total, asc); break
    font, track, widths, total, asc = f
    m = Image.new('L', (w * SS, h * SS), 0); d = ImageDraw.Draw(m)
    x = (w * SS - total) / 2; y = (h * SS - (asc[3] - asc[1])) / 2 - asc[1]
    for c, cw in zip(TEXT, widths): d.text((x, y), c, font=font, fill=255); x += cw + track
    return m.resize((w, h), Image.LANCZOS), size

def main(src, dst, preview=None):
    im = Image.open(src).convert('RGBA'); orig = im.copy(); px = im.load()
    tile(px, *CLEAR)
    w, h = X1 - X0, Y1 - Y0
    mask, size = text_mask(w, h)
    hi = Image.new('L', (w, h), 0); hi.paste(mask, (1, 1)); hi = Image.eval(hi, lambda v: v)
    region = im.crop((X0, Y0, X1, Y1))
    region = Image.composite(Image.new('RGBA', (w, h), LIGHT), region, hi.point(lambda v: int(v * 0.8)))
    region = Image.composite(Image.new('RGBA', (w, h), INK), region, mask)
    region.putalpha(im.crop((X0, Y0, X1, Y1)).split()[-1])   # keep the bar's own alpha
    im.paste(region, (X0, Y0))
    im.save(dst); print('font px (x%d):' % SS, size)
    if preview:
        def strip(i):
            c = i.crop((0, 0, 280, 50)); bg = Image.new('RGB', c.size, (40, 34, 28)); bg.paste(c, mask=c.split()[-1])
            return bg.resize((700, 125), Image.LANCZOS)
        p = Image.new('RGB', (700, 250)); p.paste(strip(orig), (0, 0)); p.paste(strip(im), (0, 125)); p.save(preview)

if __name__ == '__main__':
    main(*sys.argv[1:4])
