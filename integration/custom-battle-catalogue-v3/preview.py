"""Render original, procedural battlefield illustrations without reference pixels."""
from hashlib import sha256
from random import Random
from struct import pack
from zlib import compress, crc32

W, H = 256, 128
HEADER = bytes.fromhex("000002000000000000000000000180001800")
# Sky, far ridge, near land, relief, foreground vegetation.
SCENES = {
    "Scottish Glen": ("99aeb8", "566a78", "455944", 29, "pine"),
    "Spanish Plain": ("b9d1da", "a78b67", "a09059", 5, "grass"),
    "Tuscany": ("c2bfb3", "9c876d", "728045", 15, "cypress"),
    "Black Forest": ("95adb6", "637c78", "334e3d", 25, "pine"),
    "Swiss Alp": ("90abc0", "607f99", "53686a", 46, "snow"),
    "Morocco": ("ccad83", "a47961", "987150", 25, "scrub"),
    "Saharan Sands": ("d5bd97", "c69d68", "af794b", 14, "dune"),
    "The Sea of Grass": ("b7c1c0", "a5a292", "85824f", 4, "grass"),
    "Lebanon": ("afbdcc", "937f80", "7b6c50", 32, "cedar"),
    "Eifel Mountains": ("aabec3", "68787b", "5b684c", 16, "pine"),
    "Carpathia": ("a7b4cc", "656b84", "45604d", 34, "pine"),
    "Palm Beach": ("b4c4be", "7ba592", "c0a574", 5, "palm"),
    "Mayan Jungle": ("adc0b0", "687d5b", "3f6546", 19, "jungle"),
    "Valley of Mexico": ("a8bbca", "757b93", "756f4b", 39, "scrub"),
    "Highlands": ("9faab8", "7d7587", "646a53", 32, "grass"),
    "Andalusia": ("c7c3b2", "aa9075", "888154", 16, "olive"),
    "Lombardy": ("aebcc3", "788691", "6d8154", 8, "poplar"),
    "River Seine": ("b2c1c6", "859685", "627951", 11, "seine"),
    "River Jordan": ("c3bfa1", "9b856d", "9f905d", 21, "jordan"),
    "River Po": ("b9c3c5", "88948f", "7b885c", 8, "po"),
}


def rgb(hex_value):
    return tuple(bytes.fromhex(hex_value))


