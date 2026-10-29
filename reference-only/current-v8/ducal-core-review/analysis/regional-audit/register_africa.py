"""Coarse screenshot-coast fit only; not geographic survey or historical borders."""
from pathlib import Path
import json,sys
sys.path.insert(0,r'C:\Users\ian_c\Documents\DLVA\artifacts\americas-region-map\.python-deps')
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
from scipy.optimize import differential_evolution,minimize
O=Path(__file__).parent
S=O.parent/'source-v8/ascendance-geography-factions-v8'
a=np.array(Image.open(S/'data/world/maps/base/map_regions.tga'))
land=~np.all(a==(41,140,233),axis=2)
coast=land&~ndi.binary_erosion(land)
y,x=np.indices(land.shape)
coast&=(x>1790)&(x<2180)&(y>955)&(y<1155)
cy,cx=np.where(coast);cx=cx[::3];cy=cy[::3]
all_cx,all_cy=cx.copy(),cy.copy()
heldout=(cx>=1960)&(cx<2030)
hold_cx,hold_cy=cx[heldout],cy[heldout]
cx,cy=cx[~heldout],cy[~heldout]
ref=np.array(Image.open(r'C:\Users\ian_c\AppData\Local\Temp\codex-clipboard-0ae4ee2a-609c-4058-8250-e851acfefa8c.png').convert('RGBA'))
rland=ref[:,:,3]>128;rland[:66]=False;rland[538:]=False
signed=ndi.distance_transform_edt(rland)-ndi.distance_transform_edt(~rland)
gy,gx=np.mgrid[960:1155:5,1800:2180:5];take=~((gx>=1960)&(gx<2030));gy=gy[take];gx=gx[take];truth=land[gy,gx]
def trans(p,x,y):return p[0]+p[1]*(x-2200)+p[2]*(y-1150),p[3]+p[4]*(x-2200)+p[5]*(y-1150)
def obj(p):
 X,Y=trans(p,cx,cy);d=ndi.map_coordinates(signed,[Y,X],order=1,mode='constant',cval=-25)
 X,Y=trans(p,gx,gy);s=ndi.map_coordinates(signed,[Y,X],order=1,mode='constant',cval=-25)
 wrong=np.where(truth,np.maximum(0,.5-s),np.maximum(0,.5+s))
 return np.mean(np.minimum(d*d,36))+1.5*np.mean(np.minimum(wrong,8))
bounds=[(515,535),(.16,.30),(-.04,.04),(290,320),(-.04,.04),(.12,.23)]
r=differential_evolution(obj,bounds,rng=333,popsize=10,maxiter=180,tol=1e-7,polish=False)
r=minimize(obj,r.x,method='Powell',bounds=bounds,options={'maxiter':300,'xtol':1e-7,'ftol':1e-7})
p=r.x;X,Y=trans(p,cx,cy);d=ndi.map_coordinates(signed,[Y,X],order=1)
HX,HY=trans(p,hold_cx,hold_cy);hd=ndi.map_coordinates(signed,[HY,HX],order=1)
X,Y=trans(p,gx,gy);agree=float(np.mean((ndi.map_coordinates(signed,[Y,X],order=1)>0)==truth))
rs=json.loads((O/'catalogue.json').read_text(encoding='utf-8'));palette={tuple(r['rgb']):r for r in rs}
cores=[('Kumasi',6.70,-1.62),('Abomey',7.19,1.99),('Old_Oyo',8.95,4.42),('Benin_City',6.34,5.63),('Ile_Ife',7.49,4.56),('Bono_Manso',7.70,-1.91),('Niani',11.37,-8.38),('Gao',16.28,-.04),('Kano',12.0,8.5),('Katsina',12.99,7.6),('Ngazargamu',12.37,12.40),('Mbanza_Kongo',-6.27,14.24),('Bigo',-.02,31.3),('Kilwa',-8.96,39.52),('Mombasa',-4.05,39.67),('Mogadishu',2.04,45.34),('Harar',9.31,42.12),('Sennar',13.55,33.57)]
matrix=np.array([[p[1],p[2]],[p[4],p[5]]]);inv=np.linalg.inv(matrix);rms=float(np.sqrt(np.mean(d*d)));uncert=int(np.ceil(rms/np.linalg.svd(matrix,compute_uv=False).min()))
results=[]
for label,lat,lon in cores:
 rx=480+lon*942/360;ry=303.5-lat*942/360
 sx,sy=inv@np.array([rx-p[0],ry-p[3]])+np.array([2200,1150]);ix=int(round(sx));iy=int(round(sy))
 region=palette.get(tuple(a[iy,ix])) if 0<=iy<a.shape[0] and 0<=ix<a.shape[1] else None
 ids=[]
 for r in rs:
  b=r['bbox_xy_image']
  if b and b[0]-uncert<=sx<=b[2]+uncert and b[1]-uncert<=sy<=b[3]+uncert:ids.append(r['region'])
 results.append(dict(core=label,latitude=lat,longitude=lon,approx_image_xy=[round(float(sx),2),round(float(sy),2)],approx_game_xy=[ix,int(a.shape[0]-1-iy)],sampled_region=region['region'] if region else None,nearby_bbox_candidates=ids,within_fitted_bounds=bool(1790<sx<2180 and 955<sy<1155)))
report=dict(status='Approximate West African coastline-only registration to supplied modern world screenshot; core positions are review candidates, never approved borders',reference_latlon_assumption='Equirectangular screenshot plot x=9..951,y=68..539, equator303.5; screenshot margin not independently certified',parameters=p.tolist(),transform='reference_xy=p0,p3+[[p1,p2],[p4,p5]] @ (source_image_xy-[2200,1150])',coast_training_samples=len(cx),coast_training_rms_reference_pixels=rms,coast_holdout_source_x_band=[1960,2030],coast_holdout_samples=len(hd),coast_holdout_rms_reference_pixels=float(np.sqrt(np.mean(hd*hd))),land_sea_agreement_training_grid=agree,fit_rms_source_pixels=uncert,source_fit_bounds_image=[1790,955,2180,1155],cores=results)
(O/'west-africa-holdout-registration.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
preview=Image.fromarray(a).crop((1790,925,2570,1450)).resize((1560,1050),Image.Resampling.NEAREST);dr=ImageDraw.Draw(preview)
for r in results:
 sx,sy=r['approx_image_xy'];px=(sx-1790)*2;py=(sy-925)*2
 if 0<=px<1560 and 0<=py<1050:
  dr.ellipse((px-5,py-5,px+5,py+5),fill='white',outline='black');dr.text((px+6,py),r['core'],fill='black',stroke_fill='white',stroke_width=1)
preview.save(O/'west-africa-holdout-core-review.preview.png')
print(json.dumps(report,indent=2))
