"""Audit the actual reopened R12 file. Does not regenerate or write the Blender scene."""
from pathlib import Path
import json,sys
from collections import Counter
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from site_io import ROOT,R11,FINAL,BASE,PIN,read,write,sha
from structural_review import demand,check_master
from verify_delivery import audit_routes
import verify_r12 as road, review_forest as forest, lake_probe as lake
import street_detail, review_street, review_gym_edges,verify_finish,verify_lighting,shore_probe,shore_refine
import west_probe


def inspect_paving(scene,plan):
    support=road.Support(scene)
    objects={road.keys(o)[0]:o for o in scene.objects if road.visible(o)}
    reports={r["component_id"]:r for r in plan["sections"]+plan["grate_joints"]}
    reports.update({r["collar_component_id"]:r for r in plan["existing_recessed_drainage"]})
    added=[objects[k] for k in reports]
    checked=[road.check_units(objects[k],report,support) for k,report in reports.items()]
    notes=road.material_and_markings(scene,added)
    foot=road.drains(scene,added)
    initial=read(ROOT/"路面/独立回读.json")["drains_before"]
    for k,r in foot.items():
        ref=initial[k]
        demand(r["iron_plan_and_topology_sha256"]==ref["iron_plan_and_topology_sha256"] and
               r["unobstructed_aperture_rays"]==ref["unobstructed_aperture_rays"],"格栅通缝有遮挡")
    old=verify_finish.verify(scene,read(R11/"复核/集成记录.json")["steps"]["paving_finish"],verify_finish.fingerprints(scene))
    failures=road.find_covered_grass(scene,added+[objects[k] for k in objects if k.startswith("R11/PAVING/")])
    demand(not failures,"老草根进入新增石面")
    return {"new_stones":sum(r["closed_units"] for r in checked),"new_edges":sum(r["curb_or_collar_units"] for r in checked),
            "old_stones":sum(r["closed_stone_units"] for r in old),"pbr":notes,"drains":foot,"units":checked}


def inspect_plants(scene,r):
    site=forest.Site(scene)
    objects=forest.plant_parts(scene)
    check={}
    lo=forest.low_layers(site,objects,check)
    hi=forest.high_layers(site,objects,check)
    planted=[v for v in r["trees"] if v["placed"]]
    demand(lo["instance_counts"]==r["instances_by_kind"] and len(hi)==len(planted),"植被数量不符")
    demand({v["component_id"] for v in planted}=={k for k,o in objects.items() if o.type=="EMPTY"},"乔木身份与现状不符")
    return {"low":lo,"trees":len(hi),"screened_out":len(r["trees"])-len(hi),"mature_renewed":sum(bool(v.get("replaced"))for v in planted),
            "leaf_probes":sum(i["actual_leaf_extreme_check_count"] for i in hi),"prototypes":len(check),"high":hi}


def inspect_hall(sc,r):
    pieces=[o for o in sc.objects if o.get("component_id") in set(r["new_components"])]
    demand(len(pieces)==len(r["new_components"]),"临湖构件遗漏")
    steps=lake.obstacles(pieces)
    demand(not any(p["new_mesh_hits"] for p in steps.values()),"临湖通道有碰撞")
    result=lake.seating(sc,r)
    readings=lake.observed_flights(sc,sc.objects["65_临湖原照方向"],r["east_folded_stair_routes"])
    attached=[a for a in readings if a["white_side_attached"]]
    demand(len(attached)==5 and all(a["descends_screen_right"] for a in attached),"折梯方向不符")
    demand(all(d["tested"]==d["clear"] for d in result["upper_glass_through_checks"]),"东侧玻璃窗开口被挡")
    return {"body_rays":sum(p["samples"]for p in steps.values()),"paths":steps,"components":len(pieces),
            "seats":result,"stairs":readings,"photo":r["curved_sign_ratio"]}


def light_test(sc,profile):
    counts=[]
    for phase in range(3):
        result=verify_lighting.actual_snapshot(sc,profile,phase,1)
        groups=result["groups"]
        outside={"369-adjacent","wall","pole"}
        counts.append({"phase":phase,"outside":sum(v["sources_on"] for k,v in groups.items() if k in outside),
                       "interior":sum(v["sources_on"] for k,v in groups.items() if k not in outside|{"daylight_sun","daylight_court"})})
    demand(counts[0]["outside"]==0 and counts[2]["outside"]>0,"日／夜灯异常")
    verify_lighting.actual_snapshot(sc,profile,0,129)
    d=verify_lighting.check_native(sc,profile)
    wave=verify_lighting.wave(sc)
    sc.frame_set(1)
    return {"counts":counts,"driver_count":sum(d.values()),"water_sampled":wave}


