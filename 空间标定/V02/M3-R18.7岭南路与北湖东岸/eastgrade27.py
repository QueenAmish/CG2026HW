from bridge351 import *
from shapely.geometry import LineString
def fit(v,tri):
 pp=sh.points(v[:,:2]);P=sh.polygons(tri[:,:,:2]);near=sh.STRtree(P).nearest(pp)
 return height(tri[near],sh.get_coordinates(sh.shortest_line(pp,P[near])).reshape(-1,2,2)[:,1])
def elevations():
 result=[];pavement={}
 for k in ['rim','shop','dorm','post_approach']:
    data=np.load(TEMP/f's351_{k}.npz')
    v=data['v'].copy();f=data['f']
    # Actual outdoor seam only. A door threshold and the wall foot must not be averaged with the ground behind the wall.
    side=sh.distance(sh.points(v[:,:2]),land.boundary)
    ix=np.flatnonzero(side<.223)
    actual=fit(v[ix],np.vstack([base,roads]));dz=actual-v[ix,2]
    if k=='rim':
        v[:,2]-=.008
    else:
        v[ix,2]+=dz*np.clip(1.-side[ix]/.221,0.,1.)
    if k=='post_approach':
        # The courtyard turns 38 cm before the western return. Carry the earth level through to
        # this corner, blend 65 cm into the side margin and stop ahead of the masonry planter.
        sys.path.insert(0,str(east))
        import basis351 as b
        local=np.asarray([b.local(*x[:2])for x in v]);x,y=local.T
        fade=np.clip(1+x/.65,0,1)*np.clip((37.015-y)/.293,0,1)
        fade=fade*fade*(3.-2*fade)
        j=np.flatnonzero(fade>0)
        v[j,2]+=(fit(v[j],base)-v[j,2])*fade[j]
    # Never alter a step or concrete structural component. Keep continuity with the campus on the outside.
    np.savez_compressed(TEMP/f'contour351_{k}.npz',v=v)
    pavement[k]=v[f].astype(float)
    result.append(dict(key=k,samples=len(ix),move_max=float(abs(v[:,2]-data['v'][:,2]).max()),rim=float(side.min())))
 common=np.vstack(list(pavement.values()))
 for k,mesh in pavement.items():
    p=sample(zones[k],.103);u=p[:,2:];v=p[:,:2]
    u*=np.where(sh.contains_xy(zones[k],*(v+.009*u).T),1.,-1.)[:,None]
    a=v+.009*u;b=v-.009*u
    outer=~sh.contains_xy(floor.buffer(.137,join_style='mitre'),*v.T)
    seen=trun(triindex(mesh),a);after=trun(triindex(common),b)
    miss=after<0;after[miss]=trun(triindex(np.vstack([base,roads])),b[miss])
    diff=abs(seen-after)
    ok=outer&(seen>0)
    worst=int(np.argmax(diff*ok))
    print('grade',k,len(v),ok.sum(),float(diff[worst]),v[worst])
    result[[s['key']for s in result].index(k)].update(peak_visible=float(diff[worst]),worst_xy=v[worst],samples_visible=int(ok.sum()))
 write(TRACE/'351公共面接边预演.json',result)
def clipped(area_outer,owned,prefix):
    # Split only triangles that cross a footprint. Keep references to the precise source faces to preserve the other layers.
    tally=0.
    for i in owned:
        t=source(i);polys=sh.polygons(t[:,:,:2])
        pick=np.flatnonzero(sh.intersects(polys,area_outer));drop=[];v=[];ids=[];count=0.
        for j in pick:
            a=polys[j].intersection(area_outer).area
            if a<1.e-9:continue
            remain=triangles(polys[j].difference(area_outer),t[j]);ids.extend([len(drop)]*len(remain));v.extend(remain);drop.append(j);count+=a
        assert len(drop)>0
        np.savez_compressed(TEMP/('%scut_%d.npz'%(prefix,i)),drop=t[drop],v=v,owners=ids)
        print(i,len(drop),len(v),round(count,4),flush=True);tally+=count
    print('cut error',abs(tally-area_outer.area),flush=True)
    assert abs(tally-area_outer.area)<.027
def avoidance(zone,prefix,dists=(.064,.22)):
 for j,d in enumerate(dists):
    mask=zone.buffer(d,quad_segs=6).simplify(.0015)
    tri=sh.get_coordinates(sh.get_parts(sh.constrained_delaunay_triangles(mask))).reshape(-1,4,2)[:,:3,:2].reshape(-1,2)
    pts,idx=np.unique(tri.astype('f'),axis=0,return_inverse=True)
    np.savez_compressed(TEMP/('%sguard%d.npz'%(prefix,j)),v=np.c_[pts,np.full(len(pts),-4.)].astype('f'),f=idx.reshape(-1,3)[:,::-1].astype('i'))
 removed=[]
 for s in ds['points']:
    if s['role']not in ('tree_point_instances','ground_point_instances'):continue
    p=np.asarray(s['v']);sel=sh.contains_xy(zone.buffer(.22 if s['role']=='tree_point_instances' else .18),*p[:,:2].T)
    for j in np.flatnonzero(sel):
        removed.append(dict(key=s['k'],lib=s['lib'],j=s['i'][j],pos=p[j].tolist(),role=s['role']))
 assert all(r['lib']in ['岭南林下.blend','local']for r in removed)
 write(TRACE/(prefix+'避让.json'),removed)
 print('hold',len(removed),sum(d['role']=='tree_point_instances'for d in removed))
if __name__=='__main__':
 elevations()
 clipped(land,[61,69],'351')
 avoidance(land,'351')
