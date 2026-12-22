"""Assemble the bounded detail asset and independently verify it with the signed local R17 receivers."""

from hashlib import sha256
from pathlib import Path
import sys

import bpy
import bmesh
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture_song import BASE_NOTE, DONOR_NOTE, RAW_DONOR, scene_input, save
from song_common import COLLECTION, HERE, PBR_LIB, R162, R3_BASE, WHITE_BASE, WHITE_LIB, WORK, read, sha, write
from songyuan17 import CLIP, DETAIL, LANDING, PLAN, TREAD, bind_surfaces, cid, loops, review, visible_assets, world


GROUPS={"lake":"岸线与湖床","pavilion":"湖亭、实体瓦与亲水阶台","shansi":"善思堂临水柱脚与看台","walk":"湖东园路、同舟轩西入口",
        "plaza":"松涛园至体育馆实体石铺与雨箅"}


def group_for(oid):
    if "pavilion" in oid:
        return "pavilion"
    if oid.startswith("R12.386."):
        return "shansi"
    if oid.startswith(("R12/ROAD/","R10.GARDEN.songtao.")):
        return "plaza"
    if oid.startswith(("R11/PAVING/P","R10.GARDEN.alumni.","R10.GARDEN.road.")):
        return "walk"
    return "lake"


def attach(objects,collection):
    for obj in objects:
        if obj.name not in collection.objects:
            collection.objects.link(obj)
        for parent in list(obj.users_collection):
            if parent!=collection:
                parent.objects.unlink(obj)


def restore_northern_landing(scene,shore):
    sys.path[:0]=[str(R162),str(R162/"随包工具")]
    import landing162

    with np.load(R162/"工作"/"场地.npz") as data:
        pts=data["m000"]
    choose=(pts[:,:,0].max(axis=1)>295.)&(pts[:,:,0].min(axis=1)<300.)&(pts[:,:,1].max(axis=1)>367.)&(pts[:,:,1].min(axis=1)<373.)
    xyz=pts[choose].reshape(-1,3)
    patch=bpy.data.meshes.new("松湖北踏步用原验收垫层三角")
    patch.from_pydata(xyz.tolist(),[],np.arange(len(xyz)).reshape(-1,3).tolist())
    patch.update()
    ref=bpy.data.objects.new(patch.name,patch)
    ref["component_id"]=landing162.PAD
    scene.collection.objects.link(ref)
    scene.view_layers[0].update()
    check=landing162.apply(scene)
    landed=next(obj for obj in scene.objects if cid(obj)==LANDING)
    landed[DETAIL]="R16.2 landing162 exact replay from R11 local stored ground"
    attach([landed],shore)
    bpy.data.objects.remove(ref,do_unlink=True)
    return check


def static_details(scene,phase):
    root=bpy.data.collections.new(COLLECTION)
    scene.collection.children.link(root)
    sub={role:bpy.data.collections.new("R17 松园湖 · "+label) for role,label in GROUPS.items()}
    for collection in sub.values():
        root.children.link(collection)
    source=read(DONOR_NOTE)
    by={cid(obj):obj for obj in scene.objects if obj.type=="MESH" and obj.get(DETAIL)}
    carry=set()
    with np.load(CLIP) as data:
        for row in source:
            key=row["id"]
            live=by[key]
            if key=="R11.SHORE.north.regraded-legacy-earth":
                continue
            token=row["token"]+"_xyz_fit"
            if token in data.files:
                coords=data[token]
                tr=np.asarray(live.matrix_world,dtype=float)
                local=(coords-tr[:3,3])@np.linalg.inv(tr[:3,:3]).T
                live.data.vertices.foreach_set("co",np.ascontiguousarray(local,dtype="f4").ravel())
                live.data.update()
                live["r17_refit_state"]="per-vertex vertical shift from signed R17 native support, original XY and faces"
            cleared=row["token"]+"_excluded_vertices"
            if cleared in data.files and len(data[cleared]):
                sculpt=bmesh.new()
                sculpt.from_mesh(live.data)
                sculpt.verts.ensure_lookup_table()
                bmesh.ops.delete(sculpt,geom=[sculpt.verts[int(i)] for i in data[cleared]],context="VERTS")
                sculpt.to_mesh(live.data)
                sculpt.free()
                live.data.update()
                live["r17_omitted_motor_overlap_vertices"]=len(data[cleared])
            parent=live.parent
            if parent is not None:
                cache=live.matrix_world.copy()
                live.parent=None
                live.matrix_world=cache
            attach([live],sub[group_for(key)])
            live.hide_render=False
            live.hide_viewport=False
            carry.add(live.name)
    for obj in list(scene.objects):
        if obj.name not in carry:
            bpy.data.objects.remove(obj,do_unlink=True)
    for c in list(scene.collection.children):
        if c!=root:
            bpy.data.collections.remove(c)
    scene.view_layers[0].update()
    landing=restore_northern_landing(scene,sub["lake"])
    if phase=="white":
        mat=bpy.data.materials.new("R17 松园湖白模 · 中性表面")
        mat.diffuse_color=(.64,.63,.60,1.)
        mat.roughness=.81
        for obj in root.all_objects:
            for slot in obj.material_slots:
                slot.link="OBJECT"
                slot.material=mat
    root["r17_song_stage"]=phase
    root["r17_source_basis"]="R11 R12 selected editables, R16.2 half-step scripted construction"
    root["r17_bounded_extent_xy_m"]=read(PLAN)["work_bounds_xy_m"]
    root["r17_protected_water_level_m"]=8.63832
    return root,landing


