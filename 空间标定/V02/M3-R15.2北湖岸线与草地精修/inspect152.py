"""Read source meshes, botanical instances and the actual light/camera configuration."""
from collections import Counter
from pathlib import Path
import sys
import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from site152 import BASE,BASE_SHA,CTX,ROAD,LAKE,HALL,CHECK,WORK,OLD_GRASS,R151,read,write,digest


def mesh_arrays(o):
    mesh=o.data
    mat=np.array(o.matrix_world)
    v=np.empty(len(mesh.vertices)*3,np.float32)
    mesh.vertices.foreach_get("co",v)
    v=v.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
    mesh.calc_loop_triangles()
    tri=np.empty(3*len(mesh.loop_triangles),np.int32)
    mesh.loop_triangles.foreach_get("vertices",tri)
    a=np.empty(len(mesh.loop_triangles),np.int32)
    mesh.loop_triangles.foreach_get("polygon_index",a)
    return v,tri.reshape(-1,3),a


def main():
    assert digest(BASE)==BASE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    by={o.get("component_id",o.name):o for o in scene.objects if not o.hide_render}
    geom={}
    data={}
    for token,name in (("context",CTX),("road",ROAD),("water",LAKE),("hall",HALL)):
        o=by[name]
        v,f,owners=mesh_arrays(o)
        data[token+"_v"]=v
        data[token+"_f"]=f
        data[token+"_parents"]=owners
        slots=np.asarray([p.material_index for p in o.data.polygons],dtype=np.int32)
        data[token+"_mat"]=slots[owners]
        attrs={}
        for a in o.data.attributes:
            if a.domain=="FACE" and a.data_type in ("INT","FLOAT","BOOLEAN"):
                raw=np.array([q.value for q in a.data])
                data[token+"_"+a.name]=raw[owners]
                attrs[a.name]=[a.data_type,int(np.unique(raw).size)]
        geom[token]={"name":o.name,"m":np.array(o.matrix_world).tolist(),"attrs":attrs,
                     "poly_len":dict(Counter(len(q.vertices) for q in o.data.polygons)),
                     "slots":[q.material.name if q.material else None for q in o.material_slots]}
    np.savez_compressed(WORK/"基线湖区三角及源属性.npz",**data)
    lawn={}
    for cid in OLD_GRASS:
        o=by[cid]
        gn=o.modifiers[0].node_group
        coll=next(n for n in gn.nodes if n.type=="COLLECTION_INFO").inputs["Collection"].default_value
        prim=sorted(coll.objects,key=lambda t:t.name)
        pos=np.array([list(o.matrix_world@q.co) for q in o.data.vertices])
        idx=np.array([q.value for q in o.data.attributes["patch_index"].data])
        sc=np.array([list(q.vector) for q in o.data.attributes["patch_scale"].data])
        rot=np.array([list(q.vector) for q in o.data.attributes["patch_rpy"].data])
        token="contact" if cid==OLD_GRASS[0] else "beds"
        np.savez_compressed(WORK/(token+"_旧草.npz"),xy_z=pos,index=idx,scale=sc,rot=rot)
        lawn[cid]={"name":o.name,"count":len(pos),"bbox":[pos.min(0).tolist(),pos.max(0).tolist()],
                    "variants":[[t.name,t.get("variant_number"),t.data.get("support_m"),t.data.get("blades")] for t in prim],
                    "indices":dict(Counter(int(i) for i in idx))}
    suns=[{"name":o.name,"type":o.data.type,"energy":o.data.energy,"direction":list(o.matrix_world.to_3x3().col[2])}
          for o in scene.objects if o.type=="LIGHT" and o.data.type=="SUN" and not o.hide_render]
    world=[(n.name,n.type) for n in scene.world.node_tree.nodes]
    cameras={o.name:{"matrix":np.asarray(o.matrix_world).tolist(),"lens":o.data.lens} for o in scene.objects if o.type=="CAMERA" and o.name.startswith("N")}
    doc={"sha256":BASE_SHA,"geometry":geom,"grass":lawn,"suns":suns,"world":world,
         "world_name":scene.world.name,"cameras":cameras,"origin":list(scene.cursor.location)}
    write(CHECK/"基线场景审读.json",doc)
    print(geom,suns,world,{k:r["count"] for k,r in lawn.items()},flush=True)

if __name__=="__main__":
    main()
