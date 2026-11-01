"""Scientific figures from actual candidate bytes and independently rebuilt references."""
import json
from pathlib import Path
import struct

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np

from qualify_candidate import decode,references

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DELIVERY=HERE/'delivery'
r=json.loads((DELIVERY/'CONSUMER-VALIDATION.json').read_text(encoding='utf-8'))
refs,_,_=references(ROOT)
source=decode(ROOT/'data/world/maps/base/map_features.tga')
candidate=decode(DELIVERY/'candidate/map_features.tga')
fig,axes=plt.subplots(2,2,figsize=(13,10))
for row,box in enumerate([(2993,663,3012,687),(3002,670,3010,677)]):
 x0,y0,x1,y1=box
 for col,(title,image) in enumerate([('Frozen Main .7 / 4cac494',source),('Separate two-pixel candidate',candidate)]):
  ax=axes[row,col];ax.imshow(image[y0:y1,x0:x1],extent=(x0-.5,x1-.5,y1-.5,y0-.5),interpolation='nearest')
  for name,color in [('Swiss','#ffad43'),('NaturalEarth','#ef5dff')]:
   ax.add_collection(LineCollection(np.asarray(refs[name])/1e6,colors=color,linewidths=1.2,label=name))
  ax.scatter([3005,3006],[674,673],facecolors='none',edgecolors='white',s=120,linewidths=1.4)
  ax.set_xlim(x0-.5,x1-.5);ax.set_ylim(y1-.5,y0-.5);ax.set_title(title+(' — context' if row==0 else ' — corner'))
  ax.set_xlabel('Native image x');ax.set_ylabel('Native image y (downward)');ax.legend(fontsize=8,loc='lower right')
fig.suptitle('Alpine Rhine: preserve the component, improve agreement with both modern references',fontsize=15)
fig.text(.5,.025,'White rings: remove blue [3005,674], add blue [3006,673]. Exactly two pixels / two blue-channel bytes; no terrain, coast, marker or region edit.',ha='center',fontsize=9)
fig.subplots_adjust(top=.91,bottom=.09,hspace=.28,wspace=.20)
fig.savefig(DELIVERY/'RHINE-BEFORE-AFTER.png',dpi=150);plt.close(fig)

hgt=ROOT/'data/world/maps/base/map_heights.hgt'
with hgt.open('rb') as f:w,h=struct.unpack('<II',f.read(8))
height=np.memmap(hgt,mode='r',dtype='<f4',offset=8,shape=(h,w))[::-1][1::2,1::2]
fig,axes=plt.subplots(1,3,figsize=(16,5),gridspec_kw={'width_ratios':[1,1,1.4]})
x0,y0,x1,y1=2993,663,3012,687
for ax,title,key in zip(axes[:2],['Source route','Candidate route'],['terrain_profile_before','terrain_profile_after']):
 ax.imshow(height[y0:y1,x0:x1],extent=(x0-.5,x1-.5,y1-.5,y0-.5),interpolation='nearest',cmap='terrain',vmin=0,vmax=3500)
 path=np.array(r[key]['image_xy']);ax.plot(path[:,0],path[:,1],'-o',color='#004ad4',markersize=3,linewidth=1.4)
 ax.add_collection(LineCollection(np.asarray(refs['Swiss'])/1e6,colors='#a50000',linewidths=.9))
 ax.set_xlim(x0-.5,x1-.5);ax.set_ylim(y1-.5,y0-.5);ax.set_title(title+' on unchanged HGT')
 ax.set_xlabel('Native image x');ax.set_ylabel('Native image y')
for key,color,label in [('terrain_profile_before','#777777','Frozen .7 source'),('terrain_profile_after','#004ad4','Route-only')]:
 axes[2].plot(r[key]['centre_height_m'],'-o',color=color,markersize=3,label=label)
axes[2].set_xlabel('Node order from fixed white anchor (35 nodes)');axes[2].set_ylabel('Signed HGT source height (m)');axes[2].legend()
axes[2].set_title('Accumulated rise 1939.55 → 1715.76 m\nMaximum positive step remains 522.19 m')
fig.suptitle('Static unchanged-terrain profile — geography fidelity gates are separate from this metric',fontsize=14)
fig.text(.5,.02,'Red: frozen modern Swiss geometry. Engine vertical/fractal transforms and river-mesh sampling are unverified; no native flow, navigation or gameplay claim.',ha='center',fontsize=9)
fig.subplots_adjust(top=.81,bottom=.15,wspace=.32);fig.savefig(DELIVERY/'RHINE-TERRAIN-PROFILE.png',dpi=150);plt.close(fig)
