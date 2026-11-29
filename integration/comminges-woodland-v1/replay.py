"""Read-only Bas-Comminges ground candidate replay. Writes only JSON to stdout."""

import argparse
from hashlib import sha256
import json
from math import isfinite
from mmap import ACCESS_READ, mmap
import os
from pathlib import Path
import re
from struct import pack, unpack_from

HERE = Path(__file__).resolve().parent
BASE = "data/world/maps/base"
SCENES = ("imperial_campaign", "Ascendance_Editing")
HGT = "map_heights.hgt"
TGA = "map_heights.tga"
GROUND = "map_ground_types.tga"
CLIMATE = "map_climates.tga"
REGIONS = "map_regions.tga"
FEATURES = "map_features.tga"
TRADE = "map_trade_routes.tga"
ROUGH = "map_roughness.tga"
LAYERS = {
    HGT: (6801, 3081, 4),
    **dict.fromkeys((TGA, GROUND, CLIMATE), (6801, 3081, 3)),
    **dict.fromkeys((REGIONS, FEATURES, TRADE), (3400, 1540, 3)),
}
SPANS = ((1966,4773,4777),(1967,4770,4778),(1968,4770,4779),
         (1969,4772,4779),(1970,4772,4779),(1971,4774,4779))
LOGICAL = (2375,976,2400,995)
RAW = (4750,1952,4802,1992)
ROUTE = ((2394,991),(2395,991))
CAMERA = (2387,984)
QUIET = (2389,989)
HOST = bytes.fromhex("9ad6de")
BLACK = bytes(3)
OLD = (bytes.fromhex("808000"), bytes.fromhex("40a060"))
NEW = bytes.fromhex("008000")
LOCAL_CLIMATE = bytes.fromhex("2265f2")
GROUND_A = "9adc3ed88bb48624b86472234293db2458944c58690ae153c4b6a49342e96fa3"
LEDGER_SHA = "8d36320205345840981a2a38f467663f29516542a9c9e9579916eeea13ff98a8"
MAIN = "a6d91249de69a08da5a47878f1824931ffc025b5"
BATTLE_CATALOGUE = "data/custom_locations.txt"
SCENE_ROOT = "data/world/maps/campaign"
KNOWN_HOLDS = {
  "Gredos": [4607,1847,4646,1888], "Guadalcanal": [4619,1796,4645,1816],
  "Aracena": [4594,1776,4615,1809], "Puigmal": [4788,1910,4838,1964],
  "Vic": [4822,1911,4845,1929], "Montagne Noire": [4806,1968,4828,1992],
  "Alcubierre": [4735,1900,4774,1932], "Cahors": [4734,1974,4832,2054],
  "Brescia": [5015,2039,5029,2046], "Vertes": [5209,2113,5223,2117],
  "Demanda": [4645,1908,4693,1952],
}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def within(q, b):
    return b[0] <= q[0] <= b[2] and b[1] <= q[1] <= b[3]


def pixels():
    return [(x,y) for y,left,right in SPANS for x in range(left,right+1)]


