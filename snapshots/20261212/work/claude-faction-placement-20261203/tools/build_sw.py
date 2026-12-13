"""Faction-picker strengths/weaknesses: write {ID_STRENGTH}/{ID_WEAKNESS} from names/strengths-1180.txt into both expanded.txt mirrors.
usage: build_sw.py LIVE_DATA OUT_DATA     (OUT_DATA gets text/expanded.txt + text/english/expanded.txt; BASE.json beside it)
Existing keys are replaced in place; missing keys are appended under a comment line. Legacy vanilla keys (KIEV_, HRE_, ...) are left alone."""
import sys, os, re, json, hashlib
B, O = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
kv = {}
for l in open(os.path.join(HERE, 'names', 'strengths-1180.txt'), encoding='utf-8'):
    if l.strip() and not l.startswith('#'):
        i, s, w = l.rstrip('\n').split('|')
        kv[i.upper() + '_STRENGTH'] = s; kv[i.upper() + '_WEAKNESS'] = w
rd = lambda p: open(p, 'rb').read().decode('utf-16')
sha = lambda b: hashlib.sha256(b).hexdigest()
base, stage, rep = {}, {}, {}
for rel in ('/text/expanded.txt', '/text/english/expanded.txt'):
    p = os.path.join(B, rel.lstrip('/')); raw = open(p, 'rb').read(); t = rd(p)
    nl = '\r\n' if '\r\n' in t else '\n'; L = t.split(nl); seen = set(); rep_n = 0
    for k, line in enumerate(L):
        m = re.match(r'^\{(\w+)\}', line)
        if m and m.group(1) in kv:
            L[k] = '{%s}%s' % (m.group(1), kv[m.group(1)]); seen.add(m.group(1)); rep_n += 1
    add = [k for k in kv if k not in seen]
    while L and not L[-1].strip(): L.pop()
    if add: L += ['', '¬ DLVA 1180 faction picker strengths and weaknesses (claude-faction-placement-20261203)'] + ['{%s}%s' % (k, kv[k]) for k in add]
    out = (nl.join(L) + nl).encode('utf-16-le'); out = b'\xff\xfe' + out if raw.startswith(b'\xff\xfe') else out
    q = os.path.join(O, rel.lstrip('/')); os.makedirs(os.path.dirname(q), exist_ok=True); open(q, 'wb').write(out)
    base[rel], stage[rel] = sha(raw), sha(out); rep[rel] = dict(replaced=rep_n, added=len(add), base=sha(raw)[:8], stage=sha(out)[:8])
json.dump({'base': base, 'stage': stage}, open(os.path.join(O, '..', 'BASE.json'), 'w'), indent=1)
print(json.dumps(rep, indent=1))
