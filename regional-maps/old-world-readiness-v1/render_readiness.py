"""Export source-derived coverage and Suez diagnostic figures; no native writes."""
from pathlib import Path
import argparse
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from pyproj import Proj
import audit_readiness as a

HERE=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--source',type=Path,required=True);parser.add_argument('--report-directory',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
ROOT=args.source.resolve();OUT=args.output.resolve();REPORT=args.report_directory.resolve()
if OUT.exists():raise ValueError('Preserve existing figures; output must be new')
OUT.mkdir(parents=True)
coverage=a.read(REPORT/'COVERAGE-INVENTORY.json');suez_report=a.read(REPORT/'SUEZ-DIAGNOSIS.json')
regions=a.rgb(ROOT/'data/world/maps/base/map_regions.tga');land=~np.all(regions==[41,140,233],axis=2)
reference=a.binary(ROOT/'validation/map-refinement-v1/reference-land-with-lakes.png')
channels=a.binary(ROOT/'validation/map-refinement-v1/gameplay-channel-water.png');suez=a.select_suez(channels)
virtual,restore=a.counterfactual(land,reference,suez)
config=a.read(ROOT/'regional-maps/old-world-physical-v1/inputs/projection.json');p=Proj(config['proj_string']);left,top=config['projected_top_left_edge'];res=config['metres_per_projected_pixel']
fig,ax=plt.subplots(figsize=(9,11));image=np.where(land[:,:,None],np.array([232,228,207]),np.array([161,203,231])).astype('uint8')
ax.imshow(image,origin='upper')
colors=['#bf2929','#854c00','#345fca','#a82ba8','#288227','#127c8d']
for row,color in zip(coverage['inactive_European_terrain_sample_boxes'],colors):
 x0,y0,x1,y1=row['geographic_lon_lat_box'];t=np.linspace(0,1,25)
 lon=np.r_[x0+(x1-x0)*t,np.full(25,x1),x1-(x1-x0)*t,np.full(25,x0),x0]
 lat=np.r_[np.full(25,y0),y0+(y1-y0)*t,np.full(25,y1),y1-(y1-y0)*t,y0]
 x,y=p(lon,lat);x,y=(x-left)/res-.5,(top-y)/res-.5
 ax.plot(x,y,'--',color=color,linewidth=1.4,label=row['area'])
ax.scatter([3500],[1015],s=120,facecolors='none',edgecolors='black',label='Suez source diagnostic')
ax.axvline(4079.5,color='#a51010',linewidth=2);ax.axhline(2039.5,color='#a51010',linewidth=2)
ax.set_xlim(2520,4080);ax.set_ylim(2040,0);ax.set_xlabel('Current native image x');ax.set_ylabel('Current native image y')
ax.set_title('Visible Old World: active coarse baseline, inactive European review boxes\nDashed boxes identify source inputs, not accepted geographic coverage',fontsize=12)
ax.legend(loc='lower left',fontsize=8)
ax.text(3230,1750,'North Africa / West Asia:\nno broad fine geographic qualification',fontsize=9,ha='center')
fig.text(.5,.02,'Actual source land mask. Red edges: approved frame crop. Much of eastern Asia and southern Africa is outside this frame.\nSix boxes are bounded modern DEM inputs on old614 control; J04 and all local route/region candidates remain inactive.',ha='center',fontsize=8)
fig.subplots_adjust(bottom=.09,top=.92);fig.savefig(OUT/'OLD-WORLD-COVERAGE.png',dpi=150);plt.close(fig)

fig,axes=plt.subplots(1,3,figsize=(16,6));x0,y0,x1,y1=3483,988,3523,1040
for ax,title,mask in zip(axes,['Underlying modern land/lake reference','ACTIVE .7:212-cell approved water passage','VIRTUAL ONLY:162 reference-land cells restored'],[reference,land,virtual]):
 im=np.where(mask[:,:,None],np.array([238,230,209]),np.array([95,165,219])).astype('uint8')
 ax.imshow(im[y0:y1,x0:x1],extent=[x0-.5,x1-.5,y1-.5,y0-.5],interpolation='nearest')
 ax.contour(suez[y0:y1,x0:x1],levels=[.5],colors=['#d36e00'],linewidths=1,extent=[x0-.5,x1-.5,y1-.5,y0-.5],origin='upper')
 if ax is axes[1]:
  pts=np.array(suez_report['approved_strategic_crossing']['image_xy']);ax.plot(pts[:,0],pts[:,1],'-o',color='#008900',linewidth=3,markersize=3)
 ax.set_xlim(x0-.5,x1-.5);ax.set_ylim(y1-.5,y0-.5);ax.set_xlabel('Native image x');ax.set_ylabel('Native image y');ax.set_title(title,fontsize=10)
fig.suptitle('Suez is an explicit gameplay exception: retain the passage and its six-cell static army crossing',fontsize=14)
fig.text(.5,.025,'Orange: inherited passage footprint. Active green crossing:2 dry bank cells +4 wet cells; this link alone joins the two source land components.\nVirtual restoration removes the local55-edge water route and violates the current water contract. It assigns no region IDs/terrain and is NOT a candidate. No engine behavior is certified.',ha='center',fontsize=9)
fig.subplots_adjust(top=.85,bottom=.16,wspace=.28);fig.savefig(OUT/'SUEZ-ACTIVE-REFERENCE-COUNTERFACTUAL.png',dpi=150);plt.close(fig)

# Concise reviewer table, generated from the same measured inventory.
lines=['# Old World coverage inventory','',f"Active baseline `{a.BASELINE}` (.7). Fresh13 base-map hashes/header frames; full391/encoding/static-topology results reused at their stated byte-equivalent pins. Board Done is not map readiness.",'','| Area | Bounds and layers | Evidence scope | Readiness implication |','| --- | --- | --- | --- |']
for r in coverage['coverage_rows']:
 lines.append('| '+r['area']+' | '+r['bounds']+'; '+r['layers']+' | Fresh: '+r['fresh']+'. Reused: '+r['reused']+' | '+r['gap']+' '+r['placement']+' |')
lines+=['','## Inactive European terrain inputs','','All six source boxes use old614 control, z5/z7/z8 in one provider hierarchy,0.5-degree apron. None is active on4cac. Rectangular input sample counts are not validated geographic-area counts.','','| Area | Longitude/latitude bounds | Source sample nodes |','| --- | --- | ---: |']
for r in coverage['inactive_European_terrain_sample_boxes']:
 lines.append('| '+r['area']+' | '+str(r['geographic_lon_lat_box'])+' | '+str(r['rectangular_source_sample_nodes'])+' |')
lines+=['','## Ranked gaps','','| Rank | Gap | Impact / evidence | Outcome or next requirement |','| --- | --- | --- | --- |']
for r in coverage['ranked_gaps']:
 lines.append('| '+str(r['rank'])+' | '+r['gap']+' | '+r['extent']+'; '+r['impact']+'. '+r['confidence']+' | '+r.get('action','Needs a separately bounded source investigation; no fault is assumed.')+' |')
(OUT/'COVERAGE-INVENTORY.md').write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
