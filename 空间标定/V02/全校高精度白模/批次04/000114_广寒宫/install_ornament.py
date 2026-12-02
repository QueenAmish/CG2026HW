"""Inspect an independent ridge-animal GLB or fit it to the existing candidate glazed seat."""

import argparse
import hashlib
import json
import math
import sys
from array import array
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build_model import BLEND, properties, tools


def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path,record):
    path.write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def trim_bottom(mesh,value):
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        cut=bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=1e-8,
                                   plane_co=(0.,0.,value),plane_no=(0.,0.,1.),clear_inner=True)
        edges=[e for e in cut["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        if edges:
            bmesh.ops.holes_fill(bm,edges=edges,sides=0)
        bm.to_mesh(mesh)
    finally:
        bm.free()


def normalize(path,yaw,trim,design_height):
    old=set(bpy.data.objects)
    groups=(bpy.data.meshes,bpy.data.materials,bpy.data.images)
    known=[set(data) for data in groups]
    bpy.ops.import_scene.gltf(filepath=str(path))
    new=set(bpy.data.objects)-old
    points,faces=[],[]
    turn=Matrix.Rotation(math.radians(yaw),4,"Z")
    for obj in sorted(new,key=lambda r:r.name):
        if obj.type!="MESH":
            continue
        n=len(points)
        points.extend(turn@obj.matrix_world@v.co for v in obj.data.vertices)
        faces.extend(tuple(n+i for i in q.vertices) for q in obj.data.polygons)
    for obj in new:
        bpy.data.objects.remove(obj,do_unlink=True)
    for group,prior in zip(groups,known,strict=True):
        for item in set(group)-prior:
            if item.users==0:
                group.remove(item)
    if not faces or any(not math.isfinite(q) for pt in points for q in pt):
        raise ValueError("No valid finite ridge sculpture mesh")
    mesh=bpy.data.meshes.new("广寒宫釉陶走兽照片重建")
    mesh.from_pydata(points,[],faces)
    lo=min(p.z for p in points)
    top=max(p.z for p in points)
    if trim:
        trim_bottom(mesh,lo+trim*(top-lo))
    lowest=min(p.co.z for p in mesh.vertices)
    highest=max(p.co.z for p in mesh.vertices)
    if highest-lowest<=1e-6:
        raise ValueError("Degenerate candidate height")
    feet=[p.co.copy() for p in mesh.vertices if p.co.z<=lowest+(highest-lowest)*.028]
    base=Vector((*(.50*(min(v[k] for v in feet)+max(v[k] for v in feet)) for k in (0,1)),lowest))
    scale=design_height/(highest-lowest)
    for v in mesh.vertices:
        v.co=(v.co-base)*scale
    tone=bpy.data.materials.new("釉陶走兽白模")
    tone.diffuse_color=(.72,.727,.696,1.)
    mesh.materials.append(tone)
    for face in mesh.polygons:
        face.use_smooth=any(mesh.vertices[p].co.z>1e-6 for p in face.vertices)
    mesh.update()
    mesh.calc_loop_triangles()
    check=bmesh.new()
    check.from_mesh(mesh)
    boundary=sum(edge.is_boundary for edge in check.edges)
    check.free()
    stats={"source_glb":path.name,"source_sha256":checksum(path),"object_vertices":len(mesh.vertices),
           "object_triangles":len(mesh.loop_triangles),"boundary_edges":boundary,"height_display_m":design_height,
           "yaw_before_corner_alignment_deg":yaw,"trim_bottom_fraction":trim,"scale":scale,
           "base_xy_extents_m":[[min((p-base)[i]*scale for p in feet),max((p-base)[i]*scale for p in feet)] for i in (0,1)]}
    return mesh,stats


def inspect(path,yaw,trim):
    data=read(HERE/"model.json")
    slot=data["ornament_slots"][0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.world=bpy.data.worlds.new("Independent glazed-figure inspection")
    tools.style(scene)
    mesh,stats=normalize(path,yaw,trim,slot["target_height_m"])
    study=bpy.data.objects.new(mesh.name,mesh)
    scene.collection.objects.link(study)
    target=Vector((0.,0.,.121))
    collection=bpy.data.collections.new("Inspection cameras")
    scene.collection.children.link(collection)
    folder=HERE/"候选脊兽"
    folder.mkdir(exist_ok=True)
    for name,offset in (("front",(.7,0.,.132)),("profile",(0.,-.7,.08)),("oblique",(.50,-.56,.24)),
                        ("oblique_other",(.50,.56,.19)),("bearing",(.37,-.49,-.31))):
        position=target+Vector(offset)
        tools.add_camera(collection,Matrix.Identity(4),name,(position,target,.417,(920,820),None))
        scene.camera=bpy.data.objects[name]
        scene.render.resolution_x=920
        scene.render.resolution_y=820
        scene.render.filepath=str(folder/(name+".png"))
        bpy.ops.render.render(write_still=True)
    write(folder/"候选网格.json",stats)
    print(json.dumps(stats,ensure_ascii=False),flush=True)


def other_mesh_fingerprint(prefix):
    result=hashlib.sha256()
    objects=bpy.data.collections["Campus_Model"].all_objects
    pairs=sorted((obj["component_id"],obj) for obj in objects
                 if obj.type=="MESH" and not obj.get("component_id","").startswith(prefix))
    for key,obj in pairs:
        result.update(key.encode("utf-8"))
        result.update(array("f",(v for row in obj.matrix_world for v in row)).tobytes())
        mesh=obj.data
        for data,field,width,dtype in ((mesh.vertices,"co",3,"f"),(mesh.loops,"vertex_index",1,"i"),
                                       (mesh.polygons,"loop_total",1,"i")):
            values=array(dtype,[0])*(len(data)*width)
            data.foreach_get(field,values)
            result.update(array("I",[len(values)]).tobytes())
            result.update(values.tobytes())
    return {"digest":result.hexdigest(),"component_count":len(pairs)}


def install(path,yaw,trim,job):
    manifest=HERE/"model.json"
    data=read(manifest)
    slot=data["ornament_slots"][0]
    bpy.ops.wm.open_mainfile(filepath=str(BLEND),load_ui=False)
    prefix=slot["fallback_component_prefix"]
    before=other_mesh_fingerprint(prefix)
    mesh,stats=normalize(path,yaw,trim,slot["target_height_m"])
    objects=bpy.data.collections["Campus_Model"].all_objects
    replaced=[o for o in objects if o.get("component_id","").startswith(prefix) or
              o.get("component_id","")==slot.get("active_component_id")]
    if not replaced:
        raise ValueError("Active roof ornament assembly missing")
    root=replaced[0].users_collection[0]
    for obj in replaced:
        bpy.data.objects.remove(obj,do_unlink=True)
    q=Vector(slot["coordinate_local_m"])-Vector((0.,0.,.004))
    spin=Matrix.Rotation(math.radians(slot["orientation_local_deg"]),4,"Z")
    for p in mesh.vertices:
        p.co=spin@p.co+q
    mesh.update()
    id=prefix+"photo_reconstruction"
    obj=bpy.data.objects.new(id,mesh)
    root.objects.link(obj)
    obj.matrix_world=tools.basis_of(data)
    properties(obj,{"id":id,"role":"roof_ornament","sources":["GH-FILM-DETAIL"],"state":"photo_estimated","level":"shell",
                    "extra":{"photograph_slot_id":slot["id"],"mount_position_status":"provisional cardinal corner",
                             "raw_glb_sha256":stats["source_sha256"],"service_job_id":job}},data)
    slot.update({"active_component_id":id,"source":stats,"Tripo_studio_job_id":job,
                 "display_status":"photo reconstruction installed after shape review (corner remains inferred)"})
    release=HERE/"Tripo原始/生成记录.json"
    if release.is_file():
        operation=read(release)
        if operation["glb_sha256"]==stats["source_sha256"] and operation["job_id"]==job:
            slot["generation_record"]=release.relative_to(HERE).as_posix()
    write(manifest,data)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(BLEND),load_ui=False)
    after=other_mesh_fingerprint(prefix)
    if before!=after:
        raise ValueError("Unrelated geometry changed during the figure installation")
    write(HERE/"脊兽安装记录.json",{"slot":slot,"saved_scene_sha256":checksum(BLEND),"retained_geometry":after})
    print("Installed",id,stats,flush=True)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("inspect","install"))
    p.add_argument("glb",type=Path)
    p.add_argument("--yaw-deg",type=float,default=0.)
    p.add_argument("--trim-bottom",type=float,default=0.)
    p.add_argument("--job-id",default="")
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not 0.<=args.trim_bottom<.30:
        p.error("trim must be a fraction smaller than 0.30")
    if args.action=="inspect":
        inspect(args.glb.resolve(),args.yaw_deg,args.trim_bottom)
    else:
        install(args.glb.resolve(),args.yaw_deg,args.trim_bottom,args.job_id)


if __name__=="__main__":
    main()
