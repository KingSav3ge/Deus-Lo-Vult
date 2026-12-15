import sys, re, numpy as np
def tga(p):
    b=open(p,'rb').read(); w,h=np.frombuffer(b[12:16],'<u2')
    a=np.frombuffer(b,np.uint8,offset=18+b[0],count=int(w)*int(h)*3).reshape(int(h),int(w),3)
    return (a[...,2].astype(np.int32)<<16)|(a[...,1].astype(np.int32)<<8)|a[...,0]
txt=open(sys.argv[1],encoding='latin-1').read()
regs={}; cur=None
for raw in txt.splitlines():
    l=raw.split(';')[0]
    if not l.strip(): continue
    if not l[0].isspace(): cur=l.strip(); continue
    m=re.match(r'^(\d+)\s+(\d+)\s+(\d+)$',l.strip())
    if m and cur and cur not in regs: regs[cur]=(int(m[1])<<16)|(int(m[2])<<8)|int(m[3])
for p in sys.argv[2:]:
    a=tga(p); u=set(np.unique(a).tolist())
    orph=[n for n,c in regs.items() if c not in u]
    print(p[-60:], 'entries',len(regs),'orphans',len(orph)); open('orphans_'+str(len(u))+'.txt','w').write('\n'.join(orph))
