"""Resolution and local-coast sensitivity checks; no source mutation."""
import json
import register_ne as m
import numpy as np
from scipy.optimize import differential_evolution,minimize
from scipy import ndimage as ndi

out=m.O
j=json.loads((out/'registration.json').read_text(encoding='utf-8'))
p=np.array(j['parameters']);a,land,xy,grid,truth=m.source_data();coast_ll=m.exact_coast_points()
ll=np.array([[lon,lat] for label,lat,lon in m.CORES])
startxy=m.inverse(p,ll)
bounds=[(p[0]-2,p[0]+2),(.07,.105),(-.015,.015),(p[3]-2,p[3]+2),(-.018,.018),(-.08,-.045)]
rows=[]
for name,step,xrange,band in [('coarser_grid',.05,[1790,2180],[1960,2030]),('finer_grid',.0125,[1790,2180],[1960,2030]),('local_Gulf',.025,[1940,2180],[1960,2030]),('all_coast_descriptive',.025,[1790,2180],[-999,-998])]:
    mask,signed=m.rasterize(step)
    take=(xy[:,0]>=xrange[0])&(xy[:,0]<xrange[1]);gtake=(grid[:,0]>=xrange[0])&(grid[:,0]<xrange[1])
    objective,tr,he,gg,tt=m.make_fitter(signed,step,xy[take],grid[gtake],truth[gtake],band)
    r=differential_evolution(objective,bounds,rng=2003,popsize=10,maxiter=180,tol=1e-8,x0=p,polish=False)
    r=minimize(objective,r.x,method='Powell',bounds=bounds,options={'maxiter':240,'ftol':1e-10,'xtol':1e-9})
    q=r.x;td,_=m.residuals(q,tr,coast_ll);hd,_=m.residuals(q,he,coast_ll);pos=m.inverse(q,ll)
    rows.append(dict(model=name,step=step,x_bounds=xrange,holdout_x_band=band,parameters=q.tolist(),objective=float(r.fun),train_native_errors=m.stats(td),holdout_native_errors=m.stats(hd),core_image_xy=pos.tolist(),displacements_from_0025_Ghana_holdout_model=np.linalg.norm(pos-startxy,axis=1).tolist()))
    print(json.dumps(rows[-1]),flush=True)

# Test every catalogue core in a neighbourhood covering observed model spread.
allxy=np.array([startxy]+[r['core_image_xy'] for r in rows]+[r['core_positions'] for r in j['model_stability']])
catalog=json.loads((out.parent/'catalogue.json').read_text(encoding='utf-8'));palette={tuple(r['rgb']):r['region'] for r in catalog}
core_details=[]
for i,(name,lat,lon) in enumerate(m.CORES):
    pts=allxy[:,i,:];region=j['cores'][i]['sampled_region']
    c=next(r for r in catalog if r['region']==region);color=np.array(c['rgb'])
    d=ndi.distance_transform_edt(np.all(a==color,axis=2))
    clear=[];regions=[]
    for x,y in pts:
        xx,yy=np.rint([x,y]).astype(int);regions.append(palette.get(tuple(a[yy,xx])));clear.append(float(d[yy,xx]))
    core_details.append(dict(core=name,main_region=region,ensemble_regions=sorted(set(x for x in regions if x)),ensemble_image_bbox=[float(pts[:,0].min()),float(pts[:,1].min()),float(pts[:,0].max()),float(pts[:,1].max())],max_displacement_from_main=float(np.linalg.norm(pts-startxy[i],axis=1).max()),minimum_clearance_inside_main_region=float(min(clear))))

report=dict(status='Registration sensitivity diagnostics; spread is not a positional confidence interval',models=rows,cores=core_details)
(out/'sensitivity.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(core_details,indent=2),flush=True)
