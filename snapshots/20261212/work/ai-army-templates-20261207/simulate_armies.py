#!/usr/bin/env python3
"""Offline simulation of dlva_ai_armies template choice (a Python port of its choice rules, not of the engine).

    py -3.13 -I -B simulate_armies.py stage/dlva_ai_armies.nut [turns] [factions...]

Per faction and turn: the core template (weighted draw seeded by faction and 8-turn period, re-drawn at an era change),
quick-template triggers (besieged, small army, raid roll) and the naval track. The world around it is synthetic:
the year advances 0.25 per turn (descr_strat timescale), the ruler's temperament changes every 40-80 turns (drawn
from the reigns temperaments), the reigns world era every 60 turns, a settlement is besieged on 4% of turns, and the
land army grows by the units queued and loses 1-3 units on 15% of turns.
"""
import json, random, sys
from collections import Counter

nut = sys.argv[1]
turns = int(sys.argv[2]) if len(sys.argv) > 2 else 400
want = sys.argv[3:] or ['england', 'france', 'holy_roman_empire', 'ayyubids', 'cumans', 'venice', 'kilwa', 'mayans',
                        'upemba_communities', 'zengids_mosul']
t = open(nut, encoding='utf-8').read()
s = t.index('local DATA = ') + len('local DATA = ')
e = t.index('\n\nlocal S = DATA.settings')
D = json.loads(t[s:e])
S = D['settings']
# v3: each faction's castle share from the live strat (core_castle_building vs core_building), held for the run
import re as _re
import os as _os
_ST = open(_os.environ.get('DLVA_STRAT', r'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps/campaign/imperial_campaign/descr_strat.txt'), encoding='latin-1').read()
_ST = _ST[:_re.search(r'(?m)^(faction_relationships|core_attitudes)', _ST).start()]
MIX = {}
for _b in _re.split(r'(?m)^faction[ 	]+', _ST)[1:]:
    _c, _n = len(_re.findall(r'type\s+core_castle_building', _b)), len(_re.findall(r'type\s+core_(?:castle_)?building', _b))
    MIX[_re.match(r'(\w+)', _b).group(1)] = _c / _n if _n else None
TEMPS = sorted(D['w_temp']) + ['steady_hand', 'statesman', 'pragmatist', 'devout', 'schemer']


def h(x):
    v = 2166136261
    for c in x.encode('latin-1', 'replace'):
        v = ((v ^ c) * 16777619) & 0x7fffffff
    return v


def grp(ty):
    return next((g for g, ts in D['type_groups'].items() if ty in ts), None)


def w(tb, k1, k2):
    return tb.get(k1, {}).get(k2, 1.0) if k1 else 1.0


def expand(fd):
    out = []
    for r in fd['t']:
        out.append({'id': r[0], 'kind': D['kinds'][r[1]], 'from': r[2], 'to': r[3], 'purpose': D['purposes'][r[4]],
                    'weight': r[5], 'n': sum(x[1] for x in r[6]),
                    'cc': r[7][1] if len(r) > 7 else 1.0, 'cy': r[7][2] if len(r) > 7 else 1.0,
                    'start': len(r) > 7 and r[7][3] == 1})
    return out


def weight(tp, f, p, y):
    x = (S['quick_weight'] if tp['kind'] == 'quick' else 1.0) * (0.25 + 0.75 * tp['weight'])
    x *= S['current_era_bonus'] if y < tp['to'] else S['old_era_factor']
    x *= w(D['w_group'], grp(p['type']), tp['purpose']) * w(D['w_temp'], p['temp'], tp['purpose'])
    x *= w(D['w_era'], p['era'], tp['purpose']) * w(D['w_play'], p['play'], tp['purpose'])
    x *= 1.0 + 0.5 * (w(D['w_play'], p['play2'], tp['purpose']) - 1.0)
    m = MIX.get(f)
    if m is not None and 'min_mix' in S:
        x *= max(S['min_mix'], m * tp['cc'] + (1 - m) * tp['cy'])
    if tp['start'] and y < S.get('start_until', 0):
        x *= S['start_bonus']
    return x


