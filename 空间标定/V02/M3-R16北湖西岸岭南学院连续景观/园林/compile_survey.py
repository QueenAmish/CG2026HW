"""Write and check landscape evidence for R16 in V01 local XY metres."""

from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path

import shapely
from shapely.geometry import LineString, Point, Polygon, mapping, shape


HERE = Path(__file__).resolve().parent
R16 = HERE.parent
V02 = R16.parent
R09 = V02 / "M3-核心区步行接合R09"
AERIAL = V02 / "M3-北湖西侧岭南学院R16/工作/航片取证/R16航片证据.json"
ROADS = R16 / "道路/道路原地表与冻结路网断面.json"
FROZEN = R09 / "冻结空间索引.json"
CHM = R09 / "树冠试配点位与来源.json"
CAD = V02 / "全校高精度白模/批次06/000037_丰盛堂/证据校准.json"
LAKE = V02 / "M3-R15.2北湖岸线与草地精修/场地数据/北湖岸线版本.geojson"

ORIGIN = [734809.8384190148, 2556389.1946327644]
SCOPE = Polygon([(-45,381),(-47,481),(60,502),(103,514),(133,501),(158,464),
                 (158,373),(145,332),(88,337),(33,337),(-12,354)])
COORDINATES = {"name": "V01 local XY", "parent_crs": "EPSG:32649", "origin_E_N_m": ORIGIN,
               "axes": ["east X", "north Y"], "unit": "m", "vertical_display": "EGM2008 H0=0",
               "format_note": "工程约定的局部米制 GeoJSON。加原点得到 UTM E/N；各特征仅有 XY。"}
PARTS = {"ST": "000010", "JT": "000011", "FS": "000037", "LN": "000038"}
REVISION = "R16-LANDSCAPE-EVIDENCE-01"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(filename, data):
    (HERE / filename).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                                encoding="utf-8")


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def source(title, url, when, view, observation, limits, *files):
    return {"title": title, "url": url, "when": when, "view": view, "observation": observation,
            "limits": limits, "private_assets": files}


CAD_URL = next(r["url"] for r in read(CAD.parent / "evidence.json")["records"] if r["id"] == "FS-04")
EVIDENCE = {
    "AIR": source("Esri World Imagery Z19", "https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9",
                  "原始拍摄时间未标，沿用旧 R16 航片", "V01 正射，格网北向上",
                  "四栋屋面及几何锚、道路开敞段、冠缘、草地开口。图上读数按约 0.28 m 原像素，正视影像格网 0.25 m。",
                  "树冠、阴影和高屋面视差均可掩盖地面。冠心仅作平面候选。"),
    "CAD21": source("总务部 2021 逸仙路西侧围蔽方案第 1 页 CAD 底图", CAD_URL,
                    "2021-11 分享，底图测绘期未标", "CAD 原图视向经 586 四角转换至 V01 北上",
                    "丰盛堂东前场、两馆间三条路、院岛轮廓、伍沾德堂东门侧曲线床、岭南堂两口及南侧轴线均清楚。",
                    "旧底图 586 四角配准 RMSE 0.73 m，583 独立轮廓 RMSE 8.01 m。方向和邻接可靠性高于点位，现状边缘另以航片与实拍参照。",
                    "FS-CAD-2021.pdf"),
    "MAP25": source("管理学院善衡堂步行指引，第 1 页", "https://mpacc.sysu.edu.cn/uploads/202509/11/1757570208897431.pdf#page=1",
                    "2025-09", "从北门入校的平面导览",
                    "核对北门、学人馆、北湖、两伍馆、丰盛堂及岭南堂的相对位置。",
                    "示意导览的图名有错别字，尺寸取其他来源。", "MAP-2025.pdf"),
    "IDENT": source("校园网覆盖及楼号", "https://inc.sysu.edu.cn/article/481", "2021 发布，后续可更新",
                    "校方清单", "576 伍舜德图书馆、577 岭南堂及 583 丰盛堂的名称和楼号可核。",
                    "586 另由楼堂照片和生命科学学院转总务清单对齐。"),
    "JT-ID": source("总务处楼栋通知", "https://lifesciences.sysu.edu.cn/zh-hans/article/2828", "2018-09",
                    "校方清单", "南校园 586 岭南行政中心与 576 伍舜德图书馆分列。", "仅用于身份。"),
    "COLLEGE": source("杨竞初学长：无私奉献爱岭南的一生", "https://lingnan.sysu.edu.cn/node/3224",
                      "2025 发布，楼堂照未标拍摄年月", "伍沾德堂东斜向，伍舜德图书馆东向，岭南堂北向",
                      "三个独立带题注的楼堂，东门分别有伍氏题字。超泉题注照片中，右后方是伍舜德图书馆东门，前缘有低花灌，后岸见高干羽状棕榈。",
                      "立面与绿化历史参照，根位和照片具体年不能反读。",
                      "ST-college.png", "JT-college.png", "LN-college.png", "LN-fountain.png"),
    "ST13": source("教育基金会伍舜德图书馆照片", "https://edf-edaao.sysu.edu.cn/article/631",
                   "2013 发布，拍摄时间未标", "自格网东方往西",
                   "伍舜德馆题字、完整东石阶、左右低砖石花槽和成片矮灌、上方两侧乔木阴影；南侧近处可见粗干。",
                   "相片没有西、南、北三面树脚；植物种、槽精确尺寸待核。", "ST-fund.jpg"),
    "JT26": source("岭南衡怡纪念中学访校东门留影", "https://www.lhymss.edu.hk/2026/05/29/20260430/",
                   "活动 2026-04-30，2026-05-29 发布", "自东向西面对 586 东门近拍",
                   "门匾 J. T. Wu Hall—Lingnan Administration Centre、大台阶和阶下方砖，窗外可见羽状小棕榈。",
                   "合影让花槽和横向铺地外缘不可量。", "JT-2026.jpg"),
    "WU15": source("南方日报 伍沾德访谈", "https://www.sysu.edu.cn/news/info/2171/576111.htm", "2015-05-14",
                   "两馆所在中轴北区的文字记录", "两伍馆相邻，周围是成熟高树。", "没有单株树种与株位。"),
    "FS05": source("化学院丰盛堂东南斜照", "https://ce.sysu.edu.cn/zh-hans/article/821",
                   "2018 页面，文件名 2005-08-24，拍摄未独立证实", "自东南往西北",
                   "丰盛堂南圆端、侧边石铺、低栏、低灌与旁侧展冠树，前场与屋脚有分界。",
                   "旧照片，地表种植细目近况待核。", "FS-2005.jpg"),
    "FS16": source("化学学院丰盛堂疏散演练", "https://ce.sysu.edu.cn/zh-hans/article/4041",
                   "2016-12-19 活动，2016-12-20 发布", "同组合左图从丰盛堂阶前往东或东北，右图从东南看丰盛堂",
                   "广场可供大量人员集结，灰石硬地和大弧阶开放。东对面伍沾德堂转角前有纵深大乔木及低灌。",
                   "群体遮住大面积铺面交接，浅读树荫有冠间搭接。", "FS-2016-a.jpg", "FS-2016-b.jpg"),
    "FS21NW": source("总务部丰盛堂 C 座改造施工公告", "https://zwc.sysu.edu.cn/article/382", "2021-07-05",
                     "丰盛堂 C 座西北", "施工范围包括西北角绿化地和车行道。", "公告作为年代分界，完工种植清单与范围未得。",
                     "FS-2021-renovation.html"),
    "LN17N": source("岭南学院校友活动北门合影", "https://lingnan.sysu.edu.cn/alumni/article/118",
                    "2017-07-08", "明确在岭南堂北门，视向南", "为中央大阶、双狮侧和北向幕墙提供独立方位证据。",
                    "照片中的活动人群遮视。"),
    "LN23N": source("岭南学院北门石狮近景", "https://lingnan.sysu.edu.cn/article/2580", "2023-12",
                    "北门外斜向，门楣、成对石狮与转角相符", "阶边矮石围合，贴边修剪小叶灌木，阴面仍能见地面。",
                    "只约束前沿构造与低层形态。", "LN-2023.jpg"),
    "LN24N": source("广州日报新花城校庆图集岭南堂", "https://huacheng.gz-cmc.com/pages/2024/11/11/SF12901525cb9b97328aef476aa1aafc.html",
                    "2024-11-11 发布", "自北向南，学人馆方向楼影反射，中央高阶与 2017 校友图一致",
                    "北庭开敞硬地、石阶石狮，两侧低篱和高木，门前保持通透。",
                    "图无两侧完整路缘，不从影像反射定位真实树脚。", "LN-2024.jpg"),
    "LN16": source("FERM 会议交通页岭南堂及喷泉", "https://pages.stat.wisc.edu/~zjz/FERM2016/transportation.html",
                   "2016 页面，照片原始拍摄未标", "隔喷泉池对建筑；依据南侧底图与轴线新闻推定自南向北",
                   "蓝色池缘前后低花灌、两翼高干羽状棕榈及低羽叶形灌，建筑门在背景。",
                   "旧图角度与台阶遮挡使南北不能仅凭门楣区分。最终株位和现水况用其他证据。", "LN-2016.jpg"),
    "FOUNTAIN15": source("校新闻网南校园轴线与岭南堂前喷水池", "https://www.sysu.edu.cn/news/info/2171/564251.htm",
                         "2015-12-14", "文字从怀士堂经惺亭及喷泉往北湖",
                         "建立喷泉在岭南堂南侧轴线上这一相对关系。", "规划方案所述拆迁未用于现状场地。"),
    "GREEN24": source("总务部中区花坛和北湖周边景观提升", "https://zwc.sysu.edu.cn/article/687", "2024-09-02 发布",
                      "文字指岭南喷泉周边花坛及北湖周边", "确定这两处为景观植物提升范围。",
                      "公布的是开工安排，各床花种及近期高程未在公告给出。", "LANDSCAPE-2024.html"),
    "AXIS22": source("中大校报康乐园逸仙路", "https://xiaobao.sysu.edu.cn/phone/content.aspx?id=4774", "2022-09-30",
                     "中轴东西景观道路与其它片段", "校报记录东西人行花岗岩道路各约 4 m。",
                     "配图的怀士堂和轴线南段不用于移植本片的树位。", "AXIS-2022.html"),
    "NORTH20": source("管理学院北湖向北原照", "https://bus.sysu.edu.cn/sites/default/files/2020-09/North%20Gate.jpg",
                      "校方目录 2020-09，拍摄未标", "北湖南端向北，左侧学人馆，远端北门牌坊",
                      "湖侧多株清干高冠羽状棕榈，底层矮棕榈、低灌和地被，岸缘保持窄线。",
                      "仅北湖西岸衔接使用，路线外株数未精测。", "NORTH-bank.jpg"),
    "R09-CHM": source("R09 保存树冠试配点", None, "R09 工程旧点位", "V01 平面与显示高程",
                      "原字段 provenance 为 canopy_height_reference_not_trunk_registration。",
                      "记录 46 个落在 R16 边界内的旧候选，不当树干现状。"),
    "ROADS": source("R16 冻结路网与保存场地回读", None, "R16 工程", "V01 局部坐标",
                    "冻结路中线、R09 路面码、独占补片与四栋既验接地。", "保存读数是项目工程值。"),
}


