from top20 import *
from scipy.ndimage import gaussian_filter
from scipy.spatial import Delaunay
from pavers20 import part
from shapely.affinity import rotate
r=np.random.default_rng(81346)
T=trees()
def reserve():
 line=[]
 for k,n,h,xy,w in routes():
    if k=='way/301016481' and np.min(xy[:,0])<0:
        # keep the wider west shoulder clear too
        west=LineString(xy).intersection(box(-999,-999,97,999))
        if not west.is_empty:line.append(west.buffer(2.58,quad_segs=5))
    line.append(LineString(xy).buffer(w*.51+.08,quad_segs=6))
 return sh.union_all(line)
def north():
 gfile=V02/'M3-R15.1北湖北门实景修正/场地数据/北湖北门地表与冠群.geojson'
 features=read(gfile)['features'];p=[sh.make_valid(shape(u['geometry']))for u in features]
 deck=field([138,638,226,731],lambda i,x:i==160)
 area=sh.union_all(sh.polygons(deck.tri[:,:,:2][part(deck.tri)>.0001])).buffer(.014).buffer(-.34)
 seats=sh.union_all([box(*q[2][:2],*q[3][:2]).buffer(.49) for q in META['decor']if ('BENCH'in q[0]or 'PAIFANG'in q[0])and q[2][1]>642])
 way=sh.union_all([p[18],p[19],seats])
 # Greening at the two sides of the through axis; the axial patch is a separate bay in the measured plan.
 zone=sh.union_all([p[i]for i in range(4,13)]).intersection(area)
 zone=zone.difference(way).buffer(-.27).buffer(.27)
 zone=zone.difference(p[17].intersection(box(130,681,220,740)).buffer(.09)).difference(seats)
 points=T[(T[:,1]>667)&(T[:,1]<720)&(T[:,0]>145)&(T[:,0]<218)]
 for pt in points:
    if zone.distance(Point(pt[:2]))<1.5:
        zone=zone.union(Point(pt[:2]).buffer(.8))
 zone=zone.intersection(area).difference(seats).buffer(-.24).buffer(.24)
 zone=sh.union_all([x for x in sh.get_parts(zone) if x.area>3.]).simplify(.022,preserve_topology=True)
 # North circulation, inset tree wells and planted soil stay in their own geometry.
 fieldtop=field([139,638,226,730],lambda i,x:i in (160,161,162,164,165,166,167))
 parts=[p for p in sh.get_parts(zone)if p.area>3.0]
 out=[];edges=[];queries=[];mask=[]
 for i,a in enumerate(parts):
    ring=sh.segmentize(a,.43)
    anchors=sh.get_coordinates(ring)
    x,y,X,Y=ring.bounds
    pts=r.uniform([x,y],[X,Y],(int(a.area*9),2));pts=pts[sh.contains_xy(a,*pts.T)]
    coords=np.unique(np.round(np.vstack((pts,anchors)),6),axis=0)
    tr=Delaunay(coords);f=tr.simplices
    inbed=sh.contains_xy(a,*coords[f].mean(1).T)
    z,ids=fieldtop.hit(coords)
    dist=sh.distance(sh.points(coords),ring.boundary)
    root=cKDTree(points[:,:2]).query(coords)[0]
    gap=np.clip(dist*.22,.0,.083)*np.clip((root-.35)/.9,0.,1.)+.012
    t=np.c_[coords,z+gap][f]
    out.extend(t[inbed&np.isfinite(t).all((1,2))&(np.ptp(t[:,:,2],axis=1)<.139)])
    for curve in [ring.exterior,*ring.interiors]:
        if curve.length<2:continue
        n=math.ceil(curve.length/.14)
        xy=sh.get_coordinates(sh.line_interpolate_point(curve,np.linspace(0.,curve.length,n+1)))
        heights=fieldtop.hit(xy)[0]
        if np.isfinite(heights).all():edges.append(np.c_[xy,heights])
    candidate=r.uniform([x,y],[X,Y],(int(a.area*7),2))
    candidate=candidate[sh.contains_xy(a.buffer(-.34),*candidate.T)]
    queries.extend(candidate)
 np.savez_compressed(TMP/'northsoil.npz',tri=np.array(out),**{'edge_%d'%i:e for i,e in enumerate(edges)})
 natural=au.TriangleField(np.array(out));q=np.array(queries)
 shade=cKDTree(points[:,:2]).query(q)[0];z,js=natural.hit(q)
 c=np.array(p[7].centroid.coords[0]);circ=np.linalg.norm(q-c,axis=1)
 rim=sh.distance(sh.points(q),zone.boundary)
 ishedge=(rim<.84)|((abs(circ-4.88)<.56)&sh.contains_xy(p[7],*q.T))
 choose=ishedge | ((r.random(len(q))<.45)&(shade<5.8))
 good=choose&(shade>.61)&np.isfinite(z)&(np.linalg.norm(natural.slopes[js],axis=1)<.43)
 kind=np.where(ishedge,r.choice([2,3],len(q),p=[.78,.22]),r.choice([0,1,4,5,6,7],len(q)))
 sc=np.where(ishedge,r.uniform(.82,1.08,len(q)),r.uniform(.60,1.18,len(q)))
 v=np.c_[q,z,kind,sc,r.uniform(-3.14,3.14,len(q)),np.full(len(q),-1),js][good]
 np.save(TMP/'northpoints.npy',v)
 write(QC/'北门树岛.geojson',dict(type='FeatureCollection',source=digest(gfile),features=[dict(type='Feature',properties=dict(area_m2=a.area,estimated=True),geometry=mapping(a)) for a in parts]))
 print('north',len(pts),len(parts),zone.area,len(out),len(edges),len(v),flush=True)
