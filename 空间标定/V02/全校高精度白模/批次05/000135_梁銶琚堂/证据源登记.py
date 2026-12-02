from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


HERE = Path(__file__).resolve().parent
PRIVATE = HERE / "取证暂存"
SYSU = "中山大学"
FOUNDATION = "中山大学教育发展基金会"
FOUNDATION_STORY = "https://edf-edaao.sysu.edu.cn/article/585"
PROTECTION_P69 = "https://www.haizhu.gov.cn/gzhzgh/attachment/7/7431/7431216/9000395.pdf#page=69"
OPERATING_LIST = "https://zwc.sysu.edu.cn/sites/default/files/2026-01/%E9%99%84%E4%BB%B61.%E4%B8%AD%E5%B1%B1%E5%A4%A7%E5%AD%A6%E5%85%AC%E5%85%B1%E7%94%A8%E6%88%BF%E5%85%B1%E4%BA%AB%E5%85%B1%E7%94%A8%E6%94%B6%E8%B4%B9%E4%BF%A1%E6%81%AF%E6%B1%87%E6%80%BB%E8%A1%A8.pdf#page=1"
HEALTH26 = "https://bus.sysu.edu.cn/mba/sites/default/files/2026-08/%E9%99%84%E4%BB%B6-2026%E5%B9%B4%E6%96%B0%E7%94%9F%E5%85%A5%E5%AD%A6%E4%BD%93%E6%A3%80%E9%A1%BB%E7%9F%A5%EF%BC%88%E5%8D%97%E6%A0%A1%E5%9B%AD%E3%80%81%E4%B8%9C%E6%A0%A1%E5%9B%AD%EF%BC%89.pdf#page=3"
NOTICE18 = "https://chinese.sysu.edu.cn/node/157"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def local_source(path: Path, *, private: bool = True) -> dict:
    return {
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "bytes": path.stat().st_size,
        "path": Path(os.path.relpath(path, HERE)).as_posix(),
        "redistribution": "reference_only" if private else "project_input",
    }


def record(id, title, publisher, url, kind, era, observations, limits, **attributes):
    return dict(id=id, title=title, publisher=publisher, url=url, kind=kind,
                era=era, observations=observations, limits=limits, **attributes)


def media_record(entry: dict) -> dict:
    return {k: entry[k] for k in ("media", "size", "sha256")}


