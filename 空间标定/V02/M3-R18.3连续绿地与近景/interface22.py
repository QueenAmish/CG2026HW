from plan22 import *
from shapely import from_wkb
from ecology21 import roots
from scipy.spatial import cKDTree
from collections import Counter
def trun(sample,q):
 i,j=sample[0].query(sh.points(q),predicate='intersects')
 a=np.full(len(q),-100.)
 if len(i):np.maximum.at(a,i,height(sample[1][j],q[i]))
 return a
def poly(a):return sh.union_all(sh.polygons(a[:,:,:2]))
def triindex(t):return sh.STRtree(sh.polygons(t[:,:,:2])),t
class Sheet:
 def __init__(self,t,store):
    self.tree,self.t=triindex(t);self.shape=sh.polygons(self.t[:,:,:2]);self.store=store
 def put(self,area,up,depth,kind):
    if area.is_empty:return
    for i in self.tree.query(area,predicate='intersects'):
        for face in sh.get_parts(area.intersection(self.shape[i])):
            if face.area<.000002:continue
            if not isinstance(face,Polygon)or len(face.interiors):continue
            c=np.array(face.exterior.coords)[:-1]
            if not face.exterior.is_ccw:c=c[::-1]
            q=height(self.t[i],c)+up
            self.store.append([kind,depth,np.c_[c,q].tolist()])
