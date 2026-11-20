"""Verify and optionally stage the exact Luxey HGT delta in a fresh scratch directory."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import stat
import sys

from scan_interior import load_guard, scan_candidate

TARGET = (4726,2002)
PRESERVED_YONNE = (4808,2120)
PRESERVED_WORD = "49321543"
GROUND = "2698ef89cda9676f0c9562ecee1f19a74d7fd948365ac5f4091405a39f99f6cd"
SPAN = {"offset":54481320,"before_hex":"6dcbdf42","after_hex":"49321543"}
PRE = "bb00943c2e118c0cc5e51cad40388ac357a9e81da87bcd40976acba4c5410f8f"
POST = "69c3427ef4538eb7623c54a5a62c723357e8351d102dc2e2539395d518e1c578"
BEFORE_RECEIPT = "880ca54b7271c8a0feb1d25d3e78805cf2a0fd7935cde462ac95d08f5ebe3eaa"
DIRNAME = "luxey-hgt-4726-2002"


def require(ok, error):
    if not ok:
        raise ValueError(error)


def plain_directory(path):
    path=path.absolute()
    require(path.resolve(strict=True)==path,"Path must be canonical and free of indirection")
    for part in (path,*path.parents):
        st=part.lstat()
        require(stat.S_ISDIR(st.st_mode) and not (getattr(st,"st_file_attributes",0)&0x400),
                "Path traverses a link, reparse point or other non-directory")
    return path


def proved_image(p, body, span, pre, post):
    require(sha256(body).hexdigest()==pre,"HGT preimage digest mismatch")
    result=p["replay"](body,[span])
    require(sha256(result).hexdigest()==post,"Expected candidate HGT digest mismatch")
    p["check_inverse_and_scope"](body,result,[span])
    return result


def validate_maps(base):
    p=load_guard()
    definitions=p["INPUTS"].copy()
    definitions["hgt"]=(*definitions["hgt"][:-1],PRE)
    definitions["ground"]=("map_ground_types.tga",(6801,3081),18,3,GROUND)
    native={layer:p["read_input"](base,entry) for layer,entry in definitions.items()}
    input_pins={layer:p["file_pin"](body) for layer,body in native.items()}
    del native["ground"]
    def read(layer,x,y):
        at=p["offset"](layer,x,y)
        return native[layer][at:at+definitions[layer][3]]
    def code(x,y):
        word,tga=read("hgt",x,y),read("height",x,y)
        return p["FROM_FLOAT"].get(word,0), tga[0] if tga[0]==tga[1]==tga[2] else 0
    require(read("hgt",*PRESERVED_YONNE).hex()==PRESERVED_WORD
            and read("height",*PRESERVED_YONNE).hex()=="040404",
            "The previously installed Yonne height or its TGA mate differs")
    require(read("regions",2359,1012)==bytes(3),"Exact Bordeaux marker is absent")
    status,rows=scan_candidate(p,read,code,*TARGET)
    require(status=="eligible","Exact-coordinate safety check failed: "+status)
    matches=[row for row in rows if row["layer"]=="hgt" and row["edit"]==SPAN
             and tuple(row["original_codes_hgt_tga"])==(3,4)
             and row["retained_layer_relief_margin_codes"]==0.5
             and row["changed_layer_relief_margin_after_codes"]==1.0
             and row["old_edge_steps"]==[0]*8 and row["new_edge_steps"]==[1]*8
             and row["masks"]["host_bgr_hex"]=="6492a6"
             and row["signed_change_codes"]==1 and not row["logical_tile_centre"]]
    require(len(matches)==1,"Candidate row differs from the reviewed exact source outcome")
    output=proved_image(p,native["hgt"],SPAN,PRE,POST)
    installed_at=p["offset"]("hgt",*PRESERVED_YONNE)
    require(output[installed_at:installed_at+4].hex()==PRESERVED_WORD,
            "Staged output alters the previously installed Yonne word")
    result={"status":"VERIFIED_DELTA_IN_MEMORY", "msi_shortlist_sha256":BEFORE_RECEIPT,
            "candidate":matches[0], "inputs":input_pins, "preserved_yonne_word":[*PRESERVED_YONNE,PRESERVED_WORD],
            "postimage":p["file_pin"](output), "full_inverse_sha256":PRE, "native":"NOT_RUN"}
    return output,result


def write_one_stage(source, requested_root, output):
    root=plain_directory(requested_root)
    require(root!=source and root not in source.parents and source not in root.parents,
            "Stage root and source must be in separate directory trees")
    stage=root/DIRNAME
    stage.mkdir(exist_ok=False)
    target=stage/"map_heights.hgt"
    with target.open("xb") as f:
        f.write(output)
        f.flush()
    require(target.stat().st_size==len(output) and sha256(target.read_bytes()).hexdigest()==POST,
            "Staged output readback mismatch")
    return target


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base",type=Path,required=True,help="Pinned read-only isolated A maps/base")
    parser.add_argument("--stage-root",type=Path,help="Separate approved existing disposable directory")
    args=parser.parse_args()
    try:
        source=plain_directory(args.base)
        output,result=validate_maps(source)
        if args.stage_root is not None:
            path=write_one_stage(source,args.stage_root,output)
            result.update(status="STAGED_ISOLATED_HGT_READBACK_VERIFIED",path=str(path))
    except (OSError,ValueError) as exc:
        print(json.dumps({"status":"HOLD","error":str(exc)}))
        return 2
    print(json.dumps(result,indent=2))
    return 0


if __name__=="__main__":
    sys.exit(main())
