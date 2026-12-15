"""Merge CULTURE-*.json into stage-cultures/BASE.json (base = live hashes at build time)."""
import json, os, glob, hashlib, sys
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
S = sys.argv[1] if len(sys.argv) > 1 else 'stage-cultures'; base, new = {}, []
for p in sorted(glob.glob(S + '/CULTURE-*.json')):
    c = json.load(open(p))
    for k, v in c['base'].items():
        if k in base and base[k] != v: raise SystemExit('base conflict ' + k)
        base[k] = v
    new += c['new_files']
json.dump({'base': base, 'new_files': sorted(set(new))}, open(S + '/BASE.json', 'w'), indent=1)
for f, h in sorted(base.items()): print(h[:8], sha(S + '/data' + f)[:8], f)
print(len(set(new)), 'new files')