def main():
 rng=np.random.default_rng(34422);coh=read(WD/'cage.json')['courts']
 sport=planar(np.concatenate([surface(i)for i,d in enumerate(F)if d['key'].startswith('CAMPUS/TERRAIN/')and d['key'].endswith('/3')]))
 road=np.concatenate([planar(surface(i))for i,d in enumerate(F)if d['key'].startswith('CAMPUS/TERRAIN/')and d['key'].endswith('/1')])
 rt=triindex(road);sg=triindex(sport)
 d=np.load(WORK21/'grow.npz');v=d['v'];soft=v[d['f']].astype(float);st=triindex(soft)
 exclude=np.load(WORK21/'mask0.npz');no=triindex(exclude['v'][exclude['f']].astype(float))
 r=roots();tree=cKDTree(r[:,:2])
 logs=[];foot=[];masks=[];hard=[];access=[]
 for item in coh:
    mats=[];k=item['key']
    court=next(shape(q['geometry_local'])for q in GIS['open_areas']if q['osm_id']==k)
    # Align with the actual frozen sport / vegetation edge, even where the GIS polygon is clipped.
    signed=court.buffer(.006).intersection(poly(sport[sg[0].query(court.buffer(.01))])).buffer(0)
    bound=max(sh.get_parts(signed),key=lambda q:q.area).simplify(.008)
    physical=bound.buffer(-.003,join_style=2)
    ring=physical.exterior;corners=np.array(ring.coords)
    strips=Sheet(sport,mats)
    pads=[]
    for j,side in enumerate(item['sides']):
        pts=np.array(side['pts']);dir=pts[-1,:2]-pts[0,:2];dir/=np.linalg.norm(dir)
        n=np.array([-dir[1],dir[0]])
        for idx in side['gaps']:
            c=pts[idx:idx+2,:2].mean(0)
            half=min(1.18,side['span']/(len(pts)-1)*.5-.18)
            def face(q,w,l,h):return Polygon([c+dir*x+n*y for x,y in [(q,l),(w,l),(w,h),(q,h)]])
            opening=face(-half-.05,half+.05,-.30,1.3)
            pads.append(opening)
            length=sh.LineString([c,c+n*16])
            rin=poly(road[rt[0].query(length.buffer(1.4))])
            roadpts=length.intersection(rin)
            dis=float(Point(c).distance(roadpts)) if not roadpts.is_empty else 30.
            lead='gate'
            # Through paths only where both the court and a mapped walking surface bound the grass strip.
            if .63<dis<10.5:
                dx=face(-half,half,.05,dis+.45)
                if dx.distance(BLOCKS)>.13 and not sh.contains_xy(dx.buffer(.31),r[:,0],r[:,1]).any():
                    m=st[0].query(dx);g0=soft[m];under=poly(g0)
                    cut=dx.intersection(under).difference(bound).difference(rin)
                    if cut.area>.52 and cut.buffer(.08).intersects(bound) and cut.buffer(.08).intersects(rin) and cut.area>(dis-item['inset'])*half*1.72:
                        ap=Sheet(g0,mats);masks.append(cut)
                        lead='linked'
                        # Low mortar bed, broad staggered paving and dressed lateral border.
                        ap.put(cut,.002,.017,5)
                        for turn in (-1,1):
                            for z in np.arange(0,dis+.56,.58):
                                ap.put(cut.intersection(face(turn*half,turn*(half-.125),z+.002,z+.578)),.012,.011,int(rng.integers(0,3)))
                        mwidth=2*(half-.125)/4.
                        for h in range(4):
                            x=-half+.125+mwidth*h
                            for z in np.arange(-.35*(h%2),dis+.6,.70):
                                ap.put(cut.intersection(face(x+.0028,x+mwidth-.0028,z+.0025,z+.6975)),.009,.009,int(rng.integers(1,5)))
                        access.append(dict(key=k,c=c.tolist(),terminal=(c+n*dis).tolist(),width=half*2.,m=dis))
            # The gate threshold belongs to the court side of the true seam and is flush with the outer flags.
            strips.put(opening.intersection(physical),.003,.009,5)
            count=max(3,round(half*2/.50))
            for q in range(count):
                u=-half-.05+(2*half+.1)*q/count
                strips.put(face(u+.003,u+(2*half+.1)/count-.003,-.30,1.30).intersection(physical),.009,.008,int(rng.integers(0,4)))
            logs.append([k,j,idx,lead,round(dis,3)])
    no_gate=physical.difference(sh.union_all(pads))
    outer=no_gate.difference(physical.buffer(-.196,join_style=2))
    # Retain a bedding strip beneath the rounded stone seams and a narrow movement joint against the court coating.
    strips.put(no_gate.difference(physical.buffer(-.217,join_style=2)),.003,.024,5)
    for a,b in zip(corners[:-1],corners[1:]):
        L=np.linalg.norm(b-a)
        if L<.1:continue
        t=(b-a)/L;u=np.array([-t[1],t[0]])
        if not physical.contains(Point((a+b)*.5+u*.021)):u=-u
        N=max(1,round(L/.715))
        for j in range(N):
            start=a+t*(L*j/N+.0024);end=a+t*(L*(j+1)/N-.0024)
            # Miter at ends of each run through clipped distances to adjacent sides.
            A=start+u*.189+(t*.19 if j==0 else 0.)
            B=end+u*.189-(t*.19 if j==N-1 else 0.)
            if (B-A)@t<.05:continue
            q=Polygon([start,end,B,A]).intersection(outer)
            strips.put(q,.022,.024,int(rng.integers(0,3)))
    if k=='way/262345163':hard.append(bound)
    foot.append((k,len(mats),float(ring.length)))
    write(WD/('edge'+item['base']+'.json.gz'),mats)
 mask=sh.union_all(masks)
 write(NOTES/'接触带.json',dict(courts=foot,openings=logs,approaches=access,hard_m2=mask.area))
 print(foot,logs,'linked',len(access),flush=True)
 # The exact paths are integrated in both bands of dynamic instancing.
 for i,eps in enumerate([.128,.302,.033]):
    geom=mask.buffer(eps,quad_segs=3)
    if i<2:geom=geom.union(sh.union_all(hard).buffer(eps))
    parts=sh.get_parts(geom)
    a=sh.get_coordinates(sh.get_parts(sh.constrained_delaunay_triangles(parts))).reshape(-1,4,2)[:,:3]
    vv,ff=np.unique(a.reshape(-1,2).astype('f'),axis=0,return_inverse=True)
    np.savez(WD/f'lane{i}.npz',v=np.c_[vv,np.full(len(vv),-6.)].astype('f'),f=ff.reshape(-1,3).astype('i'))
 # Long primary buttress roots and forked ends follow the surveyed soft substrate, retreat at hard borders.
 logs=[];knots=read(WD/'trunk.json.gz');seq=0
 for x,y,h,radius,tag,parent in knots:
    if 'palm'in tag or '小乔' in tag or radius<.122:continue
    d2=min((x-u)**2+(y-v)**2 for u,v in [(608,-96),(-125,-490),(106,78),(58,429),(315,352),(457,-92),(367,253),(168,-4),(100,254)])
    if d2>29**2:continue
    p=np.array([x,y])
    if not mask.is_empty and mask.distance(Point(p))<1.4:continue
    if abs(trun(st,p[None])[0]-h)>.041:continue
    branch=[]
    for k in range(5):
        az=k*2.39996+rng.uniform(-.39,.39)
        turn=rng.uniform(-.68,.68);extent=rng.uniform(2.9,5.33)*min(radius,.31)
        u=np.linspace(.0,1.,16)
        q=az+turn*u+.1*np.sin(u*6.)
        c=p+np.c_[np.cos(q),np.sin(q)]*(.04+extent*u[:,None])
        w=radius*.38*(1.-u)**1.41+.009
        normal=np.c_[-np.sin(q),np.cos(q)]
        contact=np.stack([c,c+normal*w[:,None],c-normal*w[:,None]],1)
        z=trun(st,contact.reshape(-1,2)).reshape(-1,3)
        if z.min()<-20 or np.max(abs(z-h))>.27 or np.max(abs(np.diff(z[:,0])))>.056 or np.any(trun(no,contact.reshape(-1,2))>-20):continue
        if np.any(tree.query(c,k=2)[0][:,1]<.28):continue
        rise=radius*.74*(1.-u)**2.69+w*.54-.028*u**4
        branch.append(np.c_[c,z[:,0],w,rise].tolist())
    if branch:logs.append(dict(base=[x,y,h],radius=radius,source=tag,branches=branch))
 print('roots',len(logs),sum(len(x['branches'])for x in logs),flush=True)
 write(WD/'newroot.json.gz',logs)
if __name__=='__main__':main()
