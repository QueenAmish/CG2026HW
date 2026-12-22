"""Save and reopen a local R11 detail trial, recover actual supports, and render three witnesses."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
WORK=HERE/"取证暂存"
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE),str(ROOT/"树草")]
from street_detail import (FRINGE,NORTH,ROAD_CODES,SOFT_CODES,Supports,apply,read,triangles,tree,xyz)
from planting import apply as shade_and_turf


VIEWS={"369西T口与横道":((357.,449.,13.4),(369.,452.5,8.6),30.),
       "369东球场口与停车侧带":((483.,388.5,13.25),(477.,400.2,8.45),29.),
       "松涛园南弧近草缘":((410.6,292.75,13.98),(400.6,294.12,13.68),34.)}
PREFLIGHT=ROOT/"工作/白模检查.blend"


def digest(p):
    with p.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def write(p,result):
    p.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")


def sample_map(surf, paths):
    for phase,name in paths:
        work={}
        for key,x,y in (("west",np.arange(350.6,379.7,.23),np.arange(433.,463.3,.23)),
                        ("east",np.arange(469.6,486.2,.17),np.arange(389.4,422.5,.17)),
                        ("south",np.arange(372.2,418.0,.31),np.arange(290.,307.5,.31))):
            codes=np.full((len(y),len(x)),-1,dtype=np.int16)
            for i,py in enumerate(y):
                for j,px in enumerate(x):
                    hit=surf.at(px,py)
                    if hit:
                        codes[i,j]=hit[1]
            work.update({key+"_x":x,key+"_y":y,key+"_codes":codes})
        np.savez_compressed(WORK/name,**work)


def survey(scene,out):
    fit=Supports(scene)
    edges=[];marks=[]
    for o in scene.objects:
        cid=o.get("component_id","")
        if not cid.startswith(("R11.STREET.MARKS.","R11.STREET.CURB.")):
            continue
        shape=xyz(o);cells=triangles(o);q=shape[cells]
        normal=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);length=np.linalg.norm(normal,axis=1)
        upper=q[(length>1.e-10)&(normal[:,2]>length*.62)]
        points=upper.mean(1)
        for x,y,z in points:
            bed=fit.at(x,y)
            if cid.startswith("R11.STREET.MARKS."):
                marks.append({"id":cid,"xy":[float(x),float(y)],"delta_m":None if bed is None else float(z-bed[0]),
                              "support":None if bed is None else bed[1],"passed":bool(bed and bed[1] in ROAD_CODES and abs(z-bed[0]-.004)<.004)})
            else:
                accepted=ROAD_CODES|SOFT_CODES if cid.endswith("369-west-T") else ROAD_CODES
                edges.append({"id":cid,"xy":[float(x),float(y)],"delta_m":None if bed is None else float(z-bed[0]),
                              "support":None if bed is None else bed[1],"passed":bool(bed and bed[1] in accepted and .012<z-bed[0]<.081)})

    seams=[]
    for side,x,sign in (("WEST",369.,-1),("EAST",482.,1)):
        for y in np.linspace(434.16,504.15,77):
            a,b=fit.at(x-sign*.0007,y,NORTH),fit.at(x+sign*.0007,y,FRINGE+side)
            seams.append({"side":side,"y_m":float(y),"gap_m":None if a is None or b is None else b[0]-a[0]})
    abutments=[]
    for side, x0, x1 in (("WEST",364.35,368.94),("EAST",482.02,484.94)):
        for x in np.linspace(x0,x1,31):
            a,b=fit.at(x,433.9995,fit.main["component_id"]),fit.at(x,434.0005,FRINGE+side)
            abutments.append({"x_m":float(x),"side":side,"gap_m":None if a is None or b is None else b[0]-a[0]})
    # West spur centre passes through the photographed approach, along the original OSM nodes.
    road=[]
    for x in np.linspace(352.5,373.1,76):
        # Sample the dusty centre to the north of the crosswalk; the aerial frame fixes its actual small yaw.
        y=float(452.08265+(372.97719-x)*.0764)
        a=fit.at(x,y)
        road.append({"xy_m":[float(x),y],"code":None if a is None else a[1],"z_m":None if a is None else a[0],
                     "classified_hard":bool(a and a[1] in ROAD_CODES)})
    parking={r["id"]:[s["fit_status"] for s in r["stripes"]] for r in out["mark_groups"]}
    return {"road_marking_top_probes":marks,"curb_top_probes":edges,"piece_connection_probes":seams,
            "south_r10_edge_connection_probes":abutments,"west_branch_axis":road,"paint_segment_fit_state":parking}


def render(scene,width,samples,label):
    cams=bpy.data.collections.new("三处道路细部复验机位")
    scene.collection.children.link(cams)
    dest=HERE/label;dest.mkdir(exist_ok=True)
    scene.render.engine="CYCLES";scene.render.threads_mode="FIXED";scene.render.threads=3
    scene.cycles.device="CPU";scene.cycles.samples=samples;scene.cycles.use_denoising=True
    scene.render.resolution_x=width;scene.render.resolution_y=round(width*.625);scene.render.resolution_percentage=100
    scene.frame_set(1)
    records=[]
    for name,(eye,target,lens) in VIEWS.items():
        data=bpy.data.cameras.new(name);data.lens=lens
        camera=bpy.data.objects.new(name,data);cams.objects.link(camera);camera.location=eye
        camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()
        scene.camera=camera
        where=dest/(name+".png");scene.render.filepath=str(where)
        bpy.ops.render.render(write_still=True)
        records.append({"file":where.relative_to(HERE).as_posix(),"sha256":digest(where),"camera_eye_m":eye,"camera_target_m":target,"lens_mm":lens})
    return records


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source",type=Path,default=PREFLIGHT)
    cli.add_argument("--planting",action="store_true")
    cli.add_argument("--render",action="store_true")
    cli.add_argument("--samples",type=int,default=8)
    cli.add_argument("--width",type=int,default=720)
    args=cli.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    WORK.mkdir(exist_ok=True)
    fingerprint=digest(args.source)
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    if args.planting:
        shade_and_turf(scene)
    plain=Supports(scene)
    original=xyz(plain.main).copy()
    sample_map(plain,[("before","道路底面前.npz")])
    out=apply(scene)
    assert apply(scene)==out
    after=Supports(scene)
    sample_map(after,[("after","道路底面后.npz")])
    situated=WORK/"道路细部独立保存.blend"
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(situated),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(situated),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    report=survey(scene,out)
    axis=report["west_branch_axis"]
    facts={"new_projected_centreline_xyz_unchanged":bool(np.array_equal(original,xyz(Supports(scene).main)[:len(original)])),
           "mark_probes":len(report["road_marking_top_probes"]),"curb_probes":len(report["curb_top_probes"]),
           "mark_failures":sum(not p["passed"] for p in report["road_marking_top_probes"]),
           "curb_failures":sum(not p["passed"] for p in report["curb_top_probes"]),
           "north_seam_max_m":max(abs(p["gap_m"]) for p in report["piece_connection_probes"] if p["gap_m"] is not None),
           "north_seam_missing":sum(p["gap_m"] is None for p in report["piece_connection_probes"]),
           "original_y434_seam_max_m":max(abs(p["gap_m"]) for p in report["south_r10_edge_connection_probes"] if p["gap_m"] is not None),
           "original_y434_seam_missing":sum(p["gap_m"] is None for p in report["south_r10_edge_connection_probes"]),
           "west_axis_points":len(axis),"west_axis_holes":sum(p["z_m"] is None for p in axis),
           "west_axis_soft_points":sum(not p["classified_hard"] for p in axis),
           "source-readonly":digest(args.source)==fingerprint}
    passed=(facts["new_projected_centreline_xyz_unchanged"] and not facts["mark_failures"] and not facts["curb_failures"]
            and not facts["west_axis_holes"] and facts["north_seam_max_m"]<.013 and facts["original_y434_seam_max_m"]<.013)
    data={"passed":passed,"source_sha256":fingerprint,"source_file":args.source.name,"trial_sha256":digest(situated),
          "street_detail_py_sha256":digest(HERE/"street_detail.py"),"trim_surface_py_sha256":digest(HERE/"trim_surface.py"),
          "assembly":out,"saved_checks":facts,"saved_traces":report}
    outfile=HERE/"道路细部保存件复验.json"
    write(outfile,data)
    print(facts,flush=True)
    if args.render:
        data["visual_done"]=render(scene,args.width,args.samples,"预览")
        write(outfile,data)
    if not passed:
        raise ValueError("局部道路支承、接线和缘石需调。")


if __name__=="__main__":
    main()
