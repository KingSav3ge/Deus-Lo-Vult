"""List settlements with no army in a strat (garrison_restored.py input). usage: gen_empty.py STRAT MAP_REGIONS DESCR_REGIONS OUT.json"""
import sys,re,json,numpy as np
from scipy import ndimage
S,MR,DR,OUT=sys.argv[1:5]
st=open(S,encoding='latin-1').read()
b=open(MR,'rb').read();a=np.frombuffer(b,np.uint8,offset=18+b[0],count=3400*1540*3).reshape(1540,3400,3)
k=(a[...,2].astype(np.int32)<<16)|(a[...,1].astype(np.int32)<<8)|a[...,0]
t=open(DR,encoding='latin-1').read().split('\n');col={}
for i,l in enumerate(t):
    m=re.fullmatch(r'\s*(\d+)\s+(\d+)\s+(\d+)\s*\r?',l)
    if m:
        j=i-1
        while t[j].startswith(('\t',' ')):j-=1
        col[(int(m.group(1))<<16)|(int(m.group(2))<<8)|int(m.group(3))]=t[j].strip()
army=set()
for m in re.finditer(r'(?ms)^character\b([^\r\n]*?)x\s+(\d+),\s*y\s+(\d+).*?(?=^character\b|^faction\b|\Z)',st):
    if re.search(r'(?m)^army\b',m.group(0)) and re.search(r'\b(general|named character)\b',m.group(1)): army.add((int(m.group(2)),int(m.group(3))))
out=[]
for y,x in np.argwhere(k==0):
    if (int(x),int(y)) in army: continue
    nb=[int(k[y+dy,x+dx]) for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)) if int(k[y+dy,x+dx]) in col]
    if nb: out.append({'marker':[int(x),int(y)],'region':col[nb[0]]})
json.dump({'restored':out},open(OUT,'w'),indent=1);print('empty settlements',len(out))
