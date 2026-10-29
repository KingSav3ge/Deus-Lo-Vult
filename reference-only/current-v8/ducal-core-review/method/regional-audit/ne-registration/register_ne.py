"""Natural Earth CRS84 coast registration to V8; reference positions only.

Original V8 files are read, never modified. No screenshot coordinates enter the
objective. The previous screenshot fit supplies only a broad starting basin.
"""
from pathlib import Path
import argparse,csv,hashlib,json,sys
sys.path.insert(0,r'C:\Users\ian_c\Documents\DLVA\artifacts\americas-region-map\.python-deps')
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as ndi
from scipy.optimize import differential_evolution,minimize
from scipy.spatial import cKDTree

O=Path(__file__).parent
S=O.parents[1]/'source-v8/ascendance-geography-factions-v8'
BOUNDS=[1790,955,2180,1155]
CENTRE=np.array([2000,1050])
GEO=[-25.,-5.,22.,27.]
CORES=[('Ile_Ife',7.49,4.56),('Abomey',7.19,1.99),('Old_Oyo',8.95,4.42),('Benin_City',6.34,5.63),('Kumasi',6.70,-1.62),('Kano',12.,8.5),('Katsina',12.99,7.6)]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def rasterize(step):
    w=int(round((GEO[2]-GEO[0])/step))+1;h=int(round((GEO[3]-GEO[1])/step))+1
    im=Image.new('L',(w,h));dr=ImageDraw.Draw(im)
    gj=json.loads((O/'ne_50m_land.geojson').read_text(encoding='utf-8'))
    for f in gj['features']:
        g=f['geometry'];polys=[g['coordinates']] if g['type']=='Polygon' else g['coordinates']
        for rings in polys:
            outer=np.array(rings[0]);minxy=outer.min(axis=0);maxxy=outer.max(axis=0)
            if maxxy[0]<GEO[0] or minxy[0]>GEO[2] or maxxy[1]<GEO[1] or minxy[1]>GEO[3]:continue
            for i,ring in enumerate(rings):
                coords=[((x-GEO[0])/step,(GEO[3]-y)/step) for x,y in ring]
                dr.polygon(coords,fill=255 if i==0 else 0)
    mask=np.array(im)>0
    signed=ndi.distance_transform_edt(mask)-ndi.distance_transform_edt(~mask)
    signed-=np.sign(signed)*.5
    return mask,signed*step

def transform(p,xy):
    d=xy-CENTRE
    return d@np.array([[p[1],p[4]],[p[2],p[5]]])+np.array([p[0],p[3]])

def inverse(p,ll):
    return (ll-np.array([p[0],p[3]]))@np.linalg.inv(np.array([[p[1],p[4]],[p[2],p[5]]]))+CENTRE

def source_data():
    a=np.array(Image.open(S/'data/world/maps/base/map_regions.tga'))
    land=~np.all(a==(41,140,233),axis=2)
    coast=land&~ndi.binary_erosion(land)
    y,x=np.where(coast)
    take=(x>BOUNDS[0])&(x<BOUNDS[2])&(y>BOUNDS[1])&(y<BOUNDS[3])
    xy=np.column_stack((x[take],y[take])).astype(float)
    gy,gx=np.mgrid[BOUNDS[1]+3:BOUNDS[3]-3:4,BOUNDS[0]+3:BOUNDS[2]-3:4]
    grid=np.column_stack((gx.ravel(),gy.ravel())).astype(float)
    return a,land,xy,grid,land[gy.ravel(),gx.ravel()]

def initial():
    old=json.loads((O.parent/'west-africa-holdout-registration.json').read_text(encoding='utf-8'))['parameters']
    x,y=CENTRE
    rx=old[0]+old[1]*(x-2200)+old[2]*(y-1150)
    ry=old[3]+old[4]*(x-2200)+old[5]*(y-1150)
    k=360/942
    return np.array([(rx-480)*k,old[1]*k,old[2]*k,(303.5-ry)*k,-old[4]*k,-old[5]*k])

def sample(signed,step,ll):
    coords=np.array([(GEO[3]-ll[:,1])/step,(ll[:,0]-GEO[0])/step])
    return ndi.map_coordinates(signed,coords,order=1,mode='constant',cval=-10)

def make_fitter(signed,step,xy,grid,truth,holdband):
    hold=(xy[:,0]>=holdband[0])&(xy[:,0]<holdband[1])
    train=xy[~hold];held=xy[hold]
    take=~((grid[:,0]>=holdband[0])&(grid[:,0]<holdband[1]))
    gg,tt=grid[take],truth[take]
    def objective(p):
        sd=sample(signed,step,transform(p,train))
        grid_sd=sample(signed,step,transform(p,gg))
        wrong=np.where(tt,np.maximum(0,.025-grid_sd),np.maximum(0,.025+grid_sd))
        return np.mean(np.minimum(sd*sd,.6**2))+0.5*np.mean(np.minimum(wrong,.6)**2)
    return objective,train,held,gg,tt

