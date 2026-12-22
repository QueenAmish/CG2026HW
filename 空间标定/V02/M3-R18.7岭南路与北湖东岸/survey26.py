from site286 import *
from edition26base import *
from shapely.ops import nearest_points
def local_mesh(i):
 a=surface(i);a[:,:,:2]=tod(a[:,:,:2]);return a
def baseline():
 work=box(-55,-37,115,114)
 t=np.concatenate([local_mesh(i)for i in (6,38,40)])
 hard=np.concatenate([local_mesh(i)for i in (7,39,41,48)])
 closed=outline(hard).intersection(work).buffer(.0005,quad_segs=1).buffer(-.00045,quad_segs=1)
 soft=outline(t).intersection(work).buffer(.0003,quad_segs=1).buffer(-.0003,quad_segs=1)
 lake=outline(local_mesh(42)).intersection(work)
 for name,obj in [('soft',soft),('hard',closed),('lake',lake)]: (DATA/(name+'.wkb')).write_bytes(sh.to_wkb(obj))
 np.savez_compressed(DATA/'basis.npz',t=t,hard=hard)
 for i,r in shapes()[0].items():
    cp=Point(*r['toe']);h=nearest_points(cp,closed)[1];print(i,'road',np.array(h.coords[0]).round(2),'m',round(cp.distance(h),2))
 for x in (-22,-16,-11,-5,0,10,18,24,40,45,59,70,83):
    it=LineString([(x,-32),(x,113)])
    print(x,'paved',[(round(p.bounds[1],1),round(p.bounds[3],1))for p in sh.get_parts(it.intersection(closed)) if p.length>.18],'soft',[(round(p.bounds[1],1),round(p.bounds[3],1))for p in sh.get_parts(it.intersection(soft)) if p.length>.18])
 print('intersections',soft.intersection(closed).area)
 for j,e in enumerate(data['points']):
    pos=tod(e['v'])
    if not('乔木' in e['n'] or 'palm' in e['n']or 'tree'in str(e['role']) or 'fig' in e['n']):continue
    sel=(pos[:,0]>-23)&(pos[:,0]<87)&(pos[:,1]>-14)&(pos[:,1]<97)
    if sel.any():print('tree',j,e['n'][:16],pos[sel][:15].round(1).tolist())
if __name__=='__main__':baseline()
