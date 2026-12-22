"""Join the short exposed sides of T-junctions. Only two-sided soil contacts may be closed."""
import numpy as np,shapely as sh
from walk161 import *
from grade_field161 import profile
from survey_r16 import Mesh
from shapely.geometry import shape
from collections import Counter

def run():
    rooms=sh.union_all([shape(p["geometry"]) for p in read(BUILD/"室内地表保护域.geojson")["features"]])
    with np.load(WORK/"西缘支承.npz") as d:
        groups=("a08","a09","a10","a11","a12","a13","a14","a15","a16","a17")
        parts=[d[k] for k in groups]
    for k,t in zip(groups,parts):
        if k in ("a10","a12"):t[:,:,2]=profile(t.reshape(-1,3)).reshape(-1,3)
    t=np.vstack(parts)
    # Build directed exterior half edges. Quantisation is for matching only.
    negative=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]<0
    t[negative]=t[negative][:,[0,2,1]]
    pts,ix=np.unique(np.round(t.reshape(-1,3),5),axis=0,return_inverse=True)
    idx=ix.reshape(-1,3);edges=np.stack([idx,np.roll(idx,-1,axis=1)],axis=2).reshape(-1,2)
    _,order,num=np.unique(np.sort(edges,axis=1),axis=0,return_index=True,return_counts=True)
    single=order[num==1];a=t.reshape(-1,3)[single];b=t[:,[1,2,0]].reshape(-1,3)[single]
    delta=b[:,:2]-a[:,:2]
    l=np.linalg.norm(delta,axis=1)
    count=np.where(l>.018,np.ceil(l/.16),0).astype(int)
    parent=np.repeat(np.arange(len(l)),count)
    offset=np.arange(len(parent))-np.repeat(np.cumsum(count)-count,count)
    start=offset/count[parent];stop=(offset+1)/count[parent]
    A=a[parent]+(b-a)[parent]*start[:,None];B=a[parent]+(b-a)[parent]*stop[:,None]
    mid=.5*(A+B)
    normal=(delta/np.maximum(.000001,l[:,None]))[parent][:,::-1]*[1.,-1.]
    layer=Mesh(t)
    outer,face=layer.sample(mid[:,:2]+normal*.0018)
    inside,owner=layer.sample(mid[:,:2]-normal*.0018)
    valid=(face>=0)&(owner>=0)&(abs(inside-mid[:,2])<.012)&~sh.contains_xy(rooms.buffer(.025),*mid[:,:2].T)
    def heights(X):
        tri=t[face];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        return tri[:,0,2]-np.sum(n[:,:2]*(X[:,:2]-tri[:,0,:2]),axis=1)/np.where(abs(n[:,2])<1.e-12,np.inf,n[:,2])
    gap=mid[:,2]-heights(mid)
    valid&=(gap>.0003)&(gap<.33)
    dz=np.clip(np.maximum.reduce((gap, A[:,2]-heights(A), B[:,2]-heights(B)))+.004,.006,.37)
    # Face vertical to the exposed side. Continue just below the lower top surface.
    bottomA=A.copy();bottomB=B.copy()
    bottomA[:,2]-=dz;bottomB[:,2]-=dz
    strip=np.stack([A,bottomA,bottomB,B],axis=1)[valid]
    active=mid[valid];g=gap[valid]
    x0,y0=60.824,433.874
    flag=(np.linalg.norm(active[:,:2]-[x0,y0],axis=1)<.30)
    write(OUT/"内接边细缝.json",{"test":"two-sided exposed edges; no openings or stair treads","unmatched_raw":len(single),
           "returns":len(strip),"sides_total_m":float(np.linalg.norm(strip[:,3,:2]-strip[:,0,:2],axis=1).sum()),
           "height_difference_p50_p95_max_m":np.percentile(g,[50,95,100]),"example":active[flag],"example_dz_m":g[flag]})
    np.savez_compressed(SOURCE/"内接边细缝.npz",quad=strip)
    print(len(strip),np.percentile(g,[50,95,100]),"example",active[flag],g[flag])
if __name__=="__main__":run()
