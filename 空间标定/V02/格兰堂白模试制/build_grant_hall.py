"""Build a reversible Grant Hall exterior/entry/foyer trial in V01 coordinates."""

import argparse
import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Point, box, mapping, shape
from shapely.ops import transform

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
V02 = HERE.parent
ROOT = V02.parents[1]
CAMPUS = V02 / "M2-全校园体量"
PLAN = CAMPUS / "校内空间数据.json"
TERRAIN = CAMPUS / "校园场景数据.json.gz"
RECORD = CAMPUS / "体量来源与接地.json"
LOCK = CAMPUS / "输入输出哈希清单.json"
sys.path.insert(0, str(V02 / "M2-B3-B1"))
from terrain_surface import HeightField, mesh_on_ground, projected_mesh_area
from model_geometry import (WHITE, MOULDING, PROVISIONAL, RECESS, bottom_shell, clock_tower, foyer, gallery_trial,
                            lower_windows, profile_prism, roof, solid, stair_parts, visible_profile, weld)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, record):
    path.write_text(json.dumps(record, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def freeze_inputs():
    old = read(LOCK)["outputs"]
    record = {}
    for p in (PLAN, TERRAIN, RECORD, LOCK, V02 / "M2-B3-B1/terrain_surface.py",
              V02 / "M2-B3-B1/blender_prototype.py", HERE / "试制参数.json"):
        h = digest(p)
        if p.parent == CAMPUS and p != LOCK:
            require(h == old[p.name], f"冻结文件指纹不符 {p.name}")
        record[p.relative_to(ROOT).as_posix()] = h
    return record


class BuildingFrame:
    def __init__(self, a, b):
        self.origin = (a+b)/2
        self.east = (b-a)/np.linalg.norm(b-a)
        self.north = np.array([-self.east[1], self.east[0]])

    def forward(self, u, v):
        return (self.origin[0]+u*self.east[0]+v*self.north[0],
                self.origin[1]+u*self.east[1]+v*self.north[1])

    def reverse(self, x, y):
        dx, dy = x-self.origin[0], y-self.origin[1]
        return dx*self.east[0]+dy*self.east[1], dx*self.north[0]+dy*self.north[1]

    def xyz(self, v):
        return [*self.forward(v[0], v[1]), v[2]]

    def world_mesh(self, mesh):
        return {"vertices": [self.xyz(v) for v in mesh["vertices"]], "faces": mesh["faces"]}


def local_field(frame, payload):
    mesh = payload["terrain_mesh"]
    original = np.asarray(mesh["vertices"])
    faces = np.asarray(mesh["faces"])
    x, y = frame.reverse(original[:, 0], original[:, 1])
    keep = np.any(((abs(x)<62) & (abs(y)<64))[faces], axis=1)
    indices = np.unique(faces[keep])
    return HeightField(np.column_stack([x[indices], y[indices], original[indices, 2]]), [],
                       np.searchsorted(indices, faces[keep]), {})


def object_record(frame, uid, title, layer, mesh, paint, source, status):
    return {"id": uid, "name": title, "layer": layer, "mesh": frame.world_mesh(mesh), "color": paint,
            "source_ids": source, "geometry_status": status}


def make_route(frame, ground, config, foot, f0, f2, plan):
    n = config["entry_stair_riser_count"]
    pitch, rise = config["step_run_m_provisional"], config["step_rise_m_provisional"]
    to = config["stair_back_local_y_m"]
    pins = np.concatenate([
        np.column_stack([np.zeros(21), np.linspace(-12.20,foot-.003,21),
                         [ground.z_mapping((0.,y))[0] for y in np.linspace(-12.20,foot-.003,21)]]),
        [[0.,foot+(i+.5)*pitch,f0+(i+1)*rise] for i in range(n)],
        [[0.,to,f2],[0.,.94,f2],[0.,1.66,f2],[0.,2.91,f2],[0.,4.35,f2],
         [-1.10,4.83,f2],[-2.14,5.73,f2],[-2.4,plan["rear"]-.18,f2],
         [-2.4,plan["rear"]+.34,f2],[-2.4,plan["rear"]+1.55,f2],[-3.45,plan["rear"]+2.45,f2]],
    ])
    path = []
    for i, v in enumerate(pins):
        if v[1] < foot:
            segment = "approach_display_terrain"
            source = "V01 and campus display terrain"
        elif v[1] < to:
            segment, source = "trial_external_stair", "stair_count_reported_dimensions_assumed"
        elif v[1] < plan["rear"]-.01:
            segment, source = "observed_axis_trial_foyer", "usable geometry guided by new museum photos"
        else:
            segment, source = "illustrative_first_gallery_connection", "uncalibrated placeholder"
        path.append({"index":i,"xyz":frame.xyz(v),"local_uvH":list(v),
                     "segment":segment,"source":source})
    return path


def run(output):
    inputs = freeze_inputs()
    config = read(HERE / "试制参数.json")
    city_plan = read(PLAN)
    registered = next(r for r in city_plan["mass_outlines"] if r["part_id"] == config["registered_part_id"])
    caps = next(r for r in read(RECORD)["parts"] if r["part_id"] == config["registered_part_id"])
    require(caps["geometry_revision"] == config["registered_geometry_revision"], "冻结登记的几何版本有变化")
    body = shape(registered["shape"])
    corners = np.asarray(body.exterior.coords)[:4]
    a, b = sorted(corners, key=lambda p:p[1])[:2]
    if a[0] > b[0]:
        a, b = b, a
    frame = BuildingFrame(a,b)
    width = float(np.linalg.norm(b-a))
    projected = np.asarray([frame.reverse(x,y) for x,y in corners])
    depth = float(projected[:,1].max())
    with gzip.open(TERRAIN,"rt",encoding="utf-8") as stream:
        payload = json.load(stream)
    field = local_field(frame, payload)
    foot = config["stair_back_local_y_m"] - config["entry_stair_riser_count"] * config["step_run_m_provisional"]
    f0 = field.z_mapping((0.,foot))[0]
    f2 = f0 + config["entry_stair_riser_count"] * config["step_rise_m_provisional"]
    main_polygon = box(-width/2,0,width/2,depth)
    grounded_mask = box(-width/2,1.30,width/2,depth)
    stairs, stair_outline = stair_parts(config,foot,f0)
    site = box(-30.5,-17.2,30.5,27)
    jalan = next(r for r in city_plan["roads"] if r["osm_id"] == "way/301016481")
    road_axis = transform(lambda x,y:frame.reverse(x,y),shape(jalan["geometry_local"]))
    road_mask = road_axis.buffer(1.6).intersection(site).difference(main_polygon.union(stair_outline))
    ground_outline = site.difference(grounded_mask.union(stair_outline).union(road_mask))
    exposed = mesh_on_ground(field,[ground_outline])
    road_slice = mesh_on_ground(field,[road_mask])
    body_support = mesh_on_ground(field,[grounded_mask])
    lowest = min(p[2] for p in body_support["vertices"])-.28
    plinth = bottom_shell(body_support,f2-.14)
    front, bands, glazing, centres, eaves = visible_profile(width,f2,config)
    floor = solid(-width/2,.36,width/2,depth,f2-.14,f2)
    vestibule = foyer(config,f2)
    other_sides = weld([solid(-width/2,.88,-width/2+.32,depth,f2,eaves),
                        solid(width/2-.32,.88,width/2,depth,f2,eaves),
                        solid(-width/2,depth-.32,width/2,depth,f2,eaves)])
    clock, dial = clock_tower(depth,eaves)
    courts = [solid(-5.55,-1.36,-3.44,.73,f0+.3,f2+.67),
              solid(3.44,-1.36,5.55,.73,f0+.38,f2+.67)]
    entryroom, room = gallery_trial(vestibule["rear"],f2)
    route = make_route(frame,field,config,foot,f0,f2,vestibule)
    records = []

    def add(uid, name, layer, mesh, paint, source, state="estimated_trial_geometry"):
        records.append(object_record(frame,uid,name,layer,mesh,paint,source,state))

    add("reference-ground","校园显示地形裁片","01 场地上下文",exposed,"#cbcbbf",["PROJECT/CampusTerrain"],"source_display_slice")
    add("road","岭南路场地试料","01 场地上下文",road_slice,"#b6b8b2",["OSM/way/301016481"],"display_road_width_estimated")
    add("lower-core","地面接合下部体量","02 外部结构",plinth,WHITE,["PROJECT/R001", "PROJECT/CampusTerrain"])
    add("lower-front","南立面下部窗洞","02 外部结构",lower_windows(width,f2,lowest),WHITE,["GH-P02"])
    add("porch","南立面五拱券","02 外部结构",front,WHITE,["GH-P01","GH-P02"])
    add("archbands","拱券与窗台线脚","02 外部结构",bands,MOULDING,["GH-P01","GH-P03"])
    add("apertures","退后的门窗平面","02 外部结构",glazing,RECESS,["GH-P03"])
    add("side-wall","侧面与北面试制体量","02 外部结构",other_sides,WHITE,["PROJECT/R001"])
    add("steps","南侧如意踏跺 · 15 级","03 台阶及入口",stairs,MOULDING,["GH-S03","GH-P02"],"observed_count_dimensions_estimated")
    add("plinths","踏跺两侧台基","03 台阶及入口",weld(courts),WHITE,["GH-P02"])
    add("level-two","二楼连续试显楼面","03 台阶及入口",floor,MOULDING,["GH-S01","GH-P04"])
    add("foyer-walls","二楼门厅轴线与双侧净空","04 照片依据的二楼门厅",vestibule["walls"],WHITE,["GH-P04","GH-P05"])
    add("axis-marker","轴心展台体量","04 照片依据的二楼门厅",vestibule["centre_reference"],"#c4cbc6",["GH-P04","GH-P05"])
    add("foyer-ceiling","门厅吊顶凹槽轮廓","05 门厅顶面",vestibule["ceiling"],MOULDING,["GH-P04"])
    add("short-stair","右侧可见短梯试显","04 照片依据的二楼门厅",vestibule["right_short_preview"],"#cbd6d6",["GH-P04"],"visible_stair_endpoint_unknown")
    add("first-gallery","首展厅候选空间 · 推定连接","06 推定展厅",entryroom,PROVISIONAL,["GH-S02","GH-P06"],"room_shape_and_connection_unknown")
    add("first-gallery-indicator","试显展厅陈列体量","06 推定展厅",
        solid(-9.9,vestibule["rear"]+3.62,-6.1,vestibule["rear"]+4.94,f2,f2+1.05),"#aebdc0",["GH-P06"],"illustrative_only")
    add("roof","庑殿大屋顶试制","07 屋顶与钟楼",roof(width,depth,eaves),"#a5b0aa",["GH-P01","GH-S03"])
    add("clock","八角钟楼试制","07 屋顶与钟楼",clock,WHITE,["GH-P01","GH-S03"])
    add("clock-face","钟面几何占位","07 屋顶与钟楼",dial,RECESS,["GH-P01"])

    # Two independently measurable surfaces: the approach context and the building test route.
    check_plan = float(projected_mesh_area(exposed)+projected_mesh_area(road_slice)+grounded_mask.area+stair_outline.difference(grounded_mask).area)
    require(abs(check_plan-site.area)<.008, "场地、踏跺与建筑底面之间有平面覆盖异常")
    analytics = {
        "part_id": config["registered_part_id"], "building_version": config["building_use_epoch"],
        "source_R001_area_m2": body.area, "source_R001_axis_extents_m": [width,depth],
        "coordinate_frame": {"origin_campus_XY_m":frame.origin.tolist(),"east_local_x":frame.east.tolist(),"inward_local_y":frame.north.tolist()},
        "verified_public_relation": "南侧室外踏跺进入二楼门厅，二楼展区含中山手创",
        "state": config["geometry_status"], "true_entrance_threshold_H_m": None,
        "true_foyer_dimensions_m": None, "true_first_gallery_boundary": None,
        "riser_count_reference": config["entry_stair_riser_count"], "trial_step_total_rise_m":f2-f0,
        "trial_foot_grade_z_m": f0, "trial_second_floor_z_m": f2, "trial_roof_eave_z_m": eaves,
        "original_white_model_height_was_display_only": caps["nominal_relative_display_height_m"],
        "main_entry_clear_width_m":config["entry_clear_width_m_provisional"],
        "facade_arches": centres, "context_coverage_error_m2": abs(check_plan-site.area),
        "route_end_state": "beyond photographed vestibule is strictly a connection placeholder",
        "first_gallery_candidate_plan": mapping(room), "trial_stair_outline_local": mapping(stair_outline),
        "reference_ground": "campus display surface, not measured threshold",
    }
    render = {
        "records":records,"config":config,"analytics":analytics,"route":route,
        "scene_reference_origin": payload["coordinates"]["origin_v01"],
        "facade_look_target": frame.xyz((0,5,f2+3.27)),
        "context_anchor_corners": [frame.xyz((x,y,z)) for x in (-width/2-1.4,width/2+1.4)
                         for y in (foot-1,depth+.95) for z in (lowest,eaves+5.82)],
        "foyer_eye_location":frame.xyz((.1,1.71,f2+config["view_eye_height_m"])),
        "foyer_eye_target":frame.xyz((0,vestibule["rear"]-.28,f2+1.6)),
    }
    output.mkdir(parents=True,exist_ok=True)
    (output/"格兰堂试制场景数据.json.gz").write_bytes(gzip.compress(json.dumps(render,ensure_ascii=False,allow_nan=False,
                                                                                separators=(",",":")).encode("utf-8"),mtime=0))
    save(output/"几何证据与试显量.json",analytics)
    save(output/"首段体验线路.json",route)
    require(inputs == freeze_inputs(), "全校冻结成果受到修改")
    save(output/"冻结输入核验.json",{"sha256":inputs,"unchanged":True})
    print(f"aligned R001 plan {width:.2f} x {depth:.2f} m, {len(records)} evidence-tagged objects, {len(route)} route samples")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=HERE)
    run(parser.parse_args().output)
