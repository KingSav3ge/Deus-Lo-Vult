import re,sys
D=sys.argv[1]
def load():
    st=open(D+'/world/maps/campaign/imperial_campaign/descr_strat.txt',encoding='latin-1').read()
    own={};cur=None;fs={}
    for l in st.splitlines():
        m=re.match(r'^faction\s+(\w+)',l)
        if m: cur=m.group(1); fs[cur]=1
        m=re.match(r'^\s+region\s+(\S+)',l)
        if m and cur: own.setdefault(m.group(1),cur)
    rg=open(D+'/world/maps/base/descr_regions.txt',encoding='latin-1').read().splitlines()
    t=open(D+'/text/english/imperial_campaign_regions_and_settlement_names.txt','rb').read().decode('utf-16',errors='replace')
    nm=dict((a,b.strip()) for a,b in re.findall(r'^\{([^}]+)\}([^\r\n]*)',t,re.M))
    out={}
    for i,l in enumerate(rg):
        s=l.strip()
        if l[:1] not in (' ','\t',';','') and s and not l.startswith('legion'):
            j=i+1
            if rg[j].strip().startswith('legion'): j+=1
            x=rg[j].strip()
            out[s]=(x,nm.get(x,'?'),nm.get(s,'?'),own.get(s,'-'))
    return out
if __name__=='__main__':
    o=load()
    w=re.compile(sys.argv[2],re.I)
    for r,v in o.items():
        if w.search(r+' '+' '.join(v)): print(r,*v,sep=' | ')
