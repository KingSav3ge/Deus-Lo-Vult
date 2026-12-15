#!/usr/bin/env python3
"""Make descr_strat family trees load the way the M2TW/M2EX engine reads them.

Found from system.log of the 2 Dec 2026 playtest:
  1. When a child is attached in a relative line, the engine renames the child's record to
     "<first name> <father's surname>" (Pierre of_Courtenay became "Pierre the Fat"). A later
     relative line that names that person as a father or spouse by the old name then fails
     ("couldn't find X's character_record" / "Couldn't find spouse X"), and that whole branch is dropped.
     Fix: order relative lines bottom-up, so a person's own line is read before the line that
     attaches them as a child.
  2. Children must be listed oldest first, with strictly decreasing ages.
  3. The engine compares a dead record's age with living ages directly ("Louis the Fat:56 < Pierre:54"),
     so a record's age is years since birth, not age at death. --dead-age-at-death converts
     old records (age += dead).
The tool also simulates the engine's pass and reports any remaining lookup, order or parent-age problem.
usage: family_order.py <in strat> <out strat> [--dead-age-at-death] [--min-parent-gap 14]
"""
import argparse, re, sys

def sections_end(L):
    """Index where faction sections stop: the ;;;; banner of the per-region section (watchtowers), else 'script'."""
    for i, l in enumerate(L):
        if "start of regions section" in l:
            while i > 0 and L[i - 1].startswith(";"):
                i -= 1
            return i
    for i, l in enumerate(L):
        if l.strip() == "script":
            return i
    return len(L)


def surname(n):
    return n.split(' ', 1)[1] if ' ' in n else None

def first(n):
    return n.split(' ', 1)[0]

MAX_AGE = 90        # "age(99) is greater than the maximum permitted age(90)"
MAX_CHILDREN = 4    # a fifth child in a relative line is dropped ("has no father")
MIN_WIFE_AGE = 16   # a minor as wife is refused (Giovanna 14, Anna 9 in the 2 Dec log)

def renamed_name(child, father_surname):
    """what the engine calls a child after attaching it: first name + father's surname
    (a father without a surname blanks it: "couldn't find Stefan Nemanja's character_record")"""
    return first(child) + (' ' + father_surname if father_surname else '')

def static_checks(fac, age, lines):
    probs = []
    for n, a in age.items():
        if a > MAX_AGE: probs.append(f"{fac}: {n} age {a} is over the engine maximum {MAX_AGE}")
    for r in lines:
        if len(r) - 2 > MAX_CHILDREN: probs.append(f"{fac}: {r[0]} has {len(r) - 2} children in one line (max {MAX_CHILDREN})")
        if r[1] in age and age[r[1]] < MIN_WIFE_AGE: probs.append(f"{fac}: wife {r[1]} is {age[r[1]]}, under {MIN_WIFE_AGE}")
    return probs

def parse_block(L, s, e):
    chars, recs, rels = {}, {}, []
    for i in range(s, e):
        l = L[i]
        m = re.match(r'^character\t([^,]+), named character, (?:male|female), (?:(?:leader|heir), )?age (\d+)', l)
        if m: chars[m.group(1)] = (i, int(m.group(2)))
        m = re.match(r'^character_record\t([^,]+), (male|female), age (\d+), (alive|dead (\d+))', l)
        if m: recs[m.group(1)] = (i, int(m.group(3)), int(m.group(5) or 0))
        if l.startswith('relative\t'):
            rels.append((i, [x.strip() for x in l[len('relative\t'):].split(',')][:-1]))
    return chars, recs, rels

