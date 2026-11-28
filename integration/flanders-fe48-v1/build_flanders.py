"""Original FE48 Flanders lion for an isolated review. No game assets are read."""
import argparse
from hashlib import sha256
from pathlib import Path

SIDE = 59
PER_PIXEL = 4
ROOT = "data/menu/symbols/fe_buttons_48"
SUFFIXES = ("", "_grey", "_roll", "_select")
PREFIX = "symbol48_flanders"
FIELDS = (
    ((234,192,83), (138,93,35), (41,31,25), (20,21,21)),
    ((165,162,150), (99,97,90), (62,62,60), (53,54,53)),
    ((255,225,120), (190,135,52), (66,42,24), (20,21,21)),
    ((255,212,93), (171,101,28), (103,58,24), (19,18,19)),
)
HEADER = bytes.fromhex("0000020000000000000000003b003b002008")
FOOTER = bytes(8)+b"TRUEVISION-XFILE.\0"
OUTER = ((9,7),(17,5),(42,5),(50,7),(51,28),(49,37),(43,46),(29,55),
         (16,46),(10,37),(8,28))
INNER = ((12,9),(20,8),(39,8),(47,9),(48,27),(46,36),(41,43),(29,51),
         (18,43),(13,36),(11,27))
# An original silhouette assembled from head, mane and trunk, paws and tail.
LION = (
    ((32,29),(34,34),(32,38),(28,42),(25,40),(26,36),(22,34),(22,30),
     (21,27),(23,23),(27,20),(30,21),(31,24),(30,26)),
    ((17,18),(22,17),(23,15),(24,12),(27,15),(29,14),(30,18),(28,22),
     (24,24),(20,23),(22,21),(18,21),(16,20)),
    ((23,25),(19,26),(15,23),(15,21),(13,21),(12,23),(14,25),
     (16,29),(21,31),(25,28)),
    ((25,26),(23,30),(24,32),(19,34),(17,33),(15,34),(16,37),(20,37),
     (27,34),(29,30)),
    ((29,31),(34,34),(34,38),(30,41),(29,44),(25,44),(23,46),
     (25,48),(30,47),(32,44),(36,42),(37,38),(34,34)),
    ((26,35),(28,37),(24,40),(24,44),(21,46),(17,45),(18,43),
     (20,43),(20,39),(23,36)),
    ((32,34),(37,35),(41,32),(43,28),(43,24),(40,20),(38,18),
     (41,15),(43,13),(43,11),(40,12),(37,14),(36,19),(39,24),
     (40,27),(38,31),(35,32),(32,31)),
)
EYE = ((22,17),(24,16),(25,18),(23,19))
TONGUE = ((18,20),(23,20),(22,22),(17,22),(15,21))
CLAW = ( ((13,22),(14,23),(13,24),(11,23)),
         ((16,33),(18,34),(17,35),(15,35)), ((25,46),(26,47),(25,48),(23,47)) )


def coverage_mask():
    """Classify 4x4 integer subsamples into transparent, field, rim or motif."""
    art = (OUTER, INNER, *LION, EYE, TONGUE, *CLAW)
    # Twice-scaled coordinates leave each sample at a pixel subdivison center.
    scale = PER_PIXEL*2
    polygons = [tuple((x*scale,y*scale) for x,y in p) for p in art]

    def hit(polygon,x,y):
        inside = False
        for (ax,ay),(bx,by) in zip(polygon,polygon[1:]+polygon[:1],strict=True):
            if (ay>y)!=(by>y):
                # Use an exact signed cross product instead of float ray casting.
                cross = (x-ax)*(by-ay)-(bx-ax)*(y-ay)
                if (cross<0 and by>ay) or (cross>0 and by<ay):
                    inside = not inside
        return inside

    def classify(x,y):
        if not hit(polygons[0],x,y):
            return 0
        if not hit(polygons[1],x,y):
            return 1
        if hit(polygons[-5],x,y):
            return 2
        if any(hit(p,x,y) for p in polygons[-4:]):
            return 4
        return 3 if any(hit(p,x,y) for p in polygons[2:-5]) else 2

    return tuple(tuple(classify(px*scale+2*dx+1,py*scale+2*dy+1)
                 for dy in range(PER_PIXEL) for dx in range(PER_PIXEL))
                 for py in range(SIDE) for px in range(SIDE))


def encode_state(mask, state):
    high, low, border, ink = FIELDS[state]
    raw = bytearray()
    accent = (120,118,112) if state==1 else (158,56,29)
    for y in range(SIDE-1,-1,-1):
        for x in range(SIDE):
            t = min(100, max(0, y*2 + (x-28)**2//80 - 12))
            field = tuple((a*(100-t)+b*t)//100 for a,b in zip(high,low))
            rim = border
            if state==3 and y<42:
                rim = (246,210,115)
            palette = (None,rim,field,ink,accent)
            colors = [palette[i] for i in mask[y*SIDE+x] if i]
            count = len(colors)
            if count:
                rgb = tuple((sum(c[i] for c in colors)+count//2)//count for i in range(3))
                alpha = (count*255 + 8)//16
                raw.extend((*reversed(rgb),alpha))
            else:
                raw.extend(bytes(4))
    return HEADER+raw+FOOTER


def build():
    mask = coverage_mask()
    return {f"{ROOT}/{PREFIX}{suffix}.tga": encode_state(mask, i)
            for i,suffix in enumerate(SUFFIXES)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_scratch_directory",type=Path)
    args=parser.parse_args()
    args.new_scratch_directory.mkdir()
    for name,body in build().items():
        dst=args.new_scratch_directory/name
        dst.parent.mkdir(parents=True,exist_ok=True)
        with dst.open("xb") as stream:
            stream.write(body)
        print(f"{sha256(body).hexdigest()} {len(body)} {name}")


if __name__=="__main__":
    main()
