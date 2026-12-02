#!/usr/bin/env python3
"""Give placeholder generals distinct names when they share a name with another character of their faction.

usage: dedupe_generals.py <descr_strat in> <descr_strat out> --descr-names F --names-txt F [--names-txt F] \
           --faction FACTION NAME,NAME,... [--faction ...]
Only lines '<tab>character\t<name>, general, ...' are renamed (position, age and army kept). Named characters,
records and relative lines are untouched. Each replacement name must already be in that faction's descr_names
character pool and be a key in every names.txt given, so no other file changes. Exits non-zero otherwise.
"""
import argparse, re, sys

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--descr-names', required=True)
    ap.add_argument('--names-txt', action='append', default=[])
    ap.add_argument('--faction', nargs=2, action='append', required=True, metavar=('FACTION', 'NAMES'))
    a = ap.parse_args(argv)
    pool, cur, sect = {}, None, None
    for l in open(a.descr_names, encoding='latin-1').read().splitlines():
        m = re.match(r'^faction:\s*(\S+)', l)
        if m: cur = m.group(1); pool[cur] = set(); continue
        s = l.strip()
        if s in ('characters', 'surnames', 'women'): sect = s; continue
        if cur and sect == 'characters' and s and l.startswith('\t\t'): pool[cur].add(s)
    keys = [set(re.findall(r'\{([^}]+)\}', open(p, 'rb').read().decode('utf-16'))) for p in a.names_txt]
    plan = {f: n.split(',') for f, n in a.faction}
    for f, names in plan.items():
        for n in names:
            if n not in pool.get(f, ()): sys.exit(f'{n!r} is not in the {f} descr_names pool')
            for k, p in zip(keys, a.names_txt):
                if n not in k: sys.exit(f'{n!r} is not a key in {p}')
    raw = open(a.src, 'rb').read().decode('latin-1'); nl = '\r\n' if '\r\n' in raw else '\n'; L = raw.split(nl)
    fac, blocks = None, {}
    for i, l in enumerate(L):
        m = re.match(r'^faction\s+(\w+)\s*,', l)
        if m: fac = m.group(1); continue
        m = re.match(r'^character\t([^,]+), (general|named character),', l)
        if m and fac in plan: blocks.setdefault(fac, []).append((i, m.group(1), m.group(2)))
    done = []
    for f, chars in blocks.items():
        named = {n for _, n, k in chars if k == 'named character'}
        used = {n for _, n, _ in chars}
        free = [n for n in plan[f] if n not in used]
        seen = set()
        for i, n, k in chars:
            if k != 'general': continue
            if n in named or n in seen:
                if not free: sys.exit(f'{f}: not enough replacement names')
                new = free.pop(0); L[i] = L[i].replace(f'character\t{n}, general,', f'character\t{new}, general,', 1)
                done.append((f, n, new)); used.add(new)
            else: seen.add(n)
    for f in plan:
        if f not in blocks: sys.exit(f'faction {f} not found in strat')
    open(a.dst, 'wb').write(nl.join(L).encode('latin-1'))
    for d in done: print('%s: %s -> %s' % d)
    print(len(done), 'generals renamed')

if __name__ == '__main__':
    main()
