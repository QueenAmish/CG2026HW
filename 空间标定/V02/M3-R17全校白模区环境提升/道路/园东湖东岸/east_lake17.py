"""Apply the local East Lake shore contacts without changing public ground, water or R03."""

from hashlib import sha256
from pathlib import Path
import sys

import bpy
import bmesh
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from east_common import CLIP, HERE, PLAN, TARGET_GROUP, WATER_Z, read


FLAG="r17_east_lake_shore_kind"


def identity(obj):
    return obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name


def value(tree,socket,signal):
    if isinstance(signal,bpy.types.NodeSocket):
        tree.links.new(signal,socket)
    else:
        socket.default_value=signal


def vector(tree,operation,a,b):
    node=tree.nodes.new("ShaderNodeVectorMath")
    node.operation=operation
    value(tree,node.inputs[0],a)
    value(tree,node.inputs[1],b)
    return node.outputs["Vector"]


def noise(tree,geo,scale,detail):
    n=tree.nodes.new("ShaderNodeTexNoise")
    value(tree,n.inputs["Vector"],geo)
    n.inputs["Scale"].default_value=scale
    n.inputs["Detail"].default_value=detail
    return n.outputs["Fac"]


def mix(tree,ratio,a,b,label):
    n=tree.nodes.new("ShaderNodeMixRGB")
    n.label=label
    for dest,source in zip(n.inputs,(ratio,a,b),strict=True):
        value(tree,dest,source)
    return n.outputs["Color"]


def scalar(tree,source,ranges,name):
    n=tree.nodes.new("ShaderNodeMapRange")
    n.label=name
    n.clamp=True
    for key,v in zip(("From Min","From Max","To Min","To Max"),ranges,strict=True):
        value(tree,n.inputs[key],v)
    value(tree,n.inputs["Value"],source)
    return n.outputs["Result"]


PALETTES={
    "泥、旧砾与水线":((.056,.052,.034),(.147,.117,.070),(.027,.033,.022),(.82,.49),.010),
    "暗灰湿石":((.082,.079,.066),(.198,.179,.147),(.036,.045,.039),(.76,.50),.007),
    "旧石露面":((.116,.102,.083),(.219,.194,.156),(.052,.063,.047),(.77,.52),.008),
    "苔斑岸石":((.079,.100,.055),(.161,.188,.119),(.029,.047,.031),(.82,.55),.007),
    "自然短叶":((.057,.116,.023),(.139,.183,.047),(.047,.097,.024),(.74,.55),.00025),
    "向阳细叶":((.092,.154,.032),(.190,.233,.064),(.062,.119,.024),(.76,.56),.00022),
    "旧叶基部":((.092,.093,.034),(.168,.147,.063),(.062,.086,.030),(.82,.61),.00019),
}


