"""Give each restored settlement with no army a small garrison: a captain of the current owner with up to 3
non-bodyguard units copied from the garrison of the region it was restored from (or another settlement of that owner).
usage: garrison_restored.py STAGE_STRAT MAP_REGIONS.tga RESTORE.json [RESTORE2.json ...]   (rewrites STAGE_STRAT)"""
import sys, re, json
import numpy as np
S, MR = sys.argv[1:3]; reps = sys.argv[3:]
st = open(S, encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in st else '\n'
b = open(MR, 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=3400 * 1540 * 3).reshape(1540, 3400, 3)
CH = re.compile(r'(?ms)^character\b([^\r\n]*?)x\s+(\d+),\s*y\s+(\d+)[^\r\n]*\r?\n(.*?)(?=^\s*\r?$|^character\b|^character_record\b|^relative\b|^faction\b)')
def faction_spans():
    fs = [(m.start(), m.group(1)) for m in re.finditer(r'(?m)^faction\s+(\w+)', st)]
    return [(s, fs[i + 1][0] if i + 1 < len(fs) else len(st), f) for i, (s, f) in enumerate(fs)]
def owner_of(region):
    for s, e, f in faction_spans():
        if re.search(r'(?ms)^settlement\b[^{]*\{(?:(?!^\}).)*?^\s*region\s+%s\s*$' % re.escape(region), st[s:e]): return f
def armies():
    out = {}
    for m in CH.finditer(st):
        if re.search(r'\b(general|named character)\b', m.group(1)) and re.search(r'(?m)^army\b', m.group(4)):
            out[(int(m.group(2)), int(m.group(3)))] = m
    return out
done = []
for rp in reps:
    for x in json.load(open(rp))['restored']:
        mx, my = x['marker']
        if (mx, my) in armies(): continue
        f = owner_of(x['region'])
        if not f: continue
        s, e, _ = [v for v in faction_spans() if v[2] == f][0]
        # units: keeper's garrison, else any army of this faction
        kx = None
        km = re.search(r'(?ms)^settlement\b[^{]*\{(?:(?!^\}).)*?^\s*region\s+%s\s*$' % re.escape(x.get('keeper', x['region'])), st)
        arm = armies(); cand = [m for p, m in arm.items() if s <= m.start() < e]
        units = []
        for m in sorted(cand, key=lambda m: 0 if 'general' in m.group(1) else 1):
            us = [u for u in re.findall(r'(?m)^unit\b[^\r\n]*', m.group(4)) if 'odyguard' not in u]
            if us: units = us[:3]; name = m.group(1).split(',')[0].strip(); break
        if not units:      # fallback: the first unit of any army of this faction (may be a bodyguard), one unit
            for m in cand:
                us = re.findall(r'(?m)^unit\b[^\r\n]*', m.group(4))
                if us: units = us[:1]; name = m.group(1).split(',')[0].strip(); break
        if not units: continue
        # name = the donor's own name; rebels keep their 'sub_faction X' prefix (2026-12-04: the prefix was taken as the
        # name, which wrote nameless 'character sub_faction norway, general' lines that crash character_db)
        dn = [p.strip() for p in m.group(1).split(',')]
        pre = dn[0] + ', ' if dn[0].startswith('sub_faction') else ''
        name = dn[1] if pre else dn[0]
        assert name and name not in ('general', 'named character', 'male'), m.group(1)
        blk = 'character\t%s%s, general, male, age 30, x %d, y %d%sarmy%s%s%s%s' % (pre, name, mx, my, nl, nl, nl.join(units), nl, nl)
        # insert before the faction's first character_record / relative line, else at the end of its last character block
        sub = st[s:e]
        r = re.search(r'(?m)^(character_record|relative)\b', sub)
        pos = s + (r.start() if r else len(sub.rstrip('\r\n')) + len(nl))
        if not st[:pos].endswith(nl + nl): blk = nl + blk
        st = st[:pos] + blk + st[pos:]
        done.append([x['region'], f, name, len(units)])
open(S, 'w', encoding='latin-1', newline='').write(st)
print('garrisoned', len(done)); [print(' ', d) for d in done]
