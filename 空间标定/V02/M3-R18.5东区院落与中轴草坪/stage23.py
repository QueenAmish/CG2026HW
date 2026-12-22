from basis23 import *
from ecology21 import roots
from shapely.affinity import rotate
from shapely.geometry import mapping
from shapely.ops import nearest_points
from scipy.interpolate import CubicSpline
TILES={268:[2,5],276:[11],296:[2],299:[1],309:[2,3,4,8,14,16],311:[8,17],314:[2]}
def polygonal(t):
 return [p for p in sh.get_parts(sh.make_valid(t))if p.geom_type=='Polygon'and p.area>2e-7]
def unionfast(t):
 if len(t)==0:return Polygon()
 return sh.union_all(sh.polygons(solid(t)[:,:,:2])).buffer(.00015,quad_segs=1).buffer(-.00015,quad_segs=1).simplify(.00014)
def extent(a):
 return box(*a['lo'][:2],*a['hi'][:2])
def savegeo(name,x):
 (WORK/(name+'.wkb')).write_bytes(sh.to_wkb(x))
def geo(name):return sh.from_wkb((WORK/(name+'.wkb')).read_bytes())
def field(i):return mesh(i)[0]
def plaza():
 # North is positive local Y. Photo HS-05 shows a curved lawn whose southern tangent is beyond the step toes.
 # Preserve both tree islands, and a narrow walk along the exposed plinth.
 u=np.linspace(-24.,25.,215)
 north=np.c_[u,11.95+.0183*(u-.45)**2]
 tail=[(25.,8.7),(22.,8.7),(20.2,8.3),(18.9,7.9),(17.5,6.9),(16.1,5.5),(14.8,3.6),(14.05,1.78),(-13.91,1.78),(-14.4,3.5),(-15.9,5.38),(-17.55,6.68),(-19.21,7.17),(-22.6,7.4),(-24.,7.4)]
 shape0=Polygon([*north,*tail]).buffer(.89,quad_segs=12).buffer(-.89,quad_segs=12)
 t,m=raw(127);track=tolocal(unionfast(t[m!=5]))
 # The two halves of Yixian Road bound the cross walk. Respect their real, nonparallel edges.
 L=track.intersection(box(-28,-5,27,28))
 run=shape0.difference(L);p=max(polygonal(run),key=lambda p:p.area)
 rr=local(roots());rr=rr[(abs(rr[:,0])<25)&(rr[:,1]>0)&(rr[:,1]<22)]
 # Retain the true side planting areas only. The earlier inferred stems beside the arc have been withdrawn.
 rr=rr[rr[:,1]<5.]
 for x,y in rr:
    if p.distance(Point(x,y))<1.25:p=p.difference(Point(x,y).buffer(1.32,quad_segs=18))
 p=max(polygonal(p),key=lambda k:k.area)
 # Round recesses without overrunning the surveyed road.
 p=max(polygonal(p.buffer(-.32,quad_segs=12).buffer(.32,quad_segs=12).intersection(shape0)),key=lambda k:k.area)
 base=tolocal(unionfast(t[m==5]))
 p=sh.union_all([p,base]).buffer(.002).buffer(-.002).simplify(.006)
 p=max(polygonal(p),key=lambda k:k.area)
 savegeo('plaza',toworld(p))
 return dict(registered=base.area,finished=p.area,verts=len(p.exterior.coords),nearest_trunk=min(p.distance(Point(a))for a in rr),tree_list=rr.tolist())
