"""Compare V8 city/port pixels using an older published editor's neighbour vote.

This reproduces the observed algorithm for diagnostics, not an engine guarantee.
"""
from pathlib import Path
import argparse, collections, json
import numpy as np
from PIL import Image

ORDER=((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1))

def run(root,catalog,out):
    data=np.array(Image.open(root/'data/world/maps/base/map_regions.tga').convert('RGB'))
    h,w=data.shape[:2]
    defs=json.loads(catalog.read_text(encoding='utf-8'))
    byrgb={tuple(map(int,d['rgb'].split(','))):d['region'] for d in defs}
    result={'status':'older_editor_vote_diagnostic_not_engine_validation','reference_commit':'de4a0912689a63a0cdc4249735e566a847cd27ca','reference_url':'https://github.com/Jupiter-craft/RTW-M2TW-Campaign-Editor/blob/de4a0912689a63a0cdc4249735e566a847cd27ca/faction_tool/moddata.py#L265','neighbour_order_game_coordinates':ORDER,'marker_kinds':{}}
    for kind,rgb in [('city',(0,0,0)),('port',(255,255,255))]:
        markers=np.argwhere(np.all(data==rgb,axis=2))
        # The reference scans bottom-to-top in game y, then left-to-right in x.
        markers=sorted((int(x),h-1-int(y)) for y,x in markers)
        markers.sort(key=lambda xy:(xy[1],xy[0]))
        affiliation={};overwritten=[];mixed=[];unassigned=[];ties=[]
        for x,y in markers:
            votes={}
            for dx,dy in ORDER:
                xx,yy=x+dx,y+dy
                if 0<=xx<w and 0<=yy<h:
                    rid=byrgb.get(tuple(map(int,data[h-1-yy,xx])))
                    if rid:votes[rid]=votes.get(rid,0)+1
            if not votes:unassigned.append([x,y]);continue
            winner=max(votes,key=votes.get)
            if len(votes)>1:mixed.append({'xy_game':[x,y],'votes':votes,'winner':winner})
            if sum(n==votes[winner] for n in votes.values())>1:ties.append({'xy_game':[x,y],'votes':votes,'winner':winner})
            if winner in affiliation:overwritten.append({'region':winner,'earlier_xy_game':affiliation[winner],'later_xy_game':[x,y]})
            affiliation[winner]=[x,y]
        result['marker_kinds'][kind]={'physical_markers':len(markers),'distinct_winning_regions':len(affiliation),'mixed_neighbourhoods':mixed,'tied_winning_votes':ties,'no_defined_neighbours':unassigned,'overwritten_region_coordinates':overwritten,'affiliations':affiliation}
    out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:{a:len(b) if isinstance(b,(dict,list)) else b for a,b in v.items()} for k,v in result['marker_kinds'].items()},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('catalog',type=Path);p.add_argument('--out',type=Path,default=Path(__file__).with_name('editor-vote-audit.json'));a=p.parse_args();run(a.root,a.catalog,a.out)
