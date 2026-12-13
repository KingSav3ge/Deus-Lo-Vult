"""Live faction -> logo sprite map, render unique big logos to bbstyle/live_all.png and PNGs to bbstyle/live/."""
import os,re,json
from PIL import Image, ImageDraw
L='C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data'
def sd(p):
    t=open(p,encoding='utf-8').read();out={}
    for pm in re.finditer(r'<page file="([^"]+)"[^>]*>(.*?)</page>',t,re.S):
        for m in re.finditer(r'<sprite name="([^"]+)" x="\s*(\d+)\s*" y="\s*(\d+)\s*" w="\s*(\d+)\s*" h="\s*(\d+)\s*"',pm.group(2)):
            out[m.group(1)]=(pm.group(1),)+tuple(map(int,m.groups()[1:]))
    return out
s=sd(L+'/ui/strategy.sd.xml');h=sd(L+'/ui/shared.sd.xml')
cache={}
G=L.split('/mods/')[0]
def pagefile(pg,cul):
    for d in [L+'/ui/%s/interface'%cul,L+'/ui',G+'/data/ui/%s/interface'%cul,G+'/data/ui/southern_european/interface',G+'/data/ui']:
        if os.path.isdir(d):
            for n in os.listdir(d):
                if n.lower()==pg.lower(): return d+'/'+n
    raise FileNotFoundError(pg+' '+cul)
def crop(t,cul):
    f=pagefile(t[0],cul)
    if f not in cache: cache[f]=Image.open(f).convert('RGBA')
    return cache[f].crop((t[1],t[2],t[1]+t[3],t[2]+t[4]))
fac={};cur=None
for l in open(L+'/descr_sm_factions.txt',encoding='latin-1'):
    m=re.match(r'faction\s+([^\s,]+)',l)
    if m:cur=m.group(1)
    m=re.match(r'\s*culture\s+(\S+)',l)
    if m:fac.setdefault(cur,{})['culture']=m.group(1)
    m=re.match(r'\s*(logo_index|small_logo_index)\s+(\S+)',l)
    if m:fac.setdefault(cur,{})[m.group(1)]=m.group(2)
json.dump(fac,open('bbstyle/live_map.json','w'),indent=0)
ids=sorted(fac)
os.makedirs('bbstyle/live',exist_ok=True)
W=Image.new('RGBA',(14*80,((len(ids)+13)//14)*96),(70,60,50,255));d=ImageDraw.Draw(W);sizes=set()
for i,f in enumerate(ids):
    v=fac[f];im=crop(s[v['logo_index']],v['culture']);im.save('bbstyle/live/%s_big.png'%f);sizes.add(im.size)
    sm=crop(h[v['small_logo_index']],v['culture']);sm.save('bbstyle/live/%s_small.png'%f)
    x,y=(i%14)*80,(i//14)*96;W.alpha_composite(im,(x+2,y+2));d.text((x+2,y+82),f[:13],fill='white')
W.save('bbstyle/live_all.png');print(len(ids),'factions',sizes,len({v['logo_index'] for v in fac.values()}),'unique sprites')
