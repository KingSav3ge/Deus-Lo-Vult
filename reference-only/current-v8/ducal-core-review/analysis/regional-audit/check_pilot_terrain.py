from pathlib import Path
import json
import numpy as np
from PIL import Image
O=Path(__file__).parent;S=O.parent/'source-v8/ascendance-geography-factions-v8/data/world/maps/base'
a=np.array(Image.open(S/'map_regions.tga'));m=np.all(a==(235,103,217),axis=2)
h=np.array(Image.open(S/'map_heights.tga'))[1::2,1::2];g=np.array(Image.open(S/'map_ground_types.tga'))[1::2,1::2];f=np.array(Image.open(S/'map_features.tga'))
out={}
for name,v in [('heights',h),('ground',g),('features',f)]:
 vals,counts=np.unique(v[m],axis=0,return_counts=True);out[name]=[dict(rgb=x.tolist(),pixels=int(c)) for x,c in zip(vals,counts)]
(O/'pilot-terrain.json').write_text(json.dumps(out,indent=2),encoding='utf-8');print(json.dumps(out,indent=2))
