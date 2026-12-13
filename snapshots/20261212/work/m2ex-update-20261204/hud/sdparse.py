import re,struct,sys
def parse_bin(p):
    d=open(p,'rb').read()
    pages=[m.group(0).decode() for m in re.finditer(rb'[A-Za-z_0-9]+\.tga',d)]
    out={}
    for m in re.finditer(rb'(....)([A-Z][A-Z0-9_]{2,80})',d):
        n=struct.unpack('<I',m.group(1))[0]; name=m.group(2)
        if n!=len(name): continue
        o=m.end()
        pg,x0,x1,y0,y1,a=struct.unpack('<6h',d[o:o+12])
        if not(0<=pg<len(pages)): continue
        out[name.decode()]=(pages[pg],x0,y0,x1-x0+1,y1-y0+1)
    return out
def parse_xml(p):
    t=open(p,encoding='latin-1').read(); out={}; page=None
    for m in re.finditer(r'<page file="([^"]+)"|<sprite name="([^"]+)" x="(-?\d+)" y="(-?\d+)" w="(\d+)" h="(\d+)"',t):
        if m.group(1): page=m.group(1)
        else: out[m.group(2)]=(page,)+tuple(int(m.group(i)) for i in range(3,7))
    return out
if __name__=='__main__':
    a=parse_bin(sys.argv[1]); b=parse_xml(sys.argv[2])
    print(len(a),'bin sprites',len(b),'xml sprites')
    diff=[k for k in a if k in b and a[k]!=b[k]]
    print('DIFFER',len(diff))
    for k in sorted(diff): print(k,'DLV',a[k],'LIVE',b[k])
    print('ONLY DLV:',sorted(k for k in a if k not in b))
