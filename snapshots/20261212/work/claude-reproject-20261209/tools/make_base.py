"""Write stage/BASE.json: every staged file with its live (base) hash and stage hash. Keys '/world/...' are under the mod's
data folder; keys '@game/script/...' are under the game folder."""
import os, json, hashlib
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
base, stage = {}, {}
for root, sub in (('data', MOD), ('script', GAME + r'\script')):
    top = os.path.join(HERE, 'stage', root)
    for dp, _, fs in os.walk(top):
        for f in fs:
            p = os.path.join(dp, f); rel = os.path.relpath(p, top).replace(os.sep, '/')
            k = '/' + rel if root == 'data' else '@game/script/' + rel
            live = os.path.join(sub, rel)
            hb = sha(live) if os.path.exists(live) else None; hs = sha(p)
            if hb == hs: os.remove(p); print('unchanged, dropped from stage:', k); continue
            base[k] = hb; stage[k] = hs
json.dump({'base': base, 'stage': stage}, open(os.path.join(HERE, 'stage', 'BASE.json'), 'w'), indent=1)
print(len(base), 'files;', sum(v is None for v in base.values()), 'new')
