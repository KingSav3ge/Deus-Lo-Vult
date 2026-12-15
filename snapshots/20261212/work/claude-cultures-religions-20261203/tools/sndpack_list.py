"""List (and optionally extract) an M2TW SND.PACK sound pack (Music.idx/.dat) without running the bundled xidx.exe.
usage: python tools/sndpack_list.py <pack.idx> [--extract OUTDIR [substring ...]]
The idx: 'SND.PACK' magic, version, count, then per entry a length-prefixed path and offset/size; the layout is
probed below and printed, so check the listing before trusting an extract."""
import struct, sys, os, re

idx = sys.argv[1]; dat = idx[:-4] + '.dat'
b = open(idx, 'rb').read()
assert b[:8] == b'SND.PACK', b[:8]
# find every path string 'data/sounds/...' and the 32-bit fields around it
entries = []
for m in re.finditer(rb'data/sounds/[\x20-\x7e]+?\.(mp3|wav|ogg)', b, re.I):
    s, e = m.start(), m.end()
    pre = b[s - 24:s]
    entries.append((m.group().decode('latin-1'), s, struct.unpack('<6I', pre)))
print(len(entries), 'paths; header ints', struct.unpack('<8I', b[8:40]))
for p, s, pre in entries[:3]: print(p, s, pre)
if '--extract' not in sys.argv:
    for p, _, _ in entries: print(p)
