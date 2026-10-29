from pathlib import Path
import json,sys
sys.path.insert(0,r'C:\Users\ian_c\Documents\DLVA\artifacts\americas-region-map\.python-deps')
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
O=Path(__file__).parent
S=O.parent/'source-v8/ascendance-geography-factions-v8'
a=np.array(Image.open(S/'data/world/maps/base/map_regions.tga'))
rs=json.loads((O/'catalogue.json').read_text(encoding='utf-8'));byid={r['region']:r for r in rs}
report={}
for name in ['africa-coarse-registration','west-africa-coarse-registration']:
 d=json.loads((O/(name+'.json')).read_text(encoding='utf-8'))
 out=[]
 for core in d['cores']:
  if core['sampled_region']:
   r=byid[core['sampled_region']];m=np.all(a==r['rgb'],axis=2);dist=ndi.distance_transform_edt(m)
   x,y=map(lambda x:int(round(x)),core['approx_image_xy']);out.append(dict(core=core['core'],sampled_region=core['sampled_region'],edge_clearance=float(dist[y,x]),uncertainty=d['fit_uncertainty_source_pixels']))
 report[name]=out
(O/'core-clearance.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
