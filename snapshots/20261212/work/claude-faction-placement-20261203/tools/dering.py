"""Remove the dark round frame behind DLV shield+banner logos: flood from the transparent outside through
dark, low-saturation pixels (the ring) and clear them; feather the cut edge."""
import colorsys
from collections import deque
from PIL import Image, ImageFilter
def ringish(p):
    r,g,b,a=p
    if a<20: return True
    h,s,v=colorsys.rgb_to_hsv(r/255,g/255,b/255)
    return v<0.42 and s<0.35
def dering(im):
    im=im.convert('RGBA');w,h=im.size;px=im.load();seen=[[False]*h for _ in range(w)];q=deque()
    for x in range(w):
        for y in (0,h-1): q.append((x,y))
    for y in range(h):
        for x in (0,w-1): q.append((x,y))
    cut=set()
    while q:
        x,y=q.popleft()
        if not(0<=x<w and 0<=y<h) or seen[x][y]: continue
        seen[x][y]=True
        if not ringish(px[x,y]): continue
        cut.add((x,y))
        q.extend(((x+1,y),(x-1,y),(x,y+1),(x,y-1)))
    # pass 2: ring's lighter outer lip, grey pixels hugging the cut (up to 3 px)
    def lip(p):
        r,g,b,a=p;h,s,v=colorsys.rgb_to_hsv(r/255,g/255,b/255);return s<0.22 and v<0.66
    for _ in range(3):
        add=set()
        for x,y in cut:
            for nx,ny in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                if 0<=nx<w and 0<=ny<h and (nx,ny) not in cut and lip(px[nx,ny]): add.add((nx,ny))
        cut|=add
    a=im.getchannel('A');ap=a.load()
    for x,y in cut: ap[x,y]=0
    # soften the new edge: pixels next to cut lose some alpha
    m=Image.new('L',im.size,0);mp=m.load()
    for x,y in cut: mp[x,y]=255
    m=m.filter(ImageFilter.MaxFilter(3))
    for x in range(w):
        for y in range(h):
            if mp[x,y] and (x,y) not in cut and ap[x,y]>0: ap[x,y]=int(ap[x,y]*0.7)
    im.putalpha(a)
    # drop specks: opaque components under 12 px
    ap=a.load();seen=set()
    for x in range(w):
        for y in range(h):
            if ap[x,y]>30 and (x,y) not in seen:
                comp=[];q=deque([(x,y)]);seen.add((x,y))
                while q:
                    cx,cy=q.popleft();comp.append((cx,cy))
                    for nx,ny in ((cx+1,cy),(cx-1,cy),(cx,cy+1),(cx,cy-1)):
                        if 0<=nx<w and 0<=ny<h and (nx,ny) not in seen and ap[nx,ny]>30: seen.add((nx,ny));q.append((nx,ny))
                if len(comp)<12:
                    for cx,cy in comp: ap[cx,cy]=0
    im.putalpha(a);return im
