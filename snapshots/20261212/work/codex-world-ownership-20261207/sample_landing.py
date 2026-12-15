from PIL import Image
from pathlib import Path
import collections,csv,re,sys
m=Path(sys.argv[1]); w=Path(sys.argv[2]); p=m/'data/world/maps/base'
r={k:Image.open(p/f'map_{k}.tga') for k in ('regions','features','ground_types','heights')}
s=(m/'data/world/maps/campaign/imperial_campaign/descr_strat.txt').read_text('latin1')
bycoord=[(int(x),int(y)) for x,y in re.findall(r'\bx\s+(\d+),\s*y\s+(\d+)\b',s)]
bycoord+= [(int(x),int(y)) for x,y in re.findall(r'(?m)^\s*(?:watchtower|fort)\s+(\d+)\s+(\d+)\b',s)]
def px(name,x,y,s=1):return r[name].getpixel((x*s,r[name].height-1-y*s))
for centre,y0,want in [(2587,1026,(58,173,177)),(2535,976,(222,111,39)),(2559,976,(226,125,234)),(2730,795,(133,122,169)),(2755,799,(24,52,212))]:
 print('centre',centre,y0,want)
 for y in range(y0-4,y0+5):
  line=[]
  for x in range(centre-4,centre+5):
   if px('regions',x,y)!=want or px('features',x,y)!=(0,0,0) or (x,y) in bycoord: continue
   if px('heights',x,y,2)[0]<4:continue
   line.append((x,y,px('heights',x,y,2)[0],px('ground_types',x,y,2)))
  print(line)


