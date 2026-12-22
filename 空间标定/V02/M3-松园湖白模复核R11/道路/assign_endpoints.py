"""Attach physical endpoint findings to the measured R11 inventory."""

import json

from shapely.geometry import shape

from audit_ground import HERE, R10, load


CONTEXT={
    ("north_lake_path",0): ("实体设施接点","湖岸西端原双级踏步","R10-LAKE-CONTACTS"),
    ("pavilion_approach",1): ("实体设施接点","亭台南侧原台地接引道","R10-LAKE-CONTACTS"),
    ("alumni_existing_west",1): ("实体设施接点","同舟轩原西引道楼前连接","R10-LAKE-CONTACTS"),
    ("shansi_entry",0): ("铺面内部","善思堂原南前场硬地，中心引道从前场起算","R10-GARDEN-PLAN"),
    ("shansi_entry",1): ("实体设施接点","善思堂原南门阶脚引道","R10-GARDEN-PLAN"),
    ("songtao_south",0): ("铺面内部","松涛园外弧连续宽铺地西侧，路径桩号结束于开敞铺地","SONGTAO-SOUTH"),
    ("songtao_south",1): ("铺面内部","松涛园外弧连续宽铺地东侧，留出原阶台和路灯","SONGTAO-SOUTH"),
    ("亭台引道东接段",1): ("路网接点","接 `way/301016530` 西南段实体车行面","R10-LAKE-CONTACTS"),
    ("沿湖东侧小径",1): ("路网接点","接 `way/301016530` 西南段实体车行面","R10-LAKE-CONTACTS"),
}


def main():
    before=load(HERE/"道路端点量测.json")
    after=load(HERE/"道路端点复量.json")
    rows=[]
    for old,new in zip(before["inventory"],after["inventory"],strict=True):
        if old["id"]!=new["id"]:
            raise ValueError("前后道路库存不符")
        ends=[]
        for i,(a,b) in enumerate(zip(old["endpoints"],new["endpoints"],strict=True)):
            state=b["mode"]
            connects="冻结路网接点；保存支承的同坐标回读" if state=="路网接点" else "道路延伸至样板裁切线以外"
            basis="V01-OSM" if new["source"]=="frozen_osm" else "R10-GARDEN-PLAN"
            if (old["id"],i) in CONTEXT:
                state,connects,basis=CONTEXT[old["id"],i]
            if state=="端点待实景或原场地识别":
                raise ValueError(f"尚未核看道路端点 {new['id'],i}")
            ends.append({"xy_m":b["xy_m"],"classification":state,"relationship":connects,"basis":basis,
                         "base_hard_code":a["r10_code"],"after_hard_code":b["r10_code"],"after_support":b["visible_hard"]})
        rows.append({"id":new["id"],"source":new["source"],"center_stations":new["station_count"],
                     "center_hard_before":old["center_hard_count"],"center_hard_after":new["center_hard_count"],
                     "prior_grass_screen":old["possible_missing_hard_intervals"],"after_grass_screen":new["possible_missing_hard_intervals"],
                     "ends":ends})
    water=shape(load(R10/"场地/地表与波场计算.json")["lake"]["domain"])
    lake_check=[]
    for r in after["inventory"]:
        if r["id"] not in {"north_lake_path","pavilion_approach","沿湖东侧小径","湖东北林径"}:
            continue
        line=shape(r["geometry"])
        lake_check.append({"id":r["id"],"centerline_min_clearance_from_display_water_m":line.distance(water),
                           "display_path_width_water_overlap_m2":line.buffer(r["width"]/2).intersection(water).area})
    report={"source_scene_sha256":before["baseline_scene_sha256"],"routes":rows,
            "lake_display_outline_contacts":lake_check,"also_reviewed_in_plan":[
        {"id":"W-COURT","location_xy_m":[182.5,355.0],"classification":"邻院硬地","decision":"影像配准到 387 善衡堂开敞院，三栋样板省略 387。按原邻院硬地识别。","basis":"WEST-ORTHO"},
        {"id":"W-PARK","location_xy_m":[174.0,320.0],"classification":"停车短带真尽头","decision":"影像可见一列并排车辆，短带接松园路。保留停车带南缘的实际终点。","basis":"WEST-ORTHO","repair":"R11-07"},
        {"id":"N-SQUARE","location_xy_m":[415.0,381.0],"classification":"连续共享广场","decision":"航拍、开业照和校团委活动确认此处是松涛园与 369 新体育馆的连续共享硬地；中心路面交北广场专项衔接。","basis":"DRONE-134"},
        {"id":"GYM-PARK-W","location_xy_m":[368.2,410.0],"classification":"场景裁切的侧列停车车道","decision":"保留冻结车行线，补上影像有确证且仍是草面的一小段附带。","basis":"EAST-ORTHO","repair":"R11-08"},
        {"id":"GYM-PARK-E","location_xy_m":[483.0,406.0],"classification":"场景裁切的球场侧服务支带","decision":"沿影像可见停车侧带收边，东侧样板裁切线外衔接后续相邻片。","basis":"EAST-ORTHO","repair":"R11-09"},
    ]}
    (HERE/"道路端点判据.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
