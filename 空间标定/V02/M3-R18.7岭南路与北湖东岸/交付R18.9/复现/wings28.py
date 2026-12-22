from sport28 import *
from tennis28 import envelope
from collections import Counter
from shapely.geometry import MultiPoint
from shapely import affinity
def run():
 rng=np.random.default_rng(872025);U=rng.uniform
 # Registered imagery of this very court shows a trimmed low edge, large crowns in the southeast,
 # a dense border toward Guanghangong and the open lane beside No. 219.
 rec=read(SR/'sportNeighbors.json.gz')
 old=np.array([p[:2]for r in rec if r.get('kind')=='ground_point_instances'for p in r['pts']])
 oldtree=cKDTree(trunks);under=cKDTree(indoor(old))
 public=triindex(np.vstack([raw(j)for j in (6,9,12,15)]))
 hard=sh.union_all(sh.polygons(np.vstack([raw(j)for j in (7,10,13,16)])[:,:,:2])).buffer(.0002)
 f=np.load(SR/'fore.npz');door=sh.union_all(sh.polygons(indoor(f['v'][f['f']][:,:,:2]))).buffer(.2)
 path=read(SCHOOLS/'批次04/000114_广寒宫/model.json')
 lanes=[LineString(indoor(np.array(q['points'])[:,:2])).buffer(1.64)for q in path['paths']if q['id'].startswith(('west_service','east_service'))]
 floor=sh.union_all([Polygon(indoor(np.array(shape(t['shape']).exterior.coords)))for k,t in bodies.items()if shape(t['shape']).geom_type=='Polygon' and shape(t['shape']).distance(court)<29.5])
 forbidden=sh.union_all([hard.buffer(.39),envelope.buffer(.32),door,*lanes,floor.buffer(1.29)])
 sh.prepare(forbidden)
 stems=[];out=[];tests=[];used=set()
 # Species, positions and lengths explicitly estimated. Keep the middle of the long shooting corridor open.
 def put(x,y,k,a,w,rot,style):
    pt=Point(x,y)
    if forbidden.contains(pt):return False
    if k>=20 and (floor.distance(pt)<4.6 or hard.distance(pt)<2.2 or envelope.distance(pt)<2.12 or door.distance(pt)<2.02):return False
    if k<20 and k in (0,1,2,3)and envelope.distance(pt)<.44:return False
    if oldtree.query([x,y])[0]<(4.65 if k>=20 else .62):return False
    if stems and min((x-t[0])**2+(y-t[1])**2 for t in stems)<(24.2 if k>=20 else .45):return False
    if k<20 and under.query([x,y])[0]<.35:return False
    off=np.array([[0.,0.],[1,0],[-1,0],[0,1],[0,-1],[.7,.7],[.7,-.7],[-.7,.7],[-.7,-.7]])*(.39 if k>=20 else .086)
    z=trun(public,off+[x,y])
    if z.min()<10. or np.max(abs(z[1:]-z[0]))>(.122 if k>=20 else .034):return False
    if k>=20:stems.append([x,y])
    if k<20:
        i=int(np.floor(x/.255));j=int(np.floor(y/.255))
        if (i,j)in used:return False
        used.add((i,j))
    out.append([*cartesian([x,y]),z[0],k,a,w,rot,style])
    tests.append(z.tolist())
    return True
 for x,y,k,h,r in [(68.,-3.64,20,1.1,1.18),(61.02,-3.24,22,.96,1.09),(76.45,-2.98,21,1.11,.96),(80.05,22.8,20,1.03,1.12),(73.57,41.4,20,1.16,1.04),(59.52,41.52,21,1.08,1.13),(49.0,42.33,21,1.17,1.09),(24.17,39.31,20,1.06,1.24),(15.86,38.34,22,.99,1.13),(9.41,41.71,20,1.17,1.16),(1.43,40.92,23,1.05,1.08),(-3.82,32.12,22,1.1,1.01),(-4.75,4.1,23,.92,.87),(35.7,-2.67,21,.92,.88)]:
    put(x,y,k,h,r,U(0,math.tau),1)
 # Garden strips and a few feathering groups at the outside of the fence. Leave every gate approach open.
 for x in np.arange(.95,76.,.437):
    if abs(x-20.42)<2.05 or abs(x-57.57)<2.04:continue
    if U()<.068:continue
    put(x+U(-.046,.046),-.728+U(-.094,.094),2,U(1.04,1.32),U(.96,1.23),U(-.14,.14),2)
    if U()<.65:put(x,-1.147+U(-.16,.16),int(rng.choice([5,6,7,9,10])),U(.6,.97),U(.86,1.04),U(0,math.tau),3)
 for a in range(324):
    if a<171:x,y=U(-3,81),U(34.59,44.29)
    elif a<221:x,y=U(77,82),U(-3.,34.)
    elif a<267:x,y=U(58.2,76.),U(-4.7,-1.43)
    else:x,y=U(-.14,73),U(-3.11,-.95)
    typ=int(rng.choice([0,0,1,1,3,4,5,6,7,7,8]))
    for j in range(int(rng.integers(4,15))):
        k=typ if U()<.66 else int(rng.choice([3,4,5,6,7,8,9,10,11]))
        put(x+rng.normal(0,1.),y+rng.normal(0,.54),k,U(.66,1.08),U(.8,1.19),U(0,math.tau),4)
 np.savez_compressed(SR/'collar28.npz',p=np.array(out),samples=np.array(tests))
 report=dict(count=len(out),stems=stems,bank=Counter(str(r[3])for r in out),min_plot=float(np.min(np.array(tests))),evidence='场边林下与球场东部树冠按2024航空画面2:53及卫星影像，种类、单株位置、株数和高度为推定。')
 write(TALK/'网球场绿带.json',report)
 print(str(report)[:462],flush=True)
if __name__=='__main__':run()
