"""A plain reader of export_descr_unit.txt for balance work: one dict per unit with the fields that set its
worth, and the line numbers of its stat_cost line so a change can be made in place."""
import re


def num(x, d=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


def read(path):
    raw = open(path, 'rb').read().decode('latin-1')
    lines = raw.split('\n')
    units, cur = [], None
    for i, l in enumerate(lines):
        s = l.split(';')[0].strip()
        if not s:
            continue
        parts = s.split(None, 1)
        k = parts[0]
        v = parts[1].strip() if len(parts) > 1 else ''
        if k == 'type':
            cur = {'type': v, 'line': i + 1, 'attributes': [], 'ownership': []}
            units.append(cur)
            continue
        if cur is None:
            continue
        vs = [x.strip() for x in v.split(',')]
        if k in ('category', 'class', 'dictionary', 'mount', 'voice_type'):
            cur[k] = v
        elif k == 'soldier':
            cur['model'] = vs[0]
            cur['soldiers'] = int(num(vs[1])) if len(vs) > 1 else 0
            cur['extras'] = int(num(vs[2])) if len(vs) > 2 else 0
        elif k == 'attributes':
            cur['attributes'] = [x for x in vs if x]
        elif k == 'ownership':
            cur['ownership'] = [x for x in vs if x]
        elif k == 'stat_health':
            cur['hp'] = num(vs[0]); cur['mount_hp'] = num(vs[1]) if len(vs) > 1 else 0
        elif k == 'stat_pri':
            cur['att'], cur['chg'] = num(vs[0]), num(vs[1])
            cur['missile'] = vs[2] if len(vs) > 2 else 'no'
            cur['range'], cur['ammo'] = num(vs[3]) if len(vs) > 3 else 0, num(vs[4]) if len(vs) > 4 else 0
            cur['pri_type'] = vs[5] if len(vs) > 5 else ''
        elif k == 'stat_pri_attr':
            cur['pri_attr'] = vs
        elif k == 'stat_sec':
            cur['sec_att'], cur['sec_chg'] = num(vs[0]), num(vs[1])
            cur['sec_missile'] = vs[2] if len(vs) > 2 else 'no'
            cur['sec_range'], cur['sec_ammo'] = num(vs[3]) if len(vs) > 3 else 0, num(vs[4]) if len(vs) > 4 else 0
        elif k == 'stat_sec_attr':
            cur['sec_attr'] = vs
        elif k == 'stat_pri_armour':
            cur['arm'], cur['dfs'], cur['shd'] = num(vs[0]), num(vs[1]), num(vs[2]) if len(vs) > 2 else 0
        elif k == 'stat_mental':
            cur['morale'] = num(vs[0]); cur['discipline'] = vs[1] if len(vs) > 1 else ''
            cur['training'] = vs[2] if len(vs) > 2 else ''
        elif k == 'stat_cost':
            cur['turns'], cur['cost'], cur['upkeep'] = num(vs[0]), num(vs[1]), num(vs[2])
            cur['cost_line'] = i + 1
            cur['stat_cost'] = vs
    return units, lines
