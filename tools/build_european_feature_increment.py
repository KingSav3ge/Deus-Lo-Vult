"""Recompute six disjoint qualified route cells once against b3; no stacking."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

BASELINE='b3b84e4b88bbbea56fdfe12614a154b691132b3d'
SOURCE_SHA='801a173e7a58eee729ddc04cee45bdc8eb107dba832e86695d645e47d74a1d88'
EDITS=[(2971,691,0,255),(2972,692,0,255),(2970,692,255,0),(2971,693,255,0),
       (3005,674,255,0),(3006,673,0,255)]


def build(source,output,receipt):
    if output.exists() or receipt.exists():raise ValueError('Feature outputs must be NEW')
    raw=source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA:raise ValueError('Exact b3 features required; no sequential/cumulative packet input')
    a=np.array(Image.open(source).convert('RGB'));pixels=[]
    for x,y,before,after in EDITS:
        if a[y,x].tolist()!=[0,0,before]:raise ValueError('Unexpected b3 route pixel')
        pixels.append({'image_xy':[x,y],'before_RGB':[0,0,before],'after_RGB':[0,0,after]});a[y,x]=[0,0,after]
    Image.fromarray(a).save(output,compression=None)
    result={'baseline_commit':BASELINE,'before_sha256':SOURCE_SHA,'after_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
            'changed_pixels':6,'changed_raw_channel_bytes':6,'pixels':pixels,
            'derivation':'six disjoint cells recomputed together from exact original b3, not old full-raster replacement',
            'source_recipes':{'Rhone':'d266ffc363c27898f2f65e463200e5105886a267','AlpineRhine':'6833a9f8bd6fce70aa8669862a01bb0a1f4c168b'},
            'terrain_modified':False,'native_compilation_tested':False,'native_navigation_tested':False}
    receipt.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');return result