def connectors():
 road=next(LineString(x)for n,_,_,x,w in routes() if n=='way/301016542')
 r=roots()
 def groundsel(s):
    i=300 if s>251 else 297;t,m=mesh(i)
    return unionfast(t)
 result=[]
 for n,name,kind,line,w in routes():
    if n not in ['way/301016495','way/301016472','way/301016485']:continue
    x=line[0];u=x-line[2];u=u/np.linalg.norm(u);v=np.array([u[1],-u[0]])
    other=groundsel(x[1]);d=np.linalg.norm(nearest_points(road,Point(x))[0].coords[0]-x)
    near=np.array([[0.,0.],[16.,0.]])if n.endswith('495')else np.array([[0.,0.],[.45,-.255],[1.69,-1.38],[4.,-1.58],[8.54,-1.64],[13.,-1.62]]) if n.endswith('472')else np.array([[0.,0.],[2.,.20],[4.5,1.27],[6.9,1.935],[12.,2.01]])
    # Be tangent to the old paved end, avoid the existing trunks, meet the main road.
    if n.endswith('472'):
        near=np.array([[0.,0.],[.35,-.175],[1.49,-1.48],[3.25,-1.54],[7.21,-1.60],[12.,-1.65]])
    S=CubicSpline(near[:,0],near[:,1],bc_type=((1,0.),(1,0.)))
    a=np.linspace(0.,min(d+1.,near[-1,0]),200)
    pts=x+a[:,None]*u+S(a)[:,None]*v
    path=LineString(pts)
    roadband=other.intersection(path.buffer(2.5))
    terminal=path.intersection(roadband)
    g=path.buffer(w*.5,cap_style='flat',quad_segs=8).difference(other)
    g=max(polygonal(g),key=lambda t:t.area).simplify(.003)
    left=len([p for p in sh.get_parts(g)if p.area>.1])
    intersect=path.intersection(g.buffer(.001))
    intersect=max([p for p in sh.get_parts(intersect)if p.geom_type=='LineString'],key=lambda a:a.length)
    clearance=float(sh.distance(g,sh.points(r[:,:2])).min())
    key=n[-3:]
    savegeo('path'+key,g);savegeo('line'+key,intersect)
    result.append(dict(id=n,old=x.tolist(),target=pts[-1].tolist(),length=intersect.length,width=w,area=g.area,other=float(g.distance(road)),trunk_gap=clearance,building_gap=g.distance(BLOCKS)))
 return result
def generate():
 a=plaza();b=connectors()
 print('apron',a,flush=True);print(b,flush=True)
 write(QA/'广场与短路方案.json',dict(plaza=a,links=b))
def hardoutline():
 # Physical hard surfaces and preserved clusters. Use original projected footprint only for exclusions.
 area=box(-129,-186,321,332).union(box(525,5,743,380))
 keep=[BLOCKS.buffer(1.22,join_style=2),WATER.buffer(1.5),geo('plaza').buffer(.045)]
 for k in ['472','485','495']:keep.append(geo('path'+k).buffer(.10))
 for j,q in enumerate(F):
    if not extent(q).intersects(area):continue
    key=q['key']
    if key.startswith(('CAMPUS/TERRAIN/','R18/NETWORK/LINK/','CAMPUS/R06/ENTRY/')) and (key.endswith(('/1','/3'))or not key.startswith('CAMPUS/TERRAIN/')):
        t,m=mesh(j);keep.append(unionfast(t).buffer(.16,quad_segs=2).simplify(.035))
    elif j in TILES:
        t,m=mesh(j);s=np.isin(m,[i for i,a in enumerate(q['slots'])if a.startswith('R17 路水')])
        if s.any():keep.append(unionfast(t[s]).buffer(.39,quad_segs=3).simplify(.028))
 for a in GIS['open_areas']:
    if a['kind']in ('pitch','swimming_pool','track','sports_centre','stadium')or a.get('name')=='亲新广场':
        keep.append(shape(a['geometry_local']).buffer(.25))
 for q in (box(146.,49.,185.,80.),box(233.,68.,278.,125.),box(165.,85.,264.,141.),box(155.,133.,182.,161.),box(116,224,160,276),box(168,220,205,300),box(105,11,127,40),box(153,1,204,23),box(-45,188,-8,201),box(6,247,34,279),box(-95,133,-19,175)):
    keep.append(q.buffer(1.8))
 # Preserve areas next to known ground-level paths and service thresholds even if classified as site.
 for n,_,h,v,w in routes():
    k=LineString(v)
    if k.intersects(area):keep.append(k.buffer(w*.5+.30,quad_segs=3))
 hard=sh.union_all(keep).simplify(.012)
 savegeo('protected',hard);print('protected',len(keep),flush=True)
