from context196 import *
import shapely as sh
from shapely.geometry import box,Polygon,LineString
import sys
fr=frames[80]
def make():
 t=[]
 for i in (46,57,62,67,75):
    q=np.load(temp196/f'map{i}.npz');v=fr.inv(q['v'][q['f']])
    keep=(v[:,:,0].min(1)<-12)&(v[:,:,0].max(1)>-21)&(v[:,:,1].min(1)<6.2)&(v[:,:,1].max(1)>2.95)
    t+=list(sh.polygons(v[keep,:,:2]))
 p=sh.union_all(sh.make_valid(np.asarray(t)))
 x=[]
 for y in np.linspace(3.544,5.571,19):
    r=sh.get_coordinates(p.intersection(LineString([(-23,y),(-12,y)])))
    x.append(float(r[:,0].max()))
 journal('西径边线',dict(edges=x,source='R19.5 · way/301016434'))
 print('entry ends',min(x),max(x))
 mask=box(-18.29,3.41,-10.82,5.72)
 for j in [0,1]:
    q=np.load(temp196/f'saved{j}.npz');tri=fr.inv(q['v'][q['f']]);a=sh.polygons(tri[:,:,:2])
    sel=np.flatnonzero(sh.intersects(a,mask))
    # validate196 saved the triangle vertices, so build the polygon index in Blender on reload.
    dump(temp196/f'extend{j}.json',sel.tolist())
    print(j,len(sel))
if __name__=='__main__':make()
