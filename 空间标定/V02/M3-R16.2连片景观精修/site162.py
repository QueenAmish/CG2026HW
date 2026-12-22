"""Site patch only. Keep the earlier approved connected scene byte for byte."""
import sys,bpy,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
from site_support import world_vertices,triangles
CTX="R15/CONTEXT/GROUND"
PATCH=ROOT/"北湖岸坡与两区收边_白模补件.blend"
NS="R162/TRANSITION/"
HEAD="R16.2 · 北湖南端地形母网"
def build():
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    o=next(o for o in scene.objects if key(o)==CTX)
    xyz=world_vertices(o)
    ds=np.load(DATA/"北湖接缘控制.npz")
    table={tuple(v):delta for v,delta in zip(ds["xyz"],ds["dz"])}
    z=np.array([table.get(tuple(p),0.) for p in xyz.astype('f')])
    assert set(map(tuple,xyz[z!=0].astype('f')))==set(table)
    raw=np.empty(3*len(xyz),"f");o.data.vertices.foreach_get("co",raw)
    xyz2=raw.reshape(-1,3)+z[:,None]*np.asarray(o.matrix_world.inverted().to_3x3())[:,2]
    vertices=np.array(xyz2,dtype="f")
    matrix=o.matrix_world.copy()
    groups=[list(p.vertices) for p in o.data.polygons]
    print("patch prep",len(groups),flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    preview=bpy.context.scene;preview.name="R16.2 · 仅岸坡与侧面补件"
    new=bpy.data.meshes.new(HEAD);new.from_pydata(vertices.tolist(),[],groups);new.update()
    white=bpy.data.materials.new("接地核查 · 石灰白");white.diffuse_color=(.53,.54,.51,1)
    new.materials.append(white)
    ob=bpy.data.objects.new(HEAD,new);ob.matrix_world=matrix
    ob["source_record_id"]=CTX;ob["component_id"]=NS+"NORTH";ob["evidence_state"]="inferred"
    c=bpy.data.collections.new("R16.2 · 接地白模");c.objects.link(ob)
    data=np.load(DATA/"南北两段地表收边.npz");quad=data["quad"]
    m=bpy.data.meshes.new("R162 边线")
    m.from_pydata(quad.reshape(-1,3).tolist(),[],np.arange(len(quad)*4).reshape(-1,4).tolist())
    m.materials.append(white);m.update()
    edge=bpy.data.objects.new("两侧已有地面 · 竖向收口",m);c.objects.link(edge)
    edge["source_record_id"]="sealed R16.1 upper triangle pairs";edge["component_id"]=NS+"SIDES"
    edge["geometry_revision"]="R162-SIDE-01";edge["entity_id"]="SYSU-SC-ENV-SURFACE";edge["evidence_state"]="inferred"
    preview.collection.children.link(c)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(PATCH),compress=True,relative_remap=False)
    write(CHECK/"白模补件记录.json",{"base":BASE_HASH,"patch":digest(PATCH),"vertices_changed":int(sum(z!=0)),
              "side_faces":len(quad),"max_xy_local_m":float(abs(xyz2[:,:2]-raw.reshape(-1,3)[:,:2]).max())})
    print("verified ground patch",len(quad),len(ds["dz"]),flush=True)

def open_white():
    assert digest(PATCH)==read(CHECK/"白模补件记录.json")["patch"]
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    with bpy.data.libraries.load(str(PATCH),link=False) as (src,dst):dst.objects=list(src.objects)
    by={key(o):o for o in dst.objects}
    source=by[NS+"NORTH"];edges=by[NS+"SIDES"]
    owner=next(o for o in s.objects if key(o)==CTX)
    prior=world_vertices(owner)
    assert np.max(abs(np.asarray(owner.matrix_world)-np.asarray(source.matrix_world)))<.00001
    assert len(owner.data.vertices)==len(source.data.vertices)
    co=np.empty(len(prior)*3,np.float32);source.data.vertices.foreach_get("co",co)
    owner.data.vertices.foreach_set("co",co);owner.data.update()
    owner["r162_shore_adjustment"]="preserve R15.2 south water edge, keep R16 west street"
    c=bpy.data.collections.new("R16.2 · 地表接边");s.collection.children.link(c);c.objects.link(edges)
    bpy.data.objects.remove(source,do_unlink=True)
    s.view_layers[0].update()
    actual=world_vertices(owner)
    assert abs(prior[:,:2]-actual[:,:2]).max()<1.e-5
    assert int(sum(abs(prior[:,2]-actual[:,2])>1.e-5))==read(CHECK/"白模补件记录.json")["vertices_changed"]
    return s
def adjust_roots(s):
    owner=next(o for o in s.objects if key(o)==CTX)
    xyz=world_vertices(owner);t=triangles(owner)
    tree=BVHTree.FromPolygons(xyz.tolist(),t.tolist(),all_triangles=True)
    def sample(x,y):
        p,n,i,_=tree.ray_cast((float(x),float(y),40.),(0,0,-1),55.)
        if p is None:return None
        return float(p.z),(n if n.z>0 else -n)
    shifts=[];rows={}
    for o in s.objects:
        if o.hide_render:continue
        k=key(o)
        if o.type=="EMPTY" and k.startswith(("R151/LANDSCAPE/TREE/","R151/LANDSCAPE/SHORE-PALM/","R152/SHORE/LOW-PALM/")):
            x,y,h=o.matrix_world.translation
            if 122<x<141 and 485<y<514:
                v=sample(x,y)
                if v and abs(h-v[0])>.0002:
                    assert not o.parent
                    o.location.z=v[0]
                    shifts.append([k,x,y,h,v[0]])
        if o.type=="MESH" and k.startswith(("R151/LANDSCAPE/UNDERSTORY/","R152/SHORE/UNDERSTORY/")):
            xyz=world_vertices(o)
            keep=(xyz[:,0]>122)&(xyz[:,0]<141)&(xyz[:,1]>485)&(xyz[:,1]<514)
            count=0
            for i in np.where(keep)[0]:
                x,y,h=xyz[i];q=sample(x,y)
                if q and abs(q[0]-h)>.009:
                    o.data.vertices[int(i)].co=o.matrix_world.inverted()@Vector((x,y,q[0]-.003))
                    count+=1
            if count:rows[k]=count;o.data.update()
    s.view_layers[0].update()
    return {"shifted_tree_roots":shifts,"understory":rows}
if __name__=="__main__":build()