def mesh_stamp(item):
    h=sha256()
    h.update(np.ascontiguousarray(world(item)).tobytes())
    h.update(np.ascontiguousarray(loops(item.data)).tobytes())
    return h.hexdigest()


def dock(scene,phase):
    refs=read(BASE_NOTE)
    chosen=next(row for row in refs if row["stage"]==("white" if phase=="white" else "r2"))
    source=WHITE_BASE if phase=="white" else R3_BASE
    objs=[row["name"] for row in chosen["records"]]
    _,_,absent=scene_input(scene,source,objs,token="R17 原现场地表，预览用")
    if absent:
        raise ValueError(f"本地接合预览缺原瓦片 {absent}")
    return bind_surfaces(scene,phase)


def build(scene,phase):
    if phase=="pbr" and not read(HERE/"白模独立重开复核.json")["passed"]:
        raise ValueError("接合必须先通过白模独立重开")
    if sha(CLIP)!=read(PLAN)["library_geometry_sha256"]:
        raise ValueError("松园湖就地裁接缓存的指纹变化")
    root,landing=static_details(scene,phase)
    data=dock(scene,phase)
    if phase=="pbr":
        bpy.ops.file.pack_all()
    bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
    output=WHITE_LIB if phase=="white" else PBR_LIB
    save(output)
    write(WORK/(phase+"装配记录.json"),{"saved_bytes":output.stat().st_size,"sha256":sha(output),
          "original_R16.2_step_receipt":landing,"terrain_binding":data,"donors":len(root.all_objects)})
    print("Songyuan reassembly",phase,output.stat().st_size,sha(output),len(root.all_objects),flush=True)


def verify_saved(scene,phase):
    expected=WHITE_LIB if phase=="white" else PBR_LIB
    result=review(scene)
    result["sha256"]=sha(expected)
    result["size_bytes"]=expected.stat().st_size
    result["external_bpy_libraries"]=len(bpy.data.libraries)
    result["scene_count"]=len(bpy.data.scenes)
    result["world_mesh_stamps"]={identifier:mesh_stamp(obj) for identifier,obj in visible_assets(scene).items()}
    result["passed"]=result["passed"] and not bpy.data.libraries and len(bpy.data.scenes)==1
    if phase=="pbr":
        earlier=read(HERE/"白模独立重开复核.json")["world_mesh_stamps"]
        result["white_geometry_preserved"]=earlier==result["world_mesh_stamps"]
        result["packed_image_completeness"]=[im.name for im in bpy.data.images if im.source=="FILE" and not im.packed_file]
        result["passed"]=result["passed"] and result["white_geometry_preserved"] and not result["packed_image_completeness"]
    write(HERE/("白模独立重开复核.json" if phase=="white" else "材质独立重开复核.json"),result)
    print({k:v for k,v in result.items() if k!="world_mesh_stamps"},flush=True)
    if not result["passed"]:
        raise ValueError(f"松园湖 {phase} 独立复验失败")


if __name__=="__main__":
    action,phase=sys.argv[sys.argv.index("--")+1].split("-",1)
    {"build":build,"verify":verify_saved}[action](bpy.context.scene,phase)
