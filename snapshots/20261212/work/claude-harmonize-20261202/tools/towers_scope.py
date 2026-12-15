"""Module-free helpers imported by towers_balance.py: realm scope and tower restore.
realm_mask(k, inv, own, lv, scope): 'realm' = faction land; 'all' = also rebel regions whose settlement is a town or larger.
restore(st, nl, old_text, realm, k, inv): re-add earlier towers inside realm that are 5+ tiles from current towers."""
import re, collections
import numpy as np

def realm_mask(k, inv, own, lv, scope):
    m = np.zeros(k.shape, bool)
    for c, r in inv.items():
        if r not in own: continue
        if own[r] != 'slave' or (scope == 'all' and lv.get(r, 'village') != 'village'): m |= (k == c)
    return m

def add_lines(st, nl, region, pts):
    lines = ''.join('watchtower \t%d %d%s' % (x, y, nl) for x, y in pts)
    m = re.search(r'(?m)^region\s+%s\r?\n(?:(?!^region\s|^script\b).*\r?\n)*' % re.escape(region), st)
    if m: return st[:m.start()] + m.group(0).rstrip('\r\n') + nl + lines + nl + st[m.end():].lstrip('\r\n')
    sm = list(re.finditer(r'(?m)^script\b', st))[-1]
    return st[:sm.start()] + 'region %s%sfarming_level 0%sfamine_threat 0%s%s%s' % (region, nl, nl, nl, lines, nl) + st[sm.start():]

def restore(st, nl, old_text, realm, k, inv):
    old_t = {(int(a), int(b)) for a, b in re.findall(r'(?m)^watchtower\s+(\d+)[ ,]+(\d+)', old_text)}
    cur_t = {(int(a), int(b)) for a, b in re.findall(r'(?m)^watchtower\s+(\d+)[ ,]+(\d+)', st)}
    back = collections.defaultdict(list)
    for x, y in sorted(old_t - cur_t):
        if not realm[y, x] or any((x - a) ** 2 + (y - b) ** 2 < 25 for a, b in cur_t): continue
        cur_t.add((x, y)); back[inv[int(k[y, x])]].append((x, y))
    for r, pts in back.items(): st = add_lines(st, nl, r, pts)
    return st, sum(len(v) for v in back.values())
