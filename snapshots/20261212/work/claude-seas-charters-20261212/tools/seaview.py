# python seaview.py FACTION...  -> out/sea-FACTION.png : black = unknown, blue = known sea, green = known land
import re,sys,numpy as np
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).parent)); import build_reveal as B
im=np.array(Image.open(B.MOD/'world/maps/base/map_regions.tga').convert('RGB')).astype(np.int64);H,W=im.shape[:2]
k=(im[:,:,0]<<16)|(im[:,:,1]<<8)|im[:,:,2]; sea=k==B.SEA
rgb={r['name']:r['rgb'] for r in B.parse_regions(B.MOD/'world/maps/base/descr_regions.txt')}
t=(Path(__file__).parent.parent/'out/reveal_block.txt').read_text(encoding='latin-1')
yy,xx=np.ogrid[-B.SEA_R:B.SEA_R+1,-B.SEA_R:B.SEA_R+1]; disc=(xx*xx+yy*yy)<=B.SEA_R**2
for f in sys.argv[1:]:
    b=re.search(r'if I_LocalFaction '+f+r'\n(.*?)end_if',t.replace('\r\n','\n'),re.S).group(1)
    land=np.isin(k,[rgb[n] for n in re.findall(r'reveal_region (\S+)',b)]); kn=np.zeros((H,W),bool)
    for x,y in re.findall(r'reveal_radius (\d+), (\d+)',b):
        x,y=int(x),H-1-int(y); R=B.SEA_R
        y0,y1,x0,x1=max(0,y-R),min(H,y+R+1),max(0,x-R),min(W,x+R+1)
        kn[y0:y1,x0:x1]|=disc[y0-y+R:y1-y+R,x0-x+R:x1-x+R]
    o=np.zeros((H,W,3),np.uint8); o[sea]=(8,8,30); o[~sea]=(45,40,35); o[land]=(90,130,70); o[kn&sea]=(70,120,200)
    Image.fromarray(o[150:1000,1300:2900]).save(Path(__file__).parent.parent/f'out/sea-{f}.png'); print(f,int((kn&sea).sum()))
