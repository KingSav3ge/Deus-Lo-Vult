"""Data-derived source/full-review/conservative terrain comparison, no game."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
import numpy as np
from pyproj import Proj

import importlib.util
_script = Path(__file__).resolve().parent/'candidate.py'
_module = importlib.util.spec_from_file_location('J04_render_recipe', _script)
h = importlib.util.module_from_spec(_module); _module.loader.exec_module(h)


def draw(source, full, conservative, output):
    h.load(source)
    if (h.c.sha(full/'CANDIDATE.json') != 'bb079de9ce7a95f4b6ca8d6f7000623663daae878e85dfdc651199397d45941d'
            or h.c.sha(conservative/'CANDIDATE.json') != 'f66b889481fa3e8492410a0414bd7f88841ff34feeece67027b378225675e299'):
        raise ValueError('Comparison requires the exact full and conservative candidates')
    for root in (full, conservative):
        manifest = json.loads((root/'CANDIDATE.json').read_text())
        if h.c.sha(root/h.BASE/'map_heights.hgt') != manifest['maps']['map_heights.hgt']['after_sha256']:
            raise ValueError('Candidate HGT differs')
    cfg = json.loads((h.terrain.V1/'inputs/projection.json').read_text())
    projection = Proj(cfg['proj_string']); x0, y0 = cfg['projected_top_left_edge']; resolution = cfg['metres_per_projected_pixel']/2
    def node(lon, lat):
        x, y = projection(lon, lat)
        return (np.asarray(x)-x0)/resolution, (y0-np.asarray(y))/resolution
    t = np.linspace(0, 1, 1001)
    geographic = np.concatenate([np.c_[-15+50*t, np.full(t.shape, lat)] for lat in (32, 66)]
        + [np.c_[np.full(t.shape, lon), 32+34*t] for lon in (-15, 35)])
    xx, yy = node(geographic[:, 0], geographic[:, 1])
    europe = [max(0, int(np.floor(xx.min()))), max(0, int(np.floor(yy.min()))),
              min(8161, int(np.ceil(xx.max()))+1), min(4081, int(np.ceil(yy.max()))+1)]
    colours = np.array([[109,157,89], [180,197,134], [202,187,145], [174,149,126], [174,169,160], [245,245,243]])
    stops = [0, 400, 1000, 2200, 3300, 4800]
    cmap = LinearSegmentedColormap.from_list('source_land_height', [(v/4800, tuple(c/255)) for v,c in zip(stops,colours)])
    datasets = [(source, 'Qualified source 6142260'), (full, 'Earlier H05 — increased river-step maxima'),
                (conservative, 'Conservative J04 — Alpine/Iberian passes withheld')]
    files = []
    for label, box, size in [('Europe', europe, (19, 5.4)), ('Iberian-controls', [5360,1440,5950,1800], (19,5.0))]:
        x1,y1,x2,y2 = box
        fig, axes = plt.subplots(1,3,figsize=size,layout='constrained')
        for ax, (root,title) in zip(axes,datasets):
            data=np.memmap(root/h.BASE/'map_heights.hgt',mode='r',offset=8,dtype='<f4',shape=(4081,8161))[::-1]
            z=np.asarray(data[y1:y2,x1:x2]);land=z>0
            dy,dx=np.gradient(np.maximum(z,0)/resolution)
            normals=np.stack([-dx*2,-dy*2,np.ones_like(dx)],axis=-1)
            normals/=np.linalg.norm(normals,axis=-1,keepdims=True)
            light=.65+.4*np.clip(normals@np.array([-.5,-.5,.70710678]),0,1)
            colour=np.stack([np.interp(z,stops,colours[:,i]) for i in range(3)],axis=-1)*light[...,None]
            colour[~land]=[44,95,139]
            ax.imshow(np.clip(colour,0,255).astype('uint8'),origin='upper',extent=[x1-.5,x2-.5,y2-.5,y1-.5],interpolation='nearest')
            markers = [('Iberian controls',5640,1540,'#9a1746')] if label=='Europe' else [
                ('Held edge 1',5650,1525,'#9a1746'),('Held edge 2',5674,1561,'#163f9a')]
            for text,x,y,colour in markers:
                if x1<=x<x2 and y1<=y<y2:
                    ax.scatter([x],[y],s=18,c=colour,edgecolors='white',linewidths=.4)
                    ax.annotate(text,(x,y),xytext=(4,4),textcoords='offset points',fontsize=7,color=colour,
                                bbox={'facecolor':'white','alpha':.8,'edgecolor':'none','pad':1})
            ax.set(title=title,xlabel='Physical node x',ylabel='Physical node image y');ax.set_aspect('equal')
        fig.colorbar(ScalarMappable(norm=Normalize(0,4800),cmap=cmap),ax=list(axes),shrink=.8,label='Native height (m); common colours and 2× hillshade')
        fig.supxlabel('Same projected viewport, palette and hillshade. Coasts/IDs/markers unchanged. J04 retains four frozen terrain passes and exact qualified Chur/Rhône controls; northern Iberian overlap from Pyrenees remains.\n'
                      'Data-derived source review, not game screenshots. All 158 diagnostic profile maxima are nonincreasing; unchanged maxima do not imply unchanged individual samples or native playability.',fontsize=9)
        path=output/f'{label}-source-H05-J04.png';fig.savefig(path,dpi=160);plt.close(fig);files.append(path)
    result={'status':'PASS','source_baseline_commit':'61422607177de62a4ea4b076778196146d21be43',
        'full_candidate_manifest_sha256':h.c.sha(full/'CANDIDATE.json'),
        'conservative_candidate_manifest_sha256':h.c.sha(conservative/'CANDIDATE.json'),
        'Europe_review_viewport_physical_nodes':europe,'Iberian_review_viewport_physical_nodes':[5360,1440,5950,1800],
        'files':{p.name:{'bytes':p.stat().st_size,'sha256':h.c.sha(p)} for p in files},
        'native_files_modified':False,'native_runtime_tested':False}
    h.c.dump(output/'comparison-preview-receipt.json',result)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,default=h.ROOT)
    p.add_argument('--full',type=Path,required=True);p.add_argument('--conservative',type=Path,required=True)
    p.add_argument('--output',type=Path,default=h.EVIDENCE)
    args=p.parse_args();output=args.output.resolve();output.mkdir(parents=True,exist_ok=True)
    print(json.dumps(draw(args.source.resolve(),args.full.resolve(),args.conservative.resolve(),output),indent=2))
