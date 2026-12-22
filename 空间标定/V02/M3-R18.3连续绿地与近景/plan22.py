from detail22 import *
from top20 import BASE0,F,sh,shape,BLOCKS,ROUTES
from shapely.geometry import Polygon,Point,LineString
from scipy.spatial import cKDTree
from collections import Counter
def surface(i,j=None):
 d=np.load(BASE0/F[i]['file']);x=d['v'][d['f']].astype(float)
 return x if j is None else x[d['i']==j]
def planar(t):
 normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
 return t[abs(normal[:,2])>1.e-6]
def height(t,x):
 n=np.cross(t[...,1,:]-t[...,0,:],t[...,2,:]-t[...,0,:])
 return t[...,0,2]-(n[...,:2]*(x-t[...,0,:2])).sum(-1)/n[...,2]
def courts():
 data=read(ROOT/'道路/运动场地/工作/运动场地拟合数据.json')
 tri=planar(np.concatenate([surface(i)for i,d in enumerate(F) if d['key'].startswith('CAMPUS/TERRAIN/')and d['key'].endswith('/3')]))
 polys=sh.polygons(tri[:,:,:2]);tree=sh.STRtree(polys)
 def project(pts):
    i,j=tree.query(sh.points(pts),predicate='intersects');out=np.full(len(pts),-100.)
    np.maximum.at(out,i,height(tri[j],pts[i]));return out
 assign={d['field']:d['kind'] for d in data['fixtures']}
 # Fences are grouping boundaries; avoid closing the walking gaps between different sports.
 wanted=['262345163','262345165','262345158','954128484','954128485','301319389','540000491','658734217','300917753','301319390']
 allsets=[];declined=[]
 zones=read(ROOT/'道路/运动场地/逐场地几何与证据.json')
 trunks=np.load(QC/'根脚定版.npz');t=trunks['xyz'][trunks['kind']>=20,:2]
 from top20 import trees
 tree_xy=cKDTree(np.r_[trees()[:,:2],t])
 foot=np.load(TMP/'footmask.npz');xy=foot['v'][foot['f']][:,:,:2];hard=sh.union_all(sh.polygons(xy))
 for number in wanted:
    key='way/'+number
    poly=next(shape(d['geometry_local'])for d in GIS['open_areas'] if d['osm_id']==key)
    tags=np.array([o['center'] for o in data['fixtures'] if o['field']==key])
    if number in ('262345165','658734217'):
        hidden=sh.union_all(polys[tree.query(poly,predicate='intersects')])
        poly=max(sh.get_parts(poly.intersection(hidden)),key=lambda g:g.area).simplify(.20)
        # At the indoor hall the west edge of the registered pitch reaches under the building.
        # The fence follows the actual available four-court strip, excluding the projecting shoulders.
        if number=='262345165':poly=Polygon([(366.18,-47.97),(407.90,-46.6),(412.36,-120.85),(367.86,-122.12)])
        if number=='658734217':poly=Polygon([(466.6,-253.59),(533.65,-252.1),(534.45,-273.33),(466.6,-275.70)])
    passed=False
    for off in (.52,.85,1.13,1.55,1.89):
        ring=poly.buffer(-off,join_style=2).simplify(.16).exterior
        vs=np.array(ring.coords)
        gap=float(min(Point(q).distance(ring)for q in tags))
        if gap<1.26:continue
        marks=np.vstack([d['vertices']for d in data['markings']if d['field']==key])
        inside=Polygon(ring)
        if not sh.contains_xy(inside,tags[:,0],tags[:,1]).all():continue
        if not sh.contains_xy(inside.buffer(-.42),marks[:,0],marks[:,1]).all():continue
        # Sample actual support on the signed sports triangles, including near-foot corners.
        if ring.distance(BLOCKS)<.29:continue
        sides=[];valid=True
        for a,b in zip(vs[:-1],vs[1:]):
            span=np.linalg.norm(b-a)
            count=int(np.ceil(span/2.95));step=span/count
            if step<.38:valid=False;break
            x=np.linspace(a,b,count+1)
            floor=project(x)
            if min(floor)<-20:valid=False;break
            axis=(b-a)/span;normal=np.array([axis[1],-axis[0]])
            corner=x[:,None]+np.array([.107*axis*j+.107*normal*h for j in [-1,1]for h in [-1,1]])[None]
            z=project(corner.reshape(-1,2)).reshape(len(x),4)
            # Reject support gaps before producing a fence, no dummy foundations.
            if z.min()<-20 or np.max(abs(z-floor[:,None]))>.070:valid=False;break
            mids=project(np.linspace(a,b,count*12+1)).reshape(-1)
            delta=mids-np.interp(np.arange(count*12+1)/12.,np.arange(count+1),floor)
            if min(mids)<-20 or max(abs(delta))>.108:valid=False;break
            safe=(tree_xy.query(x)[0]>.36)&(~sh.contains_xy(hard,x[:,0],x[:,1]))
            lengths=np.arange(count)+.5
            clear=np.minimum(tree_xy.query((x[1:]+x[:-1])/2)[0],5.)
            blocked=(~safe[:-1])|(~safe[1:])|(clear<.33)
            sides.append(dict(pts=np.c_[x,floor].tolist(),pad=z.tolist(),span=float(span),gaps=np.where(blocked)[0].tolist(),delta=float(abs(delta).max())))
        if not valid:continue
        if sum(len(i['gaps']) for i in sides)>.135*sum(len(i['pts'])for i in sides):continue
        for j in np.argsort([-s['span']for s in sides])[:2]:
            side=sides[j];count=len(side['pts'])-1
            # Preserve circulation near ends and between adjacent courts.
            ps=[.26,.74] if side['span']>78 else [.48]
            for u in ps:
                ix=min(count-2,max(1,int(count*u)))
                if all(abs(ix-q)>1 for q in side['gaps']):side['gaps'].append(ix)
        allsets.append(dict(key=key,base=number,sides=sides,kind=assign[key],inset=off,fixture_clear=gap,height=3.65 if assign[key]=='tennis_net'else 3.18))
        passed=True;break
    if not passed:declined.append(number)
 write(WD/'cage.json',dict(courts=allsets,held=declined))
 print([(d['base'],len(d['sides']),sum(len(s['gaps'])for s in d['sides']))for d in allsets],declined,flush=True)