def feature(key, label, role, geometry, parts, status, evidence, seen, *, action, **metadata):
    return (geometry, {"component_id": f"R16/LANDSCAPE/{key}", "label": label, "role": role,
                       "near_parts": [f"SYSU-SC-DRAFT-PART-{PARTS[p]}" for p in parts],
                       "status": status, "evidence": list(evidence), "observation": seen,
                       "action": action, **metadata})


def candidate_path(key, label, coords, parts, evidence, seen, width, action="protect_corridor", **metadata):
    return feature(key, label, "path_centerline", LineString(coords), parts, "photo_estimated", evidence,
                   seen, action=action, clear_width_m=width,
                   root_reserve_width_m=round(width+1,1), **metadata)


def paved(key, label, coords, parts, evidence, seen, action="preserve_open", **metadata):
    return feature(key, label, "hardscape_or_open", Polygon(coords), parts, "photo_estimated", evidence,
                   seen, action=action, **metadata)


def planting(key, label, coords, parts, evidence, seen, behavior, *, role="canopy_group", status="photo_estimated", **plan):
    return feature(key, label, role, Polygon(coords), parts, status, evidence, seen,
                   action=behavior, sizes_status="inferred", **plan)


def tree(key, label, xy, part, evidence, seen, form, h, d, spread, **metadata):
    return feature(key, label, "tree_anchor_candidate", Point(xy), part, "photo_estimated", evidence, seen,
                   action="place_candidate", canopy_form=form, height_m=h, crown_diameter_m=d,
                   root_xy_uncertainty_m=spread, sizes_status="inferred", **metadata)


def road_rows():
    inventory = {row["id"]: row for row in read(ROADS)["inventory"]}
    rows = []
    items = [
        ("AXIS-W", "way/300949482/1", "逸仙路西线", "JT ST LN", ("AXIS22", "AIR", "ROADS"), 4.0,
         "保留中轴纵贯。校报宽约 4 m，R09 保存断面中位宽 4.00 m。"),
        ("AXIS-E", "way/300949482/2", "逸仙路东线局部", "LN", ("AXIS22", "CAD21", "ROADS"), 4.0,
         "东线进入与离开项目的两个点为范围裁切，向南北延续。"),
        ("LAKE-W", "way/1554389150/1", "北湖西侧石铺接头", "JT LN", ("AIR", "AXIS22", "ROADS"), 4.0,
         "西中轴在 120.68,487.43 进入原北湖西路；注意学人馆承托和树脚归属。"),
        ("LAKE-S", "way/301319409/1", "北湖南横路", "JT LN", ("AIR", "CAD21", "ROADS"), 3.5,
         "湖岸开口处有独立横路，R16 道路专项的开敞沥青段为 3.2–3.8 m。"),
        ("HOTEL-S-STAIRS", "way/1554492324/1", "学人馆南侧独立阶带", "JT", ("CAD21", "ROADS"), 2.0,
         "阶带斜接北湖西岸纵道。2.0 m 用作现阶段根脚留空参考，保存件净宽与梯面层数另核。"),
        ("HOTEL-S-TURN", "way/1554492325/1", "学人馆南侧服务转角", "JT", ("CAD21", "ROADS"), 3.4,
         "短转角承托由已有场地负责，保持横向服务口与阶带分开。"),
        ("HOTEL-S-SERVICE", "way/1554492326/1", "学人馆南部沿边服务路", "JT", ("CAD21", "AIR", "ROADS"), 3.4,
         "沿北庭旧服务道路的常用窄段约 3.2–3.4 m，场地接边登记保留。"),
        ("LN-N-X", "way/1554041546/1", "岭南堂北侧服务支路", "LN", ("AIR", "CAD21", "ROADS"), 2.4,
         "横跨北门庭前，CAD 以硬地边缘连续连接两侧主轴，常规支路留净宽 2.4 m。"),
        ("LN-S-X", "way/301016470/1", "岭南堂南横接", "LN", ("AIR", "CAD21", "ROADS"), 1.8,
         "东西原横向通行须保持。冻结 X=120 一带与出南门的纵向浅色步道相交。"),
        ("ST-W", "way/301016426/1", "伍舜德图书馆西侧林下路", "FS ST", ("AIR", "CAD21", "ROADS"), 2.0,
         "CAD 可读西沿通路，与丰盛堂东路顺接。R09 仅 16/141 站见常规硬地码 68，其余为泛场地码 41。"),
        ("YARD-N-X", "way/301016431/1", "两伍馆间北横路", "FS JT ST", ("AIR", "CAD21", "ROADS"), 1.8,
         "院中 CAD 连续硬地明确，R09 窄通行样本常规宽 1.8 m。树冠可以盖路，树脚和灌丛移出通道。"),
        ("YARD-S-X", "way/301016452/1", "图书馆北／丰盛堂南圆端横路", "FS ST LN", ("AIR", "CAD21", "ROADS"), 1.8,
         "CAD 实有中轴至北缘边带独立横路。R09 100/115 站为泛场地码 41，硬码集中在中轴末段。"),
        ("YARD-W-SPINE", "way/301016500/1", "丰盛堂东／伍沾德堂西通廊", "FS JT ST", ("AIR", "CAD21", "FS16", "ROADS"), 2.2,
         "东广场背边联伍沾德堂西边，与两条横道会合，R09 硬面样本中位 2.2 m。"),
        ("FS-S-PATH", "way/301016508/1", "丰盛堂南侧林缘路", "FS ST", ("AIR", "CAD21", "ROADS"), 2.2,
         "R09 常规有支承段中位 2.2 m；西段 CAD 相对冻结路中心北移数米，以保存路及现状可辨界为准。"),
        ("FS-W-PATH", "way/301016508/2", "丰盛堂西侧回绕径", "FS", ("AIR", "CAD21", "FS21NW", "ROADS"), 1.2,
         "模型中位 1.2 m，西侧有旧案拆改和覆盖。路的连续权限与坡阶待核。"),
        ("SLOPE-DIAGONAL", "way/742063711/1", "丰盛堂西南坡斜径", "FS ST", ("AIR", "CAD21", "ROADS"), 1.7,
         "CAD 有独立斜径，航片仅两端可辨。保留连续步行包络，宽值为工作建议。"),
        ("SLOPE-LOWER", "way/301016514/1", "图书馆西南下支接头", "FS ST", ("AIR", "CAD21", "ROADS"), 2.0,
         "冻结中线跨至西南斜径，范围边节点作为裁边记号。"),
    ]
    for key, osm, label, parts, refs, width, seen in items:
        row = inventory[osm]
        g = shape(row["geometry_local"])
        rows.append(feature(key, label, "path_centerline", g, parts.split(), "documented", refs, seen,
                            action="protect_corridor", clear_width_m=width,
                            width_status="documented" if key in ("AXIS-W","AXIS-E") else "inferred",
                            root_reserve_width_m=round(width+1,1), osm_id=osm,
                            saved_center_codes=row["surface_center_code_hits"],
                            saved_clear_width_quantiles_m=row["clear_width_min_p10_median_p90_max_m"]))
    return rows


