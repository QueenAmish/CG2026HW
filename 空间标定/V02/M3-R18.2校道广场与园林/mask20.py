from top20 import *
from garden20 import reserve
def main():
 # A light-weight mask mesh for eye-level herb LOD. Source vertices and road names stay frozen.
 pieces=[reserve().buffer(.064,quad_segs=4),SQUARE.buffer(.12),BLOCKS.buffer(.095)]
 for k in ('000284','000295','000296','000004','000220','000288'):
    p=np.load(TMP/(k+'.npz'))
    for q in read(TMP/(k+'.json')):
        if q['role']not in ('site','stair','foundation','floor') or q['lo'][2]>27:continue
        if any(t in q['key'].lower()for t in ('core','plant','footing','foundation','plinth','gallery','service_stair','escape','well')):continue
        a=p[q['num']];t=a[np.abs(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])[:,2])>.0001]
        if len(t):pieces.append(sh.union_all(sh.polygons(t[:,:,:2])).buffer(.07,quad_segs=4))
 for k in [200,53,134,59,60,56,57]:
    a=mesh(k)[0];cut=sh.polygons(a[:,:,:2]);s=sh.union_all(sh.get_parts(sh.make_valid(cut[sh.area(cut)>.0001]))).buffer(.064,quad_segs=3)
    pieces.append(s.simplify(.009))
 T=np.load(TMP/'saved/caps_0004.npz')['t']
 pieces.append(sh.union_all(sh.polygons(T[:,:,:2])).buffer(.11).simplify(.01))
 top=sh.union_all(pieces).buffer(.013,quad_segs=2).buffer(-.013,quad_segs=2).simplify(.014,preserve_topology=True)
 regions=sh.get_parts(sh.make_valid(top));regions=regions[(sh.area(regions)>.002)&(sh.get_type_id(regions)==3)]
 good=sh.get_parts(sh.constrained_delaunay_triangles(regions))
 q=sh.get_coordinates(good).reshape(-1,4,2)[:,:3]
 a,b=np.unique(q.reshape(-1,2).astype('f'),axis=0,return_inverse=True);f=b.reshape(-1,3);x=a[f];z=(x[:,1,0]-x[:,0,0])*(x[:,2,1]-x[:,0,1])-(x[:,2,0]-x[:,0,0])*(x[:,1,1]-x[:,0,1])
 f[z<0]=f[z<0,::-1];f=f[abs(z)>.0000005]
 pts=np.c_[a,np.full(len(a),-6.)].astype('f')
 np.savez_compressed(TMP/'footmask.npz',v=pts,f=f.astype('i'))
 write(QC/'草根避让域.json',dict(triangles=len(f),display=False,mask_m2=top.area,purpose='实际铺面、各向入口、道路登记宽度及建筑投影。仅对实时草茬与枯叶生成域做额外扣减。',method='one-way ray test in metric XY'))
 print(len(f),top.area,flush=True)
if __name__=='__main__':main()
