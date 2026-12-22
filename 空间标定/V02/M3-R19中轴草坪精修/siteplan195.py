"""Calculate the cut on the *last saved* two grass carriers and partition the new approach slabs."""
import numpy as np,math,shapely as sh
from shapely.geometry import Polygon,LineString,box
from center195 import *
areas={
124:Polygon([(16.81,11.65),(20.192,11.65),(20.192,13.572),(23.449,13.572),(23.449,11.65),(26.398,11.65),(26.398,16.012),(25.814,17.05),(24.97,18.55),(23.408,19.684),(20.205,19.684),(18.54,18.314),(16.81,16.47)]),
80:Polygon([(9.388,15.371),(13.56,15.371),(13.56,20.14),(12.94,20.746),(9.995,20.746),(9.388,20.14)])}
# The two front courts are bounded by the existing stair and public way. The arcade stays planted.
beds={
80:[(6.712,9.24,12.58,18.86),(13.715,16.15,12.56,18.33)],
124:[(14.92,16.73,11.41,16.435),(26.496,28.94,11.48,15.992)]}
def world(i,p):
 a=np.array(p.exterior.coords);return Polygon(a@frames[i].T+frames[i].o)
def design():
    rings=[]
    for i,plaza in areas.items():
        rings.append(world(i,plaza.buffer(.084,join_style=2)))
        for x0,x1,y0,y1 in beds[i]:rings.append(world(i,box(x0,y0,x1,y1)))
    mask=sh.union_all(rings).buffer(.016,join_style=2)
    shapes=[list(k.exterior.coords)for k in sh.get_parts(mask)]
    dump(W/'plan.json',dict(masks=shapes,courts={n:list(p.exterior.coords)for n,p in areas.items()},beds=beds,hard=[list(world(n,p).exterior.coords)for n,p in areas.items()]))
    (W/'remove195.wkt').write_text(mask.wkt,'ascii')
    sh.prepare(mask)
    for obj in read(job/'field.json'):
        j=obj['index'];f=np.load(W/f'base{j}.npz');tri=f['v'][f['f']];poly=sh.polygons(tri[:,:,:2]);ix=np.flatnonzero(sh.intersects(mask,poly))
        kill=np.unique(f['p'][ix]);faces=[];parents=[]
        for k in np.flatnonzero(np.isin(f['p'],kill)):
            if poly[k].area<1.e-9:continue
            pts0=tri[k];eq=np.linalg.solve(np.c_[pts0[:,:2],np.ones(3)],pts0[:,2])
            for p in sh.get_parts(poly[k].difference(mask)):
                if p.area<1.e-9:continue
                for q in sh.get_parts(sh.constrained_delaunay_triangles(p)):
                    if q.area<1.e-8:continue
                    a=np.array(sh.orient_polygons(q).exterior.coords)[:3]
                    faces.append(np.c_[a,np.c_[a,np.ones(3)]@eq]);parents.append(int(f['p'][k]))
        np.savez_compressed(W/f'grass{j}.npz',remove=kill,add=np.array(faces),source=np.array(parents))
        print(j,len(kill),len(faces))
    for i,p in areas.items():
        x0,y0,x1,y1=p.bounds
        # Define control joints at panel spacing. Keep a separate material at each narrow joint.
        panels=[]
        step=(1.188 if i==124 else 1.042)
        marks=[]
        if i==124:
            for x in (18.06,20.51,23.004,25.381):
                marks.append(LineString([(x,15.142),(x+.24,19.25)]).buffer(.028,cap_style=2))
            marks.append(box(17.262,15.126,25.773,15.188))
        stripe=sh.union_all(marks)
        for col,x in enumerate(np.arange(x0,x1,step)):
            for row,y in enumerate(np.arange(y0,y1,1.325 if i==80 else 1.448)):
                bp=box(x,y,x+step,y+(1.325 if i==80 else 1.448))
                cut=p.intersection(bp);interior=bp.buffer(-.0035,join_style=2).intersection(p)
                if cut.is_empty:continue
                if stripe.intersects(cut):fillable=[(3,cut.intersection(stripe)),((col+row*27)%3,interior.difference(stripe)),(4,cut.difference(interior).difference(stripe))]
                else:fillable=[((col+row*27)%3,interior),(4,cut.difference(interior))]
                for mat,shape in fillable:
                    if shape.area<.00001:continue
                    t=sh.segmentize(shape,.275)
                    for poly in sh.get_parts(t):
                        if poly.area<.00001:continue
                        for tri in sh.get_parts(sh.constrained_delaunay_triangles(poly)):
                            if tri.area<.0000001:continue
                            arr=np.array(sh.orient_polygons(tri).exterior.coords)[:3]
                            def refine(A,B,C):
                                a,b,c=np.linalg.norm(B-A),np.linalg.norm(C-B),np.linalg.norm(A-C)
                                if max(a,b,c)>.31:
                                    if b>=a and b>=c:A,B,C=B,C,A
                                    elif c>=a:A,B,C=C,A,B
                                    m=.5*(A+B);refine(A,m,C);refine(m,B,C)
                                else:panels.append([mat,[A,B,C]])
                            refine(*arr)
        dump(W/f'court{i}.json',panels)
        print('paving',i,len(panels),p.area)
def test():
    mask=sh.from_wkt((W/'remove195.wkt').read_text('ascii')).buffer(-.00025)
    sh.prepare(mask);out=[]
    for j in [0,1]:
        q=np.load(W/f'saved{j}.npz');t=sh.polygons(q['v'][q['f']][:,:,:2]);ix=sh.intersects(mask,t)
        out.append([j,len(t),int(np.sum(ix)),float(sh.area(sh.intersection(t[ix],mask)).sum())])
    wr('地被裁切',out);print(out)
if __name__=='__main__':
 if 'test'in sys.argv:test()
 else:design()
