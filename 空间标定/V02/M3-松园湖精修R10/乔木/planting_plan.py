"""Register candidate vegetation on the R09 saved surfaces in V01 coordinates."""

import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
from math import cos, hypot, radians, sin, tau
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon, box, shape
from shapely.ops import nearest_points, unary_union

from surface import Ground, load_court


HERE = Path(__file__).resolve().parent
R09 = HERE.parents[1] / "M3-核心区步行接合R09"
V02 = R09.parent
INDEX = R09 / "冻结空间索引.json"
GROUND = R09 / "接地网格/精修后连续地表.npz"
PALETTE = R09 / "R09接地措施.json.gz"
OLD_POINTS = R09 / "树冠试配点位与来源.json"
R04 = V02 / "M3-全校园环境精修/精修几何指标.json"
ALUMNI = V02 / "全校高精度白模/批次20/000274_校友之家/model.json"
COURT = HERE / "court_support.json"
GARDEN_SITE = HERE.parent / "园林/构件与坐标.json"
PAVILION_SOIL = "R10.GARDEN.pavilion.planter.soil"
DOMAIN = (184.0, 295.0, 465.0, 414.0)
PLANTING_CODES = {0, 10, 13, 31, 46, 52, 99, 120, 130, 142}


# x, y, form, height, two crown radii, diameter at breast height, lean bearing, lean,
# geometry feature flag, evidence identifiers and placement note.
PLANTINGS = {
    "SW": [
        (234.5, 339.6, "fig", 13.8, 6.4, 5.9, 1.07, 16, .84, True, "P01 P03 P06", "弧翼西南转角旁宽冠层，避免南大阶正面轴线"),
        (242.9, 334.0, "camphor", 14.7, 5.4, 4.7, .62, 67, .64, True, "P01 P03 P06", "湖翼南岸层次较高的宽叶轮廓"),
        (245.6, 327.3, "fan", 8.2, 2.33, 2.03, .25, 31, .24, True, "P01 P06", "湖东向西图左岸所见扇叶群之一，树位按冠群估算"),
        (250.5, 328.3, "fig", 15.2, 6.15, 5.13, .87, 24, 1.05, True, "P01 P03 P06", "西南岸开张冠层，冠幅覆盖树脚前侧"),
        (254.1, 320.1, "fan", 7.6, 2.07, 1.96, .21, 342, -.18, False, "P01 P06", "临湖扇叶群次冠，植于路北"),
        (260.4, 323.0, "camphor", 13.4, 5.0, 4.1, .61, 21, .45, False, "P01 P03 P06", "南岸层次较高的阔叶盖群"),
        (265.9, 321.3, "fig", 12.9, 5.2, 4.2, .70, 55, .58, False, "P01 P03 P06", "连贯冠层有低处分叉与层间空隙"),
        (271.3, 322.1, "fan", 8.1, 2.26, 1.97, .21, 177, .27, False, "P01 P06", "南岸零散窄干扇叶轮廓，夹于宽冠之间"),
        (277.8, 322.3, "open", 10.1, 4.4, 3.35, .41, 123, .77, False, "P01 P03 P06", "南岸保留疏枝轮廓的低一层树冠"),
        (284.2, 324.4, "camphor", 11.8, 4.2, 4.16, .53, 74, .91, False, "P01 P03 P06", "亭南方林缘，入口向南留通道"),
        (299.9, 325.8, "fig", 13.3, 4.9, 4.3, .69, 223, .83, True, "P01 P03 P06", "亭东南成荫大树，保留径路与亭间距离"),
        (304.5, 329.1, "open", 10.0, 3.13, 3.54, .33, 41, .57, False, "P01 P03 P06", "亭东侧林缘浅色疏冠"),
        (240.5, 343.7, "small", 4.0, 1.85, 1.57, .17, 58, .25, False, "P01 P06", "外阶转向弧翼处林下小乔"),
        (241.7, 331.4, "small", 4.6, 1.73, 1.98, .20, 66, .31, False, "P01 P06", "西南岸成熟树下的第二层"),
        (252.4, 323.1, "hedge", 1.12, .70, .75, .044, 206, .02, False, "P01 P06", "岸内缘低木本小群"),
        (259.2, 326.1, "hedge", .98, .60, .63, .036, 10, .01, False, "P01 P06", "靠南岸林下木本"),
    ],
    "NB": [
        (250.4, 396.1, "fig", 11.5, 4.65, 4.76, .71, 11, .68, True, "P01 P03 P06", "北岸湖廊后宽叶遮荫，离开东北折梯"),
        (258.7, 399.4, "fan", 8.0, 1.94, 2.09, .23, 154, .24, True, "P01 P03 P06", "北岸栏后可辨扇叶"),
        (263.7, 400.0, "camphor", 10.2, 4.26, 3.96, .49, 327, .48, False, "P01 P03 P06", "北岸树带间的浅绿色宽叶冠"),
        (270.5, 402.0, "fan", 9.2, 2.27, 2.05, .26, 208, .25, True, "P01 P03 P06", "北岸扇叶轮廓第二亚组"),
        (277.7, 399.6, "fig", 12.1, 5.40, 4.8, .78, 207, .81, True, "P01 P03 P06", "北岸隔护栏后的不对称宽冠"),
        (285.6, 398.8, "open", 10.6, 4.43, 3.86, .42, 195, .67, False, "P01 P03 P06", "向湖的偏斜较疏冠，中部有可透空隙"),
        (290.2, 391.5, "small", 6.3, 2.93, 2.52, .25, 189, .42, False, "P01 P03 P06", "岸后低树阶，避让步道"),
        (297.5, 397.6, "camphor", 12.6, 4.9, 4.2, .59, 306, .93, False, "P03 P06", "北岸后排大冠层"),
        (303.2, 391.1, "fig", 13.0, 5.07, 4.54, .72, 247, .72, False, "P03 P06", "北岸树带向校友之家过渡"),
        (254.9, 405.5, "hedge", 1.30, .80, .72, .041, 115, .05, False, "P01 P06", "湖后带林下木本"),
        (282.5, 395.9, "small", 5.9, 2.46, 2.0, .25, 164, .36, False, "P01 P06", "岸边较低冠层 "),
    ],
    "EB": [
        (303.8, 383.2, "camphor", 13.8, 5.8, 5.0, .65, 240, .85, False, "P01 P03 P06", "东岸北段连续冠层"),
        (310.3, 388.8, "smooth", 13.9, 5.08, 4.21, .52, 227, 1.01, False, "P03 P06", "东岸黄绿宽冠的高层"),
        (315.6, 382.5, "fig", 14.5, 6.10, 4.8, .78, 203, 1.13, True, "P03 P06", "湖东岸树群中后排高大阔叶大冠"),
        (310.7, 375.6, "fan", 8.3, 2.09, 2.26, .22, 247, .21, False, "P01 P03 P06", "从湖边仍可辨的扇叶点景"),
        (316.3, 372.9, "camphor", 14.9, 5.7, 4.86, .67, 192, .87, False, "P01 P03 P06", "东岸林带高树，树下留通视"),
        (322.7, 376.6, "fig", 14.0, 5.3, 5.1, .80, 17, .80, False, "P03 P06", "从湖岸过渡到同舟轩树荫"),
        (316.5, 364.5, "fig", 13.1, 5.2, 4.36, .64, 188, 1.02, True, "P01 P03 P06", "东岸较宽侧偏冠，侧枝向湖 "),
        (324.1, 365.5, "open", 10.6, 4.1, 3.9, .42, 315, .70, False, "P03 P06", "湖岸与校友之家之间的疏展枝形"),
        (314.5, 356.8, "small", 6.0, 2.59, 2.38, .20, 225, .35, False, "P03 P06", "东岸南端树冠低冠层"),
        (324.0, 355.2, "camphor", 11.3, 4.34, 4.5, .51, 153, .66, False, "P03 P06", "东岸背水林带至北广场过渡"),
        (319.4, 348.4, "open", 8.6, 3.86, 3.12, .32, 220, .67, False, "P03 P06", "东南湖岸较疏小树，避开松涛园入口"),
        (313.9, 343.5, "small", 5.7, 2.47, 2.33, .17, 208, .55, False, "P03 P06", "近亭东岸坡后低冠"),
        (312.0, 368.0, "hedge", 1.37, .82, .75, .047, 224, .03, False, "P01 P06", "东岸一簇遮掩护栏外侧"),
        (314.8, 381.6, "hedge", 1.18, .73, .71, .044, 25, .02, False, "P01 P06", "岸上树间低木本"),
    ],
    "AH": [
        (331.8, 375.4, "fig", 13.4, 4.0, 5.05, .74, 200, .74, True, "P03 P04 P06", "同舟轩西门左侧照片显露有粗叉的阴影树，留车道至木台中轴"),
        (335.6, 365.8, "fig", 12.3, 3.46, 4.5, .61, 259, 1.05, True, "P03 P04 P06", "西门右侧粗深干，向建筑外倾，近檐羽叶提高"),
        (338.4, 380.8, "smooth", 13.1, 3.65, 4.55, .56, 34, 1.18, True, "P03 P04 P06", "北向实照右前景浅皮斜干，向北侧草地开展"),
        (355.7, 366.6, "smooth", 14.8, 4.4, 3.8, .64, 323, 1.09, True, "P03 P04 P06", "南照片右端厚主干与侧冠，靠外侧留柱廊入口"),
        (357.4, 379.9, "open", 10.2, 4.5, 3.05, .37, 23, .68, False, "P03 P04 P06", "东向背后见疏枝浅色冠，稳定间隔"),
        (351.2, 387.5, "open", 8.2, 3.82, 3.52, .27, 134, .40, False, "P03 P04 P06", "北草坪留开阔，独株树为航拍可见冠团"),
        (345.1, 389.8, "camphor", 11.3, 4.5, 4.0, .47, 22, .44, False, "P03 P04 P06", "草坪远侧成熟树，组团相隔"),
        (360.9, 388.9, "small", 5.4, 2.32, 2.19, .21, 82, .16, False, "P03 P04 P06", "照片见小植株仅可确认场地区，位置推定"),
        (354.5, 379.3, "hedge", .93, .66, .56, .040, 148, .02, False, "P04", "东侧体量旁短修剪灌木"),
    ],
    "ST": [
        (372.6, 388.9, "tiered", 8.4, 3.24, 2.8, .27, 348, .39, True, "P03 P05 P06", "松涛园至体育馆之间的西侧绿边，保留主要活动广场"),
        (383.4, 393.0, "tiered", 6.9, 2.58, 2.55, .23, 313, .46, True, "P03 P05", "广场外缘可见细干和散生疏层叶"),
        (407.8, 392.2, "open", 6.8, 2.57, 2.81, .22, 62, .31, True, "P03 P05", "北门朝向开敞，两栋之间的树在绿边"),
        (437.0, 389.5, "tiered", 7.4, 2.32, 2.51, .24, 145, .35, True, "P03 P05", "靠东北绿边的小行道树，广场通路不植"),
        (459.5, 389.5, "open", 7.8, 3.10, 2.75, .28, 143, .32, False, "P03 P05", "东段步道之间树形推定，东面留出横越校路"),
        (349.1, 337.5, "small", 5.3, 2.18, 1.82, .19, 188, .29, False, "P03 P05 P06", "松涛园西侧树带渐细，避北门与建筑外墙"),
        (350.2, 327.0, "open", 7.3, 2.89, 2.48, .29, 207, .52, False, "P03 P05 P06", "西南缘疏冠，退主墙"),
        (359.6, 359.1, "small", 5.5, 2.28, 2.02, .16, 178, .30, False, "P03 P05 P06", "西侧草地内小冠；根据 R10 车行净宽将最初的 (364.8,356.0) 候选改至较宽的绿带"),
    ],
    "FR": [
        (192.3, 409.3, "camphor", 15.1, 5.14, 4.40, .68, 84, .63, False, "P03 P06 R09", "北界既有林缘补全"),
        (205.4, 408.7, "open", 11.8, 3.96, 4.08, .45, 30, .56, False, "P03 P06 R09", "北界树群补全"),
        (223.7, 405.3, "camphor", 10.2, 3.4, 3.7, .42, 20, .50, False, "P03 P06", "善思堂北侧后景冠层"),
        (235.2, 408.5, "tiered", 9.3, 3.60, 3.52, .34, 105, .44, False, "P03 P06", "北缘透树冠，不盖东北外步阶"),
        (197.7, 301.3, "fig", 12.4, 5.27, 4.92, .67, 273, .60, False, "P06 R09", "南界松园路外林缘"),
        (208.8, 300.5, "open", 10.9, 4.10, 3.75, .42, 57, .62, False, "P06 R09", "南界林缘侧枝"),
        (219.0, 311.8, "small", 6.8, 2.93, 2.72, .24, 67, .66, False, "P03 P06 R09", "松园路南侧半散点小树"),
        (226.4, 298.2, "camphor", 11.9, 4.36, 4.03, .49, 207, .65, False, "P06 R09", "南界后景连贯树带"),
        (235.1, 301.6, "fig", 14.4, 5.24, 5.17, .66, 215, .71, False, "P06 R09", "南界冠幅较宽候选"),
        (243.2, 305.7, "camphor", 13.8, 5.28, 4.85, .68, 122, .82, False, "P06 R09", "松园路南侧的较深绿冠段"),
        (253.9, 300.2, "fig", 15.3, 5.78, 4.94, .76, 177, .72, False, "P06 R09", "南界林带"),
        (263.5, 304.7, "open", 11.5, 4.2, 4.02, .49, 310, .66, False, "P06 R09", "松园路旁树枝通透"),
        (274.3, 299.0, "camphor", 10.2, 3.75, 3.7, .41, 79, .59, False, "P06 R09", "南界相邻冠层候选"),
        (286.2, 302.8, "open", 9.4, 3.47, 3.45, .36, 225, .43, False, "P06 R09", "道路南侧分散树冠"),
        (298.7, 299.7, "camphor", 10.8, 4.28, 3.91, .47, 218, .56, False, "P06 R09", "远离湖面的南界候选"),
        (309.9, 298.2, "camphor", 11.1, 4.11, 3.86, .45, 34, .51, False, "P06 R09", "南界候选冠层"),
        (323.7, 307.8, "open", 8.9, 3.48, 3.29, .37, 40, .43, False, "P06 R09", "松园路东北转弯外侧"),
    ],
    "CT": [
        (215.40, 380.30, "fan", 6.06, 1.82, 1.66, .185, 69, .30, True, "P02 B386", "院照左右扇叶中的左一株，扇叶裂纹与枯裙单建"),
        (218.93, 381.01, "fan", 6.85, 2.03, 1.86, .235, 22, .12, True, "P02 B386", "院照中略高的右株，按对应条形土床独立落位"),
        (210.33, 377.35, "small", 4.04, 1.40, 1.42, .121, 177, .22, True, "P02 B386", "照片左侧细干分层阔叶，目测植于内侧边缘"),
        (225.38, 382.42, "small", 2.64, 1.18, 1.21, .083, 72, .14, True, "P02 B386", "棕榈右方混植草地的低层木本，占原种植床"),
        (208.87, 376.25, "dark_hedge", .58, .37, .31, .039, 211, .014, False, "P02 B386", "内院深色修剪小叶木本"),
        (212.06, 377.45, "hedge", .69, .40, .40, .040, 97, .020, False, "P02 B386", "廊道内侧修剪小叶树"),
        (214.40, 379.43, "dark_hedge", .64, .35, .38, .038, 65, .025, False, "P02 B386", "内院深色修剪小叶木本"),
        (216.96, 381.34, "dark_hedge", .70, .40, .43, .041, 305, .025, False, "P02 B386", "棕榈远侧修剪灌木"),
        (223.63, 381.66, "hedge", .80, .47, .37, .049, 8, .025, False, "P02 B386", "内院拐角右侧低木本"),
        (227.21, 383.02, "dark_hedge", .73, .41, .41, .050, 193, .020, False, "P02 B386", "床边散植修剪木本"),
        (230.15, 382.64, "hedge", .91, .51, .48, .051, 28, .020, False, "P02 B386", "内院右端床面木本"),
    ],
    "SE": [
        (205.0, 346.9, "fig", 12.1, 5.22, 4.38, .77, 273, .88, True, "P06 P07",
         "照片左侧的成熟遮阴树，与两栋之间的侧路及南阶脚保留间距"),
        (225.2, 347.5, "small", 3.6, 1.52, 1.47, .124, 8, .19, True, "P06 P07",
         "照片右侧阶脚旁低圆冠在可用种植地上近似对位"),
    ],
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as handle:
        return sha256(handle.read()).hexdigest()



def court_ground():
    court, data = load_court(COURT)
    beds = [unary_union([Polygon([row["vertices"][i][:2] for i in f]) for f in row["top_triangles"]])
            for row in data]
    return court, [r["name"] for r in data], beds


def clearances():
    index = read(INDEX)
    boundary = box(*DOMAIN)
    roofs = [shape(item["shape"]) for item in index["mass_outlines"] if not item["part_id"].endswith("000274")]
    roofs.append(Polygon(read(ALUMNI)["display_dimensions_and_plan"]["world_eave_projection"]))
    build = unary_union([v for v in roofs if v.intersects(boundary)])
    wet = shape(next(x["water_outline_display"] for x in read(R04)["lakes"] if x["id"] == "way/300957326"))
    original_water = shape(next(x["geometry_local"] for x in index["water"] if x["osm_id"] == "way/300957326"))
    track = {
        "386 主阶": LineString([(211.0, 328.8), (213.50, 340.15), (216.05, 354.91)]).buffer(3.5),
        "386 北侧梯脚": LineString([(213.4, 397.3), (239.6, 399.3), (244.3, 394.3)]).buffer(1.15),
        "371 西门": LineString([(327.55, 367.51), (336.24, 370.87)]).buffer(1.55),
        "371 南廊": LineString([(351.1, 364.8), (349.2, 361.4)]).buffer(1.36),
        "371 北门": LineString([(350.3, 380.72), (351.9, 384.0)]).buffer(1.32),
        "359 北门与广场": box(394.5, 367.5, 409.5, 389.0),
        "望湖亭与接入": box(286.15, 333.7, 298.9, 345.2),
        "体育馆南侧路中": LineString([(367.0, 385.9), (385.0, 389.5), (464.7, 385.0)]).buffer(1.05),
    }
    selected = {"way/301016548", "way/301016530", "way/301016520", "way/1001934876"}
    for entry in index["roads"]:
        if entry["osm_id"] in selected:
            track[entry["osm_id"]] = shape(entry["geometry_local"]).buffer(.7)
    return boundary, build, wet, original_water, unary_union(list(track.values()))


def exact_pavilion_hedges():
    for degree in (21, 31, 41, 51, 91, 101, 111, 118):
        a = radians(degree)
        x, y = 291.52 + 3.65 * cos(a), 339.96 + 3.65 * sin(a)
        yield (x, y, "hedge", .46 + .018 * sin(a * 3), .263, .270, .032, degree, 0, True,
               "P01 R10G", f"亭花池弧绿篱，种植槽中线角 {degree} 度")


def candidate_offsets(budget):
    yield (0, 0)
    for i in range(1, int(budget / .20) + 1):
        r = .20 * i
        for j in range(24):
            a = tau * (j + i * .51) / 24
            yield (r * cos(a), r * sin(a))


def plan(outfile):
    field = Ground.load(GROUND, DOMAIN)
    court, bed_names, beds = court_ground()
    boundary, build, wet, shore, ways = clearances()
    alumni_roof = Polygon(read(ALUMNI)["display_dimensions_and_plan"]["world_eave_projection"])
    garden = read(GARDEN_SITE)
    pavilion = next(p for p in garden["components"] if p["component_id"] == PAVILION_SOIL)
    planter_soil_top = pavilion["bounds_m"][1][2]
    route_lines = [(r["id"], LineString(r["centerline_xy_m"]), r["clear_width_m"] / 2) for r in garden["footpaths"]]
    route_masks = [line.buffer(half + (.95 if id_ == "access_road" else .12))
                   for id_, line, half in route_lines]
    ways = unary_union([ways, *route_masks])
    with gzip.open(PALETTE, "rt", encoding="utf-8") as stream:
        mat_names = [item["name"] for item in json.load(stream)["palette"]]
    plants = []
    rejected = []
    for zone, entries in [*PLANTINGS.items(), ("PH", list(exact_pavilion_hedges()))]:
        for i, (ax, ay, kind, height, rx, ry, dbh, azimuth, lean, feature, clues, note) in enumerate(entries, 1):
            id_ = f"R10-T-{zone}-{i:02d}"
            stem_reserve = (max(.12, dbh * .77) if kind == "fan" else max(.16, dbh * 1.26))
            glyph = "R10-TREES/" + zone
            last_reason = ""
            pool = candidate_offsets(1.6 if zone == "CT" else (0 if zone == "PH" else 3.08))
            for dx, dy in pool:
                x, y = ax + dx, ay + dy
                if zone == "PH":
                    z, material, index_code = planter_soil_top, PAVILION_SOIL, None
                    break
                here = Point(x, y)
                if zone == "CT":
                    hit = court.sample(x, y)
                    if hit is None or beds[hit[1]].boundary.distance(here) < stem_reserve:
                        last_reason = "court bed edge or path"
                        continue
                    z, index_code = hit
                    material = bed_names[index_code]
                else:
                    if not boundary.covers(here) or build.distance(here) < max(1.32, stem_reserve):
                        last_reason = "building projection"
                        continue
                    if min(wet.distance(here), shore.distance(here)) < max(1.0, stem_reserve):
                        last_reason = "shoreline or water"
                        continue
                    if ways.distance(here) < stem_reserve:
                        last_reason = "entry or path corridor"
                        continue
                    hit = field.sample(x, y)
                    if hit is None or hit[1] not in PLANTING_CODES:
                        last_reason = f"non-planting material {hit}"
                        continue
                    if hit[1] == 142 and (hit[0] <= 8.88 or shore.distance(here) < 2.0):
                        last_reason = "shallow shore bench"
                        continue
                    z, index_code = hit
                    material = mat_names[index_code]
                close = [hypot(x - p["xy_z_m"][0], y - p["xy_z_m"][1]) for p in plants
                         if zone == p["zone"] and min(p["height_m"], height) > 2.0]
                if close and min(close) < (1.62 if zone == "CT" else 2.70):
                    last_reason = "another tree footprint"
                    continue
                break
            else:
                rejected.append({"id": id_, "candidate_xy_m": [ax, ay], "reason": last_reason})
                continue
            record = {
                "id": id_, "entity_id": id_, "part_id": glyph, "geometry_revision": "R10-TREE-R02",
                "zone": zone, "form": kind, "seed": 71921 + (len(plants) + 7) * 5147,
                "xy_z_m": [round(v, 5) for v in (x, y, z)],
                "candidate_xy_m": [round(v, 5) for v in (ax, ay)],
                "shift_from_candidate_m": round(hypot(x - ax, y - ay), 3),
                "height_m": height, "crown_radii_m": [rx, ry], "dbh_m": dbh,
                "lean_bearing_deg": azimuth, "lean_m": lean, "feature": feature,
                "position_status": "photo_estimated" if feature and zone not in ("PH", "ST") else "inferred",
                "size_status": "photo_estimated" if feature and zone != "PH" else "inferred",
                "species_status": "inferred", "sources": clues.split(), "note": note,
                "support": {"kind": "R10_pavilion" if zone == "PH" else ("R09_court_bed" if zone == "CT" else "R09_surface"),
                            "code": index_code, "material_or_component": material, "z_display_m": round(z, 5)}
            }
            if zone not in ("CT", "PH") and kind != "fan" and build.distance(here) < max(rx, ry) + abs(lean) + 1.2:
                wall = nearest_points(build, here)[0]
                distance = wall.distance(here)
                low_roof = alumni_roof.boundary.distance(wall) < .03
                record["crown_wall_clearance"] = {
                    "away_from_wall": [(x - wall.x) / distance, (y - wall.y) / distance],
                    "distance_to_projection_m": round(distance, 5),
                    "canopy_overhang_allowed_above_display_m": 15.3 if low_roof else 34.50,
                }
            plants.append(record)
    old = []
    for p in read(OLD_POINTS)["points"]:
        a, b, z = p["xy_z_m"]
        q = Point(a, b)
        if not boundary.covers(q):
            continue
        nearest = min([c for c in plants if c["height_m"] > 3 and c["zone"] != "CT"],
                      key=lambda c: hypot(c["xy_z_m"][0] - a, c["xy_z_m"][1] - b))
        distance = hypot(nearest["xy_z_m"][0] - a, nearest["xy_z_m"][1] - b)
        old.append({"id": p["id"], "xy_z_m": [a, b, z], "action": "hide_R09_in_R10",
                    "near_R10_cover_id": nearest["id"] if distance <= 8 else None,
                    "nearest_R10_root_distance_m": round(distance, 3),
                    "source_role": "canopy height, not trunk registration"})
    route_report = []
    for route, line, half in route_lines:
        distance, id_ = min((line.distance(Point(p["xy_z_m"][:2])) - half - p["dbh_m"] * .80, p["id"])
                            for p in plants)
        route_report.append({"route_id": route, "nearest_stem": id_, "stem_clearance_to_route_edge_m": round(distance, 4)})
    info = {"collection": "R10_Trees", "bounds_xyxy_m": list(DOMAIN), "horizontal_crs": "EPSG:32649",
            "axes": "V01 +X east +Y north +Z up", "vertical_display_reference": "EGM2008", "metres_per_blender_unit": 1,
            "input_fingerprints": {str(p.relative_to(V02)): digest(p) for p in (INDEX, GROUND, PALETTE, OLD_POINTS, R04, ALUMNI, COURT, GARDEN_SITE)},
            "plants": plants, "retired_trial_points": old, "rejected_candidates": rejected,
            "route_root_clearance": route_report,
            "summary": {"total": len(plants), "by_zone": dict(Counter(p["zone"] for p in plants)),
                        "by_form": dict(Counter(p["form"] for p in plants)), "old_trial_points_hidden": len(old)}}
    outfile.write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(info["summary"])
    print("Rejected:", rejected)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, default=HERE / "placement.json")
    plan(cli.parse_args().output)
