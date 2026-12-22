"""Candidate positions in the old zero-height strip, using measured campus terrain, not a planting rectangle."""
from proof29 import *
from scipy.spatial import cKDTree
from top20 import canopy_safe
from shapely.geometry import MultiPoint
D=read(OUT/'walk.json');new=sh.from_wkt(D['shape'])
ground=area(401,(0,5,10))
outer=Polygon([[402.9,281.3],[414.,280.4],[426.,279.1],[432.4,276.4],[444.1,280.4],[447.,285.],[449.,296.],[446.,307.1],[439.,310.4],[430.,305.6],[421.,299.],[404.,296.]])
hard=sh.union_all([area(415),area(7,(17,)),area(420),area(401,(6,)),area(7,(8,9,10,18)),new])
t=sh.union_all(sh.polygons(np.load(IN/'plinth.npz')['top'][:,:,:2]))
room=outer.intersection(ground).difference(hard).difference(t)
lamp=MultiPoint([(422.94798,287.84522),(433.2645,277.674)])
alltrees=[p[:2] for row in raw['plants'] if row['role']=='tree_point_instances' for p in row['pt']]
old=cKDTree(np.array(alltrees));previous=cKDTree(np.array([p[:2]for row in raw['plants'] if row['role']=='ground_point_instances' for p in row['pt']]))
# Tree group positions inferred from the canopy gaps in Esri Z19/227548/427144 and the 2021 sweep.
# Long back path retains the camera opening under the main forks.
points=[
(408.74,291.74,11.9,3.61,.39,4.09,'upright_row',.24,.21),
(415.18,292.21,13.1,4.23,.46,4.25,'rounded_broadleaf',-.67,-.24),
(423.21,295.02,12.51,3.87,.395,4.26,'open_canopy',.53,.29),
(429.21,298.60,15.3,4.62,.482,4.93,'tall_broadleaf',-.46,-.37),
(435.61,303.25,12.6,4.1,.42,4.42,'rounded_broadleaf',.43,-.21),
(427.51,289.23,10.58,3.25,.37,4.1,'open_canopy',-.645,-.48),
(433.12,291.48,9.66,2.95,.317,3.78,'upright_row',.51,-.26),
(424.91,280.69,12.83,4.34,.413,4.65,'rounded_broadleaf',-.261,-.41),
(439.66,296.32,8.86,2.34,.243,3.56,'upright_row',-.322,.41),
(446.82,298.23,11.55,3.37,.32,4.17,'upright_row',.25,.19)]
def check():
 print('plots',room.area)
 for q in points:
    p=Point(*q[:2]);x=np.asarray(q[:2]);print(q[:2],p.within(room),np.round([p.distance(hard),p.distance(t),p.distance(lamp),old.query(x)[0],room.boundary.distance(p),z(401,[x])[0]],2))
if __name__=='__main__':check()