def road():
 d=surface(364,8)
 asphalt=sh.union_all(sh.polygons(d[:,:,:2]))
 approach=np.load(TMP/'000284.npz')['t7'].astype(float)
 t=approach[np.cross(approach[:,1]-approach[:,0],approach[:,2]-approach[:,0])[:,2]>.0001]
 landing=sh.union_all(sh.polygons(t[:,:,:2]))
 foot=landing.difference(asphalt);surfs=[]
 class Cut:
    def __init__(self,tr):
        self.tr=tr;self.sh=sh.polygons(tr[:,:,:2]);self.st=sh.STRtree(self.sh)
    def split(self,poly,material,up,depth):
        if not poly or poly.area<.0002:return
        for i in self.st.query(poly,predicate='intersects'):
            pi=poly.intersection(self.sh[i])
            for face in sh.get_parts(pi):
                if face.area<.000002:continue
                if len(face.interiors):raise ValueError('inner')
                c=np.array(face.exterior.coords)[:-1]
                if not face.exterior.is_ccw:c=c[::-1]
                z=height(self.tr[i],c)+up
                surfs.append([material,depth,np.c_[c,z].tolist()])
 cap=Cut(t);lane=Cut(d)
 # Local substrate for the remaining ends. The original top sits 12.5 mm above the roadway.
 cap.split(foot,0,-.0126,.046)
 def quad(pos,u,v,a,b,c,e):return Polygon([pos+u*x+v*y for x,y in [(a,c),(b,c),(b,e),(a,e)]])
 axis=np.array([-.974102,.226124]);axis/=np.linalg.norm(axis);n=np.array([axis[1],-axis[0]])
 line=max(sh.get_parts(asphalt),key=lambda q:q.area)
 exterior=np.array(line.exterior.coords)
 mark=exterior[(exterior[:,0]<-106)&(exterior[:,0]>-172)]
 edge=mark@np.array([.22568,.9742]);top=mark[edge>edge.max()-.045]
 k,c=np.polyfit(top[:,0],top[:,1],1);axis=np.array([-1.,-k]);axis/=np.linalg.norm(axis);n=np.array([axis[1],-axis[0]])
 P=np.array([-121.,-121.*k+c])
 rng=np.random.default_rng(19431)
 for j in range(-53,96):
    for l in range(-18,15):
        q=quad(P,axis,n,j*.595+.003,(j+1)*.595-.003,l*.32+.003,(l+1)*.32-.003)
        if q.intersects(foot):cap.split(foot.intersection(q),int(rng.integers(1,5)),-.009,.004)
 # Twin lines of fine-cut kerbstones and a shallow drainage run, each cut to its carrier plane.
 for j in range(-20,71):
    a=j*.68;b=a+.68
    for l,(dist,w) in enumerate([(-.179,.157),(-.354,.169),(-3.409,.146)]):
        q=quad(P,axis,n,a+.0026,b-.0026,dist,dist+w)
        if l==1 and j in (5,36,57):
            lane.split(q,6,.002,.003)
            for a0,b0,u,v in [(a+.0026,a+.021,0,w),(b-.021,b-.0026,0,w),(a+.021,b-.021,0,.016),(a+.021,b-.021,w-.016,w)]:
                lane.split(quad(P,axis,n,a0,b0,dist+u,dist+v),5,.007,.0055)
            for h in range(19):
                a0=a+.026+h*.0333;lane.split(quad(P,axis,n,a0,a0+.017,dist+.016,dist+w-.016),5,.0068,.0051)
        else:lane.split(q,int(rng.integers(1,5)),.013 if l==0 else .005 if l==2 else .004,.016 if l==0 else .006)
 # Check the removed area using all triangle intersection vertices.
 A=sh.polygons(t[:,:,:2]);B=sh.polygons(d[:,:,:2]);i,j=sh.STRtree(B).query(A,predicate='intersects')
 co,ref=sh.get_coordinates(sh.intersection(A[i],B[j]),return_index=True)
 dh=height(t[i[ref]],co)-height(d[j[ref]],co)
 write(WD/'road.json',surfs)
 rec=dict(approach_m2=landing.area,reassigned_m2=landing.intersection(asphalt).area,remaining_m2=foot.area,residual_intersection_m2=foot.intersection(asphalt).area,dh_range=[float(dh.min()),float(dh.max())],n=len(surfs),P=P.tolist(),u=axis.tolist(),k=k,source='284 SITE.NORTH_APPROACH × R18/NETWORK/LINK/141')
 write(NOTES/'生命科学楼北侧.json',rec);print(rec,flush=True)
if __name__=='__main__':road();courts()
