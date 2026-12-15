"""Place the 15 original emblems (emblems15/<id>_big.png, _small.png) on the live DLVA logo pages as
FACTION_LOGO_ORIG_<ID> / SMALL_FACTION_LOGO_ORIG_<ID>, and repoint those 15 factions in descr_sm_factions.
usage: place_emblems15.py LIVE_DATA EMBLEM_DIR STAGE_DATA
Writes ui/strategy.sd.xml, ui/shared.sd.xml, both dlva pages to ui/ and every ui/<culture>/interface copy that
exists live (the logo-layout fix keeps identical copies there), and descr_sm_factions.txt."""
import sys, os, re, shutil
from PIL import Image
L, E, OUT = sys.argv[1:4]
UI = L + '/ui'
SP, HP = 'stratpage_dlva_01.tga', 'sharedpage_dlva_01.tga'
IDS = 'hejaz norway spain russia moscow timurids aragon kalmar_union bulgaria cumans khwarezm bohemia ilkhanate wales barons_alliance'.split()
BIG, SMALL = (68, 76), (32, 32)

def sprites(t, pg):
    m = re.search(r'<page file="%s"[^>]*>(.*?)</page>' % re.escape(pg), t, re.S)
    return [tuple(map(int, s)) for s in re.findall(r'x="(\d+)" y="(\d+)" w="(\d+)" h="(\d+)"', m.group(1))]

def fit(im, size):
    if im.size == size: return im
    bb = im.getbbox(); im = im.crop(bb) if bb else im
    im = im.copy(); im.thumbnail(size, Image.LANCZOS)
    c = Image.new('RGBA', size, (0, 0, 0, 0)); c.alpha_composite(im, ((size[0] - im.width) // 2, (size[1] - im.height) // 2)); return c

def run(sdname, pg, size, prefix, suffix):
    t = open(UI + '/' + sdname, encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in t else '\n'
    page = Image.open(UI + '/' + pg).convert('RGBA')
    sp = sprites(t, pg)
    my = max(s[1] for s in sp); x = max(s[0] + s[2] for s in sp if s[1] == my) + 2; y = my
    rowh = max(s[3] for s in sp if s[1] == my) + 4
    adds = []
    for i in IDS:
        name = prefix + i.upper()
        assert ('name="%s"' % name) not in t, name + ' already on page'
        im = fit(Image.open('%s/%s_%s.png' % (E, i, suffix)).convert('RGBA'), size)
        if x + im.width > page.width - 2: x = 4; y += rowh
        assert y + im.height <= page.height, (pg, 'page full')
        page.paste(Image.new('RGBA', im.size, (0, 0, 0, 0)), (x, y)); page.alpha_composite(im, (x, y))
        adds.append('    <sprite name="%s" x="%d" y="%d" w="%d" h="%d" alpha="1"/>' % (name, x, y, im.width, im.height))
        x += im.width + 2
    m = re.search(r'(<page file="%s"[^>]*>)(.*?)(\s*</page>)' % re.escape(pg), t, re.S)
    t = t[:m.end(2)] + nl + nl.join(adds) + t[m.end(2):]
    os.makedirs(OUT + '/ui', exist_ok=True)
    open(OUT + '/ui/' + sdname, 'w', encoding='utf-8', newline='').write(t)
    src = Image.open(UI + '/' + pg)
    page.save(OUT + '/ui/' + pg)
    n = 1
    for c in sorted(os.listdir(UI)):
        d = '%s/%s/interface/%s' % (UI, c, pg)
        if os.path.isfile(d):
            os.makedirs('%s/ui/%s/interface' % (OUT, c), exist_ok=True); shutil.copy2(OUT + '/ui/' + pg, '%s/ui/%s/interface/%s' % (OUT, c, pg)); n += 1
    print(sdname, len(adds), 'sprites, last row y', y, 'page', page.size, src.mode, '->', n, 'copies')

run('strategy.sd.xml', SP, BIG, 'FACTION_LOGO_ORIG_', 'big')
run('shared.sd.xml', HP, SMALL, 'SMALL_FACTION_LOGO_ORIG_', 'small')

# repoint factions
t = open(L + '/descr_sm_factions.txt', encoding='latin-1', newline='').read()
ls = t.split('\n'); cur = None; hits = {}
for k, l in enumerate(ls):
    m = re.match(r'faction\s+([^\s,]+)', l)
    if m: cur = m.group(1)
    if cur in IDS:
        m = re.match(r'(\s*)(logo_index|small_logo_index)(\s+)(\S+)(.*)$', l, re.S)
        if m:
            new = ('FACTION_LOGO_ORIG_' if m.group(2) == 'logo_index' else 'SMALL_FACTION_LOGO_ORIG_') + cur.upper()
            ls[k] = m.group(1) + m.group(2) + m.group(3) + new + m.group(5); hits.setdefault(cur, []).append(m.group(4) + '->' + new)
missing = [i for i in IDS if len(hits.get(i, [])) != 2]
assert not missing, missing
open(OUT + '/descr_sm_factions.txt', 'w', encoding='latin-1', newline='').write('\n'.join(ls))
for k in IDS: print(k, hits[k])