def plan():
 from scipy.ndimage import gaussian_filter
 assert read(OUT/'白模验证.json')['passed']
 seed=np.random.default_rng(361054)
 root=seed.uniform
 # Components of the crown are independent from the adjacent corridor. The first fork clears seated and walking views.
 offsets=np.array([[0,0],[1,0],[0,1],[-1,0],[0,-1],[.707,.707],[.707,-.707],[-.707,.707],[-.707,-.707]])
 specimens=[];rootxy=[];beds=[]
 leaves=ground.intersection(outer).difference(hard.buffer(.14)).difference(t.buffer(.81))
 for i,(x,y,h,radius,dbh,clear,species,dx,dy) in enumerate(points):
    pt=Point(x,y)
    assert room.covers(pt)and hard.distance(pt)>1.41 and lamp.distance(pt)>2.7 and old.query([x,y])[0]>4.1,(i,x,y)
    radius0=dbh*1.95
    q=np.array([x,y])+offsets*dbh*.55;groundz=z(401,q);z0=groundz[0]
    assert groundz.min()>9. and np.ptp(groundz)<.115,(i,groundz)
    ripples=[];branches=[]
    for j in range(9):
        a0=math.tau*(j+root(-.17,.21))/9
        spread=dbh*root(1.23,2.39)
        rvec=np.array([math.cos(a0),math.sin(a0)]);side=np.array([-rvec[1],rvec[0]])
        q=np.array([x,y])+rvec*spread*np.array([.105,.23,.44,.66,.82,1.])[:,None]+side*seed.normal(0,.016,(6,1))
        height=z(401,q);rh=dbh*root(.136,.194)
        lift=np.array([1.10,.68,.27,.105,.031,-.194])*dbh
        path=np.c_[q-[x,y],height-z0+lift]
        assert min(height)>0 and min(sh.distance(sh.points(q),hard))>.32
        branches.append(dict(path=path,r=rh,para=a0))
        ripples.append([*(q[-1]),height[-1]])
    specimens.append(dict(which=i,at=[x,y,z0],dbh=dbh,H=h,R=radius,limb=clear,species=species,lean=[dx,dy],roots=branches,points=ripples,ground=groundz,
        guard=[hard.distance(pt),t.distance(pt),lamp.distance(pt)]))
    angles=np.arange(28)*math.tau/28
    size=radius0*(.83+.13*np.cos(3*angles+a0)+.15*seed.random(28))
    beds.append(Polygon([np.array([x,y])+[u*math.cos(a),u*.85*math.sin(a)]for u,a in zip(size,angles)]));rootxy.append([x,y])
 write(IN/'actual_trees.json',specimens)
 shrub=[];used={};checks=[];tally=Counter()
 room0=leaves.buffer(-.162).difference(lamp.buffer(.62)).difference(sh.union_all(beds))
 sh.prepare(room0);root_index=cKDTree(rootxy)
 def scatter(p,kind,sc,form):
    x,y=p
    if not sh.contains_xy(room0,x,y) or old.query(p)[0]<.66 or previous.query(p)[0]<.30:return
    d=hard.distance(Point(x,y))
    if kind<=3 and d<.64:return
    ix,iy=math.floor(x/.5),math.floor(y/.5);r=.335 if kind<4 else .187
    for di in (-1,0,1):
        for dj in (-1,0,1):
            for q,z0,rad in used.get((ix+di,iy+dj),()):
                if (x-q)**2+(y-z0)**2<(.73*(r+rad))**2:return
    q=p+offsets*.138;heights=z(401,q)
    if heights.min()<9.8 or np.ptp(heights)>.09:return
    shrub.append([x,y,float(heights[0]),kind,sc,root(.78,1.16),root(0.,2*math.pi),form])
    checks.append([*heights,d]);used.setdefault((ix,iy),[]).append([x,y,r]);tally[kind]+=1
 for i,p in enumerate(rootxy):
    for rootgroup in range(7):
        a0=root(0,math.tau);vec=np.array([math.cos(a0),math.sin(a0)]);normal=np.array([vec[1],-vec[0]])
        c=np.array(p)+root(.64,2.18)*vec;kind=int(seed.choice([0,1,4,4,5,5,6,6,7,8]))
        for j in range(int(seed.integers(8,29))):
            point=c+seed.normal(0,.629)*normal+seed.normal(0,.36)*vec
            k=kind if root()<.774 else int(seed.choice([1,4,5,6,7,8,10]))
            scatter(point,k,root(.6,1.23),1)
 # Low islands behind the lip of the hall path. Retain grass and foot-worn corners between drifts.
 for x,y,a,axis,side,bank0 in [(409,292,.07,3.8,1.3,[0,1,4]),(422.97,293.17,.226,4.4,1.45,[1,5,6,6]),(430,302.1,.48,3.6,1.34,[0,4,5,8]),(435.99,296,.18,3.1,1.2,[3,5,4,7]),(423.44,287.36,.30,2.1,.65,[5,6,8,9,10]),(427.51,281.41,-.47,3.61,1.25,[1,4,8,6]),(439.96,302.96,-.13,1.3,1.,[1,3,4,5,6])]:
    for j in range(190):
        offset=seed.normal(0.,1.,2)*[axis*.63,side*.55]
        point=np.array([x,y])+offset@np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]])
        kind=int(seed.choice(bank0));scatter(point,kind,root(.67,1.26),2)
 for j in range(133):
    pt=np.array([root(405,446),root(281.8,305)])
    if root_index.query(pt)[0]>4.6:continue
    for _ in range(11):scatter(pt+seed.normal(0,.48,2),int(seed.choice([5,6,8,9,10,11])),root(.64,1.09),3)
 arr=np.asarray(shrub)
 np.savez_compressed(IN/'plants.npz',p=arr,check=np.asarray(checks))
 # Restrict the grade exclusion to actual paving and the most exposed parts of root collars.
 shape0=sh.union_all([new.buffer(.115),*beds]).buffer(0)
 coords=sh.get_coordinates(sh.get_parts(sh.constrained_delaunay_triangles(shape0))).reshape(-1,4,2)[:,:3]
 pv,pi=np.unique(coords.reshape(-1,2).astype('f'),axis=0,return_inverse=True)
 np.savez_compressed(IN/'clear.npz',v=np.c_[pv,np.full(len(pv),-4)].astype('f'),f=pi.reshape(-1,3)[:,::-1].astype('i'))
 report=dict(stems=len(specimens),under=len(arr),species=Counter(q['species']for q in specimens),palette={str(k):v for k,v in tally.items()},minimum_edge=min(q['guard'][0]for q in specimens),minimum_under=float(np.array(checks)[:,9].min()),site='2021 Aerial 5:43, Esri z19 427144/227548 / under-canopy locations estimated')
 write(OUT/'林缘配置.json',report);print(report)
if __name__=='__main__':plan()
