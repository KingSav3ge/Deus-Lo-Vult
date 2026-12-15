"""Install BB-style logos for every faction: FACTION_LOGO_BB_<ID> / SMALL_FACTION_LOGO_BB_<ID>.
Fills free rows on the dlva_01 pages, then new dlva_02 pages; writes sd.xml, pages (root + every
ui/<culture>/interface that has the dlva_01 page), and descr_sm_factions with every faction repointed.
usage: place_bb_logos.py LIVE_DATA LOGO_DIR(bb_restyle out) STAGE_DATA"""
import sys, os, re, json, shutil
from PIL import Image
L, D, OUT = sys.argv[1:4]
UI = L + '/ui'
plan = json.load(open(D + '/plan.json')); IDS = sorted(plan)

def pages_in(t):
    return [(m.group(1), int(m.group(2)), int(m.group(3))) for m in re.finditer(r'<page file="([^"]+)" w="(\d+)" h="(\d+)"', t)]

def run(sdname, p1, p2, size2, prefix, suffix):
    t = open(UI + '/' + sdname, encoding='utf-8', newline='').read(); nl = '\r\n' if '\r\n' in t else '\n'
    assert p2 not in t, p2 + ' already exists'
    m = re.search(r'<page file="%s"[^>]*>(.*?)</page>' % re.escape(p1), t, re.S)
    sp = [tuple(map(int, s)) for s in re.findall(r'x="(\d+)" y="(\d+)" w="(\d+)" h="(\d+)"', m.group(1))]
    pg1 = Image.open(UI + '/' + p1).convert('RGBA'); pg2 = Image.new('RGBA', size2, (0, 0, 0, 0))
    y0 = max(s[1] + s[3] for s in sp) + 4
    cur = [pg1, 4, y0]; adds = {p1: [], p2: []}
    for i in IDS:
        im = Image.open('%s/%s_%s.png' % (D, i, suffix)).convert('RGBA')
        pg, x, y = cur
        if x + im.width > pg.width - 2: x, y = 4, y + im.height + 2
        if y + im.height > pg.height - 2:
            assert pg is pg1, 'second page full'
            pg, x, y = pg2, 4, 4
        pg.paste(Image.new('RGBA', im.size, (0, 0, 0, 0)), (x, y)); pg.alpha_composite(im, (x, y))
        adds[p1 if pg is pg1 else p2].append('    <sprite name="%s%s" x="%d" y="%d" w="%d" h="%d" alpha="1"/>' % (prefix, i.upper(), x, y, im.width, im.height))
        cur = [pg, x + im.width + 2, y]
    t = t[:m.end(1)] + (nl + nl.join(adds[p1]) if adds[p1] else '') + t[m.end(1):]
    blk = '  <page file="%s" w="%d" h="%d">%s%s%s  </page>%s' % (p2, size2[0], size2[1], nl, nl.join(adds[p2]), nl, nl)
    k = t.rindex('</sprite_definitions>'); t = t[:k] + blk + t[k:]
    os.makedirs(OUT + '/ui', exist_ok=True)
    open(OUT + '/ui/' + sdname, 'w', encoding='utf-8', newline='').write(t)
    pg1.save(OUT + '/ui/' + p1); pg2.save(OUT + '/ui/' + p2); n = 1
    for c in sorted(os.listdir(UI)):
        if os.path.isfile('%s/%s/interface/%s' % (UI, c, p1)):
            os.makedirs('%s/ui/%s/interface' % (OUT, c), exist_ok=True)
            for p in (p1, p2): shutil.copy2(OUT + '/ui/' + p, '%s/ui/%s/interface/%s' % (OUT, c, p))
            n += 1
    print(sdname, len(adds[p1]), 'on', p1, len(adds[p2]), 'on', p2, '->', n, 'copies')

run('strategy.sd.xml', 'stratpage_dlva_01.tga', 'stratpage_dlva_02.tga', (1024, 1024), 'FACTION_LOGO_BB_', 'big')
run('shared.sd.xml', 'sharedpage_dlva_01.tga', 'sharedpage_dlva_02.tga', (512, 512), 'SMALL_FACTION_LOGO_BB_', 'small')

t = open(L + '/descr_sm_factions.txt', encoding='latin-1', newline='').read()
ls = t.split('\n'); cur = None; hits = {}
for k, l in enumerate(ls):
    m = re.match(r'faction\s+([^\s,]+)', l)
    if m: cur = m.group(1)
    m = re.match(r'(\s*)(logo_index|small_logo_index)(\s+)(\S+)(.*)$', l, re.S)
    if m and cur in plan:
        new = ('FACTION_LOGO_BB_' if m.group(2) == 'logo_index' else 'SMALL_FACTION_LOGO_BB_') + cur.upper()
        ls[k] = m.group(1) + m.group(2) + m.group(3) + new + m.group(5); hits[cur] = hits.get(cur, 0) + 1
bad = [i for i in IDS if hits.get(i) != 2]; assert not bad, bad
open(OUT + '/descr_sm_factions.txt', 'w', encoding='latin-1', newline='').write('\n'.join(ls))
print('repointed', len(hits), 'factions')
