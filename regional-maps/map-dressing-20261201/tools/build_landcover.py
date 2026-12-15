"""Mosaic WorldCover tile fractions and sample them on the DLVA node grid (6801x3081, row 0 = south)."""
import os, sys, numpy as np, georef as g
WC=sys.argv[1]; OUT=sys.argv[2]
LAT0, NR, NC = -15, 96*40, 360*40
glob_=np.zeros((11, NR, NC), np.uint8)   # counts out of 16; 255 = no tile (ocean)
glob_[:] = 0
have=np.zeros((NR,NC),bool)
for f in os.listdir(WC):
    t=f[:-4]; a=(1 if t[0]=='N' else -1)*int(t[1:3]); o=(1 if t[3]=='E' else -1)*int(t[4:7])
    r0=(a-LAT0)*40; c0=(o+180)*40
    if r0<0 or r0+120>NR: continue
    x=np.load(os.path.join(WC,f))[:, ::-1, :]   # tile row 0 = north -> flip so row 0 = south
    glob_[:, r0:r0+120, c0:c0+120]=x; have[r0:r0+120, c0:c0+120]=True
H,W=3081,6801
out=np.zeros((11,H,W),np.uint8); cov=np.zeros((H,W),bool)
for j0 in range(0,H,256):
    jj=np.arange(j0,min(j0+256,H))
    I,J=np.meshgrid(np.arange(W),jj)
    lon,lat=g.from_logical(I/2.0, J/2.0)
    lon=(lon+180)%360-180
    r=np.clip(((lat-LAT0)*40).astype(int),0,NR-1); c=np.clip(((lon+180)*40).astype(int),0,NC-1)
    out[:, jj[0]:jj[-1]+1]=glob_[:, r, c]; cov[jj[0]:jj[-1]+1]=have[r,c]
    print(j0, flush=True) if j0%1024==0 else None
np.savez_compressed(OUT, lc=out, cov=cov)
