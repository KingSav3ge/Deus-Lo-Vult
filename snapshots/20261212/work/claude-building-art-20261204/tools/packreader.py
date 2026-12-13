"""Minimal Medieval II .pack reader (format v3: header, offset table, chunk-size table, index, LZO1X chunks)."""
import struct, lzo1x
CHUNK = 65536
class Pack:
    def __init__(s, path):
        s.path = path; f = s.f = open(path, 'rb')
        h = f.read(24)
        assert h[:4] == b'PACK'
        _, n, isz, nch, _ = struct.unpack('<5I', h[4:24])
        offs = (0,) + struct.unpack('<%dI' % (n - 1), f.read(4 * (n - 1)))
        s.chunks = struct.unpack('<%dI' % nch, f.read(4 * nch))
        idx = f.read(isz + 64)
        s.entries = {}
        for o in offs:
            off, ch, us, cs = struct.unpack_from('<4I', idx, o)
            e = idx.index(b'\0', o + 16)
            name = idx[o + 16:e].decode('latin-1')
            s.entries[name.lower().replace(chr(92), '/')] = (name, off, ch, us, cs)
    def read(s, key):
        name, off, ch, us, cs = s.entries[key]
        s.f.seek(off); raw = s.f.read(cs)
        if us == cs:
            return raw
        out = bytearray(); p = 0; k = ch
        while len(out) < us:
            c = s.chunks[k]; part = raw[p:p + c]; p += c; k += 1
            want = min(CHUNK, us - len(out))
            out += part if c == want else lzo1x.decompress(part)
        assert len(out) == us and p == cs, (key, len(out), us, p, cs)
        return bytes(out)
