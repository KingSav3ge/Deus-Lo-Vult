"""Read exact Alpha 1.0 A and return geographically unreviewed interior candidates."""

import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

GUARD_SHA = "89b4f5615b298a164bd6e6f99409a585ffb54b0cbc57247dcd8f061b52dd6e5e"
WINDOWS = {
    "western_britain": (4510, 2214, 4639, 2390),
    "central_eastern_britain": (4640, 2214, 4722, 2390),
    "northern_france": (4580, 2095, 4820, 2204),
}
# Includes all previously refused High Weald points and their immediate study strip.
EXCLUDED = (4654, 2229, 4684, 2251)
LIMIT_PER_WINDOW_AND_LAYER = 6
BIN_HIGH_NODES = 24


def load_guard():
    path = Path(__file__).resolve().with_name("ashdown_pilot.py")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != GUARD_SHA:
        raise ValueError("Prior guard digest differs")
    scope = {"__name__": "checked_original_ashdown_guard", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def points(box):
    x0,y0,x1,y1=box
    for y in range(y0,y1+1):
        for x in range(x0,x1+1):
            yield x,y


def scan_candidate(p, read, code, x, y):
    centers=code(x,y)
    if min(centers)<=0 or abs(centers[0]-centers[1])!=1:
        return "noncanonical_or_not_one_code", ()
    square={(i,j):code(i,j) for i,j in p["span"](((x,y),),2)}
    if any(min(pair)<=0 for pair in square.values()):
        return "nonpositive_or_unknown_halo", ()
    adjacent=[square[x+dx,y+dy] for dx,dy in p["NEIGHBORS"]]
    medians=[median(pair[layer] for pair in adjacent) for layer in range(2)]
    options=[]
    for layer_idx,layer in enumerate(p["PAIRS"]):
        # The existing roughness calculation reads HGT logical centres.
        if layer=="hgt" and x%2 and y%2:
            continue
        mate=1-layer_idx
        old,new=centers[layer_idx],centers[mate]
        sign=new-old
        current=sign*(old-medians[layer_idx])
        changed=sign*(new-medians[layer_idx])
        corroborating=sign*(new-medians[mate])
        if current>0 or min(changed,corroborating)<=0:
            continue
        before=[abs(old-pair[layer_idx]) for pair in adjacent]
        after=[abs(new-pair[layer_idx]) for pair in adjacent]
        if any(a>max(b,1) for a,b in zip(after,before)):
            continue
        options.append((layer_idx,layer,old,new,before,after,changed,corroborating))
    if not options:
        return "no_safe_corroborated_relief", ()

    original=p["CORE"]
    p["CORE"]=((x,y),)
    try:
        geom=p["mask_guard"](read)
    except p["Hold"]:
        return "protected_region_feature_or_marker", ()
    finally:
        p["CORE"]=original
    return "eligible", [
        {"raw_bottom_xy":[x,y], "layer":layer, "logical_tile_centre":bool(x%2 and y%2),
         "original_codes_hgt_tga":centers, "ring_median_codes_hgt_tga":medians,
         "signed_change_codes":new-old, "old_edge_steps":before, "new_edge_steps":after,
         "changed_layer_relief_margin_after_codes":changed, "retained_layer_relief_margin_codes":corroborating,
         "no_edges_steepen":all(a<=b for a,b in zip(after,before)),
         "masks":geom, "post_pair_code":new,
         "edit": {"offset":p["offset"](layer,x,y),"before_hex":read(layer,x,y).hex(),
                  "after_hex":(p["TABLE"][new] if layer=="hgt" else p["rgb"](new)).hex()}}
        for _,layer,old,new,before,after,changed,corroborating in options
    ]


def prioritise(rows):
    # Prioritise entirely nonsteepening candidates and spread the result.
    ordered=sorted(rows,key=lambda r:(-r["no_edges_steepen"], -r["logical_tile_centre"],
         -r["retained_layer_relief_margin_codes"], r["raw_bottom_xy"][1],r["raw_bottom_xy"][0]))
    kept=[]
    counts=Counter()
    for row in ordered:
        x,y=row["raw_bottom_xy"]
        key=(x//BIN_HIGH_NODES,y//BIN_HIGH_NODES)
        if counts[key]>=2:
            continue
        counts[key]+=1
        kept.append(row)
        if len(kept)>=LIMIT_PER_WINDOW_AND_LAYER:
            break
    return kept


def span_hashes(body, entry):
    at=entry["offset"]
    before,after=bytes.fromhex(entry["before_hex"]),bytes.fromhex(entry["after_hex"])
    if before==after or len(before)!=len(after) or body[at:at+len(before)]!=before:
        raise ValueError("Stale or invalid sparse byte replacement")
    end=at+len(before)
    image=memoryview(body)
    def digest(word):
        state=sha256()
        state.update(image[:at])
        state.update(word)
        state.update(image[end:])
        return state.hexdigest()
    return {"postimage_sha256":digest(after),"inverse_sha256":digest(before),"bytes":len(body)}


def run_exact(p, base):
    bodies={k:p["read_input"](base, entry) for k,entry in p["INPUTS"].items()}
    raw_pins={k:p["file_pin"](v) for k,v in bodies.items()}
    def read(layer,x,y):
        at=p["offset"](layer,x,y)
        return bodies[layer][at:at+p["INPUTS"][layer][3]]

    @lru_cache(maxsize=32000)
    def code(x,y):
        hgt,height=read("hgt",x,y),read("height",x,y)
        gray=height[0] if height[0]==height[1]==height[2] else 0
        return p["FROM_FLOAT"].get(hgt,0),gray

    for x,wet,dry in p["SHORE"]:
        if read("regions",x,wet)!=p["SEA"] or read("regions",x,dry) in (*p["MARKERS"],p["SEA"]):
            raise ValueError(f"Established receiver shoreline bracket differs at logical x{x}")
    results={}
    x0,y0,x1,y1=EXCLUDED
    for name,box in WINDOWS.items():
        counts=Counter()
        layers={layer:[] for layer in p["PAIRS"]}
        for x,y in points(box):
            if x0<=x<=x1 and y0<=y<=y1:
                counts["excluded_prior_study"]+=1
                continue
            reason,rows=scan_candidate(p,read,code,x,y)
            counts[reason]+=1
            for row in rows:
                layers[row["layer"]].append(row)
        candidates={}
        for layer,rows in layers.items():
            counts[f"eligible_options_{layer}"]=len(rows)
            candidates[layer]=prioritise(rows)
            for row in candidates[layer]:
                row["span_proof"]=span_hashes(bodies[layer],row["edit"])
                if row["span_proof"]["inverse_sha256"]!=raw_pins[layer]["sha256"]:
                    raise ValueError("Full inverse disagrees with input")
        results[name]={"counts":dict(sorted(counts.items())), "shortlist_by_changed_layer":candidates}
    return {
        "schema":"dlva-exact-first-native-height-shortlist/1",
        "status":"GEOGRAPHY_REVIEW_REQUIRED_BEFORE_ANY_PATCH", "files_written":False,"native":"NOT_RUN",
        "guard_sha256":GUARD_SHA,"input_pins":raw_pins,"windows_raw_bottom_inclusive":WINDOWS,
        "excluded_raw_bottom_inclusive":EXCLUDED,"results":results,
    }


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base",type=Path,required=True,help="Isolated, read-only Alpha 1.0 data/world/maps/base")
    args=parser.parse_args()
    try:
        result=run_exact(load_guard(),args.base)
    except (OSError,ValueError) as exc:
        print(json.dumps({"status":"HOLD_RECEIVER","error":str(exc),"files_written":False}))
        return 2
    print(json.dumps(result,indent=2))
    return 0


if __name__=="__main__":
    sys.exit(main())
