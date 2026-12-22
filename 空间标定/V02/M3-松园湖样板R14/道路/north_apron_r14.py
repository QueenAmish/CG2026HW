"""Restore only the missing triangle-supported strip behind the 369 gym."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import numpy as np


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from read_r13 import V02, WORK, get, log_key, sha, world_xyz, write
from road_edges_r14 import native_stitch
from verify_r14 import Roadbed, entities, load, mesh_token
from road_r14 import CODE, ZONE, faces


BASE=HERE.parent/"松园湖_道路与植被样板R14.blend"
COPY=WORK/"R14馆北交界输入副本.blend"
PIN="b4317b39d1d4b2afe83151dfcb7a4e9cd06904c903548defcb41f8bdfe15699e"
STOCK=WORK/"馆北交界保存承托.npz"
INDEX=WORK/"馆北交界原孔射线.json"
PLAN=HERE/"馆北交界裁接.json.gz"
RESULT=WORK/"R14馆北交界独立复件.blend"
REPORT=HERE/"馆北交界保存复验.json"
REVISION="R14-GYM-NORTH-APRON-01"
COMPONENT="R14/ROAD/GYM369/NORTH-CONTACT"
PIXELS={
    "97":[(1040,505),(1090,517),(1130,532),(1175,538),(1235,553),(1285,571),(1315,574)],
    "98":[(902,321),(868,332),(832,353),(787,372),(741,396)],
    "89":[(894,50),(926,52),(968,54),(1010,57),(1040,58)],
}
R09=V02/"M3-核心区步行接合R09/接地网格/精修后连续地表.npz"


def load_copy():
    if not COPY.exists():
        if sha(BASE)!=PIN:
            raise ValueError("馆北交界原 R14 输入指纹不同。")
        copyfile(BASE,COPY)
    if sha(COPY)!=PIN:
        raise ValueError("馆北交界复核副本指纹不同。")
    return load(COPY)


def beam(scene,camera,pixel):
    # Existing comparison images and the stored default share the 8:5 aspect.
    dims=(1344,840)
    xy=np.array(pixel,dtype=float)/dims
    frame=np.asarray(camera.data.view_frame(scene=scene))
    left,bottom,z=frame.min(axis=0)
    right,top,_=frame.max(axis=0)
    u=left+xy[0]*(right-left)
    v=top-xy[1]*(top-bottom)
    r=camera.matrix_world.to_quaternion()
    if camera.data.type=="ORTHO":
        origin=camera.matrix_world@Vector((u,v,0.))
        direction=r@Vector((0.,0.,-1.))
    else:
        origin=camera.matrix_world.translation
        direction=(r@Vector((u,v,z))).normalized()
    return origin,direction


def capture(scene):
    ground=Roadbed(scene)
    terrain={}
    storage=[]
    for o in entities(scene).values():
        if CODE not in o.data.attributes:
            continue
        key=f"g{len(storage)}"
        p=world_xyz(o)
        f=faces(o.data)
        terrain[key]=p[f]
        terrain[key+"_class"]=get(o.data.attributes[CODE].data,"value",len(f),np.int32)
        storage.append({"id":log_key(o),"array":key,"triangles":len(f)})
    np.savez_compressed(STOCK,**terrain)
    sections=[]
    for x in [385.,392.,400.,412.,421.,432.,441.,447.,453.,468.]:
        points=[]
        for y in np.arange(503.95,517.0,.21):
            z,c,mat,zone,_=ground.at((x,y))
            points.append({"xy":[x,float(y)],"z":z,"surface_code":c,"material":mat,"r14_zone":zone})
        sections.append({"x_m":x,"samples":points})
    rays=[]
    graph=bpy.context.evaluated_depsgraph_get()
    for name,points in PIXELS.items():
        camera=next(o for o in scene.objects if o.type=="CAMERA" and o.name.startswith(name+"_"))
        for pixel in points:
            p,d=beam(scene,camera,pixel)
            hit,_,i,_=ground.mesh.ray_cast(p,d,800.)
            resolved,at,_,_,obj,_=scene.ray_cast(graph,p,d,distance=800.)
            rays.append({"camera":camera.name,"pixel":pixel,"origin":list(p),"direction":list(d),
                         "ground_xyz":list(hit) if hit is not None else None,
                         "ground_code":ground.codes[i] if i is not None else None,
                         "scene_object":log_key(obj) if resolved else None,"scene_xyz":list(at) if resolved else None})
    answer={"source_sha256":PIN,"ground_objects":storage,"cross_sections":sections,"visual_cameras":rays}
    write(INDEX,answer)
    missing=[(x["x_m"],sum(p["z"] is None for p in x["samples"])) for x in sections]
    visible_holes=[(p["camera"],p["pixel"]) for p in rays if p["ground_xyz"] is None and p["scene_object"] is None]
    print("GYM NORTH PROBES",missing,"camera-background",visible_holes,flush=True)
    return answer


def recipe():
    with gzip.open(PLAN,"rt",encoding="utf-8") as f:
        plan=json.load(f)
    if plan["revision"]!=REVISION:
        raise ValueError("馆北封闭孔裁接方案版本不符。")
    return plan


def floor_token(o):
    p=world_xyz(o)
    i=faces(o.data)
    return sha256(p[i].astype("<f4").tobytes()).hexdigest()


def apply(scene):
    if scene.get("r14_north_apron_revision")==REVISION:
        return json.loads(scene["r14_north_apron_receipt"])
    if scene.get("r14_yuanbei_revision")!="R14-YUANBEI-TRAVERSE-01":
        raise ValueError("馆北封闭孔填接在园北路连通模块之后执行。")
    plan=recipe()
    existing=entities(scene)
    for key,signature in plan["active_start_triangles_sha256"].items():
        if key not in existing or floor_token(existing[key])!=signature:
            raise ValueError(f"馆北已安装地表的裁边发生变化 {key}")
    if set(plan["r09_areas_by_code_m2"])!={"7"}:
        raise ValueError("已批准的馆北封闭孔由 R09 原浅硬面支撑。")
    values=[[parent,14,xyz] for parent,_,xyz in plan["source_triangles"]]
    patch,count=native_stitch({"id":"馆北浅硬带缺口","zone":113,"faces":values})
    patch.attributes[CODE].data.foreach_set("value",np.full(count,7,dtype=np.int32))
    patch.update()
    receipt={"revision":REVISION,"component_id":COMPONENT,"filled_area_m2":plan["expected_void_m2"],
             "new_native_triangles":count,"original_surface_code":7,"r14_road_zone":113,
             "source_R09_sha256":plan["source_R09_sha256"],"source_R14_sha256":plan["source_R14_sha256"],
             "existing_projected_overlap_m2":plan["active_overlap_plan_area_m2"],"hole_xy_bounds_m":plan["hole_xy_bounds_m"],
             "new_ground_projected_shape":plan["projected_added_ground"],"planting_exclusion":plan["planting_exclusion"]}
    packed=json.dumps(receipt,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    obj=bpy.data.objects.new("R14 · 369馆北原地表浅硬带",patch)
    group=existing["R14/ROAD/YUANBEI/MID"].users_collection[0]
    group.objects.link(obj)
    obj["component_id"]=COMPONENT
    obj["part_id"]="SYSU-SC-R14-GYM369-SITE-CONTACT"
    obj["geometry_revision"]=REVISION
    obj["source_status"]="measured R09 model original ground triangle"
    scene["r14_north_apron_revision"]=REVISION
    scene["r14_north_apron_receipt"]=packed
    bpy.context.view_layer.update()
    return receipt


def reference_planes(obj,plan):
    if sha(R09)!=plan["source_R09_sha256"]:
        raise ValueError("原 R09 馆北承托不符。")
    actual_faces=faces(obj.data)
    count=len(actual_faces)
    labels=get(obj.data.attributes["r14_r09_parent_face"].data,"value",count,np.int32)
    code=get(obj.data.attributes[CODE].data,"value",count,np.int32)
    zone=get(obj.data.attributes[ZONE].data,"value",count,np.int32)
    with np.load(R09) as raw:
        parent=raw["faces"][labels]
        native=raw["vertices"][parent[:,:3]]
    if not np.array_equal(code,parent[:,3]) or not np.all(zone==113):
        raise ValueError("馆北原浅硬面类别或禁植标签不符。")
    result=world_xyz(obj)[actual_faces]
    layer=np.cross(native[:,1]-native[:,0],native[:,2]-native[:,0])
    diff=result[:,:,:2]-native[:,:1,:2]
    elevation=native[:,:1,2]-np.einsum("fij,fj->fi",diff,layer[:,:2])/layer[:,2:3]
    error=float(abs(elevation-result[:,:,2]).max())
    if error>.001:
        raise ValueError("保存馆北浅硬带的局部高程偏离原 R09 承托。")
    return {"triangles":count,"matched_R09_triangle_vertex_probes":3*count,"max_original_plane_error_m":error}


def cross_sections(ground,plan,original=None):
    results=[]
    for mark in plan["building_to_road_sections"]:
        points=[]
        for x,y,z in mark["xyz_original_m"]:
            after=ground.at((x,y))
            if after[0] is None:
                raise ValueError(f"馆北墙脚至沥青的局部断面仍有空白 {x:.3f} {y:.3f}")
            diff=abs(after[0]-z)
            if diff>.01:
                raise ValueError(f"馆北原承托断面出现标高漂移 {x:.3f} {y:.3f} {diff:.6f} m")
            before=original.at((x,y))[0] is not None if original else None
            points.append({"saved_xyz_m":[x,y,after[0]],"old_ground":before,"r14_road_zone":after[3],"orig_z_error_m":diff})
        results.append({"x_m":mark["x_m"],"probes":len(points),"new_paver_probes":sum(r["r14_road_zone"]==113 for r in points),
                        "before_missing":sum(r["old_ground"] is False for r in points) if original else None,"points":points})
    return results


def cross_seams(ground,plan):
    found=[]
    for row in plan["projected_seams"]:
        for tag in ("south_seam_y_m","north_seam_y_m"):
            x,y=row["x_m"],row[tag]
            q=[ground.at((x,y+k*.012))[0] for k in (-2,-1,1,2)]
            if any(v is None for v in q):
                raise ValueError(f"馆北缺口两侧仍有接边空白 {x} {y}")
            a,b,c,d=q
            jump=abs((2*b-a)-(2*c-d))
            if jump>.004:
                raise ValueError(f"馆北缺口接沿出现明显高差 {x} {y} {jump}")
            found.append({"x_y_m":[x,y],"side":tag,"step_m":jump})
    return found


def visual(scene,grade,plan):
    table={}
    for name,points in PIXELS.items():
        camera=next(o for o in scene.objects if o.type=="CAMERA" and o.name.startswith(name+"_"))
        rows=[]
        for p in points:
            o,d=beam(scene,camera,p)
            hit,_,i,_=grade.mesh.ray_cast(o,d,800.)
            if hit is not None and grade.zones[i]==113:
                rows.append({"pixel":p,"surface_xyz_m":list(hit)})
        table[name]=rows
    camera=next(o for o in scene.objects if o.type=="CAMERA" and o.name.startswith("97_"))
    for p in plan["unprojected_hole_controls"]:
        world=Vector(p)
        image=world_to_camera_view(scene,camera,world)
        if not (0.<=image.x<=1. and 0.<=image.y<=1. and image.z>0.):
            continue
        origin=camera.matrix_world.translation
        d=(world-origin).normalized()
        hit,_,i,_=grade.mesh.ray_cast(origin,d,120.)
        if hit is not None and grade.zones[i]==113 and (hit-world).length<.005:
            table["97"].append({"pixel":[int(round(image.x*1344)),int(round((1.-image.y)*840))],"surface_xyz_m":list(hit)})
    if min(len(p) for p in table.values())<1:
        raise ValueError("三处原机位的孔内控制未能在保存版回射。")
    return table


def review_final(scene,original_roadbed=None):
    plan=recipe()
    keyed=entities(scene)
    for key,proved in plan["active_start_triangles_sha256"].items():
        if keyof:=keyed.get(key):
            if floor_token(keyof)!=proved:
                raise ValueError(f"旧路、短接头或活动承托发生变化 {key}")
        else:
            raise ValueError(f"保存版缺原活动地表 {key}")
    floor=Roadbed(scene)
    z=reference_planes(keyed[COMPONENT],plan)
    return {"source_triangles":z,"all_previously_installed_carriers_exact":len(plan["active_start_triangles_sha256"]),
            "previously_open_seams":cross_seams(floor,plan),
            "wall_to_asphalt_sections":cross_sections(floor,plan,original_roadbed),
            "camera_endpoints_on_new_ground":visual(scene,floor,plan)}


def verify():
    original_scene=load_copy()
    original=Roadbed(original_scene)
    before={k:mesh_token(o) for k,o in entities(original_scene).items()
            if k.startswith(("R14/ROAD/YUANBEI/","R11/GYM369/EDGE/","R14/APPROACH/"))}
    targets=recipe()
    if "--build" in sys.argv:
        result=apply(original_scene)
        if result!=apply(original_scene):
            raise ValueError("已组装馆北孔位重复调用的回执不同。")
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(RESULT),relative_remap=False,compress=True)
    scene=load(RESULT)
    current=entities(scene)
    if before!={k:mesh_token(current[k]) for k in before}:
        raise ValueError("原路基或体育馆原实体接触点改变。")
    result=review_final(scene,original)
    archive=json.loads(INDEX.read_text(encoding="utf-8"))
    report={"source_R14_sha256":PIN,"saved_R14_sha256":sha(RESULT),
            "geometric_protection":before,"pre_repair_camera_targets":archive["visual_cameras"],
            "hole_area_m2":targets["expected_void_m2"],"boundary_overlap_m2":targets["active_overlap_plan_area_m2"],**result}
    write(REPORT,report)
    print("GYM NORTH SAVED",result["source_triangles"],len(result["previously_open_seams"]),
          max(x["step_m"] for x in result["previously_open_seams"]),
          sum(x["probes"] for x in result["wall_to_asphalt_sections"]),
          [(k,len(v)) for k,v in result["camera_endpoints_on_new_ground"].items()],flush=True)


if __name__=="__main__":
    if "--capture" in sys.argv:
        capture(load_copy())
    else:
        verify()
