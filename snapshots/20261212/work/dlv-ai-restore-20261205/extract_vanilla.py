import sys, glob, os
sys.path.insert(0, r'C:\Users\ian_c\Documents\DLVA\work\claude-building-art-20261204\tools')
from packreader import Pack
want = ['descr_diplomacy.xml','battle_config.xml','config_ai_battle.xml','descr_formations_ai.txt','descr_faction_standing.txt','descr_campaign_ai_db.xml']
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\packs'
for p in sorted(glob.glob(G + r'\data_*.pack')):
    pk = Pack(p)
    for k in pk.entries:
        b = k.rsplit('/',1)[-1]
        if b in want and k.count('/')<=1:
            data = pk.read(k); out = os.path.join('vanilla', b)
            open(out,'wb').write(data); print(os.path.basename(p), k, len(data))
