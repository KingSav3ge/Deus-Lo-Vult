"""Read-only palette, region, marker and local-delta audit of the pinned V8 source."""
from pathlib import Path
import csv, hashlib, json, re, sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'americas-region-map/.python-deps'))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source-v8/ascendance-geography-factions-v8'
BASE=SOURCE/'data/world/maps/base'
CROSS=ndi.generate_binary_structure(2,1)

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1048576), b''): h.update(b)
    return h.hexdigest()

def read(path):
    b=Path(path).read_bytes()
    return b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig')

def defs(path):
    lines=[s.strip() for raw in read(path).splitlines() if (s:=raw.split(';')[0]).strip() and not re.match(r'(?i)^\s*legion\s*:',s)]
    rows=[];i=0
    while i<len(lines):
        record=lines[i:i+9]
        assert len(record)==9 and re.fullmatch(r'\d+\s+\d+\s+\d+',record[4]) and record[8].startswith('religions'), (i,record)
        rows.append(dict(region=record[0],settlement=record[1],creator=record[2],rebels=record[3],rgb=list(map(int,record[4].split())),resources=record[5],value=record[6],farming=record[7],religions=record[8],wasteland=record[1]=='wasteland'))
        i+=9
    return rows

def code(a): return (a[...,0].astype('uint32')<<16)|(a[...,1].astype('uint32')<<8)|a[...,2]
def rgbcode(c): return c[0]*65536+c[1]*256+c[2]
VOTE_ORDER=((1,0),(-1,0),(0,-1),(0,1),(1,-1),(-1,1),(1,1),(-1,-1))
def marker_votes(a, rows, value):
    """Older published editor diagnostic. ORDER is converted to image-top-left y."""
    codes=code(a);h,w=codes.shape;palette={rgbcode(r['rgb']):r['region'] for r in rows};out={};mixed=[]
    for y,x in sorted(np.argwhere(codes==value), key=lambda p:(-p[0],p[1])):
        votes={}
        for dx,dy in VOTE_ORDER:
            if 0<=x+dx<w and 0<=y+dy<h:
                rid=palette.get(int(codes[y+dy,x+dx]))
                if rid:votes[rid]=votes.get(rid,0)+1
        if votes:
            winner=max(votes,key=votes.get);out.setdefault(winner,[]).append([int(x),int(h-1-y)])
            if len(votes)>1:mixed.append(dict(xy_game=[int(x),int(h-1-y)],votes=votes,winner=winner))
    return out,mixed
def owners(path):
    txt='\n'.join(s.split(';')[0] for s in read(path).splitlines());out={}
    for block in re.split(r'(?m)^faction\s+',txt)[1:]:
        owner=block.split(',',1)[0].strip()
        for rid in re.findall(r'(?m)^\s*region\s+(\w+)',block):
            assert rid not in out,rid
            out[rid]=owner
    return out

def labels():
    out={}
    for name in ['expanded_geo.txt','imperial_campaign_regions_and_settlement_names.txt']:
        out.update(dict(re.findall(r'^\{([^}]+)\}\s*(.*?)\s*$', read(SOURCE/'data/text'/name), re.M)))
    return out

