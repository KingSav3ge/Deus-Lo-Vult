"""Pull the 15 original faction emblems (sources-reuse faction-art.csv) out of their sources as PNG:
<id>_big.png (FACTION_LOGO, strat page) and <id>_small.png (SMALL_FACTION_LOGO, shared page).
Sprite sources where the source ui has the sprite; otherwise cut from the fe48/symbol128 picture."""
import os,sys,glob
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'rosters_b4'));from sdparse import xml
from PIL import Image
import re
def sd(p):
    t=open(p,encoding='latin-1').read()
    if 'left=' not in t:
        out={};page=None
        for l in t.splitlines():
            m=re.search(r'<page file="([^"]+)"',l)
            if m: page=m.group(1).lower()
            m=re.search(r'<sprite name="([^"]+)" x="\s*(\d+)\s*" y="\s*(\d+)\s*" w="\s*(\d+)\s*" h="\s*(\d+)\s*"',l)
            if m: out[m.group(1)]=(page,)+tuple(map(int,m.groups()[1:]))
        return out
    pages=re.findall(r'<page file="([^"]+)"',t); out={}
    for m in re.finditer(r'<sprite [^>]*name="([^"]+)"[^>]*page="(\d+)"[^>]*left="(\d+)"[^>]*right="(\d+)"[^>]*top="(\d+)"[^>]*bottom="(\d+)"',t):
        n,pg,l,r,tp,b=m.groups(); out[n]=(pages[int(pg)].lower(),int(l),int(tp),int(r)-int(l),int(b)-int(tp))
    return out
S='C:/Users/ian_c/Documents/DLVA/Sources';R='C:/Users/ian_c/Documents/DLVA/Medieval 2 Total War Modding/ROCSS_om/data'
BB=S+'/DLVBB4.36/DLVBB4.6/data';DLV=S+'/DLV 6.0/DLV 6.0/data';PK='D:/DLVA-pack-extract-20261205'
LIVE='C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data'
SPEC={  # id: (ui root with sprites, sprite key) or ('img', picture)
 'hejaz':(BB,'HEDJAZ'),'norway':(BB,'NORWAY'),'spain':(BB,'SPAIN'),'russia':(BB,'RUSSIA'),'moscow':(BB,'RUSSIA'),
 'timurids':(R,'TIMURIDS'),'aragon':(R,'ARAGON'),'kalmar_union':(R,'KALMAR_UNION'),'bulgaria':(R,'BULGARIA'),'cumans':(R,'CUMANS'),
 'khwarezm':(R,'KWAREZM'),'bohemia':(R,'BOHEMIA'),
 'ilkhanate':('img',R+'/menu/symbols/fe_buttons_48/symbol48_kwarezm.tga'),
 'wales':('img',PK+'/british_isles/mods/british_isles/data/menu/symbols/fe_buttons_48/symbol48_wales.tga'),
 'barons_alliance':('img',PK+'/british_isles/mods/british_isles/data/menu/symbols/fe_buttons_48/symbol48_barons_alliance.tga'),
}
OUT=sys.argv[1];os.makedirs(OUT,exist_ok=True)
def page(root,pg):
    for d in [root+'/ui']+glob.glob(root+'/ui/*/interface')+glob.glob(root+'/ui/*'):
        if os.path.isdir(d):
            for n in os.listdir(d):
                if n.lower()==pg: return Image.open(d+'/'+n).convert('RGBA')
    raise FileNotFoundError(pg)
def fit(im,w,h):
    bb=im.getbbox(); im=im.crop(bb) if bb else im; im.thumbnail((w,h),Image.LANCZOS)
    c=Image.new('RGBA',(w,h),(0,0,0,0)); c.alpha_composite(im,((w-im.width)//2,(h-im.height)//2)); return c
rep={}
for f,(a,b) in SPEC.items():
    if a=='img':
        im=Image.open(b).convert('RGBA'); big=fit(im,68,76); small=fit(im,32,32); src=b
    else:
        s=sd(a+'/ui/strategy.sd.xml')['FACTION_LOGO_'+b]; big=page(a,s[0]).crop((s[1],s[2],s[1]+s[3],s[2]+s[4]))
        h=sd(a+'/ui/shared.sd.xml').get('SMALL_FACTION_LOGO_'+b)
        small=page(a,h[0]).crop((h[1],h[2],h[1]+h[3],h[2]+h[4])) if h else fit(big,32,32); src=a+' '+b
    big.save(f'{OUT}/{f}_big.png'); small.save(f'{OUT}/{f}_small.png'); rep[f]=(src,big.size,small.size)
for k,v in rep.items(): print(k,v)
