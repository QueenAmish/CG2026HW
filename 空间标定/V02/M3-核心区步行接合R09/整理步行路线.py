"""Build route test anchors from frozen road and accepted individual entry data."""

from math import hypot
import sys

import numpy as np
from shapely.geometry import LineString, Point, shape
from shapely.ops import substring

from 准备基线 import ROOT, V02, read, sha, write


BUILDINGS = V02 / "全校高精度白模"
LIFE = BUILDINGS / "批次20/000284_408栋生命科学楼1号楼"
HALL = BUILDINGS / "批次05/000135_梁銶琚堂/model.json"
PHILOSOPHY = BUILDINGS / "批次17/000071_哲学楼/model.json"
TEACHING = BUILDINGS / "三栋最终白模-2026-12-03/白模/348/building/model.json"
LIBRARY = BUILDINGS / "335重制-2026-12-10/000288_南校园图书馆/model.json"


def build_spine(west_library):
    sys.path.insert(0,str(V02 / "M3.1-全校园地形验收/场地叠层"))
    from audit_site_overlays import Terrain

    library = {p["id"]:p["points"] for p in read(LIBRARY)["paths"]}
    school = {p["id"]:p["points"] for p in read(TEACHING)["paths"]}
    geo = ROOT / "冻结空间索引.json"
    roads = {r["osm_id"]:shape(r["geometry_local"]) for r in read(geo)["roads"]}
    source = ROOT / "接地网格/精修后连续地表.npz"
    height = Terrain(source)
    surface, tree = height.window((88.,50.,143.,267.))

    def ground_line(line):
        pts = []
        for s in np.linspace(0.,line.length,max(3,round(line.length/.65)+1)):
            xy = line.interpolate(s).coords[0]
            z = surface.height_at(xy,tree)
            if z is None:
                raise ValueError(f"主线地表存在缺口 {xy}")
            pts.append([*xy,z])
        return pts

    gate = school["yixian_west_forecourt_to_open_portico"]
    east = roads["way/300949482"]
    start = Point(roads["way/301016488"].coords[0])
    a, b = east.project(start), east.project(Point(gate[0][:2]))
    road = ground_line(substring(east,a,b))
    if not 185. < abs(a-b) < 210.:
        raise ValueError("未定位到冻结逸仙路东侧主段")
    approach = library["APPROACH-west"]
    path = [p for p in west_library if p[0] < approach[0][0]]
    link = ground_line(LineString([path[0][:2],road[0][:2]]))
    hall = list(reversed(approach)) + list(reversed(path)) + link[1:]
    foyer = school["L2_west_portico_to_main_building"]
    classroom = school["L2_201_entry"]
    segments = [
        ("library", "图书馆西门大厅至逸仙路", hall, "000288"),
        ("street", "数学楼和南草坪一带的逸仙路东侧", road, None),
        ("west_gate", "一教西门至开放门廊", [road[-1],*gate[1:]], "000291"),
        ("room_201", "一教西廊至 201 教室", [*foyer,*classroom], "000291"),
    ]
    stairs = library["WEST-LANDING-L2"]
    branch = [
        ("library_stairs","图书馆西门大厅至二层楼梯平台", stairs[len(approach)-1:],"000288"),
        ("teaching_stairs","一教西廊至三层楼梯平台", [foyer[2],*school["L2_west_lightwell_stair_landing"],
                                              *school["L2_to_L3_west_lightwell_stair"][1:]],"000291"),
    ]
    parts = [{"id":k,"title":title,"points":points,"part":part,"chain":"main" if i<len(segments) else "branch",
              "spacing_m":.16 if part else .30,"body_radius_m":.23,"headroom_test_m":1.95,
              "max_adjacent_rise_m":.23,"eye_height_m":1.65}
             for i,(k,title,points,part) in enumerate(segments + branch)]
    write(ROOT/"中轴主线.json", {"sections":parts, "inputs":{p.relative_to(V02).as_posix():sha(p)
          for p in (LIBRARY,TEACHING,geo,source)}, "roads":["way/301016488","way/300949482"]})


