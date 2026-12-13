import sys,re,glob,collections
sys.path.insert(0,'tools'); import metropolis_survey as m
E=open(m.M+r'\export_descr_buildings.txt',encoding='latin-1').read().splitlines()
F=lambda s:re.sub(r'factions \{([^}]*)\}',lambda x:'F{'+x[1][:110]+'}',s.strip())
for i,l in enumerate(E,1):
    if i>10 and re.search(r'hidden_resource (america|desert)\b',l): print(i,F(l)[:330])
B=m.M+r'\world\maps\base'
raw=open(B+r'\descr_regions.txt',encoding='latin-1').read()
rs=m.regions(B+r'\descr_regions.txt'); nm=m.names(); st=m.strat(glob.glob(m.M+r'\world\maps\campaign\imperial_campaign\descr_strat.txt')[0])
# colour per region
col={}; cur=None
for l in raw.splitlines():
    l=l.split(';')[0].rstrip()
    if l and not l[0].isspace(): cur=l.strip()
    x=re.fullmatch(r'\s+(\d+)\s+(\d+)\s+(\d+)',l)
    if x and cur not in col: col[cur]=tuple(map(int,x.groups()))
from PIL import Image; import numpy as np
im=np.array(Image.open(B+r'\map_regions.tga').convert('RGB')); print('map',im.shape)
key=(im[...,0].astype(int)<<16)|(im[...,1].astype(int)<<8)|im[...,2]
g=np.array(Image.open(B+r'\map_ground_types.tga').convert('RGB')); c=np.array(Image.open(B+r'\map_climates.tga').convert('RGB')); print('ground',g.shape,'clim',c.shape)
H,W=key.shape; yy,xx=np.mgrid[0:H,0:W]
u,inv=np.unique(key,return_inverse=True); inv=inv.ravel(); n=np.bincount(inv); cx=np.bincount(inv,xx.ravel())/n; cy=np.bincount(inv,yy.ravel())/n
idx={int(k):i for i,k in enumerate(u)}
def samp(a): return a[(yy*2+1).clip(0,a.shape[0]-1),(xx*2+1).clip(0,a.shape[1]-1)]
out=open('tag-survey.csv','w',encoding='utf-8'); out.write('region,name,tags,owner,x,y_top,px\n')
for r,cn,t in rs:
    r_,g_,b_=col[r]; i=idx.get((r_<<16)|(g_<<8)|b_)
    out.write('%s,%s,%s,%s,%s\n'%(r,(nm.get(cn) or cn).replace(',',' '),t.replace(',',' '),st.get(r,{}).get('fac'),('%d,%d,%d'%(cx[i],cy[i],n[i])) if i is not None else ',,0'))
out.close()
cl=samp(c); ck=(cl[...,0].astype(int)<<16)|(cl[...,1].astype(int)<<8)|cl[...,2]
print('climate colours',[(hex(a),b) for a,b in collections.Counter(ck.ravel().tolist()).most_common(14)])
