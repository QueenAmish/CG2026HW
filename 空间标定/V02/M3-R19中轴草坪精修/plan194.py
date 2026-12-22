from center194 import *
import math,numpy as np,shapely as sh
from shapely.geometry import Polygon,Point,LineString
B=D.parent/'全校高精度白模/批次31'
def folder(n):return next(B.glob(f'{n:06d}*'))
def parts(n):return read(folder(n)/'model.json')
def local(n,ps):
 m=np.array(ids[n]['shape']['coordinates'][0][:-1]);O=m.mean(0);a=m[1]-m[0];a/=np.linalg.norm(a)
 return O+np.array(ps)@np.array([a,[-a[1],a[0]]])
buildings=[80,81,89,91,115,124]
def cutouts():
 return [Polygon(local(89,[(-6.14,-5.84),(6.14,-5.84),(6.14,5.84),(-6.14,5.84)])),Polygon(parts(115)['terrain_void_world'])]
def patches():
 a=np.load(cache/'ground26.npz');v=a['v'];L=v[:,:,:2]
 areas=sh.union_all(cutouts());sh.prepare(areas)
 sel=np.flatnonzero(sh.intersects(areas,sh.polygons(L)))
 faces=[]
 first=[ix for ix in sel if Polygon(L[ix]).intersection(areas).area>1.e-10]
 drop=sorted(set(int(a['f'][ix])for ix in first))
 for ix in np.flatnonzero(np.isin(a['f'],drop)):
    poly=Polygon(L[ix])
    if poly.area<1.e-10:continue
    d=poly.difference(areas)
    eq=np.linalg.solve(np.c_[L[ix],np.ones(3)],v[ix,:,2])
    for s in sh.get_parts(d):
        if s.area<1.e-9:continue
        for tri in sh.get_parts(sh.constrained_delaunay_triangles(s)):
            if tri.area<1.e-9:continue
            pts=np.array(sh.orient_polygons(tri).exterior.coords)[:3]
            faces.append([np.c_[pts,np.c_[pts,np.ones(3)]@eq],int(a['m'][ix])])
 assert len(drop)==len(set(drop))
 dump(job/'cuts.json',dict(remove=drop,replace=faces,base=read(cache/'surface.json')[26]['name'],surface=areas.area))
 print('cuts',len(drop),len(faces),areas.area)
def cover():
 shapes={i:Polygon(ids[i]['shape']['coordinates'][0])for i in buildings}
 shapes[115]=Polygon(np.array(parts(115)['wall_outline_world'])[:,:2])
 shapes[91]=Polygon(local(91,[(-11.35,-4.94),(11.35,-4.94),(11.35,4.94),(-11.35,4.94)]))
 spaces=[(80,[(131.78,-138.70),(135.73,-148.43)],1.67),(81,[(-106.44,-90.12),(-107.6,-96.9)],1.99),(89,[(198.56,-81.51),(205.6,-82.93)],1.45),(91,local(91,[(0,4.72),(0,16.49)]),2.14),(115,[(60.73,-83.02),(83.45,-86.39)],1.6),(115,[(87.89,-73.48),(88.3,-71.1)],1.36),(124,[(114.14,-193),(114.48,-196.8)],1.9),(124,[(150.47,-187.18),(156,-186.74)],1.54)]
 for n in [80,81,89,91,115,124]:
    print('site',n,round(shapes[n].area,2),shapes[n].is_valid)
 roads=[LineString(p).buffer(w,cap_style=2)for n,p,w in spaces]
 check=sh.union_all([p.buffer(.43) for p in shapes.values()]+roads)
 low=sh.union_all([p.buffer(.12)for p in shapes.values()]+[q.buffer(-.045)for q in roads])
 tree=sh.union_all([check]+[Point(x,y).buffer(r)for x,y,r in [(139.50,-104.90,.6),(76.3,-83,2.6),(77.25,-90.04,2.82),(160.1,59.9,1.)]])
 def polygons(p):return [list(k.exterior.coords) for k in sh.get_parts(p)if k.area>0]
 dump(job/'avoid.json',dict(low=polygons(low),high=polygons(tree),blocks={i:list(o.exterior.coords)for i,o in shapes.items()}))
def lanes():
 near=np.array([83.2093,-86.3833]);tow=np.array([.988947,-.14827])
 bases=[(near,-tow,8.9),(np.array(local(91,[(0,0)])[0]),np.array([.148026,.988983]),11.94),(np.array(local(89,[(0,.27)])[0]),np.array([-.980517,.196433]),10.58),(np.array([131.78,-138.7]),np.array([-.3757,.92673]),0.),(np.array([155,-186.81]),np.array([1,0]),0.)]
 for o,d,start in bases:
    run=LineString([o+d*start,o+d*(start+27)])
    print('start',np.round(o+d*start,2))
    for ix in [7,27,38,43,50,56]:
        f=np.load(cache/f'ground{ix}.npz');t=f['v'][:,:,:2];nearby=sh.polygons(t)
        m=sh.intersects(nearby,run)
        if not m.any():continue
        p=sh.union_all(sh.make_valid(nearby[m])).intersection(run)
        z=sh.get_coordinates(p)
        if len(z):print(ix,[round(float(f),2)for f in (np.min((z-o)@d),np.max((z-o)@d))])
if __name__=='__main__':patches();cover();lanes()
