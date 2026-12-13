"""Raw 32/24-bit uncompressed/RLE TGA read/write that keeps the alpha channel exactly.
PIL ignores TGA alpha when the 2.0 footer says 'no alpha', so DLV files read as opaque there."""
import numpy as np


def read(path):
    b = open(path, 'rb').read()
    idlen, cmap, typ = b[0], b[1], b[2]
    w = b[12] | b[13] << 8
    h = b[14] | b[15] << 8
    bpp, desc = b[16], b[17]
    off = 18 + idlen + (b[5] | b[6] << 8) * (b[7] // 8 if cmap else 0)
    n = bpp // 8
    if typ == 2:
        px = np.frombuffer(b, np.uint8, w * h * n, off).reshape(h, w, n)
    elif typ == 10:
        out = bytearray(); i = off
        while len(out) < w * h * n:
            c = b[i]; i += 1
            if c & 0x80:
                out += b[i:i + n] * ((c & 0x7f) + 1); i += n
            else:
                k = (c + 1) * n; out += b[i:i + k]; i += k
        px = np.frombuffer(bytes(out[:w * h * n]), np.uint8).reshape(h, w, n)
    else:
        raise ValueError('tga type %d' % typ)
    px = px[:, :, [2, 1, 0] + ([3] if n == 4 else [])].copy()   # BGR(A) -> RGB(A)
    if not desc & 0x20:
        px = px[::-1]                                            # bottom-up -> top-down
    if n == 3:
        px = np.dstack([px, np.full((h, w), 255, np.uint8)])
    return px, dict(bpp=bpp, desc=desc)


def write(path, rgba, bpp=32):
    h, w = rgba.shape[:2]
    n = bpp // 8
    hdr = bytearray(18)
    hdr[2] = 2
    hdr[12], hdr[13], hdr[14], hdr[15] = w & 255, w >> 8, h & 255, h >> 8
    hdr[16] = bpp
    hdr[17] = 8 if n == 4 else 0                                 # bottom-up, 8 alpha bits
    px = rgba[::-1][:, :, [2, 1, 0, 3][:n]]
    footer = b'\0' * 8 + b'TRUEVISION-XFILE.\0'
    open(path, 'wb').write(bytes(hdr) + np.ascontiguousarray(px).tobytes() + footer)
