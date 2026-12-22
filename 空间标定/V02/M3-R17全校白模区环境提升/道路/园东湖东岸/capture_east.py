"""Selectively load real active east-shore objects and resolve the problematic E07 pixels."""

from collections import Counter
from pathlib import Path
import sys

import bpy
from mathutils import Matrix,Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from east_common import DATA, DIAGNOSE, E07, INDEX, LAND, R17, REGION, SIGNED, SOURCE, WORK, covers, read, sha, view, write


def cid(obj):
    return obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name


def field(seq,key,shape,dtype):
    data=np.empty(shape,dtype)
    seq.foreach_get(key,data.ravel())
    return data


def world(obj):
    raw=field(obj.data.vertices,"co",(len(obj.data.vertices),3),"f4").astype(float)
    matrix=np.asarray(obj.matrix_world,dtype=float)
    return raw@matrix[:3,:3].T+matrix[:3,3]


def select(scene,path,names,label):
    with bpy.data.libraries.load(str(path),link=False) as (source,chosen):
        matches=set(names)&set(source.objects)
        missing=sorted(set(names)-matches)
        chosen.objects=sorted(matches)
    group=bpy.data.collections.new(label)
    scene.collection.children.link(group)
    for obj in chosen.objects:
        chain=[obj]
        while chain[-1].parent is not None:
            chain.append(chain[-1].parent)
        for item in reversed(chain):
            if item.name not in group.objects:
                group.objects.link(item)
    scene.view_layers[0].update()
    if len(bpy.data.scenes)!=1:
        raise ValueError(f"选择追加产生额外场景依赖 {path.name}")
    return [o for o in chosen.objects if o and o.type=="MESH"],missing


def planned_names():
    index=read(R17/"工作"/"环境构件索引.json.gz")
    prefix=("CAMPUS/TERRAIN/","SYSU-SC/B3A-01/","R03-CAMPUS/","CAMPUS/R17/EXTRA/E0","CAMPUS/OPEN/")
    names={r["name"] for r in index if r["kind"]=="MESH" and r["visible"] and r["id"].startswith(prefix) and covers(*r["bounds"])}
    with bpy.data.libraries.load(str(LAND),link=False) as (archive,_):
        # New source revisions not present in the R09 object index use their explicit site title.
        names.update(name for name in archive.objects if any(key in name for key in ("园东湖","R17 · 东湖","R17 E03","R17 E04")) and "林荫" not in name)
    return sorted(names)


def actual_shape(obj):
    m=obj.data
    loc=world(obj)
    if not len(m.vertices):
        return None
    m.calc_loop_triangles()
    vertices=field(m.loop_triangles,"vertices",(len(m.loop_triangles),3),"i4")
    parents=field(m.loop_triangles,"polygon_index",len(vertices),"i4")
    data=loc[vertices]
    low=data[:,:,:2].min(axis=1);high=data[:,:,:2].max(axis=1)
    a,b,x,y=REGION
    use=(low[:,0]<x)&(high[:,0]>a)&(low[:,1]<y)&(high[:,1]>b)
    if not use.any():
        return None
    slot=field(m.polygons,"material_index",len(m.polygons),"i4")
    attribute=m.attributes.get("source_surface_code")
    code=field(attribute.data,"value",len(m.polygons),"i4") if attribute and attribute.domain=="FACE" and attribute.data_type=="INT" else np.full(len(m.polygons),-1,"i4")
    return loc,data[use],parents[use],slot[parents[use]],code[parents[use]]


def material_identity(material):
    if not material:
        return {"name":"<空>"}
    out={"name":material.name,"color":list(material.diffuse_color),"node_count":len(material.node_tree.nodes) if material.node_tree else 0,
         "source":str(material.get("source_material_name") or material.get("r17_source_material") or material.get("source_material") or "")}
    if material.node_tree:
        shaders=[node for node in material.node_tree.nodes if node.type=="BSDF_PRINCIPLED"]
        out["base_colors"]=[{"linear":list(n.inputs["Base Color"].default_value),"from_node":n.inputs["Base Color"].is_linked} for n in shaders]
    return out


