"""Build or independently reopen the small North Gate libraries. Run with Blender and -- <stage>."""

from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from north_common import (CITY, CLIPPED, CLIP_NOTE, RAW, RAW_NOTE, R15, ROOT_COLLECTION, TAG, WHITE_LIB, PBR_LIB,
                          WHITE_REVIEW, PBR_REVIEW, fingerprint, put, read)
from north_gate17 import SUBGROUPS, collect, review, stable, triangles, world_vertices


def digest(*arrays):
    h=sha256()
    for array in arrays:
        h.update(np.ascontiguousarray(array).tobytes())
    return h.hexdigest()


def mesh_receipt(objects):
    output={}
    for key,obj in objects.items():
        mesh=obj.data
        faces=triangles(obj)
        world=world_vertices(obj)
        original=mesh.attributes.get("source_surface_code")
        codes=np.empty(len(mesh.polygons),"i4") if original else np.empty(0,"i4")
        if original:
            original.data.foreach_get("value",codes)
        output[key]={"geometry_sha256":digest(world,faces,codes),"vertices":len(world),"polygons":len(mesh.polygons),
                     "bounds_m":[world.min(axis=0).tolist(),world.max(axis=0).tolist()]}
    return output


def face_indices(data,key):
    flat=data[key+"_f"]
    if flat.ndim==2:
        return flat.tolist()
    lengths=data[key+"_face_lengths"]
    return [f.tolist() for f in np.split(flat,np.cumsum(lengths[:-1]))]


def replace_clipped(obj,row,data):
    key=row["token"]
    points=data[key+"_v"]
    if len(points)==0:
        bpy.data.objects.remove(obj,do_unlink=True)
        return False
    coords=np.round(points.mean(axis=0)).astype(float)
    geometric=bpy.data.meshes.new(obj.data.name+" · R17 共边")
    geometric.from_pydata((points-coords).tolist(),[],face_indices(data,key))
    geometric.update()
    original=[slot.material for slot in obj.material_slots]
    for value in original:
        geometric.materials.append(value)
    geometric.polygons.foreach_set("material_index",data[key+"_material"])
    source=data[key+"_source"]
    if (source>=0).any():
        attr=geometric.attributes.new("source_surface_code","INT","FACE")
        attr.data.foreach_set("value",source)
    for i,name in enumerate(row["uv_names"]):
        layer=geometric.uv_layers.new(name=name,do_init=False)
        layer.uv.foreach_set("vector",np.ravel(data[key+"_uv"][i]).astype("f4"))
    obj.parent=None
    obj.data=geometric
    obj.location=coords
    obj.rotation_mode="XYZ"
    obj.rotation_euler=(0.,0.,0.)
    obj.scale=(1.,1.,1.)
    obj["r17_north_join"]="world-projected trim to saved R17 tiles; inherited supporting elevation"
    obj["r17_original_material_slots"]=[value.name if value else "" for value in original]
    return True


def remove_unselected(scene,group):
    for obj in list(scene.objects):
        if not obj.get(TAG):
            bpy.data.objects.remove(obj,do_unlink=True)
    for c in list(scene.collection.children):
        if c!=group:
            bpy.data.collections.remove(c)


def neutral_shell(objects):
    cases={"gate":(.66,.64,.60),"forecourt":(.64,.62,.58),"street":(.40,.40,.39),
           "waterfront":(.53,.53,.51),"planting":(.47,.47,.45),"river":(.39,.42,.43)}
    mats={}
    for key,obj in objects.items():
        kind="river" if key==CITY+"GROUND/pearl_water" else obj[TAG]
        if kind not in mats:
            mat=bpy.data.materials.new(f"R17 北门白模 · {kind}")
            mat.diffuse_color=(*cases[kind],1.)
            mat.roughness=.82
            mats[kind]=mat
        for slot in obj.material_slots:
            slot.link="OBJECT"
            slot.material=mats[kind]


