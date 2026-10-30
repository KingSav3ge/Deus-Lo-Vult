"""Reproduce the separately approved PE stack-reserve test copy; never launch it."""
import argparse
import hashlib
import struct
from pathlib import Path

ORIGINAL='4a4e204658a80067be9af737e4357a67b9109dc284f0c8df78acc12163cd408d'
EXPECTED='89e6e573406ebf0e35fad3a8232ac225ff394d094ac27b1427adddb8c49278aa'
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('original',type=Path);p.add_argument('new_copy',type=Path);a=p.parse_args()
    raw=a.original.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=ORIGINAL:raise ValueError('This tool only supports the inspected Oct 5 2026 build')
    if a.new_copy.exists() or a.new_copy.resolve()==a.original.resolve():raise ValueError('Output must be a new separate file')
    b=bytearray(raw);pe=struct.unpack_from('<I',b,0x3c)[0];opt=pe+24
    assert b[pe:pe+4]==b'PE\0\0' and struct.unpack_from('<H',b,pe+4)[0]==0x8664 and struct.unpack_from('<H',b,opt)[0]==0x20b
    assert struct.unpack_from('<Q',b,opt+72)[0]==1048576
    struct.pack_into('<Q',b,opt+72,67108864)
    assert [i for i,(x,y) in enumerate(zip(raw,b)) if x!=y]==[418,419]
    assert hashlib.sha256(b).hexdigest()==EXPECTED
    a.new_copy.write_bytes(b)
    print('Prepared separate 64 MiB stack test copy: '+EXPECTED)
    print('The original is unchanged. This does not fix WORLD::determine_faction_status recursion and is not a playability claim.')
if __name__=='__main__':main()