def hardscape_rows():
    return [
        paved("FS-E-PLAZA", "丰盛堂东弧阶与开敞前庭", [(34,410),(47,405),(51,423),(56,447),(58,459),
              (55,467),(49,462),(43,452),(39,438)], ["FS","JT"], ("FS16","FS05","CAD21","AIR","ROADS"),
              "2016 右图直见宽灰石铺和成弧大阶。宽硬地通向东边纵廊。多边形为禁植参照，踏步投影遵循建筑专项。"),
        candidate_path("FS-N-EDGE", "丰盛堂北侧朝东的浅色走廊", [(37,479),(45,485),(54,488),(66.65,493.11)],
              ["FS","JT"], ("AIR","CAD21","FS21NW"), "东段见浅色开面；C 座西北侧资料提示 2021 改造。现状西半幅完整边线待核。",
              2.4, action="verify_first"),
        paved("ST-E-PLAZA", "伍舜德图书馆东阶和开敞铺地", [(82,358),(91,356),(94,363),(97.3,366.4),
              (94.7,369),(93,377),(86,380),(84,374)], ["ST"], ("ST13","COLLEGE","CAD21","AIR","ROADS"),
              "门前横向宽灰石阶，阶外直接接砖石或水泥硬地，东西短接通中轴。两翼只有低花槽及门外框景树，保持中央硬地。"),
        candidate_path("ST-E-JOIN", "伍舜德馆东阶脚接西中轴", [(91.174,367.729),(98.506,366.238)], ["ST"],
              ("ST13","ROADS","AIR"), "对应道路专项保存的独占同高短接。", 2.3),
        candidate_path("ST-S-EDGE", "伍舜德图书馆南沿疑似软硬分界", [(43,349),(58,347),(73,344),(85,342)],
              ["ST"], ("CAD21","AIR"), "底图有南侧连续横向分隔，航片多数被树遮住。属复核带，铺装材质和通行权限待核。", 1.8,
              action="verify_first"),
        paved("JT-E-PLAZA", "伍沾德堂东主阶与入口中带", [(95,459),(99,457),(106,456),(112.7,459),(114,464),
              (110,468),(103,471),(97,470)], ["JT"], ("JT26","COLLEGE","CAD21","ROADS","AIR"),
              "门廊和宽阶前可直接通向西中轴。两翼弧篱与树荫退居中央硬地之外。位置与建筑专项原阶脚一起使用。"),
        candidate_path("JT-W-JOIN", "伍沾德堂西门脚接纵廊", [(60.9,465.9),(65.5,466.9),(71,468.3)], ["JT","FS"],
              ("CAD21","ROADS","AIR"), "西侧接入保存版有独立承托和原阶；横连在树下，需沿坡核实。", 2.2),
        candidate_path("JT-S-OPEN", "伍沾德堂南侧开口与疑似阶迹", [(80.5,419),(81.7,429),(82.5,445.3)],
              ["JT"], ("AIR","CAD21"), "航片一条明暗带切开南侧两块草/灌地；旧底图楼边有阶状符号。用途、是否贯通建筑与近期边缘待核。",
              2.2, action="verify_first"),
        candidate_path("JT-NE-SHORT", "伍沾德堂东北弧床外浅色接路", [(98,477),(103,479),(108,483),(116,486)],
              ["JT"], ("AIR","CAD21"), "图上浅色斜带沿东北弧床上缘去湖边。路边压顶与现状净宽待查。",
              2.2, action="verify_first"),
        paved("LN-N-COURT", "岭南堂北阶、石狮外的砖石前庭", [(122,421),(129.2,418.5),(138.7,418.8),(143,423),
              (141.2,429),(137.6,434.7),(132.1,436.4),(126.3,434.9),(122.2,431),(120.7,425)], ["LN"],
              ("LN24N","LN17N","LN23N","CAD21","AIR","ROADS"),
              "北阶外开敞砖石面嵌入北横路，东北和西北两端是乔灌框景。边缘可读，树遮局部按 2–3 m 不确定度处理。"),
        paved("LN-S-COURT", "岭南堂南门轴上开敞硬地", [(116,374.8),(124,373),(131.7,375.4),(133,380.9),
              (129.2,385.3),(121.6,386.7),(117,383.2),(114.1,379.2)], ["LN"], ("AIR","CAD21","ROADS"),
              "南阶外浅色椭圆形开面真实可见，底图同时支持横向硬地。范围以相片可辨核心为主。"),
        candidate_path("LN-S-AXIAL", "岭南堂南阶朝超泉的轴向步道", [(120.5,354.5),(121.5,361),(122.6,367.4),
              (123.9,373.5),(124.6,376.7)], ["LN"], ("AIR","CAD21","FOUNTAIN15"),
              "航片 Y=356–368 段连续明亮，向门庭的两端伸入树荫。原冻结库存未单列纵向步道。取 X 对应现影像，宽度及两端接边待保存版复验。",
              2.8, new_link=True, geometry_uncertainty_m=2.5),
        paved("LN-FOUNTAIN-OLD", "岭南喷泉旧底图水景及花坛工作范围", [(100,332.5),(107,329),(117,329),(128,334),
              (129.7,345),(124,355),(113,360),(103.5,355),(99,345)], ["LN"],
              ("CAD21","AIR","LN16","FOUNTAIN15","GREEN24","COLLEGE"),
              "旧底图轴线南端八边形池和围边明显。校方文字及旧照确认超泉和周边低花；航片中心为浅绿，现状池缘、喷头、水面与边线须独立复核。",
              action="verify_first", geometry_uncertainty_m=6.0),
        feature("LN-N-OBJECT", "岭南堂北庭旧影像暗色物候选", "site_observation", Point(134.1,432.6), ["LN"],
              "photo_estimated", ("AIR","LN24N","CAD21"), "开敞北庭内见窄深色斑。2024 北庭照无法确认其用途或是否常设。",
              action="reference_only", geometry_uncertainty_m=3.0),
    ]


