"""Source/candidate comparison of the geography-only pilot."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from pyproj import Proj

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
delta=json.loads((HERE/'delivery/changes.json').read_text(encoding='utf-8'))
before=np.asarray(Image.open(ROOT/'data/world/maps/base/map_regions.tga').convert('RGB'))
after=np.asarray(Image.open(HERE/'delivery/candidate/map_regions.tga').convert('RGB'))
box=(3405,783,3445,823);x0,y0,x1,y1=box
fig,axes=plt.subplots(1,3,figsize=(15,5))
for ax,title,im in zip(axes,['Qualified baseline .5','Candidate: 64 land tiles reassigned','Exact changed pixels'],[before,after,after]):
    ax.imshow(im[y0:y1,x0:x1],extent=(x0-.5,x1-.5,y1-.5,y0-.5),interpolation='nearest')
    if ax is axes[2]:
        y,x=np.where(np.any(before!=after,axis=2))
        ax.scatter(x,y,s=12,c='white',marker='s',linewidths=0)
    core=delta['geographic_core_image_xy']
    ax.scatter([core[0]],[core[1]],marker='+',s=130,c='black',linewidths=4)
    ax.scatter([core[0]],[core[1]],marker='+',s=100,c='white',linewidths=1.6)
    for name,xy,textxy in [('Bithynium town',(3429,804),(3427,816)),('Eregli port',(3417,790),(3406,786))]:
        ax.scatter(*xy,s=50,facecolors='none',edgecolors='white',linewidths=1.5)
        ax.annotate(name,xy,xytext=textxy,fontsize=9,color='white',
                    bbox=dict(fc='#15232d',alpha=.85,pad=2),arrowprops=dict(arrowstyle='-',color='white'))
    ax.set_title(title)
    ax.set_xlim(x0-.5,x1-.5);ax.set_ylim(y1-.5,y0-.5)
    ax.set_xlabel('Native image x');ax.set_ylabel('Native image y (downward)')
fig.suptitle('Bithynion / Bolu core inclusion — geography-only review',fontsize=16,weight='bold')
fig.text(.5,.03,'White cross: Pleiades 844879 core. Bithynium 77 -> 141 tiles; Eregli 2061 -> 1997. All towns/ports fixed; no historical frontier certified.',ha='center',fontsize=10)
fig.subplots_adjust(top=.84,bottom=.16,wspace=.3)
fig.savefig(HERE/'delivery/BEFORE-AFTER.png',dpi=150)

# Keep the unresolved long town/port binding visible in the handoff.
fig,ax=plt.subplots(figsize=(8,8));box=(3395,772,3510,900);x0,y0,x1,y1=box
ax.imshow(after[y0:y1,x0:x1],extent=(x0-.5,x1-.5,y1-.5,y0-.5),interpolation='nearest')
for name,xy,textxy in [('Bithynium geographic core',delta['geographic_core_image_xy'],(3400,820)),
                       ('Eregli port: preserved',(3417,790),(3433,780)),
                       ('Eregli inland town: preserved',(3487,871),(3400,890))]:
    ax.annotate(name,xy,xytext=textxy,color='white',fontsize=10,bbox=dict(fc='#15232d',alpha=.9),
                arrowprops=dict(arrowstyle='->',color='white',lw=1.5))
ax.set_title('Wider Ereğli binding remains unresolved\nOnly the small Bithynium core correction is proposed')
ax.set_xlabel('Native image x');ax.set_ylabel('Native image y')
fig.tight_layout();fig.savefig(HERE/'delivery/UNRESOLVED-CONTEXT.png',dpi=140)
