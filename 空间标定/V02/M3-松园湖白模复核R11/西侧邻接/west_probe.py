"""Reopen the 387 west-context study and verify its same-coordinate joining."""

import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE=Path(__file__).resolve().parent
V02=HERE.parents[1]
R10=V02/"M3-松园湖精修R10"/"松园湖_实景样板R10.blend"
WORK=HERE/"取证暂存"
PATHS=V02/"全校高精度白模"/"批次02"/"000002_善衡堂"/"model.json"
sys.path.insert(0,str(HERE))
from west_context import GROUND,PART,R09,SEAM,SOURCE,TRUNK_ID,active_ground,apply,bounds,digest,key,tree


CAMERAS={
    "善衡堂西门":((145.7,360.8,13.1),(164.75,360.30,17.8),22.5),
    "两楼西侧组团":((225.4,302.5,46.8),(181.0,354.2,14.2),29.4),
}


def mesh_signature(obj):
    check=hashlib.sha256()
    for coll,field,n,dtype in (
        (obj.data.vertices,"co",3,np.float32),(obj.data.loops,"vertex_index",1,np.int32),
        (obj.data.polygons,"loop_total",1,np.int32),
    ):
        values=np.empty(len(coll)*n,dtype=dtype)
        coll.foreach_get(field,values)
        check.update(values.tobytes())
    check.update(np.asarray(obj.matrix_world,np.float32).tobytes())
    return check.hexdigest()


def surface(mesh,point,z,drop):
    value=mesh.ray_cast((*point,z),(0,0,-1),drop)[0]
    return float(value.z) if value is not None else None


def ground_join(scene):
    native=active_ground(scene)
    candidate=next(o for o in scene.objects if key(o)==GROUND)
    east,west=tree([native]),tree([candidate])
    sample=[]
    for y in np.linspace(322.52,390.78,316):
        z1=surface(west,(162.9995,y),26.,30)
        z2=surface(east,(163.0005,y),26.,30)
        sample.append([round(y,5),z1,z2])
    pairs=[abs(a-b) for _,a,b in sample if a is not None and b is not None]
    return {"sample_count":len(sample),"two_sided_pairs":len(pairs),
            "maximum_height_delta_m":max(pairs,default=None),
            "unpaired_source_cut_samples":len(sample)-len(pairs),"profile_y_zwest_zeast":sample,
            "active_ground_signature":mesh_signature(native),"added_ground_bounds_xyz":bounds(candidate)}


def feet(scene,west):
    record=json.loads((R09/"装配记录"/"000002.json").read_text(encoding="utf-8"))
    native=active_ground(scene)
    extension=next(o for o in scene.objects if key(o)==GROUND)
    support=tree([native,extension])
    result={}
    for p in record["site_contacts"]:
        x,y,z=p["xyz"]
        value=surface(support,(x,y),z+.12,.62)
        result[p["id"]]={"expected_z":z,"read_z":value,"difference_m":value-z if value is not None else None}
    plan=json.loads(PATHS.read_text(encoding="utf-8"))
    chosen=[p for p in plan["paths"] if p["id"] in ("west_forecourt_into_portico","east_door_to_courtyard")]
    room=tree([native,extension,*[o for o in west if o.get("role") in {"floor","stair"}]])
    route={}
    for row in chosen:
        values=[]
        for p in row["points"]:
            x,y,z=p
            val=surface(room,(x,y),z+.095,.29)
            values.append({"world_xyz":p,"floor_z":val,"delta_m":None if val is None else val-z})
        route[row["id"]]=values
    return {"site_footprints":result,"approved_floor_routes":route}


def building_neighbours(scene,west):
    choose=lambda o: o.type=="MESH" and not o.hide_render and bounds(o)[0][0]<203 and bounds(o)[1][0]>190
    accepted={"wall","window","roof","door","column","foundation","detail","beam","handrail"}
    west=[o for o in west if choose(o) and not key(o).startswith("site.") and o.get("role") in accepted]
    east=[o for o in scene.objects if choose(o) and o.get("part_id")=="SYSU-SC-DRAFT-PART-000287"
          and not key(o).startswith("site.") and o.get("role") in accepted]
    return {"western_test_meshes":len(west),"eastern_test_meshes":len(east),"surface_pairs":len(tree(west).overlap(tree(east)))}


def visuals(scene,names=None):
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=12
    scene.cycles.use_denoising=True
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_x,scene.render.resolution_y=800,500
    scene.render.resolution_percentage=100
    for obj in scene.objects:
        if obj.type=="MESH" and obj.get("part_id","").endswith(("000274","000278")):
            obj.hide_render=True
    data=bpy.data.cameras.new("Proof lens 387")
    camera=bpy.data.objects.new("Proof lens 387",data)
    scene.collection.objects.link(camera)
    scene.camera=camera
    data.clip_end=450
    for name in names or CAMERAS:
        eye,aim,focus=CAMERAS[name]
        camera.location=eye
        camera.rotation_euler=(Vector(aim)-camera.location).to_track_quat("-Z","Y").to_euler()
        data.lens=focus
        scene.render.filepath=str(WORK/f"{name}.png")
        bpy.ops.render.render(write_still=True)


def main():
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    source=Path(args[args.index("--base")+1]) if "--base" in args else R10
    original=digest(source)
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.view_layer.update()
    scene=bpy.context.scene
    old_morning=mesh_signature(active_ground(scene))
    initial_lamps={o.name:tuple(tuple(r) for r in o.matrix_world) for o in scene.objects if o.type=="LIGHT"}
    report=apply(scene)
    WORK.mkdir(exist_ok=True)
    if "--reopen" in args:
        copy=WORK/"387邻接独立复核.blend"
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(copy),compress=True,relative_remap=False)
        bpy.ops.wm.open_mainfile(filepath=str(copy))
        bpy.context.view_layer.update()
        scene=bpy.context.scene
        report["independent_reopened_sha256"]=digest(copy)
    west=[o for o in scene.objects if o.type=="MESH" and o.get("part_id")==PART]
    result=ground_join(scene)
    report.update({"baseline_sha256":original,"baseline_sha256_after":digest(source),"west_asset_sha256_after":digest(SOURCE),
        "primary_ground_mesh_unchanged":old_morning==result["active_ground_signature"],
        "ground_join":result,"feet_routes":feet(scene,west),"hall_mesh_intersections":building_neighbours(scene,west),
        "lights_same_transforms":initial_lamps=={o.name:tuple(tuple(r) for r in o.matrix_world) for o in scene.objects if o.type=="LIGHT"},
        "cameras":CAMERAS})
    (HERE/"西侧邻接保存版回读.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    small=report["ground_join"].copy()
    del small["profile_y_zwest_zeast"]
    print("WEST",report["exterior"],small,report["nearby_tree"],report["hall_mesh_intersections"],flush=True)
    if not report["primary_ground_mesh_unchanged"] or not report["lights_same_transforms"]:
        raise RuntimeError("Adding 387 changed the existing site terrain or lighting")
    if report["hall_mesh_intersections"]["surface_pairs"]:
        raise RuntimeError("Two adjacent exterior envelopes now overlap")
    if "--preview" in args:
        visuals(scene)


if __name__=="__main__":
    main()
