#!/usr/bin/env python3
"""Patch descr_strat family blocks from a JSON spec, then order them the engine's way and write the
name-restore table for the M2EX script (dlva_family_names.nut).

spec = {"drop_children": {faction: [names]},      # removed from relative lines; their records removed
        "drop_marriages": {faction: [wife]},       # the wife's relative line and her record removed
        "dynasty": {faction: {dead father: new name}}}  # dead ancestors take the dynasty surname
usage: family_patch.py <strat in> <strat out> --spec spec.json --nicknames out.json
"""
import argparse, json, re, sys
import family_order as fo

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--spec', required=True); ap.add_argument('--nicknames', required=True)
    a = ap.parse_args(argv)
    spec = json.load(open(a.spec))
    raw = open(a.src, 'rb').read().decode('latin-1'); nl = '\r\n' if '\r\n' in raw else '\n'; L = raw.split(nl)
    starts = [i for i, l in enumerate(L) if re.match(r'^faction\s+\w+\s*,', l)] + [fo.sections_end(L)]
    span = {re.match(r'^faction\s+(\w+)', L[s]).group(1): (s, e) for s, e in zip(starts, starts[1:])}
    drop = set(); log = []
    def rel_parts(l): return [x.strip() for x in l[len('relative\t'):].split(',')][:-1]
    for fac, kids in spec.get('drop_children', {}).items():
        s, e = span[fac]
        for i in range(s, e):
            if L[i].startswith('relative\t'):
                p = rel_parts(L[i]); q = p[:2] + [c for c in p[2:] if c not in kids]
                if q != p: L[i] = 'relative\t' + ', '.join(q) + ', end'
            m = re.match(r'^character_record\t([^,]+),', L[i])
            if m and m.group(1) in kids: drop.add(i); log.append(f'{fac}: child {m.group(1)} removed')
    for fac, wives in spec.get('drop_marriages', {}).items():
        s, e = span[fac]
        for i in range(s, e):
            if L[i].startswith('relative\t') and rel_parts(L[i])[1] in wives:
                if len(rel_parts(L[i])) > 2: sys.exit(f'{fac}: {rel_parts(L[i])[1]} has children; not removing')
                drop.add(i); log.append(f'{fac}: marriage line {L[i]!r} removed')
            m = re.match(r'^character_record\t([^,]+),', L[i])
            if m and m.group(1) in wives: drop.add(i); log.append(f'{fac}: wife record {m.group(1)} removed')
    historical = {}   # (faction, name in file) -> historical name
    for fac, ren in spec.get('dynasty', {}).items():
        s, e = span[fac]
        for old, new in ren.items():
            hits = 0
            for i in range(s, e):
                m = re.match(r'^character_record\t([^,]+),(.*)$', L[i])
                if m and m.group(1) == old:
                    if ', dead ' not in L[i]: sys.exit(f'{fac}: {old} is not dead')
                    L[i] = f'character_record\t{new},{m.group(2)}'; hits += 1
                if L[i].startswith('relative\t'):
                    p = rel_parts(L[i]); q = [new if x == old else x for x in p]
                    if q != p: L[i] = 'relative\t' + ', '.join(q) + ', end'
            if hits == 0:  # already renamed by an earlier stage: just register the historical name
                hits = sum(1 for i in range(s, e) if re.match(rf'^character_record\t{re.escape(new)},.*, dead ', L[i]))
            if hits != 1: sys.exit(f'{fac}: dead record {old} not found')
            historical[(fac, new)] = old; log.append(f'{fac}: {old} -> {new} (nickname restores {old})')
    L = [l for i, l in enumerate(L) if i not in drop]
    # engine order, with final names
    starts = [i for i, l in enumerate(L) if re.match(r'^faction\s+\w+\s*,', l)] + [fo.sections_end(L)]
    problems, warns, table = [], [], []
    for s, e in zip(starts, starts[1:]):
        fac = re.match(r'^faction\s+(\w+)', L[s]).group(1)
        chars, recs, rels = fo.parse_block(L, s, e)
        if not rels: continue
        for n, (i, ag, d) in list(recs.items()):
            if ag > fo.MAX_AGE:
                L[i] = re.sub(r', age \d+,', f', age {fo.MAX_AGE},', L[i], count=1); recs[n] = (i, fo.MAX_AGE, d)
                log.append(f'{fac}: {n} age {ag} capped at {fo.MAX_AGE}')
        age = {n: v[1] for n, v in chars.items()}; age.update({n: v[1] for n, v in recs.items()})
        idl = fo.resolve_identities(chars, recs, [r for _, r in rels])
        new = [r[:2] + sorted(r[2:], key=lambda c: -age.get(c, 0)) for r in idl]
        ordered, probs, rr = fo.best_order(fac, chars, recs, new, 14)
        final = fo.best_order.final
        for (i, _), r in zip(rels, ordered): L[i] = 'relative\t' + ', '.join(r) + ', end'
        problems += [p for p in probs if not p.startswith('WARN')]; warns += [p for p in probs if p.startswith('WARN')]
        for ident, now in sorted(final.items()):
            want = historical.get((fac, ident), ident)
            if now != want:
                table.append({'faction': fac, 'label': now, 'age': age[ident], 'name': want,
                              'last': fo.surname(want) or '', 'first': fo.first(want)})
    open(a.dst, 'wb').write(nl.join(L).encode('latin-1'))
    json.dump(table, open(a.nicknames, 'w'), indent=1)
    for l in log: print(l)
    print(f'problems: {len(problems)}'); [print('  ', p) for p in problems + warns]
    print(f'names to restore by script: {len(table)}')
    return 1 if problems else 0

if __name__ == '__main__':
    sys.exit(main())