def topo(rels):
    """bottom-up: a line whose father/spouse is a child in another line goes first"""
    child_of = {}
    for k, (_, r) in enumerate(rels):
        for c in r[2:]: child_of[c] = k
    deps = {k: set() for k in range(len(rels))}   # k must come before deps
    for k, (_, r) in enumerate(rels):
        for p in r[:2]:
            if p in child_of and child_of[p] != k: deps[k].add(child_of[p])
    out, seen, tmp = [], set(), set()
    def visit(k):
        if k in seen: return
        if k in tmp: raise SystemExit('cycle in relative lines')
        tmp.add(k)
        # everything that must come AFTER k is visited later; emit k before its dependents
        seen.add(k); tmp.discard(k); out.append(k)
    # Kahn: emit lines with no unmet prerequisites (prereq of j = lines whose people are j's children)
    pre = {k: set() for k in deps}
    for k, ds in deps.items():
        for d in ds: pre[d].add(k)
    ready = [k for k in sorted(pre) if not pre[k]]
    out = []
    while ready:
        k = ready.pop(0); out.append(k)
        for j in sorted(deps[k]):
            pre[j].discard(k)
            if not pre[j] and j not in out and j not in ready: ready.append(j)
        ready.sort()
    if len(out) != len(rels): raise SystemExit('cycle in relative lines')
    return out

def simulate(fac, chars, recs, rels_in_order, gap):
    probs = []
    age = {n: a for n, (_, a) in chars.items()}
    age.update({n: a for n, (_, a, _) in recs.items()})
    from collections import Counter
    names = Counter(list(age))  # current record names (with multiplicity)
    probs += static_checks(fac, age, rels_in_order)
    linked = {x for r in rels_in_order for x in r}
    for n in recs:
        if n not in linked: probs.append(f"{fac}: record {n} is in no relative line (engine omits it)")
    for r in rels_in_order:
        f, w, kids = r[0], r[1], r[2:]
        for x in [f, w] + kids:
            if names[x] > 1: probs.append(f"{fac}: name {x} is ambiguous at this point (a renamed child shares it)")
        if not names[f]: probs.append(f"{fac}: father {f} not found"); continue
        if not names[w]: probs.append(f"{fac}: spouse {w} not found")
        prev = None
        for c in kids:
            if not names[c]: probs.append(f"{fac}: child {c} not found"); continue
            if prev is not None and not age[c] < age[prev]:
                probs.append(f"{fac}: child order {c} ({age[c]}) after {prev} ({age[prev]})")
            if age[f] - age[c] < gap: probs.append(f"{fac}: parent {f} ({age[f]}) too young for {c} ({age[c]})")
            prev = c
        sn = surname(f)
        for c in kids:
            if names[c] and surname(c) != sn:
                new = renamed_name(c, sn)
                names[c] -= 1; names[new] += 1; age.setdefault(new, age[c])
    return probs


def resolve_identities(chars, recs, rels):
    """Lines as written may name someone by the name the engine gave them after an earlier
    attach. Replay the lines in file order and map every reference back to the original name."""
    made = {n: i for n, (i, _) in chars.items()}; made.update({n: v[0] for n, v in recs.items()})
    cur = {n: n for n in made}
    out = []
    for r in rels:
        ids = []
        for x in r:
            hold = sorted((made[i], i) for i, v in cur.items() if v == x)
            ids.append(hold[0][1] if hold else x)
        out.append(ids)
        sn = surname(cur.get(ids[0], ids[0]))
        for c in ids[2:]:
            if c in cur and surname(cur[c]) != sn: cur[c] = renamed_name(cur[c], sn)
    return out

def run_order(fac, chars, recs, lines, order, gap):
    """simulate engine on lines (lists of ORIGINAL names) in the given order, by identity.
    Returns (emitted lines with current names, problems, number of renamed references)."""
    age = {n: a for n, (_, a) in chars.items()}
    age.update({n: v[1] for n, v in recs.items()})
    made = {n: i for n, (i, _) in chars.items()}; made.update({n: v[0] for n, v in recs.items()})
    cur = {n: n for n in age}            # identity (original name) -> current name
    probs, emitted, renamed_refs, soft = [], [], 0, []
    def count(name): return sum(1 for v in cur.values() if v == name)
    for k in order:
        r = lines[k]
        out = []
        for x in r:
            if x not in cur: probs.append(f"{fac}: {x} has no character or record"); out.append(x); continue
            nm = cur[x]
            if nm != x: renamed_refs += 1
            if count(nm) > 1:
                holders = sorted((made[i], i) for i, v in cur.items() if v == nm)
                msg = f"{fac}: {nm} is shared by {len(holders)} records when the line for {r[0]} is read"
                if holders[0][1] == x: soft.append(msg + "; the intended one was created first")
                else: probs.append(msg)
            out.append(nm)
        f, kids = r[0], r[2:]
        prev = None
        for c in kids:
            if prev is not None and not age.get(c, 0) < age.get(prev, 0):
                probs.append(f"{fac}: child order {c} ({age.get(c)}) after {prev} ({age.get(prev)})")
            if age.get(f, 0) - age.get(c, 0) < gap:
                probs.append(f"{fac}: parent {f} ({age.get(f)}) too young for {c} ({age.get(c)})")
            prev = c
        sn = surname(cur.get(f, f))
        for c in kids:
            if c in cur and surname(cur[c]) != sn:
                cur[c] = renamed_name(cur[c], sn)
        emitted.append(out)
    probs += static_checks(fac, age, lines)
    linked = {x for r in lines for x in r}
    for n in recs:
        if n not in linked: probs.append(f"{fac}: record {n} is in no relative line (engine omits it)")
    run_order.final = dict(cur)
    return emitted, probs, renamed_refs + 0.5 * len(soft), soft

