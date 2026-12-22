"""Read the final combined R11 scene independently, including the actual light drivers and support meshes."""
import sys
from pathlib import Path
import bpy
import numpy as np
from collections import Counter
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from integration import read,write,digest,TARGET,PARENT,SHA
from structural_review import demand,check_master
import shore_probe,shore_refine,verify_finish,verify_lighting,review_street,review_planting
import street_detail,review_gym_edges,west_probe


def audit_routes(support):
    source=read(ROOT/"道路/道路端点复量.json")
    hard=set(source["surface_hard_codes"])|set(street_detail.ROAD_CODES)
    routes=[]
    for line in source["inventory"]:
        issues=[]
        edges=0
        delta=[]
        for i,row in enumerate(line["stations"]):
            x,y,z=row[1:4]
            hit=support.at(x,y)
            boundary=min(abs(x-163),abs(x-485),abs(y-274),abs(y-434))<.001
            if (not hit or hit[1] not in hard) and boundary and i in (0,len(line["stations"])-1):
                nxt=line["stations"][1 if not i else -2]
                hit=support.at(x+.03*(nxt[1]-x),y+.03*(nxt[2]-y))
                edges+=1
            if not hit or hit[1] not in hard:
                issues.append((i,x,y,hit[1] if hit else None))
            elif not boundary:
                delta.append(abs(float(hit[0])-z))
        routes.append({"id":line["id"],"stations":len(line["stations"]),"boundary_inset":edges,
                       "height_diff_max_m":max(delta,default=None),"non_hard":issues})
    return routes