def planting_rows():
    return [
        planting("FS-N-CANOPY", "丰盛堂北坡连续宽冠带", [(-47,480),(-43,488),(-27,490),(-9,493),
                  (9,493),(30,497),(42,496),(38,484),(24,478),(3,477),(-20,479)], ["FS"],
                  ("AIR","CAD21","FS21NW","R09-CHM"), "翼后及停车外缘北坡是密集冠带，东端浅色通道切开。",
                  "planting_domain", canopy_form="高干宽圆冠，局部灰绿疏冠", height_m=[8,16], crown_diameter_m=[6,13],
                  preferred_spacing_m=[6,10], main_tree_count=[7,10], canopy_cover_fraction=[.68,.85],
                  understory="薄草、落叶露土和约 0.25–0.6 m 局部阴生小灌，北服务路保留通口"),
        planting("FS-W-CANOPY", "丰盛堂西缘两段密冠", [(-47,417),(-40,422),(-35,432),(-30,437),
                  (-30,447),(-37,454),(-39,462),(-34,473),(-42,480),(-48,479)], ["FS"],
                  ("AIR","CAD21","FS21NW","R09-CHM"), "西缘冠幅见楼翼之间的深绿圆块，西北与进车空口相邻。",
                  "planting_domain", canopy_form="3–5 株成熟阔叶宽圆冠，留缺口", height_m=[10,17],
                  crown_diameter_m=[8,15], preferred_spacing_m=[7,11], main_tree_count=[3,5], canopy_cover_fraction=[.55,.8],
                  understory="0.1–0.55 m 阴生地被间断，保留两翼通行转口"),
        planting("FS-U-COURT", "丰盛堂 U 内院混合庭地", [(-29,433),(-22,443),(-14,445),(3,443),(15,440),
                  (20,435),(17,428),(5,425),(-10,427),(-23,430)], ["FS"], ("AIR","CAD21","ROADS"),
                  "屋翼间见黑、绿、褐相间，西端可能有线性连接，现代冠缘和旧 CAD 化学楼边界存在差别。",
                  "verify_first", status="inferred", canopy_form="仅小组乔木或中层阔叶，不盖整场",
                  height_m=[5,9], crown_diameter_m=[4,8], preferred_spacing_m=[6,10], main_tree_count=[1,3],
                  canopy_cover_fraction=[.18,.38], understory="局部阴生植物、保留现有连接台阶和硬地"),
        planting("FS-S-CANOPY", "丰盛堂南翼墙脚宽冠间带", [(-40,397),(-29,404),(-16,405),(-2,400),
                  (12,398),(22,391),(18,383),(7,384),(-10,383),(-25,384),(-38,388)], ["FS"],
                  ("AIR","CAD21","FS05"), "南翼外航空图有两个明显宽冠团和较窄阴影带。圆端外墙与路间留碎空地。",
                  "planting_domain", canopy_form="粗骨架横展阔叶，少数不规则椭圆冠", height_m=[9,15], crown_diameter_m=[8,15],
                  preferred_spacing_m=[8,12], main_tree_count=[4,6], canopy_cover_fraction=[.6,.85],
                  understory="地被贴坡、零散低灌；路边常绿矮丛须避开南圆端与西侧连接"),
        planting("FS-SW-SLOPE", "丰盛堂西南坡较疏浅冠林", [(-41,386),(-33,389),(-19,384),(-4,382),(9,373),
                  (16,365),(17,351),(-10,350),(-28,357),(-42,370)], ["FS","ST"],
                  ("AIR","CAD21","R09-CHM"), "草坡在连续深树之外可辨浅绿冠斑。冻结斜径贯过东边，林下不能封成绿墙。",
                  "planting_domain", canopy_form="疏亮阔叶圆冠与少量树枝可见的通透冠", height_m=[7,13],
                  crown_diameter_m=[6,12], preferred_spacing_m=[6,11], main_tree_count=[7,11], canopy_cover_fraction=[.5,.73],
                  understory="不连续短草、阴生薄草、落叶土点，部分坡腰 0.25–0.65 m 青绿地被"),
        planting("ST-W-CANOPY", "伍舜德图书馆西坡斜径两旁", [(10,385),(27,388),(39,384),(43,377),
                  (40,365),(41,353),(36,338),(22,341),(15,353),(18,363)], ["FS","ST"],
                  ("AIR","CAD21","R09-CHM"), "西立面外有密冠长条，图上小步道交点附近必须开口。",
                  "planting_domain", canopy_form="展枝中大阔叶夹少数灰绿锥圆形", height_m=[8,15],
                  crown_diameter_m=[7,12], preferred_spacing_m=[7,10], main_tree_count=[4,7], canopy_cover_fraction=[.63,.83],
                  understory="短草和断续阴生叶片，斜径两缘留通视"),
        planting("ST-S-CANOPY", "伍舜德图书馆南缘深绿带", [(41,357),(53,352),(63,351),(75,349),(86,352),
                  (91,346),(88,337),(70,338),(50,337),(41,340)], ["ST"], ("AIR","CAD21"),
                  "沿南墙外两团明亮纹理密冠，底下夹暗窄地，楼边硬地是否连通待核。",
                  "planting_domain", canopy_form="浓密中阔叶圆冠与少量半阴低树", height_m=[6,12], crown_diameter_m=[5,10],
                  preferred_spacing_m=[6,9], main_tree_count=[4,6], canopy_cover_fraction=[.55,.8],
                  understory="外缘短草，阴面低地被或落叶基底，预留入口与周边排水"),
        planting("ST-E-S-CANOPY", "伍舜德馆东门南侧粗枝冠群", [(81,359),(84,355),(92,354),(95,348),
                  (94,343),(100,346),(99,352),(96,362),(93.2,366),(88,365),(86,362)], ["ST","LN"],
                  ("ST13","COLLEGE","AIR","CAD21"), "自东面图例左侧有可辨粗干及斜伸大枝，南侧航片深冠盖住阶下缘。",
                  "planting_domain", canopy_form="1 株主景横展高干阔叶加 1–2 株侧冠", height_m=[9,15],
                  crown_diameter_m=[8,14], preferred_spacing_m=[6,10], main_tree_count=[2,3], canopy_cover_fraction=[.55,.78],
                  understory="阶脚两翼低花槽附近以低灌为主，露出侧面收口"),
        planting("ST-E-N-CANOPY", "伍舜德馆东门北侧高冠区", [(88,379),(94,376),(97,379),(98,385),(101,392),
                  (100,396),(93,395),(88,391),(85,386)], ["ST","LN"], ("ST13","COLLEGE","AIR","R09-CHM"),
                  "东面图右树冠成框，航片北侧冠团围绕阅览窗，中央门视线可穿。",
                  "planting_domain", canopy_form="较高圆阔叶冠，冠底收净", height_m=[8,14], crown_diameter_m=[7,12],
                  preferred_spacing_m=[7,9], main_tree_count=[2,3], canopy_cover_fraction=[.58,.8],
                  understory="0.35–0.7 m 修剪灌和细土，避门阶中间"),
        planting("YARD-ISLAND", "两横路夹长形林下园岛", [(54,407),(56,422),(62,423),(73,420),(87,417),
                  (101,414.5),(104,412),(102,400),(96,398),(88,399),(78,401),(69,403),(61,405)], ["FS","ST","JT"],
                  ("AIR","CAD21","FS16","R09-CHM","ROADS"), "两条窄横路之间有院岛曲边、较小斑驳冠群和数处连冠。",
                  "planting_domain", canopy_form="主为成熟中圆冠，夹浅色或低层小冠，非均匀行列", height_m=[7,14],
                  crown_diameter_m=[6,12], preferred_spacing_m=[6,10], main_tree_count=[5,8], canopy_cover_fraction=[.55,.8],
                  understory="低草与阴生地被间断，袋状灌丛约 0.3–0.85 m。两横路全长留空，沿路禁止连续高篱"),
        planting("JT-SW-ISLAND", "伍沾德堂南前西岛及主景宽冠", [(56,429),(61,447),(66,452),(72,451),(76,449),
                  (75,438),(76,433),(74,428),(68,425),(62,427)], ["JT","FS"], ("AIR","CAD21","FS16","R09-CHM"),
                  "丰盛堂阶前左幅反打可证 586 南侧相邻成熟冠。航片见西岛巨大浓绿单团。",
                  "planting_domain", canopy_form="低处粗干、上部宽展并在相邻几株间相接，榕式外形候选", height_m=[10,17],
                  crown_diameter_m=[10,19], preferred_spacing_m=[8,13], main_tree_count=[2,4], canopy_cover_fraction=[.63,.85],
                  understory="深阴地被和极低灌，院边硬地仍完整连路"),
        planting("JT-SE-ISLAND", "伍沾德堂南侧东岛混合树草层", [(85,430),(87,446),(91,449),(100,449),
                  (108,445),(108,437),(105,423),(98,421),(92,423),(86,425)], ["JT","LN"],
                  ("AIR","CAD21","FS16","R09-CHM"), "南前一条明暗线把两组乔木分开。此岛沿西中轴深冠较密。",
                  "planting_domain", canopy_form="高干圆伞冠夹若干低椭圆冠", height_m=[8,16], crown_diameter_m=[6,13],
                  preferred_spacing_m=[6,10], main_tree_count=[4,6], canopy_cover_fraction=[.58,.78],
                  understory="斑驳草、少量低灌，保留朝中轴接入的低视线"),
        planting("JT-S-LAWN", "伍沾德堂南侧两冠群之间的低开口", [(75,428),(84,425),(88,434),(84,446),
                  (77,448),(75,444),(77,434)], ["JT"], ("AIR","CAD21"),
                  "旧图两岛之间的线性低地在航片呈褐绿，近墙一侧有浅色模糊阶迹。",
                  "planting_domain", role="open_lawn", ground_cover="低草和露土相间，沿中间复核通道留开口",
                  canopy_form="允许相邻树冠少量外探", height_m=[.04,.12], canopy_cover_fraction=[0,.2],
                  main_tree_count=[0,0], understory="不加遮挡入口的高丛"),
        planting("JT-E-S-BED", "伍沾德堂东门南翼弧床", [(92,450),(96,447),(104,444),(110,446),(111,451),
                  (110,456),(107,459),(101,457),(96,455)], ["JT"], ("AIR","CAD21","COLLEGE","JT26"),
                  "CAD 东门两侧有两方独立弧形床，南侧在航片为密冠。院方东门照片左有大树冠。",
                  "planting_domain", canopy_form="1–2 株宽冠，沿墙只见矮灌边和少量羽叶点缀", height_m=[9,15],
                  crown_diameter_m=[8,14], preferred_spacing_m=[7,11], main_tree_count=[1,2], canopy_cover_fraction=[.48,.7],
                  understory="弧边处 0.35–0.65 m 低灌；贴门阶的上方开窗可读"),
        planting("JT-E-N-BED", "伍沾德堂东门北翼弧床", [(99,471),(104,469),(112,471),(116,474),(117,481),
                  (113,483),(108,480),(104,476),(99,475)], ["JT"], ("AIR","CAD21","COLLEGE","JT26"),
                  "北侧弧床与通向湖边的浅色路分开。近门实照见羽状小棕榈和圆矮包。",
                  "planting_domain", canopy_form="偏高阔叶后缘与前缘竖叶形小棕榈", height_m=[7,13],
                  crown_diameter_m=[5,11], preferred_spacing_m=[6,9], main_tree_count=[2,3], canopy_cover_fraction=[.42,.7],
                  understory="0.45–0.9 m 小圆灌为主，1.2–2.1 m 小羽叶团沿近门边缘离散点布"),
        planting("JT-N-BELT", "伍沾德堂北边和学人馆南绿带", [(66,491),(76,495),(85,496),(94,494),
                  (102,491),(111,493),(115,497),(110,502),(100,507),(87,506),(78,503),(68,500)], ["JT"],
                  ("AIR","CAD21","NORTH20","ROADS"), "北屋后深绿带夹一条外缘服务线，已接北湖西岸与学人馆承托。",
                  "planting_domain", canopy_form="中型阔叶与续接树冠，近旧场景边少补", height_m=[7,14],
                  crown_diameter_m=[6,11], preferred_spacing_m=[7,11], main_tree_count=[3,6], canopy_cover_fraction=[.45,.7],
                  understory="只补空缺的低灌，以旧接边、服务路和入口为优先"),
        planting("LN-W-FRAME", "岭南堂西侧西中轴内沿宽冠框景", [(102,375),(111,373),(117,379),(116,388),
                  (112,399),(118,411),(121,418),(116,425),(110,422),(106,411),(102,398),(100,386)], ["LN","ST"],
                  ("AIR","CAD21","LN24N","R09-CHM"), "西侧冠团沿斜格网纵联，院阶和轴路间留出开口。",
                  "planting_domain", canopy_form="数株分叉高干成熟圆冠，外围不同高低", height_m=[9,16],
                  crown_diameter_m=[7,13], preferred_spacing_m=[7,11], main_tree_count=[4,7], canopy_cover_fraction=[.62,.84],
                  understory="0.2–0.6 m 阴生地被；近门短篱单独参照"),
        planting("LN-E-BELT", "岭南堂东侧至北庭东缘密冠", [(145,381),(154,382),(157.8,394),(157.8,418),
                  (158,433),(152,441),(145,437),(141,430),(142,420),(144,412),(144,401),(141,388)], ["LN"],
                  ("AIR","CAD21","LN24N","R09-CHM"), "东侧密冠围建筑转角，夹窄通廊和较开敞的石铺。",
                  "planting_domain", canopy_form="高阔叶冠间局部异形小冠，避免等径树阵", height_m=[9,16],
                  crown_diameter_m=[7,14], preferred_spacing_m=[7,10], main_tree_count=[5,8], canopy_cover_fraction=[.66,.88],
                  understory="疏灌和深阴顶层少量地被，轴路和北横接保留"),
        planting("LN-NW-FRAME", "岭南堂北庭西边大冠列", [(112,431),(120,428),(124,432),(127,440),
                  (126,449),(127,459),(127,469),(123,477),(118,476),(116,466),(115,454)], ["LN","JT"],
                  ("AIR","CAD21","LN24N","R09-CHM"), "从书斋东轴看绿荫成带，贴北庭开口的左边照片为高阔叶；轴心留空。",
                  "planting_domain", canopy_form="沿格网平行错列的圆阔叶冠", height_m=[9,16], crown_diameter_m=[7,14],
                  preferred_spacing_m=[7,11], main_tree_count=[4,6], canopy_cover_fraction=[.62,.83],
                  understory="低灌沿前庭内侧修剪，向湖路渐变为草坡和小灌"),
        planting("LN-NE-FRAME", "岭南堂北庭东边到小北湖坡东翼", [(145,439),(152,437),(158,444),(158,463),
                  (153,471),(149,472),(143,469),(143,459),(142,450)], ["LN"], ("AIR","CAD21","LN24N","R09-CHM"),
                  "连续高冠在草地东缘形成林幕。多个旧 CHM 峰可作轮廓线，非树干排。",
                  "planting_domain", canopy_form="常绿阔叶圆冠混不规则高冠", height_m=[9,16], crown_diameter_m=[7,13],
                  preferred_spacing_m=[6,10], main_tree_count=[5,8], canopy_cover_fraction=[.62,.86],
                  understory="连续低层断续透地，散置 0.25–0.8 m 灌丛"),
        planting("LN-N-LAWN", "岭南堂北前至小北湖的疏林草地", [(126,437),(135,436),(143,439),(145,448),
                  (143,456),(144.5,466),(141,474),(137,481),(127,480),(125,472),(127,463),(126,452)], ["LN"],
                  ("AIR","CAD21","GREEN24","R09-CHM"), "轴心有一片浅棕绿开敞草地，之间仅少量分离圆冠。湖侧在北横路止。",
                  "planting_domain", role="open_lawn", ground_cover="较短草，叶层建议 0.04–0.11 m，斑驳裸底少于 20%",
                  canopy_form="零散通透的中圆冠，留住开敞草芯",
                  height_m=[6,12], crown_diameter_m=[4,10], preferred_spacing_m=[10,17], main_tree_count=[2,3],
                  canopy_cover_fraction=[.12,.32], understory="保留中部视廊，树位点到面内配置，避免用密冠填满浅色地"),
        planting("LN-S-WING-W", "岭南堂南轴西翼树草混带", [(100,357),(107,355),(116,357),(119,362),(119,371),
                  (117,375),(111,378),(106,377),(102,370)], ["LN","ST"], ("AIR","CAD21","LN16","R09-CHM"),
                  "南庭左翼树荫从宽冠到较大空口。底图有南轴边少量棕榈式符号。",
                  "planting_domain", canopy_form="外围宽圆叶冠，内缘可选历史高干羽状棕榈", height_m=[8,15],
                  crown_diameter_m=[6,12], preferred_spacing_m=[6,10], main_tree_count=[3,5], canopy_cover_fraction=[.42,.66],
                  understory="草坡、低羽叶灌和少量低灌团；棕榈候选单列，避免堵住门前焦点"),
        planting("LN-S-WING-E", "岭南堂南轴东翼林缘", [(128,373),(134,375),(140,379),(149,382),(154,375),
                  (151,364),(146,360),(137,357),(129,355),(123.5,353),(124.5,360)], ["LN"],
                  ("AIR","CAD21","LN16","R09-CHM"), "东翼深绿宽冠较密，中央浅色轴径从两翼分开。",
                  "planting_domain", canopy_form="外围宽圆阔叶，临南庭内缘保留视线", height_m=[8,15],
                  crown_diameter_m=[6,13], preferred_spacing_m=[7,11], main_tree_count=[4,6], canopy_cover_fraction=[.52,.76],
                  understory="半阴短草与阔叶地被，喷泉周围独立低花不混入大灌"),
        planting("LAKE-W-JOIN", "北湖西岸原场景与新片区过渡带", [(116,491),(121,486),(131,487),(136,490),
                  (135,501),(133,509),(128,514),(122,512),(117,504)], ["JT","LN"], ("AIR","NORTH20","GREEN24","ROADS"),
                  "沿同址校方照片延续高干羽状棕榈和低层组团；本区主体止于北湖横路。",
                  "preserve_external", role="handoff_zone", canopy_form="高直干羽状棕榈；矮棕榈与地被混接",
                  height_m=[9,15], crown_diameter_m=[4,7], preferred_spacing_m=[6,10],
                  understory="沿既有 R15.2 场地保持岸脚与草缘，若沿用 R15 基线先核旧树根，再判断缺株"),
    ]


