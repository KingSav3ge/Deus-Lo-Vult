# Batch-3 faith fix: factions whose religion is not the one a recruit line's region_religion test names are moved
# from that line onto a twin line testing their own faith (same pool numbers and other conditions).
import re,sys,collections
SP={'duklja':'catholic','damot':'african','manden':'african'}
p=sys.argv[1];t=open(p,encoding='latin-1',newline='').read()
pat=re.compile(r'^(\s*recruit_pool\s+"[^"]+".*?requires factions \{)([^}]*)(\}.*)$',re.S)
out=[];moved=collections.Counter();twins=0
for ln in t.split('\n'):
    m=pat.match(ln)
    if not m: out.append(ln);continue
    facs=[x.strip() for x in m.group(2).split(',') if x.strip()]
    rels=set(re.findall(r'region_religion\s+(\w+)',m.group(3)))
    if len(rels)!=1: out.append(ln);continue
    rel=next(iter(rels));grp=collections.defaultdict(list)
    for f in facs:
        if f in SP and SP[f]!=rel: grp[SP[f]].append(f)
    if not grp: out.append(ln);continue
    keep=[f for f in facs if not(f in SP and SP[f]!=rel)]
    out.append(m.group(1)+' '+', '.join(keep)+', '+m.group(3))
    for faith,fs in grp.items():
        tail=re.sub(r'region_religion\s+'+rel+r'\b','region_religion '+faith,m.group(3))
        out.append(m.group(1)+' '+', '.join(fs)+', '+tail);twins+=1
        for f in fs: moved[f]+=1
open(p,'w',encoding='latin-1',newline='').write('\n'.join(out))
print('twin lines',twins,dict(moved))