def main():
    receipt=read(ROOT/"复核/集成记录.json")
    sha=digest(TARGET)
    demand(sha==receipt["sha256"] and digest(PARENT)==SHA,"输入或总装文件已变")
    bpy.ops.wm.open_mainfile(filepath=str(TARGET),use_scripts=False,load_ui=False)
    sc=bpy.context.scene
    demand(not bpy.data.libraries and sc.unit_settings.scale_length==1.,"单位或贴图外链异常")
    external=[m.name for m in bpy.data.images if m.source=="FILE" and m.type=="IMAGE" and not m.packed_file]
    demand(not external,"含外部图像 "+str(external))
    steps=receipt["steps"]
    out={"sha256":sha,"external_images":external,"packed_images":sum(bool(i.packed_file) for i in bpy.data.images),
         "libraries":len(bpy.data.libraries),"object_count":len(sc.objects),"types":dict(Counter(i.type for i in sc.objects))}
    demand(out["types"]==receipt["counts"] and out["packed_images"]>=21,"物件或贴图遗漏")
    print("R11 FILE OK",out,flush=True)
    if "--deep" in sys.argv:
        data=check_master(sc,receipt)
        demand(all(not any(item[k] for k in ("support_failures","body_hits","clearance_fail")) for f in
                   ("entrance","vertical_routes") for item in data[f].values()),"结构重开检查不通过")
        demand(not data["basement"]["remaining_ground_inside_grid_samples"],"地下室被地形遮盖")
    saved=read(ROOT/"复核/总装实体验收.json")
    demand(saved["passed"] and saved["sha256"]==sha,"未找到相符的实体验收记录")
    out["arcade"]=saved["arcade"]
    s=street_detail.Supports(sc)
    traces=audit_routes(s)
    bad=[(r["id"],len(r["non_hard"]),r["non_hard"][:1]) for r in traces if r["non_hard"]]
    print("ROUTES",bad,flush=True)
    out["roads"]=traces
    road=review_street.survey(sc,steps["street_detail"])
    for tag in ("road_marking_top_probes","curb_top_probes"):
        out[tag]={"probes":len(road[tag]),"fails":sum(not rec["passed"] for rec in road[tag])}
        demand(not out[tag]["fails"],"路缘及横道接合异常 "+str(out[tag]))
    demand(all(r["classified_hard"] for r in road["west_branch_axis"]),"西侧横道的路面断开")
    out["gym_stair"]=review_gym_edges.support_check(sc,s)
    out["west_seam"]={k:v for k,v in west_probe.ground_join(sc).items() if k!="profile_y_zwest_zeast"}
    west=[o for o in sc.objects if o.type=="MESH" and o.get("part_id")==west_probe.PART]
    out["west_collision"]=west_probe.building_neighbours(sc,west)
    demand(out["west_seam"]["maximum_height_delta_m"]<.003 and not out["west_collision"]["surface_pairs"],"西侧交界异常")
    print("R11 SITE",out["west_collision"],flush=True)
    plant=review_planting.saved_review(sc,steps["planting"])
    out["plants"]=plant
    print("R11 PLANTS",plant["passed"],str(plant["remaining_active_tree_centers_on_nonsoil"])[:260],flush=True)
    current=verify_finish.fingerprints(sc)
    previous=read(ROOT/"铺石/铺石保存复验.json")["preserved_fingerprints"]
    for key,signature in previous.items():
        if key.startswith("CAMPUS/PAVE/"):demand(current[key]==signature,"原有石面发生漂移")
    stones=verify_finish.verify(sc,steps["paving_finish"],current)
    grass=verify_finish.grass_readback(sc)
    out["pavers"]={"closed_units":sum(v["closed_stone_units"] for v in stones),
                  "flush_edges":sum(v["flush_edge_units"] for v in steps["paving_finish"]["sections"]),
                  "face_checks":sum(v["additional_top_probes"] for v in stones),"max_error_m":max(v["max_position_error_m"] for v in stones),
                  "remaining_grass_on_stones":sum(q["removed_count"] for q in grass)}
    demand(not grass and out["pavers"]["closed_units"]==4410,"铺面被草覆盖或几何不完整")
    print("R11 PAVING",out["pavers"],flush=True)
    support=shore_probe.support(sc,steps["shore_refine"])
    demand(not support["tread_coverage_hits"] and not support["northern_walk_coverage_hits"] and not support["soft_contact_gaps"],
           "湖岸与原有通道相交")
    for r in support["stone"].values():
        demand(not (r["water_edge_misses"] or r["bed_foot_misses"] or r["coping_post_seat_misses"])
               and r["maximum_bed_to_foot_deviation_m"]<.03,"岸栏脚点异常")
    out["shore"]=support
    volume=next(o for o in sc.objects if o.get("component_id")=="R10/LAKE/VOLUME")
    water=shore_refine.water_state(volume)
    demand(water==read(ROOT/"湖岸/湖岸保存版回读.json")["water_verify"],"原波形键或固定岸线改变")
    out["water"]=water
    print("R11 WATER",water,flush=True)
    lighting=steps["lighting_control"]
    demand(sc[verify_lighting.PHASE]==0,"保存默认并非白天")
    snapshots=[verify_lighting.actual_snapshot(sc,lighting,t,1) for t in range(3)]
    def count(row,sets):
        return sum(v["sources_on"] for k,v in row["groups"].items() if k in sets)
    outside={"wall","pole","369-adjacent"}
    indoor=set(lighting["group_properties"])-outside
    out["illumination"]=[{"phase":row["phase"],"outdoor_on":count(row,outside),"indoor_on":count(row,indoor)} for row in snapshots]
    demand(out["illumination"][0]["outdoor_on"]==0 and out["illumination"][2]["outdoor_on"]>0,
           "室外照明未按日夜切换")
    restart=verify_lighting.actual_snapshot(sc,lighting,0,129)
    demand(restart["sources"]==snapshots[0]["sources"] and restart["lens_sockets"]==snapshots[0]["lens_sockets"],"切帧改变了时段")
    out["drivers"]=verify_lighting.check_native(sc,lighting)
    out["wave_samples"]=verify_lighting.wave(sc)
    print("R11 ILLUMINATION",out["illumination"],out["drivers"],flush=True)
    demand(digest(TARGET)==sha,"只读验收改写了保存文件")
    out["passed"]=not bad and plant["passed"]
    write(ROOT/"复核/总装环境验收.json",out)
    demand(out["passed"],"中心路线或植被需回查")
    print("R11 VERIFIED",sha,flush=True)

if __name__=="__main__":main()