def material(label,phase):
    name=f"R17 园东湖{('白模 · ' if phase=='white' else ' · ')}{label}"
    if ready:=bpy.data.materials.get(name):
        return ready
    m=bpy.data.materials.new(name)
    light,bright,damp,roughness,depth=PALETTES[label]
    m.diffuse_color=(.59,.57,.53,1.) if phase=="white" else (*light,1.)
    m.roughness=.84
    if phase=="white":
        return m
    m.use_nodes=True
    graph=m.node_tree
    bsdf=next(n for n in graph.nodes if n.type=="BSDF_PRINCIPLED")
    geometry=graph.nodes.new("ShaderNodeNewGeometry")
    world=geometry.outputs["Position"]
    z=graph.nodes.new("ShaderNodeSeparateXYZ")
    graph.links.new(world,z.inputs[0])
    pigment=noise(graph,world,2.7,4.3)
    low=noise(graph,world,.83,3.7)
    fine=noise(graph,world,44.,3.5)
    grain=noise(graph,world,108.,2.7)

    base=mix(graph,pigment,(*light,1.),(*bright,1.),"旧表面低频色差")
    over=mix(graph,fine,base,(*light,1.),"干湿砂粒与边缘留土")
    wet_jitter=scalar(graph,low,(.06,.94,-.027,.029),"毛管潮线有不规则厚薄")
    water_stage=graph.nodes.new("ShaderNodeMath")
    water_stage.operation="ADD"
    graph.links.new(z.outputs["Z"],water_stage.inputs[0]);graph.links.new(wet_jitter,water_stage.inputs[1])
    wet=scalar(graph,water_stage.outputs[0],(WATER_Z-.018,WATER_Z+.217,1.,0.),"16.06047m 接水毛管色带")
    color=mix(graph,wet,over,(*damp,1.),"水边压深，干侧缓退")
    graph.links.new(color,bsdf.inputs["Base Color"])
    radius=scalar(graph,wet,(0.,1.,roughness[0],roughness[1]),"干湿粗糙变化")
    graph.links.new(radius,bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value=.32
    bump=graph.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=.28
    bump.inputs["Distance"].default_value=depth
    graph.links.new(grain,bump.inputs["Height"])
    graph.links.new(bump.outputs["Normal"],bsdf.inputs["Normal"])
    m["evidence"]="photo_estimated wet edge appearance; gravel wear inferred; actual V01 world elevation"
    return m


def palette(kind,phase):
    titles={"bank":("泥、旧砾与水线",)*3,"stone":("暗灰湿石","旧石露面","苔斑岸石"),
            "plant":("自然短叶","向阳细叶","旧叶基部")}[kind]
    return [material(k,phase) for k in titles]


def create(group,definition):
    coords=np.asarray(definition["v"],dtype=float)
    anchor=np.rint(coords.mean(axis=0))
    shape=bpy.data.meshes.new(definition["title"]+" · 实体")
    shape.from_pydata((coords-anchor).tolist(),[],definition["f"])
    shape.update()
    for m in palette(definition["type"],"white"):
        shape.materials.append(m)
    shape.polygons.foreach_set("material_index",np.asarray(definition["m"],dtype="i4"))
    bm=bmesh.new()
    bm.from_mesh(shape)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if definition["type"]=="stone":
        bmesh.ops.bevel(bm,geom=list(bm.edges),offset=.0022,offset_type="OFFSET",segments=2,
                       profile=.5,affect="EDGES",clamp_overlap=True)
    if any(len(edge.link_faces)!=2 for edge in bm.edges):
        raise ValueError(f"园东湖新增岸脚未闭合 {definition['component_id']}")
    bm.to_mesh(shape);bm.free()
    obj=bpy.data.objects.new(definition["title"],shape)
    group.objects.link(obj)
    obj.location=anchor
    obj["component_id"]=definition["component_id"]
    obj["part_id"]="SYSU-SC-ENV-EAST-LAKE"
    obj["entity_id"]="SYSU-SC-ENV-EAST-LAKE-SHORE"
    obj["geometry_revision"]="R17-EAST-LAKE-SHOREFIT-01"
    obj["source_record_id"]="E07 section data; R03 inherited same-site model; 2021/2024 flights and 2026 near-shore photograph"
    obj["evidence_state"]="photo_estimated_profile_inferred_detail"
    obj[FLAG]=definition["type"]
    return obj


def apply_geometry(scene):
    collection=scene.collection.children.get(TARGET_GROUP)
    if collection is not None:
        return {"passed":True,"collection":collection.name,"previously_loaded":True,"count":len(collection.objects)}
    main_water={identity(o) for o in scene.objects if o.type=="MESH" and not o.hide_render}
    if not {"CAMPUS/TERRAIN/1/-1/2","CAMPUS/TERRAIN/2/-1/2"}<=main_water:
        raise ValueError("园东湖接收场景缺少原两块水平水面")
    specs=read(CLIP.with_suffix(".json"))
    for item in specs:
        if item["component_id"] in main_water:
            raise ValueError(f"园东湖已有重复同址构件 {item['component_id']}")
    root=bpy.data.collections.new(TARGET_GROUP)
    scene.collection.children.link(root)
    try:
        for item in specs:
            create(root,item)
    except Exception:
        for obj in list(root.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.collections.remove(root)
        raise
    scene.view_layers[0].update()
    return {"passed":True,"collection":root.name,"count":len(root.objects),"previously_loaded":False}


def apply(scene):
    note=apply_geometry(scene)
    root=scene.collection.children[TARGET_GROUP]
    count=0
    for obj in root.objects:
        for slot,wanted in zip(obj.material_slots,palette(obj[FLAG],"pbr"),strict=True):
            if slot.material!=wanted:
                slot.link="OBJECT"
                slot.material=wanted
                count+=1
    return note|{"local_material_bindings":count,"global_terrain_material_invoked":False}


def world(obj):
    a=np.empty((len(obj.data.vertices),3),"f4")
    obj.data.vertices.foreach_get("co",a.ravel())
    m=np.asarray(obj.matrix_world,dtype=float)
    return a.astype(float)@m[:3,:3].T+m[:3,3]


def stamp(obj):
    m=obj.data
    m.calc_loop_triangles()
    f=np.empty((len(m.loop_triangles),3),"i4")
    m.loop_triangles.foreach_get("vertices",f.ravel())
    return sha256(np.ascontiguousarray(world(obj)).tobytes()+f.tobytes()).hexdigest()


def tree(objects):
    v=[];f=[];offset=0
    for obj in objects:
        p=world(obj);data=obj.data;data.calc_loop_triangles()
        tri=np.empty((len(data.loop_triangles),3),"i4")
        data.loop_triangles.foreach_get("vertices",tri.ravel())
        v.extend(p.tolist());f.extend((tri+offset).tolist());offset+=len(p)
    return BVHTree.FromPolygons(v,f,all_triangles=True)


def review_geometry(scene):
    root=scene.collection.children.get(TARGET_GROUP)
    if root is None:
        return {"passed":False,"reason":"east_lake_shore_contacts_absent"}
    active={identity(o):o for o in root.objects if o.type=="MESH" and not o.hide_render}
    generated=read(CLIP.with_suffix(".json"))
    waters=[o for o in scene.objects if o.type=="MESH" and not o.hide_render and identity(o) in
            {"CAMPUS/TERRAIN/1/-1/2","CAMPUS/TERRAIN/2/-1/2","SYSU-SC/B3A-01/EASTBANK-R02/water","SYSU-SC/B3A-01/EASTBANK-R02/retained-surface-3"}]
    probe=tree(waters)
    checked={}
    for row in generated:
        key=row["component_id"]
        obj=active.get(key)
        if obj is None:
            checked[key]={"passed":False,"reason":"missing"}
            continue
        b=bmesh.new();b.from_mesh(obj.data)
        edges=sum(len(e.link_faces)!=2 for e in b.edges)
        b.free()
        high=tree([obj])
        shoreline=[];dry=[]
        for x,y,z in row["water_anchor"]:
            hit=probe.ray_cast((x,y,18.),(0.,0.,-1.),5.)[0]
            shoreline.append({"xy":[x,y],"water_z_m":float(hit.z) if hit is not None else None})
        for x,y,z in row["dry_anchor"]:
            p=high.ray_cast((x,y,19.5),(0.,0.,-1.),6.)[0]
            dry.append(abs(float(p.z)-z) if p is not None else None)
        measured=[t["water_z_m"] for t in shoreline if t["water_z_m"] is not None]
        got_z=(not measured or max(abs(w-WATER_Z) for w in measured)<.0015)
        got_dry=all(v is not None and v<.007 for v in dry)
        checked[key]={"passed":not edges and got_z and got_dry,"closed_boundary_failures":edges,"dry_contacts":len(dry),"water_contacts":len(measured),
                      "protected_R03_plan_contact_m2":row["inherited_R03_intersection_m2"],"stance_world_sha256":stamp(obj)}
    planted=[r for r in generated if r["type"]=="plant"]
    anchors=[]
    for item in planted:
        location=item["component_id"].rsplit("/",1)[0]
        base=active.get(location+"/BANK")
        if base is None:
            continue
        soil=tree([base])
        for foot in item["old"]:
            world_xy=foot["xy"]
            at=soil.ray_cast((*world_xy,18.),(0.,0.,-1.),6.)[0]
            anchors.append(None if at is None else float(at.z)-foot["root_z_m"])
    valid_roots=[gap for gap in anchors if gap is not None]
    expected_root_count=sum(len(row["old"]) for row in planted)
    shoots_passed=len(valid_roots)==expected_root_count and all(.001<gap<.014 for gap in valid_roots)
    return {"passed":len(active)==len(generated) and len(waters)==4 and shoots_passed and all(x["passed"] for x in checked.values()),"pieces":checked,
            "old_level_m":WATER_Z,"unchanged_water_objects_count":len(waters),"water_geometry_stamp":{identity(o):stamp(o) for o in waters},
            "actual_nearest_tree_root":read(PLAN)["actual_tree_root_readback"]["nearest_saved_tree_to_water_m"],
            "low_verge_footing":{"passed":shoots_passed,"root_count":expected_root_count,"ray_contacts":len(valid_roots),
                                  "minimum_embed_m":min(valid_roots,default=None),"maximum_embed_m":max(valid_roots,default=None)}}


def review(scene):
    info=review_geometry(scene)
    root=scene.collection.children.get(TARGET_GROUP)
    applied=bool(root) and all(slot.material and slot.material.use_nodes for obj in root.objects for slot in obj.material_slots)
    return info|{"passed":info["passed"] and info.get("low_verge_footing",{}).get("passed",False) and applied,"local_pbr":applied}
