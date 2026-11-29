"""Check the exact Rouen Peasants detachment's ordinary movement in the fresh Imperial England campaign."""
import argparse, hashlib, json, re
from pathlib import Path

ORDER=re.compile(r'^(?P<name>General [^()\r\n]{1,72})\([a-f0-9]+:army\([a-f0-9]+\):england:general\):MOVING_NORMAL:$')
PAIR=re.compile(r'^\d{2}:\d{2}:\d{2}\.\d{3} \[system\.rpt\] \[info\] start\(2358,1091\):end\(2359,1091\)$')
def inspect(blob):
    lines=blob.decode('utf-8',errors='replace').splitlines()
    if any('map_heights.tga is newer than the lossless heights' in x for x in lines):
        raise ValueError('legacy heights provider')
    inds=[i for i,line in enumerate(lines) if ORDER.fullmatch(line) and i+1<len(lines) and PAIR.fullmatch(lines[i+1])]
    if len(inds)!=1 or not PAIR.fullmatch(lines[inds[0]+1]):
        raise ValueError('expected one exact English generated captain move')
    i=inds[0]
    name=ORDER.fullmatch(lines[i])["name"]
    start=finish=None
    for j,line in enumerate(lines[i+2:],i+2):
        if re.search(r'end[_ -]?turn|Summer[ ,]+1180|turn_number changed|\):MOVING_[A-Z_]+:',line):
            raise ValueError('interleaved movement or turn')
        if line==name+' - locomotion started':
            if start is not None: raise ValueError('duplicate movement start')
            start=j
        if line==name+' - locomotion finished':
            finish=j; break
    if start is None or finish is None or start>=finish:
        raise ValueError('route did not start and finish')
    return {'sha256':hashlib.sha256(blob).hexdigest(),'faction':'england','generated_commander':name,'from':[2358,1091],'arrived':[2359,1091]}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('receipt',type=Path)
    print(json.dumps(inspect(p.parse_args().receipt.read_bytes())))
