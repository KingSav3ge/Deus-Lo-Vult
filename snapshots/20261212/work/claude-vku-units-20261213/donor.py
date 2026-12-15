"""VKU and Kingdoms donor models and files (read-only). models(): name -> (model, origin); Files: path -> bytes from VKU loose files, then the Kingdoms packs"""
import sys, os, re, glob
W = r'C:\Users\ian_c\Documents\DLVA\work'; sys.path[:0] = [W + r'\claude-ebii-assets-20261209\roundtrip', W + r'\claude-building-art-20261204\tools']
from roundtrip import parse, rd; import packreader
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = G + r'\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
V = r'C:\Users\ian_c\Documents\DLVA\Sources\vanilla_kingdoms_uncompromised\data'
VMDB = sorted(glob.glob(V + r'\..\CampaignEditor_backups\*\data\unit_models\battle_models.modeldb'))[-1]
KING = ['british_isles', 'crusades', 'teutonic', 'americas']
_packs = {}
def packs(k):
    if k not in _packs: _packs[k] = [packreader.Pack(p) for p in sorted(glob.glob(G + r'\mods\%s\packs\data_*.pack' % k), reverse=True)]
    return _packs[k]
def base():
    if '' not in _packs: _packs[''] = [packreader.Pack(p) for p in sorted(glob.glob(G + r'\packs\data_*.pack'), reverse=True)]
    return _packs['']
def parse_all(t):
    """VKU's header count is too low: raise it until the whole file is read"""
    n = int(re.match(r'22 serialization::archive 3 0 0 0 0 (\d+)', t)[1])
    for k in range(0, 300):
        try: h, m, ok = parse(re.sub(r'^(22 serialization::archive 3 0 0 0 0 )\d+', lambda x: x[1] + str(n + k), t, count=1))
        except Exception as e: raise SystemExit('parse stops at +%d: %r' % (k, e))
        if ok: return m
