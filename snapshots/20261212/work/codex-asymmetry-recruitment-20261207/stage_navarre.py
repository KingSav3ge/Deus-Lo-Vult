"""Stage a campaign-only Navarre starter swap; never writes the installed data."""
import argparse, collections, difflib, hashlib, json, re
from pathlib import Path

def stop(reason):
    raise ValueError(reason)

FACTION = 'navarre'
FROM = 'Peasant Crossbowmen'
TO = 'DLVA navarre Javelinmen'
LINE = re.compile(rb'^([ \t]*recruit_pool[ \t]+")([^"]+)("[ \t]+)([\d.]+)[ \t]+([\d.]+)[ \t]+([\d.]+)[ \t]+(\d+)([ \t]+requires[ \t]+factions[ \t]*\{)([^}]*)(\}[^\r\n]*)(\r?\n)?$')
def sha(raw): return hashlib.sha256(raw).hexdigest()
def select_owners(s):
    vals=[x.strip() for x in s.split(b',') if x.strip()]
    if len(vals)!=len(set(vals)) or not all(re.fullmatch(rb'[a-z][a-z_0-9]*',x) for x in vals):
        stop('Nonliteral or duplicate faction requirement.')
    return vals
def rows(data):
    chain=level=''
    for n,s in enumerate(data.splitlines(keepends=True)):
        if z:=re.match(rb'^building[ \t]+([\w+]+)',s):
            chain=z[1].decode();level=''
        if z:=re.match(rb'^[ \t]+([\w+]+)[ \t]+(?:city|castle)[ \t]+requires\b',s):
            level=z[1].decode()
        if b'recruit_pool' in s and (z:=LINE.fullmatch(s)):
            yield n,chain,level,z
def pools(data):
    out=collections.Counter()
    for _,chain,level,z in rows(data):
        for f in (x.strip() for x in z[9].split(b',') if x.strip()):
            out[(chain,level,f,z[2],tuple(z[i] for i in range(4,8)),z[10])]+=1
    return out
def opening(scene):
    s=scene.split(b'; >>>> start of regions section',1)[0]
    f=list(re.finditer(rb'(?m)^faction[ \t]+(\w+),',s))
    result={}
    for i,k in enumerate(f):
        name=k[1].decode()
        if name not in ('aragon','navarre','leon'):continue
        block=s[k.end():f[i+1].start() if i+1<len(f) else len(s)]
        result[name]=collections.defaultdict(list)
        region=None
        for l in block.splitlines():
            if g:=re.fullmatch(rb'[ \t]+region[ \t]+(\w+)[ \t]*',l):
                region=g[1].decode()
            if g:=re.fullmatch(rb'[ \t]+type[ \t]+([\w+]+)[ \t]+([\w+]+)[ \t]*',l):
                if region:result[name][(g[1].decode(),g[2].decode())].append(region)
    return result
def collection(edu):
    return {b.splitlines()[0].split(None,1)[1].strip():b for b in re.split(rb'(?m)(?=^type[ \t]+)',edu) if b.startswith(b'type')}
def field(b,name):
    g=re.search(rb'(?m)^'+name+rb'[ \t]+([^\r\n;]+)',b)
    return g[1].strip() if g else b''
