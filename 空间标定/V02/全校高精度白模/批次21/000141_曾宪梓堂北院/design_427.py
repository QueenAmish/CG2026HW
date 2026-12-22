"""Record the drawing controls and the proposed, building-specific 427 layout."""
from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from shapely.geometry import Point, Polygon, shape


HERE = Path(__file__).resolve().parent
REPO = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parents[4]
PROJECT = REPO / "空间标定/V02"
ASSIGNMENT = PROJECT / "全校高精度白模/批次21/000141_曾宪梓堂北院"
FROZEN = json.loads((ASSIGNMENT / "campus_input.json").read_text(encoding="utf-8"))
TERRAIN = json.loads(gzip.decompress((ASSIGNMENT / "terrain_input.json.gz").read_bytes()))
BUILDINGS = json.loads((PROJECT / "M2-全校园体量/校内空间数据.json").read_text(encoding="utf-8"))["mass_outlines"]
CORNERS = FROZEN["frozen_plan"]["coordinates"][0]
ANCHOR = np.array(CORNERS[2])
TOWARD_EAST = np.array(CORNERS[1]) - ANCHOR
LENGTH = float(np.linalg.norm(TOWARD_EAST))
U = TOWARD_EAST / LENGTH
V = np.array([-U[1], U[0]])

# Coordinates digitized manually from the full 2022 planning crop. Two ground-level
# corners of the rectangular main body provide the local origin and bearing.
PLAN_WALL_SW = np.array([201.0, 409.0])
PLAN_WALL_SE = np.array([867.0, 552.0])
PIXEL_U = (PLAN_WALL_SE - PLAN_WALL_SW) / np.linalg.norm(PLAN_WALL_SE - PLAN_WALL_SW)
PIXEL_V = np.array([PIXEL_U[1], -PIXEL_U[0]])
METRES_PER_PIXEL = LENGTH / np.linalg.norm(PLAN_WALL_SE - PLAN_WALL_SW)
PLAN_WEST = [[139, 260], [107, 208], [125, 112], [176, 78], [275, 100], [307, 151], [277, 290]]
PLAN_EAST = [[840, 411], [870, 273], [930, 238], [1027, 259], [1057, 313], [1035, 407], [988, 441]]
BODY_DEPTH = 16.65
ENTRY_U = 22.9
LEVELS = [14.80, 18.16, 21.48, 24.80, 28.12, 31.55]
EAVE = 31.56
PARAPET = 32.04
TOP = 34.42

PRIVATE_URLS = {
    "cloud-n-01.jpg": "https://p9.itc.cn/q_70/images03/20220326/d50804def65a41318a68a367b296a29c.jpeg",
    "cloud-n-02.jpg": "https://p7.itc.cn/q_70/images03/20220326/4e6b87f009e14c8cae40b41d2500a0f0.jpeg",
    "cloud-s-02.jpg": "https://p1.itc.cn/q_70/images03/20220326/aaa45d3720ad444a8632f0c0191ade1e.jpeg",
    "history-n.jpg": "https://www.sysu.edu.cn/__local/C/2E/AA/7C12C383CC43333E273765C3201_8B68CCB5_144BE.jpg?e=.jpg",
    "retired2024.jpg": "https://lifesciences.sysu.edu.cn/sites/default/files/inline-images/1_26.jpg",
    "fire911.jpg": "https://sbc.sysu.edu.cn/sites/default/files/inline-images/911.jpg",
    "fire912.jpg": "https://sbc.sysu.edu.cn/sites/default/files/inline-images/912.jpg",
    "labvisit2020.jpeg": "https://lifesciences.sysu.edu.cn/sites/default/files/inline-images/image-20231226151717-2.jpeg",
}
PLAN_2022 = "https://ghzyj.gz.gov.cn/attachment/7/7204/7204772/8689540.jpg"
LIFT_2023 = (
    "https://zhengxin-pub.cdn.bcebos.com/tender/fed376d3ffcd7906850901c997ed12c4/"
    "%E8%A1%8C%E6%94%BF%E9%87%87%E8%B4%AD2023-21%EF%BC%9A%E4%B8%AD%E5%B1%B1%E5%A4%A7%E5%AD%A6"
    "%E5%9B%BD%E5%86%85%E9%87%87%E8%B4%AD%E5%90%88%E5%90%8C%EF%BC%88%E9%80%9A%E7%94%A8%E8%B4%A7"
    "%E7%89%A9%E7%B1%BB%EF%BC%89%2B%E8%B4%A723-106-1.pdf"
)


