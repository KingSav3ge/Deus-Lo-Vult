import os, csv
from PIL import Image, ImageDraw, ImageFont
ST = r"C:\Users\ian_c\Documents\DLVA\work\landmark-sepia-stage-20261204"
rows = list(csv.DictReader(open(os.path.join(ST, 'MANIFEST.csv'))))
lv_order = []
for r in rows:
    if r['culture'] == 'northern_european' and r['state'] == 'constructed':
        lv_order.append((r['level'], r['path']))
cols = 5; cw, ch, lh = 300, 245, 22
n = len(lv_order); nr = (n + cols - 1) // cols
sheet = Image.new('RGB', (cols * (cw + 10) + 10, 40 + nr * (ch + lh + 10)), (58, 52, 44))
d = ImageDraw.Draw(sheet)
try:
    f = ImageFont.truetype('arial.ttf', 15); ft = ImageFont.truetype('arialbd.ttf', 18)
except Exception:
    f = ft = ImageFont.load_default()
d.text((10, 10), f'DLVA landmark sepia stage 2026-12-04  -  {n} levels, northern_european constructed 300x245 (staged, not installed)', fill=(240, 230, 210), font=ft)
for i, (lv, p) in enumerate(lv_order):
    x = 10 + (i % cols) * (cw + 10); y = 40 + (i // cols) * (ch + lh + 10)
    im = Image.open(os.path.join(ST, p)).convert('RGBA')
    bg = Image.new('RGBA', im.size, (58, 52, 44, 255)); bg.alpha_composite(im)
    sheet.paste(bg.convert('RGB'), (x, y))
    d.text((x + 4, y + ch + 2), lv, fill=(240, 230, 210), font=f)
out = os.path.join(ST, 'review-sheet.png')
sheet.save(out, optimize=True)
if os.path.getsize(out) > 2_000_000:
    sheet.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(out, optimize=True)
print(os.path.getsize(out), sheet.size)
