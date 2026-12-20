import sys, json, collections
sys.path.insert(0, '/home/user/twex/src')
from twex.ai import cai, cai_eval
db = cai.read(sys.argv[1])
pat = collections.Counter(); ex = {}
for lb in db.labels:
    d = lb.as_dict()
    sh = cai_eval.shadowed(d)
    if not sh: continue
    for lst, hidden, by in sh:
        L = d[lst]
        h = L[by-1]
        catch = not h.get('min') and not h.get('max')
        hid = L[hidden-1]
        key = (lst, 'hider_catchall' if catch else 'hider_cond', h['attitude'].get('invade'), hid['attitude'].get('invade'),
               'hidden_is_last' if hidden == len(L) else 'hidden_mid',
               'last_is_catchall' if (not L[-1].get('min') and not L[-1].get('max')) else 'last_cond')
        pat[key] += 1; ex.setdefault(key, (d['name'], hidden, by))
for k, v in pat.most_common(): print(v, k, ex[k])