def local_to_world(uv):
    point = ANCHOR + U * uv[0] + V * uv[1]
    return [round(float(coord), 5) for coord in point]


def world_to_local(xy):
    offset = np.asarray(xy[:2]) - ANCHOR
    return [round(float(offset @ axis), 6) for axis in (U, V)]


def plan_to_local(point):
    offset = np.asarray(point) - PLAN_WALL_SW
    return [round(float(offset @ axis * METRES_PER_PIXEL), 3) for axis in (PIXEL_U, PIXEL_V)]


def sha256(file):
    return hashlib.sha256(file.read_bytes()).hexdigest() if file.is_file() else None


def source(identifier, title, url, date, details, *, path=None, children=None):
    record = {
        "id": identifier,
        "title": title,
        "url": url,
        "date": date,
        "detail": details,
        "redistribution": "以出处链接定位。原图与底图仅在本地工作取证。",
    }
    if path:
        record["sha256"] = sha256(path)
    if children:
        record["image_urls"] = {name: PRIVATE_URLS[name] for name in children}
        record["image_sha256"] = {name: sha256(HERE / "private" / name) for name in children}
    return record


def sources():
    prior = HERE.parent / "life284/private"
    private = HERE / "private"
    return [
        source("427-ID", "中山大学无线校园网覆盖", "https://inc.sysu.edu.cn/article/481", "2021/网页更新日以来源为准",
               "427栋曾宪梓北院、425栋生科院南院；与415、408和478分列。"),
        source("427-OPEN", "中大新闻网《中大建筑匾额的前世今生》",
               "https://www.sysu.edu.cn/news/info/2161/637151.htm", "2014；照片拍摄日未见",
               "1990-11-11曾宪梓堂落成。页中照片可识同一深廊、绿瓦檐、方柱、双匾和西段竖墩。云游页重刊同一画面。",
               children=["history-n.jpg"]),
        source("427-PLAN2019", "生科楼群2019建设工程规划批后公布", "https://ghzyj.gz.gov.cn/attachment/6/6872/6872821/7590395.jpg",
               "2019-12-30", "穗规划资源建证〔2019〕6581号原图。既有427、425、415的名称、相对位置及427北端两处多边突出。保留现状附体线索，不作为单栋全套施工图。",
               path=prior / "plan2019.jpg"),
        source("427-PLAN2022", "生科楼群调整批后公布原图", PLAN_2022, "2022-06-30",
               "穗规划资源业务函〔2022〕8395号。北院、南院和原生科院各标6层。427主体矩形两端的多边外凸与2019底图一致。南庭院两侧环路和对开轴向可追踪。",
               path=prior / "change2022.jpg"),
        source("427-FORECOURT", "两院空地消防训练与广场", "https://sbc.sysu.edu.cn/node/722", "2021-09",
               "原图列示庭院硬质铺地、树下绿带、边石和对面门廊背景；图中右上圆柱属于两院场景的另一门廊，不能用于北院门柱。",
               children=["fire911.jpg", "fire912.jpg"]),
        source("427-COURT2025", "生科院2025消防演练通知", "https://lifesciences.sysu.edu.cn/zh-hans/node/5276",
               "2025-09-12", "演练位于曾宪梓堂南、北院之间广场，培训会场另在408栋，证实两处功能和场所分开。"),
        source("427-ROAD2022", "总务部、保卫处2022部分道路围蔽图和交通通告", "https://zwc.sysu.edu.cn/article/485",
               "2022-05", "明示两院西侧先后相接，再接园南路；围蔽图上和425南院、415生科院、478、408能互相辨认。蓝色车辆线表示施工期间组织。",
               path=private / "road2022.pdf"),
        source("427-FRONT2022", "生科院云上游，北院素描与照片",
               "https://www.sohu.com/a/532886210_121124292", "2022-03-26；图片可能早于刊发",
               "站1北院标题前图7、图8。图8为可量读的地面照片，图7为辅助定位的素描；随后图9、10是425， 425的瓦顶门廊不可错用。",
               children=["cloud-n-01.jpg", "cloud-n-02.jpg", "cloud-s-02.jpg"]),
        source("427-FRONT2019", "2019生命科学学院实验室管理课件右下原地旅行照片",
               "https://szmed.sysu.edu.cn/sites/default/files/2022-11/%E7%94%9F%E5%91%BD%E7%A7%91%E5%AD%A6%E5%AD%A6%E9%99%A2%E5%AE%9E%E9%AA%8C%E5%AE%A4%E5%AE%89%E5%85%A8%E7%AE%A1%E7%90%86%EF%BC%88%2020190328%EF%BC%89.pdf#page=20",
               "2019-03-28；原照片拍摄时间待核",
               "第20页右图与北院2024入口照片的双匾和方柱一致。看清中轴多面前凸的白砖窗间墙、门厅深处剪影与无遮挡宽梯。叠字1993与校方北院1990的落成记录冲突，以校史日期为准。",
               path=private / "safety2019.pdf"),
        source("427-FRONT2024", "生科院退休教职工北院合影",
               "https://lifesciences.sysu.edu.cn/zh-hans/article/4239", "拍摄2024-01-15；发布2024-02-22",
               "从南庭院近正对主门。门柱427牌、成幅平挑雨篷、柱位、连续宽踏步、实心栏板压顶、回折墙面和门内两侧玻璃门可辨。边级读数近10级。",
               children=["retired2024.jpg"]),
        source("427-AIR2024", "中大校园航拍《中山大学广州校区（南校园）》", "https://www.bilibili.com/video/BV12mydYWE2o/?t=198.5",
               "2024", "03:17.5–03:20.0从东偏北沿长轴至西看。右于曾宪梓堂字幕的是427，在生物楼415西侧且在425北侧；宜用03:19.0右侧放大读东山墙、南排窗、西端屋面亮板和周边短坡檐。"),
        source("427-ESRI", "Esri World Imagery正射425/427区域", "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/19/227558/427135",
               "影像采集日待核", "与相邻图块 mosaics 同看。427南面主入口与庭院南北步道对正；北端高差及端部轮廓受树冠、屋面视差影响。约略配准用于平面关系。",
               path=private / "esri19-227558-427135.jpg"),
        source("427-GOOGLE", "Google航片区域图块", "https://mt1.google.com/vt/lyrs=s&x=854270&y=455117&z=20",
               "影像采集日待核", "独立图块组。屋面分为外圈短坡、顶部平台、中央多个附房或设备盖。朝南前厅外伸、环路和庭院圆形节点可辨，影像和冻结投影有偏差。",
               path=private / "google20-455117-854270.jpg"),
        source("427-2018", "生科院搬迁工作纪实（三）",
               "https://lifesciences.sysu.edu.cn/zh-hans/article/1454", "2018-11-23",
               "首层101由讲学厅改作实验用房，北院延续学院科研用途。与2017同栋室号活动互证。"),
        source("427-101PRE", "生科院2017形势与政策教育课", "https://lifesciences.sysu.edu.cn/zh-hans/article/1384",
               "2017-09-26", "曾宪梓堂北院101课室曾用于公开讲授。用于区分时期。"),
        source("427-101POST", "学院仪器目录，427栋101室", "https://sklbc.sysu.edu.cn/article/356",
               "2021-10-28", "校方证实101改作仪器空间。仅用于建筑用途和外观范围。"),
        source("427-VISIT2020", "北院参访及504室、中央走廊",
               "https://lifesciences.sysu.edu.cn/zh-hans/article/595", "拍摄2020-01-16；刊发2020-01-22",
               "四联图的左下可读504门牌，室内三扇吊柜。右两图显示双侧走廊、木门和门套、墙面展示窗、踢脚、端部高亮玻璃、顶槽、灯具。房间朝向和尺寸不明。",
               children=["labvisit2020.jpeg"]),
        source("427-ORAL", "生科院校友黄家兴老师访谈",
               "https://lifesciences.sysu.edu.cn/zh-hans/node/1322", "2018",
               "口述忆及北院1991年落成、南院1993年建成。1991与新闻网具体落成典礼日不一致，引用新闻日期并在依据说明中保留冲突。"),
        source("427-106", "学院仪器目录，北院一楼106室", "https://lifesciences.sysu.edu.cn/zh-hans/node/3152",
               "2019-11-22", "证实106是一层仪器用房；不提供房间落位或平面。"),
        source("427-117", "学院仪器目录，北院117室及内室", "https://lifesciences.sysu.edu.cn/zh-hans/article/3176",
               "2018-08-24", "公开资料区分117内室。117外间仪器地址亦见学院同类页面 /zh-hans/node/3179。"),
        source("427-LIFT", "中山大学2023部分楼宇电梯更换采购合同", LIFT_2023 + "#page=4",
               "2023", "PDF第4页五层五站五门和第20页T3北院条目为同一825kg单台客梯。具体停靠的层号、井道方位和第六层处理无楼层表。",
               path=private / "lift2023.pdf"),
        source("427-COFFEE", "生科院南北院修缮交流", "https://lifesciences.sysu.edu.cn/zh-hans/article/5010",
               "2025-01-06", "记录南北院实验室及计划中的会议休息空间。规划意向不作为已落地房间。"),
        source("425-BOUNDARY", "总务部425栋南院2026施工", "https://zwc.sysu.edu.cn/article/886", "2026-05-08",
               "工程明确只标425。附图证明425的6F和邻接路线，北院本体不纳入本次425改造。", path=private / "renov2026.pdf"),
    ]


