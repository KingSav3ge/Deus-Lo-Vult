"""Read-only stronger-platform apron experiment on frozen Alpine samples."""
from pathlib import Path
import argparse
import sys,json,heapq
import numpy as np
from scipy import ndimage as ndi
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--source',type=Path,required=True);parser.add_argument('--terrain-control',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args();ROOT=args.source.resolve();sys.path.insert(0,str(ROOT/'regional-maps/old-world-physical-sequence'));import sequence as s
c=s.c;c.metadata(ROOT);control=args.terrain_control.resolve();control_manifest=json.loads((control/'CANDIDATE.json').read_text());assert c.sha(control/'CANDIDATE.json')=='369da970353c5065e6ec6751d2d6f94654b5b931cc4726ae56ed2d97cc6dc417';assert all(c.sha(control/c.BASE/n)==r['after_sha256'] for n,r in control_manifest['maps'].items());assert c.sha(control/c.BASE/'map_regions.tga')==c.sha(ROOT/c.BASE/'map_regions.tga');spec=json.loads((s.V1/'inputs/sources.json').read_text());cfg=json.loads((s.V1/'inputs/projection.json').read_text())
with np.load(s.V1/'inputs/alps-dem.npz',allow_pickle=False) as d:box=d['box'].tolist();coarse,fine,check=(d[k] for k in ['z5','z7','z8'])
x1,y1,x2,y2=box;source=c.rgb(ROOT/c.BASE/'map_heights.tga')[y1:y2,x1:x2];parent=c.rgb(control/c.BASE/'map_heights.tga')[y1:y2,x1:x2];parent_h,land=c.decode(parent,-3122.256,9511.272);baseline_h,_=c.decode(source,-3122.256,9511.272);regions=c.rgb(control/c.BASE/'map_regions.tga');protected=c.protection(regions,land,box);lon,lat=c.coordinates(cfg,box);old_weight=c.weights(lon,lat,land,protected,spec['geographic_scope_degrees'],spec['geographic_apron_degrees']);old_raw=coarse+old_weight*(fine-coarse);old_grey=np.clip(np.rint(old_raw.astype('float64')*255/9511.272),1,255).astype('uint8');old_model=c.roughness(old_raw[1::2,1::2],land[1::2,1::2]);parent_r=c.rgb(control/c.BASE/'map_roughness.tga')[y1:y2,x1:x2];foot=np.zeros(land.shape,bool);foot[1360-y1:1363-y1,6016-x1:6019-x1]=True;study_box=[6004,1348,6031,1375];sx1,sy1,sx2,sy2=study_box;review=np.zeros(land.shape,bool);review[sy1-y1:sy2-y1,sx1-x1:sx2-x1]=True

def platform_step(h,diagonal=False):
 values=[]
 for yy,xx in zip(*np.where(foot)):
  for dx,dy in ([(1,0),(-1,0),(0,1),(0,-1)]+([(1,1),(-1,1),(1,-1),(-1,-1)] if diagonal else [])):
   qx,qy=xx+dx,yy+dy
   if not foot[qy,qx]:values.append((abs(float(h[qy,qx])-float(h[yy,xx])),[int(xx+x1),int(yy+y1)],[int(qx+x1),int(qy+y1)]))
 return max(values)
def edge_max(h,mask):
 a=np.abs(np.diff(h.astype('float64'),axis=0));b=np.abs(np.diff(h.astype('float64'),axis=1));return max(float(a[(mask[1:]|mask[:-1])].max(initial=0)),float(b[(mask[:,1:]|mask[:,:-1])].max(initial=0)))
def minimax(h):
 z=h[sy1-y1:sy2-y1,sx1-x1:sx2-x1];valid=land[sy1-y1:sy2-y1,sx1-x1:sx2-x1];starts=[(x+6016-sx1,y+1360-sy1) for y in range(3) for x in range(3)];best={p:0. for p in starts};queue=[(0.,p) for p in starts];heapq.heapify(queue)
 while queue:
  score,p=heapq.heappop(queue)
  if best[p]!=score:continue
  x,y=p
  if x in [0,z.shape[1]-1] or y in [0,z.shape[0]-1]:return score
  for qx,qy in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
   if 0<=qx<z.shape[1] and 0<=qy<z.shape[0] and valid[qy,qx]:
    value=max(score,abs(float(z[qy,qx])-float(z[y,x])))
    if value<best.get((qx,qy),float('inf')):best[qx,qy]=value;heapq.heappush(queue,(value,(qx,qy)))
 return None
