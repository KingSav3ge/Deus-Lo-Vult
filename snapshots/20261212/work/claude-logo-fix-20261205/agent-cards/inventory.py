"""Inventory agent cards (ui/units/<f>/<agent>.tga) and infos (ui/unit_info/<f>/<agent>_info.tga) for every DLVA faction,
plus a labelled pool of source art. Writes inventory.json. Read-only on game folders."""
import os, re, sys, json, glob, hashlib, collections
sys.path.insert(0, r'C:\Users\ian_c\Documents\DLVA\work\claude-building-art-20261204\tools')
import packreader
from PIL import Image
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')
MOD2 = r'C:\Users\ian_c\Documents\DLVA\Medieval 2 Total War Modding'
HERE = os.path.dirname(os.path.abspath(__file__))
AG = ['spy', 'assassin', 'diplomat', 'admiral', 'merchant', 'priest', 'princess']
KIND = {'card': ('units', '%s.tga'), 'info': ('unit_info', '%s_info.tga')}

def ihash(data):
    import io
    try:
        im = Image.open(io.BytesIO(data)).convert('RGBA')
        return hashlib.md5(im.tobytes()).hexdigest()[:12]
    except Exception:
        return 'bad'

fac = {}; cur = None
for l in open(os.path.join(D, 'descr_sm_factions.txt'), encoding='latin-1'):
    w = l.split(';')[0].split()
    if len(w) > 1 and w[0] == 'faction': cur = w[1].rstrip(','); fac[cur] = {}
    elif len(w) > 1 and cur and w[0] in ('culture', 'religion') and w[0] not in fac[cur]: fac[cur][w[0]] = w[1]

# sources: list of (label, sub, faction_folder, agent, reader)
pool = []   # dicts: src, folder, kind, agent, hash, ref
def add_dir_tree(label, ui_root):
    for kind, (sub, pat) in KIND.items():
        base = os.path.join(ui_root, sub)
        if not os.path.isdir(base): continue
        for f in os.listdir(base):
            fd = os.path.join(base, f)
            if not os.path.isdir(fd): continue
            names = {n.lower(): n for n in os.listdir(fd)}
            for a in AG:
                n = names.get((pat % a).lower())
                if n:
                    p = os.path.join(fd, n)
                    pool.append({'src': label, 'folder': f.lower(), 'kind': kind, 'agent': a, 'ref': p,
                                 'hash': ihash(open(p, 'rb').read())})
packs = []
for p in sorted(glob.glob(os.path.join(G, 'packs', 'data_*.pack'))):
    P = packreader.Pack(p)
    for k in P.entries:
        s = k.split('/')
        if len(s) == 5 and s[1] == 'ui' and s[2] in ('units', 'unit_info'):
            kind = 'card' if s[2] == 'units' else 'info'
            for a in AG:
                if s[4] == (KIND[kind][1] % a).lower():
                    pool.append({'src': 'vanilla-pack', 'folder': s[3], 'kind': kind, 'agent': a, 'ref': p + '|' + k,
                                 'hash': ihash(P.read(k))})
for k in ['americas', 'crusades', 'british_isles', 'teutonic']:
    add_dir_tree('kingdoms-' + k, os.path.join(G, 'mods', k, 'data', 'ui'))
add_dir_tree('vku', os.path.join(MOD2, 'vanilla_kingdoms_uncompromised', 'data', 'ui'))
add_dir_tree('rocss', os.path.join(MOD2, 'ROCSS_om', 'data', 'ui'))
add_dir_tree('dlv60', r'C:\Users\ian_c\Documents\DLVA\Sources\DLV 6.0\DLV 6.0\data\UI')

# current DLVA state (loose; plus pack fallback in the faction's own folder)
packown = {(e['folder'], e['kind'], e['agent']): e for e in pool if e['src'] == 'vanilla-pack'}
state = {}
for f in fac:
    st = {}
    for kind, (sub, pat) in KIND.items():
        fd = os.path.join(D, 'ui', sub, f)
        names = {n.lower(): n for n in os.listdir(fd)} if os.path.isdir(fd) else {}
        for a in AG:
            n = names.get((pat % a).lower())
            if n:
                p = os.path.join(fd, n); st[kind + ':' + a] = {'where': 'loose', 'file': n, 'hash': ihash(open(p, 'rb').read())}
            elif (f, kind, a) in packown:
                st[kind + ':' + a] = {'where': 'pack', 'hash': packown[(f, kind, a)]['hash']}
            else:
                st[kind + ':' + a] = {'where': 'missing'}
    state[f] = st
# unit card hashes (to catch agent files that are really unit cards)
unit_hash = {}
ub = os.path.join(D, 'ui', 'units')
for f in os.listdir(ub):
    fd = os.path.join(ub, f)
    if os.path.isdir(fd):
        for n in os.listdir(fd):
            if n.startswith('#'):
                unit_hash.setdefault(ihash(open(os.path.join(fd, n), 'rb').read()), f + '/' + n)
json.dump({'factions': fac, 'pool': pool, 'state': state, 'unit_hash': unit_hash}, open(os.path.join(HERE, 'inventory.json'), 'w'), indent=0)
print('factions', len(fac), 'pool', len(pool), 'unit card hashes', len(unit_hash))
c = collections.Counter(v['where'] for st in state.values() for v in st.values()); print(c)