def beds_rows():
    return [
        planting("ST-BED-S", "伍舜德馆东阶南侧矮花槽", [(80.6,357.4),(85.4,356.4),(86.8,358.5),(85.9,360.4),
                  (81.4,360.2)], ["ST"], ("ST13","COLLEGE","ROADS"), "面向入口左手的槽边和连续低绿，靠近现有台阶侧砌体。",
                  "planting_domain", role="shrub_bed", canopy_form="连续低绿篱／小圆灌，局部矮叶铺底", height_m=[.28,.58],
                  crown_diameter_m=[.5,.9], preferred_spacing_m=[.45,.8], curb_height_m=[.25,.55],
                  species_status="inferred", geometry_uncertainty_m=1.5),
        planting("ST-BED-N", "伍舜德馆东阶北侧矮花槽", [(84.4,378.7),(88.3,378),(90.5,380.4),(90.4,383),
                  (87,382.3),(85.2,381.2)], ["ST"], ("ST13","COLLEGE","ROADS"), "面向入口右手可见重复式矮绿和棕砖边。",
                  "planting_domain", role="shrub_bed", canopy_form="连续矮篱、小叶常绿，退让两翼石阶", height_m=[.28,.58],
                  crown_diameter_m=[.5,.9], preferred_spacing_m=[.45,.8], curb_height_m=[.25,.55],
                  species_status="inferred", geometry_uncertainty_m=1.5),
        planting("JT-BED-N", "伍沾德堂东门北侧矮篱小羽叶组合", [(103,470.5),(109,469.6),(111.5,472),(110,475),
                  (104,473.9),(100.9,473)], ["JT"], ("COLLEGE","JT26","CAD21","ROADS"),
                  "照片小掌状／羽叶团落在门廊右翼，轴肩矮灌修剪成圆包。原 CAD 允许贴弧落位。",
                  "planting_domain", role="shrub_bed", canopy_form="0.4–0.8 m 圆灌，个别 1.2–2.1 m 羽叶小簇",
                  height_m=[.4,.8], crown_diameter_m=[.55,1.15], preferred_spacing_m=[.65,1.2],
                  low_palm_count=[1,2], geometry_uncertainty_m=2.0),
        planting("JT-BED-S", "伍沾德堂东门南侧阴生低篱候选", [(97.3,455.5),(103,454),(109,454.7),
                  (109.8,456.2),(104,456.2),(99.2,458.1)], ["JT"], ("COLLEGE","JT26","CAD21"),
                  "东门南翼明暗断面在乔木下方可见。弧床边线取旧图结合现状台阶。",
                  "planting_domain", role="shrub_bed", status="inferred", canopy_form="修剪低灌与阴生叶层", height_m=[.3,.65],
                  crown_diameter_m=[.5,.85], preferred_spacing_m=[.55,.85], geometry_uncertainty_m=2.0),
        planting("FS-SE-LOW", "丰盛堂南圆端小阶外零散矮灌", [(34,386),(37,385),(41,387),(41.5,391.5),(39.2,395),
                  (36.4,393),(36.1,390)], ["FS","ST"], ("FS05","AIR","CAD21","ROADS"),
                  "早期东南侧图有低灌、栏及梯贴地，保留屋脚通行。",
                  "planting_domain", role="shrub_bed", status="inferred", canopy_form="低矮自然圆灌与小叶地被离散分布",
                  height_m=[.3,.85], crown_diameter_m=[.6,1.3], preferred_spacing_m=[.8,1.3], geometry_uncertainty_m=3.0),
        planting("LN-N-BED-W", "岭南堂北阶西翼矮篱", [(120,417.7),(125.9,416.9),(128.6,417.5),
                  (128.7,419.1),(126.6,420.4),(121.2,420.3)], ["LN"], ("LN23N","LN24N","COLLEGE","AIR"),
                  "北门前的约槛高矮灌围边，与老树及铺面各有清楚界面。",
                  "planting_domain", role="shrub_bed", canopy_form="小叶修剪种植，绿与局部红色叶团", height_m=[.35,.7],
                  crown_diameter_m=[.45,.85], preferred_spacing_m=[.5,.8], geometry_uncertainty_m=2.0),
        planting("LN-N-BED-E", "岭南堂北阶东翼矮篱", [(136.8,416.4),(142.4,415.6),(146,417.3),(144.6,420),
                  (139.6,419),(136.8,419.8)], ["LN"], ("LN23N","LN24N","COLLEGE","AIR"),
                  "石狮旁低灌呈一段水平绿边。中央大路和石兽基座应完整外露。",
                  "planting_domain", role="shrub_bed", canopy_form="小叶修剪种植，少量矮羽叶团", height_m=[.32,.7],
                  crown_diameter_m=[.45,.85], preferred_spacing_m=[.5,.8], geometry_uncertainty_m=2.0),
        planting("LN-FOUNTAIN-LOW", "超泉外围历史花坛与矮篱候选带", [(98,334),(104,330),(117,329),(130,334),
                  (132,344),(128,355),(119,361),(107,358),(99,350)], ["LN"],
                  ("LN16","COLLEGE","CAD21","FOUNTAIN15","GREEN24"), "喷泉四周有低花灌和地被。2024 改造通知明确花坛用途。",
                  "verify_first", role="shrub_bed", status="inferred", canopy_form="低花与压剪矮篱，可见间断低棕榈叶",
                  height_m=[.18,.6], crown_diameter_m=[.35,.8], preferred_spacing_m=[.35,.65], geometry_uncertainty_m=6.0,
                  placement_note="外环是工作范围。当前池缘、步道和各花坛床边复核后切成独立小环段。"),
    ]


