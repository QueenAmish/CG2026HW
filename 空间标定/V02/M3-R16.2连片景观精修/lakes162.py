"""Restore the water-side grade from the locked R15.2 topology, with ties to the existing R16.1 path."""
from project162 import *
import numpy as np,shapely as sh
from shapely.geometry import Polygon,shape
from scipy.spatial import cKDTree
sys.path.insert(0,str(R16/"道路"))
from survey_r16 import Mesh

def smooth(s):
    v=np.clip(s,0,1)
    return v*v*(3-2*v)
def prepare():
    t=next(r["token"] for r in read(WORK/"地表索引.json") if r["key"]=="R15/CONTEXT/GROUND")
    old=np.load(WORK/"场地.npz")[t].astype(float)
    original=np.load(R152/"场地数据/湖岸显示装配.npz")
    v=original["context_v"]
    ring=original["rim_center"];n=original['rim_normal']
    boundary=Polygon(ring)
    road=shape(read(R16/"道路/路网与树根避让.geojson")["features"][0]["geometry"])
    points,ix=np.unique(old.reshape(-1,3),axis=0,return_inverse=True)
    ids=np.flatnonzero((points[:,0]>119)&(points[:,0]<146)&(points[:,1]>482)&(points[:,1]<516))
    weight=np.zeros(len(points))
    geom=sh.points(points[ids,:2])
    d=sh.distance(geom,boundary.boundary);lane=sh.distance(geom,road)
    weight[ids]=(1.-smooth((d-.63)/1.86))*smooth((lane-.42)/1.13)
    dist,vertices=cKDTree(v[:,:2]).query(points[:,:2])
    assert dist.max()<.00006
    delta=(v[vertices,2]-points[:,2])*weight;delta[abs(delta)<.00003]=0.
    after=old.copy();after[:,:,2]+=delta[ix.reshape(-1,3)]
    new=after.reshape(-1,3);active=abs(delta)>.000001
    # Each vertex is indexed by its original float32 position. No centreline or overlying slab changes.
    np.savez_compressed(DATA/"北湖接缘控制.npz",xyz=points[active].astype("f"),dz=delta[active])
    a=Mesh(old);b=Mesh(after)
    corners=.5*(ring+np.roll(ring,-1,axis=0));outward=.5*(n+np.roll(n,-1,axis=0))
    xy=corners+.35*outward
    z0=a.sample(xy)[0];z1=b.sample(xy)[0];valid=np.isfinite(z0)&np.isfinite(z1)
    height=2.5348899364471436+.223
    err0=abs(z0-height);err1=abs(z1-height)
    area=abs(np.cross(old[:,1]-old[:,0],old[:,2]-old[:,0])[:,2])*.5
    dz=(after[:,:,2]-old[:,:,2]).mean(1)
    residual=[{"i":int(i),"xy":list(xy[i]),"before_m":float(z0[i]),"after_m":float(z1[i])} for i in np.flatnonzero(valid&(err0>.068))]
    lat=np.linspace(.22,6,63)
    profiles=[]
    for i in (177,187,197,201):
        probe=corners[i]+lat[:,None]*outward[i]
        p0=a.sample(probe)[0];p1=b.sample(probe)[0]
        ok=np.isfinite(p0)&np.isfinite(p1)
        profiles.append({"i":i,"d":lat[ok],"old":p0[ok],"new":p1[ok]})
    r={"source":BASE_HASH,"reference":digest(R152/"场地数据/湖岸显示装配.npz"),"changed_nodes":int(active.sum()),
       "owner_points":int(valid.sum()),"max_pre_m":float(err0[valid].max()),"max_post_m":float(err1[valid].max()),
       "failed_pre":len(residual),"failed_post":int(sum(valid&(err1>.068))),"seams":residual,
       "min_distance_to_road":float(np.min(lane[active[ids]])),"cut_m3":float(area@np.maximum(-dz,0.)),
       "fill_m3":float(area@np.maximum(dz,0.)),"min_delta_m":float(delta.min()),"profiles":profiles}
    write(CHECK/"北湖西南岸过渡.json",r);print({k:v for k,v in r.items() if k not in ("profiles","seams")})
    assert r['failed_post']==0
if __name__=="__main__":prepare()
