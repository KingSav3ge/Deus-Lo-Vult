"""Strat-map army standards for all factions + restore DLV's descr_ui_colour_db.
usage: build_standards.py LIVE_DATA DLV_DATA LOGO_DIR STAGE_DATA
- descr_standards.txt: DLV 6.0 layout; symbol pages 1-8 = DLV's (DLV-original factions keep their DLV symbol and index);
  every other faction gets a new unique standard_index (33+) and a round gold-rimmed symbol drawn from its arms
  (herald blazon if it has one, else its small logo), on new pages banners/dlva/symbols_NN.tga (4 per 128x128 page,
  quadrants TL, TR, BL, BR).
- descr_sm_factions.txt: standard_index rewritten.
- descr_ui_colour_db.txt: DLV 6.0 copy."""
import sys, os, re, json, math, shutil
from PIL import Image, ImageDraw, ImageFilter, ImageChops
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import herald_render as HR
L, DLV, LOGO, OUT = sys.argv[1:5]
os.makedirs(OUT + '/banners/dlva', exist_ok=True)
plan = json.load(open(LOGO + '/plan.json'))
# DLV-original owners: live faction -> DLV standard index (their symbol is on DLV pages 1-8)
OWN = {'england': 12, 'france': 10, 'holy_roman_empire': 11, 'castile': 18, 'venice': 0, 'sicily': 1, 'lombard_league': 2,
       'scotland': 6, 'byzantine_empire': 15, 'novgorod': 26, 'almohads': 16, 'rum': 9, 'ayyubids': 5, 'denmark': 4,
       'portugal': 13, 'poland': 14, 'hungary': 19, 'papal_states': 3, 'mongols': 8, 'georgia': 20, 'slave': 32,
       'flanders': 23, 'kyiv': 17, 'ireland': 27, 'lithuania': 21, 'teutonic_order': 25, 'jerusalem': 24, 'cilicia': 30,
       'hejaz': 29, 'norway': 22}
DLVPAGES = ['banners/symbols1.tga'] + ['DLV_ext/banners/symbols%d.tga' % i for i in range(2, 9)]
def dlvpage(i): return Image.open(DLV + '/' + DLVPAGES[i]).convert('RGBA')
Q = [(0, 0), (64, 0), (0, 64), (64, 64)]
# rim template from DLV venice symbol (page 1, TL)
tmpl = dlvpage(0).crop((0, 0, 64, 64))
rim = Image.new('RGBA', (64, 64), (0, 0, 0, 0)); rp = rim.load(); tp = tmpl.load()
for x in range(64):
    for y in range(64):
        r = math.hypot(x - 31.5, y - 31.5)
        if 25.2 <= r <= 32.5: rp[x, y] = tp[x, y]
def disc(im):
    """im: square RGBA art -> 64x64 symbol with DLV gold rim."""
    a = im.resize((56, 56), Image.LANCZOS); c = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    m = Image.new('L', (256, 256), 0); ImageDraw.Draw(m).ellipse((24, 24, 232, 232), fill=255); m = m.resize((64, 64), Image.LANCZOS)
    inner = Image.new('RGBA', (64, 64), (0, 0, 0, 0)); inner.paste(a, (4, 4)); inner.putalpha(ImageChops.multiply(inner.getchannel('A'), m))
    c.alpha_composite(inner); c.alpha_composite(rim); return c
