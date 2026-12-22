"""Rebuild the local host sequence, then reopen the saved planting diagnostics."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE=Path(__file__).resolve().parent
R11=HERE.parent
R10=R11.parent/"M3-松园湖精修R10"
SOURCE=R10/"松园湖_实景样板R10.blend"
WORK=HERE/"取证暂存"
SAVED=WORK/"R11植被预审保存.blend"
sys.path[:0]=[str(HERE),str(R11/"道路"),str(R11/"北广场"),str(R11/"松涛园交通")]
from road_repair import apply as fix_roads
from plaza_repair import apply as fix_plaza
from vertical_repair import apply as clip_basement
from planting import (REGIONS, Terrain, apply, bounds_include, point_z_data,
                      root_radius, roots_in, triangles, vertices)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def write(path,row):
    path.write_text(json.dumps(row,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")


def protected(scene):
    active={"R10/SITE/GROUND","R11/SITE/GROUND/359-BASEMENT-CLIP","R11/PLAZA/R09-GYM369-NORTH-GROUND",
            "R10/LAKE/VOLUME","R10/LAKE/BED","north-fan-steps","south-steps","west-deck-boards","l1-slab","slab-L1","l1-shell-floor"}
    output={}
    for o in scene.objects:
        cid=o.get("component_id","")
        if o.type!="MESH" or (cid not in active and not cid.startswith(("R10.GARDEN.road.","R10.GARDEN.pavilion."))):
            continue
        h=sha256(np.ascontiguousarray(vertices(o)).tobytes())
        h.update(np.ascontiguousarray(triangles(o)).tobytes())
        mat=np.empty(len(o.data.polygons),dtype=np.int32);o.data.polygons.foreach_get("material_index",mat);h.update(mat.tobytes())
        output[o.name]=h.hexdigest()
    return output


def saved_review(scene,out):
    context=Terrain(scene)
    spec=out["rooted_trees"]
    checks=[]
    target=[]
    for row in spec["root_move_or_reseat"]:
        target.append((row["id"],row["to_xyz_m"],row["root_clearance_m"]))
    for row in spec["southern_vertical_stems"]:
        target.append((row["id"],row["world_xyz_m"],row["fit_clearance_m"]))
    for ident,xyz,radius in target:
        o=scene.objects[ident]
        position=o.matrix_world.translation
        new=context.soil(position.x,position.y,radius)
        delta=None if new is None else float(position.z-new[0])
        checks.append({"id":ident,"points":list(position),"saved_grade_z_m":new[0] if new else None,"vertical_error_m":delta,
                       "target_distance_m":float(sum((position[i]-xyz[i])**2 for i in (0,1,2))**.5),
                       "passes":delta is not None and abs(delta)<.031})

    rooted=[]
    for component in out["new_short_turf"]:
        obj=next(o for o in scene.objects if o.get("component_id")==component["component_id"])
        pts=point_z_data(obj.data)
        mismatches=[];near=0
        for i,(x,y,z) in enumerate(pts):
            a=context.soil(x,y,.082 if i%12==0 else 0.)
            near+=int(i%12==0)
            if a is None or not .0043<a[0]-z<.0105:
                mismatches.append(int(i))
        rooted.append({"id":component["component_id"],"saved_roots_checked":len(pts),"saved_clearances_checked":near,"misplaced":mismatches})

    leaf=next((o for o in scene.objects if o.get("component_id")=="R11.PLANTS.WOODLAND-LITTER"),None)
    fallen=[]; count=0
    if leaf:
        co=point_z_data(leaf.data);count=len(co)
        for i,(x,y,z) in enumerate(co):
            a=context.soil(x,y,.063 if i%8==0 else 0.)
            if a is None or not .0005<z-a[0]<.005:
                fallen.append(i)

    hidden=all(not o or (o.hide_render and all(c.hide_render for c in o.children_recursive)) for r in spec["retired_inferred_context"]
               if (o:=scene.objects.get(r["id"])) is not None)
    probable=[]
    for ident,o in roots_in(scene).items():
        if o.hide_render or o.get("zone") in {"PH","CT"}:
            continue
        x,y,z=o.matrix_world.translation
        if any(bounds_include(region,x,y) for region in REGIONS) and not context.soil(x,y):
            probable.append(ident)
    passed=(all(a["passes"] for a in checks) and hidden and all(not r["misplaced"] for r in rooted) and not fallen and not probable)
    return {"passed":passed,"ground_probed":context.ground_id,"moved_or_added_tree_roots":checks,"short_turf":rooted,
            "fallen_leaves":{"checked":count,"misplaced":fallen},"hidden_context_confirmed":hidden,
            "remaining_active_tree_centers_on_nonsoil":probable}


def render(scene,width,samples):
    names=["17_松园路","06_同舟轩西廊","07_松涛园南弧"]
    dest=HERE/"预览";dest.mkdir(exist_ok=True)
    scene.render.engine="CYCLES";scene.render.threads_mode="FIXED";scene.render.threads=3
    scene.cycles.device="CPU";scene.cycles.samples=samples;scene.cycles.use_denoising=True
    scene.render.resolution_x=width;scene.render.resolution_y=round(width*.625);scene.render.resolution_percentage=100
    scene.frame_set(1)
    rows=[]
    for name in names:
        scene.camera=scene.objects[name]
        path=dest/f"{name}.png";scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        rows.append({"file":path.relative_to(HERE).as_posix(),"sha256":digest(path),"camera_xyz_m":list(scene.camera.location),"CPU_threads":3})
    return rows


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--render",action="store_true")
    cli.add_argument("--samples",type=int,default=8)
    cli.add_argument("--width",type=int,default=720)
    cli.add_argument("--source",type=Path,default=SOURCE)
    opts=cli.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    WORK.mkdir(exist_ok=True)
    stamp=digest(opts.source)
    bpy.ops.wm.open_mainfile(filepath=str(opts.source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    for call in (fix_roads,fix_plaza,clip_basement):
        call(scene)
    bpy.context.view_layer.update()
    lock=protected(scene)
    result=apply(scene)
    xml=protected(scene)
    assert apply(scene)==result and lock==xml
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(SAVED),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(SAVED),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    checks=saved_review(scene,result)
    complete={"passed":checks["passed"] and lock==protected(scene),"origin_sha256":stamp,
              "origin_read_only_verified":digest(opts.source)==stamp,"planting_script_sha256":digest(HERE/"planting.py"),
              "scratch_saved_hash":digest(SAVED),"protected_non_vegetation_meshes":len(lock),"changes":result,"saved_readback":checks}
    report=HERE/"树草保存件复验.json"
    write(report,complete)
    print("plant review",complete["passed"],checks["ground_probed"],"root checks",len(checks["moved_or_added_tree_roots"]),flush=True)
    print("nonsoil",checks["remaining_active_tree_centers_on_nonsoil"],"patches",[(r["id"],len(r["misplaced"])) for r in checks["short_turf"]],flush=True)
    if opts.render:
        complete["cycles"]=render(scene,opts.width,opts.samples)
        write(report,complete)
    if not complete["passed"]:
        raise RuntimeError("R11 植物保存复验发现需调整的落脚。")


if __name__=="__main__":
    main()