def exact_coast_points():
    """Densify geographic coast segments at <=.01degree for native residuals."""
    gj=json.loads((O/'ne_50m_land.geojson').read_text(encoding='utf-8'));points=[]
    for f in gj['features']:
        g=f['geometry'];polys=[g['coordinates']] if g['type']=='Polygon' else g['coordinates']
        for rings in polys:
            for ring in rings:
                for a,b in zip(ring,ring[1:]):
                    a=np.array(a);b=np.array(b)
                    lo=np.minimum(a,b);hi=np.maximum(a,b)
                    if hi[0]<-23 or lo[0]>20 or hi[1]<-3 or lo[1]>24:continue
                    n=max(1,int(np.ceil(np.linalg.norm(b-a)/.01)))
                    points.append(a+(b-a)*np.arange(n+1)[:,None]/n)
    return np.concatenate(points)

def residuals(p,xy,coast_ll):
    model_xy=inverse(p,coast_ll)
    tree=cKDTree(model_xy)
    d,idx=tree.query(xy)
    return d,model_xy[idx]

def stats(d):
    if not len(d):return None
    return dict(samples=len(d),rms=float(np.sqrt(np.mean(d*d))),median=float(np.median(d)),p90=float(np.percentile(d,90)),p95=float(np.percentile(d,95)),maximum=float(d.max()))

