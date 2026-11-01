"""Scientific figures in native registration; no resampling of source maps."""
import argparse
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from geo import EDGE,RES,INV,identity
from benchmark import write_json


def render(evidence):
    report=json.loads((evidence/'BENCHMARK.json').read_text(encoding='utf-8'))
    nodes=np.load(evidence/'nodes.npy',allow_pickle=False)
    nx0,ny0,nx1,ny1=report['bounds']['physical_envelope_half_open']
    shape=(ny1-ny0,nx1-nx0)
    ix,iy=nodes[:,0].astype(int)-nx0,nodes[:,1].astype(int)-ny0
    def grid(column):
        a=np.full(shape,np.nan);a[iy,ix]=nodes[:,column];return a
    native,cop=grid(4),grid(5)
    extent=(nx0/2-.75,(nx1-1)/2-.25,(ny1-1)/2-.25,ny0/2-.75)
    fig,axes=plt.subplots(2,3,figsize=(16,11),constrained_layout=True)
    plots=[(native,'Native signed HGT (source metres)','terrain',0,3600),
           (cop,'Copernicus GLO90 DSM (EGM2008 metres)','terrain',0,3600),
           (native-cop,'Native minus DSM; raw difference (m)','RdBu_r',-500,500),
           (grid(8)+2*grid(9)+4*grid(7),'Lake / shore / protected-platform masks','viridis',0,7),
           (grid(11),'Dry-terrain interpretation mask; all other samples retained','Greys',0,1)]
    for ax,(data,title,cmap,lo,hi) in zip(axes.ravel(),plots):
        im=ax.imshow(data,extent=extent,origin='upper',cmap=cmap,vmin=lo,vmax=hi,interpolation='nearest')
        ax.set_title(title,fontsize=10);fig.colorbar(im,ax=ax,shrink=.7)
    ax=axes[1,2];ax.imshow(native,extent=extent,origin='upper',cmap='Greys',vmin=0,vmax=3600,interpolation='nearest',alpha=.45)
    hydro=np.load(evidence/'hydronodes.npy',allow_pickle=False)
    ax.scatter(hydro[:,0],hydro[:,1],marker='s',s=7,label='Native hydrography: fixed Tigris band')
    water=np.load(evidence/'documented_water_cells.npy',allow_pickle=False)
    ax.scatter(water[:,0],water[:,1],marker='s',s=9,color='deepskyblue',label='Separate documented navigation-water cells')
    for name,color in [('NE50','tab:orange'),('NE10','tab:green')]:
        c=np.load(evidence/(name+'_curve.npy'),allow_pickle=False)
        # Points rather than line: never connect independent clipped source pieces.
        ax.scatter((c[:,0]-EDGE[0])/RES-.5,(EDGE[1]-c[:,1])/RES-.5,s=1,c=color,label=name+' Tigris (same reference family)')
    for m in report['protected_markers']:
        x,y=m['image_xy'];ax.plot(x,y,'k.' if m['kind']=='town' else 'm.',ms=4)
    ax.set_title('Full clipped Tigris reference versus source features',fontsize=10);ax.legend(fontsize=7,loc='upper right')
    for ax in axes.ravel():
        ax.set_xlim(extent[0],extent[1]);ax.set_ylim(extent[2],extent[3]);ax.set_xlabel('Native regional image x');ax.set_ylabel('Image y (southward)')
    fig.suptitle('Tigris corridor: 42–45.5°E / 32.5–37.5°N; source cd25dcb\nModern DSM / generalised hydrography; no medieval or engine acceptance',fontsize=13)
    fig.savefig(evidence/'REGIONAL-COMPARISON.png',dpi=160);plt.close(fig)
    fig,axes=plt.subplots(3,1,figsize=(12,9),constrained_layout=True)
    for ax,key,lat in zip(axes,['profile_35_5','profile_34_5','profile_33_5'],[35.5,34.5,33.5]):
        a=np.load(evidence/(key+'.npy'),allow_pickle=False)
        ax.plot(a[:,0],a[:,2],label='Native signed HGT, bilinear',lw=1.4)
        ax.plot(a[:,0],a[:,3],label='Copernicus DSM, point-grid bilinear',lw=1)
        ax.set_title(f'Fixed latitude {lat}°N; water samples retained');ax.set_xlabel('Longitude (°E)');ax.set_ylabel('Source / DSM metres');ax.legend(fontsize=8);ax.grid(alpha=.2)
    fig.suptitle('Broad transverse relief, not river-bed or engine profiles')
    fig.savefig(evidence/'TRANSVERSE-PROFILES.png',dpi=150);plt.close(fig)
    write_json(evidence/'OUTPUTS.json',{p.name:identity(p) for p in sorted(evidence.iterdir()) if p.is_file() and p.name!='OUTPUTS.json'})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--evidence',type=Path,required=True)
    render(p.parse_args().evidence)
