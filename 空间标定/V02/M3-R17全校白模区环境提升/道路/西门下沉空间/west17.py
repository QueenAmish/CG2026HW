"""Apply or inspect the bounded West Gate display correction on the original public object."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from west_common import CLIPS, HERE, PLAN, TARGET, WHITE, read, sha, write


GROUP="R17 · 西门原入户与地表局部接合"
FLAG="r17_west_public_gateway_contact"
ARCHIVE="r17_west_pre_patch_receiver"
REGION_LAYER="r17_west_gateway_face_role"
STAIR="L1-metro-independent-down-flight"
ENTRANCE="site-east-entry-steps-and-landing"
SLAB="L1-continuous-concrete-slab"
GARAGE="SITE-INFERRED-GARAGE-RAMPS"


def identifier(obj):
    return obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name


def find(scene,wanted):
    return next((o for o in scene.objects if o.type=="MESH" and identifier(o)==wanted and not o.hide_render),None)


def array(seq,key,shape,dtype):
    result=np.empty(shape,dtype)
    seq.foreach_get(key,result.ravel())
    return result


def world(obj):
    local=array(obj.data.vertices,"co",(len(obj.data.vertices),3),"f4").astype(float)
    transform=np.asarray(obj.matrix_world,dtype=float)
    return local@transform[:3,:3].T+transform[:3,3]


def faces(mesh):
    mesh.calc_loop_triangles()
    return array(mesh.loop_triangles,"vertices",(len(mesh.loop_triangles),3),"i4")


def canonical(triangles):
    q=np.rint(triangles*1.e5).astype("i8")
    return np.take_along_axis(q,np.lexsort((q[:,:,2],q[:,:,1],q[:,:,0]),axis=1)[:,:,None],axis=1)


def matrix_of(plan):
    return np.asarray(plan["local_origin"],dtype=float),np.asarray(plan["local_axes"],dtype=float)


def location(uv,setup):
    origin,axis=setup
    return np.asarray(uv)@axis+origin


def copy_face_data(old,new,order,keep,original_fragment,bary,role):
    data_types={"INT":"i4","FLOAT":"f4","BOOLEAN":"?"}
    for incoming in old.attributes:
        if incoming.domain!="FACE" or incoming.data_type not in data_types or incoming.name.startswith(".") or incoming.name in {"material_index","sharp_face"}:
            continue
        cast=data_types[incoming.data_type]
        source=array(incoming.data,"value",len(incoming.data),cast)
        retained=new.attributes.new(incoming.name,incoming.data_type,"FACE")
        retained.data.foreach_set("value",source[order])
    smooth=array(old.polygons,"use_smooth",len(old.polygons),"?")
    new.polygons.foreach_set("use_smooth",smooth[order])
    for source in old.uv_layers:
        coordinates=array(source.uv,"vector",(len(old.polygons),3,2),"f4")
        edited=np.concatenate((coordinates[keep],bary@coordinates[original_fragment]),axis=0)
        preserve=new.uv_layers.new(name=source.name,do_init=False)
        preserve.uv.foreach_set("vector",np.ascontiguousarray(edited,dtype="f4").ravel())
    if old.has_custom_normals:
        prior=array(old.corner_normals,"vector",(len(old.polygons),3,3),"f4")
        blended=bary@prior[original_fragment]
        fresh=array(new.polygons,"normal",(len(new.polygons),3),"f4")[-len(role):]
        blended[role==1]=np.repeat(fresh[role==1,None,:],3,axis=1)
        normals=np.concatenate((prior[keep],blended),axis=0)
        new.normals_split_custom_set(normals.reshape(-1,3).tolist())
    flags=new.attributes.new(REGION_LAYER,"INT","FACE")
    flags.data.foreach_set("value",np.r_[np.zeros(int(keep.sum()),dtype="i4"),role])


def make_tile(obj,patch):
    old=obj.data
    tri=faces(old)
    if len(tri)!=len(old.polygons):
        raise ValueError("西门原瓦片不是当前已验三角网规格")
    original=canonical(world(obj)[tri])
    lookup={key.tobytes():i for i,key in enumerate(original)}
    matching=np.asarray([lookup.get(k.tobytes(),-1) for k in patch["keys"]],dtype="i4")
    if (matching<0).any() or len(set(matching))!=len(matching):
        raise ValueError(f"西门局部有 {int((matching<0).sum())} 个原三角偏离签名底面")
    face_input=matching[patch["fragment_source"]]
    source_materials=[s.material for s in obj.material_slots]
    if any(m is None for m in source_materials):
        raise ValueError("西门原地表含空材质槽，需先核实当前接收版")
    uv=patch["fragment_xyz"].reshape(-1,3)
    transform=np.asarray(obj.matrix_world,dtype=float)
    spare=(uv-transform[:3,3])@np.linalg.inv(transform[:3,:3]).T
    added,remap=np.unique(np.round(spare,6),axis=0,return_inverse=True)
    old_coords=array(old.vertices,"co",(len(old.vertices),3),"f4")
    seen={tuple(vector):i for i,vector in enumerate(np.round(old_coords.astype(float),6))}
    verts=[]; allocation=[]
    for row in added:
        match=seen.get(tuple(row))
        if match is None:
            match=len(old_coords)+len(verts)
            verts.append(row)
        allocation.append(match)
    output=np.asarray(allocation,dtype="i4")[remap].reshape(-1,3)
    keep=np.ones(len(tri),dtype=bool)
    keep[matching]=False
    source=np.concatenate([np.flatnonzero(keep),face_input])
    target=bpy.data.meshes.new("R17 西门 · 原土保留及孔口裁接")
    target.from_pydata(np.vstack([old_coords,verts]).tolist() if verts else old_coords.tolist(),[],np.vstack([tri[keep],output]).tolist())
    target.update()
    for m in source_materials:
        target.materials.append(m)
    slots=array(old.polygons,"material_index",len(tri),"i4")
    target.polygons.foreach_set("material_index",slots[source])
    copy_face_data(old,target,source,keep,face_input,patch["fragment_barycentric"],patch["fragment_role"])
    return target,int(keep.sum())


def ground_stamp(obj,plan):
    if obj is None:
        return None
    pts=world(obj)[faces(obj.data)]
    src,axis=matrix_of(plan)
    uv=(pts[:,:,:2]-src)@axis.T
    ka=plan["portal_local_uv"];kb=plan["east_feather_local_uv"]
    ok=np.ones(len(uv),dtype=bool)
    for x,y,u,v in (ka,kb):
        ok&=(uv[:,:,0].min(axis=1)>u)|(uv[:,:,0].max(axis=1)<x)|(uv[:,:,1].min(axis=1)>v)|(uv[:,:,1].max(axis=1)<y)
    return sha256(np.ascontiguousarray(pts[ok]).tobytes()).hexdigest()


def side_liners(scene,collection,plan):
    data=read(HERE/"南部门洞原侧壁实测.json")["rows"]
    transform=matrix_of(plan)
    records=[]
    for side,steps in plan["support_side_liners"].items():
        key="west" if side=="1" else "east"
        samples=[r for r in data if r["side"]==key and r["relative_to_tread"]==.39]
        positions=[];polys=[]
        for before,after in zip(steps["samples_local"],steps["samples_local"][1:]):
            midpoint=(before[2]+after[2])/2.
            closest=min(samples,key=lambda row:abs(row["station"]-midpoint))
            if closest["distance_m"] is not None and closest["distance_m"]<.40 and closest["hit_id"]!="L1-metro-rails-and-cheek-walls":
                continue
            start=len(positions)
            for row in (before,after):
                u,k,v,z,hi=row
                points=location(((u,v),(k,v)),transform)
                for levels in (z,hi):
                    positions.extend([(*pt,levels) for pt in points])
            polys.extend(tuple(start+k for k in f) for f in ((1,0,4,5),(2,3,7,6),(0,2,6,4),(1,5,7,3),(0,1,3,2),(4,6,7,5)))
        if not polys:
            records.append({"side":steps["side"],"retained_original_wall":True,"span_panels":0})
            continue
        mesh=bpy.data.meshes.new("西门原洞口的显示边壁")
        mesh.from_pydata(positions,[],polys)
        mesh.update()
        solid=bmesh.new()
        solid.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(solid,faces=list(solid.faces))
        solid.to_mesh(mesh)
        solid.free()
        material=bpy.data.materials.get("R17 · 门洞暖灰混凝土显示边壁")
        if material is None:
            material=bpy.data.materials.new("R17 · 门洞暖灰混凝土显示边壁")
            material.diffuse_color=(.39,.37,.34,1.)
            material.roughness=.83
        mesh.materials.append(material)
        liner=bpy.data.objects.new("628 南侧外口 · "+steps["side"]+"边显示收口",mesh)
        collection.objects.link(liner)
        liner["component_id"]=steps["id"]
        liner["source_record_id"]="L1-metro-rails-and-cheek-walls + actual V01 public terrain boundary"
        liner["evidence_state"]="inferred display at unclosed original edge"
        liner["geometry_revision"]="R17-WEST-1"
        records.append({"side":steps["side"],"retained_original_wall":False,"span_panels":len(polys)//6})
    return records


def encoded_slots(obj):
    return [(s.link,s.material.name if s.material else None) for s in obj.material_slots]


def assign_slots(obj,rows):
    for i,(mode,key) in enumerate(rows):
        slot=obj.material_slots[i]
        slot.link=mode
        if key:
            slot.material=bpy.data.materials[key]


def apply(scene):
    plan=read(PLAN)
    obj=find(scene,TARGET)
    if obj is None:
        raise ValueError(f"当前场景缺少西门原公共瓦片 {TARGET}")
    existing=scene.collection.children.get(GROUP)
    if existing is not None:
        state=json.loads(existing[ARCHIVE])
        if not obj.get(FLAG) or state["new_mesh"]!=obj.data.name:
            raise ValueError("西门当前显示瓦片不对应已安装的接合")
        return state|{"previously_loaded":True}
    if sha(CLIPS)!=plan["archive_patch_sha256"]:
        raise ValueError("西门范围已验裁接指纹发生变化")
    with np.load(CLIPS) as patch:
        new,kept=make_tile(obj,patch)
    before={"old_mesh":obj.data.name,"new_mesh":new.name,"original_slot_links":encoded_slots(obj),"source_id":TARGET,
            "new_faces":len(new.polygons),"retained_original_faces":kept,"signed_public_input_sha256":plan["signed_public_input_sha256"]}
    previous=obj.data
    previous.use_fake_user=True
    detail=bpy.data.collections.new(GROUP)
    scene.collection.children.link(detail)
    try:
        before["side_seats"]=side_liners(scene,detail,plan)
        obj.data=new
        assign_slots(obj,before["original_slot_links"])
    except Exception:
        obj.data=previous
        assign_slots(obj,before["original_slot_links"])
        for item in list(detail.objects):
            bpy.data.objects.remove(item,do_unlink=True)
        bpy.data.collections.remove(detail)
        raise
    obj[FLAG]=True
    detail[ARCHIVE]=json.dumps(before,ensure_ascii=False)
    scene.view_layers[0].update()
    return before|{"previously_loaded":False}


def detach(scene):
    layer=scene.collection.children.get(GROUP)
    if layer is None:
        return False
    state=json.loads(layer[ARCHIVE])
    obj=find(scene,TARGET)
    if obj is None or obj.data.name!=state["new_mesh"]:
        raise ValueError("瓦片随后已被修改，需使用原交接存盘撤回西门范围")
    obj.data=bpy.data.meshes[state["old_mesh"]]
    assign_slots(obj,state["original_slot_links"])
    del obj[FLAG]
    for item in list(layer.objects):
        bpy.data.objects.remove(item,do_unlink=True)
    bpy.data.collections.remove(layer)
    scene.view_layers[0].update()
    return True


def tree(items):
    vertices=[];polys=[];start=0
    for obj in items:
        v=world(obj);f=faces(obj.data)
        vertices.extend(v.tolist())
        polys.extend((f+start).tolist())
        start+=len(v)
    return BVHTree.FromPolygons(vertices,polys,all_triangles=True)


def z_at(index,person,z=20.):
    point=index.ray_cast((*person,z),(0.,0.,-1.),30.)[0]
    return float(point.z) if point is not None else None


def review(scene):
    plan=read(PLAN)
    t=find(scene,TARGET)
    layer=scene.collection.children.get(GROUP)
    if t is None or not t.get(FLAG) or layer is None:
        return {"passed":False,"input_id":TARGET,"status":"west_gate_display_layer_absent"}
    field=tree([t]);basis=matrix_of(plan)
    portal=[location((u,v),basis) for u in (11.12,12.55,13.84,15.09,16.49) for v in np.linspace(-1.16,4.42,29)]
    terrain_probes=[z_at(field,xy) for xy in portal]
    east_report=[]
    original=read(HERE/"西门入口实网格三向剖核.json")["east_threshold_profile"]["samples"]
    for row in original:
        u,v=row["uv"]
        if row["floor_z_m"] is None or not (67.32<=u<=68.50 and 10.7<=v<=15.4):
            continue
        h=z_at(field,location((u,v),basis))
        delta=None if h is None else row["floor_z_m"]-h
        east_report.append({"uv":[u,v],"support_z_m":h,"original_tread_z_m":row["floor_z_m"],"surface_clearance_m":delta})
    ground_coverage=sum(h is not None for h in terrain_probes)
    controls=[row["surface_clearance_m"] for row in east_report if row["surface_clearance_m"] is not None]
    quick=(ground_coverage==0 and len(controls)==len(east_report) and len(controls)>=25 and min(controls)>.00025 and max(controls)<.19)
    counts=Counter()
    for mat in t.material_slots:
        counts[mat.material.name if mat.material else "empty"]+=1
    return {"passed":quick,"input_id":identifier(t),"portal_aperture_probes":len(portal),"public_faces_covering_model_entrance":ground_coverage,
            "east_lower_step_probes":len(east_report),"east_net_reveal_range_m":[min(controls),max(controls)] if controls else None,
            "east_step_samples":east_report,"solid_original_113_untouched":find(scene,GARAGE) is not None,
            "added_side_liners":[identifier(obj) for obj in layer.objects],"material_bindings":dict(counts)}
