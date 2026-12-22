"""Geometry readback and matched local photographs for the 386 lake side."""

import hashlib
from itertools import pairwise
import json
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import numpy as np


HERE=Path(__file__).resolve().parent
V02=HERE.parents[1]
SOURCE=V02/"M3-松园湖白模复核R11"/"松园湖_建筑与场地复核R11.blend"
MANIFEST=V02/"全校高精度白模"/"批次19"/"000287_善思堂"/"model.json"
EXPECTED="5e0dcf37e5111f809549be6382dc8a084b479544c30c968790c48c679b48fa54"
WORK=HERE/"取证暂存"
sys.path.insert(0,str(HERE))
from lake_front import BASIS,PART,PREFIX,LOCAL,LEVELS,apply,key,local_bounds,surface,_z


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def matrix_id(obj):
    value=hashlib.sha256()
    for collection,field,n,dtype in (
        (obj.data.vertices,"co",3,np.float32),(obj.data.loops,"vertex_index",1,np.int32),
        (obj.data.polygons,"loop_total",1,np.int32),
    ):
        data=np.empty(len(collection)*n,dtype)
        collection.foreach_get(field,data)
        value.update(data.tobytes())
    value.update(np.asarray(obj.matrix_world,np.float32).tobytes())
    return value.hexdigest()


def water_id(water):
    value=hashlib.sha256(matrix_id(water).encode("utf8"))
    for state in water.data.shape_keys.key_blocks:
        coords=np.empty(len(state.data)*3,np.float32)
        state.data.foreach_get("co",coords)
        value.update(coords.tobytes())
    return value.hexdigest()


def place_camera(scene,eye,target,lens,label="386 lake match"):
    data=bpy.data.cameras.new(label)
    cam=bpy.data.objects.new(label,data)
    scene.collection.objects.link(cam)
    cam.location=eye
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    data.lens=lens
    data.clip_end=350.
    scene.camera=cam
    bpy.context.view_layer.update()
    return cam


def obstacles(objects):
    shell=surface(objects)
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
    result={}
    for row in manifest["paths"]:
        route=row["id"]
        if route not in {"level1_lake_platform","campus_arc_to_l2","main_foyer_to_M203"} and not route.startswith("east_secondary"):
            continue
        hits=[]
        count=0
        for index,(p,q) in enumerate(pairwise(row["points"])):
            p,q=Vector(p),Vector(q)
            heading=q-p
            if heading.length<1e-6:
                continue
            orthogonal=Vector((-heading.y,heading.x,0)).normalized()
            for w in (-.245,0,.245):
                for h in (.31,.96,1.45,1.91):
                    point=p+orthogonal*w+Vector((0,0,h))
                    result_hit=shell.ray_cast(point,heading.normalized(),heading.length)[0]
                    count+=1
                    if result_hit is not None:
                        hits.append([index,list(result_hit)])
        result[route]={"samples":count,"new_mesh_hits":hits}
    return result