def tree_rows():
    broad = "成熟宽圆阔叶，有限度使用榕式横展枝"
    irregular = "斑驳透空的宽圆阔叶"
    slender = "直净干，羽状掌叶从顶端散开"
    return [
        tree("T-FS-N-01", "丰盛堂北坡主峰", (22.7,483.7), ["FS"], ("AIR","R09-CHM"),
             "北坡冠带较高点，旧 CHM_27238 在附近。", broad, [11,16], [10,14], 4.0, relates_to="FS-N-CANOPY"),
        tree("T-FS-W-01", "丰盛堂西侧独立宽冠", (-43,443.7), ["FS"], ("AIR","CAD21","R09-CHM"),
             "与西开口对侧浓绿圆冠和旧 CHM_26225 相邻。", broad, [12,17], [11,15], 4.0, relates_to="FS-W-CANOPY"),
        tree("T-FS-S-01", "丰盛堂南翼首团宽冠", (-26.5,395.8), ["FS"], ("AIR","FS05"),
             "南墙西半边明暗连续的宽冠，株脚仍属候选。", broad, [9,14], [11,16], 4.5, relates_to="FS-S-CANOPY"),
        tree("T-FS-S-02", "丰盛堂南圆端西侧明亮冠", (12.5,390.8), ["FS","ST"], ("AIR","CAD21"),
             "南圆端西边明亮圆冠从楼边向下伸出，控制主路绿屏通透。", broad, [10,15], [12,16], 4.5,
             relates_to="FS-S-CANOPY"),
        tree("T-FS-SW-01", "西南坡有较大透光冠", (-16.3,369.8), ["FS","ST"], ("AIR","R09-CHM"),
             "浅灰绿冠和暗林缘过渡，附近旧点有 8–10 m 级。", irregular, [8,13], [9,14], 5.0,
             relates_to="FS-SW-SLOPE"),
        tree("T-ST-W-01", "伍舜德馆西林主要单团", (29.3,368.2), ["ST"], ("AIR","R09-CHM"),
             "西坡冠团与林下斜径分列，冠心可离实际树脚数米。", broad, [9,14], [8,13], 4.3, relates_to="ST-W-CANOPY"),
        tree("T-ST-S-01", "伍舜德馆南缘亮冠团西株", (53,345.2), ["ST"], ("AIR","CAD21"),
             "从较浅亮纹理的两个林团择西冠，南沿可开一处树下跨口。", irregular, [7,12], [6,10], 4.0,
             relates_to="ST-S-CANOPY"),
        tree("T-ST-E-S-01", "伍舜德馆东阶南侧框景粗枝树", (93.4,354.9), ["ST"], ("ST13","COLLEGE","AIR"),
             "从东向西取景，石阶左侧可见近粗干、横伸枝，锚点向南退出台阶和主通路。", broad, [10,15], [10,15], 5.0,
             relates_to="ST-E-S-CANOPY"),
        tree("T-ST-E-N-01", "伍舜德馆东阶北侧框景乔木", (94.7,383.5), ["ST"], ("ST13","COLLEGE","AIR","R09-CHM"),
             "东面右侧冠缘夹开入口。R09 树高点可比对，位置以冠缘读图和阶脚清空为主。", broad, [8,14], [8,12], 4.2,
             relates_to="ST-E-N-CANOPY"),
        tree("T-YARD-W-01", "院岛西组独立冠", (63.5,413.1), ["FS","JT","ST"], ("AIR","CAD21","R09-CHM"),
             "岛西靠两横路中间近圆冠，旧 CHM_25434 在南侧。", broad, [8,13], [9,13], 4.0,
             relates_to="YARD-ISLAND"),
        tree("T-YARD-M-01", "院岛中部断续冠团", (80.7,409.2), ["FS","JT","ST"], ("AIR","CAD21"),
             "中央较密冠峰，保持小冠之间漏光和林下双通道。", irregular, [8,12], [7,11], 4.0, relates_to="YARD-ISLAND"),
        tree("T-YARD-E-01", "院岛东端环路侧冠团", (93,405.2), ["ST","LN"], ("AIR","CAD21","R09-CHM"),
             "接近中轴边缘，低枝移过铺面上方而不占地。", broad, [8,13], [7,11], 4.5, relates_to="YARD-ISLAND"),
        tree("T-JT-SW-01", "伍沾德堂南西岛最大圆冠", (68.4,434.6), ["JT","FS"], ("AIR","CAD21","FS16","R09-CHM"),
             "航片局部最大圆冠，配准针 CHM_26037 为 8.9 m 旧显示。保留相邻簇相互搭接，尺寸建议反映来路视觉。", broad,
             [10,16], [15,20], 4.0, relates_to="JT-SW-ISLAND"),
        tree("T-JT-SE-01", "伍沾德堂东南岸前树冠", (99,434), ["JT","LN"], ("AIR","CAD21","R09-CHM"),
             "伍堂南东另一簇，旧 CHM_26041 与冠面附近相符。", broad, [8,13], [8,12], 4.0, relates_to="JT-SE-ISLAND"),
        tree("T-JT-E-S-01", "伍沾德堂东门南侧大树", (103.5,450.5), ["JT"], ("AIR","CAD21","COLLEGE"),
             "面向东门时左侧墨绿冠遮部分窗线，预留门廊之上通透窗格。", broad, [9,15], [9,14], 4.5,
             relates_to="JT-E-S-BED"),
        tree("T-JT-E-N-01", "伍沾德堂东门北弧床后缘树", (112.2,476.2), ["JT"], ("AIR","CAD21","COLLEGE"),
             "北弧床高冠靠西轴阴影，入口两翼仍留低层。", irregular, [7,12], [7,10], 5.0, relates_to="JT-E-N-BED"),
        tree("T-LN-NW-01", "岭南堂北院西缘框景大树", (119.4,433.7), ["LN"], ("AIR","LN24N","R09-CHM"),
             "北院照片的面向立面右侧高冠，局部航片位于硬庭边缘，CHM_26043 提供旧高点。", broad, [9,15], [9,14],
             4.0, relates_to="LN-NW-FRAME"),
        tree("T-LN-NE-01", "岭南堂北院东缘框景大树", (149.1,434.2), ["LN"], ("AIR","LN24N","R09-CHM"),
             "北院照片的面向立面左缘高冠组，CHM_26047 邻近。", broad, [10,16], [8,13], 4.0,
             relates_to="LN-E-BELT"),
        tree("T-LN-LAWN-01", "小北湖南草坡单冠候选", (132.5,466.8), ["LN"], ("AIR","CAD21"),
             "草坡中部单个较暗圆冠，保留两侧草地开敞。", irregular, [6,10], [5,8], 4.0,
             relates_to="LN-N-LAWN"),
        tree("T-LN-LAWN-02", "小北湖南草坡偏东独立冠", (140.3,450.3), ["LN"], ("AIR","R09-CHM"),
             "草坡东侧凸出个体和相邻连冠中保留光孔，CHM_26247 是附近峰值线索。", irregular, [8,13], [6,10], 4.8,
             relates_to="LN-N-LAWN"),
        tree("T-LN-PALM-W1", "岭南堂南庭历史羽状棕榈序列西外", (109.5,374.3), ["LN"],
             ("CAD21","LN16","FOUNTAIN15"), "旧照片的框景高棕榈和 CAD 南阶外符号互证，现状株脚位置待核。",
             slender, [10,16], [4.5,7], 5.0, relates_to="LN-S-WING-W", hold=True),
        tree("T-LN-PALM-W2", "岭南堂南庭历史羽状棕榈序列西内", (116.1,372.7), ["LN"],
             ("CAD21","LN16","FOUNTAIN15"), "以轴西内侧保留高干候选位，资料期分开记录。", slender,
             [10,16], [4.5,7], 5.0, relates_to="LN-S-WING-W", hold=True),
        tree("T-LN-PALM-E1", "岭南堂南庭历史羽状棕榈序列东内", (129.2,370.6), ["LN"],
             ("CAD21","LN16","FOUNTAIN15"), "与西内株成一对视觉开口，精确是否存活在此期未证。", slender,
             [10,16], [4.5,7], 5.0, relates_to="LN-S-WING-E", hold=True),
        tree("T-LN-PALM-E2", "岭南堂南庭历史羽状棕榈序列东外", (136.5,369.2), ["LN"],
             ("CAD21","LN16","FOUNTAIN15"), "历史列阵东侧备选，与南平台和东翼林带错开。", slender,
             [10,16], [4.5,7], 5.0, relates_to="LN-S-WING-E", hold=True),
    ]


