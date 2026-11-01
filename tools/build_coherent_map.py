"""Cold-build the b3 Taif and approved Bolu/Tios region corrections together."""
import argparse
import hashlib
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

import build_bolu_district as bolu
import build_european_feature_increment as european
import build_kizilirmak_increment as kizilirmak
from verify_old_world_map import labels, edges, BASELINE, FOLDER, sha


def rewrite_crosswalk(raw,areas,port_change=False):
    text=raw
    for region,(old,new) in areas.items():
        pat=rb'("region": "'+region.encode()+rb'"[\s\S]*?"candidate_tiles": )'+str(old).encode()+rb'\b'
        text,n=re.subn(pat,lambda m:m[1]+str(new).encode(),text)
        if n!=1:raise ValueError('Expected one exact baseline area '+region)
    if port_change:
        old=b'[\r\n      [\r\n        3417,\r\n        1249\r\n      ]\r\n    ]'
        for region,before,after in [('Eregli_Province',old,b'[]'),('Tios_Province',b'[]',old)]:
            pat=rb'("region": "'+region.encode()+rb'"[\s\S]*?"ports_game_xy": )'+re.escape(before)
            text,n=re.subn(pat,lambda m:m[1]+after,text)
            if n!=1:raise ValueError('Expected one baseline port association '+region)
    return text