def writecsv(path,rows):
    with Path(path).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def run():
    out=ROOT/'audit';out.mkdir(exist_ok=True)
    rows=defs(BASE/'descr_regions.txt');a=np.array(Image.open(BASE/'map_regions.tga'));h,w=a.shape[:2];codes=code(a)
    palette={rgbcode(r['rgb']):r for r in rows};assert len(palette)==len(rows)==1801
    names=labels();own=owners(SOURCE/'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt')
    city,city_mixed=marker_votes(a,rows,0);ports,port_mixed=marker_votes(a,rows,16777215);ambiguous=[]
    for val,target in [(0,city),(16777215,ports)]:
        for y,x in np.argwhere(codes==val):
            ns={int(v) for v in codes[max(0,y-1):y+2,max(0,x-1):x+2].ravel() if int(v) in palette}
            if len(ns)!=1:ambiguous.append({'xy_top_left':[int(x),int(y)],'type':'city' if val==0 else 'port','neighbours':[palette[v]['region'] for v in ns]})
    catalog=[]
    for r in rows:
        m=codes==rgbcode(r['rgb']);ys,xs=np.where(m)
        if len(xs):
            box=[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)]
            lab,n=ndi.label(m[box[1]:box[3],box[0]:box[2]],CROSS);sizes=np.bincount(lab.ravel())[1:]
        else:box=[];n=0;sizes=np.array([])
        catalog.append(dict(region=r['region'],settlement=r['settlement'],label=names.get(r['region'],r['region']),settlement_label=names.get(r['settlement'],r['settlement']),rgb=','.join(map(str,r['rgb'])),owner=own.get(r['region'],''),wasteland=r['wasteland'],pixels=int(m.sum()),bbox_top_left=','.join(map(str,box)),components=n,substantial_components=int((sizes>=10).sum()),city_xy_game=json.dumps(city.get(r['region'],[])),port_xy_game=json.dumps(ports.get(r['region'],[]))))
    writecsv(out/'region-catalog.csv',catalog)
    (out/'region-catalog.json').write_text(json.dumps(catalog,indent=2)+'\n',encoding='utf-8')
    unique,counts=np.unique(codes,return_counts=True)
    unknown=[{'rgb':[(int(v)>>16)&255,(int(v)>>8)&255,int(v)&255],'pixels':int(n)} for v,n in zip(unique,counts) if v not in palette and v not in {0,16777215,0x298ce9}]
    result=dict(source_sha256=sha(BASE/'map_regions.tga'),dimensions=[w,h],definitions=len(rows),active_region_colours=sum(r['pixels']>0 for r in catalog),absent_definition_ids=[r['region'] for r in catalog if r['pixels']==0],wastelands=sum(r['wasteland'] for r in rows),normal_regions=sum(not r['wasteland'] for r in rows),cities=int((codes==0).sum()),ports=int((codes==16777215).sum()),owners=len(own),unknown_rgb=unknown,marker_reader='Older published editor eight-neighbour voting diagnostic; not an engine guarantee.',marker_reader_source='https://github.com/Jupiter-craft/RTW-M2TW-Campaign-Editor/blob/de4a0912689a63a0cdc4249735e566a847cd27ca/faction_tool/moddata.py#L265',strict_neighbourhood_quality_flags=ambiguous,city_voting_mixed=city_mixed,port_voting_mixed=port_mixed,active_normal_regions_without_voting_city=[r['region'] for r in catalog if not r['wasteland'] and r['pixels']>0 and r['region'] not in city],multiple_voting_city_regions={k:v for k,v in city.items() if len(v)!=1},source_active_data_sha256={p.relative_to(SOURCE/'data').as_posix():sha(p) for p in (SOURCE/'data').rglob('*') if p.is_file()})
    installed=Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\ascendance-geography-factions-v8')
    if installed.exists():
        delta={}
        for p in (SOURCE/'data').rglob('*'):
            if not p.is_file():continue
            q=installed/p.relative_to(SOURCE)
            if q.exists() and sha(q)!=sha(p):delta[p.relative_to(SOURCE).as_posix()]={'pinned_sha256':sha(p),'local_sha256':sha(q)}
        q=installed/'data/world/maps/base/map_regions.tga'
        if q.exists():
            b=np.array(Image.open(q))
            if a.shape==b.shape:
                changed=np.any(a!=b,axis=2)
                delta['map_pixel_delta']={'pixels':int(changed.sum()),'dimensions_equal':True,'source_regions_touched':[palette[v]['region'] for v in np.unique(codes[changed]) if v in palette]}
            else:delta['map_pixel_delta']={'dimensions_equal':False,'pinned_dimensions':[w,h],'local_dimensions':[int(b.shape[1]),int(b.shape[0])],'pixels':None,'comparison':'Not registered; no automatic crop or resampling allowed.'}
        result['installed_local_delta']=delta
    (out/'source-audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    # Numeric province IDs on region boundaries at native pixel scale for review.
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',10)
    for name,box in [('central-europe',[1920,280,2280,620]),('africa',[1820,820,2620,1450])]:
        im=Image.fromarray(a).crop(box).resize(((box[2]-box[0])*2,(box[3]-box[1])*2),Image.Resampling.NEAREST);d=ImageDraw.Draw(im)
        legend=[]
        for i,r in enumerate(catalog,1):
            pts=json.loads(r['city_xy_game'])
            if not pts:continue
            x,y=pts[0];y=h-1-y
            if box[0]<=x<box[2] and box[1]<=y<box[3]:
                d.text(((x-box[0])*2,(y-box[1])*2),str(i),font=font,fill='white',stroke_width=1,stroke_fill='black');legend.append(dict(index=i,**r))
        im.save(out/(name+'-indexed.png'));writecsv(out/(name+'-index.csv'),legend)
    print(json.dumps({k:len(v) if isinstance(v,(dict,list)) else v for k,v in result.items()},indent=2))

if __name__=='__main__':run()