def room(identifier, name, use, bounds, family, side, *, state="inferred", refs=None):
    if side == "south":
        door = [round((bounds[0] + bounds[2]) / 2, 3), bounds[3]]
    elif side == "north":
        door = [round((bounds[0] + bounds[2]) / 2, 3), bounds[1]]
    else:
        door = None
    return {"id": identifier, "name": name, "use": use, "uv_bounds_m": bounds, "door_uv": door,
            "state": state, "placement_state": "inferred", "fixtures": family, "source_ids": refs or []}


def levels_and_rooms():
    return {
        "L1": [
            room("L1-101", "101仪器用房", "instrument", [1.0, .55, 10.35, 7.2], ["封闭式设备外壳", "仪器工作桌", "座椅", "储柜"], "south",
                 state="documented", refs=["427-2018", "427-101POST"]),
            room("L1-106", "106测量仪器室", "instrument", [10.35, .55, 16.05, 7.2], ["台式仪器白模", "分段实验台", "台下柜", "工作凳"], "south",
                 state="documented", refs=["427-106"]),
            room("L1-FOYER", "南入口门厅", "entry", [16.05, .55, 29.65, 7.2], ["墙面铭牌", "接待台", "靠墙候坐", "公告板"], None,
                 refs=["427-FRONT2022", "427-FRONT2024"]),
            room("L1-117", "117共享仪器室", "instrument", [29.65, .55, 39.8, 7.2], ["台式成像仪外壳", "仪器台", "高柜", "座椅"], "south",
                 state="documented", refs=["427-117"]),
            room("L1-117A", "117内室", "instrument", [39.8, .55, 46.65, 7.2], ["显微镜外形", "防振台", "显示终端", "边柜"], "south",
                 state="documented", refs=["427-117"]),
            room("L1-SUPPORT", "共享仪器接待", "office", [46.65, .55, 50.8, 7.2], ["工作桌", "柜", "等候椅"], "south"),
            room("L1-WASH", "首层卫生间", "sanitary", [8.05, 9.7, 13.15, 16.1], ["洗手盆", "隔板", "便器", "镜"], "north"),
            room("L1-PREP", "样品准备室", "prep", [13.15, 9.7, 20.2, 16.1], ["通用工作台", "浅洗手池", "转运车", "工具柜"], "north"),
            room("L1-LIFT", "首层梯厅", "circulation", [20.2, 9.7, 28.45, 16.1], ["客梯层站", "引导板"], None,
                 refs=["427-LIFT"]),
            room("L1-STORE", "仪器耗材库", "store", [28.45, 9.7, 34.15, 16.1], ["组合货架", "搬运车", "收纳箱"], "north"),
            room("L1-OFFICE", "公共仪器管理室", "office", [34.15, 9.7, 43.35, 16.1], ["工作桌椅", "档案柜", "显示终端"], "north"),
        ],
        "L2": [
            room("L2-GEN", "通用科研实验室", "lab", [.55, .55, 12.35, 7.2], ["中央工作岛", "窗下工作台", "浅洗池", "储物柜"], "south"),
            room("L2-OPS", "科研办公与记录", "office", [12.35, .55, 20.2, 7.2], ["双工位桌椅", "矮柜", "书架"], "south"),
            room("L2-MEET", "小组研讨室", "meeting", [20.2, .55, 27.1, 7.2], ["会议桌", "八张椅", "白板", "储柜"], "south"),
            room("L2-PREP", "教学准备及演示", "prep", [27.1, .55, 36.7, 7.2], ["边台", "演示桌", "收纳柜", "板面"], "south"),
            room("L2-SHARED", "共享测量用房", "instrument", [36.7, .55, 50.8, 7.2], ["仪器台", "设备外壳", "显示器", "工作凳"], "south"),
            room("L2-STOCK", "普通耗材储存", "store", [8.05, 9.7, 13.5, 16.1], ["搁板货架", "收纳箱", "小车"], "north"),
            room("L2-WC", "二层卫生间", "sanitary", [13.5, 9.7, 20.2, 16.1], ["便器与隔间", "洗手盆", "镜"], "north"),
            room("L2-SUP", "办公及档案", "office", [28.45, 9.7, 36.0, 16.1], ["档案柜", "工作桌", "座椅"], "north"),
            room("L2-INSTR", "仪器准备室", "prep", [36.0, 9.7, 43.35, 16.1], ["维护台", "工具柜", "收纳车"], "north"),
        ],
        "L3": [
            room("L3-OBS", "生物观察室", "lab", [.55, .55, 13.55, 7.2], ["成排工作台", "普通显微镜外形", "坐凳", "分类柜"], "south"),
            room("L3-COMP", "影像阅片与数据室", "office", [13.55, .55, 20.2, 7.2], ["工作站桌椅", "显示屏", "文件柜"], "south"),
            room("L3-STUDY", "小组交流", "meeting", [20.2, .55, 28.2, 7.2], ["组合桌椅", "板面", "侧柜"], "south"),
            room("L3-LAB", "科研工作室", "lab", [28.2, .55, 41.7, 7.2], ["独立操作台", "储柜", "工作凳", "浅洗手池"], "south"),
            room("L3-ADM", "科研资料室", "office", [41.7, .55, 50.8, 7.2], ["阅读桌椅", "高书柜", "平柜"], "south"),
            room("L3-PREP", "玻璃器皿准备及存放", "prep", [8.05, 9.7, 14.8, 16.1], ["边台", "清洗池", "玻璃柜"], "north"),
            room("L3-WC", "三层卫生间", "sanitary", [14.8, 9.7, 20.2, 16.1], ["隔间和便器", "洗手台"], "north"),
            room("L3-STORE", "科研资料库", "store", [28.45, 9.7, 34.2, 16.1], ["档案柜", "平车", "步梯"], "north"),
            room("L3-OPS", "设备值班", "office", [34.2, 9.7, 43.35, 16.1], ["桌椅", "值班柜", "公告板"], "north"),
        ],
        "L4": [
            room("L4-DRY", "普通教学实验室", "lab", [.55, .55, 15.9, 7.2], ["双排工作岛", "凳", "壁柜", "教学板"], "south"),
            room("L4-TEACH", "教学辅导室", "meeting", [15.9, .55, 25.1, 7.2], ["移动课桌", "椅", "教师桌", "板面"], "south"),
            room("L4-PUBLIC", "共享工作室", "office", [25.1, .55, 33.45, 7.2], ["四工位桌椅", "公共柜"], "south"),
            room("L4-LAB", "普通实验室", "lab", [33.45, .55, 46.0, 7.2], ["台岛", "壁台", "水池", "台下柜"], "south"),
            room("L4-CLEAN", "清洁储藏", "store", [46.0, .55, 50.8, 7.2], ["工具柜", "清洁架", "拖布池"], "south"),
            room("L4-WC", "四层卫生间", "sanitary", [8.05, 9.7, 13.0, 16.1], ["厕隔和便器", "盆", "镜"], "north"),
            room("L4-STORE", "教学耗材库", "store", [13.0, 9.7, 20.2, 16.1], ["搁板货架", "小车", "带盖箱"], "north"),
            room("L4-PREP", "试教和器材准备", "prep", [28.45, 9.7, 38.15, 16.1], ["工作台", "器材柜", "转运车"], "north"),
            room("L4-OPS", "实验教学管理", "office", [38.15, 9.7, 43.35, 16.1], ["工作桌椅", "档案柜"], "north"),
        ],
        "L5": [
            room("L5-504", "504科研实验室", "lab", [.55, .55, 10.15, 7.2], ["三扇吊柜", "窗下边台", "通用工作岛", "椅"], "south", state="documented", refs=["427-VISIT2020"]),
            room("L5-READ", "资料阅览", "study", [10.15, .55, 20.2, 7.2], ["开放书架", "双组阅览桌椅", "文件柜"], "south"),
            room("L5-MEET", "课题组交流室", "meeting", [20.2, .55, 31.9, 7.2], ["长会议桌", "座椅", "展示板", "屏幕"], "south"),
            room("L5-OFF", "教师科研办公", "office", [31.9, .55, 42.55, 7.2], ["工位桌椅", "书架", "文件柜"], "south"),
            room("L5-PRP", "临时设备周转", "prep", [42.55, .55, 50.8, 7.2], ["短操作台", "货架", "推车"], "south"),
            room("L5-WC", "五层卫生间", "sanitary", [8.05, 9.7, 13.15, 16.1], ["便器", "盆", "隔板"], "north"),
            room("L5-ARCH", "仪器附件资料库", "store", [13.15, 9.7, 20.2, 16.1], ["货架", "档案柜"], "north"),
            room("L5-CORE", "五层上行梯厅", "circulation", [20.2, 9.7, 28.45, 16.1], ["通L6的实体梯段及防护", "五层电梯厅"], None),
            room("L5-WORK", "数据整理室", "office", [28.45, 9.7, 37.25, 16.1], ["电脑桌椅", "矮书柜"], "north"),
            room("L5-HVAC", "设备配套用房", "plant", [37.25, 9.7, 43.35, 16.1], ["电控柜外壳", "空气处理箱体", "维修工作台"], "north"),
        ],
        "L6": [
            room("L6-STORE", "屋面周转及储物", "store", [20.15, 3.35, 27.1, 7.25], ["器材柜", "货架", "提箱"], "south"),
            room("L6-PLANT", "屋面设备用房", "plant", [27.1, 3.35, 36.5, 7.25], ["机柜和空气处理外壳", "维修桌", "支承"], "south"),
            room("L6-PREP", "维护值守间", "office", [28.35, 9.65, 36.5, 14.0], ["值守桌椅", "立柜", "储物层架"], "north"),
        ],
    }


