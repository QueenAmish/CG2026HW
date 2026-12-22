from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from avenue192 import *
def warp(v,b,seed):
 # Correlated wood, leaf and epiphyte displacement. No displacement at ground level.
 x,y,z=(v-np.asarray(b)).T
 w=np.clip((z-1.16)/2.2,0,1)
 p=seed*.812
 a=.137*np.sin(.68*y+.33*x+z*1.63+p)+.048*np.sin(1.09*x-1.33*y+2.7*z+2*p)
 b=.158*np.cos(.78*x-.52*y-1.29*z+2*p)+.043*np.cos(.9*x+1.58*y+2.54*z+p)
 c=.135*np.sin(.99*y+.95*x+.16*z+3*p)+.044*np.sin(x*2.8-2.23*y+p)
 return v+w[:,None]*np.stack((a,b,c),1)
def prep(o,j,anchor):
 m=o.data
 bm=bmesh.new();bm.from_mesh(m)
 large=set();nodes=set()
 for face in bm.faces:
    if len(face.verts)>=8:nodes.update(face.verts)
 while nodes:
    v=nodes.pop()
    if v in large:continue
    large.add(v)
    for e in v.link_edges:
        if e.other_vert(v)not in large:nodes.add(e.other_vert(v))
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in large],context='VERTS')
 bm.to_mesh(m);bm.free();m.update()
 v=xyz(o);v=warp(v,anchor,j)
 # Thin, varying flutes in the bark merge into a single throat below each fork.
 x,y,z=(v-np.asarray(anchor)).T
 r=np.hypot(x,y);a=np.arctan2(y,x)
 t=np.clip((2.75-z)*.48,0,1)*np.clip((1.57-r)*1.04,0,1)
 f=(.072*np.sin(8*a+.32*z)+.041*np.cos(13*a-.41*z)+.04*np.sin(5*a+j))*t
 v[:,0]+=np.cos(a)*f;v[:,1]+=np.sin(a)*f
 m.vertices.foreach_set('co',v.astype('f').ravel());m.update()
 bpy.context.view_layer.objects.active=o;o.select_set(True)
 m.remesh_voxel_size=.037 if j in (0,1,2,8) else .046
 m.remesh_voxel_adaptivity=0.
 if hasattr(m,'use_remesh_preserve_volume'):m.use_remesh_preserve_volume=False
 assert 'FINISHED'in bpy.ops.object.voxel_remesh()
 mod=o.modifiers.new('枝干接续','SMOOTH');mod.factor=.64;mod.iterations=5
 bpy.ops.object.modifier_apply(modifier=mod.name)
 o.select_set(False)
 m=o.data
 bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table()
 base=Vector(anchor);root=min(bm.verts,key=lambda v:(v.co-base).length)
 shell=set();nodes={root}
 while nodes:
    v=nodes.pop()
    if v in shell:continue
    shell.add(v)
    for e in v.link_edges:
        q=e.other_vert(v)
        if q not in shell:nodes.add(q)
 unlinked=[v for v in bm.verts if v not in shell]
 if unlinked:bmesh.ops.delete(bm,geom=unlinked,context='VERTS')
 openedges=sum(not e.is_manifold for e in bm.edges);bm.normal_update();bm.to_mesh(m);bm.free();m.update()
 m.calc_loop_triangles();tri=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',tri.ravel())
 v=xyz(o)
 note('shell',j,len(v),len(tri),openedges,len(unlinked),np.ptp(v,axis=0).round(2))
 np.savez_compressed(buf/f'collar{j}.npz',v=v.astype('f'),f=tri)
 return dict(j=j,vertices=len(v),tri=len(tri),loose_shell_vertices_removed=len(unlinked),nonmanifold=openedges)
def run():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 with bpy.data.libraries.load(str(target),link=False)as(src,dst):
    dst.objects=[n for n in src.objects if n.startswith('东道 · 古榕形 ')and '枝上'not in n and '梢叶'not in n]
 out=[]
 for o in dst.objects:
    if o is None or o.get('r192_role')!='wood':continue
    bpy.context.scene.collection.objects.link(o);bpy.context.view_layer.update()
    j=int(o.name.split('古榕形 ')[1][:2])
    out.append(prep(o,j,list(o['r192_base'])))
 assert len(out)==9
 dump(proof/'枝干连通复核.json',out)
if __name__=='__main__':run()
