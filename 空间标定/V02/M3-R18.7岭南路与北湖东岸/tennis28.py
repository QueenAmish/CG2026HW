"""Restore the court over the retained public mask, preserving its outer edge and four independent playing grades."""
from sport28 import *
from patch27 import triangles
from eastgrade27 import avoidance
from scipy.interpolate import PchipInterpolator
envelope=box(-.118,-.112,76.931,33.853)
ext=Polygon(cartesian(np.array(envelope.exterior.coords)))
cell_ids=(6,8,9,11,12,14,15)
ALL=np.vstack([raw(j)for j in cell_ids]);public=triindex(ALL)
CENTER=np.array([11.14,29.61,48.26,66.94])
Y0=16.872
def smooth(a):
 x=np.clip(a,0,1);return x*x*(3.-2*x)
def prep():
 tally=0.;summary=[];boundary=[]
 for j in cell_ids:
    t0=raw(j);ps=sh.polygons(t0[:,:,:2]);where=np.flatnonzero(sh.intersects(ps,envelope))
    ret=[];kept=[];ids=[];cut=0.
    local=np.load(SR/info[j]['fname'])['t'].astype(float)
    for n in where:
        geom=ps[n]
        if geom.area<1.e-9:continue
        face=geom.intersection(envelope);aff=face.area
        if aff<1.e-8:continue
        v=triangles(geom.difference(envelope),t0[n]);cut+=aff
        kept.extend(v);ids.extend([len(ret)]*len(v));ret.append(n)
        if v:boundary.extend(sh.get_coordinates(geom.intersection(envelope.boundary)))
    if not ret:continue
    tally+=cut
    v=np.array(kept,float).reshape(-1,3,3);v[:,:,:2]=cartesian(v[:,:,:2])
    np.savez_compressed(SR/f'replace{j}.npz',drop=local[ret],v=v,owners=np.array(ids,'i'))
    summary.append(dict(index=j,key=info[j]['k'],cut=cut,source_count=info[j]['f'],affected=len(ret),retained=len(v),hold_all=bool(j in [8,14] and len(v)==0)))
    print(summary[-1],flush=True)
 assert abs(tally-envelope.area)<.003
 write(TALK/'网球场替换.json',summary)
 np.save(SR/'edgeTennis.npy',np.array(boundary))
 avoidance(ext,'tennis')
def grid(a,b,anchors,raws):
 grid=set([a,b]);grid.update(anchors)
 for x in list(np.arange(a,b,.48))+list(raws):
    if a+.004<x<b-.004 and min(abs(x-v)for v in grid)>.004:grid.add(x)
 return np.array(sorted(grid))
def surface():
 boundary=np.load(SR/'edgeTennis.npy')
 left,south,right,north=envelope.bounds
 xfine=boundary[np.minimum(abs(boundary[:,1]-south),abs(boundary[:,1]-north))<.0001,0]
 yfine=boundary[np.minimum(abs(boundary[:,0]-left),abs(boundary[:,0]-right))<.0001,1]
 xmarks=[0.,.27,.50,76.31,76.53,76.81]
 for c in CENTER:
    for side in [-1,1]:
        xmarks.extend([c+side*d for d in [5.485,5.435,4.115,4.065,.025]])
 ymarks=[.008,.257,.502,33.23,33.47,33.726,Y0]
 for side in [-1,1]:ymarks.extend([Y0+side*d for d in [11.885,11.80,11.697,6.40,6.35]])
 x=grid(left,right,xmarks,xfine);y=grid(south,north,ymarks,yfine)
 q=np.stack(np.meshgrid(x,y),axis=2).reshape(-1,2)
 launch=trun(public,q)
 assert launch.min()>12,q[launch.argmin()]
 xx,yy=q.T
 anchors=[15.746,15.797,16.047,16.502]
 target=np.full(len(xx),anchors[0])
 for i in range(3):
    d=(xx-CENTER[i]-5.74)/(CENTER[i+1]-CENTER[i]-11.48)
    target+=(anchors[i+1]-anchors[i])*smooth(d)
 target+=(yy-Y0)*.00365
 # Edge water runs toward a short slot beside the court. The measurable court envelope is retained at every outer vertex.
 w=smooth(np.minimum(xx-left,right-xx)/3.06)*smooth(np.minimum(yy-south,north-yy)/4.28)
 z=launch*(1.-w)+target*w
 g=np.c_[cartesian(q),z].astype('f')
 ids=np.arange(len(q)).reshape(len(y),len(x))
 cells=np.c_[ids[:-1,:-1].ravel(),ids[:-1,1:].ravel(),ids[1:,1:].ravel(),ids[1:,:-1].ravel()]
 f=np.r_[cells[:,[0,1,2]],cells[:,[0,2,3]]].astype('i')
 bary=q[f].mean(1)
 dx=abs(bary[:,:1]-CENTER).min(1);dy=abs(bary[:,1]-Y0)
 col=np.zeros(len(f),'i')
 play=(dx<5.485)&(dy<11.885);col[play]=1
 white=play&((dx>5.435)|((dx>4.065)&(dx<4.115))|(dy>11.80)|((dx<4.115)&(dy>6.35)&(dy<6.40))|((dy<6.4)&(dx<.025))|((dy>11.697)&(dx<.025)))
 col[white]=2
 rim=(bary[:,0]<.27)|(bary[:,0]>76.53)|(bary[:,1]<.257)|(bary[:,1]>33.47)
 col[rim]=3
 stripe=((bary[:,0]<0)|(bary[:,0]>76.81)|(bary[:,1]<.008)|(bary[:,1]>33.726))
 col[stripe]=4
 tri=g[f].astype(float);norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
 assert norm[:,2].min()>0 and abs(norm[:,2].sum()*.5-envelope.area)<.01
 area=norm[:,2]/2;absgrade=np.linalg.norm(norm[:,:2],axis=1)/norm[:,2]
 assert absgrade[play].max()<.009
 np.savez_compressed(SR/'singles28.npz',v=g,f=f,mi=col,x=x,y=y,z=z.reshape(len(y),len(x)),prior=launch.reshape(len(y),len(x)))
 meta=dict(coverage=float(sum(area)),oldcourt=tiles.area,declared_area=court.area,centers=CENTER,north=Y0,plot_area=sum(area[play]),painted=sum(area[white]),playing_slope_max=absgrade[play].max(),outskirts_slope95=np.percentile(absgrade,95),cut=float(np.max(launch-z)),fill=float(np.max(z-launch)),edges=int(np.sum(w==0)),faces=len(f))
 print(meta,flush=True);write(TALK/'英东网球地表.json',meta)
if __name__=='__main__':prep();surface()