def build(root,output):
    if output.exists():raise ValueError('Cold output must be NEW')
    if output.resolve().is_relative_to((root/'data').resolve()):raise ValueError('No outputs in active data')
    snapshot=root/FOLDER/'baseline';source=snapshot/'map_regions.tga'
    if sha(source)!='ec1166297a0bfce02a06cc3ee2e87040a3c9e6274e8d7a2685f025664d23ec9c':
        raise ValueError('Exact qualified b3 region bytes required; no stacking')
    if sha(snapshot/'CURRENT-BUILD.json')!='b8875279a25830ad074cbc473159124587c6ab9b59ed28f388520e3b784bba4c' or sha(snapshot/'CURRENT-REGION-CROSSWALK.json')!='45edac643488fe285635e8daad9bc2ff973ec703118eb74412883d9d5c8813fe':
        raise ValueError('Exact b3 metadata snapshots required')
    build=json.loads((snapshot/'CURRENT-BUILD.json').read_text(encoding='utf-8'))
    for name in ['map_heights.hgt','map_heights.tga','map_ground_types.tga','map_roughness.tga']:
        path=root/'data/world/maps/base'/name;expected=build['native_data']['world/maps/base/'+name]
        if path.stat().st_size!=expected['bytes'] or sha(path)!=expected['sha256']:
            raise ValueError('Exact b3 physical input required: '+name)
    rows=json.loads((snapshot/'CURRENT-REGION-CROSSWALK.json').read_text(encoding='utf-8'))
    before=np.array(Image.open(source).convert('RGB'));after=before.copy();old_labels=labels(before,rows)
    marker=np.all(before==0,axis=2)|np.all(before==255,axis=2)
    water=np.all(before==[41,140,233],axis=2)
    if sha(snapshot/'map_features.tga')!=european.SOURCE_SHA:raise ValueError('Exact b3 feature snapshot required')
    feature=np.asarray(Image.open(snapshot/'map_features.tga').convert('RGB'))
    barrier=np.asarray(Image.open(root/'validation/world-redraw-v3/physical-barrier-mask.png').convert('L'))!=0
    protection=ndi.maximum_filter(marker,size=3)|ndi.maximum_filter(np.any(feature!=0,axis=2),size=3)|ndi.maximum_filter(water,size=5)|barrier
    comp,n=ndi.label(old_labels==430);sat=(comp>0)&(comp!=comp[1239,3738])
    if n!=2 or int(sat.sum())!=1902 or np.any(sat&protection):raise ValueError('Unexpected Taif source topology')
    after[sat]=rows[920]['rgb']
    proposed,controls,model_delta,coastal=bolu.district(root,before,rows,protection)
    x0,y0,x1,y1=bolu.BOX;view=after[y0:y1,x0:x1]
    for r in rows:
        mask=(proposed==r['index'])&~marker[y0:y1,x0:x1]
        view[mask]=r['rgb']
    # Individually reviewed inland artifacts. These are editing-district
    # decisions, not a global connected-component cleanup or historical border.
    for donor,recipient,expected,city in [(1662,1674,686,(3440,355)),(418,799,39,(3613,880))]:
        cc,n=ndi.label(old_labels==donor);cx,cy=city
        detached=(cc>0)&(cc!=cc[cy,cx])
        if n!=2 or int(detached.sum())!=expected or np.any(detached&protection):
            raise ValueError('Unexpected reviewed inland component '+str(donor))
        if not np.any(ndi.binary_dilation(detached)&(old_labels==recipient)):
            raise ValueError('Recipient must already adjoin detached body')
        after[detached]=rows[recipient-1]['rgb']
    areas={'Taif_Province':(5782,3880),'Inapha_Province':(6097,7999),
           'Eregli_Province':(2061,1553),'Bithynium_Province':(77,431),'Tios_Province':(120,274),
           'DLVA8_EA_Northern_Russia_10_Region':(2846,2160),'DLVA8_EA_Northern_Russia_22_Region':(3013,3699),
           'Nusaybin_Province':(196,157),'Antiochia_Arabis_Province':(345,384)}
    cw=rewrite_crosswalk((snapshot/'CURRENT-REGION-CROSSWALK.json').read_bytes(),areas,True)
    new_rows=json.loads(cw);new_labels=labels(after,new_rows)
    changed=np.any(before!=after,axis=2);yy,xx=np.where(changed)
    old_edges,new_edges=edges(old_labels),edges(new_labels)
    output.mkdir(parents=True);Image.fromarray(after).save(output/'map_regions.tga',compression=None)
    Image.fromarray(after).save(output/'map_regions.native.png');(output/'CURRENT-REGION-CROSSWALK.json').write_bytes(cw)
    pairs={}
    for a,b in np.unique(np.column_stack((old_labels[changed],new_labels[changed])),axis=0):
        pairs[f'{a}->{b}']=int(((old_labels==a)&(new_labels==b)&changed).sum())
    receipt={'baseline_commit':BASELINE,'before_sha256':sha(source),'after_sha256':sha(output/'map_regions.tga'),
             'stages':['Taif_inland_satellite','Bolu_terrain_district_and_approved_Tios_fixture','Mezen_Vym_editing_body','Nusaybin_footplain_strip'],
             'changed_pixels':int(changed.sum()),'pairs':pairs,'area_changes':{k:list(v) for k,v in areas.items()},
             'port_association':{'image_xy':[3417,790],'game_xy':[3417,1249],'before_id':347,'after_id':822,
                                 'coordinates_or_pixel_moved':False,'historical_site_final':False,
                                 'authorization':'Ian: Use provisional Tios association (Recommended); call_e12b62e207ec4110b3e542ddd7843487'},
             'adjacency_added':[list(p) for p in sorted(new_edges-old_edges)],
             'adjacency_removed':[list(p) for p in sorted(old_edges-new_edges)],
             'pixels':[{'image_xy':[int(x),int(y)],'before_RGB':before[y,x].tolist(),'after_RGB':after[y,x].tolist()} for y,x in zip(yy,xx)],
             'source25':'REQUIRED_NOT_WAIVED','editor_opened':False,'native_gameplay_tested':False}
    (output/'COHERENT-REGION-CORRECTIONS.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    model={'box':list(bolu.BOX),'controls':controls,'terrain_model_cells':int(model_delta.sum()),
           'coastal_body_including_port':int(coastal.sum()),'edge_weight':'geodesic km*(1+(absolute height step/400m)^2+mean native roughness/47)',
           'fitted_radius_area_compactness_target':False,'provisional_fixture_locations_not_historical_anchors':True}
    (output/'BOLU-MODEL.json').write_text(json.dumps(model,indent=2)+'\n',encoding='utf-8')
    european.build(snapshot/'map_features.tga',output/'map_features.tga',output/'EUROPEAN-FEATURE-CORRECTION.json')
    kizilirmak.apply(root,output/'map_features.tga',output/'KIZILIRMAK-CORRECTION.json')
    return {k:v for k,v in receipt.items() if k!='pixels'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();print(json.dumps(build(a.root.resolve(),a.output.resolve()),indent=2))
