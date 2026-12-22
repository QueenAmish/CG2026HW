from ecology21 import *
def protect():
 data=np.load(TMP/'footmask.npz')
 cut=sh.union_all(sh.polygons(data['v'][data['f']][:,:,:2]))
 d=np.load(WORK21/'grow.npz');beds=d['v'][d['f'][d['bed']==1]][:,:,:2]
 beds=sh.union_all(sh.polygons(beds)).simplify(.003)
 # Raised tree islands and the grass ramp have their own surveyed pavement edges.
 cut=sh.union_all([cut,WATER,BLOCKS]).difference(beds.buffer(.015))
 for j,e in enumerate((.038,.188)):
    ground=cut.buffer(e,quad_segs=3).union(beds.buffer(.045).difference(beds.buffer(-e))).simplify(.012)
    regions=sh.get_parts(sh.make_valid(ground));regions=regions[(sh.area(regions)>.0001)&(sh.get_type_id(regions)==3)]
    tri=sh.get_parts(sh.constrained_delaunay_triangles(regions))
    vs=sh.get_coordinates(tri).reshape(-1,4,2)[:,:3]
    a,f=np.unique(vs.reshape(-1,2).astype('f'),axis=0,return_inverse=True)
    f=f.reshape(-1,3).astype('i');v=np.c_[a,np.full(len(a),-8.)].astype('f')
    t=v[f];u=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2];f[u<0]=f[u<0,::-1];f=f[abs(u)>.0000001]
    np.savez_compressed(WORK21/f'mask{j}.npz',v=v,f=f)
    print(j,len(v),len(f))
 # Remove the buried original terrain below the two raised beds at run time.
 tri=sh.get_parts(sh.constrained_delaunay_triangles(beds))
 a,f=np.unique(sh.get_coordinates(tri).reshape(-1,4,2)[:,:3].reshape(-1,2).astype('f'),axis=0,return_inverse=True)
 np.savez_compressed(WORK21/'mask2.npz',v=np.c_[a,np.full(len(a),-7.)].astype('f'),f=f.reshape(-1,3).astype('i'))
if __name__=='__main__':protect()