def incident(x, y):
    return {(i,j) for i in (x//2,(x-1)//2) for j in (y//2,(y-1)//2)}


def distance(a, b):
    return max(abs(a[0]-b[0]), abs(a[1]-b[1]))


def centre(q):
    return (2*q[0]+1,2*q[1]+1)


def raster_header(width, height, stride):
    if stride == 4:
        return pack("<II",width,height)
    return b"\0\0\2" + bytes(9) + pack("<HHBB",width,height,24,0)


def cut(data, layout, bounds):
    width,height,stride=layout
    header=raster_header(*layout)
    need(data[:len(header)]==header and len(data)==len(header)+width*height*stride,
         "Raster layout differs")
    x0,y0,x1,y1=bounds
    need(within((x0,y0),(0,0,width-1,height-1)) and
         within((x1,y1),(x0,y0,width-1,height-1)), "Invalid raster window")
    rows=[]
    for y in range(y0,y1+1):
        start=len(header)+stride*(y*width+x0)
        rows.append(data[start:start+stride*(x1-x0+1)])
    return b"".join(rows)


def at(data, bounds, stride, q):
    need(within(q,bounds), f"Guard coordinate outside crop: {q}")
    x,y=q
    i=stride*((y-bounds[1])*(bounds[2]-bounds[0]+1)+x-bounds[0])
    return data[i:i+stride]


def stable(path, expected, inspect):
    with path.open("rb") as f:
        before=os.fstat(f.fileno())
        with mmap(f.fileno(),0,access=ACCESS_READ) as data:
            actual=digest(data)
            need(actual==expected, f"Wrong file SHA-256: {path.name}: {actual}")
            result=inspect(data)
        after=os.fstat(f.fileno())
        need((before.st_size,before.st_mtime_ns,before.st_ctime_ns)==
             (after.st_size,after.st_mtime_ns,after.st_ctime_ns),
             f"Provider changed while reading: {path.name}")
    return result,before.st_mtime_ns


def update_digest(data, changes):
    """Virtual whole-file substitution. Validate all exact preimage bytes."""
    state=sha256()
    last=0
    for offset,old,new in changes:
        need(last<=offset and offset+len(old)<=len(data) and len(old)==len(new)>0
             and old!=new and data[offset:offset+len(old)]==old,
             f"Invalid preimage or duplicate, overlapping, or out-of-range operation at {offset}")
        while last<offset:
            end=min(last+1024*1024,offset)
            state.update(data[last:end])
            last=end
        state.update(new)
        last=offset+len(old)
    while last<len(data):
        end=min(last+1024*1024,len(data))
        state.update(data[last:end])
        last=end
    return state.hexdigest()


def overlay(data, changes):
    """A virtual file supporting arbitrary slices, used for the inverse."""
    class View:
        def __len__(self):
            return len(data)

        def __getitem__(self, key):
            start,stop,step=key.indices(len(data))
            need(step==1,"Unsupported overlay slice")
            result=bytearray(data[start:stop])
            for offset,_,new in changes:
                a,b=max(start,offset),min(stop,offset+len(new))
                if a<b:
                    result[a-start:b-start]=new[a-offset:b-offset]
            return bytes(result)
    return View()


def freeze_rows(ground):
    return [[x,y,at(ground,RAW,3,(x,y)).hex(),NEW.hex()] for x,y in pixels()]


def operations(rows):
    need([tuple(row[:2]) for row in rows]==pixels(),"Wrong frozen coordinate rows")
    changes=[]
    for x,y,old,new in rows:
        old,new=bytes.fromhex(old),bytes.fromhex(new)
        need(old in OLD and new==NEW,f"Unexpected class at {(x,y)}")
        changes.append((18+3*(6801*y+x),old,new))
    return changes


def close_ground(data, rows, expected):
    changes=operations(rows)
    forward=update_digest(data,changes)
    inverse=[(offset,new,old) for offset,old,new in changes]
    restored=update_digest(overlay(data,changes),inverse)
    need(restored==expected and forward!=expected,"Full file inverse failed")
    return {"A":expected,"B":forward,"A_prime":restored}


def terrain_proof(crops, rows, occupied=(), reservations=None):
    """Check the local preimages, protected features, relief and test stencil."""
    operations(rows)
    affected=set().union(*(incident(x,y) for x,y in pixels()))
    todo={tuple(r[:2]) for r in rows}
    visited={todo.pop()}
    queue=list(visited)
    while queue:
        x,y=queue.pop()
        for q in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if q in todo:
                todo.remove(q)
                visited.add(q)
                queue.append(q)
    need(not todo,"Disjoint raw support")
    need(len(affected)==20 and len(rows)==46,"Unexpected footprint size")
    need(not (set((*ROUTE,QUIET)) & affected),"Movement or camera control intersects")

    def word(leaf,q):
        return at(crops[leaf],RAW if LAYERS[leaf][0]==6801 else LOGICAL,LAYERS[leaf][2],q)

    def signed(q):
        h=unpack_from("<f",word(HGT,q))[0]
        need(isfinite(h),f"Nonfinite height at {q}")
        return h

    def paired(q):
        legacy=word(TGA,q)
        need(signed(q)>0 and legacy[0]>0 and len(set(legacy))==1,f"Not paired dry at {q}")

    marker_gaps=[]
    for x,y in occupied:
        gap=min(distance((x,y),q) for q in affected)
        need(gap>=4, f"Opening object inside three-tile apron: {(x,y)}")
        marker_gaps.append(gap)
    apron2={(x+i,y+j) for x,y in affected for i in range(-2,3) for j in range(-2,3)}
    apron3={(x+i,y+j) for x,y in affected for i in range(-3,4) for j in range(-3,4)}
    for q in apron2:
        need(word(REGIONS,q)==HOST,f"Province/shore intersects two-tile apron: {q}")
        need(word(FEATURES,q)==word(TRADE,q)==BLACK,f"Feature/trade intersects apron: {q}")
        paired(centre(q))
    for q in apron3:
        need(word(REGIONS,q) not in (BLACK,b"\xff"*3),f"Marker inside three-tile apron: {q}")
    for y in range(LOGICAL[1],LOGICAL[3]+1):
        for x in range(LOGICAL[0],LOGICAL[2]+1):
            if word(FEATURES,(x,y))!=BLACK or word(TRADE,(x,y))!=BLACK:
                need((x,y) not in affected,"Authored feature or trade overlaps the patch")
    for x,y,old,_ in rows:
        need(word(GROUND,(x,y)).hex()==old,f"Stale candidate ground at {(x,y)}")
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                q=x+dx,y+dy
                paired(q)
                need(word(CLIMATE,q)==LOCAL_CLIMATE,f"Climate seam at {q}")
    out={}
    for name,box in (*KNOWN_HOLDS.items(), *(reservations or {}).items()):
        need(len(box)==4 and all(type(i) is int for i in box) and
             0<=box[0]<=box[2]<6801 and 0<=box[1]<=box[3]<3081, f"Invalid hold: {name}")
        need(not any(within((i,j),box) for x,y in affected
             for i in range(2*x,2*x+3) for j in range(2*y,2*y+3)),f"Overlap with hold: {name}")
        out[name]=True
    for q in (*ROUTE, QUIET):
        paired(centre(q))
    need(word(REGIONS,ROUTE[0])==BLACK and word(REGIONS,ROUTE[1])==HOST
         and all(word(FEATURES,q)==word(TRADE,q)==BLACK for q in ROUTE),"Ordinary control changed")
    paired((ROUTE[0][0]+ROUTE[1][0]+1,ROUTE[0][1]+ROUTE[1][1]+1))
    elevations=sorted(signed((x,y)) for x,y in pixels())
    return {
      "raw_nodes": len(rows), "odd_odd_centres": sum(x%2==y%2==1 for x,y in pixels()),
      "incident_logical_tiles": sorted(affected, key=lambda q:(q[1],q[0])),
      "preimage_counts": {old.hex():sum(row[2]==old.hex() for row in rows) for old in OLD},
      "changed_bytes": sum(sum(a!=b for a,b in zip(bytes.fromhex(r[2]),NEW)) for r in rows),
      "two_tile_apron": len(apron2), "three_tile_apron": len(apron3),
      "marker_or_opening_object_minimum_gap": min(marker_gaps,default=None),
      "known_hold_nonoverlap": out,
      "relief": {"min":elevations[0], "median":(elevations[22]+elevations[23])/2,
                 "max":elevations[-1], "quiet_centre":signed(centre(QUIET)),
                 "camera_centre":signed(centre(CAMERA)),"changed_HGT_words":0,
                 "changed_TGA_pixels":0},
      "ordinary_control": ROUTE, "camera": CAMERA, "quiet": QUIET,
      "control_distance_to_incident_tiles": [min(distance(q,r) for r in affected) for q in ROUTE],
      "movement_observation":"NOT_RUN",
    }


def scene_info(body, scene):
    lines=[s.partition(";")[0].strip() for s in body.decode("cp1252").splitlines()]
    need(f"campaign {scene}" in lines and "start_date 1180 summer" in lines,
         f"Incorrect scenario frame: {scene}")
    objects=[]
    actor=None
    owner=None
    toulouse_playable=False
    in_playable=False
    regional_holders=[]
    for line in lines:
        if line=="playable":
            in_playable=True
        if in_playable and line=="toulouse":
            toulouse_playable=True
        if line=="end":
            in_playable=False
        if line.startswith("faction "):
            owner=line.split()[1].rstrip(",")
        if line.split()==["region","Toulouse_Province"]:
            regional_holders.append(owner)
        if line.split()[:1] not in (["character"],["fort"],["watchtower"],["resource"]):
            continue
        kind=line.split()[0]
        match=(re.search(r",\s*(-?\d+)\s*,\s*(-?\d+)\s*$",line) if kind=="resource" else
               re.search(r"\bx\s+(-?\d+)\s*,\s*y\s+(-?\d+)",line))
        need(match is not None, f"Unsupported opening object in {scene}")
        q=tuple(map(int,match.groups()))
        if within(q,LOGICAL):
            objects.append(q)
        if scene==SCENES[0] and q==ROUTE[0] and owner=="toulouse" and kind=="character":
            need(actor is None,"Ambiguous Toulouse opening actor")
            actor=line.split(",",1)[0].split(None,1)[1]
    if scene==SCENES[0]:
        need(toulouse_playable and actor is not None and regional_holders==["toulouse"],
             "Toulouse opening witness not established")
    return objects,actor


def protected_brescia(data, ledger, forward, recovered):
    """Check the 61 independently published Brescia words in all three views."""
    rows = ledger["brescia_protection"]["expected_postimage_xy_bgr"]
    points = {(x,y) for x,y,_ in rows}
    need(len(rows) == len(points) == 61, "Brescia proof has wrong extent")
    need(points.isdisjoint(pixels()), "Comminges overlaps released Brescia words")
    for x,y,value in rows:
        need(within((x,y), KNOWN_HOLDS["Brescia"]) and value == NEW.hex(),
             "Wrong released Brescia coordinate or postimage")
        offset = 18+3*(6801*y+x)
        expected = bytes.fromhex(value)
        for view in (data,forward,recovered):
            need(view[offset:offset+3] == expected, f"Released Brescia word differs at {(x,y)}")
    return len(points)


def post_brescia_transition(data, ledger):
    changes = operations(ledger["forward_rows"])
    inverse = [(offset,new,old) for offset,old,new in changes]
    need(ledger["inverse_rows"] ==
         [[x,y,new,old] for x,y,old,new in ledger["forward_rows"]], "Wrong declared inverse rows")
    forward = overlay(data, changes)
    recovered = overlay(forward, inverse)
    result = {
        "A": update_digest(data, []),
        "B": update_digest(data, changes),
        "A_prime": update_digest(forward, inverse),
    }
    need(result == ledger["receiver_ground_sha256"] and result["A"] == GROUND_A,
         "Wrong exact post-Brescia forward or inverse digest")
    preserved = protected_brescia(data, ledger, forward, recovered)
    return result,preserved


def collar(points, radius):
    return {(x+dx,y+dy) for x,y in points
            for dx in range(-radius,radius+1) for dy in range(-radius,radius+1)}


def support_for(tiles):
    return {(2*x+dx,2*y+dy) for x,y in tiles for dx in range(3) for dy in range(3)}


def control_geometry(crops, affected):
    """Separate the normal order and quiet reference from the target view."""
    changed = set(pixels())
    affected = {tuple(tile) for tile in affected}
    route = collar(ROUTE, 1)
    quiet = collar((QUIET,), 1)
    view_scope = collar(affected, 2)
    need(affected.isdisjoint(route | quiet), "Edited tile touches a control")
    need(route.isdisjoint(quiet | view_scope) and quiet.isdisjoint(view_scope),
         "Route or quiet stencil crosses the target view's static scope")
    need(changed.isdisjoint(support_for(route) | support_for(quiet)),
         "Edited raw word touches protected control support")
    need(changed.issubset(support_for(view_scope)) and CAMERA in affected,
         "Target view misses the intended footprint")

    def min_gap(tiles):
        return min(distance(a,b) for a in affected for b in tiles)

    def raw_payload(tiles, data, stride):
        return b"".join(at(data,RAW,stride,q)
                        for q in sorted(support_for(tiles),key=lambda q:(q[1],q[0])))

    controls = {}
    for name, tiles in (("route",route),("quiet",quiet)):
        controls[name] = {
            "tile_count": len(tiles),
            "raw_support_count": len(support_for(tiles)),
            "min_logical_chebyshev_to_edit": min_gap(tiles),
            "ground_sha256_in_both_arms": digest(raw_payload(tiles,crops[GROUND],3)),
        }
    return {
        **controls,
        "target_static_tiles":len(view_scope),
        "target_camera":CAMERA,
        "quiet_camera":QUIET,
        "actual_rendered_view_and_movement":"NOT_RUN",
    }


def battle_disjoint(body):
    text = body.decode("ascii")
    words = re.findall(r"(?m)^custom_location ([^\r\n]+)\s*\{\s*location (\d+) (\d+)", text)
    need(len(words) == 20 and len({name for name,_,_ in words}) == 20,
         "Unexpected custom battle catalogue")
    impact = support_for(set().union(*(incident(*p) for p in pixels())))
    x0 = min(x for x,_ in impact)
    y0 = min(y for _,y in impact)
    x1 = max(x for x,_ in impact)
    y1 = max(y for _,y in impact)
    distances=[]
    for name,lx,ly in words:
        x,y=centre((int(lx),int(ly)))
        gap=max(0,x-23-x1,x0-x-23,y-23-y1,y0-y-23)
        need(gap > 0, f"Custom battle window overlaps Comminges: {name}")
        distances.append((gap,name))
    nearest,name=min(distances)
    return {"count":len(words), "nearest":name, "clearance_raw":nearest}


def current_guard(path, reservations=None, ledger_bytes=None):
    body = (HERE/"COMMINGES-LEDGER.json").read_bytes() if ledger_bytes is None else ledger_bytes
    need(digest(body)==LEDGER_SHA, "Frozen local ledger changed")
    ledger=json.loads(body)
    need(ledger["source_main"]==MAIN, "Source Main does not match the rebase")
    rows=ledger["forward_rows"]
    pre=ledger["receiver_provider_sha256"]
    crops={}
    times={}
    for leaf,layout in LAYERS.items():
        rel=f"{BASE}/{leaf}"
        box=RAW if layout[0]==6801 else LOGICAL
        crops[leaf],times[rel]=stable(path/rel,pre[rel],lambda data:cut(data,layout,box))
    for leaf,body in crops.items():
        need(digest(body)==ledger["receiver_crop_sha256"][leaf], f"Local receiver crop changed: {leaf}")
    hgt_time=times[f"{BASE}/{HGT}"]
    tga_time=times[f"{BASE}/{TGA}"]
    need(hgt_time>tga_time, "Signed height provider is not newer than legacy TGA")
    cross_rel="RUNTIME-REGION-CROSSWALK.json"
    cross,times[cross_rel]=stable(path/cross_rel,pre[cross_rel],lambda data:json.loads(data[:]))
    join=[r for r in cross if r.get("index")==81]
    need(len(join)==1 and join[0]["region"]=="Toulouse_Province" and join[0]["active"] and
         not join[0].get("wasteland") and bytes(join[0]["rgb"][::-1])==HOST and
         tuple(join[0]["city_game_xy"])==ROUTE[0],"Toulouse crosswalk identity differs")
    occupied=[]
    active_actor=None
    for scene in SCENES:
        folder=path/SCENE_ROOT/scene
        need(not any(p.name.lower() in set(LAYERS) | {ROUGH,"map_fog.tga"}
                     for p in folder.rglob("*") if p.is_file()), f"Raster override in {scene}")
        rel=f"{SCENE_ROOT}/{scene}/descr_strat.txt"
        info,times[rel]=stable(path/rel,pre[rel],lambda v:scene_info(v[:],scene))
        occupied.extend(info[0])
        if info[1]:
            active_actor=info[1]
    need(active_actor==ledger["native_witness"]["opening_actor"], "Opening actor differs")
    for q in (*ROUTE,QUIET):
        actual=at(crops[GROUND],RAW,3,centre(q)).hex()
        need(actual==ledger["frozen_control_ground_bgr"][f"{q[0]},{q[1]}"],
             f"Current ground changed on control: {q}")
    battle,times[BATTLE_CATALOGUE]=stable(
        path/BATTLE_CATALOGUE,pre[BATTLE_CATALOGUE],lambda data:battle_disjoint(data[:]))
    for rel in sorted(set(pre)-set(times)):
        _,times[rel]=stable(path/rel,pre[rel],lambda _:None)
    proof=terrain_proof(crops,rows,occupied,reservations)
    controls=control_geometry(crops,proof["incident_logical_tiles"])
    ground_rel=f"{BASE}/{GROUND}"
    (result,preserved),ground_time=stable(path/ground_rel,GROUND_A,
                                           lambda data:post_brescia_transition(data,ledger))
    need(ground_time==times[ground_rel], "Ground timestamp changed between reads")
    for rel,previous in times.items():
        need((path/rel).stat().st_mtime_ns==previous, f"Provider timestamp changed: {rel}")
    return {
        "status":"STATIC_REPLAY_PASS_NATIVE_PENDING",
        "source_main":MAIN,
        "ground_sha256":result,
        "preserved_brescia_words":preserved,
        "crop_sha256":{leaf:digest(body) for leaf,body in crops.items()},
        "declared_provider_pins":pre,
        "provider_mtime_ns":times,
        "proof":proof,
        "controls":controls,
        "custom_battle_disjointness":battle,
        "actor_in_current_scene":active_actor,
        "native_assent":"Not run. Review any additional protected approaches before staging B.",
    }


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mod_root",type=Path)
    parser.add_argument("--reservations",type=Path,
                        help="Additional operator-reviewed named inclusive raw SW bounds")
    args=parser.parse_args()
    try:
        reservations=None
        if args.reservations is not None:
            reservations=json.loads(args.reservations.read_bytes())
            need(isinstance(reservations,dict) and bool(reservations),
                 "Additional reservations must be a nonempty mapping")
        print(json.dumps(current_guard(args.mod_root,reservations),indent=2,sort_keys=True))
    except (OSError,ValueError,KeyError,TypeError) as error:
        parser.exit(2,f"HOLD: {error}\n")
