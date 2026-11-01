"""Optional Pillow map figures, no Matplotlib or native writes.

Figures are diagnostics of source rasters, not captures of native rendering.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont

import greenland_surface as g


def render(baseline,candidate,packet,output):
    baseline,candidate,packet,output=map(Path,(baseline,candidate,packet,output))
    if output.exists():raise ValueError('Figure output must be NEW')
    output.mkdir(parents=True)
    old=g.hgt(baseline/g.NATIVE/'map_heights.hgt');new=g.hgt(candidate/g.NATIVE/'map_heights.hgt');m=g.scope(baseline)
    font=ImageFont.load_default(size=16);small=ImageFont.load_default(size=13)
    stops=np.array([[40,92,66],[128,154,88],[179,163,115],[191,181,160],[245,246,246]],float)
    def color(a):
        t=np.clip(a/3500,0,1)*4;i=np.minimum(t.astype(int),3);f=(t-i)[...,None]
        rgb=(stops[i]*(1-f)+stops[i+1]*f).astype('u1');rgb[a<=0]=[27,64,90]
        return rgb
    canvas=Image.new('RGB',(1950,590),'#f1efe8');draw=ImageDraw.Draw(canvas)
    for index,(label,a) in enumerate([('Accepted Old World base / prior Greenland',old),('Candidate / Old World pixels unchanged',new)]):
        im=Image.fromarray(color(a[1::2,1::2])).resize((960,480),Image.Resampling.NEAREST)
        canvas.paste(im,(index*975,65));draw=ImageDraw.Draw(canvas);draw.text((index*975+12,15),label,fill='black',font=font)
        x0,y0,x1,y1=g.RB;draw.rectangle((index*975+x0*960/4080,65+y0*480/2040,index*975+x1*960/4080,65+y1*480/2040),outline=(220,75,55),width=2)
    draw.text((12,555),'Approved crop/projection; modern surface support at native resolution. Fixed 0..3500 m colours. No native rendering observed.',fill='black',font=small)
    canvas.save(output/'WORLD-BEFORE-AFTER.png')
    x0,y0,x1,y1=g.RB;w,h=x1-x0,y1-y0
    canvas=Image.new('RGB',(2*w+30,h+135),'#f1efe8');draw=ImageDraw.Draw(canvas)
    rows=g.read(candidate/'CURRENT-REGION-CROSSWALK.json')
    for index,(label,a) in enumerate([('Before: same native positive-node mask',old),('After: supported surface + existing platforms',new)]):
        rgb=color(a[2*y0+1:2*y1:2,2*x0+1:2*x1:2]);rgb[~m['region']]=[45,61,69]
        canvas.paste(Image.fromarray(rgb),(index*(w+30),70));draw=ImageDraw.Draw(canvas);draw.text((index*(w+30)+8,13),label,fill='black',font=font)
        for row in rows:
            if row['city_game_xy']:
                x,gy=row['city_game_xy'];y=2039-gy
                if m['mainland'][y,x]:
                    sx=index*(w+30)+x-x0;sy=70+y-y0;draw.ellipse((sx-2,sy-2,sx+2,sy+2),fill=(241,115,57),outline=(20,20,20))
    draw.text((8,h+84),'Same 0..3500 m colours. Grey context/islands unchanged; orange dots: 31 existing town coordinates.',fill='black',font=small)
    draw.text((8,h+104),'Native region box [1727,30,2419,424). Modern ice-surface plausibility, not exact medieval thickness.',fill='black',font=small)
    canvas.save(output/'GREENLAND-HEIGHT-BEFORE-AFTER.png')
    canvas=Image.new('RGB',(2*w+30,h+110),'#f1efe8');draw=ImageDraw.Draw(canvas)
    for index,(label,r) in enumerate([('Before roughness',baseline),('After roughness',candidate)]):
        a=g.tga(r/g.NATIVE/'map_roughness.tga')[2*y0:2*y1:2,2*x0:2*x1:2,0]
        # Cast BEFORE scaling; uint8*255 would wrap and produce a false dark map.
        rgb=np.repeat(np.rint(a.astype('float64')[...,None]*255/47).astype('u1'),3,2);rgb[~m['region']]=[35,55,70]
        canvas.paste(Image.fromarray(rgb),(index*(w+30),55));draw=ImageDraw.Draw(canvas);draw.text((index*(w+30)+8,14),label,fill='black',font=font)
    draw.text((8,h+72),'Relief index 0..47, not slope degrees. One displayed sample per region cell; full 2x raster verified numerically.',fill='black',font=small)
    canvas.save(output/'GREENLAND-ROUGHNESS-BEFORE-AFTER.png')
    g.write(output/'FIGURES.json',{'inputs':{'baseline_commit':g.BASELINE,'candidate_outputs':g.read(packet/'evidence/BUILD-REPORT.json')['outputs']},
                               'files':{p.name:g.identity(p) for p in output.glob('*.png')},'new_renders':True,
                               'encoded_PNG_identity_across_Pillow_versions_required':False,'native_render_observed':False})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['baseline','candidate','packet','output']:p.add_argument('--'+name,required=True,type=Path)
    a=p.parse_args();render(a.baseline,a.candidate,a.packet,a.output)
