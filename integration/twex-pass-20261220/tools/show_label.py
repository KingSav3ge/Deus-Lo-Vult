import sys, json
sys.path.insert(0, '/home/user/twex/src')
from twex.ai import cai, cai_eval
db = cai.read(sys.argv[1])
d = db.label(sys.argv[2]).as_dict()
lists = sys.argv[3:] or ['defend','invasion']
for lst in lists:
    print('==', lst)
    for i, e in enumerate(d[lst], 1):
        print(i, 'min', e.get('min'), 'max', e.get('max'), 'att', e.get('attitude'), ('cont' if e.get('continue') else ''), e.get('note','')[:60])
print('shadowed', cai_eval.shadowed(d))