def bio():
 reserve20=reserve()
 a=dict(canopy_safe());upper=a['upper_left_xy_m'];px=float(a['pixel_m'])
 r0,c0=np.where((a['area']>0)&(a['hard']==0)&(a['water']==0)&(a['lawns']==0))
 points=np.c_[c0+.5,r0+.5]*[px,-px]+upper
 vegetation=np.load(QA19/'林地与九点复核.npz')['sites']
 # Natural variation fields are computed once in world metres, not per tile.
 h=a['chm_height_m'][r0,c0].astype(float)
 land=a['esa_worldcover_class'][r0,c0]
 old=sh.union_all([shape(t['shape']).buffer(.02)for t in GIS['mass_outlines']])
 exclusion=sh.union_all([old.buffer(1.18),WATER.buffer(.41),bufferedkeep().buffer(.58),SQUARE.buffer(.54),reserve20.buffer(.64)])
 sh.prepare(exclusion)
 viable=~sh.contains_xy(exclusion,*points.T)
 crown=np.where((h>=4.4)|(land==10),1,0)
 oldtree=cKDTree(T[:,:2])
 approach=np.load(PLAN/'林下散布可用域.npz')
 roads=approach['road'][r0,c0];dist=oldtree.query(points)[0]
 east=(points[:,0]>461)&(points[:,1]>-190)&(points[:,1]<464)
 eastlake=(points[:,0]>450)&(points[:,0]<605)&(points[:,1]>-150)&(points[:,1]<-40)
 forecourt=(points[:,0]>578)&(points[:,0]<657)&(points[:,1]>-76)&(points[:,1]<60)
 shelter=(points[:,0]>-330)&(points[:,0]<115)&(points[:,1]<-77)&(points[:,1]>-354)
 drive=(roads>1.45)&(roads<9.4)
 fav=eastlake|forecourt|shelter
 part=np.where(viable&(dist>3.30)&(roads>1.50)&((crown>0)|((east|fav)&drive&(h>=1.5))))[0]
 part=part[~sh.contains_xy(old.buffer(4.22),*points[part].T)]
 seed=cKDTree(points[part]);active=np.ones(len(part),bool);trees_new=[];treeforms=[]
 for j in np.argsort(-(h[part]*.71+dist[part]*.46+fav[part]*2.9+r.normal(0,1.96,len(part)))):
    if not active[j]:continue
    i=part[j]
    if not fav[i] and dist[i]<4.42 and r.random()>.14:continue
    if not east[i] and not fav[i] and h[i]<6.4 and dist[i]<5.65:continue
    if dist[i]>5.3 and h[i]>8.3:shape_id=int(r.choice([20,21,22]))
    elif dist[i]>4.61:shape_id=int(r.choice([21,22,23,24]))
    else:shape_id=int(r.choice([23,24]))
    if eastlake[i]and roads[i]>2.2 and dist[i]>3.54 and r.random()<.26:shape_id=25
    trees_new.append(i);treeforms.append(shape_id);active[seed.query_ball_point(points[i],5.75 if shape_id<23 else 4.63)]=False
 # Continuous woodland verges use several scales of clustering. Maintain empty areas and tree access.
 prior=cKDTree(vegetation[vegetation[:,3]>=6,:2]).query(points)[0]
 wave=gaussian_filter(r.standard_normal(a['area'].shape),3.15)[r0,c0]*9.8
 height=a['understory'][r0,c0].astype(float)/199
 radial=np.minimum(dist,cKDTree(points[trees_new]).query(points)[0])
 walk=(roads>.97)&(roads<5.1)
 green=(wave+height*.55+walk*.67+fav*.4+.46*(crown>0)+.20*(radial<3.6))
 take=np.where(viable&(radial>.62)&(prior>.43)&(roads>.93)&(green>1.13)&((radial<6.25)|walk)&(r.random(len(dist))<.42))[0]
 take=take[r.random(len(take))<np.clip(.52+.39*walk[take]+.17*fav[take],0.,1.)]
 selected=np.where(green[take]>1.75,r.choice([0,1,2,4,5,6],len(take)),r.choice([1,4,5,6,7,8,9],len(take)))
 sc=r.uniform(.64,1.17,len(take))
 sc=np.minimum(sc,np.where(roads[take]<1.57,.88,1.22))
 seedxy=points[take]+r.uniform(-.18,.18,(len(take),2))
 x=np.vstack([points[trees_new],seedxy])
 typ=np.r_[treeforms,selected]
 scale=np.r_[r.uniform(.84,1.08,len(trees_new)),sc]
 print('bio proposals',len(trees_new),len(take),flush=True)
 return x,typ,scale,reserve20
