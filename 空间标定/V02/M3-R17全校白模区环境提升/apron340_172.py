"""Triangular grade correction for the 340 forecourt. Do not tilt any of its four landings.
This is evaluated as part of the campus TIN, ahead of the per-paver partition."""
from court172 import *
from scipy.spatial import Delaunay
from functools import lru_cache
from shapely.geometry import LinearRing
from collections import Counter
BASE=read(DIR['000039']/'contacts_R172.json')
P=np.array(BASE['axis'][:2]);u=unit(np.diff(np.asarray(BASE['shell_outline'])[:2],axis=0)[0]);M=np.array([u,[u[1],-u[0]]])
TILE=40
SIGN=PLAN/'340前庭连续过渡.npz'
REPORT=VER/'340前庭整坡与接合.json'
def world(q):return np.asarray(q)@M+P
def inward(g,xy):
    return sh.distance(g,sh.points(xy))
def smooth(x):
    v=np.clip(x,0.,1.);return v*v*(3.-2.*v)
def area(t):
    return ((t[:,1,0]-t[:,0,0])*(t[:,2,1]-t[:,0,1])-(t[:,1,1]-t[:,0,1])*(t[:,2,0]-t[:,0,0]))*.5
def clip340(public):
    global SHIELD
    cords=world([[-17,-7.5],[9.2,-7.5],[9.2,14.],[-17.,14.]])
    bound=Polygon(cords)
    reach=public.near(bound.buffer(2.).bounds)
    ids=reach.index.query(bound,predicate='intersects')
    mask=ids[(reach.values[ids,-1]!=au.SOFT)|(reach.values[ids,0]!=TILE)]
    usual=[Polygon(BASE[k])for k in ['shell_outline']]
    toe_lines=[LineString([entry['west'][:2],entry['axis'][:2],entry['east'][:2]]).segmentize(.045)for entry in (BASE,BASE['west_entry'])]
    touch=sh.union_all([Polygon(BASE[k])for k in ('south_stair_outline','west_stair_outline')])
    usual.extend(Polygon(d)for d in BASE['raised_planters'])
    edge=extra_339()
    SHIELD=sh.union_all([*list(reach.polygons[mask]),*usual,edge],grid_size=.00004)
    def deformation(p):
        xy=p[:,:2]
        r,t=((xy-P)@M.T).T
        z=p[:,2]
        weight=smooth((r+13.65)/6.5)*smooth((9.0-r)/5.1)*smooth((13.-t)/8.6)*smooth((t+.49)/.47)
        # Preserve all engineered surfaces and inset wells' external walls.
        dist=inward(SHIELD,xy)
        factor=smooth((dist-.018)/.46)
        # The front line is tangent to the bottom tread controls. A shallow fall carries water away.
        target=BASE['axis'][2]+np.where(r<0,.031,.023)*r+.024*t
        cut=np.minimum(target-z,0.)*weight
        # At the west turn replace the short kink with a graded approach. No wall undercut.
        mix=smooth((r+16.53)/1.48)*smooth((-11.26-r)/.94)*smooth((t+6.9)/1.7)*smooth((-1.52-t)/1.12)
        west=18.917+.0861*(r+12.66)-.004*(t+4.68)
        delta=np.clip(west-z,-.135,.106)*mix
        val=(cut+delta)*factor
        val[inward(touch,xy)<.0001]=0.
        return val
    activity=ids[(reach.values[ids,0]==TILE)&(reach.values[ids,-1]==au.SOFT)]
    nt=[];ref=[];points=[];raw=[];vid=[]
    # Subdivide only the footprint of the correction. The input plane gives all heights at its unchanged boundary.
    for i in activity:
        t=reach.tri[i];pg=reach.polygons[i]
        if pg.area<.00001:continue
        a,b,c,d=pg.bounds
        grid=np.array(np.meshgrid(np.arange(max(167,a)+.165,min(202,c),.305),np.arange(max(148,b)+.17,min(181,d),.305))).reshape(2,-1).T
        ok=sh.contains_xy(pg,grid[:,0],grid[:,1]) & sh.contains_xy(bound,grid[:,0],grid[:,1])
        edgepts=[]
        for v,w in zip(t,np.roll(t,-1,axis=0)):
            n=int(np.ceil(np.linalg.norm(w[:2]-v[:2])/.274))
            edgepts.extend(v[:2]+(w[:2]-v[:2])*np.arange(max(1,n))[:,None]/max(1,n))
        special=[sh.get_coordinates(pg.intersection(line))for line in toe_lines if line.intersects(pg)]
        pts=np.vstack([grid[ok],edgepts,*special])
        xy=np.unique(np.round(pts,9),axis=0)
        v=np.c_[xy,pred(reach,i,xy)]
        corr=deformation(v)
        if np.max(abs(corr))<.00008:continue
        if len(xy)==3:
            tris=np.array([[0,1,2]])
        else:tris=Delaunay(xy,qhull_options='Qbb Qc Qz Q12').simplices
        t2=v[tris].copy()
        arc=area(t2);mask2=np.abs(arc)>3.e-8
        t2=t2[mask2];tris=tris[mask2]
        t2[arc[mask2]<0.]=t2[arc[mask2]<0.,::-1]
        tris[arc[mask2]<0.]=tris[arc[mask2]<0.,::-1]
        assert abs(area(t2).sum()-pg.area)<.00015
        t2[:,:,2]+=corr[tris]
        nt.extend(t2);ref.extend([reach.values[i]]*len(t2))
        vid.extend([len(raw)]*len(t2));raw.append(t)
        points.extend(corr[tris])
    product=np.asarray(nt,'d');newval=np.asarray(ref,'i');src=np.asarray(raw,'d');origin=np.asarray(vid,'i');lift=np.array(points)
    add=area(product)
    out=au.TriangleField(product,newval);prior=au.TriangleField(src)
    stats=dict(terrain_sha=BASE_SHA172,rule='按南侧入口首级两端和临路侧标高软接，西门另作短坡。保持原硬路、墙脚与台阶高程。仅展示方案。',
      actual_before=src.shape[0],actual_after=len(product),corr_m=[float(lift.min()),float(lift.max())],area_m2=float(np.sum(add)),
      projected_cut_m3=float((np.maximum(-lift,0).mean(1)*add).sum()),projected_fill_m3=float((np.maximum(lift,0).mean(1)*add).sum()))
    logs=[]
    for label,doc in [('south',BASE),('west',BASE['west_entry'])]:
        p=np.array([doc['road'],*doc['turns'],doc['axis']])[:,:2]
        l=LineString(p);s=np.linspace(0,l.length,int(np.ceil(l.length/.075))+1);xy=sh.get_coordinates(sh.line_interpolate_point(l,s))
        z0,_=reach.hit(xy);hp,_=out.hit(xy);z1=np.where(np.isfinite(hp),hp,z0)
        slope=abs(np.diff(z1)/np.diff(s));pos=int(slope.argmax())
        logs.append(dict(id=label,run=l.length,from_slope=float(np.max(abs(np.diff(z0)/np.diff(s)))),to_slope=float(slope.max()),
              steepest_m=s[pos],toe_delta_m=float(z1[-1]-z0[-1]),section=np.c_[s,xy,z0,z1]))
        print(label,logs[-1]['from_slope'],logs[-1]['to_slope'],s[pos],z1[-1]-z0[-1])
        assert abs(z1[-1]-z0[-1])<.001
    # Record every real or inferred root which moves with the current grade. Coordinates stay unchanged.
    trees=np.load(ALPHA/'现行实例树位.npz');xyz=trees['plants'][:,:3];posn=trees['id'].tolist()
    hp,_=out.hit(xyz[:,:2])
    changes=[dict(id=posn[j],xyz=xyz[j],proposed=float(hp[j]),dz=float(hp[j]-xyz[j,2]))for j in np.where(np.isfinite(hp)&(abs(hp-xyz[:,2])>.0001))[0]]
    stats['paths']=logs;stats['changes']=changes
    stats['georeferenced_estimate']=True
    np.savez_compressed(SIGN,raw=src,new=product,source_triangle=origin,values=newval)
    stats['plan_sha']=digest(SIGN)
    write(REPORT,stats)
    print('adjust',stats['actual_before'],stats['actual_after'],np.round(stats['corr_m'],3),round(stats['projected_cut_m3'],2),round(stats['projected_fill_m3'],2),'roots',len(changes))
