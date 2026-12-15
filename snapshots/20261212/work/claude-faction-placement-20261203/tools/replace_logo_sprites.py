"""Overwrite the live FACTION_LOGO_BB_<ID> / SMALL_FACTION_LOGO_BB_<ID> sprite pixels for the ids marked
'herald' in LOGO_DIR/plan.json. No sd.xml or descr_sm_factions change. Writes changed pages to STAGE
(root ui + every culture interface copy).
usage: replace_logo_sprites.py LIVE_DATA LOGO_DIR STAGE_DATA"""
import sys, os, re, json, shutil
from PIL import Image
L, D, OUT = sys.argv[1:4]; UI = L + '/ui'
plan = json.load(open(D + '/plan.json')); ids = sorted(f for f, v in plan.items() if v == 'herald')
changed = set()
for sdname, prefix, suf in (('strategy.sd.xml', 'FACTION_LOGO_BB_', 'big'), ('shared.sd.xml', 'SMALL_FACTION_LOGO_BB_', 'small')):
    t = open(UI + '/' + sdname, encoding='utf-8').read(); pages = {}
    spr = {}
    for pm in re.finditer(r'<page file="([^"]+)"[^>]*>(.*?)</page>', t, re.S):
        for m in re.finditer(r'<sprite name="([^"]+)" x="(\d+)" y="(\d+)" w="(\d+)" h="(\d+)"', pm.group(2)):
            spr[m.group(1)] = (pm.group(1),) + tuple(map(int, m.groups()[1:]))
    for f in ids:
        pg, x, y, w, h = spr[prefix + f.upper()]
        if pg not in pages: pages[pg] = Image.open(UI + '/' + pg).convert('RGBA')
        im = Image.open('%s/%s_%s.png' % (D, f, suf)).convert('RGBA'); assert im.size == (w, h), (f, im.size, w, h)
        pages[pg].paste(Image.new('RGBA', (w, h), (0, 0, 0, 0)), (x, y)); pages[pg].alpha_composite(im, (x, y))
    for pg, im in pages.items():
        os.makedirs(OUT + '/ui', exist_ok=True); im.save(OUT + '/ui/' + pg); changed.add(pg)
for c in sorted(os.listdir(UI)):
    for pg in changed:
        if os.path.isfile('%s/%s/interface/%s' % (UI, c, pg)):
            os.makedirs('%s/ui/%s/interface' % (OUT, c), exist_ok=True); shutil.copy2(OUT + '/ui/' + pg, '%s/ui/%s/interface/%s' % (OUT, c, pg))
print(len(ids), 'factions redrawn on', sorted(changed))
