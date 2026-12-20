"""Units still on the original game's prices (cost low, upkeep about 70% of cost) put on Battle Balance's
scale, keeping their order among themselves; three upkeep typos. python3 -I unit_reprice.py EDU REPORT.json"""
import json, sys
sys.path.insert(0, '/home/user/tools')
import edu_read

PER_MAN = 590 / 80          # Battle Balance's Peasants and Spear Militia: 590 for 80 men
UPKEEP = 0.15               # Battle Balance's upkeep, as a share of cost (DLVA's median)


def r5(x):
    return int(5 * round(x / 5.0))


def plan(units):
    out = []
    for u in units:
        if u.get('category') not in ('infantry', 'cavalry') or not u.get('cost'):
            continue
        a = u['attributes']
        if 'general_unit' in a or 'mercenary_unit' in a:
            continue
        ratio = u['upkeep'] / u['cost']
        if u['cost'] < 700 and ratio > 0.35 and u['type'] != 'Gasmuli':
            base = 180.0 if u['cost'] <= 200 else 270.0      # peasant levies were 153-180, militia and spears 230-375
            cost = r5(PER_MAN * u['soldiers'] * u['cost'] / base)
            out.append((u, cost, r5(cost * UPKEEP), 'original-game price put on Battle Balance scale'))
    by = {u['type']: u for u in units}
    for name, why in (('Gasmuli', 'upkeep 502 was above its cost of 465'),
                      ('Eagle Warriors', 'upkeep 0'), ('Aztec Bodyguard', 'upkeep 0 (other bodyguards pay 15%)')):
        u = by.get(name)
        if u:
            out.append((u, int(u['cost']), r5(u['cost'] * UPKEEP), why))
    return out


if __name__ == '__main__':
    edu, rep = sys.argv[1:3]
    units, lines = edu_read.read(edu)
    changes = []
    for u, cost, upkeep, why in plan(units):
        i = u['cost_line'] - 1
        l = lines[i]
        body = l.rstrip('\r')
        cr = l[len(body):]
        head, rest = body.split(None, 1)
        pre = body[:len(body) - len(rest)]
        code, sc, comment = rest.partition(';')
        vals = [v.strip() for v in code.split(',')]
        old = (vals[1], vals[2])
        vals[1], vals[2] = str(cost), str(upkeep)
        lines[i] = pre + ', '.join(vals) + ((' ' + sc + comment) if sc else '') + cr
        changes.append({'type': u['type'], 'line': u['cost_line'], 'men': u['soldiers'], 'cost': [int(float(old[0])), cost],
                        'upkeep': [int(float(old[1])), upkeep], 'why': why})
    open(edu, 'wb').write('\n'.join(lines).encode('latin-1'))
    json.dump(changes, open(rep, 'w'), indent=1)
    for c in changes:
        print(c['type'], c['men'], c['cost'], c['upkeep'], c['why'])
