"""Units whose recruitment cost is far from what units of like strength cost in DLVA itself."""
import sys, math, json, statistics
sys.path.insert(0, '/home/user/tools')
import numpy as np
import edu_read

AP = lambda attrs: 1.0 if attrs and 'ap' in attrs else 0.0


def features(u):
    mounted = 1.0 if u.get('category') == 'cavalry' else 0.0
    miss = 0.0 if u.get('missile', 'no') == 'no' else 1.0
    sec_miss = u.get('sec_missile', 'no') != 'no'
    melee = u.get('att', 0) if not miss else u.get('sec_att', 0)
    mis_att = u.get('att', 0) if miss else (u.get('sec_att', 0) if sec_miss else 0)
    rng = u.get('range', 0) if miss else (u.get('sec_range', 0) if sec_miss else 0)
    ammo = u.get('ammo', 0) if miss else (u.get('sec_ammo', 0) if sec_miss else 0)
    missile = mis_att * min(rng, 250) / 100.0 * min(ammo, 40) / 20.0 if (miss or sec_miss) else 0.0
    ap = AP(u.get('pri_attr')) if not miss else AP(u.get('sec_attr'))
    armour = u.get('arm', 0) + u.get('dfs', 0) + u.get('shd', 0)
    pa = (u.get('pri_attr') or []) + (u.get('sec_attr') or [])
    attrs = u.get('attributes', [])
    pike = 1.0 if ('long_pike' in pa or 'short_pike' in pa) else 0.0
    spear = 1.0 if ('spear' in pa or 'spear_bonus_4' in pa or 'spear_bonus_6' in pa or 'spear_bonus_8' in pa
                    or 'spear_bonus_10' in pa or 'spear_bonus_12' in pa) else 0.0
    gun = 1.0 if 'gunpowder_unit' in attrs else 0.0
    stakes = 1.0 if 'stakes' in attrs else 0.0
    men = math.log(max(1, u.get('soldiers', 1)))
    return [1.0, melee, u.get('chg', 0) * (1 + mounted), u.get('arm', 0) + u.get('shd', 0), u.get('dfs', 0),
            u.get('morale', 0), u.get('hp', 1), missile, ap * melee, mounted, mounted * u.get('mount_hp', 0),
            pike, spear, gun, stakes, men]


NAMES = ['const', 'melee', 'charge', 'armour_shield', 'defence', 'morale', 'hp', 'missile', 'ap_melee', 'mounted', 'mount_hp', 'pike', 'spear', 'gun', 'stakes', 'log_men']


def fit(units):
    X = np.array([features(u) for u in units])
    y = np.log(np.array([u['cost'] for u in units]))
    w = np.ones(len(y))
    for _ in range(6):                      # iteratively reweighted: outliers count less
        W = np.sqrt(w)[:, None]
        beta, *_ = np.linalg.lstsq(X * W, y * W[:, 0], rcond=None)
        res = y - X @ beta
        s = 1.4826 * np.median(np.abs(res - np.median(res)))
        w = 1.0 / np.maximum(1.0, np.abs(res) / (2.0 * s))
    return beta, res, s


def eligible(u):
    a = u.get('attributes', [])
    return (u.get('category') in ('infantry', 'cavalry') and u.get('cost', 0) > 0 and 'general_unit' not in a
            and 'mercenary_unit' not in a and u.get('soldiers', 0) > 0)


if __name__ == '__main__':
    edu = sys.argv[1]
    us, _ = edu_read.read(edu)
    el = [u for u in us if eligible(u)]
    beta, res, s = fit(el)
    print('units', len(el), 'robust sigma (log cost)', round(s, 3))
    print(dict(zip(NAMES, [round(b, 4) for b in beta])))
    out = []
    for u, r in zip(el, res):
        pred = math.exp(math.log(u['cost']) - r)
        out.append({'type': u['type'], 'line': u['line'], 'category': u['category'], 'class': u.get('class'),
                    'cost': u['cost'], 'upkeep': u['upkeep'], 'predicted_cost': round(pred), 'log_resid': round(float(r), 3),
                    'z': round(float(r / s), 2), 'owners': u['ownership'][:6], 'stats': dict(zip(NAMES[1:], [round(x, 2) for x in features(u)[1:]]))})
    out.sort(key=lambda x: x['z'])
    json.dump({'sigma': s, 'beta': dict(zip(NAMES, list(map(float, beta)))), 'units': out}, open(sys.argv[2], 'w'), indent=1)
    for x in out[:15] + out[-15:]:
        print(x['z'], x['type'], x['category'], x['class'], x['cost'], '->', x['predicted_cost'], x['stats'])
