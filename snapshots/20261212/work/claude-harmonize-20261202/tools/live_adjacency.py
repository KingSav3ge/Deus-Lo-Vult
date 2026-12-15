"""Live region adjacency, owners, tile counts and settlement levels. usage: live_adjacency.py LIVE_DATA OUT.json"""
import sys,re,json,collections,numpy as np
D,OUT=sys.argv[1:3];B='/world/maps/base/';C='/world/maps/campaign/imperial_campaign/'
def rd(p):
    b=open(p,'rb').read();w=b[12]|b[13]<<8;h=b[14]|b[15]<<8;a=np.frombuffer(b,np.uint8,offset=18+b[0],count=w*h*3).reshape(h,w,3)
    return (a[...,2].astype(np.int32)<<16)|(a[...,1].astype(np.int32)<<8)|a[...,0]
k=rd(D+B+'map_regions.tga')
t=open(D+B+'descr_regions.txt',encoding='latin-1').read().split('\n');inv={}
for i,l in enumerate(t):
    m=re.fullmatch(r'\s*(\d+)\s+(\d+)\s+(\d+)\s*\r?',l)
    if m:
        j=i-1
        while t[j].startswith(('\t',' ')):j-=1
        inv[(int(m.group(1))<<16)|(int(m.group(2))<<8)|int(m.group(3))]=t[j].strip()
st=open(D+C+'descr_strat.txt',encoding='latin-1').read()
own={};lvl={};fac=None
for m in re.finditer(r'^faction\s+(\w+)|^settlement\b[^{]*\{(.*?)^\}',st,re.M|re.S):
    if m.group(1): fac=m.group(1);continue
    r=re.search(r'^\s*region\s+(\S+)',m.group(2),re.M).group(1);own[r]=fac;lv=re.search(r'^\s*level\s+(\S+)',m.group(2),re.M);lvl[r]=lv.group(1) if lv else 'village'
adj=collections.defaultdict(collections.Counter)
for a,b in ((k[:,:-1],k[:,1:]),(k[:-1,:],k[1:,:])):
    m=(a!=b);pa=a[m];pb=b[m]
    for x,y in zip(pa.tolist(),pb.tolist()):
        if x in inv and y in inv: adj[inv[x]][inv[y]]+=1;adj[inv[y]][inv[x]]+=1
u,c=np.unique(k,return_counts=True);tiles={inv[int(a)]:int(b) for a,b in zip(u,c) if int(a) in inv}
json.dump({'owner':own,'level':lvl,'tiles':tiles,'adj':{r:dict(v) for r,v in adj.items()}},open(OUT,'w'))
print(len(own),'settled',len(adj))
