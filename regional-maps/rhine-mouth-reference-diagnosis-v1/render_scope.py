"""Plot registered historical context and separate frozen reference identities."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from pyproj import Proj,Transformer

import diagnose_scope as d

HERE=Path(__file__).resolve().parent


def render(root,report_path,output):
    if output.exists():raise ValueError('Figure output must be new')
    r=d.read(report_path);consumer=d.old_consumer(root);refs,config,_=consumer.references(root)
    native=r['generator_provenance_limit']['primary_source_exact_hash_recovered_and_replayed']['image_xy']
    native=np.array(native);p=Proj(config['proj_string']);left,top=config['projected_top_left_edge'];step=config['metres_per_projected_pixel']
    lon,lat=p(left+(native[:,0]+.5)*step,top-(native[:,1]+.5)*step,inverse=True)
    ll=np.column_stack([lon,lat]);features=d.raw_features(root)
    original=[f for f in features if f['properties'].get('name','').strip() in ['Rhein','Rein Anteriur'] and f['properties'].get('hoc')=='Natural' and f['geometry']['type']=='LineString']
    old=r['excluded_features'];output.mkdir(parents=True)
    fig,ax=plt.subplots(figsize=(9,9))
    for group,color,label in [(original,'#c02c2c','Frozen original Swiss selector (unchanged)'),(old,'#007cba','Excluded Alter Rhein (identity context only)')]:
        first=True
        for f in group:
            a=np.array(f['geometry']['coordinates']);ax.plot(a[:,0],a[:,1],color=color,linewidth=2,label=label if first else None);first=False
    tail=np.array(r['generator_provenance_limit']['primary_source_exact_hash_recovered_and_replayed']['primary_River_line1_last2_vertices'])
    ax.plot(tail[:,0],tail[:,1],'-',color='#36850a',linewidth=1.5,label='Recovered original NE50 River tail')
    ax.plot(ll[:,0],ll[:,1],'k.-',linewidth=1.4,markersize=5,label='Unchanged native component centres')
    point=np.array(r['native_terminal']['WGS84_lon_lat']);ax.scatter(*point,marker='*',s=250,c='#ffcd00',edgecolors='black',zorder=5,label='Native [3004,666]')
    for key,color in [('original_nearest','#c02c2c'),('excluded_Alter_Rhein_nearest','#007cba')]:
        q=r['native_terminal'][key]['nearest_native_image_xy'];a,b=p(left+(q[0]+.5)*step,top-(q[1]+.5)*step,inverse=True)
        ax.plot([point[0],a],[point[1],b],'--',color=color,linewidth=1.1)
        ax.scatter(a,b,color=color,s=30)
    ax.set_xlim(9.46,9.72);ax.set_ylim(47.35,47.555);ax.set_aspect(1/np.cos(np.deg2rad(47.45)))
    ax.set_xlabel('WGS84 longitude (degrees east)');ax.set_ylabel('WGS84 latitude (degrees north)')
    ax.set_title('A reference-scope residual, not a proven native geometry error\n16.331 km to original selection; 0.946 km to separately identified old reach')
    ax.legend(loc='lower left',fontsize=8);ax.grid(alpha=.2)
    fig.text(.5,.02,'Distances are source-projection metres. No union/reference replacement, pixel or height correction. Original full-frame scores remain frozen.\nModern Alter Rhein and nineteenth-century maps do not establish a surveyed medieval channel. ©swisstopo; Natural Earth.',ha='center',fontsize=8)
    fig.subplots_adjust(bottom=.13,top=.9);fig.savefig(output/'REFERENCE-IDENTITIES.png',dpi=150);plt.close(fig)

    project=Transformer.from_crs(4326,2056,always_xy=True)
    xx,yy=project.transform(ll[:,0],ll[:,1]);px,py=project.transform(*point)
    fig,axes=plt.subplots(1,3,figsize=(18,6))
    titles=['Dufour first edition\nCollection status 1864; individual sheet year unassigned',
            'Siegfried TIME=1890\nAt endpoint: Rorschach sheet 078, release 1885',
            'Siegfried TIME=1930\nAt endpoint: Rorschach sheet 078, release 1928']
    for ax,name,title in zip(axes,['dufour-first','siegfried-1890','siegfried-1930'],titles):
        metadata=r['historical_map_registration'][name];x0,y0,x1,y1=metadata['bbox_LV95']
        with Image.open(HERE/'inputs/maps'/(name+'.png')) as image:im=np.asarray(image)
        ax.imshow(im,extent=[x0,x1,y0,y1],origin='upper',interpolation='nearest')
        ax.plot(xx,yy,'o-',color='#d06700',markersize=3,linewidth=1.5,label='Native centres')
        ax.scatter(px,py,marker='*',s=160,c='#ffde00',edgecolors='black',zorder=5)
        ax.set_xlim(x0,x1);ax.set_ylim(y0,y1);ax.set_title(title,fontsize=10)
        ax.ticklabel_format(style='plain',axis='both',useOffset=False);ax.tick_params(labelsize=7)
        ax.set_xlabel('LV95 easting (m)');ax.set_ylabel('LV95 northing (m)')
    fig.suptitle('Official maps support the old western mouth before the 1900 diversion; exact medieval intent stays open',fontsize=14)
    fig.text(.5,.025,'Registered WMS images ©swisstopo; orange points are unchanged native centres, yellow star [3004,666].\nDates shown are requested display years and the sheet edition at the endpoint, not uniform mosaic survey dates. White areas may lack map coverage.',ha='center',fontsize=9)
    fig.subplots_adjust(top=.82,bottom=.18,wspace=.28);fig.savefig(output/'DATED-MAP-CONTEXT.png',dpi=150);plt.close(fig)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();render(a.source.resolve(),a.report.resolve(),a.output.resolve())