def transform(raw,edu,scene,sites):
    defs=collection(edu)
    to=defs.get(TO.encode())
    if not to or b'navarre' not in select_owners(field(to,b'ownership')) or field(to,b'category')!=b'infantry' or field(to,b'class') not in (b'missile',b'skirmish'):
        stop('No exact owned Navarre infantry missile signature.')
    if not re.search(rb'\bjavelin(?:[0-9]+)?\b',field(to,b'stat_pri'),re.I):
        stop('The named signature does not have a verified javelin weapon.')
    starts=opening(scene).get(FACTION,{})
    starts={k:v for k,v in starts.items() if v}
    sites=set(sites)
    if not sites or not sites<=set(starts):
        stop('Every selected chain and level must exist in a Navarre opening settlement.')
    edits={}
    wanted=set()
    for i,chain,level,z in rows(raw):
        pair=(chain,level)
        if pair not in sites:continue
        owners=select_owners(z[9])
        if b'navarre' not in owners: continue
        if z[2]==TO.encode():stop('Refusing to duplicate an existing signature pool at this level.')
        if z[2]!=FROM.encode():continue
        if pair in wanted:stop('Ambiguous starter rows.')
        if z[4]!=b'1' or z[7]!=b'0':stop('Unexpected native stock or experience; review scope.')
        wanted.add(pair)
        end=z[11] or b'\n'
        shared=[x for x in owners if x!=b'navarre']
        suffix=z[10]
        repl=z[1]+TO.encode()+b'" 1 0.5 3 0'+z[8]+b' navarre, '+suffix
        # Preserve original row for neighbors (only delete the exact Navarre token).
        if shared:
            norm,count=re.subn(rb'(?<![\w])navarre\s*,',b'',z[9],count=1)
            if count!=1:stop('Cannot isolate exact Navarre token.')
            edits[i]=z[0][:(z.start(9))]+norm+suffix+end+repl+(z[11] or b'')
        else: edits[i]=repl+(z[11] or b'')
    if wanted!=sites:stop('Missing native starter pool in a selected level.')
    source=raw.splitlines(keepends=True)
    updated=b''.join(edits.get(i,s) for i,s in enumerate(source))
    prev,new=pools(raw),pools(updated)
    inserted=new-prev;removed=prev-new
    assert len(inserted)==len(removed)==len(sites)
    assert all(k[2]==b'navarre' and k[3]==FROM.encode() for k in removed)
    assert all(k[2]==b'navarre' and k[3]==TO.encode() for k in inserted)
    assert {(k[0],k[1],k[5]) for k in inserted}=={(k[0],k[1],k[5]) for k in removed}
    return updated,{f'{k[0]}/{k[1]}':starts[k] for k in sorted(sites)}

def main():
    cmd=argparse.ArgumentParser()
    cmd.add_argument('--data',type=Path,required=True)
    cmd.add_argument('--out',type=Path,required=True)
    cmd.add_argument('--edb-sha')
    cmd.add_argument('--scene-sha')
    cmd.add_argument('--at',action='append',default=[],help='Verified live building-chain/level; repeat as needed.')
    a=cmd.parse_args()
    source=a.data/'export_descr_buildings.txt'
    edup=a.data/'export_descr_unit.txt'
    scenep=a.data/'world/maps/campaign/imperial_campaign/descr_strat.txt'
    if a.out.resolve().is_relative_to(a.data.resolve()):stop('Output must be outside the mod data.')
    edb,edu,scene=(p.read_bytes() for p in (source,edup,scenep))
    summary={'edb':sha(edb),'edu':sha(edu),'scene':sha(scene),'opening':{f:{'/'.join(k):v for k,v in values.items()} for f,values in opening(scene).items()}}
    if not a.at:
        print(json.dumps(summary,indent=2));return
    if a.edb_sha!=sha(edb) or a.scene_sha!=sha(scene):stop('Pinned inputs differ or not specified.')
    output,locations=transform(edb,edu,scene,[tuple(s.split('/')) for s in a.at])
    assert source.read_bytes()==edb
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'export_descr_buildings.candidate.txt').write_bytes(output)
    dif= b''.join(difflib.diff_bytes(difflib.unified_diff,edb.splitlines(keepends=True),output.splitlines(keepends=True),fromfile=b'installed',tofile=b'candidate'))
    (a.out/'navarre-starter.diff').write_bytes(dif)
    summary.update(candidate=sha(output),changed_opening_bindings=locations,assets_checked=False,installed=False,engine_test=False)
    (a.out/'candidate-receipt.json').write_text(json.dumps(summary,indent=2))
if __name__=='__main__':main()

