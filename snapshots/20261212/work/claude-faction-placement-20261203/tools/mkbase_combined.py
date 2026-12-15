import os,hashlib,json
G=r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
import sys
S=sys.argv[1] if len(sys.argv)>1 else 'stage-combined3'; files={}
h=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest()[:8]
for r,_,fs in os.walk(S):
  for f in fs:
    p=os.path.join(r,f); rel=os.path.relpath(p,S).replace(os.sep,'/')
    if not rel.startswith(('mods/','script/')): continue
    d=os.path.join(G,rel); files[rel]={'base':h(d) if os.path.exists(d) else None,'staged':h(p)}
json.dump({'game':G,'files':files},open(S+'-BASE.json','w'),indent=1)
print(len(files),sum(1 for v in files.values() if v['base'] is None),'new')