def verify():
    manifest=read(ROOT/"复核/装配记录.json")
    sig=sha(FINAL)
    demand(sig==manifest["sha256"] and sha(BASE)==PIN,"冻结件哈希不符")
    core=read(R11/"复核/集成记录.json")
    bpy.ops.wm.open_mainfile(filepath=str(FINAL),load_ui=False,use_scripts=False)
    scene=bpy.context.scene;scene.frame_set(1)
    demand(not bpy.data.libraries and scene.unit_settings.scale_length==1.,"外链或单位不符")
    demand(not any(i.type=="IMAGE" and i.source=="FILE" and not i.packed_file for i in bpy.data.images),"存在外链图片")
    out={"sha256":sig,"source":PIN,"libraries":len(bpy.data.libraries),
         "images":sum(bool(i.packed_file)for i in bpy.data.images),"types":dict(Counter(o.type for o in scene.objects))}
    demand(scene["照明 · 00 时段"]==0,"交付未设为白天")
    layers=manifest["steps"]
    print("R12 MASTER",out,flush=True)
    support=street_detail.Supports(scene)
    routes=audit_routes(support)
    demand(not any(r["non_hard"] for r in routes),"路面断点复发")
    out["routes"]=routes
    marks=review_street.survey(scene,core["steps"]["street_detail"])
    out["gym_steps"]=review_gym_edges.support_check(scene,support)
    for tag in ("road_marking_top_probes","curb_top_probes"):
        out[tag]={"sample_count":len(marks[tag]),"failures":sum(not r["passed"] for r in marks[tag])}
        demand(not out[tag]["failures"],"原缘石或标线承托被破坏")
    print("R12 ACCESS",len(routes),flush=True)
    out["paving"]=inspect_paving(scene,layers["road_detail"])
    print("R12 STONE",out["paving"]["new_stones"],out["paving"]["old_stones"],flush=True)
    out["vegetation"]=inspect_plants(scene,layers["forest_detail"])
    print("R12 GREEN",out["vegetation"]["low"],flush=True)
    out["shansi"]=inspect_hall(scene,layers["lake_front"])
    print("R12 HALL",out["shansi"]["body_rays"],flush=True)
    structure=check_master(scene,core)
    for d in (structure["entrance"],structure["vertical_routes"]):
        for k,r in d.items():
            demand(not any(r[m] for m in ("support_failures","body_hits","clearance_fail")),f"室内通达复查失败 {k}")
    demand(max(r["max_step"] for r in structure["entrance"].values())<.21,"外阶高差异常")
    demand(not structure["basement"]["remaining_ground_inside_grid_samples"],"地形穿入地库")
    out["structure"]=structure
    surface=shore_probe.support(scene,core["steps"]["shore_refine"])
    demand(not surface["tread_coverage_hits"] and not surface["northern_walk_coverage_hits"] and not surface["soft_contact_gaps"],
           "湖岸阻挡通道")
    for v in surface["stone"].values():
        demand(not (v["water_edge_misses"] or v["bed_foot_misses"] or v["coping_post_seat_misses"]),"岸脚承托异常")
    body=next(o for o in scene.objects if o.get("component_id")=="R10/LAKE/VOLUME")
    water=shore_refine.water_state(body)
    demand(water==core["steps"]["shore_refine"]["water_verify"],"原波面数据改变")
    out["shore"]=surface;out["water"]=water
    out["lighting"]=light_test(scene,manifest["interior"]["illumination"])
    surface=support.main
    p=road.world(surface)
    with np.load(ROOT/"复核/北前场约束.npz") as controls:
        ids=controls["ids"]
        expected=controls["source"].copy()
        expected[:,2]+=controls["offsets"]
        movement=float(np.max(abs(p[ids]-expected)))
        demand(movement<.00004,"前场调坡不一致")
        tri=controls["faces"]
        pts=p[tri];n=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])
        steep=np.linalg.norm(n[:,:2],axis=1)>.3*np.abs(n[:,2])
        out["grade"]={"readback_error_m":movement,"area_above_30_percent_m2":float(np.abs(n[steep,2]).sum()/2)}
    indices={r["face"] for r in read(ROOT/"复核/原三角物证.json") if r["hit"]==surface.get("component_id")}
    out["shading"]={"checked":len(indices),"remaining_unreliable_smoothed_faces":[i for i in sorted(indices)
             if surface.data.polygons[i].use_smooth and any(surface.data.vertices[j].normal.z<0 for j in surface.data.polygons[i].vertices)]}
    demand(not out["shading"]["remaining_unreliable_smoothed_faces"],"发现翻转的平滑法线")
    print("R12 LIGHT",out["lighting"]["counts"],flush=True)
    demand(sha(FINAL)==sig and sha(BASE)==PIN,"只读检查改变了文件")
    out["passed"]=True
    write(ROOT/"复核/保存母件验收.json",out)
    print("R12 VERIFIED",sig,flush=True)
if __name__=="__main__": verify()
