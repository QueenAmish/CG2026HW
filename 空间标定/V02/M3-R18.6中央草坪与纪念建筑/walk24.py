from plane24 import *
from interface22 import Sheet
from math import pi,cos,sin
def world(g,p):
 return sh.transform(g,lambda a:a@axes+p)
def roadscan():
 t=solid(np.concatenate([dat(i)for i in (0,1,2,3,4,5,6,7,8,9,10,48,49,59,60)]));idx=triindex(t)
 for p in [S,P]:
    for i in [0,1]:
        v=np.arange(-32,45,.05);a,b=(v,v*0)if i else (v*0,v)
        z=trun(idx,np.stack([a,b],1)@axes+p);q=np.where(z>0)[0]
        print(p,i,[(round(float(v[j[0]]),2),round(float(v[j[-1]]),2),round(z[j[0]],3))for j in np.split(q,np.where(np.diff(q)>4)[0]+1)if len(j)>3][:10])
def design():
    # Side stairs and the narrow north walk in the contemporary photograph.
    g=world(box(-6.78,-2.62,6.78,2.62).buffer(.43).union(box(-.685,2.87,.685,19.77)).union(box(-20.08,-.64,21.52,.64)),S)
    disk=Point(0,0).buffer(9.96,quad_segs=96)
    h=world(sh.union_all([disk,box(-1.08,9.6,1.08,29.19),box(-1.08,-59.60,1.08,-9.6)]),P)
    return g,h
def zones():
    g,h=design()
    for k,delta in enumerate([.034,.205]):
        mask=sh.union_all([g,h]).buffer(delta,quad_segs=6)
        tris=sh.get_parts(sh.constrained_delaunay_triangles(mask));v=sh.get_coordinates(tris).reshape(-1,4,2)[:,:3].reshape(-1,2)
        v=np.c_[v,np.full(len(v),-4.)].astype('f');f=np.arange(len(v),dtype='i').reshape(-1,3)[:,::-1]
        np.savez(WD24/f'mask{k}.npz',v=v,f=f)
    write(WD24/'landings.json',dict(areas=[g.area,h.area],footprints=[g.wkt,h.wkt]))
if __name__=='__main__':
 zones();roadscan()
 for a in [S,P]:
    t=read(WD/'trunk.json.gz');print([(i,pt(r[:2],a).round(2).tolist()) for i,r in enumerate(t)if abs(pt(r[:2],a)[0])<11 and abs(pt(r[:2],a)[1])<32])
