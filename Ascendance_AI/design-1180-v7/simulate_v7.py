#!/usr/bin/env python3
"""Monte Carlo check of the staged v7 reigns script (reuses design-1180-v6/simulate_v6.py).

Reads the DATA table straight out of a built dlva_ai_reigns.nut, applies the v7 no-horse rule
(cav knob capped at 0, no cavalry personas) and checks crowding with 70, 78 (the eight waking
factions alive) and all 92 factions alive.

    python -I -B simulate_v7.py <built dlva_ai_reigns.nut> [campaigns]
"""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'design-1180-v6'))
import simulate_v6 as s6

HORSE = {'genghis', 'henry'}


class Sim7(s6.Sim):
    def compose(self, f):
        v = super().compose(f)
        if self.d['factions'][f].get('nohorse') and v['cav'] > 0:
            v['cav'] = 0.0
        return v

    def personas(self, f, v):
        if not self.d['factions'][f].get('nohorse'):
            return super().personas(f, v)
        for _ in range(50):          # same scorer, cavalry personas excluded
            e, m = super().personas(f, v)
            if m not in HORSE:
                return e, m
            v = dict(v); v['cav'] = -5.0
        return e, 'mao'


def read_data(nut):
    t = Path(nut).read_text(encoding='utf-8')
    start = t.index('local DATA = ') + len('local DATA = ')
    obj, _ = json.JSONDecoder().raw_decode(t[start:])
    if 'base_vec' in obj:          # the built module renames 'base' (a Squirrel keyword)
        obj['base'] = obj.pop('base_vec')
        obj['compose']['base'] = obj['compose'].pop('base_w')
    return obj


def main():
    data = read_data(sys.argv[1])
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    report = {}
    for living in (70, 78, len(data['factions'])):
        worst_all, starts, horse_picks = Counter(), defaultdict(set), 0
        for seed in range(n):
            sim = Sim7(data, seed, living)
            w, start = sim.run()
            horse_picks += sum(1 for f, s in sim.st.items() if data['factions'][f].get('nohorse') and s['m'] in HORSE)
            for k, v in w.items():
                worst_all[k] = min(worst_all.get(k, 999), v) if k.endswith('_min') else max(worst_all[k], v)
            for f, combo in start.items():
                starts[f].add(combo)
        per = sorted(len(v) for v in starts.values())
        report[str(living)] = {'worst_case_at_once': dict(worst_all), 'nohorse_cavalry_personas_at_end': horse_picks,
                               'distinct_starting_personalities_per_faction': {'min': per[0], 'median': per[len(per) // 2], 'max': per[-1]}}
    print(json.dumps({'campaigns_per_size': n, 'turns': 400, 'living_factions': report}, indent=1))


if __name__ == '__main__':
    main()