def ray_map(scene):
    q=view();submitted=read(E07)
    rotation=Matrix(q["matrix"]).to_quaternion()
    point=Vector(q["eye"])
    width=submitted["width"];height=round(width*.625)
    keys={"near_white":[(x,y) for x in range(15,715,13) for y in range(335,436,10)],
          "water_face":[(x,y) for x in range(25,700,20) for y in range(240,303,9)],
          "distance_shore":[(x,y) for x in range(12,704,10) for y in range(181,229,5)],
          "shore_toe":[(x,y) for x in range(6,714,9) for y in range(295,344,3)]}
    deps=bpy.context.evaluated_depsgraph_get()
    tracked={};slots={};cache={}
    for label,samples in keys.items():
        controls=[]
        for x,y in samples:
            if (x,y) not in cache:
                p=((x/width-.5)*36./q["lens"],(.5-y/height)*36./q["lens"]*(height/width),-1.)
                hit=scene.ray_cast(deps,point,(rotation@Vector(p)).normalized(),distance=530.)
                if hit[0]:
                    ob=hit[4];owner=ob.evaluated_get(deps)
                    polygon=owner.data.polygons[hit[3]]
                    material=owner.material_slots[polygon.material_index].material if len(owner.material_slots)>polygon.material_index else None
                    name=material.name if material else "<空>"
                    if name not in slots:
                        slots[name]=material_identity(material)
                    cache[x,y]={"pixel":[x,y],"id":cid(ob),"name":ob.name,"slot":name,"polygon":int(hit[3]),
                                "xyz":list(hit[1]),"normal":list(hit[2])}
                else:
                    cache[x,y]={"pixel":[x,y],"id":"sky"}
            controls.append(cache[x,y])
        tracked[label]={"summary":dict(Counter(f"{c['id']} / {c.get('slot','')}" for c in controls)),"controls":controls}
    return {"same_E07_pose":q,"resolution":[width,height],"zones":tracked,"inspected_shaders":slots}


def main(scene):
    WORK.mkdir(exist_ok=True)
    actual=sha(LAND)
    if actual!=read(SIGNED)["sha256"] or actual!=read(E07)["source"]:
        raise ValueError("接收连续地表没有命中 E07 签名来源")
    env,missing=select(scene,LAND,planned_names(),"E07 · 签名公共地表选读")
    data={};records=[]
    for obj in env:
        if obj.hide_render:
            continue
        geometry=actual_shape(obj)
        if geometry is None:
            continue
        xyz,t,parent,mi,codes=geometry
        tag=f"m{len(records):03d}"
        records.append({"token":tag,"id":cid(obj),"name":obj.name,"face_total":len(obj.data.polygons),"sample_count":len(t),
                        "min":xyz.min(axis=0).tolist(),"max":xyz.max(axis=0).tolist(),"matrix":[list(r) for r in obj.matrix_world],
                        "slots":[material_identity(s.material) for s in obj.material_slots],
                        "custom_normals":obj.data.has_custom_normals,"uv":[u.name for u in obj.data.uv_layers]})
        data[tag]=t;data[tag+"_parent"]=parent;data[tag+"_slot"]=mi;data[tag+"_code"]=codes
    building=R17/"装配"/"实网格"/"000295.blend"
    with bpy.data.libraries.load(str(building),link=False) as (archive,target):
        target.collections=["R17_Out_000295"] if "R17_Out_000295" in archive.collections else []
    for col in target.collections:
        scene.collection.children.link(col)
    scene.view_layers[0].update()
    np.savez_compressed(DATA,**data)
    write(INDEX,{"source_sha256":actual,"scope":REGION,"records":records,"not_available":missing})
    findings=ray_map(scene)
    write(DIAGNOSE,findings)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE),compress=True)
    print("E07 captures",len(records),SOURCE.stat().st_size,"missing",len(missing),flush=True)
    for key,z in findings["zones"].items():
        print(key,Counter(z["summary"]).most_common(12),flush=True)


if __name__=="__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    main(bpy.context.scene)
