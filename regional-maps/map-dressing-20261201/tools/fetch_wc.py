"""Fetch ESA WorldCover 2021 v200 per 3-degree tile at ~1/40 degree class fractions."""
import os, sys, numpy as np, rasterio
from rasterio.enums import Resampling
from concurrent.futures import ThreadPoolExecutor
os.environ.setdefault('GDAL_DISABLE_READDIR_ON_OPEN','EMPTY_DIR')
os.environ.setdefault('CURL_CA_BUNDLE','/root/.ccr/ca-bundle.crt')
OUT=sys.argv[2]; CLS=[10,20,30,40,50,60,70,80,90,95,100]
U='/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_%s_Map.tif'
def one(t):
    p=os.path.join(OUT,t+'.npy')
    if os.path.exists(p): return 0
    for k in range(4):
        try:
            with rasterio.open(U%t) as d:
                a=d.read(1,out_shape=(480,480),resampling=Resampling.nearest)
            break
        except Exception as e:
            err=e
    else:
        print('FAIL',t,err,flush=True); return 1
    b=a.reshape(120,4,120,4)
    f=np.stack([(b==c).sum((1,3)) for c in CLS]).astype(np.uint8)  # counts of 16
    np.save(p,f); return 0
ts=open(sys.argv[1]).read().split()
with ThreadPoolExecutor(24) as ex: print('fails',sum(ex.map(one,ts)))
