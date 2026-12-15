#!/usr/bin/env python3
"""Monte Carlo check of v6 (mirrors the picking and composing in reigns6_template.nut).

Many campaigns, each with its own seed: era, ambitions and starting rulers are rolled,
then 400 turns of successions (random leaders with random DLVA traits), mood drift and
era changes. Reports crowding, how many distinct behaviours exist at once, and how
differently the same faction starts across campaigns.
"""
import json, math, random, sys
from collections import Counter, defaultdict
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v6

RANKS = ['loyal', 'steadfast', 'neutral', 'opportunist', 'treacherous']


def norm(v):
    return math.sqrt(sum(x * x for x in v.values())) or 1.0


def dot(a, b):
    return sum(a.get(k, 0) * x for k, x in b.items())


class Sim:
    def __init__(self, data, seed, living=70):
        self.d, self.rng = data, random.Random(seed)
        self.names = sorted(data['factions'])[:living]
        self.trait_names = sorted(data['traits'])
        self.anc_names = sorted(data['ancs'])
        self.era = self.rng.randrange(len(data['eras']))
        self.st = {}

    def in_group(self, t, g):
        return t in self.d['type_groups'].get(g, [])

    def leader(self):
        r = self.rng
        chiv = r.gauss(0, 4); age = r.uniform(16, 70)
        a = dict(command=r.uniform(0, .8), piety=r.uniform(0, .8), authority=r.uniform(0, .8), management=r.uniform(0, .8),
                 chivalry=max(chiv, 0) / 10, dread=max(-chiv, 0) / 10, disloyal=r.uniform(0, .6), sea=float(r.random() < .5),
                 young=(28 - age) / 12 if age < 28 else 0, old=(age - 50) / 15 if age > 50 else 0)
        tot = a['command'] + a['authority'] + a['piety'] + a['management'] + a['chivalry'] + a['dread']
        a['weak'] = (0.6 - tot) * 1.5 if tot < 0.6 else 0
        q = defaultdict(float)
        for t in r.sample(self.trait_names, r.randint(4, 12)):
            levels = self.d['traits'][t]['v']
            for k, x in levels[r.randrange(len(levels))].items():
                q[k] += x
        for an in r.sample(self.anc_names, r.randint(0, 5)):
            for k, x in self.d['ancs'][an]['v'].items():
                q[k] += x
        return a, dict(q)

    def pick(self, f, field, keys, scorer, cap_div, cap_extra):
        held = Counter(s[field] for n, s in self.st.items() if n != f and field in s)
        cap = (len(self.st) + 1) // cap_div + cap_extra
        best, bs = None, -1e9
        for k in keys:
            sc = scorer(k) + self.rng.random() * self.d['caps']['noise'] - held[k] * self.d['caps']['soft'] - (100 if held[k] >= cap else 0)
            if sc > bs:
                best, bs = k, sc
        return best

    def ambition(self, f):
        info, base = self.d['factions'][f], self.d['base'][self.d['factions'][f]['type']]
        def sc(k):
            a = self.d['ambitions'][k]
            s = sum(w for g, w in a['aff'].items() if self.in_group(info['type'], g)) + 0.15 * dot(base, a['vec']) / norm(a['vec'])
            return s + (0.15 if a['target'] == 'rival' and info['rivals'] else 0) + (0.1 if a['target'] == 'partner' and info['partners'] else 0)
        return self.pick(f, 'amb', sorted(self.d['ambitions']), sc, self.d['caps']['ambition_div'], self.d['caps']['ambition_extra'])

    def temperament(self, f, a, q):
        base = self.d['base'][self.d['factions'][f]['type']]
        def sc(k):
            tp = self.d['temperaments'][k]
            return sum(w * a.get(x, 0) for x, w in tp['w'].items()) + 0.25 * dot(q, tp['vec']) / norm(tp['vec']) + 0.08 * dot(base, tp['vec']) / norm(tp['vec'])
        return self.pick(f, 'temp', sorted(self.d['temperaments']), sc, self.d['caps']['temperament_div'], self.d['caps']['temperament_extra'])

    def compose(self, f):
        s, d, c = self.st[f], self.d, self.d['compose']
        v = defaultdict(float)
        def add(src, w):
            for k, x in src.items():
                v[k] += x * w
        add(d['base'][d['factions'][f]['type']], c['base'])
        era = d['eras'][self.era]
        if era['filter'] == '' or (era['filter'].startswith('type:') and self.in_group(d['factions'][f]['type'], era['filter'][5:])) or self.rng.random() < 0.3:
            add(era['vec'], c['era'])
        add(d['ambitions'][s['amb']]['vec'], c['ambition']); add(d['temperaments'][s['temp']]['vec'], c['temperament'])
        add(s['q'], c['quirks'])
        for m in s.get('moods', []):
            add(d['moods'][m]['vec'], c['mood'])
        return v

    def personas(self, f, v):
        pairs = Counter((s['e'], s['m']) for n, s in self.st.items() if n != f and 'e' in s)
        es = dict(balanced=.5, religious=v['piety'], trader=v['trade'], comfortable=v['comfort'], bureaucrat=v['bureau'],
                  craftsman=v['craft'], sailor=v['naval'], fortified=v['fort'])
        ms = dict(smith=.5 - .2 * abs(v['aggr']), mao=v['mass'] + .5 * v['defend'] - .4 * v['elite'], genghis=v['cav'] + .4 * v['aggr'] + .4 * v['raid'],
                  stalin=v['mass'] + .5 * v['aggr'] - .3 * v['elite'], napoleon=.2 + .6 * v['aggr'] + .3 * v['oppo'],
                  henry=v['elite'] + .5 * v['cav'], caesar=.1 + .7 * v['elite'] + .3 * v['bureau'])
        best, bs = None, -1e9
        for e, x in es.items():
            for m, y in ms.items():
                h = pairs[(e, m)]
                sc = x + y - h * .35 - (50 if h >= self.d['caps']['per_pair'] else 0) + self.rng.random() * .3
                if sc > bs:
                    best, bs = (e, m), sc
        return best

    def signature(self, f):
        s = self.st[f]; v = self.compose(f); info = self.d['factions'][f]
        rank = RANKS.index(info['tag']) + int(round(v['treach']))
        reg = max(('military', v['mil']), ('financial', v['fin']), ('cultural', v['cult']), ('growth', v['grow']), ('balanced', .6), key=lambda x: x[1])[0]
        b = lambda x, step: int(math.floor(x / step))
        return (info['type'], b(1 + .3 * v['aggr'], .15), b(110 * v['holy'], 75), b(110 * v['venge'], 75), b(90 * v['oppo'], 75),
                b(v['peace'], .6), b(v['diplo'], .6), b(v['depend'], .8), b(v['defend'], .7), v['raid'] >= .7,
                RANKS[max(0, min(4, rank))], s['e'], s['m'], reg, s['amb'], s['temp'])

    def reign(self, f):
        a, q = self.leader()
        s = self.st[f]; s['q'] = q; s['temp'] = self.temperament(f, a, q)
        s['e'], s['m'] = self.personas(f, self.compose(f))

    def run(self, turns=400):
        order = self.names[:]; self.rng.shuffle(order)
        for f in order:
            self.st[f] = {}
            self.st[f]['amb'] = self.ambition(f)
            self.reign(f)
        start = {f: (self.st[f]['amb'], self.st[f]['temp']) for f in self.names}
        worst = dict(temp=0, amb=0, pair=0, sig=0, distinct_sig_min=999)
        for t in range(turns):
            if t and t % 60 == 0:
                self.era = self.rng.randrange(len(self.d['eras']))
            for f in self.names:
                r = self.rng.random()
                if r < 1 / 50:
                    self.reign(f)
                elif r < 0.06:
                    self.st[f]['moods'] = self.rng.sample(sorted(self.d['moods']), self.rng.choice([0, 0, 1, 1, 2]))
            if t % 10 == 0:
                sigs = Counter(self.signature(f) for f in self.names)
                worst['temp'] = max(worst['temp'], max(Counter(s['temp'] for s in self.st.values()).values()))
                worst['amb'] = max(worst['amb'], max(Counter(s['amb'] for s in self.st.values()).values()))
                worst['pair'] = max(worst['pair'], max(Counter((s['e'], s['m']) for s in self.st.values()).values()))
                worst['sig'] = max(worst['sig'], max(sigs.values()))
                worst['distinct_sig_min'] = min(worst['distinct_sig_min'], len(sigs))
        return worst, start


def main():
    U = Path(sys.argv[1])
    data, problems, stats = build_v6.build_data((U / 'world/maps/campaign/imperial_campaign/descr_strat.txt').read_bytes().decode('latin-1'),
                                                (U / 'export_descr_character_traits.txt').read_bytes().decode('latin-1'),
                                                (U / 'export_descr_ancillaries.txt').read_bytes().decode('latin-1'))
    assert not problems, problems
    worst_all, starts = Counter(), defaultdict(set)
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    for seed in range(n):
        w, start = Sim(data, seed).run()
        for k, v in w.items():
            worst_all[k] = min(worst_all.get(k, 999), v) if k.endswith('_min') else max(worst_all[k], v)
        for f, combo in start.items():
            starts[f].add(combo)
    per = sorted(len(v) for v in starts.values())
    print(json.dumps({'campaigns': n, 'living_factions': 70, 'turns': 400, 'worst_case_at_once': dict(worst_all),
                      'distinct_starting_personalities_per_faction': {'min': per[0], 'median': per[len(per) // 2], 'max': per[-1]},
                      'layer_sizes': stats}, indent=1))


if __name__ == '__main__':
    main()