def mix(a, b, weight):
    return tuple((p*(100-weight)+q*weight)//100 for p,q in zip(a,b))


def lit(color, level):
    return tuple(max(0,min(255,c+level)) for c in color)


def waves(rng, base, amplitude, spacing):
    knots = [rng.randrange(-amplitude,amplitude+1) for _ in range(W//spacing+2)]
    values = []
    for x in range(W):
        i,n = divmod(x,spacing)
        # Integer smoothstep keeps the recipe reproducible across interpreters.
        t = n*n*(3*spacing-2*n)*256//spacing**3
        values.append(base + (knots[i]*(256-t)+knots[i+1]*t)//256)
    return values


def land_shape(rng, relief, style):
    ridge = waves(rng, 64, relief*3//5, 42)
    detail = waves(rng, 0, max(2,relief//4), 13)
    if style == "snow":
        # A broken Alpine skyline with distinct high shoulders.
        detail = [d - max(0,28-abs(x-59)) - max(0,37-abs(x-172))
                  for x,d in enumerate(detail)]
    if style == "dune":
        ridge = waves(rng,69,13,58)
    return [max(19,min(82,v+d)) for v,d in zip(ridge,detail)]


def draw(label):
    sky_hex, far_hex, land_hex, relief, style = SCENES[label]
    sky, far, land = map(rgb,(sky_hex,far_hex,land_hex))
    rng = Random(int.from_bytes(sha256(label.encode("ascii")).digest()[:8],"big"))
    ridge = land_shape(rng,relief,style)
    shoulder = waves(rng, 80, max(4,relief//3), 57)
    foreground = waves(rng, 96, 8, 52)
    cloud = [waves(rng, baseline, 8, pace) for baseline,pace in [(22,61),(37,39),(48,27)]]
    river = style in {"po","seine","jordan"}
    curves = {"po":(71,171,117,30),"seine":(165,32,148,40),"jordan":(124,202,62,19)}
    pixels = [[(0,0,0)]*W for _ in range(H)]

    for y, line in enumerate(pixels):
        depth = max(0,y-70)
        for x in range(W):
            grain = rng.randrange(-3,4)
            light = (1 if x<130 else -1)*abs(x-130)//27
            if y<ridge[x]:
                color = mix(lit(sky,-14),lit(sky,29),min(100,y*2))
                for wisps in cloud:
                    gap = abs(y-wisps[x])
                    if gap<4:
                        color = mix(color,(223,223,210),(4-gap)*(4+max(0,105-abs(x-135))//20))
            elif y<shoulder[x]:
                color = mix(far, sky, 19)
                shade = (ridge[max(0,x-3)]-ridge[x])*2
                color = lit(color, max(-23,min(24,shade)))
                if style=="snow" and y<ridge[x]+max(2,(63-ridge[x])//2):
                    color = mix(color,(221,229,231),75)
            else:
                shade = (shoulder[max(0,x-2)]-shoulder[x])*2
                growth = ((x*29+y*11+x*y*3)%29-14)*depth//75
                color = lit(land,shade+growth-depth//3)
                if style=="palm" and y<foreground[x]+5:
                    color = lit((84,137,135),min(25,(y-70)//2))
                    if (y+2*(x//38))%6==0:
                        color = lit(color,10)
                elif y>foreground[x]:
                    color = mix(color,lit(land,10),38)
                elif style=="dune":
                    color = mix(color,far, min(72, (shoulder[x]+33-y)*2))
                if river and y>=81:
                    head,mid,tail,width = curves[style]
                    t=y-81
                    center=(head*(46-t)**2+2*mid*t*(46-t)+tail*t*t)//46**2
                    bank=2+(t*width//46)
                    if abs(x-center)<=bank:
                        water = {"po":(87,125,128),"seine":(76,126,140),"jordan":(89,122,117)}[style]
                        color=lit(water,8 if (x//11+y)%5==0 else -t//9)
                    elif abs(x-center)<=bank+2:
                        color=mix(color,(174,157,115),37)
            line[x] = lit(color,grain+light)

    def dot(x,y,c):
        if 0<=x<W and 0<=y<H:
            pixels[y][x]=mix(pixels[y][x],c,84)

    def stroke(x,y,ex,ey,color,weight=1):
        steps=max(abs(ex-x),abs(ey-y),1)
        for i in range(steps+1):
            xx,yy=x+(ex-x)*i//steps,y+(ey-y)*i//steps
            for off in range(weight):
                dot(xx+off,yy,color)

    def crown(x, y, size, tall, color):
        for dy in range(-tall,tall+1):
            for dx in range(-size,size+1):
                if (dx*tall)**2+(dy*size)**2<=size**2*tall**2:
                    dot(x+dx,y+dy,lit(color, ((dx*5+dy*3)%9)-dy))

    if style=="palm":
        for x,y,height,direction in [(32,118,45,1),(44,116,30,-1),(208,112,40,-1),(229,110,28,1)]:
            top=x+direction*5
            stroke(x,y,top,y-height,(77,66,52),3)
            for off,drop in [(-21,6),(-17,-3),(-9,-7),(0,-9),(10,-7),(17,-1),(22,7)]:
                stroke(top,y-height,top+off//2,y-height+drop//2-3,(53,91,66),2)
                stroke(top+off//2,y-height+drop//2-3,top+off,y-height+drop,(53,83,60),2)
    elif style!="dune":
        count = {"jungle":79,"pine":58,"cedar":29,"cypress":27,"grass":42,
                 "snow":17,"scrub":23,"olive":35,"poplar":39}.get(style,30)
        trees = sorted((rng.randrange(4,W-4),rng.randrange(78,H+5)) for _ in range(count))
        for x,y in sorted(trees,key=lambda p:p[1]):
            if y<shoulder[x]+4:
                continue
            if river and pixels[min(y,H-1)][x][1]-pixels[min(y,H-1)][x][0]>26:
                continue
            size = 2 + (y-78)//10
            color=lit(land,-28+rng.randrange(-13,8))
            if style in {"pine","snow","cedar"}:
                ht=size*(3 if style=="cedar" else 4)+rng.randrange(5)
                stroke(x,y,x,y-ht,(62,55,43))
                for j in range(2,ht):
                    dx=1+(j*size)//ht
                    lip=dx if j%4<3 else max(1,dx-2)
                    for k in range(-lip,lip+1):
                        dot(x+k,y-ht+j,lit(color,-abs(k)*2))
            elif style in {"grass","scrub"}:
                for dx in (-size//2,1,size//2):
                    stroke(x,y,x+dx,y-max(1,size//2),lit(color,9))
            else:
                tall=2*size if style in {"cypress","poplar"} else size
                width=max(2,size//2) if style in {"cypress","poplar"} else size
                stroke(x,y,x,y-2*size,lit(color,-4))
                crown(x,y-size-tall,width,tall,color)
    # Gentle dark corners keep the panels legible against the menu.
    for y,line in enumerate(pixels):
        for x,color in enumerate(line):
            dark=((2*x-W)**2*8//W**2+(2*y-H)**2*6//H**2)
            tone=lit(color,-dark)
            # Independent, low-amplitude pigment variation avoids a flat palette.
            line[x]=tuple(max(0,min(255,c+((x*(7+2*i)+y*(5+i)+x*y)%7)-3))
                          for i,c in enumerate(tone))
    return HEADER+bytes(c for line in reversed(pixels) for r,g,b in line for c in (b,g,r))


def sheet(panels):
    """Lossless 4 by 5 contact sheet, in catalogue order."""
    gap=4
    sw,sh=W*4+gap*5,H*5+gap*6
    image=bytearray(bytes((19,23,26))*(sw*sh))
    for i,body in enumerate(panels):
        panel_y,panel_x=divmod(i,4)
        x=gap+panel_x*(W+gap)
        for y in range(H):
            start=18+3*(H-1-y)*W
            bgr=body[start:start+3*W]
            target=3*((gap+panel_y*(H+gap)+y)*sw+x)
            image[target:target+3*W:3]=bgr[2::3]
            image[target+1:target+3*W:3]=bgr[1::3]
            image[target+2:target+3*W:3]=bgr[0::3]
    def chunk(name,data):
        return pack(">I",len(data))+name+data+pack(">I",crc32(name+data))
    scan=b"".join(b"\0"+image[y*sw*3:(y+1)*sw*3] for y in range(sh))
    return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",pack(">IIBBBBB",sw,sh,8,2,0,0,0))
            +chunk(b"IDAT",compress(scan,9))+chunk(b"IEND",b""))