rows=[]
for extra,feather in [(0,2),(0,3),(0,4),(1,2),(1,3),(1,4),(2,4),(2,6)]:
 fixed=ndi.binary_dilation(foot,structure=np.ones((3,3),bool),iterations=extra) if extra else foot
 distance=ndi.distance_transform_edt(~fixed);weight=np.minimum(old_weight,np.clip(distance/feather,0,1).astype('float32'));affected=weight<old_weight;raw=coarse+weight*(fine-coarse);grey=np.clip(np.rint(raw.astype('float64')*255/9511.272),1,255).astype('uint8');after=parent.copy();after[affected]=grey[affected,None];h,new_land=c.decode(after,-3122.256,9511.272);change=np.any(after!=parent,axis=2);rough_affected=ndi.binary_dilation(affected,iterations=6)&(old_weight>0);rough=c.roughness(raw[1::2,1::2],land[1::2,1::2]);match_height=bool(np.all(old_grey[affected,None]==parent[affected]));match_rough=bool(np.all(old_model[rough_affected,None]==parent_r[rough_affected]));diff=after[...,0].astype('int16')-parent[...,0].astype('int16');err_before=np.abs(parent_h[change].astype('float64')-check[change]);err_after=np.abs(h[change].astype('float64')-check[change]);row={'extra_fixed_platform_bands':extra,'outside_feather_physical_nodes':feather,'changed_height_nodes':int(change.sum()),'changed_roughness_nodes':int(np.any(rough[rough_affected,None]!=parent_r[rough_affected],axis=1).sum()),'original_height_recipe_reproduces_affected_parent':match_height,'original_roughness_recipe_reproduces_affected_parent':match_rough,'all_existing_platform_and_water_nodes_exact':bool(np.array_equal(after[protected|~land],parent[protected|~land])),'land_mask_exact':bool(np.array_equal(land,new_land)),'outside_fixed_review_box_exact':not bool((change&~review).any()),'maximum_cardinal_step_from_original_platform':platform_step(h),'maximum_eight_neighbour_step_from_original_platform':platform_step(h,True),'maximum_edge_over_whole_fixed_review_box_metres':edge_max(h,review),'height_only_best_escape_bottleneck_metres':minimax(h),'heldout_same_provider_changed_nodes_MAE_before_after_metres':[float(err_before.mean()),float(err_after.mean())] if len(err_before) else [],'height_change_quantum_min_max':[int(diff[change].min()),int(diff[change].max())] if change.any() else []};rows.append(row)
result={'kind':'READ_ONLY_STRONGER_PLATFORM_GUARD_EXPERIMENT','control_manifest_sha256':c.sha(control/'CANDIDATE.json'),'physical_platform_box_half_open':[6016,1360,6019,1363],'fixed_review_box_half_open':study_box,'baseline':{'maximum_cardinal_platform_step':platform_step(baseline_h),'maximum_eight_neighbour_platform_step':platform_step(baseline_h,True),'whole_review_box_maximum_edge_metres':edge_max(baseline_h,review),'height_only_best_escape_bottleneck_metres':minimax(baseline_h)},'control':{'maximum_cardinal_platform_step':platform_step(parent_h),'maximum_eight_neighbour_platform_step':platform_step(parent_h,True),'whole_review_box_maximum_edge_metres':edge_max(parent_h,review),'height_only_best_escape_bottleneck_metres':minimax(parent_h)},'stronger_guard_variants':rows,'selection_for_application':None,'native_files_modified':False,'native_runtime_tested':False,'interpretation':'Raw blend uses only original coarse and fine source values. Stronger footprint/apron never weakens existing protection. Height-edge/escape calculations are physical-node diagnostics, not actual game movement or native threshold certification. Held-out same-provider errors are reported as a tradeoff, not used to fit heights.'}
out=args.output.resolve();out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
