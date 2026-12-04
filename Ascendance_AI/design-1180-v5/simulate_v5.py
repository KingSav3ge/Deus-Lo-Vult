#!/usr/bin/env python3
"""Monte Carlo check of the v5 variety balancer (mirrors choose() in reigns_template.nut).

Random leaders (attributes 0-10, chivalry -10..10, age 16-70) for every DLVA faction,
a succession roughly every 25 years per faction, 400 turns, several seeds. Reports the
most factions ever holding one temperament, one persona pair and one full personality
(temperament + economic + military) at the same time, and how evenly temperaments spread.
"""
import json, random, sys
from collections import Counter
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v5

RANKS = ['loyal', 'steadfast', 'neutral', 'opportunist', 'treacherous']


def leader(rng, sea):
    chiv = rng.gauss(0, 4)
    a = dict(command=rng.uniform(0, 8) / 10, piety=rng.uniform(0, 8) / 10, authority=rng.uniform(0, 8) / 10,
             management=rng.uniform(0, 8) / 10, chivalry=max(chiv, 0) / 10, dread=max(-chiv, 0) / 10,
             disloyal=rng.uniform(0, 6) / 10, sea=sea)
    age = rng.uniform(16, 70)
    a['young'] = (28 - age) / 12 if age < 28 else 0
    a['old'] = (age - 50) / 15 if age > 50 else 0
    tot = a['command'] + a['authority'] + a['piety'] + a['management'] + a['chivalry'] + a['dread']
    a['weak'] = (0.6 - tot) * 1.5 if tot < 0.6 else 0
    return a


def choose(data, f, a, reign, rng):
    caps, temps = data['caps'], data['temperaments']
    others = [r for k, r in reign.items() if k != f]
    tC = Counter(r[0] for r in others); pC = Counter((r[1], r[2]) for r in others); fC = Counter(others)
    tcap = max(3, (len(reign) + (0 if f in reign else 1)) // caps['per_temperament_div'] + caps['per_temperament_extra'])
    aff = data['affinities'].get(data['factions'][f]['type'], {})
    best, bs = None, -1e9
    for i, tp in enumerate(temps):
        s = sum(w * a.get(k, 0) for k, w in tp['w'].items()) + aff.get(tp['key'], 0) + rng.random() * caps['noise']
        s -= tC[i] * caps['soft'] + (100 if tC[i] >= tcap else 0)
        if s > bs:
            best, bs = i, s
    tp = temps[best]
    bp, bps = None, 1e9
    for e in tp['econ']:
        for m in tp['mil']:
            sc = pC[(e, m)] + (50 if pC[(e, m)] >= caps['per_pair'] else 0) + (100 if fC[(best, e, m)] >= caps['per_full'] else 0) + rng.random() * 0.9
            if sc < bps:
                bp, bps = (e, m), sc
    return (best, bp[0], bp[1])


def run(seed, data, living=70, turns=400):
    rng = random.Random(seed)
    names = sorted(data['factions'])[:living]
    sea = {f: float(rng.random() < 0.5) for f in names}
    reign = {}
    for f in sorted(names, key=lambda x: rng.random()):
        reign[f] = choose(data, f, leader(rng, sea[f]), reign, rng)
    worst = Counter()
    changes = 0
    for _ in range(turns):
        for f in names:
            if rng.random() < 1 / 50:   # two turns a year: a reign of about 25 years
                reign[f] = choose(data, f, leader(rng, sea[f]), reign, rng)
                changes += 1
        tC = Counter(r[0] for r in reign.values()); pC = Counter((r[1], r[2]) for r in reign.values())
        fC = Counter(reign.values())
        worst['temperament'] = max(worst['temperament'], max(tC.values()))
        worst['pair'] = max(worst['pair'], max(pC.values()))
        worst['full'] = max(worst['full'], max(fC.values()))
        worst['distinct_full_min'] = min(worst.get('distinct_full_min', 999), len(fC))
        worst['temperaments_in_use_min'] = min(worst.get('temperaments_in_use_min', 999), len(tC))
    worst['successions'] = changes
    return dict(worst)


def main():
    text = Path(sys.argv[1]).read_bytes().decode('latin-1')
    data, _ = build_v5.build_data(text)
    res = [run(s, data) for s in range(5)]
    out = {k: max(r[k] for r in res) if not k.endswith('_min') else min(r[k] for r in res) for k in res[0]}
    print(json.dumps({'living_factions': 70, 'turns': 400, 'seeds': 5, 'worst_case': out}, indent=1))


if __name__ == '__main__':
    main()
