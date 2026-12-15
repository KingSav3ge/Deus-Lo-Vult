# Batch-4 logos: adds FACTION_LOGO_<ID>/SMALL_FACTION_LOGO_<ID> for 10 new ids to the live DLVA logo pages
# (hue-shifted placeholders of a regional logo, like batches 1-2). Grows the big page to 1024x1024 (it was full).
# usage: add_logos_b3.py <live data/ui> <southern_european/interface dir> <out dir>
import sys,os,re,colorsys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from sdparse import xml
from PIL import Image
UI,IF,OUT=sys.argv[1:4];os.makedirs(OUT,exist_ok=True)
SP,HP='stratpage_dlva_01.tga','sharedpage_dlva_01.tga'
bs=xml(UI+'/strategy.sd.xml');bh=xml(UI+'/shared.sd.xml')
old=Image.open(UI+'/'+SP).convert('RGBA');sp=Image.new('RGBA',(max(1024,old.width),max(1024,old.height)),(0,0,0,0));sp.alpha_composite(old,(0,0))
_h=Image.open(UI+'/'+HP).convert('RGBA');hp=Image.new('RGBA',(_h.width,max(_h.height,512)),(0,0,0,0));hp.alpha_composite(_h,(0,0))  # dormant: grow shared page if full
cache={}
def page(pg):
    if pg==SP.lower():return sp
    if pg==HP.lower():return hp
    if pg not in cache:
        f=next(n for n in os.listdir(IF) if n.lower()==pg);cache[pg]=Image.open(IF+'/'+f).convert('RGBA')
    return cache[pg]
def crop(t,k):pg,x,y,w,h=t[k];return page(pg).crop((x,y,x+w,y+h))
def hue(im,deg,sat=1.0):
    im=im.copy();px=im.load()
    for j in range(im.height):
        for i in range(im.width):
            r,g,b,a=px[i,j]
            if a==0:continue
            hh,ss,vv=colorsys.rgb_to_hsv(r/255,g/255,b/255)
            if ss<0.15:continue
            r2,g2,b2=colorsys.hsv_to_rgb((hh+deg/360)%1,min(1,ss*sat),vv);px[i,j]=(round(r2*255),round(g2*255),round(b2*255),a)
    return im
def cursor(t,pg,rowh):
    s=[v for v in t.values() if v[0]==pg.lower()];my=max(v[2] for v in s)
    return [max(v[1]+v[3] for v in s if v[2]==my)+2,my,rowh]
cur={'s':cursor(bs,SP,80),'h':cursor(bh,HP,36)}
def place(which,im):
    pg=sp if which=='s' else hp;p=cur[which]
    if p[0]+im.width>pg.width-2:p[0]=4;p[1]+=p[2]
    assert p[1]+im.height<=pg.height,which
    pg.alpha_composite(im,(p[0],p[1]));r=(p[0],p[1]);p[0]+=im.width+2;return r
GROUPS={('SPAIN','SPAIN'):['MEXICO','GRAN_COLOMBIA','CENTRAL_AMERICA','NEW_SPAIN','PERU','WEST_INDIES_COLONY','NEW_GRANADA'],('PORTUGAL','PORTUGAL'):['BRAZIL','BRAZIL_COLONY'],('ENGLAND','ENGLAND'):['USA','NORTH_AMERICA_COLONY'],('FRANCE','FRANCE'):['HAITI']}
add_s={};add_h={}
for src,ids in GROUPS.items():
    for k,i in enumerate(ids):
        deg=int(40+k*300/max(1,len(ids)))
        b=hue(crop(bs,'FACTION_LOGO_'+src[0]),deg);x,y=place('s',b);add_s['FACTION_LOGO_'+i]=(x,y,b.width,b.height)
        s=hue(crop(bh,'SMALL_FACTION_LOGO_'+src[1]),deg);x,y=place('h',s);add_h['SMALL_FACTION_LOGO_'+i]=(x,y,s.width,s.height)
def write(base,adds,pg,size,out):
    t=open(base,encoding='utf-8').read()
    m=re.search(r'<page file="%s" w="\d+" h="\d+">\n'%re.escape(pg),t);assert m
    lines=''.join('    <sprite name="%s" x="%d" y="%d" w="%d" h="%d" alpha="1"/>\n'%((k,)+v) for k,v in adds.items())
    t=t[:m.start()]+'  <page file="%s" w="%d" h="%d">\n'%(pg,size[0],size[1])+lines+t[m.end():]
    open(out,'w',encoding='utf-8',newline='').write(t)
write(UI+'/strategy.sd.xml',add_s,SP,sp.size,OUT+'/strategy.sd.xml');write(UI+'/shared.sd.xml',add_h,HP,hp.size,OUT+'/shared.sd.xml')
sp.save(OUT+'/'+SP);hp.save(OUT+'/'+HP);print(add_s,add_h)
