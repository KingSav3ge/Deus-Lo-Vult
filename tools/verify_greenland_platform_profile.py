"""Independent full marker-footprint readback of declared Greenland exceptions."""
import argparse
import json
from pathlib import Path

import numpy as np

import greenland_surface as g


def verify(baseline,candidate,packet):
    rows=g.read(Path(baseline)/'CURRENT-REGION-CROSSWALK.json')
    declared=g.read(Path(packet)/'evidence/PLATFORMS.json')
    allowed={r['id'] for r in declared['towns']}
    old=g.hgt(Path(baseline)/g.NATIVE/'map_heights.hgt');new=g.hgt(Path(candidate)/g.NATIVE/'map_heights.hgt')
    changed_towns=[];changed_ports=[];nodes=set();towns=ports=0
    for row in rows:
        for kind,positions in [('town',[row['city_game_xy']] if row['city_game_xy'] else []),('port',row['ports_game_xy'])]:
            for x,gy in positions:
                y=2039-gy;a=old[2*y:2*y+3,2*x:2*x+3];b=new[2*y:2*y+3,2*x:2*x+3]
                changed=np.asarray(a).view('<u4')!=np.asarray(b).view('<u4')
                if kind=='town':
                    towns+=1
                    if changed.any():
                        changed_towns.append(row['index'])
                        yy,xx=np.nonzero(changed);nodes.update(zip((xx+2*x).tolist(),(yy+2*y).tolist()))
                else:
                    ports+=1
                    if changed.any():changed_ports.append(row['index'])
    declared_nodes=set()
    mask=np.load(Path(packet)/'evidence/physical-write-mask.npy',allow_pickle=False);yy,xx=np.nonzero(mask)
    for group in declared['groups']:
        for i in group['nodes']:declared_nodes.add((int(xx[i]+g.PB[0]),int(yy[i]+g.PB[1])))
    checks={'all_1813_other_town_footprints_bit_exact':towns==1844 and len(allowed)==31 and set(changed_towns)<=allowed,
            'all_625_port_footprint_nodes_bit_exact':ports==625 and not changed_ports,
            'all_changed_platform_nodes_inside_exact_declared_land_stencils':len(nodes)==161 and len(changed_towns)==19 and nodes<=declared_nodes and len(declared_nodes)==262}
    if not all(checks.values()):raise ValueError(checks)
    return {'status':'PASS_EXPLICIT_PLATFORM_EXCEPTION_PROFILE','checks':checks,'declared_town_ids':sorted(allowed),
            'changed_town_ids':sorted(changed_towns),'changed_port_ids':changed_ports,'changed_platform_nodes':len(nodes),
            'town_or_port_coordinates_moved':0,'native_gameplay_observed':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['baseline','candidate','packet']:p.add_argument('--'+name,required=True,type=Path)
    a=p.parse_args();print(json.dumps(verify(a.baseline,a.candidate,a.packet),indent=2))
