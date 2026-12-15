from pathlib import Path
from collections import Counter
import hashlib,csv,json,sys,re
g,m,w=map(Path,sys.argv[1:]); base=g/'data';mod=m/'data'
previous=json.loads((w/'COPY-PLAN.json').read_text());keys={p['path'].casefold() for p in previous}
un=json.loads((w/'UNRESOLVED.json').read_text()); refs=list(csv.DictReader((w/'PACKED-AND-ALIASES.csv').open(encoding='utf-8-sig')))
lookup={r['path']:r for r in refs}
packindices=[]
for p in (g/'packs').glob('data_*.pack'):
 with p.open('rb') as f: b=f.read(2*1024*1024).lower().replace(b'\\',b'/')
 packindices.append((p.name,b))
staged=[]; kept=[]; held=[]
for r in un:
    p=r['path'];x=lookup[p]
    if r['status']!='no exact loose donor':held.append(p);continue
    if not p.casefold().endswith('.tga'):continue
    actual=p+'.dds'
    if '.tga.dds' not in x['evidence'].casefold():continue
    key=actual.casefold()
    # Only use exact appended .dds path, never substitute renamed files or approximate title matches.
    src=base/actual;dest=mod/actual
    if dest.is_file():kept.append(p);continue
    if not src.is_file() or key in keys:continue
    token=actual.lower().encode('cp1252','replace')
    pack=next((pack for pack,b in packindices if token in b),None)
    if not pack:
        held.append(p);continue
    keys.add(key)
    staged.append({'path':actual,'status':'copy new file','references':r['references']+[p+' compressed exact companion in '+pack],
                   'source':str(src),'donor':'base game', 'bytes':src.stat().st_size,'sha256':hashlib.file_digest(src.open('rb'),'sha256').hexdigest()})
(w/'COMPRESSED-COMPANION-PLAN.json').write_text(json.dumps(staged,indent=2),encoding='utf-8')
print(json.dumps(dict(companions=len(staged),bytes=sum(x['bytes'] for x in staged),already_local=len(kept),held=len(held)),indent=2))
