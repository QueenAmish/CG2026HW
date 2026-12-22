from court26 import *
from scipy.spatial import cKDTree
from plan22 import height
quiet=base('zone')
park=sh.make_valid(quiet.intersection(Polygon([(-24,69.17),(-6.,69.17),(-3.6,72.61),(11.,72.61),(14.32,76.69),(29.,76.69),(34.35,78.77),(46.,78.77),(49.6,76.89),(61.,76.89),(62.,92.),(-24.,92.)])))
walk=quiet.difference(park)
d=np.load(DATA/'basis.npz')
structure=d['t'];lookup=triindex(structure)
def sampled(x):
 return trun(lookup,np.asarray(x,float))
def grades(x,original):
 # Lift only the stone bedding. Close every gap below the new grade with solid returns.
 y=np.array(original,float);bump=np.zeros(len(x))
 for k,r in rs.items():
    delta=x-r['toe'];normal=np.array(r['direction']);tangent=np.array([normal[1],-normal[0]])
    span=delta@normal;side=delta@tangent
    width=r['width']*.5
    a=np.maximum(0,abs(side)-width);g=np.maximum(0,abs(span)-.125)
    dist=np.hypot(a,g)
    fade=5.98 if k=='mba.north'else 1.74 if r['width']>3. else 1.55
    factor=1.-np.minimum(1,dist/fade)
    # Monotonic blending at the crossing, reduced rise next to the freestanding end walls.
    bump=np.maximum(bump,np.maximum(r['grade']-.0105-y,0.)*factor*factor*(3.-2.*factor))
 return y+bump
