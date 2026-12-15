"""Render every BB 4.36 faction logo (big + small) to bbstyle/bb_all.png and dump PNGs to bbstyle/bb/."""
import sys,os,re
from PIL import Image, ImageDraw
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'emblems15_extract.py')).read()
ns={"__file__":os.path.abspath("tools/emblems15_extract.py")};exec(src.split("rep={}")[0].replace("OUT=sys.argv[1];os.makedirs(OUT,exist_ok=True)","OUT=None"),ns)  # sd(), page(), paths
BB=ns['BB'];sd=ns['sd'];page=ns['page']
s=sd(BB+'/ui/strategy.sd.xml');h=sd(BB+'/ui/shared.sd.xml')
keys=sorted(k[13:] for k in s if k.startswith('FACTION_LOGO_'))
os.makedirs('bbstyle/bb',exist_ok=True)
W=Image.new('RGBA',(8*110,((len(keys)+7)//8)*130),(70,60,50,255));d=ImageDraw.Draw(W)
for i,k in enumerate(keys):
    t=s['FACTION_LOGO_'+k];big=page(BB,t[0]).crop((t[1],t[2],t[1]+t[3],t[2]+t[4]));big.save('bbstyle/bb/%s_big.png'%k)
    x,y=(i%8)*110,(i//8)*130;W.alpha_composite(big,(x+4,y+4))
    u=h.get('SMALL_FACTION_LOGO_'+k)
    if u: sm=page(BB,u[0]).crop((u[1],u[2],u[1]+u[3],u[2]+u[4]));sm.save('bbstyle/bb/%s_small.png'%k);W.alpha_composite(sm,(x+76,y+4))
    d.text((x+4,y+112),'%s %dx%d'%(k[:12],t[3],t[4]),fill='white')
W.save('bbstyle/bb_all.png');print(len(keys))
