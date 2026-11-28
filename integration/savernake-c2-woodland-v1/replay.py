"""Verify exact Savernake/C2 ground transformation and inverse without a map copy."""

import argparse,hashlib,json,math,stat,struct
from pathlib import Path

LEDGER="f200aba9bf62b28cde42151d52ae2103254e30e5cac520e16afd01ae5b166e74"
A="4464dd7eeb2001cefc1200e095889c7fe47172bb91771e50825eac0a5a97cdda"
B="c8eb44c4542b435d1881dbf90a9c043962047ff7cfe83950bc3c0e6cd0957620"
W,H=6801,3081
LAYER="map_ground_types.tga"
SRC=Path(__file__).absolute().parent

def require(cond,msg):
    if not cond:
        raise ValueError(msg)

def checked_words(ledger):
    require(ledger["A"]==ledger["A_inverse_virtual"]==A and ledger["B_virtual"]==B,"wrong source/target identity")
    require(ledger["changed_bytes"]==len(ledger["forward"])==len(ledger["inverse"])==43,"expected 43 byte changes")
    ordered=[]; prior=-1
    for f,i in zip(ledger["forward"],ledger["inverse"]):
        (x,y,off,pre,post)=f
        require(type(x) is type(y) is type(off) is int and
            4617<=x<=4625 and 2245<=y<=2249 and off>prior and
            off==18+3*(W*y+x) and (pre,post)==("808000","008000") and i==[x,y,off,post,pre],
            "unexpected position or non-invertible word")
        prior=off
        ordered.append((x,y,off,bytes.fromhex(pre),bytes.fromhex(post)))
    centres=sorted((x//2,y//2) for x,y,*_ in ordered if x%2==y%2==1)
    expected=sorted(tuple(x) for x in ledger["centres"])
    require(len(centres)==14 and centres==expected,"expected 14 exact logical centres")
    return ordered

def hash_native(path,words,mode="forward"):
    path=Path(path).absolute()
    require(path.resolve(strict=True)==path and path.is_file() and path.name==LAYER,"unexpected ordinary ground path")
    st=path.stat()
    require(st.st_size==18+3*W*H,"unexpected TGA size")
    base,after=(A,B) if mode=="forward" else (B,A)
    old,new=(3,4) if mode=="forward" else (4,3)
    returned=hashlib.sha256(); input_digest=hashlib.sha256()
    def update_identical(chunk):
        returned.update(chunk);input_digest.update(chunk)
    with path.open("rb") as f:
        h=f.read(18)
        require(h[:3]==b"\0\0\2" and struct.unpack_from("<HH",h,12)==(W,H)
               and h[16]==24 and not h[17]&0x30,"TGA structure or native SW orientation differs")
        update_identical(h)
        for row in words:
            left=row[2]-f.tell()
            while left:
                z=f.read(min(left,1048576))
                require(bool(z),"unexpected TGA end")
                left-=len(z);update_identical(z)
            z=f.read(3)
            require(z==row[old],"candidate preimage differs")
            input_digest.update(z);returned.update(row[new])
        while z:=f.read(1048576):
            update_identical(z)
    now=path.stat()
    require((st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)==
            (now.st_dev,now.st_ino,now.st_size,now.st_mtime_ns),"TGA changed during read")
    require(input_digest.hexdigest()==base and returned.hexdigest()==after,"whole file lock failed")
    return {"mode":mode,"source_sha256":base,"virtual_result_sha256":after,
           "bytes_each":st.st_size,"changed_bytes":43,"no_file_writes":True}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ground",type=Path)
    parser.add_argument("--inverse",action="store_true")
    args=parser.parse_args()
    raw=(SRC/"SAVERNAKE-C2-HOLD.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest()==LEDGER,"exact ledger required")
    print(json.dumps(hash_native(args.ground,checked_words(json.loads(raw)),
          mode="inverse" if args.inverse else "forward"), indent=2))
if __name__=="__main__":
    main()