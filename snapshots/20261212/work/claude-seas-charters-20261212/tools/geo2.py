import csv,sys,numpy as np
from pathlib import Path
sys.path.insert(0,'tools'); import build_reveal as B, geo_check as G
rows=list(csv.DictReader(open('../claude-wincond-20261203/settlements-live.csv',encoding='utf-8')))
pos={r['region']:(float(r['lon']),float(r['lat'])) for r in rows}; new=G.new
print('csv regions not on map',[r for r in pos if r not in new][:5],'map not in csv',[r for r in new if r not in pos][:5])
am=[(new[r][0],new[r][1],pos[r],r) for r in new if r in pos and pos[r][0]<-30]
h=np.histogram([a[0] for a in am],bins=range(0,3401,100)); print(dict(zip(h[1].tolist(),h[0].tolist())))
print('am x 1100-3000',[a for a in sorted(am) if 1100<a[0]<3000][:60])
ow=sorted((new[r][0],new[r][1],pos[r],r) for r in new if r in pos and -30<=pos[r][0]<-5); print(ow)
