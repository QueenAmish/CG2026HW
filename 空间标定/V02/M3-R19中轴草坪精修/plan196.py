"""R19.6. Surveyed base triangles remain the source; all changes affect the branch only."""
from context196 import *
import shapely as sh
from shapely.geometry import Point,Polygon,LineString,box
B32=batch.parent/'批次32'
edits=[80,81,89,91,124]
def revised(n):return next(B32.glob(f'{n:06d}*')) if n in edits else source(n)
def modelinfo(n):return read(revised(n)/'model.json')
def at(n,geom):
 f=frames[n]
 def go(v):return v@f.T+f.o
 return sh.transform(geom,go)
def grade(x,y,z):
 def S(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)
 a=S((y+1.1)/2.55)*(1-S((y-5.45)/2.25))
 lower=z-1.0524422*(1-S((-x-.60)/3.25))*a
 if x<=-.60:
    ramp=19.2+(-x-.60)*.042
    lower=min(lower,z+(min(z,ramp)-z)*a*S((x+11.9)/2.1))
 elif x>0:lower=z+(lower-z)*(1-S(x/.267))
 if -3.95<=x<=-.20 and -6.02<=y<=1.91:
    h=19.178+(1.52-y)*.084
    f=S((x+3.95)/.80)*S((-.2-x)/.94)*S((y+6.)/.86)*S((1.9-y)/.95)
    lower=min(lower,lower+(h-lower)*f)
 # Reserve the visible dog-leg path between the west low lights and the return wing.
 if -7.56<=x<=-3.81 and -3.55<=y<=4.62:
    h=19.387+(3.54-y)*.103
    f=S((x+7.56)/1.02)*S((-3.81-x)/.86)*S((4.62-y)/1.06)*S((y+3.55)/1.49)
    lower=min(lower,lower+(h-lower)*f)
 return lower
def earth():
 meta=next(p for p in read(temp196/'soil.json')if p[1]=='E+00 N-01 · 接地与绿地')
 arr=np.load(temp196/f'map{meta[0]}.npz')
 f=frames[80];tri=arr['v'][arr['f']];local=f.inv(tri)
 # Cut along the inside of the foundation walls and densify the new lightwell without changing the remainder.
 boundary=Polygon(f.inv(modelinfo(80)['terrain_void_world']))
 region=box(-12.1,-6.35,.3,7.94)
 both=sh.union_all([boundary,region]);sh.prepare(both)
 poly=sh.polygons(local[:,:,:2])
 hit=np.flatnonzero(sh.intersects(both,poly));kill=np.unique(arr['p'][hit])
 segs=[];parents=[]
 for j in np.flatnonzero(np.isin(arr['p'],kill)):
    s=poly[j];xy=local[j,:,:2]
    if s.area<1.e-9:continue
    eq=np.linalg.solve(np.c_[xy,np.ones(3)],local[j,:,2])
    remain=sh.make_valid(s).difference(boundary)
    pieces=[remain.difference(region)]
    rx=remain.intersection(region)
    if rx.area>1.e-9:
        a,b,c,d=rx.bounds
        X,Y=np.meshgrid(np.arange(math.floor(a/.203),math.ceil(c/.203)),np.arange(math.floor(b/.203),math.ceil(d/.203)))
        boxes=sh.box(X.ravel()*.203,Y.ravel()*.203,(X.ravel()+1)*.203,(Y.ravel()+1)*.203)
        pieces+=list(sh.intersection(boxes[sh.intersects(rx,boxes)],rx))
    for pol in pieces:
        for part in sh.get_parts(pol):
            if part.area<1.e-8:continue
            for t in sh.get_parts(sh.constrained_delaunay_triangles(part)):
                if t.area<1.e-8:continue
                a=np.array(sh.orient_polygons(t).exterior.coords)[:3];zz=np.c_[a,np.ones(3)]@eq
                p=np.c_[a@f.T+f.o,[grade(x,y,z)for (x,y),z in zip(a,zz)]]
                segs.append(p);parents.append(int(arr['p'][j]))
 np.savez_compressed(temp196/'slope.npz',remove=kill,vertices=np.array(segs),source=np.array(parents))
 print('grade',len(kill),len(segs),boundary.area,flush=True)
def masks():
    raw=[at(80,box(-12.1,-6.35,.416,7.94)),at(80,box(-3.3,-7.27,6.24,-5.21)),Polygon(modelinfo(80)['terrain_void_world']),at(89,Polygon(modelinfo(89)['garden_boundary_local'])),at(91,box(-2.25,4.83,2.25,9.08)),at(81,box(-7.65,5.377,-1.617,7.87)),at(81,box(1.616,5.377,7.65,7.88)),at(124,box(58.45,9.71,60.04,20.18))]
    raw.append(at(80,box(-7.03,-3.63,1.92,1.2)))
    raw.append(at(80,box(-7.043,-4.36,-3.717,4.57)))
    mask=sh.union_all(raw).buffer(.074,quad_segs=3)
    # Remove the retired 304 west spur from the new doorway plan, leaving the common field intact.
    masks=[list(p.exterior.coords)for p in sh.get_parts(mask)]
    dump(temp196/'plantcuts.json',masks)
    (temp196/'plantcuts.wkt').write_text(mask.wkt,'ascii')
    sh.prepare(mask)
    for j in [0,1]:
        q=np.load(W/f'saved{j}.npz')
        f=q['f'];p=q['p'];v=q['v'];poly=sh.polygons(v[f,:2])
        ix=np.flatnonzero(sh.intersects(mask,poly));kill=np.unique(p[ix]);fr=[];source=[]
        for a in np.flatnonzero(np.isin(p,kill)):
            if poly[a].area<1.e-8:continue
            pt=v[f[a]];eq=np.linalg.solve(np.c_[pt[:,:2],np.ones(3)],pt[:,2])
            for sub in sh.get_parts(sh.make_valid(poly[a]).difference(mask)):
                if sub.area<1.e-8:continue
                for t in sh.get_parts(sh.constrained_delaunay_triangles(sub)):
                    if t.area<1.e-8:continue
                    xy=np.array(sh.orient_polygons(t).exterior.coords)[:3]
                    fr.append(np.c_[xy,np.c_[xy,np.ones(3)]@eq]);source.append(int(p[a]))
        np.savez_compressed(temp196/f'grass{j}.npz',remove=kill,vertices=np.array(fr),source=np.array(source))
        print('grass',j,len(kill),len(fr),flush=True)
if __name__=='__main__':earth();masks()