def main():
    center_path = ROOT / "中轴接地与通行记录.json"
    west = next(row for row in read(center_path)["sections"] if row["district"] == "west_north")
    axis = [[center[1], center[2], center[-1]] for _, cut in west["cuts"]
            for center in [min(cut, key=lambda point: abs(point[0]))]]
    life_model = read(LIFE / "model.json")
    life_map = read(LIFE / "开工图坐标.json")
    by_path = {row["id"]: row["points"] for row in life_model["paths"]}
    r08_control_path = ROOT / "原R08_R08补片与控制点.json"
    old = read(r08_control_path)
    library_controls = [p for p in old["probes"] if p.get("part") == "000288" and p["kind"] == "visible"]
    library_start = next(p["xyz"] for p in library_controls if p["label"] == "上游引道接缝")
    library_end = next(p["xyz"] for p in library_controls if p["label"] == "顶平台")
    west_library = sorted((p["xyz"] for p in library_controls),
                          key=lambda xyz: sum((xyz[i]-library_start[i])*(library_end[i]-library_start[i]) for i in (0,1)))

    def life_xy(u, v, height):
        start, a, b = life_map["origin_xy_m"], life_map["u_axis"], life_map["v_axis"]
        return [start[0]+u*a[0]+v*b[0], start[1]+u*a[1]+v*b[1], height]

    def contact(path, name):
        return next(row["xyz"] for row in read(path)["site_contacts"] if row["id"] == name)

    def plan(key, title, points, part, components, source):
        return {"id": key, "title": title, "points": points, "part": part, "support_ids": components,
                "source_file": source.relative_to(V02).as_posix(), "source_sha256": sha(source),
                "spacing_m": .25 if part else .35, "eye_height_m": 1.65,
                "body_radius_m": .23, "headroom_test_m": 1.95, "max_adjacent_rise_m": .23,
                "status": "saved_model_walk_review"}

    plans = [
        plan("axis_west", "中轴西道至北湖", axis, None, [], center_path),
        plan("library_west", "图书馆西侧引道至上平台", west_library, "000288",
             ["W-APPROACH", "W-STAIR", "W-LANDING"], r08_control_path),
        plan("lqt_east", "梁銶琚堂东门校道至门前平台",
             [[-13.5, -209.5, 17.15], *[contact(HALL, name) for name in
                ("east_beyond_foot", "east_tread", "east_before_threshold")]],
             "000135", ["site.east.cut_stone_forecourt", "site.east.wide_steps"], HALL),
        plan("life_east", "生命科学楼1号楼东侧引道至门廊",
             [life_xy(82., 53., 15.05), *by_path["outdoor_east_to_124_public_hall"][:15]], "000284",
             ["SITE.EAST_APPROACH", "SITE.EAST_FRONT_CROSS", "SITE.E_ENTRY_TREADS", "ENTRY.E_STONE_PORCH"],
             LIFE / "model.json"),
        plan("life_north", "生命科学楼1号楼北侧引道至门廊",
             [life_xy(29.5, 96., 14.68), life_xy(37.2, 96.25, 14.81),
              *by_path["outdoor_north_to_ground_stair"][4:15]], "000284",
             ["SITE.NORTH_APPROACH", "SITE.NORTH_FRONT_CROSS", "SITE.N_ENTRY_TREADS", "ENTRY.N_STONE_PORCH"],
             LIFE / "model.json"),
        plan("teaching_east", "第一教学楼东侧铺地至门前平台",
             [[198.9, 247.52, 16.47], [196.86, 247.90, 16.5], [194.8, 248.28, 16.54],
              contact(TEACHING, "east_landing")], "000291",
             ["continuous_stone_paving_at_both_stair_toes", "east_gate_stone_risers_and_bearing_landing",
              "east_gate_stone_drip_and_riser_joints"], TEACHING),
        plan("philosophy", "哲学楼从庭前引道至入口台阶",
             [[163.2, -350.2, 15.48], *[contact(PHILOSOPHY, f"site-check-{i}") for i in range(1,5)]],
             "000071", ["forecourt-stone-paving-and-drained-joints", "approach-path-to-the-main-door",
                        "courtyard-broad-stone-treads-and-landing"], PHILOSOPHY),
    ]
    write(ROOT / "步行路线.json", plans)
    build_spine(west_library)
    views = []
    # These cameras follow the original walk axis at normal eye height for visual regression.
    spots = [0, len(axis)//4, len(axis)//2, 3*len(axis)//4, len(axis)-10]
    for n, index in enumerate(spots, 1):
        p, ahead = axis[index], axis[min(index + 7, len(axis)-1)]
        if hypot(ahead[0]-p[0], ahead[1]-p[1]) < 1.:
            raise ValueError("中轴近景机位重合")
        name = f"步行{n:02d}_中轴西道"
        views.append({"id": name, "camera": [name,[*p[:2],p[2]+1.65], [*ahead[:2],ahead[2]+1.38], None,34.],
                      "bounds": [p[0]-70,p[1]-30,p[0]+100,p[1]+118], "size":[1180,755]})
    write(ROOT / "路线机位.json", views)


if __name__ == "__main__":
    main()
