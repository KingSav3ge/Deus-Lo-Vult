from pathlib import Path
import hashlib,re,sys,difflib,json
from PIL import Image
m,w=map(Path,sys.argv[1:]);s=m/'data/world/maps/campaign/imperial_campaign/descr_strat.txt'; raw=s.read_bytes(); h=lambda b:hashlib.sha256(b).hexdigest()
assert h(raw)=='f3a1e185fab0fd033c24f569c2db98e578a6220c9a4583aad9f0bf61e5f4178d'
t=raw.decode('latin-1'); scene,sep,tail=t.partition('; >>>> start of regions section')
assert sep
facs=list(re.finditer(r'(?m)^faction ([a-z_]+),[^\r\n]+',scene))
spans={f[1]:(f.start(),facs[i+1].start() if i+1<len(facs) else len(scene)) for i,f in enumerate(facs)}
a,b=spans['kerman_seljuks']; c,e=spans['hormuz']; assert b<c
k,ho=scene[a:b],scene[c:e]
def settlements(v):
 for x in re.finditer(r'(?m)^settlement(?:[ \t]+castle)?[ \t]*\r?\n',v):
  depth=0;seen=False
  for ln in re.finditer(r'[^\n]*\n?',v[x.end():]):
   tx=ln[0].partition(';')[0]; depth+=tx.count('{')-tx.count('}');seen|='{' in tx
   if seen and depth==0:break
  y=x.end()+ln.end(); payload=v[x.start():y]
  keys=re.findall(r'(?m)^\s*region\s+(\w+)',payload);assert len(keys)==1
  yield keys[0],x.start(),y,payload
ks,hs=list(settlements(k)),list(settlements(ho))
assert [x[0] for x in ks]==['Kerman_Province'];assert [x[0] for x in hs]==['Hormuz_Province','Jiroft_Province']
sp=hs[1]; assert len(list(re.finditer(r'(?m)^\s*region\s+Jiroft_Province\s*$',scene)))==1
actor='character\tAli Hurmuzi, general, male, age 30, x 3299, y 723'
replacement=actor.replace('3299, y 723','3294, y 702')
assert ho.count(actor)==1 and scene.count(actor)==1
x,y=3294,702
base=m/'data/world/maps/base'
def px(k,x,y,scale=1):
 im=Image.open(base/('map_'+k+'.tga'));return im.getpixel((x*scale,im.height-1-y*scale))
assert px('regions',x,y)==(87,148,71) and px('features',x,y)==(0,0,0)
assert px('ground_types',x,y,2)==(128,128,64) and px('heights',x,y,2)==(18,18,18)
assert not re.search(r'\bx\s+3294,\s*y\s+702\b',t)
assert not re.search(r'(?m)^\s*watchtower\s+3294\s+702\b',t)
nl='\r\n' if '\r\n' in t else '\n'
newk=k[:ks[-1][2]]+nl+sp[3]+k[ks[-1][2]:]
newho=(ho[:sp[1]]+ho[sp[2]:]).replace(actor,replacement)
scene2=scene[:a]+newk+scene[b:c]+newho+scene[e:]
assert [x[0] for x in settlements(newk)]==['Kerman_Province','Jiroft_Province']
assert [x[0] for x in settlements(newho)]==['Hormuz_Province']
assert [x[3] for x in settlements(newk)][1]==sp[3]
assert len(list(settlements(scene2)))==len(list(settlements(scene)))==950
assert sorted(re.findall(r'(?m)^\s*region\s+(\w+)',scene))==sorted(re.findall(r'(?m)^\s*region\s+(\w+)',scene2))
actors=lambda a:re.findall(r'(?m)^character\b[^\r\n]*',a)
assert actors(scene.replace(actor,replacement))==actors(scene2)
units=lambda a:re.findall(r'(?m)^\s*unit\s+[^\r\n]*',a)
assert units(scene)==units(scene2)
out=(scene2+sep+tail).encode('latin-1')
(w/'descr_strat.JIROFT-CANDIDATE.txt').write_bytes(out)
diff=''.join(difflib.unified_diff(t.replace('\r\n','\n').splitlines(True),out.decode('latin-1').replace('\r\n','\n').splitlines(True),fromfile='live/descr_strat.txt',tofile='review-only/descr_strat.txt',n=3))
(w/'JIROFT-OWNERSHIP-REVIEW.diff').write_text(diff,encoding='utf-8')
(w/'JIROFT-CANDIDATE-RECEIPT.json').write_text(json.dumps(dict(status='REVIEW_ONLY_NOT_INSTALLED',before=h(raw),candidate=h(out),region='Jiroft_Province',existing_owner='hormuz',proposed_owner='kerman_seljuks',preserved_both_capitals=True,moved_existing_hormuz_general_from=[3299,723],moved_existing_hormuz_general_to=[3294,702],checks=['city/port/geometry unchanged','950 distinct settlement IDs unchanged','exact settlement payload preserved','all armies and character records preserved except one actor relocation','destination in Hormuz raster, ground (128,128,64), positive height sample, no feature, no start actor/watchtower at point','regions/watchtower/diplomacy tail byte identical'],hold=['Require exact receiving-source claim and confirm no concurrent faction/family work','Provide a Kerman-side starting Jiroft garrison meeting approved faction/unit rules before installation','Verify candidate tile access and pathfinding with 1180 fresh starts for Kerman and Hormuz','Validate both faction capitals, actor/army presence, Jiroft ownership, objective reference resolution, end-turn and isolated save/reload']),indent=2),encoding='utf-8')
assert h(s.read_bytes())==h(raw)
print('Staged only',h(out),len(diff))
