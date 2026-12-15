from pathlib import Path
import sys,re,struct,collections,hashlib,json
w=Path(sys.argv[1]); orig=(w/'keys-before-regenerate-20261206T221845Z.dat').read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(orig)=='7e61467b23e7aeeecbe626140db03d10fe3fd7b85aea5431beae88bc62908829'.lower()
groups=('camera','battle','strat','misc','editors')
def parse(b):
 def read(fmt,p):return struct.unpack_from('<'+fmt,b,p)
 v,ns=read('II',0);assert v==67 and ns in (2,3)
 sets=[];p=8
 for i in range(ns):
  start=p;n,=read('H',p);p+=2
  name=b[p:p+2*n].decode('utf-16-le').removesuffix('\0');p+=2*n
  prefix_end=p; actions={}
  for group in groups:
   n,=read('I',p);p+=4;assert 0<n<=100
   for _ in range(n):
    off=p;k=read('10I',p);p+=40;assert all(x<=255 for x in (k[0],k[4])) and all(x in (0,1) for x in k[1:4]+k[5:10]),(off,k)
    for _ in range(9):
     n,=read('H',p);assert n<=100 and (not n or b[p+1+n]==0);p+=2+n
    q=b.index(0,p);a=b[p:q].decode('ascii');assert re.fullmatch('[a-zA-Z_0-9]+',a)
    p=q+1; actions.setdefault((group,a),[]).append((off,k))
  sets.append((name,start,p,prefix_end,actions))
 assert p==len(b)
 return sets
base=parse(orig);assert [r[0] for r in base]==['Total War Style Setup','FPS Style Setup']
vk={'BACKSPACE':8,'TAB':9,'ENTER':13,'PAUSE':19,'CAPS_LOCK':20,'ESC':27,'SPACE':32,'PAGE_UP':33,'PAGE_DOWN':34,'END':35,'HOME':36,'LEFT':37,'UP':38,'RIGHT':39,'DOWN':40,'SYSRQ':44,'INS':45,'DEL':46,'NUM_ADD':107,'NUM_SUBTRACT':109,'NUM_ENTER':147,'SCROLL_LOCK':145,'EQUALS':187,'COMMA':188,'MINUS':189,'FULL_STOP':190,'GRAVE_ACCENT':192,'OPEN_BRACKET':219,'CLOSE_BRACKET':221,'NONE':255}
vk.update({c:ord(c) for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'})
vk.update({f'F{i}':111+i for i in range(1,13)})
vk.update({f'NUM_{i}':96+i for i in range(10)})
source=collections.defaultdict(list);sect=None
for line in (w/'dlva_keyset.txt').read_text().splitlines():
 row=line.split(';')[0].split()
 if not row or row[0]=='keyset':continue
 if len(row)==1:
  if row[0]=='end': sect=None
  else: assert row[0] in groups;sect=row[0]
  continue
 assert sect
 action,*fields=row
 pairs=[];flags=[0,0]
 for token in fields:
  if token in vk:pairs.append([vk[token],0,0,0])
  elif token in ('ALT','CTRL','SHIFT'):pairs[-1][('ALT','CTRL','SHIFT').index(token)+1]=1
  elif token in ('hidden','repeating'):flags[('hidden','repeating').index(token)]=1
  else:raise ValueError(token)
 assert 1<=len(pairs)<=2,(action,pairs)
 if len(pairs)==1:pairs.append([255,0,0,0])
 source[(sect,action)].append(tuple(pairs[0]+pairs[1]+flags))
_,start,end,prefix,actions=base[0]
copy=bytearray(orig[prefix:end]);delta=[]
for ident,v in source.items():
 assert ident in actions and len(actions[ident])==len(v),(ident,actions.get(ident))
 for (p,old),new in zip(actions[ident],v):
  if old!=new:delta.append((ident,old,new))
  struct.pack_into('<10I',copy,p-prefix,*new)
name='Modern Style Setup (DLVA)'
namebytes=(name+'\0').encode('utf-16-le')
out=orig[:4]+struct.pack('<I',3)+struct.pack('<H',len(namebytes)//2)+namebytes+copy+orig[start:]
checked=parse(out);assert [r[0] for r in checked]==[name,'Total War Style Setup','FPS Style Setup']
assert out[checked[1][1]:]==orig[start:]
for k,v in source.items():assert [x[1] for x in checked[0][4][k]]==v
assert all([x[1] for x in checked[0][4][k]]==[x[1] for x in val] for k,val in actions.items() if k not in source)
(w/'native-modern-candidate.dat').write_bytes(out)
(w/'native-modern-candidate.json').write_text(json.dumps({'sha256':sha(out),'baseline_sha256':sha(orig),'actions':sum(map(len,source.values())),'changed':len(delta),'not_specified':[list(k) for k in actions if k not in source],'delta':delta},indent=2))
print('candidate',sha(out),'mapped',sum(map(len,source.values())),'changed',len(delta),'preserved extras',[k for k in actions if k not in source])
