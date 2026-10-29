"""Terrain-only analysis previews and metrics from pinned DLVA V8; no CK3 pixels."""
from pathlib import Path
import csv
import json
import sys
from collections import Counter
import hashlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
TASK = ROOT.parent
sys.path.insert(0,str(TASK.parent/'americas-region-map/.python-deps'))
from scipy import ndimage as ndi

BASE = TASK/'source-v8/ascendance-geography-factions-v8/data/world/maps/base'
FONT = 'C:/Windows/Fonts/arial.ttf'
FONT_BOLD = 'C:/Windows/Fonts/arialbd.ttf'

def rgbcode(a):
    return a[...,0].astype('uint32')*65536+a[...,1].astype('uint32')*256+a[...,2]

def stats(height, gray, land, flat, ground, features, box):
    x0,y0,x1,y1=box
    sl=np.s_[y0:y1,x0:x1]
    m=land[sl]
    hs=height[sl][m]
    colors,counts=np.unique(ground[sl][m],axis=0,return_counts=True)
    fc,fn=np.unique(features[sl][m],axis=0,return_counts=True)
    bins=[('0',hs==0),('1-5',(hs>=1)&(hs<=5)),('6-20',(hs>=6)&(hs<=20)),('21-40',(hs>=21)&(hs<=40)),('41-75',(hs>=41)&(hs<=75)),('76+',(hs>=76))]
    return {
        'bbox_top_left':box,'land_tiles':int(m.sum()),
        'grayscale_land_centres':int(gray[sl][m].sum()),
        'height_R_quantiles_0_25_50_75_90_99_100':np.percentile(hs,[0,25,50,75,90,99,100]).tolist(),
        'height_R_bins_tiles':{k:int(b.sum()) for k,b in bins},
        'flat_3x3_land_centres':int(flat[sl][m].sum()),
        'flat_3x3_percent_of_land':round(float(flat[sl][m].mean()*100),3),
        'exact_ground_RGB_counts':{','.join(map(str,c)):int(n) for c,n in zip(colors,counts)},
        'exact_feature_RGB_counts_on_land':{','.join(map(str,c)):int(n) for c,n in zip(fc,fn)},
    }