def polygons(geometry):
    if geometry.geom_type == "Polygon" and not geometry.is_empty:
        yield geometry
    for item in getattr(geometry, "geoms", []):
        yield from polygons(item)


def mask_inputs():
    footprints = [shape(row["shape"]) for row in read(FROZEN)["mass_outlines"]
                  if row["part_id"][-6:] in PARTS.values()]
    files = [R16 / "建筑/室外接地保留域.geojson",
             R16 / "建筑/011入口承托投影.geojson",
             R16 / "道路/R16道路独占补片.geojson"]
    accepted = [shape(row["geometry"]) for path in files for row in read(path)["features"]]
    water = [shape(row["geometry"]) for row in read(LAKE)["features"]
             if row["properties"]["id"] in ("OSM_291549766", "R15.2_dry_edge")]
    return footprints, accepted, water, [*files, FROZEN, LAKE]


def clip_planting(rows):
    footprints, accepted, water, source_files = mask_inputs()
    building = shapely.union_all(footprints)
    rows = [(g.difference(building) if p["action"]=="preserve_open" else g,p) for g,p in rows]
    route_masks = [g.buffer(p["root_reserve_width_m"]/2, cap_style="flat") for g,p in rows
                   if p["role"] == "path_centerline"]
    hardscapes = [g for g,p in rows if p["role"] == "hardscape_or_open"]
    guard = shapely.union_all([*(g.buffer(.45) for g in footprints), *accepted,
                               *route_masks, *hardscapes, *water], grid_size=.001)
    results = []
    domains = {}
    occupied_upper_domains = Polygon()
    # Preserve the open lawn boundaries first. Understory beds may intentionally share ground with a tree group.
    ordered = sorted(rows, key=lambda row: row[1]["role"] != "open_lawn")
    for g, p in ordered:
        if g.geom_type in ("Polygon", "MultiPolygon"):
            g = shapely.make_valid(g).intersection(SCOPE)
        if p["action"] == "planting_domain":
            raw_area = g.area
            kept = g.difference(guard)
            exclusive = p["role"] in ("canopy_group", "open_lawn")
            if exclusive:
                kept = kept.difference(occupied_upper_domains)
            min_size = 1.0 if p["role"] == "shrub_bed" else 3.0
            kept = shapely.union_all([part for part in polygons(kept) if part.area >= min_size])
            p["source_zone_area_m2"] = round(raw_area,1)
            p["available_planting_area_m2"] = round(kept.area,1)
            p["domain_geometry_meaning"] = "候选根／草底位置，冠幅可越出域。"
            if kept.is_empty:
                p["action"] = "verify_first"
                p["hold_reason"] = "候选床在保留铺面范围内，使用现场边线复核。"
            else:
                g = kept
                if exclusive:
                    occupied_upper_domains = occupied_upper_domains.union(kept)
            domains[p["component_id"].split("/")[-1]] = g
        if not g.is_empty:
            results.append((g, p))

    for g,p in results:
        if p["role"] != "tree_anchor_candidate":
            continue
        near = domains.get(p["relates_to"])
        distance = g.distance(guard)
        p["distance_to_reference_keepout_m"] = round(distance, 2)
        if p.pop("hold", False):
            p["action"] = "verify_first"
            p["hold_reason"] = "老照片和旧图的历史树列候选，须核近期同株。"
        elif distance < .4:
            p["action"] = "verify_first"
            p["hold_reason"] = "候选冠心需与硬地／路缘和真实树脚核对。"
        elif near is None or g.distance(near) > .8:
            p["action"] = "verify_first"
            p["hold_reason"] = "候选冠心偏出配属根域，现场复核后选用。"
    return results, guard.intersection(SCOPE), source_files