def art_for(f):
    if f in HR.B:
        return HR.arms(HR.B[f], 224, 224, 'shield')
    sm = Image.open('%s/%s_small.png' % (LOGO, f)).convert('RGBA')
    # field colour behind the shield = most common opaque colour of the small logo
    from collections import Counter
    px = [p[:3] for p in sm.getdata() if p[3] > 200]
    bg = Counter((r // 32 * 32 + 16, g // 32 * 32 + 16, b // 32 * 32 + 16) for r, g, b in px).most_common(1)[0][0] if px else (120, 100, 70)
    c = Image.new('RGBA', (224, 224), tuple(int(v * 0.7) for v in bg) + (255,))
    s = sm.resize((150, 150), Image.LANCZOS); c.alpha_composite(s, (37, 37)); return c
# faction order
sm = open(L + '/descr_sm_factions.txt', encoding='latin-1', newline='').read()
lines = sm.split('\n'); order = []; cur = None
for l in lines:
    m = re.match(r'faction\s+([^\s,]+)', l)
    if m: cur = m.group(1); order.append(cur)
idx = dict(OWN); nxt = 33
for f in order:
    if f not in idx: idx[f] = nxt; nxt += 1
redo = {f for f in OWN if f in HR.B}  # DLV owner whose arms were redrawn -> new symbol in its own slot
redo.add('mexica') if 'mexica' in order and 'mexica' not in OWN else None
if 'mexica' in idx and idx['mexica'] >= 33: pass
npages = (max(idx.values()) // 4) + 1
pages = []
for p in range(npages):
    if p < 8: pg = dlvpage(p)
    else: pg = Image.new('RGBA', (128, 128), (0, 0, 0, 0))
    pages.append(pg)
by = {v: f for f, v in idx.items()}
for p in range(8, npages):
    for q in range(4):
        i = p * 4 + q
        if i == 32: pages[p].paste(dlvpage(7).crop((64, 64, 128, 128)), Q[q]); continue  # slave: DLV crossed swords
        f = by.get(i)
        if f: pages[p].paste(disc(art_for(f)), Q[q])
# write pages: DLV pages 1-8 are referenced in place; new pages under banners/dlva
paths = list(DLVPAGES)
for p in range(8, npages):
    rel = 'banners/dlva/symbols_%02d.tga' % (p + 1); pages[p].save(OUT + '/' + rel); paths.append(rel)
std = open(DLV + '/descr_standards.txt', encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in std else '\n'
head = std[:std.index('factions')]
body = 'factions' + nl + ''.join('symbols\t\t\t\t%s%s' % (p, nl) for p in paths)
body += 'rebels_factions' + nl + 'symbols\t\t\t\tbanners/symbols8.tga' + nl + 'symbols\t\t\t\tDLV_ext/banners/symbols9.tga' + nl
open(OUT + '/descr_standards.txt', 'w', encoding='latin-1', newline='').write(head + body)
# DLV pages must exist live
for p in DLVPAGES + ['DLV_ext/banners/symbols9.tga']:
    if not os.path.isfile(L + '/' + p):
        os.makedirs(os.path.dirname(OUT + '/' + p), exist_ok=True); shutil.copy2(DLV + '/' + p, OUT + '/' + p); print('copied missing', p)
cur = None; n = 0
for k, l in enumerate(lines):
    m = re.match(r'faction\s+([^\s,]+)', l)
    if m: cur = m.group(1)
    m = re.match(r'(\s*standard_index\s+)(\d+)(.*)$', l, re.S)
    if m and cur in idx: lines[k] = m.group(1) + str(idx[cur]) + m.group(3); n += 1
open(OUT + '/descr_sm_factions.txt', 'w', encoding='latin-1', newline='').write('\n'.join(lines))
shutil.copy2(DLV + '/descr_ui_colour_db.txt', OUT + '/descr_ui_colour_db.txt')
# preview
W = Image.new('RGBA', (16 * 66, ((len(order) + 15) // 16) * 80), (70, 70, 70, 255)); d = ImageDraw.Draw(W)
for i, f in enumerate(order):
    v = idx[f]; pg = pages[v // 4] if v // 4 < len(pages) else None
    if pg is None: continue
    x, y = (i % 16) * 66, (i // 16) * 80; W.alpha_composite(pg.crop(Q[v % 4] + (Q[v % 4][0] + 64, Q[v % 4][1] + 64)), (x + 1, y + 1)); d.text((x + 1, y + 66), f[:10], fill='white')
W.save(OUT + '/../standards-preview.png')
print(len(order), 'factions,', n, 'standard_index lines,', npages, 'symbol pages (', npages - 8, 'new )')
