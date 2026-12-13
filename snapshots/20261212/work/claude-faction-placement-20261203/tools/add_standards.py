"""Give factions that share a standard_index their own army-flag symbol (gold-rimmed disc of their small logo).
usage: add_standards.py LIVE_DATA DLV_DATA STAGE_DATA"""
import sys, os, re, math
from collections import Counter
from PIL import Image, ImageDraw, ImageChops
L, DLV, OUT = sys.argv[1:4]
Q = [(0, 0), (64, 0), (0, 64), (64, 64)]
std = open(L + '/descr_standards.txt', encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in std else '\n'
fs = std[std.index('factions'):std.index('rebels_factions')]
pages = re.findall(r'symbols\s+(\S+)', fs)
sm = open(L + '/descr_sm_factions.txt', encoding='latin-1', newline='').read(); lines = sm.split('\n')
order, idx, cur = [], {}, None
for l in lines:
    m = re.match(r'faction\s+([^\s,]+)', l)
    if m: cur = m.group(1); order.append(cur)
    m = re.match(r'\s*standard_index\s+(\d+)', l)
    if m: idx[cur] = int(m.group(1))
seen, redo = set(), []
for f in order:
    if idx[f] in seen: redo.append(f)
    seen.add(idx[f])
nxt = max(idx.values()) + 1; new = {}
for f in redo: new[f] = nxt; nxt += 1
print('reassign', new)
tmpl = Image.open(DLV + '/banners/symbols1.tga').convert('RGBA').crop((0, 0, 64, 64))
rim = Image.new('RGBA', (64, 64), (0, 0, 0, 0)); rp, tp = rim.load(), tmpl.load()
for x in range(64):
    for y in range(64):
        if 25.2 <= math.hypot(x - 31.5, y - 31.5) <= 32.5: rp[x, y] = tp[x, y]
xml = open(L + '/ui/shared.sd.xml', encoding='utf-8').read(); spr = {}
for pm in re.finditer(r'<page file="([^"]+)"[^>]*>(.*?)</page>', xml, re.S):
    for m in re.finditer(r'<sprite name="([^"]+)" x="(\d+)" y="(\d+)" w="(\d+)" h="(\d+)"', pm.group(2)): spr[m.group(1)] = (pm.group(1),) + tuple(map(int, m.groups()[1:]))
def art(f):
    pg, x, y, w, h = spr['SMALL_FACTION_LOGO_BB_' + f.upper()]
    sm_ = Image.open(L + '/ui/' + pg).convert('RGBA').crop((x, y, x + w, y + h))
    px = [p[:3] for p in sm_.getdata() if p[3] > 200]
    bg = Counter((r // 32 * 32 + 16, g // 32 * 32 + 16, b // 32 * 32 + 16) for r, g, b in px).most_common(1)[0][0]
    c = Image.new('RGBA', (224, 224), tuple(int(v * 0.7) for v in bg) + (255,)); c.alpha_composite(sm_.resize((150, 150), Image.LANCZOS), (37, 37)); return c
def disc(im):
    a = im.resize((56, 56), Image.LANCZOS); c = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    m = Image.new('L', (256, 256), 0); ImageDraw.Draw(m).ellipse((24, 24, 232, 232), fill=255); m = m.resize((64, 64), Image.LANCZOS)
    inner = Image.new('RGBA', (64, 64), (0, 0, 0, 0)); inner.paste(a, (4, 4)); inner.putalpha(ImageChops.multiply(inner.getchannel('A'), m))
    c.alpha_composite(inner); c.alpha_composite(rim); return c
imgs = {}
for f, i in new.items():
    p = i // 4
    if p not in imgs:
        if p < len(pages): imgs[p] = Image.open(L + '/' + pages[p]).convert('RGBA')
        else: imgs[p] = Image.new('RGBA', (128, 128), (0, 0, 0, 0))
    imgs[p].paste(disc(art(f)), Q[i % 4])
for p, im in sorted(imgs.items()):
    if p >= len(pages): pages.append('banners/dlva/symbols_%02d.tga' % (p + 1))
    assert pages[p].startswith('banners/dlva/'), pages[p]
    os.makedirs(os.path.dirname(OUT + '/' + pages[p]), exist_ok=True); im.save(OUT + '/' + pages[p])
body = 'factions' + nl + ''.join('symbols\t\t\t\t%s%s' % (p, nl) for p in pages)
open(OUT + '/descr_standards.txt', 'w', encoding='latin-1', newline='').write(std.replace(fs, body))
cur = None
for k, l in enumerate(lines):
    m = re.match(r'faction\s+([^\s,]+)', l)
    if m: cur = m.group(1)
    m = re.match(r'(\s*standard_index\s+)(\d+)(.*)$', l, re.S)
    if m and cur in new: lines[k] = m.group(1) + str(new[cur]) + m.group(3)
open(OUT + '/descr_sm_factions.txt', 'w', encoding='latin-1', newline='').write('\n'.join(lines))
W = Image.new('RGBA', (len(new) * 70, 84), (118, 108, 86, 255)); d = ImageDraw.Draw(W)
for k, (f, i) in enumerate(new.items()):
    W.alpha_composite(imgs[i // 4].crop(Q[i % 4] + (Q[i % 4][0] + 64, Q[i % 4][1] + 64)), (k * 70 + 3, 2)); d.text((k * 70 + 2, 70), f[:11], fill=(20, 15, 10))
W.save(OUT + '/../../../../standards9-preview.png'); print(len(pages), 'pages')