def best_order(fac, chars, recs, lines, gap):
    import itertools
    n = len(lines)
    pref = topo([(None, r) for r in lines]) if n else []
    best = None
    perms = itertools.permutations(range(n)) if n <= 7 else [pref]
    for order in itertools.chain([pref], perms):
        em, pr, rr, soft = run_order(fac, chars, recs, lines, list(order), gap)
        key = (len(pr), rr, 0 if list(order) == pref else 1)
        if best is None or key < best[0]: best = (key, em, pr + ['WARN ' + s for s in soft], dict(run_order.final))
        if key == (0, 0, 0): break
    best_order.final = best[3]
    return best[1], best[2], best[0][1]

def fix_lines(L, dead_age_at_death=False, gap=14, only=None):
    """Fix family lines in place. Returns (before, after, warnings, renamed, changed)."""
    starts = [i for i, l in enumerate(L) if re.match(r'^faction\s+\w+\s*,', l)] + [sections_end(L)]
    allp, before, changed, renamed, warns = [], [], [], [], []
    for s, e in zip(starts, starts[1:]):
        fac = re.match(r'^faction\s+(\w+)', L[s]).group(1)
        if only is not None and fac not in only: continue
        chars, recs, rels = parse_block(L, s, e)
        if not rels: continue
        before += simulate(fac, chars, recs, [r for _, r in rels], gap)
        if dead_age_at_death:
            for n, (i, ag, d) in list(recs.items()):
                if d:
                    na = min(ag + d, MAX_AGE); L[i] = re.sub(r', age \d+,', f', age {na},', L[i], count=1); recs[n] = (i, na, d)
        age = {n: v[1] for n, v in chars.items()}; age.update({n: v[1] for n, v in recs.items()})
        new = [r[:2] + sorted(r[2:], key=lambda c: -age.get(c, 0)) for r in resolve_identities(chars, recs, [r for _, r in rels])]
        ordered, probs, rr = best_order(fac, chars, recs, new, gap)
        if rr: renamed.append((fac, rr))
        for (i, _), r in zip(rels, ordered):
            line = 'relative\t' + ', '.join(r) + ', end'
            if L[i] != line: changed.append(fac); L[i] = line
        allp += [p for p in probs if not p.startswith('WARN')]; warns += [p for p in probs if p.startswith('WARN')]
    return before, allp, warns, renamed, sorted(set(changed))

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--dead-age-at-death', action='store_true')
    ap.add_argument('--min-parent-gap', type=int, default=14)
    a = ap.parse_args(argv)
    raw = open(a.src, 'rb').read().decode('latin-1'); nl = '\r\n' if '\r\n' in raw else '\n'; L = raw.split(nl)
    before, allp, warns, renamed, changed = fix_lines(L, a.dead_age_at_death, a.min_parent_gap)
    print(f'before: {len(before)} problems')
    for p in before: print('  ', p)
    print(f'after: {len(allp)} problems; factions changed: {len(changed)}')
    for p in allp + warns: print('  ', p)
    for f, n in renamed: print(f'   {f}: {n:g} reference(s) use the name the engine gives after attaching (native check needed)')
    open(a.dst, 'wb').write(nl.join(L).encode('latin-1'))
    return 1 if allp else 0

if __name__ == '__main__':
    sys.exit(main())