def seatsites():
 # Polygon-oriented side beds just outside the main open paved area.
 p=np.array(SQUARE.centroid.coords[0])
 u=np.array(read(QC/'亲新广场.json')['axis']);v=u[::-1]*[-1,1]
 rng=np.random.default_rng(9032)
 q=[];kind=[];scale=[]
 for b in [-1,1]:
    for d in [-1,1]:
        j=rng.uniform(-1,1,(125,2))*[6.2,1.5]+[d*12.6,b*16.55]
        q.extend(p+j@np.array([u,v]))
        kind.extend(rng.choice([1,2,3,4,7],len(j)))
        scale.extend(rng.uniform(.76,1.1,len(j)))
 return np.array(q),np.array(kind),np.array(scale)
def main():
 north()
 x,ty,sc,res=bio()
 b,c,d=seatsites();x=np.vstack([x,b]);ty=np.r_[ty,c];sc=np.r_[sc,d]
 avoid=sh.union_all([res.buffer(.57),WATER.buffer(.38),BLOCKS.buffer(1.10),bufferedkeep().buffer(.6),SQUARE.buffer(.33)])
 sh.prepare(avoid)
 valid=~sh.contains_xy(avoid,*x.T)
 valid&=(cKDTree(T[:,:2]).query(x)[0]>.58)
 for k in ('000284','000295','000296','000004','000220','000288'):
    layers=read(TMP/(k+'.json'));proj=np.load(TMP/(k+'.npz'))
    for item in layers:
        if not (item['role']in ('site','stair','foundation')and item['lo'][2]<24.):continue
        small=proj[item['num']];tri=sh.polygons(small[:,:,:2])
        area=sh.convex_hull(sh.multipoints(small[:,:,:2].reshape(-1,2))).buffer(.51)
        valid&=~sh.contains_xy(area,*x.T)
 x=x[valid];ty=ty[valid];sc=sc[valid]
 theta=np.arange(6)*np.pi/3
 radius=np.where(ty>=20,.49,np.where(ty<4,.48,.30))*sc
 fan=x[:,None]+np.vstack(([0.,0.],np.c_[np.cos(theta),np.sin(theta)]))[None]*radius[:,None,None]
 out=allhits(fan.reshape(-1,2)).reshape(-1,7,6)
 valid=(out[:,:,4]==1).all(1)&(np.abs(out[:,:,5]).max(1)<.39)&(np.ptp(out[:,:,0],axis=1)<.23)
 xyz=np.c_[x,out[:,0,0],ty,sc,r.uniform(-math.pi,math.pi,len(x)),out[:,0,1:3]][valid]
 np.savez_compressed(TMP/'newplants.npz',v=xyz,rays=out[valid])
 cells=collections.defaultdict(lambda:[0,0,0])
 for row in xyz:
    cells[groups(*row[:2])][0 if row[3]>=20 else (1 if row[3]<=3 else 2)]+=1
 write(QC/'园林净空.json',dict(seed=81346,initial=len(x),passed=len(xyz),tree_exclusion=len(T),forms=collections.Counter(map(int,xyz[:,3])),district=cells,north_islands=len(np.load(TMP/'northpoints.npy')),source='R18.1 saved meshes · 7 probes per public point · layout inferred'))
 print('accepted',len(xyz),sum(xyz[:,3]>=20),cells,flush=True)
if __name__=='__main__':main()
