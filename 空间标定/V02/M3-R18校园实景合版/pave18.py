import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from apply18 import *
from mathutils import Vector
def surf(k,label,col,rough,slug):
 m=bpy.data.materials.new(label);m.use_nodes=True;m.diffuse_color=rgb(col)
 n=m.node_tree.nodes['Principled BSDF']
 n.inputs['Base Color'].default_value=rgb(col);n.inputs['Roughness'].default_value=rough
 overlay(m,atlas,slug,None,False,'场地')
 return m
def mesh(v,f,mi,k,description):
 m=bpy.data.meshes.new(description)
 m.vertices.add(len(v));m.vertices.foreach_set('co',np.asarray(v,dtype='f').ravel())
 m.loops.add(f.size);m.loops.foreach_set('vertex_index',np.asarray(f,'i').ravel())
 m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(len(f),dtype='i')*f.shape[1])
 for mat in mats:m.materials.append(mat)
 m.polygons.foreach_set('material_index',np.asarray(mi,'i'));m.update(calc_edges=True)
 o=bpy.data.objects.new(description,m);coll.objects.link(o)
 o['component_id']='R18/NETWORK/'+k;o['source']='R17.2 / native public triangles';o['evidence']='inferred';o['display_only']=True
 return o
def edges():
 a=np.load(D/'kerb.npz');seg=a['seg'];codes=a['ref'];rng=np.random.default_rng(431)
 # Chamfered header. Top +5 mm over the wearing course and both toes embedded in the host.
 for no in sorted(set(codes[:,0])):
    chosen=codes[:,0]==no
    r=seg[chosen];n=len(r)
    sides=r[:,[0,2]][:,:,[0,2]]
    x=sides[:,:,0];y=sides[:,:,1]
    u=np.array([0.,.029,.971,1.,1.,0.])
    height=np.array([.001,.005,.005,.001,-.019,-.019])
    v=x[:,:,None,:]+(y-x)[:,:,None,:]*u[None,None,:,None]
    v[:,:,:,2]+=height[None,None,:]
    # parallel end caps, four triangles each, continuous six-side ring
    faces=[]
    for i in range(6):
        j=(i+1)%6;faces.extend([(i,i+6,j+6),(i,j+6,j)])
    for i in range(1,5):
        faces.extend([(0,i,i+1),(6,7+i,6+i)])
    f=(np.array(faces)[None,:,:]+np.arange(n)[:,None,None]*12).reshape(-1,3)
    mi=rng.choice([0,1,2,3],size=n,p=[.42,.26,.24,.08])+4*codes[chosen,2]
    o=mesh(v.reshape(-1,3),f,np.repeat(mi,len(faces)),f'KERB/{no:03d}',f'齐平收边 · 地表 {no:03d} · {n} 块')
    o['stone_count']=n;o['support']=int(no)
    o.data.attributes.new('r18_stone_id','INT','FACE').data.foreach_set('value',np.repeat(np.flatnonzero(chosen).astype('i'),len(faces)))
def overlay_paths():
 a=np.load(D/'weave.npz');p=a['tri'];tiles=a['tile'];code=a['kind']
 for no in sorted(set(tiles)):
    sel=tiles==no;v=p[sel].reshape(-1,3);v[:,2]+=.0035
    v,idx=np.unique(np.round(v,6),axis=0,return_inverse=True)
    f=idx.reshape(-1,3)
    ok=(np.abs(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])[:,2])>.0000004)
    o=mesh(v,f[ok],8+code[sel][ok],f'LINK/{no:03d}',f'分区面层 · 地表 {no:03d}')
    o['support']=int(no)
def rounded():
 a=np.load(D/'west.npz')
 p=a['tri'].copy();v=p.reshape(-1,3);v[:,2]+=np.repeat(np.where(a['tag']>=7,.0018,.008),3)
 v,ix=np.unique(v.astype('f'),axis=0,return_inverse=True);f=ix.reshape(-1,3)
 good=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])[:,2]>1.e-9
 base=len(mats)
 for j,h in enumerate(['ece7d9','998e7a','a44433','a94735','983c2e','817768','c9bda2','657b39','607439']):
    mats.append(surf(j,'西球场 · '+['白线','边带','朱红','深红','边道','浅沟','压边','草坪甲','草坪乙'][j],h,.79,'pitch' if j>=7 else 'stone' if j in (1,5,6) else 'rubber'))
 o=mesh(v,f[good],a['tag'][good]+base,'WEST/1100873670','西球场 · 分道及圆弧边带')
 o['active_field']='way/1100873670';o['display_offset_m']=.008
 o.data.attributes.new('r18_support_tile','INT','FACE').data.foreach_set('value',a['index'][good].astype('i'))
if __name__=='__main__':
 bpy.ops.wm.read_factory_settings(use_empty=True);path=R18LIB/'道路收口.blend'
 coll=bpy.data.collections.new('R18_Road');bpy.context.scene.collection.children.link(coll)
 atlas=linked(path)
 mats=[surf(i,'石料 · '+str(i),k,.77,'stone')for i,k in enumerate(['b7b3a8','aba89f','b1ada3','aba697','96938a','9b978f','a3a197','8e8a81'])]
 mats.extend([surf(8,'细骨料 · 支路','666460',.84,'pavement'),surf(9,'浅灰 · 步道','aea99c',.78,'stone')])
 edges();overlay_paths();rounded();print(len(coll.objects),flush=True);save(path)
