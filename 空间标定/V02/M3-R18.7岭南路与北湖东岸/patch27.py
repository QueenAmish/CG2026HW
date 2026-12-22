from pit27 import *
from shapely.ops import nearest_points
import math
def pieces(g):
 return [t for t in sh.get_parts(g)if t.geom_type=='Polygon' and t.area>1.e-9]
def triangles(f,t):
 if f.is_empty or f.area<1e-9:return []
 v=sh.get_coordinates(sh.get_parts(sh.constrained_delaunay_triangles(f))).reshape(-1,4,2)[:,:3]
 if not len(v):return []
 w=np.dstack([v,height(np.tile(t[None,:,:],(v.size//2,1,1)),v.reshape(-1,2)).reshape(-1,3)])
 n=np.cross(w[:,1]-w[:,0],w[:,2]-w[:,0])[:,2];w[n<0]=w[n<0,::-1]
 return list(w[abs(n)>1e-8])
def source(i):return np.load(TEMP/ds['ground'][i]['file'])['t'].astype(float)
def edges():
 target=np.load(TEMP/'pit.npz');patch=target['t'].astype(float);labels=target['mi']
 hards=np.vstack([source(i) for i in (49,56)]);parts=np.stack([source(48).min((0,1)),source(55).max((0,1))])
 hp=sh.polygons(hards[:,:,:2]);hit=sh.intersects(hp,region.buffer(.25));water=sh.union_all(hp[hit]).buffer(.00015,quad_segs=2).buffer(-.00015,quad_segs=2)
 assert core.intersection(water).area<.001
 # Exclude true road ledger completely, retaining its flags and kerbs.
 shape=sh.union_all(sh.polygons(patch[:,:,:2])).union(core).buffer(.00015,quad_segs=1).buffer(-.00015,quad_segs=1)
 q=[];m=[];total=0
 for i in (48,55):
    t=source(i);polys=sh.polygons(t[:,:,:2]);ix=np.flatnonzero(sh.intersects(polys,shape))
    drop=[];new=[];owner=[]
    for j in ix:
        cutout=polys[j].intersection(shape)
        if cutout.area<1.e-9:continue
        rest=triangles(polys[j].difference(shape),t[j]);owner.extend([len(drop)]*len(rest));new.extend(rest);drop.append(j);total+=cutout.area
    np.savez_compressed(TEMP/('cut_%d.npz'%i),drop=t[drop],v=new,owners=owner)
    print('cut',i,len(drop),len(new),flush=True)
 g=sh.polygons(patch[:,:,:2]);ok=sh.intersects(g,water)
 kept=patch[~ok];mi=labels[~ok]
 for j in np.flatnonzero(ok):
    sums=triangles(g[j].difference(water),patch[j]);q.extend(sums);m.extend([labels[j]]*len(sums))
 vec=np.concatenate([kept,q]);mi=np.r_[mi,np.array(m,'i')]
 # Roof and water are independent of site grade. Match old and new at the hard-surface boundary.
 v,f=np.unique(vec.reshape(-1,3).astype('f'),axis=0,return_inverse=True)
 f=f.reshape(-1,3)
 near=sh.distance(sh.points(v[:,:2]),water)
 road=triindex(hards)
 target=np.where(near<.15)[0]
 dist=sh.STRtree(hp);s=dist.nearest(sh.points(v[target,:2]))
 local=sh.get_coordinates(sh.shortest_line(sh.points(v[target,:2]),hp[s])).reshape(-1,2,2)[:,1]
 z=height(hards[s],local)
 diff=z-v[target,2]
 v[target,2]+=diff*np.clip(1.-near[target]/.15,0,1)
 t=v[f].astype(float);ar=area(t);ok=(ar>1.2e-7)
 np.savez_compressed(TEMP/'patch.npz',v=v,f=f[ok].astype('i'),mi=mi[ok].astype('i'))
 surface=t[ok];groups=mi[ok];pad=sh.union_all(sh.polygons(surface[groups==1,:,:2])).buffer(.0004).buffer(-.0004)
 blocked=pad.union(core).buffer(.21)
 # Keep planted ground, but align its root points and never occupy the actual building or paving.
 tree=triindex(surface);gone=[];shift=[]
 for row in ds['points']:
    if row['role'] not in ('tree_point_instances','ground_point_instances'):continue
    p=np.array(row['v']);inarea=np.flatnonzero(sh.contains_xy(shape.buffer(.11),*p[:,:2].T))
    if not len(inarea):continue
    h=trun(tree,p[inarea,:2])
    for n,j in enumerate(inarea):
        rec=dict(key=row['k'],lib=row['lib'],j=row['i'][j],pos=p[j].tolist(),new=float(h[n]),role=row['role'])
        if blocked.contains(Point(*p[j,:2])):gone.append(rec)
        elif h[n]>0 and abs(p[j,2]-h[n])>.002 and row['role']=='ground_point_instances':shift.append(rec)
 print('hold',len(gone),[(q['key'],q['pos'])for q in gone if q['role']=='tree_point_instances'],'move',len(shift),flush=True)
 write(TRACE/'219避让.json',dict(drop=gone,shift=shift))
 for j,d in enumerate([.075,.28]):
    mask=sh.union_all([core,pad]).buffer(d,quad_segs=4).simplify(.002)
    tri=sh.get_coordinates(sh.get_parts(sh.constrained_delaunay_triangles(mask))).reshape(-1,4,2)[:,:3,:2].reshape(-1,2)
    pts,idx=np.unique(tri.astype('f'),axis=0,return_inverse=True)
    np.savez_compressed(TEMP/('guard%d.npz'%j),v=np.c_[pts,np.full(len(pts),-4.)].astype('f'),f=idx.reshape(-1,3)[:,::-1].astype('i'))
 summary=dict(full=float(region.area),cut=total,inside=float(core.area),land=float(sum(ar[ok])),hard=float(water.intersection(region).area),error=total-core.area-sum(ar[ok]),road_z_diff_max=float(abs(diff).max()),hardpoints=len(target))
 write(TRACE/'219拼合.json',summary);print(summary,flush=True)
 assert abs(summary['error'])<.055,summary
if __name__=='__main__':edges()