def main():
    cat=json.loads((TASK/'audit/region-catalog.json').read_text(encoding='utf-8'))
    source={n:np.asarray(Image.open(BASE/n)) for n in ['map_regions.tga','map_features.tga','map_heights.tga','map_ground_types.tga']}
    reg=source['map_regions.tga'];h,w=reg.shape[:2]
    assert source['map_heights.tga'].shape[:2]==(2*h+1,2*w+1)
    assert source['map_ground_types.tga'].shape[:2]==(2*h+1,2*w+1)
    height_rgb=source['map_heights.tga'][1::2,1::2]
    ground=source['map_ground_types.tga'][1::2,1::2]
    features=source['map_features.tga']
    assert features.shape==reg.shape
    codes=rgbcode(reg)
    land=codes!=0x298ce9
    height=height_rgb[...,0].astype('float32')
    gray=np.all(height_rgb==height_rgb[...,:1],axis=2)
    range3=ndi.maximum_filter(height,size=3)-ndi.minimum_filter(height,size=3)
    interior=ndi.minimum_filter(land.astype('uint8'),size=3).astype(bool)
    flat=(range3==0)&interior&gray
    boxes={'world':[0,0,w,h],'central_europe':[2020,320,2245,525],'africa':[1820,610,2640,1450]}
    result={
        'source_layers_unchanged':True,'ck3_pixels_used':False,
        'grid_contract':{'regions_features':[w,h],'heights_ground':[2*w+1,2*h+1],'cell_centre_sampling':'array[1::2,1::2], image row0 at north/top','no_resize_before_sampling':True},
        'height_semantics':'Stored land relief is grayscale intensity; blue-only pixels encode water depths. R intensity is used for relative land relief only, never metres. descr_terrain height limits are engine settings, not a validation against physical elevation.',
        'flat_definition':'3x3 height-R maximum equals minimum, all nine pixels land, centre grayscale. Flat does not mean uninhabitable, a scaffold or a political boundary.',
        'raw_bins_have_no_habitat_or_impassability_interpretation':True,
        'areas':{k:stats(height,gray,land,flat,ground,features,b) for k,b in boxes.items()},
        'input_sha256':{n:hashlib.sha256((BASE/n).read_bytes()).hexdigest() for n in source},
        'large_constant_patches':[]
    }
    for value in np.unique(height[flat]):
        labels,n=ndi.label(flat&(height==value))
        sizes=np.bincount(labels.ravel());sizes[0]=0
        for key in np.where(sizes>=500)[0]:
            ys,xs=np.where(labels==key)
            result['large_constant_patches'].append({'height_R':int(value),'interior_tiles':int(sizes[key]),'bbox_top_left':[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)]})
    result['large_constant_patches'].sort(key=lambda x:x['interior_tiles'],reverse=True)
    # Inspect the exact inherited north/south African data join; do not mistake it
    # for an escarpment or a historic river frontier.
    seam_y=954;xa,xb=1820,2640
    continuous=land[seam_y-1,xa:xb]&land[seam_y,xa:xb]
    jump=np.abs(height[seam_y,xa:xb]-height[seam_y-1,xa:xb])[continuous]
    rows=[]
    for y in range(801,1052):
        pairs=land[y-1,xa:xb]&land[y,xa:xb]
        if pairs.any():
            rows.append({'row_y_top_left':y,'mean_absolute_height_R_jump':round(float(np.abs(height[y,xa:xb]-height[y-1,xa:xb])[pairs].mean()),5)})
    drainage=(features[...,0]==0)&(features[...,2]==255)
    result['africa_source_join']={
        'row_y_top_left':seam_y,'x_window_top_left':[xa,xb],
        'continuous_land_pairs':int(continuous.sum()),
        'mean_absolute_height_R_jump':float(jump.mean()),
        'median_absolute_height_R_jump':float(np.median(jump)),
        'pairs_with_jump_at_least_10':int((jump>=10).sum()),
        'strongest_row_jumps_801_1051':sorted(rows,key=lambda x:x['mean_absolute_height_R_jump'],reverse=True)[:8],
        'blue_cyan_features_below_join_to_y1449':int(drainage[seam_y:1450,xa:xb].sum()),
        'last_blue_cyan_feature_row_in_africa_window':int(np.where(drainage[610:1450,xa:xb])[0].max()+610),
        'interpretation':'The exact horizontal join is a source-layer discontinuity; do not use it as a ridge, watershed or political frontier. Southern added land has relief but no blue/cyan source drainage network in this window.'
    }
    # Metrics are measured only on original region RGB pixels, excluding black/white markers.
    metrics=[]
    for r in cat:
        if not r['bbox_top_left']:
            continue
        x0,y0,x1,y1=map(int,r['bbox_top_left'].split(','));sl=np.s_[y0:y1,x0:x1]
        cr=np.array(list(map(int,r['rgb'].split(','))))
        m=np.all(reg[sl]==cr,axis=2)
        a=height[sl][m]
        metrics.append({'region':r['region'],'settlement':r['settlement'],'owner':r['owner'],'pixels':int(m.sum()),'height_R_min':int(a.min()),'height_R_max':int(a.max()),'height_R_median':float(np.median(a)),'height_R_p90':float(np.percentile(a,90)),'flat_3x3_land_percent':round(float(flat[sl][m].mean()*100),3),'blue_cyan_feature_pixels':int((((features[sl][...,0]==0)&(features[sl][...,2]==255))&m).sum())})
    with (ROOT/'v8-region-morphology.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(metrics[0]));writer.writeheader();writer.writerows(metrics)
    # Hypsometric preview in raw intensity units; background water is uniform.
    stops=np.array([0,5,15,35,60,90,136],dtype='float32')
    colors=np.array([[190,215,155],[170,200,140],[205,205,145],[200,175,125],[170,145,120],[185,180,165],[245,245,240]],dtype='float32')
    terrain=np.stack([np.interp(height,stops,colors[:,i]) for i in range(3)],axis=-1)
    dy,dx=np.gradient(height)
    normal=np.stack([-dx,-dy,np.full_like(height,3)],axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    light=np.array([-.5,-.5,.70710678])
    illumination=np.clip(np.sum(normal*light,axis=2),0,1)
    terrain*=.72+.4*illumination[...,None]
    terrain[~land]=[157,202,224]
    terrain=np.clip(terrain,0,255).astype('uint8')
    terrain[drainage]=[25,105,205]
    # A second view overlays source region borders. It is never an engine raster.
    edge=np.zeros((h,w),bool)
    edge[1:]|=codes[1:]!=codes[:-1];edge[:,1:]|=codes[:,1:]!=codes[:,:-1]
    edge &= land
    terrain_borders=terrain.copy();terrain_borders[edge]=(terrain_borders[edge]*.58).astype('uint8')
    source_labels={r['settlement']:r for r in cat}
    wanted=['Trier','Strasbourg','Stuttgart','Passau','Wurzburg','Mainz','Frankfurt','Vienna','Prague','Erfurt','Hanover','Bremen','Hamburg','Cairo','Alexandria','Tunis','Tripoli','Fez','Marrakesh','Jerusalem','Naples','Rome','Genoa','Venice','Milan','Groningen']
    for name,box in boxes.items():
        x0,y0,x1,y1=box
        scale=1 if name=='world' else (4 if name=='central_europe' else 1.4)
        resized=(round((x1-x0)*scale),round((y1-y0)*scale))
        panels=[]
        for image,label in [(terrain,'Relative relief + source drainage'),(terrain_borders,'Relief + original region boundaries')]:
            panel=Image.fromarray(image).crop(box).resize(resized,Image.Resampling.NEAREST)
            d=ImageDraw.Draw(panel)
            if name!='world':
                for place in wanted:
                    r=source_labels.get(place)
                    if not r:
                        continue
                    points=json.loads(r['city_xy_game'])
                    if not points:
                        continue
                    x,gy=points[0];y=h-1-gy
                    if x0<=x<x1 and y0<=y<y1:
                        px,py=(x-x0)*scale,(y-y0)*scale
                        d.ellipse((px-2,py-2,px+2,py+2),fill='black',outline='white')
                        d.text((px+4,py+2),place,font=ImageFont.truetype(FONT,12),fill='white',stroke_width=1,stroke_fill='black')
            panels.append(panel)
        # World uses one readable overall panel; regional views compare boundaries side by side.
        if name=='world':
            panels=panels[:1]
        margin=18;header=76;footer=45
        canvas=Image.new('RGB',(sum(p.width for p in panels)+margin*(len(panels)+1),resized[1]+header+footer),(244,243,237))
        d=ImageDraw.Draw(canvas)
        title={'world':'DLVA V8: relative relief and drainage','central_europe':'DLVA V8: Central Europe morphology reference','africa':'DLVA V8: Africa morphology reference'}[name]
        d.text((margin,10),title,font=ImageFont.truetype(FONT_BOLD,22),fill=(30,40,45))
        d.text((margin,40),'ANALYSIS PREVIEW | source V8 pixels | stored height intensities, not metres | original borders retained',font=ImageFont.truetype(FONT,14),fill=(65,65,65))
        offset=margin
        for i,p in enumerate(panels):
            canvas.paste(p,(offset,header))
            d.text((offset,header+resized[1]+8),['Relief + blue/cyan drainage features','Same terrain + source region edges'][i],font=ImageFont.truetype(FONT,14),fill=(40,40,40))
            offset+=p.width+margin
        canvas.save(ROOT/f'v8-{name}-morphology-preview.png')
    (ROOT/'v8-morphology-audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'areas':{k:{z:v for z,v in x.items() if not z.startswith('exact_')} for k,x in result['areas'].items()},'large_constant_patches':result['large_constant_patches'][:15]},indent=2))

if __name__=='__main__':
    main()
