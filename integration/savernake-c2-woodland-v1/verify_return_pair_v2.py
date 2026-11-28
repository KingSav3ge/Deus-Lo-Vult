"""Gate Savernake release on eight completed same-turn ordinary moves in both arms."""
import argparse,hashlib,re,json
from pathlib import Path

ROUTE=[(2317,1119),(2316,1119),(2315,1120),(2314,1121),(2314,1122),(2313,1122),
       (2312,1122),(2312,1123),(2312,1122)]
def require(c,w):
    if not c:raise ValueError(w)
def inspect(raw):
    s=raw.decode("utf-8",errors="replace")
    require("map_heights.tga is newer than the lossless heights" not in s,"legacy priority regression")
    hit=list(re.finditer(r"(?m)^(General [^\r\n(]+)\([^\r\n]+:england:general\):MOVING_NORMAL:\s*[^\r\n]+start\((\d+),(\d+)\):end\((\d+),(\d+)\)",s))
    paired=[((int(m[2]),int(m[3])),(int(m[4]),int(m[5]))) for m in hit]
    require(paired==list(zip(ROUTE,ROUTE[1:])),"wrong scripted audit path/unfinished return")
    require(len({m[1] for m in hit})==1,"mixed commanders in one route")
    commander=hit[0][1]
    # Positive new completion after each issuance, not a mere preview/right click.
    for i,m in enumerate(hit):
        v=s[m.end():hit[i+1].start() if i+1<len(hit) else len(s)]
        require(v.count(commander+" - locomotion finished")==1, "missing/extra completed locomotion")
    mid=s[hit[0].start():hit[-1].end()]
    require(not re.search(r"(?i)end.?turn|summer 1180|turn_number changed",mid),"possible exhausted boundary")
    return {"log_sha256":hashlib.sha256(raw).hexdigest(),"orders":[[list(s),list(t)]for s,t in paired],
            "completed_count":len(hit),"witness":commander+", Gloucester Town Militia",
            "return_tile":ROUTE[-1],"scope":"Exact same-turn return reachability only; no exact or map-wide path cost claim"}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("control",type=Path);p.add_argument("candidate",type=Path)
    a=p.parse_args()
    print(json.dumps({"control":inspect(a.control.read_bytes()),"candidate":inspect(a.candidate.read_bytes())},indent=2))
if __name__=="__main__":main()