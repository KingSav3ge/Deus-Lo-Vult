"""Original Almohad shield geometry and normal-state renderer."""

from hashlib import sha256
import struct


SIZE = 59
HEADER = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, SIZE, SIZE, 32, 8)
FOOTER = b"\0"*8 + b"TRUEVISION-XFILE.\0"
PIN = (13968, "24cb29477d6bd35e552f9fe3ba81616e8cf317123d02675a15dc8661c2b45513")
# Integer geometry on a 4x raster. The teal field and paired gold chevrons are
# deliberately easy to distinguish in a downscaled screenshot.
OUTLINE = ((42,39),(118,22),(194,39),(183,146),(164,175),(118,213),(72,175),(53,146))
FIELD = ((51,47),(118,32),(185,47),(175,142),(156,169),(118,201),(80,169),(61,142))


def inside(px, py, vertices):
    # Signed crossing test. Integer coordinates keep the output stable across hosts.
    hit = False
    previous = vertices[-1]
    for current in vertices:
        x0,y0 = previous
        x1,y1 = current
        if (y0 > py) != (y1 > py):
            edge = (px-x0)*(y1-y0) - (x1-x0)*(py-y0)
            if (y1 > y0 and edge < 0) or (y1 < y0 and edge > 0):
                hit = not hit
        previous = current
    return hit


def sample(x,y):
    if not inside(x,y,OUTLINE):
        return None
    if not inside(x,y,FIELD):
        return 37,48,45
    if any(abs(y-base-abs(x-118)//2)<8 for base in (72,107)):
        return 251,208,82
    return (39,130,115) if x<118 else (24,108,104)


def render():
    pixels=bytearray()
    for y in range(SIZE-1,-1,-1):
        for x in range(SIZE):
            colors=[c for j in range(4) for i in range(4)
                    if (c:=sample(4*x+i,4*y+j)) is not None]
            if not colors:
                pixels.extend(b"\0"*4)
                continue
            total=len(colors)
            bgra=[(sum(c[k] for c in colors)+total//2)//total for k in (2,1,0)]
            pixels.extend((*bgra,(255*total+8)//16))
    return HEADER + pixels + FOOTER


def body_pin(b):
    return len(b), sha256(b).hexdigest()
