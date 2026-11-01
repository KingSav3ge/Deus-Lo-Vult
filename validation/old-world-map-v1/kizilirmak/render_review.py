"""Optional actual raster review, using existing Pillow/NumPy/pyproj only."""
import io
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image,ImageDraw
from pyproj import Proj

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools'))
from verify_kizilirmak_increment import inspect


def render():
    here=Path(__file__).resolve().parent;result,parent=inspect(ROOT,full_sources=False)
    box=(3452,780,3536,853);x0,y0,x1,y1=box;scale=9
    old=np.asarray(Image.open(io.BytesIO(parent)).convert('RGB'))
    actual=np.asarray(Image.open(ROOT/'data/world/maps/base/map_features.tga').convert('RGB'))
    regions=np.asarray(Image.open(ROOT/'data/world/maps/base/map_regions.tga').convert('RGB'))
    hgt=np.memmap(ROOT/'data/world/maps/base/map_heights.hgt',mode='r',dtype='<f4',offset=8,shape=(4081,8161))[::-1]
    heights=np.asarray(hgt[2*y0+1:2*y1:2,2*x0+1:2*x1:2],float)
    base=np.repeat(np.uint8(np.clip(heights/2200,0,1)*190+35)[...,None],3,axis=2)
    base[np.all(regions[y0:y1,x0:x1]==[41,140,233],axis=2)]=[20,45,80]
    W,H=(x1-x0)*scale,(y1-y0)*scale;canvas=Image.new('RGB',(2*W,H+85),'white');draw=ImageDraw.Draw(canvas)
    f=json.loads((here/'inputs/FROZEN-KIZILIRMAK-FEATURE.json').read_text(encoding='utf-8'));ll=np.array(f['geometry']['coordinates'][0]);proj=Proj('+proj=robin +lon_0=-60 +R=6371008.8 +units=m +over');e,n=proj(ll[:,0],ll[:,1]);xy=np.column_stack(((e+9669491.515379231)/5146.083829366276-.5,(8491941.965677958-n)/5146.083829366276-.5))
    for col,(name,a) in enumerate([('Qualified84c: no river representation',old),('Actual candidate: blue/cyan/white native pixels',actual)]):
        rgb=base.copy();crop=a[y0:y1,x0:x1];mask=np.any(crop!=0,axis=2);rgb[mask]=crop[mask];canvas.paste(Image.fromarray(rgb).resize((W,H),Image.Resampling.NEAREST),(col*W,35));draw.text((col*W+8,9),name,fill='black')
        for x,y in xy[::2]:
            px=(x-x0+.5)*scale+col*W;py=(y-y0+.5)*scale+35;draw.ellipse((px-1,py-1,px+1,py+1),fill='orange')
        markers=np.all(regions[y0:y1,x0:x1]==0,axis=2)|np.all(regions[y0:y1,x0:x1]==255,axis=2)
        for y,x in np.argwhere(markers):
            px=(x+.5)*scale+col*W;py=(y+.5)*scale+35;draw.ellipse((px-4,py-4,px+4,py+4),outline='red',width=2)
    draw.text((8,H+47),'Orange: full frozen River reference; red circles: unchanged town/port markers. Same height/land/coast in both panels.',fill='black')
    draw.text((8,H+64),'201-cell simple river;12 generic crossing opportunities/20cyan pixels; no dated bridge, engine or physical-flow certification.',fill='black')
    out=here/'evidence/KIZILIRMAK-BEFORE-AFTER.png';canvas.save(out);return out


if __name__=='__main__':print(render())
