# Minimal reader/editor for M2TW battle_models.modeldb (serialization::archive text form).
import re
class R:
    def __init__(s,t,i): s.t=t; s.i=i
    def ws(s):
        while s.i<len(s.t) and s.t[s.i] in ' \r\n\t': s.i+=1
    def num(s):
        s.ws(); j=s.i
        while s.t[s.i] not in ' \r\n\t': s.i+=1
        return s.t[j:s.i]
    def st(s):
        n=int(s.num()); s.i+=1; v=s.t[s.i:s.i+n]; s.i+=n; return v
def find_model(t,name):
    m=re.search(r'(?:^|\s)%d %s\s+[0-9.]'%(len(name),re.escape(name)),t,re.I)
    return None if not m else (m.start() if t[m.start()] not in ' \r\n\t' else m.start()+1)
def tex_sections(t,start):
    """return list of (count_pos,count_end,count,entries[(fac,start,end)],width) for texture and attachment lists"""
    r=R(t,start); r.st(); r.num(); nl=int(r.num())
    for _ in range(nl): r.st(); r.num()
    out=[]
    for width in (4,4):
        r.ws(); cp=r.i; n=int(r.num()); ce=r.i; ents=[]
        for _ in range(n):
            r.ws(); es=r.i; fac=r.st()
            for _ in range(width-1): r.st()
            ents.append((fac,es,r.i))
        out.append((cp,ce,n,ents,width))
    return out
def add_faction(t,model,newf,donors):
    p=find_model(t,model)
    if p is None: return t,'model-missing'
    secs=tex_sections(t,p); res=[]
    # apply from last section to first so offsets stay valid
    for cp,ce,n,ents,w in reversed(secs):
        facs=[e[0] for e in ents]
        if newf in facs: res.append('has'); continue
        if n==0: res.append('empty'); continue
        src=next((e for d in donors for e in ents if e[0]==d),ents[0])
        block=t[src[1]:src[2]]
        newblock='%d %s'%(len(newf),newf)+block[len('%d %s'%(len(src[0]),src[0])):]
        last=ents[-1][2]
        t=t[:last]+'\n'+newblock+t[last:]
        t=t[:cp]+str(n+1)+t[ce:]
        res.append('added-from-'+src[0])
    return t,'/'.join(reversed(res))