def verify_saved(scene,phase):
    report=review(scene)
    mesh=mesh_receipt(collect(scene))
    report["saved_meshes"]=mesh
    source=WHITE_LIB if phase=="white" else PBR_LIB
    note=WHITE_REVIEW if phase=="white" else PBR_REVIEW
    report["saved_sha256"]=fingerprint(source)
    report["saved_size_bytes"]=source.stat().st_size
    report["format_stage"]=phase
    report["linked_external_libraries"]=len(bpy.data.libraries)
    report["loaded_scenes"]=len(bpy.data.scenes)
    report["passed"]=report["passed"] and not bpy.data.libraries and len(bpy.data.scenes)==1
    if phase=="pbr":
        earlier=read(WHITE_REVIEW)
        diffs=[key for key,row in earlier["saved_meshes"].items() if key not in mesh or mesh[key]!=row]
        modes=Counter(obj.get("r17_display_finish","R15 intact") for obj in collect(scene).values())
        report["white_geometry_differences"]=diffs
        report["finish_assignments"]=dict(modes)
        report["unpacked_image_sources"]=[im.name for im in bpy.data.images if im.source=="FILE" and not im.packed_file]
        report["passed"]=report["passed"] and not diffs and not report["unpacked_image_sources"]
    put(note,report)
    summary={k:v for k,v in report.items() if k not in {"saved_meshes","walk","layering"}}
    summary["walk"]={k:v for k,v in report["walk"].items() if k!="seam_shared_probes"}
    summary["layering"]={k:v for k,v in report["layering"].items() if k!="shore_water_pairs"}
    summary["layering"]["shore_water_pair_count"]=len(report["layering"]["shore_water_pairs"])
    print(summary,flush=True)
    if not report["passed"]:
        raise ValueError(f"North Gate {phase} check failed. See {note}")


def assemble(scene,phase):
    records=read(RAW_NOTE)
    trimmed=read(CLIP_NOTE)
    if fingerprint(CLIPPED)!=trimmed["clip_fingerprint"] or fingerprint(RAW)!=records["scene_sha256"]:
        raise ValueError("北门裁接缓存指纹变化")
    if phase=="pbr" and (not WHITE_REVIEW.exists() or not read(WHITE_REVIEW)["passed"] or
                         read(WHITE_REVIEW)["saved_sha256"]!=fingerprint(WHITE_LIB)):
        raise ValueError("必须先独立检查保存后的接回白模")
    group=scene.collection.children[ROOT_COLLECTION]
    remove_unselected(scene,group)
    objects=collect(scene)
    children={k:bpy.data.collections.new(f"R17 北门 · {v}") for k,v in SUBGROUPS.items()}
    for child in children.values():
        group.children.link(child)
    with np.load(CLIPPED) as data:
        for row in records["objects"]:
            obj=objects[row["id"]]
            if row["cut"] and not replace_clipped(obj,row,data):
                continue
            children[obj[TAG]].objects.link(obj)
            group.objects.unlink(obj)
    scene.view_layers[0].update()
    objects=collect(scene)
    if phase=="white":
        neutral_shell(objects)
    else:
        from north_finish import finish
        finish(scene,group,children,objects)
    group["r17_north_phase"]=phase
    group["source_context"]="V01 coordinate system in meters; archive objects retain previous component IDs"
    group["attached_shared_boundary"]="exact signed R17 interface polygons; no editing of host scene geometry"
    group["source_white_sha256"]=records["source_sha256"]
    group["r17_interface_white_sha256"]=records["white_and_material_R17_interfaces"][0]["sha256"]
    if "r17_gate_source_sha256" in scene:
        del scene["r17_gate_source_sha256"]
    if phase=="pbr":
        bpy.ops.file.pack_all()
    bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
    source=WHITE_LIB if phase=="white" else PBR_LIB
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(source),compress=True)
    print("North library saved",phase,len(objects),source.stat().st_size,fingerprint(source),flush=True)


if __name__=="__main__":
    action,phase=sys.argv[sys.argv.index("--")+1].split("-",1)
    if action=="build":
        assemble(bpy.context.scene,phase)
    elif action=="verify":
        verify_saved(bpy.context.scene,phase)
    else:
        raise ValueError(action)
