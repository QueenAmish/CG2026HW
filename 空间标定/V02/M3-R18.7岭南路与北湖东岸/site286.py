from basis286 import *
from scipy.spatial import cKDTree
def shapes():
 q=read(folder/'model.json')['entries'];r={a['key']:a for a in q}
 # Court benchmark: the water feature is a small circle, west of the centre of the long building, not a swimming pool.
 circle=Point(27.265,30.431)
 north=shape394(2)
 lo=shape392(1).union(rect(53.85,9.311,74.64,30.42)).union(rect(20.15,10,39.25,12.75))
 ground_mass=union([lo,north])
 pies=[]
 for p in q:
    w=p['width']*.5;c=np.array(p['center']);ax=np.array(p['direction']);perp=np.array([ax[1],-ax[0]])
    pies.append(Polygon([c+w*perp,c+ax*p['length']+perp*w,c+ax*p['length']-perp*w,c-w*perp]))
 return r,circle,ground_mass,pies
def test():
 rs,c,forms,stairs=shapes();p=union([forms,*stairs])
 print('shape',p.bounds,p.area,flush=True)
 for i in (6,7,38,39,40,41,42,45,67):
    t=surface(i);ok=sh.intersects(sh.polygons(t[:,:,:2]),world(p))
    if not ok.any():continue
    print('shape',i,round(outline(t[ok]).intersection(world(p)).area,2))
 print('pool',zz(*c.coords[0]))
 for k,o in rs.items():
    xy=np.array(o['toe']);z=o['grade'];d=np.array(o['direction']);nx=np.array([d[1],-d[0]])
    pts=xy+np.linspace(-o['width']*.5,o['width']*.5,11)[:,None]*nx
    h=trun(sample,tow(pts));print(k,xy.round(3),np.round([z,h.min(),h.max(),zz(*(xy+d*1.8)),z-h.min()],3),flush=True)
 for k,o in enumerate(data['points']):
    ids=np.flatnonzero(sh.intersects_xy(world(p.buffer(.5)),*np.array(o['v'])[:,:2].T))
    if len(ids):print('items',k,o['lib'],o['n'][:35],len(ids))
if __name__=='__main__':test()
