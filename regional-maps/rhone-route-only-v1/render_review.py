"""Plot real native feature excerpts and unchanged-terrain profile comparison."""
import json
from pathlib import Path
import struct

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
delivery=HERE/'delivery'
report=json.loads((delivery/'CONSUMER-VALIDATION.json').read_text(encoding='utf-8'))
source=np.asarray(Image.open(ROOT/'data/world/maps/base/map_features.tga').convert('RGB'))
candidate=np.asarray(Image.open(delivery/'candidate/map_features.tga').convert('RGB'))
refs={}
for name,path in [('Swiss',ROOT/'regional-maps/old-world-feature-v1/increments/F03-two-reference-rhone/inputs/projected-reference.npz'),
                  ('Natural Earth',ROOT/'regional-maps/old-world-feature-v1/inputs/projected-reference.npz')]:
    with np.load(path,allow_pickle=False) as z:arr=z['region_centre_microtiles'].astype(float)/1e6
    refs[name]=np.stack([arr[:-1],arr[1:]],axis=1) if arr.ndim==2 else arr
hgt=ROOT/'data/world/maps/base/map_heights.hgt'
with hgt.open('rb') as f:w,h=struct.unpack('<II',f.read(8))
height=np.memmap(hgt,mode='r',dtype='<f4',offset=8,shape=(h,w))[::-1][1::2,1::2]
x0,y0,x1,y1=2963,682,2996,700
fig,axes=plt.subplots(1,2,figsize=(14,5))
for ax,title,arr in zip(axes,['Current main c8881a3','Four-pixel route-only candidate'],[source,candidate]):
    ax.imshow(arr[y0:y1,x0:x1],extent=(x0-.5,x1-.5,y1-.5,y0-.5),interpolation='nearest')
    for name,color in [('Swiss','#ffad43'),('Natural Earth','#ef5dff')]:
        ax.add_collection(LineCollection(refs[name],colors=color,linewidths=1,alpha=.85,label=name))
    old=report['terrain_profile_before' if ax is axes[0] else 'terrain_profile_after']['image_xy']
    for x,y in [(2971,691),(2972,692),(2970,692),(2971,693)]:ax.scatter(x,y,s=75,facecolors='none',edgecolors='white',linewidths=1)
    ax.set_title(title);ax.set_xlim(x0-.5,x1-.5);ax.set_ylim(y1-.5,y0-.5)
    ax.set_xlabel('Native image x');ax.set_ylabel('Native image y (downward)');ax.legend(loc='upper right',fontsize=8)
fig.suptitle('Actual native feature excerpts — white rings identify the four changed cells',fontsize=14)
fig.text(.5,.02,'Complete frozen Swiss/NE selections shown separately; no terrain, coast, marker or region edit. Modern reference geometry is not a medieval channel reconstruction.',ha='center',fontsize=9)
fig.subplots_adjust(top=.84,bottom=.14,wspace=.15);fig.savefig(delivery/'RHONE-BEFORE-AFTER.png',dpi=160)

fig,axes=plt.subplots(1,3,figsize=(16,5),gridspec_kw={'width_ratios':[1,1,1.25]})
for ax,title,key in zip(axes[:2],['Source route','Candidate route'],['terrain_profile_before','terrain_profile_after']):
    ax.imshow(height[y0:y1,x0:x1],extent=(x0-.5,x1-.5,y1-.5,y0-.5),interpolation='nearest',cmap='terrain',vmin=0,vmax=3000)
    path=np.array(report[key]['image_xy']);ax.plot(path[:,0],path[:,1],'-o',color='#004ad4',markersize=3,linewidth=1.5)
    ax.add_collection(LineCollection(refs['Swiss'],colors='#ae0000',linewidths=1,alpha=.9))
    ax.scatter([2974],[693],s=70,marker='x',c='black')
    ax.set_xlim(x0-.5,x1-.5);ax.set_ylim(y1-.5,y0-.5);ax.set_title(title+' on unchanged heights')
    ax.set_xlabel('Native image x');ax.set_ylabel('Native image y')
for key,color,label in [('terrain_profile_before','#777777','Current .6'),('terrain_profile_after','#004ad4','Route-only')]:
    p=report[key];axes[2].plot(p['centre_height_m'],'-o',color=color,markersize=3,label=label)
axes[2].set_xlabel('Node order from fixed white source (35 nodes)');axes[2].set_ylabel('Signed HGT centre height (m)');axes[2].legend()
axes[2].set_title('Rise 4848.88 -> 4438.59 m\nMaximum positive step remains 783.28 m')
fig.suptitle('Source-only terrain diagnostics — inherited Rhône height inconsistency remains held',fontsize=14)
fig.text(.5,.02,'Red: modern Swiss curve. X: higher node of unchanged 783.28 -> 1566.56 m edge, 3.803 km from that curve. No native flow/navigation claim.',ha='center',fontsize=10)
fig.subplots_adjust(top=.81,bottom=.15,wspace=.3);fig.savefig(delivery/'RHONE-TERRAIN-PROFILE.png',dpi=150)