def seating(scene,record):
    by={key(o):o for o in scene.objects if o.type=="MESH"}
    ground=surface([by[k] for k in ("R11/SITE/GROUND/359-BASEMENT-CLIP","R11.SHORE.north.regraded-legacy-earth",
                                   "R11.SHORE.soft.closed-banks")])
    bed=surface([by["R10/LAKE/BED"]])
    gallery=surface([by[PREFIX+"rear-open-piers-and-brick-crossbeam"]])
    slab=surface([by["slab.L2.main"]])
    foot=[]
    heads=[]
    for x,y,z in record["rear_colonnade_footing_controls_local"]:
        p=gallery.ray_cast(BASIS@Vector((x,y,7.05)),(0,0,1),2.72)[0]
        at=_z(ground,x,y)
        foot.append({"xy":[x,y],"existing_surface_z":at,
                     "foot_z":p.z if p is not None else None,"signed_surface_to_foot":at-p.z if p is not None and at is not None else None})
        head=gallery.ray_cast(BASIS@Vector((x,y,13.27)),(0,0,1),.84)[0]
        seam=slab.ray_cast(BASIS@Vector((39.66,y,14.13)),(0,0,-1),.34)[0]
        heads.append({"at_y":y,"header_section_z":head.z if head is not None else None,
                      "source_floor_at_seam_z":seam.z if seam is not None else None})
    braces=[]
    lower=surface([by["lake.arc.round_landing"]])
    upper=surface([by["lake.arc.supporting_deck"]])
    for i in (1,2):
        cid=f"R11.386.lake.brace.plate-{i}"
        obj=by[cid]
        lo=Vector(obj["lower_anchor_local"])
        hi=Vector(obj["upper_anchor_local"])
        member=surface([obj])
        foot_center=lo.lerp(hi,.015)
        floor=lower.ray_cast(BASIS@(lo+Vector((0,0,.47))),(0,0,-1),.9)[0]
        underside=upper.ray_cast(BASIS@(hi-Vector((0,0,.53))),(0,0,1),.9)[0]
        member_foot=member.ray_cast(BASIS@(foot_center-Vector((0,0,.55))),(0,0,1),.80)[0]
        head=member.ray_cast(BASIS@(hi+Vector((0,0,.75))),(0,0,-1),.85)[0]
        braces.append({"component":cid,"lower_stone_embed_m":floor.z-member_foot.z if floor and member_foot else None,
                       "upper_beam_embed_m":head.z-underside.z if head and underside else None})
    steps=[]
    for i,(level,_) in enumerate(LEVELS[:-1],1):
        plated=surface([by[PREFIX+"stair-return-white-plate."+str(i)]])
        for run in (1,2):
            for cid,obj in by.items():
                if not cid.startswith(f"stairs.east.{level}.run{run}.step"):
                    continue
                lo,hi=local_bounds(obj)
                x=(lo[0]+hi[0])*.5
                y=(lo[1]+hi[1])*.5
                z=hi[2]
                seated=plated.ray_cast(BASIS@Vector((x,y,z-.54)),(0,0,1),.53)[0]
                support_top=plated.ray_cast(BASIS@Vector((x,y,z+.09)),(0,0,-1),.55)[0]
                side=plated.ray_cast(BASIS@Vector((hi[0]-.016,y,z-.52)),(0,0,1),.49)[0] if run==2 else None
                steps.append({"tread":cid,"new_support_at_half_span_z":seated.z if seated is not None else None,
                              "original_tread_bottom_z":lo[2],"new_support_top_z":support_top.z if support_top is not None else None,
                              "support_top_into_tread_bottom_m":support_top.z-lo[2] if support_top is not None else None,
                              "return_solid_side_base_z":side.z if side is not None else None})
    low=record["original_water_toe"]
    toe=surface([by[PREFIX+"east-low-return-at-existing-water-foot"]])
    patches=[]
    start,y=low["start_local"]
    end=low["first_real_saved_water_bed_local"][0]
    for x in np.linspace(start+.015,end+.03,32):
        known=_z(ground,x,y)
        if known is None:
            known=_z(bed,x,y)
        p=toe.ray_cast(BASIS@Vector((x,y,6.9)),(0,0,1),2.5)[0]
        patches.append({"local_xy":[float(x),y],"receiving_z":known,"toe_bottom_z":p.z if p is not None else None,
                        "overlay_m":known-p.z if p is not None and known is not None else None})
    neck=[]
    if (cid:=PREFIX+"dry-neck-wet-stone-transition") in by:
        shell=surface([by[cid]])
        runs=record["dry_neck_contact"]["profile_controls"]
        for a,b in pairwise(runs):
            wet=Vector(a["wet_toe_local_xyz"]).lerp(Vector(b["wet_toe_local_xyz"]),.5)
            dry=Vector(a["dry_contact_local_xyz"]).lerp(Vector(b["dry_contact_local_xyz"]),.5)
            if (Vector(a["tank_rim_local_xy"])-Vector(b["tank_rim_local_xy"])).length>1.2:
                continue
            side=[]
            for xy,existing in ((wet.lerp(dry,.055),bed),(wet.lerp(dry,.945),ground)):
                z=_z(existing,xy.x,xy.y)
                below=shell.ray_cast(BASIS@Vector((xy.x,xy.y,5.8)),(0,0,1),4.3)[0]
                side.append({"xy":list(xy.xy),"source_surface_z":z,"section_base_z":below.z if below else None,
                             "embed_m":z-below.z if below and z is not None else None})
            neck.append({"wet_end":side[0],"dry_end":side[1]})
    old_apron=surface([by["lake.arc.apron_floor"]])
    frontage=surface([by[PREFIX+"apron-front-ivory-guard"]])
    curb_seams=[]
    for x,y in record["pale_apron_guard"]["local_rim_controls"]:
        base=frontage.ray_cast(BASIS@Vector((x,y,9.57)),(0,0,1),1.1)[0]
        top=frontage.ray_cast(BASIS@Vector((x,y,11.82)),(0,0,-1),.58)[0]
        floor=_z(old_apron,x,y)
        curb_seams.append({"local_xy":[x,y],"old_apron_top_z":floor,
                          "guard_base_z":base.z if base else None,"guard_top_z":top.z if top else None})
    spandrel=surface([by[PREFIX+"east-window-spandrels"]])
    facade_direction=(BASIS.to_3x3()@Vector((-1,0,0))).normalized()
    window_checks=[]
    for row in record["east_window_spandrels"]:
        for cid,obj in by.items():
            if not cid.startswith(f"E.{row['floor']}.lake_bays.pane."):
                continue
            lo,hi=local_bounds(obj)
            tested=0
            clear=0
            for t in (.12,.5,.88):
                for v in (.10,.5,.90):
                    y=lo[1]+(hi[1]-lo[1])*t
                    z=lo[2]+(hi[2]-lo[2])*v
                    hit=spandrel.ray_cast(BASIS@Vector((42,y,z)),facade_direction,2.45)[0]
                    tested+=1
                    clear+=hit is None
            window_checks.append({"pane":cid,"tested":tested,"clear":clear})
    return {"gallery_column_feet":foot,"gallery_headers_and_slab":heads,
            "preserved_V_brace_connections":braces,"tread_understructure_contacts":steps,
            "low_bank_return_shape_probes":patches,"neck_transition_joint_probes":neck,
            "apron_guard_edge_joints":curb_seams,"upper_glass_through_checks":window_checks}