def classify():
 hard=geo('protected')
 # Separate classified generic site area from documented open spaces. Soft margins are inferred.
 study=box(-110,118,279,301).union(box(59,7,280,185)).union(box(556,29,712,320)).union(toworld(box(-26,-42,26.6,30.7)))
 take=study.difference(hard)
 # Genuine side pockets near H.S. are unpaved up to the stone wall.
 special=toworld(Polygon([(-16.45,.05),(-3.,.05),(-3.,1.65),(3.,1.65),(3.,.05),(15.5,.05),(16.5,6.7),(19.8,8.95),(19.8,21.),(-17.8,21.),(-17.8,7.1)]))
 take=take.union(special.difference(geo('plaza').buffer(.017)).difference(BLOCKS.buffer(.21)))
 take=take.buffer(-.44,quad_segs=4).buffer(.44,quad_segs=5).simplify(.015)
 # Keep only areas with enough space to maintain a bed rather than strips of marginal greenery.
 take=sh.union_all([p for p in polygonal(take) if p.area>5.]);savegeo('beds',take)
 sh.prepare(take)
 rows=[];carriers=[]
 for j,ix in TILES.items():
    t,m=mesh(j)
    norm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    use=np.isin(m,ix)&(abs(norm[:,2])>.0002)&(np.linalg.norm(norm[:,:2],axis=1)<.46*abs(norm[:,2]))
    ids=np.flatnonzero(use);q=t[ids]
    pg=sh.polygons(q[:,:,:2])
    whole=sh.covers(take,pg);part=sh.intersects(take,pg)&~whole
    old=area(q)
    changes=[];new=[];kind=[];owner=[]
    # Quantize only the test keys, never the terrain. Retain source Z along each cut.
    for a in np.flatnonzero(part):
        p=pg[a]
        if not p.is_valid or p.area<.0003:continue
        cu=take.intersection(p);ar=cu.area
        if ar<.00003:continue
        if p.area-ar<.00003:whole[a]=True;continue
        v=[];flags=[]
        for typ,pieces in ((1,cu),(0,p.difference(cu))):
            for bit in polygonal(pieces):
                for tr in sh.get_parts(sh.constrained_delaunay_triangles(bit)):
                    if tr.area<.00000045:continue
                    x=np.array(tr.exterior.coords)[:3]
                    if not tr.exterior.is_ccw:x=x[::-1]
                    z=height(q[a],x)
                    v.append(np.c_[x,z]);flags.append(typ)
        if len(v)<2 or abs(area(np.array(v)).sum()-p.area)>.0001:continue
        changes.append(ids[a]);new.extend(v);kind.extend(flags);owner.extend([len(changes)-1]*len(v))
    new=np.asarray(new).reshape(-1,3,3);kind=np.array(kind,'i')
    tr=np.concatenate([q[whole],new[kind==1]])
    if not len(tr):continue
    sw=np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0])[:,2]<0;tr[sw]=tr[sw,::-1]
    np.savez_compressed(WORK/f'tile{j}.npz',all=t[ids[whole]],cut=t[changes],new=new,types=kind,owners=np.array(owner,'i'),slots=np.array(ix))
    row=dict(id=j,key=F[j]['key'],all_faces=int(whole.sum()),cut=len(changes),children=len(new),area=float(area(tr).sum()),eligible=float(old.sum()))
    print(row,flush=True);rows.append(row);carriers.append(tr)
 write(QA/'场地分类.json',rows);np.savez_compressed(WORK/'addbeds.npz',t=np.concatenate(carriers).astype('f'))
if __name__=='__main__':
 for s in sys.argv[1:]:{'base':generate,'keep':hardoutline,'choose':classify}[s]()
