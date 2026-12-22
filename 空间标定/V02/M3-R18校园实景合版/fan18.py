import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base18 import *
# Twilight fan understates the 27 northern feather palms when viewed against the running track.
# Retain support, stems, original sockets and ring scar positions. Alternate shorter leaflets share the same live rachis.
def fan(o):
 m=o.data
 n=len(m.vertices);v=np.empty((n,3),'f');m.vertices.foreach_get('co',v.ravel())
 m.calc_loop_triangles();fa=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',fa.ravel())
 mi=np.empty(len(fa),'i');m.loop_triangles.foreach_get('material_index',mi)
 mats=list(m.materials)
 idx=[i for i,mat in enumerate(mats) if mat.name.endswith(('PalmBright','PalmGreen','PalmDark','PalmDry'))]
 # Leaf identification by the six faces incident on the folded rib. Ignore the separate spent leaf stalks.
 f=fa[np.isin(mi,idx)]
 base=f[(f[:,2]==f[:,0]+6)&(f[:,1]==f[:,0]+1),0]
 start=base[(base+6)<len(v)]
 assert len(start)%38==0,len(start)
 groups=start.reshape(-1,2,19)
 t=groups[:,:,:-1].ravel();u=groups[:,:,1:].ravel()
 assert np.all(u-t==7)
 tangent=v[u]-v[t]
 leaf=v[t[:,None]+np.arange(7)];new=v[u[:,None]+np.arange(7)]
 h=np.array([0,.07,.09,.09,.09,.07,.07])
 rng=np.random.default_rng(9237+int(o.name[-2:]))
 def sprout(alpha):
    stem=(1-alpha)*v[t]+alpha*v[u]
    inc=(1-alpha)*(leaf-v[t,None])+alpha*(new-v[u,None])
    l=inc*rng.uniform(.80,1.14,(len(t),1,1))
    l[:,:,2]+=rng.uniform(-.13,.18,(len(t),1))*np.array([0,.54,.75,1.,.75,.54,.54])
    l[:,[1,2,4,5]]+=(tangent[:,None]*np.array([-.035,-.015,.015,.035])[None,:,None])
    return (stem[:,None]+l).reshape(-1,3)
 add=sprout(.5)
 mapping=np.full(n,-1,'i');mapping[fa[:,0]]=mi
 tag=mapping[t]
 assert np.isin(tag,idx).all()
 tri=np.array([[0,1,6],[1,2,6],[2,3,6],[3,4,6],[4,5,6],[5,0,6]])
 strips=(tri[None]+(np.arange(len(t))[:,None,None]*7+n)).reshape(-1,3)
 co=np.r_[v,add].astype('f');ff=np.r_[fa,strips].astype('i')
 newm=bpy.data.meshes.new(m.name+'_fronds')
 newm.vertices.add(len(co));newm.vertices.foreach_set('co',co.ravel())
 newm.loops.add(ff.size);newm.loops.foreach_set('vertex_index',ff.ravel())
 newm.polygons.add(len(ff));newm.polygons.foreach_set('loop_start',np.arange(len(ff),dtype='i')*3)
 for mat in mats:newm.materials.append(mat)
 newm.polygons.foreach_set('use_smooth',np.ones(len(ff),'?'));newm.polygons.foreach_set('material_index',np.r_[mi,np.repeat(tag,6)].astype('i'))
 newm.update(calc_edges=True);o.data=newm
 return dict(name=o.name,original_leaflets=len(start),extra=len(t),retained_vertices=n,base_anchor_error=float(np.linalg.norm(co[n::7]-(v[t]+v[u])*.5,axis=1).max()))
s=op(R18LIB/'英东运动场.blend')
r=[fan(o) for o in s.objects if o.name.startswith('YD.Palms')]
print(len(r),sum(row['extra']for row in r),flush=True)
assert len(r)==7
write(CHECK/'英东北缘羽叶.json',r)
save(D/'英东运动场.blend')