def observed_flights(scene,cam,rows):
    result=[]
    for f in rows:
        for run in f["run_records"]:
            bound=run["side_plane_tread_x_bounds"]
            x=(bound[0]+bound[1])*.5
            a,b=run["y_interval"]
            light=[]
            for y,z in ((a,run["z_at_south"]),(b,run["z_at_north"])):
                p=world_to_camera_view(scene,cam,BASIS@Vector((x,y,z)))
                light.append([p.x*1000,(1-p.y)*562])
            result.append({"floor":f["floor"],"existing_run":run["run"],"white_side_attached":run["run"]==f["visible_white_side_run"],
                           "projected_pixels":light,"descends_screen_right":light[1][1]>light[0][1] and light[1][0]>light[0][0]})
    return result


def render(scene,path,cam,fast=False):
    settings=scene.render
    settings.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=8 if fast else 12
    scene.cycles.use_denoising=True
    settings.threads_mode="FIXED"
    settings.threads=3
    settings.resolution_x,settings.resolution_y=850,478
    settings.resolution_percentage=100
    scene.camera=cam
    settings.filepath=str(path)
    bpy.ops.render.render(write_still=True)


def environs(scene):
    for obj in scene.objects:
        if obj.type=="MESH" and obj.get("part_id","").endswith(("000274","000278")):
            obj.hide_render=True


def orthos(scene,out):
    for obj in scene.objects:
        if obj.type=="MESH" and obj.get("part_id")!=PART:
            obj.hide_render=True
    scene.render.engine="BLENDER_WORKBENCH"
    studio=scene.display.shading
    studio.light="STUDIO"
    if "paint.sl" in bpy.context.preferences.studio_lights:
        studio.studio_light="paint.sl"
    studio.color_type="SINGLE"
    studio.single_color=(.70,.72,.69)
    studio.background_type="WORLD"
    studio.show_cavity=True
    studio.cavity_type="BOTH"
    scene.world.color=(.52,.55,.54)
    scene.view_settings.view_transform="Standard"
    scene.render.resolution_x,scene.render.resolution_y=704,443
    scene.render.resolution_percentage=100
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    center=BASIS@Vector((24,17,21))
    for label,eye in {"南":(24,-98,21),"东":(128,17,21),"北":(24,118,21),"西":(-94,17,21)}.items():
        cam=place_camera(scene,BASIS@Vector(eye),center,32,"386 白模核向 "+label)
        cam.data.type="ORTHO"
        cam.data.ortho_scale=83.0
        scene.render.filepath=str(out/(label+"向.png"))
        bpy.ops.render.render(write_still=True)


