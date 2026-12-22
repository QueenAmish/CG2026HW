"""Small, directionally coherent patches over existing YD bank facets. No visible decoy sheet."""
import sys,math,random,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from east_shoulder_plan171 import HERE,ZONE,BODY,LOG,LAND,DRY,SH,sample,Path,read,digest,write
from scipy.spatial import cKDTree
from shapely.geometry import Point,shape
import shapely as sh
SHARDS=ZONE/'原岸碎砾和根部接点.npz'
DOC=ZONE/'原岸微地被落点.json'
def main():
    v=np.load(LAND);param=np.load(BODY);r=param['ruler'];n=param['norm'];a=param['path']
    fixed=sample(v,[1,4,5,16,17,18,26,31,32,33])
    walk=sample(v,[0,3,25,30,*range(7,16)])
    # Existing stone geometry is a protected contact surface rather than a plant bed.
    rock=sample(v,[19,20,21,34,35,36])
    water=shape(read(HERE/'园东湖实测岸线水面与问题树脚.geojson')['features'][0]['geometry'])
    obstacle=shape(read(DRY)['features'][1]['geometry'])
    hedge=np.array([d['xy']for d in read(HERE/'园东湖对岸补植控制.json')['points']]);reserve=cKDTree(hedge)
    rng=np.random.default_rng(1760485)
    nmax=17850
    loc=rng.uniform(1.,r[-1]-1,nmax)
    shift=rng.uniform(.239,1.086,nmax)
    prop=.5+.14*np.sin(loc*.62+shift*2.15)+.18*np.sin(loc*1.06-.35)+.12*np.cos(loc*3.07+shift)+.14*np.sin(loc*.157-1.5*shift)
    lightness=.53+np.sin(loc*1.07+shift*.3)*.22+.18*np.cos(.033*loc+shift*4.91)
    # Per-section metres. Work after the prior hard curb, in the existing upper dirt pocket.
    xp=np.array([np.interp(loc,r,a[:,j])for j in range(2)]).T
    out=np.array([np.interp(loc,r,n[:,j])for j in range(2)]).T
    xy=xp+(shift-1.414)[:,None]*out
    depth=sh.distance(sh.points(xy),water)
    back=sh.distance(sh.points(xy),obstacle)
    h,ix=fixed.sample(xy)
    z,ii=walk.sample(xy)
    high,rr=rock.sample(xy)
    ok=np.isfinite(h)&(h>SH+.007)&(z<h-.021)&(high<h-.002)&(depth>.213)&(back>.095)&(reserve.query(xy)[0]>.135)&(np.linalg.norm(fixed.n[ix,:2],axis=1)<.33)
    shank=ok&(rng.random(nmax)<(.001+.156*prop**3))&(depth>.41)&(back>.169)
    bed=ok&~shank&(rng.random(nmax)<(.055+.226*np.clip(1-prop,0,1)))
    select=[];sizes=[];tag=[];blocking={}
    for j in np.r_[np.flatnonzero(shank),np.flatnonzero(bed)]:
        radial=rng.uniform(.023,.052)if shank[j]else np.exp(rng.uniform(-4.89,-3.11))
        x,y=xy[j];u,w=int(np.floor(x/.165)),int(np.floor(y/.165))
        if any((x-tx)**2+(y-ty)**2<(radial+aa)**2 for ux in range(u-1,u+2)for vy in range(w-1,w+2)for tx,ty,aa in blocking.get((ux,vy),[])):continue
        blocking.setdefault((u,w),[]).append((x,y,radial))
        select.append(j);sizes.append(radial)
        tag.append((2 if rng.uniform()<.57 else 1)if shank[j]else 0)
    j=np.array(select);q=np.c_[xy[j],h[j]]
    np.savez_compressed(SHARDS,x=q,kind=np.array(tag,'i'),s=np.asarray(sizes),tint=lightness[j],norm=out[j])
    note=dict(controls=len(q),fine_stones=tag.count(0),blade_and_sedge=tag.count(1),creeping_leaf=tag.count(2),
      retained_water_clearance_m=min(depth[j]),retained_wall_support_distance=min(back[j]),
      vertical_limits_m=[min(h[j]),max(h[j])],stage=digest(BODY),source=digest(LAND),anchors=digest(SHARDS))
    write(DOC,note);print(note)
if __name__=='__main__':main()
