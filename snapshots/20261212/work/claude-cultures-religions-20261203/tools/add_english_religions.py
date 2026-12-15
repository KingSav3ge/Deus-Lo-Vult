import json, hashlib, sys
M = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
S = sys.argv[1]; B = json.load(open(S + '/BASE.json')); f = '/text/english/religions.txt'
B['base'][f] = hashlib.sha256(open(M + f, 'rb').read()).hexdigest(); json.dump(B, open(S + '/BASE.json', 'w'), indent=1)
