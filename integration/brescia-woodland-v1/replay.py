"""Verify exact Brescia/Savernake ground transformation and inverse without a map copy."""

import argparse,hashlib,json,struct
from pathlib import Path

LEDGER="d96802f020902b9819f0fb8d260843c09fd652d3cce6c5af29cf28d576377272"
A="c8eb44c4542b435d1881dbf90a9c043962047ff7cfe83950bc3c0e6cd0957620"
B="9adc3ed88bb48624b86472234293db2458944c58690ae153c4b6a49342e96fa3"
W,H=6801,3081
LAYER="map_ground_types.tga"
SRC=Path(__file__).absolute().parent

def require(cond,msg):
    if not cond:
        raise ValueError(msg)

def checked_words(ledger):
    require(ledger["before"]==ledger["inverse"]==A and ledger["after"]==B,"wrong source/target identity")
    require(len(ledger["forward"])==len(ledger["rollback"])==61,"expected 61 byte changes")
    ordered=[]; prior=17
    for row, inverse in zip(ledger["forward"],ledger["rollback"],strict=True):
        x,y=row["raw_xy"]; off=row["offset"]; pre=row["old_hex"]; post=row["new_hex"]
        require(type(x) is type(y) is type(off) is int and row["region"]=="brescia" and
            5015<=x<=5029 and 2039<=y<=2046 and off>prior and
            off==18+3*(W*y+x) and (pre,post)==("808000","008000") and
            inverse=={**row,"old_hex":post,"new_hex":pre},"unexpected position or non-invertible word")
        prior=off
        ordered.append((x,y,off,bytes.fromhex(pre),bytes.fromhex(post)))
    require(sum(x%2==1 and y%2==1 for x,y,*_ in ordered)==17,"expected 17 logical centres")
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
           "bytes_each":st.st_size,"changed_bytes":61,"no_file_writes":True}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ground",type=Path)
    parser.add_argument("--inverse",action="store_true")
    args=parser.parse_args()
    raw=(SRC/"BRESCIA-ONLY-LEDGER.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest()==LEDGER,"exact ledger required")
    print(json.dumps(hash_native(args.ground,checked_words(json.loads(raw)),
          mode="inverse" if args.inverse else "forward"), indent=2))
if __name__=="__main__":
    main()