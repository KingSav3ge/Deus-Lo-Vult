"""Optional Pillow-only review figures; never writes a native map."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont


def render(root,delivery,area,output):
    if output.exists() or output.resolve().is_relative_to((root/'data').resolve()):
        raise ValueError('Figures require a new directory outside active data')
    before=Image.open(root/'data/world/maps/base/map_regions.tga').convert('RGB')
    after=Image.open(delivery/'candidate/map_regions.tga').convert('RGB')
    ledger=json.loads((delivery/'changes.json').read_text(encoding='utf-8'))
    report=json.loads((area/'AREA-REPORT.json').read_text(encoding='utf-8'))
    font=ImageFont.load_default(size=18);small=ImageFont.load_default(size=14)
    output.mkdir(parents=True)
    box=(3405,783,3445,823);scale=10
    canvas=Image.new('RGB',(1280,560),'#f6f4ed');draw=ImageDraw.Draw(canvas)
    draw.text((20,12),'Bolu core: fresh cd25 source build; 64 cells / 192 native color bytes',fill='black',font=font)
    for i,(im,title) in enumerate([(before,'Current cd25'),(after,'Isolated candidate'),(after,'Exact changed cells in white')]):
        left=20+i*420;top=82
        patch=im.crop(box).resize((400,400),Image.Resampling.NEAREST);canvas.paste(patch,(left,top))
        draw.text((left,55),title,fill='black',font=small)
        def xy(point):return (left+(point[0]-box[0]+.5)*scale,top+(point[1]-box[1]+.5)*scale)
        if i==2:
            for p in ledger['pixels']:
                x,y=p['image_xy'];xx=left+(x-box[0])*scale;yy=top+(y-box[1])*scale
                draw.rectangle((xx,yy,xx+scale-1,yy+scale-1),fill='white')
        x,y=xy(ledger['geographic_core_image_xy']);draw.line((x-7,y,x+7,y),fill='black',width=5);draw.line((x,y-7,x,y+7),fill='black',width=5)
        draw.line((x-7,y,x+7,y),fill='white',width=1);draw.line((x,y-7,x,y+7),fill='white',width=1)
        for pt in [(3429,804),(3417,790)]:
            x,y=xy(pt);draw.ellipse((x-6,y-6,x+6,y+6),outline='white',width=2)
    draw.text((20,497),'Cross: Pleiades locality core. Circles: preserved town / port. 77->141 and 2061->1997 tiles.',fill='black',font=small)
    draw.text((20,520),'No historical frontier, town move, Eregli alias binding, river correction or engine access is certified.',fill='black',font=small)
    canvas.save(output/'BEFORE-AFTER.png')
    # Coarse source, finer modern reference and exact disagreement cells are
    # shown separately; neither score silently installs a new shoreline.
    box=(3408,786,3423,798);x0,y0,x1,y1=box;scale=24
    native=np.array(before.crop(box));water=np.all(native==[41,140,233],axis=2)
    fine=np.load(area/'land-fine-land.npy',allow_pickle=False)[y0-775:y1-775,x0-3398:x1-3398]
    canvas=Image.new('RGB',(1190,425),'#f6f4ed');draw=ImageDraw.Draw(canvas)
    draw.text((18,10),'Heraclea coast: eight provisional adjacent cells; no coast edit',fill='black',font=font)
    for i,(mask,title) in enumerate([(~water,'Current native land'),(fine,'Frozen NE10 fine land'),(fine!=(~water),'Disagreement cells')]):
        a=np.zeros((*mask.shape,3),dtype='uint8');a[:]=[179,210,232];a[mask]=[212,168,107] if i<2 else [210,50,50]
        im=Image.fromarray(a).resize((15*scale,12*scale),Image.Resampling.NEAREST);left=18+i*390
        canvas.paste(im,(left,70));draw.text((left,45),title,fill='black',font=small)
    draw.text((18,375),'Regional archived land mask equals native here. Fine NE10 is a separate modern, generalized context.',fill='black',font=small)
    canvas.save(output/'COARSE-FINE-SHORE.png')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['baseline-root','delivery','area','output']:p.add_argument('--'+n,required=True,type=Path)
    a=p.parse_args();render(a.baseline_root.resolve(),a.delivery.resolve(),a.area.resolve(),a.output.resolve())