def ground_function():
    triangles = np.asarray(TERRAIN["vertices"])[np.asarray(TERRAIN["faces"])]
    q0, q1, q2 = (triangles[:, index, :] for index in range(3))
    a, b = (q1 - q0)[:, :2], (q2 - q0)[:, :2]
    denominator = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]

    def ground_at(u, v):
        p = ANCHOR + U * u + V * v
        delta = p - q0[:, :2]
        w1 = (delta[:, 0] * b[:, 1] - delta[:, 1] * b[:, 0]) / denominator
        w2 = (a[:, 0] * delta[:, 1] - a[:, 1] * delta[:, 0]) / denominator
        matches = np.flatnonzero((w1 >= -1e-8) & (w2 >= -1e-8) & (w1 + w2 <= 1.0 + 1e-8))
        if matches.size == 0:
            return None
        i = matches[0]
        return round(float((1.0 - w1[i] - w2[i]) * q0[i, 2] + w1[i] * q1[i, 2] + w2[i] * q2[i, 2]), 5)

    return ground_at


def create_data():
    west = [plan_to_local(p) for p in PLAN_WEST]
    east = [plan_to_local(p) for p in PLAN_EAST]
    # A short overlap permits a built junction to the main structure after registration.
    main = [[0.0, 0.0], [round(LENGTH, 5), 0.0], [round(LENGTH, 5), BODY_DEPTH], [0.0, BODY_DEPTH]]
    porch = [[15.3, -3.7], [30.5, -3.7], [30.5, 0.02], [15.3, 0.02]]
    light = [[19.65, 3.15], [36.75, 3.15], [36.75, 14.45], [20.0, 14.45], [20.0, 9.5], [19.65, 9.5]]
    outlines = [("primary", main, "documented", "427-PLAN2022"),
                ("west_projection", west, "inferred", "427-PLAN2022"),
                ("east_projection", east, "inferred", "427-PLAN2022"),
                ("south_porch", porch, "photo_estimated", "427-FRONT2024"),
                ("L6_setback", light, "inferred", "427-AIR2024")]
    areas = {}
    data = {"part_id": FROZEN["part_id"], "entity_id": FROZEN["entity_id"], "geometry_revision": FROZEN["geometry_revision"],
            "drawing_revision": "427-display-study-01", "stage": "资料预审",
            "coordinate_system": FROZEN["coordinates"],
            "axes": {"anchor_xy_m": ANCHOR.tolist(), "u_unit": U.tolist(), "v_unit": V.tolist()},
            "registration": {"source_id": "427-PLAN2022", "crop_relative_full_image": [0.605, 0.145, 0.953, 0.389],
                             "crop_wall_pixels": [PLAN_WALL_SW.tolist(), PLAN_WALL_SE.tolist()],
                             "metres_per_pixel": METRES_PER_PIXEL, "condition": "主墙体量尺度从冻结长边传递；附翼相对定位。规划图没有单栋坐标控制点。",
                             "projection_source_pixels": {"west": PLAN_WEST, "east": PLAN_EAST}},
            "frozen_outline_world_xy_m": CORNERS, "frozen_roof_z_m": FROZEN["display_roof_z_m"],
            "outlines": {name: {"local_uv_m": polygon, "world_xy_m": [local_to_world(x) for x in polygon],
                                  "state": state, "source_id": ref}
                         for name, polygon, state, ref in outlines},
            "levels": [{"id": f"L{i}", "floor_z_m": z, "state": "inferred"} for i, z in enumerate(LEVELS, 1)],
            "height_m": {"south_canopy_top_z": 18.45, "main_eave_z": EAVE, "roof_parapet_z": PARAPET, "highest_candidate_z": TOP,
                         "west_appendage_eave_z": 21.48, "east_appendage_eave_z": 21.48, "state": "inferred"},
            "south_entry": {"porch_center_u_m": ENTRY_U, "stair_edges_uv_m": [[13.9, -8.0], [31.9, -3.7]],
                            "steps": 10, "tread_m": .36, "riser_m": .155, "lowest_approach_z_m": 13.25,
                            "canopy_support_u_m": [16.05, 20.25, 25.6, 29.75], "approx_opening_u_m": [[17.5, 20.0], [25.85, 28.6]],
                            "state": "photo_estimated", "source_ids": ["427-FRONT2024", "427-FRONT2022", "427-ESRI", "427-GOOGLE"]},
            "roof_zones": [{"id": "R-EDGE", "type": "perimeter_eave", "local_uv_m": [[-.97, -.96], [52.3, 17.55]], "state": "photo_estimated"},
                           {"id": "R-DECK", "type": "flat_deck", "local_uv_m": [[1.35, 1.4], [49.8, 15.35]], "state": "photo_estimated"},
                           {"id": "R-W-CAP", "type": "western_low_cover", "local_uv_m": [[9.5, 2.7], [15.8, 8.9]], "state": "photo_estimated"},
                           {"id": "R-E-BOX", "type": "roof_equipment", "local_uv_m": [[38.15, 4.1], [45.3, 12.7]], "state": "photo_estimated"}],
            "elevation_bays": {
                "south": {"centres_m": [2.1, 6.3, 10.45, 14.6, 18.75, 23.25, 28.2, 32.45, 36.7, 40.95, 45.2, 49.4],
                          "centre_condition": "浅八角面中心窗带；石质平门廊与两匾", "west_state": "photo_estimated", "east_state": "inferred"},
                "north": {"centres_m": [9.9, 14.4, 18.8, 23.25, 27.9, 32.3, 36.8, 41.15], "condition": "北面墙中段采用房间跨度推定，下段两端各有多边附体", "state": "inferred"},
                "east": {"centres_m": [8.75], "condition": "素面端墙窄孔竖向对齐，图读4排；北端附体下两层", "state": "photo_estimated"},
                "west": {"centres_m": [5.6, 11.8], "condition": "主端墙窄窗和后部多边附体，窗位逐处推定", "state": "inferred"},
            },
            "stairs": {"west": {"uv_bounds_m": [.45, 9.70, 8.05, 16.15], "reach_levels": ["L1", "L2", "L3", "L4", "L5"]},
                       "east": {"uv_bounds_m": [43.35, 9.70, 50.85, 16.15], "reach_levels": ["L1", "L2", "L3", "L4", "L5"]},
                       "roof": {"uv_bounds_m": [20.2, 9.7, 28.35, 14.4], "reach_levels": ["L5", "L6"]},
                       "layout_state": "inferred"},
            "lift": {"uv_bounds_m": [20.55, 11.15, 22.95, 13.85], "served_levels_candidate": ["L1", "L2", "L3", "L4", "L5"],
                     "stops": 5, "stops_state": "documented", "served_levels_position_state": "inferred", "source_ids": ["427-LIFT"]},
            "room_plans": levels_and_rooms()}
    for name, outline, state, ref in outlines:
        geometry = Polygon(outline)
        if not geometry.is_valid:
            raise ValueError(f"Invalid polygon {name}")
        areas[name] = round(geometry.area, 3)
    main_union = Polygon(main).union(Polygon(west)).union(Polygon(east))
    data["area_m2"] = {**areas, "candidate_wall_union": round(main_union.area, 3), "frozen_outline": FROZEN["frozen_plan_area_m2"]}
    for naming, poly in (("west", west), ("east", east)):
        if not Polygon(main).intersects(Polygon(poly)):
            raise ValueError(f"{naming} appendage misses the main building")
    site_samples = [
       ("STREET-JOIN", ENTRY_U, -17.7, None),
       ("COURT-MID", ENTRY_U, -12.4, 13.04),
       ("STAIR-FOOT", ENTRY_U, -8.0, 13.25),
       ("APPROACH-E", 31.65, -8.0, 13.25),
       ("APPROACH-W", 14.65, -8.0, 13.25),
       ("PLINTH-SW", 1.0, -.28, None),
       ("PLINTH-SE", 50.8, -.28, None),
       ("PLINTH-W", -.24, 4.0, None),
       ("PLINTH-E", 51.55, 5.2, None),
       ("PLINTH-N", 32.8, 16.87, None),
       ("APPENDAGE-W", 0.1, 23.9, None),
       ("APPENDAGE-E", 54.7, 21.8, None),
    ]
    ground = ground_function()
    data["site_samples"] = [
       {"id": ident, "uv": [u, v], "xy_m": local_to_world([u, v]), "frozen_z_m": ground(u, v),
        "candidate_z_m": z if z is not None else ground(u, v)}
       for ident, u, v, z in site_samples]
    data["section"] = [{"v_m": round(v, 2), "frozen_z_m": ground(ENTRY_U, v)}
                       for v in np.arange(-20, 32.01, 0.25)]
    frozen_shape = shape(FROZEN["frozen_plan"])
    local_rows = []
    targets = {
        "000140": "415 生物楼", "000173": "425 曾宪梓堂南院", "000270": "478 贺丹青堂",
        "000271": "475 马文辉堂", "000284": "408 生命科学楼1号楼", 
    }
    for entry in BUILDINGS:
        number = entry["part_id"][-6:]
        if number not in targets:
            continue
        if entry["shape"]["type"] != "Polygon":
            continue
        local_rows.append({"part_id": entry["part_id"], "name": targets[number],
                           "uv": [world_to_local(p) for p in entry["shape"]["coordinates"][0]],
                           "frozen_separation_m": round(frozen_shape.distance(shape(entry["shape"])), 3)})
    data["nearby_buildings"] = local_rows
    data["nearby_roads"] = [{"name": x.get("name") or x["osm_id"],
                             "uv": [world_to_local(p) for p in x["geometry_local"]["coordinates"]]}
                            for x in FROZEN["nearby_roads"]]
    return data


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    design = create_data()
    write_json(HERE / "开工图坐标.json", design)
    evidence = {
        "schema": "campus-building-evidence",
        "part_id": FROZEN["part_id"],
        "entity_id": FROZEN["entity_id"],
        "geometry_revision": FROZEN["geometry_revision"],
        "assignment": "21/north141",
        "survey_date": "2026-12-04",
        "stage": "R02_review_submission",
        "records": sources(),
        "findings": [
            {"claim": "北院是427栋，1990-11-11落成，现为生命科学学院科研建筑。",
             "state": "documented", "source_ids": ["427-ID", "427-OPEN", "427-PLAN2019", "427-2018"]},
            {"claim": "主口朝南偏西，对425之间广场，门廊为平直宽挑和四方柱；西侧道路连续接园南路。",
             "state": "documented", "source_ids": ["427-FRONT2024", "427-FORECOURT", "427-ROAD2022", "427-ESRI", "427-GOOGLE"]},
            {"claim": "规划原图标6层；五站客梯只支持其中五层，照片三方向可见主体全高五层。",
             "state": "documented", "source_ids": ["427-PLAN2022", "427-LIFT", "427-FRONT2022", "427-AIR2024"]},
            {"claim": "连续五层加中段屋面退台作为第六层候选。局部抬升标高、室内布局和客梯具体停层为推定。",
             "state": "inferred", "source_ids": ["427-PLAN2022", "427-LIFT", "427-AIR2024", "427-ESRI"]},
            {"claim": "独立轮廓候选加入规划图两端外凸多边形。端体边界有图读约束，准确墙脚、分层和屋面高度待核。",
             "state": "photo_estimated", "source_ids": ["427-PLAN2019", "427-PLAN2022", "427-ESRI", "427-GOOGLE"]},
            {"claim": "101（2018改造、2021仪器室）、106、117/117内室及五层504的公开用途确认，房间布局及多数陈设按用途推定。",
             "state": "documented", "source_ids": ["427-101PRE", "427-2018", "427-101POST", "427-106", "427-117", "427-VISIT2020"]},
        ],
        "entry_historical_candidate": {
            "source_id": "427-FRONT2019",
            "pedestal": {"state": "photo_estimated", "present_day_status": "待核"},
            "bust": {"state": "inferred", "person_identity": "待核", "side_and_back": "待同物图",
                     "collection": "427 旧照陈设候选", "default_hidden": True, "in_campus_model": False}
        },
        "sketch": "开工图坐标.json",
        "included_reference_files": "无原图分发。人工草图为本项目绘制。",
    }
    write_json(HERE / "evidence.json", evidence)
    print("main/appendages area", design["area_m2"])
    print("site", [(s["id"], s["frozen_z_m"], s["candidate_z_m"]) for s in design["site_samples"]])