def meshparts(index,src,tags,low):
 sel=(src[:,:,0].max(1)>-23.)&(src[:,:,0].min(1)<85.)&(src[:,:,1].max(1)>-14.)&(src[:,:,1].min(1)<93.)
 src=src[sel]
 polys=sh.polygons(src[:,:,:2])
 rows=[];labels=[];index0=[]
 for kind,g,lab in tags:
    if g is None or len(g)==0:continue
    ij=sh.STRtree(g).query(polys,predicate='intersects')
    i,j=ij
    cut=sh.intersection(polys[i],g[j])
    if not len(cut):continue
    # Constrained triangulation handles holes at wells and concave return stones.
    flat,sel=sh.get_parts(sh.constrained_delaunay_triangles(cut),return_index=True)
    ix=sh.area(flat)>.0000005
    if not np.any(ix):continue
    co=sh.get_coordinates(flat[ix]).reshape(-1,4,2)[:,:3]
    corner=src[i[sel[ix]]]
    z=height(np.repeat(corner,3,axis=0),co.reshape(-1,2)).reshape(-1,3)
    full=np.dstack([co,z]);area0=np.cross(full[:,1]-full[:,0],full[:,2]-full[:,0])[:,2];full[area0<0]=full[area0<0,::-1]
    rows.append(full);labels.append(lab[j[sel[ix]]]);index0.append(j[sel[ix]])
 t=np.concatenate(rows);m=np.concatenate(labels);fids=np.concatenate(index0)
 # Round only at actual vertex storage precision. Every fragment on both sides of the tile shares the same warp function.
 uv,idx=np.unique(np.round(t.reshape(-1,3),6),axis=0,return_inverse=True)
 top=grades(uv[:,:2],uv[:,2]) if low else uv[:,2]-.0034
 pos=tow(uv)
 upper=np.c_[pos,top+(.0034 if low else .0105)]
 bottom=np.c_[pos,uv[:,2]-.063]if low else np.c_[pos,top-.011]
 vs=np.concatenate([upper,bottom]).astype('f');faces=idx.reshape(-1,3)
 delta=vs[faces];area0=np.cross(delta[:,1]-delta[:,0],delta[:,2]-delta[:,0])[:,2]
 valid=area0>.00000033;faces=faces[valid];m=m[valid];fids=fids[valid]
 edges=faces[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
 edges0=np.sort(edges,axis=1);ix=edges0[:,0]*np.int64(len(upper))+edges0[:,1];_,first,cnt=np.unique(ix,return_index=True,return_counts=True)
 a,b=edges[first[cnt==1]].T;v=len(upper)
 fs=np.r_[faces,faces[:,::-1]+v,np.c_[b,a,a+v],np.c_[b,a+v,b+v]]
 ma=np.r_[m,np.zeros(len(faces)+2*len(a),dtype='i')]
 np.savez_compressed(DATA/(index+'.npz'),v=vs,f=fs.astype('i'),mat=ma.astype('i'),top=len(faces),paver=fids.astype('i'),h=top-uv[:,2])
 return dict(key=index,panels=int(len(set(fids))),tops=len(faces),triangles=len(fs),plan=float(sum(area0[valid])*.5),lift_m=float(max(top-uv[:,2])),sampled=int((top-uv[:,2]>.01).sum()))
def cutgrid(zone,pitch,width,seed,values,joint=0.,offset=True):
 left,bot,right,high=zone.bounds
 q,j=np.meshgrid(np.arange(int(np.floor(left/width))-1,int(np.ceil(right/width))+1),np.arange(int(np.floor(bot/pitch))-1,int(np.ceil(high/pitch))+1))
 q=q.ravel();j=j.ravel();x=(q+(j%2)*(.5 if offset else 0))*width;y=j*pitch
 tiles=sh.box(x+joint,y+joint,x+width-joint,y+pitch-joint)
 sh.prepare(zone)
 ix=sh.intersects(zone,tiles);pieces=sh.intersection(zone,tiles[ix])
 return (seed,pieces,np.random.default_rng(seed).choice(values,len(pieces)))
def make():
 join=quiet.buffer(-.138,join_style=2)
 band=quiet.difference(join.buffer(.005)).difference(park)
 garden=base('court')
 panel=join.difference(park.buffer(.007))
 large=panel.intersection(garden)
 small=panel.difference(garden.buffer(.004))
 results=[]
 # Bearing mesh is finely split below all final stones so its elevation can follow all landing edges.
 results.append(meshparts('bed',structure,[cutgrid(quiet.buffer(.00165,quad_segs=2),.44,.44,1,[0],offset=False)],True))
 bed=np.load(DATA/'bed.npz')
 seated=bed['v'][bed['f'][:int(bed['top'])]].astype(float)
 seated[:,:,:2]=tod(seated[:,:,:2])
 results.append(meshparts('court',seated,[cutgrid(large,.534,.733,2,[1,2,2,3],.0025)],False))
 results.append(meshparts('paths',seated,[cutgrid(small,.528,.843,3,[1,1,2,3],.0028)],False))
 results.append(meshparts('kerb',seated,[cutgrid(band,.731,.716,4,[4,4,5],.002,False)],False))
 results.append(meshparts('forecourt',seated,[cutgrid(park,.452,.452,5,[6],0.,False)],False))
 write(CHECK/'石铺与坡面.json',results)
 print([(q['key'],q['tops'],round(q['plan'],1),round(q['lift_m'],3))for q in results],flush=True)
 # Verify the through surfaces at old and new joints. Retain per-line records for Blender independent checks.
 s=[lookup]
 for m in results:
    d=np.load(DATA/(m['key']+'.npz'));tri=d['v'][d['f'][:int(d['top'])]].astype(float)
    tri[:,:,:2]=tod(tri[:,:,:2]);s.append(triindex(tri))
 rows=[]
 for k,r in rs.items():
    axis=np.array(r['direction']);cross=axis[::-1]*[1.,-1.]
    for a in (-.455,-.25,0,.25,.455):
        q=r['toe']+np.linspace(.008,1.65,99)[:,None]*axis+cross*(a*r['width'])
        z=np.max([trun(m,q)for m in s],axis=0)
        rows.append(dict(entry=k,lateral=a,axis=tow(q),z=z,delta=float(max(abs(np.diff(z)))),toe_error=float(z[0]-r['grade'])))
 print('worst',max(t['delta']for t in rows),max(abs(t['toe_error'])for t in rows))
 write(CHECK/'踏面预审.json',rows)
if __name__=='__main__':make()
