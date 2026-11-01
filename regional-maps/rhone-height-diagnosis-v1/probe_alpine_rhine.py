"""Read-only two-reference corner screen for a separate Old World gap."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import zipfile

import numpy as np
from PIL import Image
from pyproj import Proj
from scipy import ndimage as ndi

from diagnose import distances,geometry_path,reference_samples,require

HERE=Path(__file__).resolve().parent


def probe(root,acquisition,output):
    require(not output.exists(),'Preserve existing gap evidence')
    initial=json.loads((acquisition/'SELECTED.json').read_text(encoding='utf-8'));merged={}
    require(initial['acquisition_complete'] is True,'Incomplete raw acquisition')
    for i,name in enumerate(initial['receipt_paths']):
        receipt=json.loads((acquisition/name).read_text(encoding='utf-8'));raw=(acquisition/receipt['path']).read_bytes()
        require(len(raw)==receipt['bytes'] and hashlib.sha256(raw).hexdigest()==receipt['sha256'],'Rhine source response fingerprint')
        rows=json.loads(raw)['results'];require((i==len(initial['receipt_paths'])-1)==(len(rows)<200),'First exhausted source page')
        for f in rows:
            key=(f['layerBodId'],str(f['featureId']));require(key not in merged or merged[key]==f,'Changed duplicate feature')
            merged[key]=f
    # The source uses the Romansh label, not the absent German Vorderrhein label.
    selected=[f for f in merged.values() if f.get('properties',{}).get('name','').strip() in ['Rhein','Rein Anteriur']
              and f['properties'].get('hoc')=='Natural' and f['geometry']['type']=='LineString']
    require(bool(selected),'Exact Swiss provider-name selection empty')
    config=json.loads((root/'regional-maps/old-world-physical-v1/inputs/projection.json').read_text(encoding='utf-8'))
    projection=Proj(config['proj_string']);left,top=config['projected_top_left_edge'];resolution=config['metres_per_projected_pixel']
    def project(lines):
        out=[]
        for line in lines:
            a=np.asarray(line);x,y=projection(a[:,0],a[:,1]);points=np.rint(np.column_stack([(x-left)/resolution-.5,(top-y)/resolution-.5])*1e6).astype('int64')
            out.extend(np.stack([points[:-1],points[1:]],axis=1).tolist())
        return out
    swiss=project([f['geometry']['coordinates'] for f in selected])
    archive=root/'regional-maps/world-redraw-review/DLVA-world-redraw-method-and-audit-v3.zip'
    with zipfile.ZipFile(archive) as z:raw=z.read('sources/ne_10m_rivers_lake_centerlines.geojson')
    candidates=[f for f in json.loads(raw)['features'] if f['properties'].get('name')=='Rhein'
                and f['properties'].get('rivernum')==105 and f['properties'].get('featurecla')=='River']
    require(len(candidates)==1,'Natural Earth Alpine Rhein selector not unique')
    ne_feature=candidates[0];lines=ne_feature['geometry']['coordinates'];require(len(lines)==3,'Unexpected NE source line inventory')
    # Line0 is a separate lower/lake-outlet reach; preserve, identify and do not join it.
    ne=project([lines[1],lines[2]])
    refs={'Swiss':swiss,'NaturalEarth':ne};samples={name:reference_samples(s) for name,s in refs.items()}
    image=np.asarray(Image.open(root/'data/world/maps/base/map_features.tga').convert('RGB'))
    old=geometry_path(image,(2997,683),35)
    reverse={name:distances(p,old) for name,p in samples.items()}
    regions=np.asarray(Image.open(root/'data/world/maps/base/map_regions.tga').convert('RGB'))
    markers=np.all(regions==0,axis=2)|np.all(regions==255,axis=2)
    fixed=np.any(image!=0,axis=2)&~np.all(image==[0,0,255],axis=2)
    protection=ndi.maximum_filter(markers,size=3)|ndi.maximum_filter(fixed,size=3)|np.all(regions==[41,140,233],axis=2)
    with (root/'data/world/maps/base/map_heights.hgt').open('rb') as f:w,h=struct.unpack('<II',f.read(8))
    height=np.memmap(root/'data/world/maps/base/map_heights.hgt',mode='r',dtype='<f4',offset=8,shape=(h,w))[::-1]
    def profile(path):
        z=np.array([height[2*y+1,2*x+1] for x,y in path],dtype=float);d=np.diff(z)
        return {'maximum_positive_step_m':float(max(0,d.max())),'accumulated_positive_rise_m':float(np.maximum(d,0).sum())}
    trials=[]
    for i in range(1,len(old)-1):
        a,b,c=old[i-1:i+2]
        if a[0]==c[0] or a[1]==c[1]:continue
        q=(a[0]+c[0]-b[0],a[1]+c[1]-b[1])
        if image[b[1],b[0]].tolist()!=[0,0,255] or image[q[1],q[0]].tolist()!=[0,0,0]:continue
        trial={'remove_blue':list(b),'add_blue':list(q),'protected':bool(protection[q[1],q[0]])}
        if trial['protected']:trials.append(trial);continue
        after=image.copy();after[b[1],b[0]]=0;after[q[1],q[0]]=[0,0,255]
        try:path=geometry_path(after,(2997,683),35)
        except ValueError as e:trial['topology_rejected']=str(e);trials.append(trial);continue
        trial['reverse_coverage']={}
        for name,points in samples.items():
            actual=distances(points,path);before=reverse[name]
            trial['reverse_coverage'][name]={'samples':len(points),'regressed_samples':sum(b>a for a,b in zip(before,actual)),
                                             'sum_squared_gain':str(sum(before)-sum(actual))}
        trial['all_reverse_samples_nonworsening']=all(v['regressed_samples']==0 for v in trial['reverse_coverage'].values())
        trial['terrain_profile']=profile(path)
        trials.append(trial)
    result={'baseline_commit':'c8881a316448547b57436c8ca2e889a7af652ec4','scope':'SEPARATE Alpine Rhine positional-gap screen; no native edits',
            'Swiss_source_exact_names':['Rhein','Rein Anteriur'],'Swiss_name_resolution':'Provider has Rein Anteriur; original capture requested Vorderrhein and correctly retained0underthatlabel. Raw17pages remain complete; this explicit derived selection does not overwrite them.',
            'Swiss_selected_features':len(selected),'Swiss_segments':len(swiss),'NE_selector':{'name':'Rhein','rivernum':105,'featurecla':'River','line_indices':[1,2]},
            'NE_segments':len(ne),'white_source_anchor':[2997,683],'native_component_nodes':35,
            'source_profile':profile(old),'trials':trials,'native_files_modified':False,'native_tested':False,
            'selected_Swiss_features':selected,'selected_NE_feature':ne_feature,
            'source_limits':'Modern generalized curves; derived selection is spatial evidence, not a medieval frontier or a verified engine river model.'}
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    return {'Swiss_features':len(selected),'Swiss_segments':len(swiss),'NE_segments':len(ne),
            'corners_screened':len(trials),'geometry_promising':[t for t in trials if t.get('all_reverse_samples_nonworsening')],
            'source_profile':result['source_profile']}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True,type=Path)
    p.add_argument('--acquisition',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();print(json.dumps(probe(a.source.resolve(),a.acquisition.resolve(),a.output.resolve()),indent=2))