def run(step,fast=False):
    a,land,xy,grid,truth=source_data();mask,signed=rasterize(step);start=initial();coast_ll=exact_coast_points()
    # Broad but physical bounds. Shear is allowed to expose source distortion.
    bounds=[(start[0]-2,start[0]+2),(.07,.105),(-.015,.015),(start[3]-2,start[3]+2),(-.018,.018),(-.08,-.045)]
    holdband=[1960,2030]
    obj,train,held,gg,tt=make_fitter(signed,step,xy,grid,truth,holdband)
    r=differential_evolution(obj,bounds,rng=1001,popsize=10,maxiter=120 if fast else 220,tol=1e-8,x0=start,polish=False)
    r=minimize(obj,r.x,method='Powell',bounds=bounds,options={'maxiter':300,'ftol':1e-10,'xtol':1e-9})
    p=r.x
    print(json.dumps(dict(stage='main_fit',objective=float(r.fun),parameters=p.tolist())),flush=True)
    train_d,train_near=residuals(p,train,coast_ll);held_d,held_near=residuals(p,held,coast_ll)
    core_ll=np.array([[lon,lat] for label,lat,lon in CORES]);core_xy=inverse(p,core_ll)
    variants=[]
    # Independent coastline sectors left out, plus a diagonal-only model.
    bands=[[1790,1870],[1870,1960],[2030,2100],[2100,2180]]
    for band in bands:
        objective,tr,he,g,t=make_fitter(signed,step,xy,grid,truth,band)
        rr=minimize(objective,p,method='Powell',bounds=bounds,options={'maxiter':180,'ftol':1e-9,'xtol':1e-8})
        q=rr.x;d,_=residuals(q,he,coast_ll)
        variants.append(dict(model='affine_leave_coast_band_out',holdout_x=band,parameters=q.tolist(),objective=float(rr.fun),holdout_native_pixels=stats(d),core_positions=inverse(q,core_ll).tolist()))
        print(json.dumps(dict(stage='stability',holdout=band,objective=float(rr.fun))),flush=True)
    def diag_obj(q):return obj([q[0],q[1],0,q[2],0,q[3]])
    rr=minimize(diag_obj,[p[0],p[1],p[3],p[5]],method='Powell',bounds=[bounds[i] for i in [0,1,3,5]],options={'maxiter':300,'ftol':1e-10})
    q=np.array([rr.x[0],rr.x[1],0,rr.x[2],0,rr.x[3]])
    d,_=residuals(q,held,coast_ll)
    variants.append(dict(model='axis_aligned_Ghana_holdout',holdout_x=holdband,parameters=q.tolist(),objective=float(rr.fun),holdout_native_pixels=stats(d),core_positions=inverse(q,core_ll).tolist()))
    allcore=np.array([core_xy]+[v['core_positions'] for v in variants])
    catalog=json.loads((O.parent/'catalogue.json').read_text(encoding='utf-8'));palette={tuple(r['rgb']):r['region'] for r in catalog}
    results=[]
    for k,(label,lat,lon) in enumerate(CORES):
        pos=core_xy[k];ix,iy=np.rint(pos).astype(int)
        points=allcore[:,k,:];deltas=np.linalg.norm(points-pos,axis=1)
        sampled=[]
        for xx,yy in points:
            xx,yy=np.rint([xx,yy]).astype(int)
            sampled.append(palette.get(tuple(a[yy,xx])))
        results.append(dict(core=label,latitude=lat,longitude=lon,image_xy=pos.tolist(),game_xy=[int(ix),int(a.shape[0]-1-iy)],sampled_region=palette.get(tuple(a[iy,ix])),model_ensemble_image_bbox=[float(points[:,0].min()),float(points[:,1].min()),float(points[:,0].max()),float(points[:,1].max())],maximum_model_displacement_tiles=float(deltas.max()),model_sampled_regions=sorted(set(x for x in sampled if x)),within_fitted_image_bounds=bool(BOUNDS[0]<pos[0]<BOUNDS[2] and BOUNDS[1]<pos[1]<BOUNDS[3])))
    agree=float(np.mean((sample(signed,step,transform(p,gg))>0)==tt))
    report=dict(status='Local Natural Earth50m coastline registration; approximate core review coordinates, no historical boundary certification',coordinate_system='NaturalEarth CRS84 longitude/latitude, degrees; V8 image origin top-left; game y=1519-image_y',reference_sha256=sha(O/'ne_50m_land.geojson'),source_map_sha256=sha(S/'data/world/maps/base/map_regions.tga'),source_fit_bounds_image=BOUNDS,geographic_raster_bounds=GEO,raster_step_degrees=step,transform='lon=p0+p1*(x-2000)+p2*(y-1050);lat=p3+p4*(x-2000)+p5*(y-1050)',parameters=p.tolist(),initialization='Previous screenshot fit used only to find broad optimisation basin; final objective uses NaturalEarth geographic coordinates only',coast_training_native_pixels=stats(train_d),coast_holdout_source_x_band=holdband,coast_holdout_native_pixels=stats(held_d),training_grid_land_sea_agreement=agree,cores=results,model_stability=variants,limitations=['Modern generalized coastline differs from inherited hand-edited/projection-distorted V8 geometry.','Nearest-coast residual is perpendicular distance and cannot quantify along-coast/interior location error on its own.','Coastline-only affine registration cannot prove interior place accuracy or medieval territorial extents.','Model ensemble spread is sensitivity to tested fits, not a statistical confidence interval.','Northern inland Kano/Katsina are extrapolations away from observed coast even if inside the rectangular fit bounds.'])
    (O/'registration.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    rows=[]
    for typ,ps,near,d in [('training',train,train_near,train_d),('Ghana_holdout',held,held_near,held_d)]:
        for n,((x,y),(nx,ny),dist) in enumerate(zip(ps,near,d)):
            rows.append(dict(role=typ,source_x=x,source_y=y,nearest_model_x=nx,nearest_model_y=ny,native_error=float(dist)))
    with (O/'coast-residuals.csv').open('w',newline='',encoding='utf-8') as f:
        wr=csv.DictWriter(f,fieldnames=rows[0]);wr.writeheader();wr.writerows(rows)
    preview(a,xy,p,coast_ll,results,train,held)
    print(json.dumps(dict(stage='complete',training=report['coast_training_native_pixels'],holdout=report['coast_holdout_native_pixels'],cores=results),indent=2),flush=True)

def preview(a,xy,p,coast_ll,results,train,held):
    box=[1780,940,2190,1170];scale=3
    im=Image.fromarray(a).crop(box).resize(((box[2]-box[0])*scale,(box[3]-box[1])*scale),Image.Resampling.NEAREST)
    dr=ImageDraw.Draw(im)
    def xyim(pt):return tuple((np.array(pt)-box[:2])*scale)
    pts=inverse(p,coast_ll)
    for pt in pts:
        if box[0]<=pt[0]<box[2] and box[1]<=pt[1]<box[3]:
            x,y=xyim(pt);dr.rectangle((x,y,x+1,y+1),fill=(255,255,255))
    for pt in held:
        x,y=xyim(pt);dr.rectangle((x-1,y-1,x+1,y+1),fill=(255,0,0))
    for r in results:
        x,y=xyim(r['image_xy']);dr.ellipse((x-6,y-6,x+6,y+6),fill='white',outline='black',width=2);dr.text((x+7,y-10),r['core'],fill='black',stroke_fill='white',stroke_width=2)
        b=r['model_ensemble_image_bbox'];x0,y0=xyim(b[:2]);x1,y1=xyim(b[2:]);dr.rectangle((x0,y0,x1,y1),outline='yellow',width=2)
    dr.rectangle((0,0,im.width,24),fill='white');dr.text((8,6),'V8 native RGB; white=NaturalEarth fitted coast; red=Ghana holdout coast; yellow=model sensitivity boxes',fill='black')
    im.save(O/'west-africa-registration.preview.png')

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--step',type=float,default=.025);ap.add_argument('--fast',action='store_true');args=ap.parse_args();run(args.step,args.fast)