class Graded(au.PublicField):
    @lru_cache(maxsize=8)
    def tile(self,index):
        base=super().tile(index)
        if index!=TILE:return base
        old,labels,lo,hi=base
        with np.load(SIGN)as f:raw=f['raw'];new=f['new'];values=f['values']
        remove=np.isin(labels[:,3],np.unique(values[:,3]))
        assert len(raw)==np.sum(remove),(len(raw),np.sum(remove))
        return (np.concatenate([old[~remove],new]),np.vstack([labels[~remove],values]),
            np.vstack((lo[~remove],new[:,:,:2].min(1))),np.vstack((hi[~remove],new[:,:,:2].max(1))))
def bake():
    # Merge with the basement surgery for the same tile. Inputs are disjoint by construction.
    edits=read(CAVITY);q=next(row for row in edits['changes'].values()if row['field_index']==TILE)
    if q.get('apron_source')==digest(SIGN):return
    path=PLAN/q['file']
    with np.load(path)as original:old={k:v.copy()for k,v in original.items()}
    with np.load(SIGN)as grade:
        v=grade['values'];fi=np.unique(v[:,3])
        overlap=np.intersect1d(fi,old['original_faces'])
        # A previous partition has priority under walls. Exclude the entire *source* triangle
        # when it already contains an interior cut and the grade is kept unchanged there.
        if len(overlap):
            z=grade['raw'][grade['source_triangle']]
            q0=grade['new']
            e=z[:,1:,:2]-z[:,:1,:2]
            delta=np.linalg.solve(e,(z[:,1:,2]-z[:,:1,2])[...,None])[...,0]
            diff=q0[:,:,2]-z[:,:1,2]-np.sum((q0[:,:,:2]-z[:,:1,:2])*delta[:,None,:],axis=-1)
            assert np.max(abs(diff[np.isin(v[:,3],overlap)]))<.0004,('same original',overlap.tolist())
        hold=~np.isin(v[:,3],overlap)
        indices,ind,inv=np.unique(grade['source_triangle'][hold],return_index=True,return_inverse=True)
        offset=len(old['raw'])
        old['raw']=np.concatenate([old['raw'],grade['raw'][indices]])
        old['original_faces']=np.r_[old['original_faces'],v[hold][ind,3]]
        old['new']=np.concatenate([old['new'],grade['new'][hold]])
        old['source_triangle']=np.r_[old['source_triangle'],inv+offset]
        old['owners']=np.r_[old['owners'],np.zeros(int(hold.sum()),'i')]
    np.savez_compressed(path,**old)
    q.update(apron_source=digest(SIGN),digest=digest(path),old=len(old['raw']),new=len(old['new']))
    write(CAVITY,edits)
if __name__=='__main__':clip340(au.PublicField())
