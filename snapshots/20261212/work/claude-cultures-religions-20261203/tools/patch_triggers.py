"""Copy religion-gated triggers so the new faiths keep the traits and ancillaries of their parent faith.
islam -> shia, ibadi ; orthodox -> oriental. Only positive conditions (not "and not ...Religion X").
usage: python patch_triggers.py SRC_DATA OUT_DATA     (writes OUT_DATA/export_descr_ancillaries.txt and _character_traits.txt)
Copies get the trigger name suffixed _<faith>. Idempotent: skips if copies already exist.
"""
import sys, os, re
COPIES = {'islam': ['shia', 'ibadi'], 'orthodox': ['oriental']}
SRC, OUT = sys.argv[1], sys.argv[2]
for fn in ('export_descr_ancillaries.txt', 'export_descr_character_traits.txt'):
    t = open(os.path.join(SRC, fn), encoding='utf-8', errors='surrogateescape', newline='').read()
    nl = '\r\n' if '\r\n' in t else '\n'
    parts = re.split(r'(?m)^(?=Trigger\s)', t)
    out, n = [], 0
    names = set(re.findall(r'(?m)^Trigger\s+(\S+)', t))
    for p in parts:
        out.append(p)
        if not p.startswith('Trigger'): continue
        m = re.match(r'Trigger\s+(\S+)', p); name = m.group(1)
        if re.search(r'_(shia|ibadi|oriental)$', name): continue
        # trailing comment/separator lines stay with the original only
        body = re.split(r'(?m)^;', p, maxsplit=1)[0].rstrip() + nl + nl
        for src, dsts in COPIES.items():
            pat = re.compile(r'(?m)^(\s*(?:Condition|and)\s+)((?:Character|Target)Religion)\s+%s\b' % src)
            if not pat.search(body): continue
            for d in dsts:
                nn = '%s_%s' % (name, d)
                if nn in names: continue
                cp = pat.sub(lambda mm: '%s%s %s' % (mm.group(1), mm.group(2), d), body)
                cp = cp.replace('Trigger ' + name, 'Trigger ' + nn, 1)
                out.append(cp); names.add(nn); n += 1
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, fn), 'w', encoding='utf-8', errors='surrogateescape', newline='').write(''.join(out))
    print(fn, n, 'trigger copies')