def main():
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    source=digest(SOURCE)
    if source!=EXPECTED:
        raise RuntimeError(f"Unexpected R11 archived baseline {source}")
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    bpy.context.view_layer.update()
    scene=bpy.context.scene
    by={key(o):o for o in scene.objects if o.type=="MESH"}
    fingerprints={k:matrix_id(o) for k,o in by.items() if o.get("part_id")==PART}
    water=water_id(by["R10/LAKE/VOLUME"])
    lighting={o.name:tuple(tuple(r) for r in o.matrix_world) for o in scene.objects if o.type=="LIGHT"}
    anchor=json.loads((HERE/"同实照机位.json").read_text(encoding="utf-8"))
    WORK.mkdir(exist_ok=True)
    cam=place_camera(scene,anchor["eye"],anchor["aim"],anchor["lens_mm"])
    if "--render" in args:
        environs(scene)
        if "--only-after" not in args:
            render(scene,WORK/"湖东原貌_同机位.png",cam)
    result=apply(scene)
    bpy.context.view_layer.update()
    result["source_sha256"]=source
    result["source_sha256_after"]=digest(SOURCE)
    result["original_building_meshes_unchanged"]=all(matrix_id(by[k])==value for k,value in fingerprints.items())
    result["lake_shapes_and_base_unchanged"]=water_id(by["R10/LAKE/VOLUME"])==water
    result["lake_shape_count"]=len(by["R10/LAKE/VOLUME"].data.shape_keys.key_blocks)
    result["lighting_unchanged"]=lighting=={o.name:tuple(tuple(r) for r in o.matrix_world)
                                              for o in scene.objects if o.type=="LIGHT"}
    new={key(o):o for o in scene.objects if o.type=="MESH" and key(o) in result["new_components"]}
    result["geometry_walk_check"]=obstacles(list(new.values()))
    result["structural_contacts"]=seating(scene,result)
    result["stairs_photo_direction"]=observed_flights(scene,cam,result["east_folded_stair_routes"])
    if "--save" in args:
        saved=WORK/"386_临湖独立复核.blend"
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(saved),compress=True,relative_remap=False)
        bpy.ops.wm.open_mainfile(filepath=str(saved))
        scene=bpy.context.scene
        bpy.context.view_layer.update()
        all_objects={key(o):o for o in scene.objects if o.type=="MESH"}
        result["reread_saved_sha256"]=digest(saved)
        result["reread_walk_check"]=obstacles([all_objects[k] for k in result["new_components"]])
        result["reread_structural_contacts"]=seating(scene,result)
        result["reread_water_unchanged"]=water_id(all_objects["R10/LAKE/VOLUME"])==water
    (HERE/"临湖保存版回读.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print("LAKE-R12", len(result["new_components"]),result["curved_sign_ratio"],
          {k:len(v["new_mesh_hits"]) for k,v in result["geometry_walk_check"].items()},
          result["structural_contacts"]["gallery_column_feet"],flush=True)
    if any(g["new_mesh_hits"] for g in result["geometry_walk_check"].values()):
        raise RuntimeError("An added facade detail obstructs a saved route")
    if "--render" in args:
        cam=bpy.data.objects["386 lake match"]
        render(scene,WORK/"湖东精修_同机位.png",cam)
        near=place_camera(scene,(292.3,365.5,15.3),(248.7,380.5,12.0),32.8,"386 lower feet")
        render(scene,WORK/"外梯与水际近景.png",near,True)
        near=place_camera(scene,(288.5,353.7,13.9),(256.3,354.3,12.0),38.5,"386 round platform connections")
        render(scene,WORK/"弧翼圆台及V撑近景.png",near,True)
        orthos(scene,WORK)


if __name__=="__main__":
    main()
