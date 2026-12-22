from top20 import *
from garden20 import reserve
from pavers20 import part
T=trees();gv=np.load(TMP/'plantfinal.npz')['v']
tree=cKDTree(np.vstack((T[:,:2],gv[gv[:,3]>=20,:2])))
rs=np.random.default_rng(9180)
def shapepts(P,A,a,b):
 B=A[::-1]*[-1,1]
 return P+np.array([[0.,0.],[a,b],[-a,b],[a,-b],[-a,-b],[0,b],[0,-b],[a,0],[-a,0]])@np.vstack([A,B])
def fixtures():
 street=[];access=reserve();islands=sh.union_all([shape(f['geometry'])for f in read(QC/'北门树岛.geojson')['features']])
 old=sh.union_all([box(*r[2][:2],*r[3][:2]).buffer(.64) for r in META['decor'] if r[0].startswith(('R17/AMENITY/','CAMPUS/R07/NORTH'))])
 def wish(kind,key,pt,A,l,w):
    xy=shapepts(pt,A,l/2,w/2)
    mask=sh.MultiPoint(xy).convex_hull
    if old.intersects(mask) or mask.distance(BLOCKS)<.28 or mask.distance(WATER)<.58 or tree.query(xy)[0].min()<.51:return
    if any(np.linalg.norm(q[2]-pt)<(1.95 if kind in ['bench','rack']else 1.12) for q in street):return
    if kind in ['bench','rack','bin','seatwall'] and (mask.intersects(access.buffer(.11)) or mask.intersects(islands.buffer(.24))):return
    street.append([kind,key,pt,A,xy])
 # Normal-to-edge collection: do not occupy the centreline or install fixtures across the footpath.
 for key,name,kind,p,w in routes():
    if not name or kind not in ['residential','service']or name=='逸仙路':continue
    line=LineString(p)
    for m,s in enumerate(np.arange(12,line.length-9,21.3 if name in ['园东路','松园路','康乐路']else 32.6)):
        xy=lambda t:np.array(line.interpolate(t).coords[0])
        a=xy(s+.49)-xy(s-.49);a/=np.linalg.norm(a)
        b=a[::-1]*[-1,1]
        sign=1 if m%2 else -1
        P=xy(s)+b*(w/2-.39)*sign
        if name in ('岭南路','松园路') and s%3<1.2:continue
        wish('grille',key,P,a,.61,.334)
        if m%3==2 and name not in ('岭南路','松园路'):wish('cover',key,xy(s+6.7)+b*w*.18,a,.698,.698)
 u=np.array(read(QC/'亲新广场.json')['axis']);v=u[::-1]*[-1,1]
 origin=np.array(SQUARE.centroid.coords[0])
 for j in [-1.,1.]:
    # Keep the controlled recreational edge within the hard apron. Leave both crossings open.
    for x in [-15.,-10.9,10.9,15.]:
        wish('bench','way/262345156',origin+u*x+v*12.84*j,u*j,1.98,.72)
    for x in [-17.9,18.65]:
        wish('bin','way/262345156',origin+u*x+v*12.84*j,u*j,.87,.52)
    wish('rack','way/262345156',origin+u*20.90+v*j*6.74,-v,3.1,.84)
 # North Gate: orient towards open square, retain the existing western bench.
 for x,y,ang in [(176.55,699.,-.17),(187.4,700.2,2.78),(185.44,693.8,2.95),(189.05,704.65,2.78),(173.88,689.6,-.41)]:
    a=np.array([-np.sin(ang),np.cos(ang)])
    wish('bench','way/301035491',np.array([x,y]),a,1.98,.72)
 frame=np.array([-.207,-.978]);frame=frame/np.linalg.norm(frame)
 for x,y in [(177.17,701.7),(186.15,696.35)]:wish('bin','way/301035491',np.array([x,y]),frame,.87,.52)
 for x,y in [(184.08,687.6),(151.3,678.6)]:wish('grille','way/301035491',np.array([x,y]),frame,.61,.334)
 # Collect accurate apron heights, probing the same terrain used in the assembled view.
 q=np.array([r[4]for r in street])
 hit=allhits(q.reshape(-1,2)).reshape(-1,9,6)
 sq=field(SQUARE.bounds,lambda i,r: i in (294,297))
 rows=[]
 for i,(kind,key,pt,a,xy)in enumerate(street):
    res=hit[i];is_q=key=='way/262345156'
    if is_q:res=sample(sq,xy);res[:,0]+=.006
    if not np.isfinite(res).all()or np.isin(res[:,4],[0,1,12,13]).any():continue
    base=np.column_stack([xy-pt,np.ones(9)])
    fit=np.linalg.lstsq(base,res[:,0],rcond=None)[0]
    err=base@fit-res[:,0]
    if abs(err).max()>.006 or np.linalg.norm(fit[:2])>(.102 if kind in ['cover','grille']else .049):continue
    if kind in ('cover','grille') and key!='way/301035491' and not np.isin(res[:,4],[3,4]).all():continue
    rows.append(dict(id=len(rows)+1,kind=kind,way=key,xy=pt,axis=a,plane=fit,levels=res[:,0],probe_xy=xy,delta=abs(err).max(),inferred=True))
 print('objects',collections.Counter(d['kind']for d in rows),flush=True)
 write(QC/'校道设施落位.json',rows)
if __name__=='__main__':fixtures()