def asset_register():
    fetch_log = HERE / "工作/外部原始取证抓取记录.json"
    assets = {row["file"]: row for row in read(fetch_log)} if fetch_log.exists() else {}
    result = {}
    for ident,item in EVIDENCE.items():
        item = dict(item)
        names = item.pop("private_assets")
        item["private_asset_records"] = [
            {"local_private_path": f"工作/{name}", **{k: v for k,v in assets.get(name,{}).items() if k != "file"}}
            for name in names
        ]
        if ident == "AIR":
            item["project_source"] = str(AERIAL.relative_to(V02).as_posix())
            item["tile_manifest_sha256"] = sha(AERIAL)
            item["tile_records"] = read(AERIAL)["tiles"]
        if ident in ("R09-CHM", "ROADS", "CAD21"):
            path = {"R09-CHM": CHM, "ROADS": ROADS, "CAD21": CAD}[ident]
            item["project_source"] = path.relative_to(V02).as_posix()
            item["project_source_sha256"] = sha(path)
        result[ident] = item
    return result


CONFLICTS = [
    {"id":"C-01", "references":["YARD-W-SPINE", "ST-W", "YARD-S-X"],
     "sources":["CAD21", "AIR", "ROADS"], "status":"documented",
     "finding":"旧 CAD 能从丰盛堂东广场及伍沾德堂西侧看见连续纵廊，并与图书馆西线、丰盛堂南圆端横路和上横路互通。旧 TIN 路中多站为 41 或 151，易在精修中长草。",
     "use":"先在保存场地确认归属与支承。树根和低层植物避让林下净走廊。"},
    {"id":"C-02", "references":["LN-S-AXIAL", "LN-S-COURT", "LN-S-X"],
     "sources":["CAD21", "AIR", "FOUNTAIN15", "ROADS"], "status":"photo_estimated",
     "finding":"岭南堂南门浅色开面向南接一条纵径。航片 Y356–368 可见，旧 CAD 上有同向独立细带。冻结路库存仅东西横向。",
     "use":"保留 2.8 m 候选净宽，结合南阶脚和东西横带续接，复核阴影下两端后装配。"},
    {"id":"C-03", "references":["LN-N-COURT", "LN-N-LAWN", "LN-N-OBJECT"],
     "sources":["LN24N", "LN23N", "AIR", "CAD21"], "status":"photo_estimated",
     "finding":"岭南堂北阶前为开敞硬地，左右是低篱及高冠；再北为疏冠草芯，近北湖处有横路切开。",
     "use":"仅两翼保留低篱，硬庭和疏草坡各自保持轮廓。北庭暗斑留记录，待明确实物年代与功能。"},
    {"id":"C-04", "references":["FS-E-PLAZA", "FS-N-EDGE", "FS-S-PATH"],
     "sources":["FS16", "FS21NW", "AIR", "CAD21", "ROADS"], "status":"documented",
     "finding":"丰盛堂东面是宽灰铺和弧阶；北后场经历 2021 绿地、车道工程。西南回绕径在 CAD 与冻结中线有数米横差。",
     "use":"东广场开敞、乔木置外缘。西北只识别清楚的开口和证据方向，保存道路的旧路位优先按同址验证。"},
    {"id":"C-05", "references":["JT-E-PLAZA", "JT-E-N-BED", "JT-E-S-BED", "JT-W-JOIN"],
     "sources":["JT26", "COLLEGE", "CAD21", "AIR", "ROADS"], "status":"photo_estimated",
     "finding":"伍沾德堂东口的弧形绿侧翼与朝西中轴的硬芯并存。西入口应连到通廊。",
     "use":"南北弧床留足主口和跨路开口。东阶沿 R09 原坡和 R16 补片，禁植域覆盖承托。"},
    {"id":"C-06", "references":["LN-FOUNTAIN-OLD", "LN-FOUNTAIN-LOW"],
     "sources":["COLLEGE", "LN16", "FOUNTAIN15", "CAD21", "GREEN24"], "status":"documented",
     "finding":"校方超泉照片右后方可认伍舜德图书馆东门。旧 CAD 对应岭南堂南轴八边形水景，2024 公告确认周围确有花坛。",
     "use":"现状池缘及花案待核，留下历史范围与低花建议，保留南轴步行连通。"},
]


def main():
    rows, guard, files = clip_planting([*road_rows(), *hardscape_rows(), *planting_rows(), *beds_rows(), *tree_rows()])
    keys = [p["component_id"] for _,p in rows]
    assert len(keys) == len(set(keys))
    assert all(g.is_valid and not g.is_empty for g,_ in rows)
    assert all(set(p["evidence"]) <= EVIDENCE.keys() for _,p in rows)
    assert all(g.intersection(guard).area < .001 for g,p in rows if p["action"] == "planting_domain")
    assert all(not guard.covers(g) for g,p in rows if p["action"] == "place_candidate")
    assert all(SCOPE.buffer(.002).covers(g) for g,p in rows if g.geom_type != "LineString")
    exclusive = [g for g,p in rows if p["action"] == "planting_domain" and p["role"] in ("canopy_group", "open_lawn")]
    upper_overlap = sum(g.area for g in exclusive) - shapely.union_all(exclusive).area
    assert abs(upper_overlap) < .001
    counts = Counter(p["role"] for _,p in rows)
    actions = Counter(p["action"] for _,p in rows)
    old_chm = [row for row in read(CHM)["points"] if SCOPE.covers(Point(row["xy_z_m"][:2]))]
    terrain_inputs = {path.relative_to(V02).as_posix(): sha(path) for path in files}
    geojson = {"type":"FeatureCollection", "name":"R16 园林实景参考分区", "geometry_revision":REVISION,
               "coordinate_reference":COORDINATES, "site_boundary":mapping(SCOPE), "evidence_file":"evidence.json",
               "feature_action_counts":actions,
               "features":[{"type":"Feature", "id":p["component_id"], "properties":p,
                            "geometry":mapping(shapely.orient_polygons(g))} for g,p in rows]}
    write("R16园林实景参考分区.geojson", geojson)
    write("R16园林根脚保留域.geojson", {"type":"FeatureCollection", "coordinate_reference":COORDINATES,
          "features":[{"type":"Feature", "id":"R16/LANDSCAPE/ROOT-KEEPOUT",
                       "geometry":mapping(shapely.orient_polygons(guard)),
                       "properties":{"role":"tree_and_shrub_root_keepout", "status":"inferred",
                                     "use":"包含硬地候选、室外接地、四楼本体、路线保留带和待核历史池域。只用于取证控制并随保存版复查。"}}]})
    write("evidence.json", {"study":"中山大学广州校区南校园，丰盛堂、伍沾德堂、伍舜德图书馆和岭南堂",
          "as_of_date":"2026-12-12", "geometry_revision":REVISION, "coordinate_reference":COORDINATES,
          "building_codes":{"000010":576,"000011":586,"000037":583,"000038":577},
          "evidence_states":{"documented":"来源直接标识或冻结工程水平线；各属性另注明尺度状态。",
                             "photo_estimated":"按航片或近照读取范围、方向或可见形态。",
                             "inferred":"未实测的株位、模型尺寸、覆盖率、株数、地下或遮挡补全。"},
          "sources":asset_register(), "road_and_site_conflicts":CONFLICTS,
          "project_keepout_mask_input_sha256":terrain_inputs,
          "r09_chm_in_scope_stat":{"count":len(old_chm),"max_m":max(r["height_m"] for r in old_chm),
              "point_ids":[r["id"] for r in old_chm], "status":"model_reference_only"},
          "checks":{"feature_counts":counts,"action_counts":actions,"valid_geometries":len(rows),
                    "root_keepout_plan_m2":round(guard.area,1),"planting_domain_overlap_root_keepout_m2":0,
                    "primary_canopy_and_lawn_domain_overlap_m2":round(upper_overlap,6),
                    "place_candidate_overlap_root_keepout":0,
                    "point_uncertainty":"树候选可偏离真实树脚 4–5 m；以宽冠视觉与地面支承优先。"},
          "photo_policy":"原图、原 PDF、私人判读底图仅在工作目录。可随项目归档的是判读数据、报告、无底图示意和原始资料链接。"})
    print(len(rows), dict(counts), dict(actions), flush=True)


if __name__ == "__main__":
    main()