def build_evidence() -> dict:
    input_data = read_json(HERE / "campus_input.json")
    photos = {(x["tag"], x["n"]): x for x in read_json(PRIVATE / "二轮影像" / "目录.json")}
    foundation = {x["id"]: x for x in read_json(PRIVATE / "照片目录.json")}
    xls_urls = [x[1] for x in read_json(PRIVATE / "中文2018_media.json") if x[1].endswith(".xls")]
    records = [
        record("LQ-PROJECT", "冻结 R001 建筑输入与校园显示地形", "南校园 V01 与 V02 工程",
               "campus_input.json", "frozen_project_geometry", "V01 至 V02",
               ["R001 主轮廓面积 2131.025 m²，EPSG:32649 平移坐标。",
                "18.122 m 为校园体量推定相对高度，证据列表为空，真实高度和基底未知。",
                "底稿 EGM2008 显示高程原点 0.0 m，冻结地形显示面可独立回读。"],
               ["建筑、屋面、门槛、平整地的绝对高程均未独立实测。"],
               archive=[local_source(HERE / "campus_input.json", private=False),
                        local_source(HERE / "terrain_input.json.gz", private=False)]),
        record("LQ-GBA-FROZEN", "B1.1 冻结 GBA 估高记录 000145", "GlobalBuildingAtlas 与项目冻结配对",
               "../../../M2审查/osm_gba_matches_v01.json", "unapproved_remote_sensing_relative_height", "项目 V01 配对",
               ["SYSU-SC-DRAFT-HEIGHT-000145，关联 R001，源 SRC/gba_v01/osm/301319556。",
                "冻结值 20.27 m，几何 IoU 0.9999999999652482，raw_model_variance 7.8937。",
                "B1.1 为 pending，原匹配 approved_for_blockout=false。"],
               ["GBA 以 osm 轮廓为母形，同形配对没有提供独立实测。相对标量无法分解西后场、观众厅和东厅屋面。",
                "高度方差字段保留产品原值，不能从方差字段直接声称测绘精度。校园旧试显未引用这条证据。"],
               archive=[local_source(HERE.parents[2] / "M2审查" / "osm_gba_matches_v01.json", private=False),
                        local_source(HERE.parents[2] / "M2-B1" / "building_registry_b1_1_draft.sqlite", private=False)]),
        record("LQ-LOC", "中山大学考点地图和学院楼宇编号对应", "中山大学马克思主义学院、材料学院",
               "https://mkszyxy.sysu.edu.cn/docs/2025-08/20250822104843103331.pdf#page=1", "official_campus_map", "2025",
               ["校园图标 487 为 K.K. Leung Hall。建立 487 独立身份。", "学院公告同时区分 486 张弼士堂、487、492 小礼堂、494 逸夫楼。"],
               ["校园示意图的中文写法可能受字形或转录影响，姓名用基金会与图则的銶字。"],
               corroboration=["https://sese.sysu.edu.cn/article/2719"]),
        record("LQ-HZ69", "海珠区传统风貌建筑保护利用图则 HZ_01_0067 第69页", "广州市海珠区规划和自然资源部门",
               PROTECTION_P69, "official_protection_plan_with_photos", "2023 PDF 元数据；东向照片可见 2021 年百年主题横幅",
               ["地址西南区 487 号，有北向、图面标尺和核心保护范围。",
                "四个方向的独立照片、主入口横向门窗、方柱及栏杆、休息露台、通风口、人字山墙、瓷砖墙及窗框近图均已实际读图。",
                "钢筋混凝土，局部黄批荡，外部形制、构造、材料基本保持，内部分隔有调整。",
                "西侧两角细小进出、西部和东首后退关系在图中可分辨，四面按独立关系处理。"],
               ["红色线为保护图示，其 20 m 标尺和 R001 不能直接拼合。比例对照使用东门两角和西墙中段锚点。",
                "第 70 页为 415 栋生物楼，不能用其雕塑和墙体补 487。",
                "未获得竣工立面、完整屋顶航测和尺寸图。"],
               archive=[local_source(PRIVATE / "海珠保护图则.pdf")], rights="公开可读，原图只作核证"),
        record("LQ-WESTROADS", "2024 年南校园西区道路维修施工范围示意", "中山大学总务部",
               "https://zwc.sysu.edu.cn/sites/default/files/2024-07/%E6%96%BD%E5%B7%A5%E8%8C%83%E5%9B%B4%E7%A4%BA%E6%84%8F%E5%9B%BE.pdf#page=1",
               "official_works_plan", "2024", ["明确把 487 标记为学校新礼堂，旁边分列其他楼号和西区道路。"],
               ["区域施工范围示意没有礼堂墙脚点标高或门槛断面。"], archive=[local_source(PRIVATE / "总务施工示意.pdf")]),
        record("LQ-FOUNDER24", "基金会校史和捐赠题记", FOUNDATION, FOUNDATION_STORY,
               "official_history", "2024 报道回溯 1982–1984",
               ["香港实业家梁銶琚捐资，设计者林克明，报道有占地 9300 m²、建筑面积 4524 m²。",
                "大堂正面墙嵌《梁銶琚堂记》，中部陈列梁銶琚半身铜像。"],
               ["9300 m² 为校史记载用地，4524 m² 为报道总建面。",
                "正文没有铜像同件近景，关于竣工和典礼的具体月份以档案继续核对。"],
               archive=[local_source(PRIVATE / "基金会585.html")]),
        record("LQ-NEWS24", "百年新闻图片展开幕东正立面实景", "中山大学新闻网，崔润田摄",
               "https://sysu100.sysu.edu.cn/info/1101/9991.htm", "official_photo", "2024-11-09",
               ["东面可见两道真实横排玻璃带、居中门牌、有柱出挑雨棚、宽台阶和雨棚下玻璃门。",
                "通透玻璃后两端各见斜行梯段。校庆展新闻还明确 1F 大堂曾作为展览空间。"],
               ["红色横幅、室外临时活动座席和展板属于活动布置；楼号与铜像未出现在照片可核范围。"],
               frames=[media_record(photos[("校庆", 32)])], rights="校方署名，原图只作核证"),
        record("LQ-DETAIL26", "梁銶琚堂东阶与檐口通风细部", "广州市规划和自然资源局海珠区分局",
               "https://ghzyj.gz.gov.cn/zwgk/xxgkml3/gzdt/content/post_10678213.html", "official_photo_detail", "2026-02-06 公开，摄制时间未标",
               ["同栋东向可见连续台阶、藏于挑棚下的方柱和玻璃入口。细节图可分辨灰檐底下的竖向导风片、凸肋和相邻砖墙，每片有实际厚度。"],
               ["版式合图不提供通风口通深与孔径，历史横幅随事件变化。"],
               media_url="https://ghzyj.gz.gov.cn/img/1/1572/1572683/10678213.png", archive=[local_source(PRIVATE / "市保护照片2026.png")]),
        record("LQ-PLAQUE14", "中大图志：建筑匾额与落成典礼", "中山大学新闻中心",
               "https://www.sysu.edu.cn/news/info/2161/637151.htm", "official_archival_article", "2014-03-26",
               ["建筑匾额的梁銶琚堂四字为商承祚题秦隶。文章单列 1984-10-27 落成典礼，可与基金会所称春季工程竣工并存。"],
               ["正文没有本馆堂内半身像照片。专题旧地址无本文同楼匾额高清原件。"],
               archive=[local_source(PRIVATE / "校匾额研究2014.html")]),
        record("LQ-FACILITY26", "公共用房共享共用收费信息汇总表第 1 页", "中山大学总务部", OPERATING_LIST,
               "official_operating_inventory", "2026-01-13",
               ["大礼堂总量栏为 1433 席。备注明确写 1L 981 席、2L 462 席，两层合计为 1443，与总栏差 10。主 LED 10×6 m，副 LED 两块各 3×1.68 m。",
                "区分会议和演出状态；舞台 4 个座麦、4 个无线麦，舞台横幅长 14.8 m，楼座横幅长 26 m。",
                "第一会议室总量栏 53，分布内 23 外 26 合计 49。第二会议室 38，内 20 外 18。",
                "第一间会议平板 1、LED 2、电脑、20 个座麦和 1 个无线麦。第二间投影 1、9 个座麦和 1 个无线麦。"],
               ["礼堂和第一会议室均存在总量栏与分项之和不一致，保留两种口径。未发现 10 席差额的楼层或原因。屏幕长度不能给出房屋或通道的精确净宽。"],
               archive=[local_source(PRIVATE / "总务清单.pdf")]),
        record("LQ-FACILITY-OLD", "旧版公共用房服务性收费公示", "中山大学总务部", "https://zwc.sysu.edu.cn/article/757",
               "official_historic_operating_inventory", "早于 2026 年清单",
               ["旧公示大礼堂 1457，第一会议室 50，第二会议室 36。"],
               ["未分解旧 1457 总数的楼层或分排变化，不与 2026 运行清单相加。"]),
        record("LQ-DONATION24", "一楼六区官方认捐图及公开选座结构", FOUNDATION,
               "https://giving.sysu.edu.cn/gm.action?id=61", "primary_first_floor_campaign_seating_map", "2024 静态图；2026-12 查公开选座区",
               ["图示 A–F 六区、25 排。认捐选择系统 911 个可认捐类型，B 区第 1、7、8 排计划预留 18、21、21 共 60。",
                "公开选择系统合计 971 个记录，静态图有 977 个画号格，差额是 C 区首排画出的 6 有号格。"],
               ["范围是活动一楼铭牌选择。公开代码的缺项和物理撤椅关联未核，不能用来裁定 2026 容量；971+462=1433 只是跨版本可能口径。"],
               media_url="https://giving.sysu.edu.cn/admin/upload/image/20240613/20240613162004_660.jpg",
               archive=[local_source(PRIVATE / "2024基金会_礼堂一楼座区原图.jpg"),
                        local_source(PRIVATE / "基金会公开选座结构汇总.json")],
               derived_file="礼堂容量来源复核.json"),
        record("LQ-SEAT18", "中文系 2018 年毕业礼座位表原始 XLS", "中山大学中文系", NOTICE18,
               "official_historic_seating_plan", "2018-06",
               ["只读打开原 XLS 并导出视觉检查，第一层 25 排、各排分三座区。",
                "第 15 排与第 16 排之间为横向中间走廊。纵向左右分隔三座区。",
                "楼座 12 排，左右两侧场内楼梯各开一个明确缺口。旧楼座前 3 排和末 4 排各 43 个印号格，梯口影响的第4–8排各35；历史表印号格合计476。"],
               ["表格同时是一次活动的人员安排，无法把历史逐排座数直接当作 2026 年配置或精确平面。未提取人员信息。"],
               media_url=xls_urls[0], archive=[local_source(PRIVATE / "2018附件_结构阅读1.xls")]),
        record("LQ-ROUTE18", "2018 梁銶琚堂学位授予仪式走位图原始 XLS", "中山大学中文系", NOTICE18,
               "official_historic_circulation_plan", "2018-06",
               ["第二份原始附件上可辨主席台、台前走廊、双侧上下台、双纵向走廊和中间横向走廊。",
                "面对主席台有左右走位安排，活动时单向路权只是运营例。"],
               ["未给每个门洞尺寸、室外连接标高或日常运行；不把活动的人流线写为法定疏散结论。"],
               media_url=xls_urls[1], archive=[local_source(PRIVATE / "2018附件_结构阅读2.xls")]),
        record("LQ-HEALTH26", "2026 年南校园体检地点示意原第 3 页", "中山大学孙逸仙纪念医院南校园门诊部、管理学院",
               HEALTH26, "official_location_table", "2026-08",
               ["渲染原页核对男女外科第二日分别在二楼第一、第二会议室，各自层位已核。",
                "一楼舞台左右内侧、大堂、一楼礼堂中段、二楼通道和一楼北侧公厕均确认为楼内实际位置类型。"],
               ["体检点人员安排是临时使用；示意图未画会议室在南北哪一端。图像转录混淆第一与第二，已按原页纠正。"],
               archive=[local_source(PRIVATE / "2026南校园体检指南.pdf")]),
        record("LQ-STAGE24", "校基金会报道内公开校庆、讲座和演出实景", FOUNDATION, FOUNDATION_STORY,
               "official_photos_stage_and_stalls", "多时段照片，2024 年发布",
               ["分别查看 seat-to-stage 广角、低机位与台口近景。两纵走道、三座区阶升趋势、浅镜框、圆孔式照明、分块吸声墙和左右副屏确实可见。",
                "上下台踏步、屋内挑空、主台前口、侧幕和灯具骨架用于建模。"],
               ["舞台临时背景、临时加宽地台、节庆道具及原始旧椅面不能直接用于当前永久配置。"],
               frames=[foundation[f"foundation_{i:02}"] for i in (1, 3, 23)], rights="校方公开，原图只作核证"),
        record("LQ-BALC24", "生物学科百年大会由台口回望二层楼座", "中山大学新闻网、生命科学学院",
               "https://www.sysu.edu.cn/news/info/2161/1330091.htm", "official_photo_balcony", "2024-11-03",
               ["台口反打看清楼座位于东侧、连续宽前沿、深浅不同的声学墙体分块和近侧大空间吊顶照明。"],
               ["发布图带校方标识并由观众遮挡后部，无法从照片独立数楼座排数。"],
               frames=[media_record(photos[("导师", 4)])], rights="仅核证，原图有校方版式"),
        record("LQ-CHAIR24", "百年换装及座椅捐赠铭牌施工实景", FOUNDATION, "https://edf-edaao.sysu.edu.cn/article/601",
               "official_photos_seats", "2024-11",
               ["实际照片可辨软包靠背、分体外壳、实体扶手、翻座轮廓、螺接或固定形式和背面号牌。",
                "证实旧照片的座席样式与近期存在变化。"],
               ["照片不测量椅宽；铭牌广告和捐赠者文字不进入白模。"],
               frames=[media_record(photos[("席椅", i)]) for i in (5, 6, 7, 8)], rights="原图只作核证"),
        record("LQ-NOPIT18", "《笃行》艺术主创谈原台与临时前伸", "中山大学数字报；导演毛尔南访谈",
               "https://xiaobao.sysu.edu.cn/index.aspx?conid=3900", "primary_theatre_design_interview", "2018",
               ["主创直接见证原有舞台偏浅，无乐池；大型演出临时向观众方向延伸舞台。"],
               ["没有永久台口或台后尺寸；演出搭建的多层台是作品布景。"],
               archive=[local_source(PRIVATE / "艺术访谈3900.html")]),
        record("LQ-CONF1-18", "第一会议室教育部检查组会场", "中山大学新闻网、设备与实验室管理处",
               "https://www.sysu.edu.cn/news/info/2161/543401.htm", "official_photo_conference_room_1", "2018-11",
               ["第一会议室。连续长桌、外圈桌椅、侧窗投影和吊顶。"],
               ["视角不能给房间在楼内的准确朝向和外窗归属。"],
               frames=[media_record(photos[("检查", 4)])], rights="原图只作核证"),
        record("LQ-CONF1-20", "总务部第一会议室会场近正面", "中山大学总务部",
               "https://zwc.sysu.edu.cn/node/411", "official_photo_conference_room_1", "2020-10",
               ["完整厚长桌、台面麦克风、两侧会议椅、外围副桌、长侧窗帘、顶投影和灯盘。"],
               ["此时采用放下投影幕；与 2026 会议平板及双 LED 清单同时保留年份。"],
               frames=[media_record(photos[("总务", 2)])], rights="原图只作核证"),
        record("LQ-CONF1-21", "博雅学院第一会议室多角度会场与东门", "中山大学博雅学院",
               "https://lac.sysu.edu.cn/news/1386836.htm", "official_photo_conference_room_1", "2021-03",
               ["多照验证第一会议室长条一体会议桌、灯盘、主视觉墙和侧侧窗。对应集体合影验证东门宽阶、玻璃和雨棚。"],
               ["室内角度没有验证会议室在二楼的南北端，另一房间应独立补足。"],
               frames=[media_record(photos[("博雅", i)]) for i in (1, 2, 4, 5)], rights="原图只作核证"),
        record("LQ-OSM", "梁銶琚堂 OSM 冻结身份", "OpenStreetMap contributors",
               "https://www.openstreetmap.org/way/301319556", "frozen_object_reference", "V01 快照",
               ["项目快照源键 SRC/osm_v01/way/301319556，兼容稳定部件标识。"],
               ["当前网页可更新；本轮不以网页实时轮廓替换 R001。"], rights="ODbL attribution"),
    ]
    assert len({r["id"] for r in records}) == len(records)
    return {"part_id": input_data["part_id"], "entity_id": input_data["entity_id"],
            "geometry_revision": input_data["geometry_revision"],
            "rights_notes": "原始照片、原始 XLS 和存档 PDF 仅用于本地取证，正式包保留网址与哈希。",
            "sculpture_status": {"name": "大堂梁銶琚半身铜像", "status": "documented_legacy_position_same_object_image_not_verified",
                                 "specialized_generation_input": None, "source_id": "LQ-FOUNDER24"},
            "records": records}


if __name__ == "__main__":
    (HERE / "evidence.json").write_text(json.dumps(build_evidence(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
