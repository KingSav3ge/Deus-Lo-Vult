"""Remove factions from EDU unit ownership lines. usage: trim_ownership.py LIVE_DATA OUT_DATA trims.txt  (faction|Unit A,Unit B)"""
import sys,re,os
L,O,T=sys.argv[1:]
raw=open(L+'/export_descr_unit.txt','rb').read(); t=raw.decode('latin-1'); nl='\r\n' if '\r\n' in t else '\n'
trim={}
for l in open(T,encoding='utf-8'):
  if l.strip() and not l.startswith('#'):
    f,us=l.strip().split('|')
    for u in us.split(','): trim.setdefault(u.strip(),set()).add(f)
lines=t.split(nl); cur=None; n=0; hit=set()
for i,l in enumerate(lines):
  m=re.match(r'^type\s+(.+?)\s*$',l)
  if m: cur=m.group(1)
  m=re.match(r'^(ownership\s+)(.*?)(\s*)$',l)
  if m and cur in trim:
    fs=[x.strip() for x in m.group(2).split(',')]
    keep=[x for x in fs if x not in trim[cur]]
    for x in fs:
      if x in trim[cur]: hit.add((cur,x))
    if len(keep)<len(fs): lines[i]=m.group(1)+', '.join(keep)+m.group(3); n+=len(fs)-len(keep)
miss=[(u,f) for u in trim for f in trim[u] if (u,f) not in hit]
assert not miss, miss
os.makedirs(O,exist_ok=True); open(O+'/export_descr_unit.txt','wb').write(nl.join(lines).encode('latin-1'))
print('removed',n)
