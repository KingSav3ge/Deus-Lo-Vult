"""Plot source-space bank transects and the rejected in-memory shortcut."""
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
r=json.loads((HERE/'evidence/FINAL-DIAGNOSIS.json').read_text(encoding='utf-8'))
with np.load(ROOT/'regional-maps/old-world-feature-v1/increments/F03-two-reference-rhone/inputs/projected-reference.npz',allow_pickle=False) as z:swiss=z['region_centre_microtiles'].astype(float)/1e6
hgt=ROOT/'data/world/maps/base/map_heights.hgt'
with hgt.open('rb') as f:w,h=struct.unpack('<II',f.read(8))
values=np.memmap(hgt,mode='r',dtype='<f4',offset=8,shape=(h,w))[::-1][1::2,1::2]
box=(2970,689,2979,698);x0,y0,x1,y1=box
fig,axes=plt.subplots(1,2,figsize=(13,6),gridspec_kw={'width_ratios':[1,1.4]})
axes[0].imshow(values[y0:y1,x0:x1],extent=(x0-.5,x1-.5,y1-.5,y0-.5),interpolation='nearest',cmap='terrain',vmin=0,vmax=2500)
axes[0].add_collection(LineCollection(swiss,colors='#fff442',linewidths=1.5))
for name,xy,label,offset in [('low',[2975,693],'783.28 native\n476.1 official',[2976,691]),
                           ('high',[2974,693],'1566.56 native\n1811.2 official',[2970,690]),
                           ('river',r['representative_samples'][2]['native_image_xy'],'1065.24 native-grid interpolation\n460.0 official',[2970,697])]:
    axes[0].scatter(*xy,marker='x',s=70,c='black')
    axes[0].annotate(label,xy,xytext=offset,color='black',fontsize=9,bbox=dict(fc='white',alpha=.9),
                     arrowprops=dict(arrowstyle='->',color='black'))
axes[0].set_xlim(x0-.5,x1-.5);axes[0].set_ylim(y1-.5,y0-.5)
axes[0].set_title('Unchanged HGT regional centres\nYellow: frozen modern Swiss river')
axes[0].set_xlabel('Native image x');axes[0].set_ylabel('Native image y')
tr=r['transects']['bank_normal_to_Swiss_curve'];dist=np.linspace(-1.25,1.25,len(tr['native_image_xy']))*r['registration']['regional_projected_step_m']/1000
axes[1].plot(dist,tr['native_HGT_grid_bilinear_m'],color='#b91c1c',lw=2,label='Current native HGT grid, bilinear diagnostic')
axes[1].plot(dist,tr['raw_provider_m']['5'],color='#777777',ls='--',label='Raw Terrarium z5')
axes[1].plot(dist,tr['raw_provider_m']['8'],color='#111111',lw=1.5,label='Raw Terrarium z8')
axes[1].plot(dist,tr['cached_grid_bilinear_m']['8'],color='#16803b',ls=':',lw=2,label='z8 sampled on native node grid, bilinear')
axes[1].scatter([0,3.8032700879],[460.,1811.2],s=70,marker='D',color='#2563eb',label='Official Swiss point-height queries')
axes[1].set_xlabel('Projected distance normal to frozen river curve (km)');axes[1].set_ylabel('Source-space elevation (m)')
axes[1].set_title('Valley/bank transect; native river sampling is unverified');axes[1].legend(fontsize=8)
fig.suptitle('Rhône residual: correct encoding, coarse-grid valley/bank alias',fontsize=16)
fig.text(.5,.02,'Official point responses are independent retrievals, not certified independent surveys or sub-metre datum alignment. No terrain was edited.',ha='center',fontsize=9)
fig.subplots_adjust(top=.85,bottom=.13,wspace=.3);fig.savefig(HERE/'evidence/BANK-TRANSECT.png',dpi=160)

source=np.asarray(Image.open(ROOT/'data/world/maps/base/map_features.tga').convert('RGB'));trial=source.copy()
trial[693,2974]=0;trial[694,2975]=[0,0,255]
fig,axes=plt.subplots(1,2,figsize=(12,5));box=(2969,689,2979,698);x0,y0,x1,y1=box
for ax,title,arr in zip(axes,['Current route','REJECTED virtual corner flip'],[source,trial]):
    ax.imshow(arr[y0:y1,x0:x1],extent=(x0-.5,x1-.5,y1-.5,y0-.5),interpolation='nearest')
    ax.add_collection(LineCollection(swiss,colors='#f5ac3f',linewidths=1))
    for item in r['geometry_corner_experiment']['full_source_reverse_coverage']['Swiss']['first_regressions']:
        x,y=np.asarray(item['sample_microtiles'])/1e6;ax.scatter(x,y,s=20,c='#ff4040')
    ax.set_xlim(x0-.5,x1-.5);ax.set_ylim(y1-.5,y0-.5);ax.set_title(title)
    ax.set_xlabel('Native image x');ax.set_ylabel('Native image y')
fig.suptitle('Shortcut improves the height metric but fails geography coverage',fontsize=15)
fig.text(.5,.025,'Maximum centre rise 783.28 -> 447.59 m; reverse samples worsen: Swiss 8, Natural Earth 22. No native raster was written or applied.',ha='center',fontsize=10)
fig.subplots_adjust(top=.84,bottom=.15,wspace=.2);fig.savefig(HERE/'evidence/REJECTED-SHORTCUT.png',dpi=160)
