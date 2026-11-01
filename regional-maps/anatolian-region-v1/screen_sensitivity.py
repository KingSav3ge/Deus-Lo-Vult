"""Producer-policy sensitivity screen; no historical/native qualification."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import build_candidate as producer


def screen(root):
    baseline=producer.checked_source(root)
    rows=json.loads((root/'CURRENT-REGION-CROSSWALK.json').read_text(encoding='utf-8'))
    image=np.asarray(Image.open(root/'data/world/maps/base/map_regions.tga').convert('RGB'))
    original=producer.filled_labels(image,rows)
    protected=producer.protected(root,image,rows)
    core=producer.anchor(root)
    output=[]
    for radius in [2,3,4]:
        mask=producer.proposed_mask(image,rows,protected,core,radius)
        labels=original.copy();labels[mask]=756
        source,ns=nd.label(labels==347);target,nt=nd.label(labels==756)
        output.append(dict(radius_tiles=radius,changed_cells=int(mask.sum()),
                           bithynium_tiles=int((labels==756).sum()),
                           eregli_tiles=int((labels==347).sum()),
                           source_components=ns,target_components=nt,
                           core_in_bithynium=bool(labels[round(core[1]),round(core[0])]==756),
                           protected_intersection=int((mask&protected).sum()),
                           source_town_port_connected=bool(source[871,3487]>0 and source[871,3487]==source[790,3417])))
    return dict(baseline_commit=baseline['commit'],kind='producer_policy_sensitivity_only',
                selected_radius=3,reason='small core buffer with usable local space; not a historical frontier',
                variants=output,native_tested=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-root',required=True,type=Path)
    a=p.parse_args()
    print(json.dumps(screen(a.baseline_root.resolve()),indent=2))