def era_name(y):
    for er in D['eras']:
        if er['from'] <= y < er['to']:
            return er['name']
    return D['eras'][-1]['name']


def pick_core(f, tps, p, y, period):
    pool = [(weight(tp, f, p, y) ** 2, tp) for tp in tps if tp['kind'] == 'core' and y >= tp['from']]
    if not pool:
        return None
    x = (h('%s|%d' % (f, period)) % 10000) / 10000.0 * sum(a for a, _ in pool)
    for a, tp in pool:
        x -= a
        if x <= 0:
            return tp
    return pool[-1][1]


def pick_quick(tps, f, p, y, purposes):
    c = [(weight(tp, f, p, y), tp) for tp in tps if tp['kind'] == 'quick' and y >= tp['from'] and tp['purpose'] in purposes]
    return max(c, key=lambda z: z[0])[1] if c else None


def run(f):
    fd = D['factions'][f]
    tps = expand(fd)
    rnd = random.Random(f)
    p = {'type': fd['type'], 'play': fd['play'], 'play2': fd['play2'], 'temp': rnd.choice(TEMPS), 'era': None}
    next_reign = rnd.randint(40, 80)
    cur, since, era_at = None, 0, None
    core_turns, switches, era_repicks, quick, naval_q = Counter(), 0, 0, Counter(), 0
    army = 12
    timeline = []
    for turn in range(turns):
        y = int(1180 + 0.25 * turn)
        p['era'] = D['world_eras'][(turn // 60) % len(D['world_eras'])]
        if turn == next_reign:
            p['temp'] = rnd.choice(TEMPS); next_reign += rnd.randint(40, 80)
        en = era_name(y)
        changed = era_at is not None and en != era_at
        if cur is None or changed or turn - since >= S['stick_turns']:
            tp = pick_core(f, tps, p, y, turn // S['stick_turns'])
            if changed:
                era_repicks += 1
            if cur is not None and tp is not None and tp['id'] != cur['id']:
                switches += 1
            if tp is not None and (cur is None or tp['id'] != cur['id']):
                timeline.append('%d:%s' % (turn, tp['id']))
            cur, since = tp, turn
        era_at = en
        core_turns[cur['id'] if cur else '-'] += 1
        q = None
        if rnd.random() < 0.04:
            q = pick_quick(tps, f, p, y, ['relief', 'defence', 'levy']); q and quick.update(['besieged:' + q['id']])
        elif army < S['levy_below']:
            q = pick_quick(tps, f, p, y, ['levy', 'relief', 'defence']); q and quick.update(['small army:' + q['id']])
        else:
            r = pick_quick(tps, f, p, y, ['raid'])
            if r and (h('%s|raid|%d' % (f, turn)) % 10000) / 10000.0 < min(S['raid_cap'], S['raid_chance'] * weight(r, f, p, y) / S['quick_weight']):
                q = r; quick.update(['raid:' + r['id']])
        army += 1 if (cur or q) else 0
        if rnd.random() < 0.15:
            army = max(2, army - rnd.randint(1, 3))
        army = min(army, 40)
        if any(tp['kind'] == 'naval' and y >= tp['from'] for tp in tps) and turn % 5 == 0:
            naval_q += 1
    return {'type': fd['type'], 'play': '%s/%s' % (fd['play'], fd['play2']), 'templates': Counter(tp['kind'] for tp in tps),
            'core_share': {k: round(v / turns, 2) for k, v in core_turns.most_common()}, 'core_switches': switches,
            'era_repicks': era_repicks, 'quick': dict(quick.most_common()), 'timeline': timeline[:14]}


print('turns %d (%d to %d), stick %d, timescale 0.25' % (turns, 1180, int(1180 + 0.25 * (turns - 1)), S['stick_turns']))
for f in want:
    if f not in D['factions']:
        print(f, 'not in DATA'); continue
    print(f, json.dumps(run(f)))
