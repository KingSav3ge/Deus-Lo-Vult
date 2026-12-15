import sys,re,collections
def parse(p):
    t=open(p,encoding='latin-1').read().replace('\r','')
    trig={}; cur=None; order=[]
    for line in t.split('\n'):
        s=line.split(';')[0].rstrip()
        if not s.strip(): continue
        if s.startswith('Trigger'):
            cur=s.split()[1]; trig[cur]=[]; order.append(cur)
        elif cur: trig[cur].append(' '.join(s.split()))
    return trig,order
v,_=parse(sys.argv[1])
for p in sys.argv[2:]:
    d,o=parse(p); print('==',p,len(d))
    print(' new:',len([k for k in d if k not in v]),' removed:',[k for k in v if k not in d][:40])
    ch=[k for k in d if k in v and d[k]!=v[k]]; print(' changed:',len(ch))
    # vocab
    conds=collections.Counter(); events=collections.Counter(); fs=collections.Counter(); names=collections.Counter()
    for k,L in d.items():
        for l in L:
            w=l.split()
            if w[0]=='WhenToTest': events[w[1]]+=1
            elif w[0] in('Condition','and','or'):
                x=w[1:]; 
                if x and x[0]=='not': x=x[1:]
                if x: conds[x[0]]+=1
            elif w[0]=='FactionStanding': fs[w[1]]+=1
    print(' events',dict(events)); print(' conds',dict(conds)); print(' FS handles',dict(fs))
