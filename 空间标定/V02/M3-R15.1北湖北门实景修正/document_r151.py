"""Write the Chinese comparison report from the saved scene receipts."""
from collections import Counter
import csv

import numpy as np
from shapely.geometry import Polygon, shape

from plan_r151 import ZONES, crown_groups, zone_stats
from project_r151 import ART, BASE, BASE_SHA, CHECK, OUT, PREVIEW, R09, ROOT, WORK, digest, read, write


SOURCES={
 "AERIAL-ESRI-X19":("Esri World Imagery 19 级配准航片","https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9",
                   "北湖形状、冠群分布、可辨铺地及开敞空间。瓦片拍摄日期未给出。"),
 "SYSU-BUS-NORTH-GATE-PHOTO":("中山大学管理学院北门及北湖同址原照","https://bus.sysu.edu.cn/sites/default/files/2020-09/North%20Gate.jpg",
                   "学人馆在长湖西侧、牌坊在轴线远端，两岸有高干羽状棕榈、矮棕榈和冠群。拍摄日期未标。"),
 "FERM-2016-KAIFENG":("2016 学人馆会议接待页及原照","https://pages.stat.wisc.edu/~zjz/FERM2016/accommodation.html",
                   "同一栋学人馆、湖侧植物及硬地的相对关系。"),
 "SYSU-ZWC-687":("中山大学总务部北湖周边景观提升公告","https://zwc.sysu.edu.cn/article/687",
                 "2024 年北湖周边列入景观植物提升项目。"),
 "GZRIBAO-2024-11-11":("广州日报北门牌坊正背面照片","https://huacheng.gz-cmc.com/pages/2024/11/11/SF12901525cb9b97328aef476aa1aafc.html",
                    "临江与校内两面的身份、牌坊前开敞面和侧向绿化。"),
 "GZ-ZFCJ-2025":("广州市住建局滨水慢行提升","https://zfcj.gz.gov.cn/zjdt/zjxw/content/mpost_10532523.html",
                "北门林下为空间改造节点，滨江公共通路贯通。"),
 "GZRIBAO-2025-06-15":("广州日报北门改造现场","https://huacheng.gz-cmc.com/pages/2025/06/15/SF139838957c0a0ddd633f44a59a246a.html",
                     "近期林下休憩、滨水慢行与公共空间的功能。"),
 "SYSU-GATE-TUNNEL":("中山大学新闻网北门广场与下穿隧道","https://www.sysu.edu.cn/news/info/2171/568161.htm",
                    "北门广场与其下机动车隧道的实际层级。")
}


def reference(key):
    title,url,_=SOURCES[key]
    return f"[{title}]({url})"


def fmt(a,n=2):
    return "—" if a is None else f"{a:,.{n}f}"


def run():
    source=read(WORK/"R15真实表面索引.json")
    built=read(CHECK/"R15.1装配记录.json")
    proof=read(CHECK/"R15.1保存场景复核.json")
    render=read(PREVIEW/"修订后/出图指纹与相机.json")
    assert digest(BASE)==BASE_SHA and proof["passed"]
    assert render["saved_source_sha256"]==digest(OUT)==built["scene_sha256"]==proof["scene_sha256"]
    after=built["landscape"]["trees"]
    old=source["trees"]
    groups=[{"zone":row[1],"polygon":Polygon(row[2])} for row in crown_groups()]
    stats={zone:zone_stats(zone,old,after,groups) for zone in ZONES}
    before_height=float(np.median([t["height_m"] for t in old]))
    before_crown=float(2*np.median([t["radius_m"] for t in old]))
    repeat=set(built["landscape"]["superseded_r15_root_ids"])
    kept=[t for t in old if t["id"] not in repeat]
    updated_heights=[t["height_m"] for t in after+kept]
    updated_crowns=[2.*np.sqrt(np.prod(t["radii_m"])) for t in after]+[2.*t["radius_m"] for t in kept]
    low=len(built["landscape"]["low_palm_rows"])
    palms=Counter(t["group"] for t in after if t["habit"]=="palm")
    count=len(updated_heights)
    under=built["landscape"]["understory"]
    shore0=next(g for g in read(ART/"北湖北门地表与冠群.geojson")["features"]
                if g["properties"]["id"]=="R15实际显示北湖边缘")
    share=shape(shore0["geometry"]).area
    gis_area=shape(next(w["geometry_local"] for w in read(R09/"冻结空间索引.json")["water"]
                        if w["osm_id"]=="way/291549766")).area
    med_diameter=float(np.median(updated_crowns))
    med_height=float(np.median(updated_heights))
    road_tests=sum(v["floor_ray_count"] for v in proof["separated_city_carriageway"]["motor_lanes"].values())
    record=[
        "# R15.1 北湖与北门实景绿化及铺装复核",
        "",
        f"R15 在北湖岸边、牌坊两侧和滨江回环等林荫段的乔木显示偏小、偏疏。旧版新增区有 {len(old)} 棵程序化乔木，模型冠幅中位数 {before_crown:.2f} 米。修订对应显示层共有 {count} 棵乔木，模型冠幅中位数为 {med_diameter:.2f} 米。牌坊前和实际通路留出开敞面。",
        "",
        "## 北湖、园北路与滨江的树木",
        "",
        f"校方照片可同时确认学人馆、北湖两条长岸和远端的牌坊。两条长岸都有高干羽状棕榈，下方还有较矮的棕榈和灌草。航片显示两端转入阔叶林带，园北路为线形林荫，牌坊侧翼和滨江回环成片遮荫。本次在北湖西岸安排 {palms['北湖西岸']} 株、东岸 {palms['北湖东岸']} 株高干棕榈，另装配 {low} 株林下矮棕榈。 {reference('SYSU-BUS-NORTH-GATE-PHOTO')} · {reference('SYSU-ZWC-687')} · {reference('GZ-ZFCJ-2025')}",
        "",
        "| 影像判读区 | 旧根数 | 修订重配根数 | 旧冠幅中位数 | 修订冠幅中位数 | 旧冠幅并集 | 修订冠幅并集 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for zone,d in stats.items():
        a,b=d["r15"],d["r151"]
        record.append(f"| {zone} | {a['root_count']} | {b['root_count']} | {fmt(a['median_crown_diameter_m'])} m | {fmt(b['median_crown_diameter_m'])} m | {fmt(a['projected_crown_union_m2'],1)} m² | {fmt(b['projected_crown_union_m2'],1)} m² |")
    record += ["",
        f"全区株高显示中位数由 {before_height:.2f} 米变为 {med_height:.2f} 米。冠幅并集由显示包络按分段范围裁取。冠幅细尺寸、树干落点、株高和确切树种仍为建模推定，依据分别登记为配准影像、同址照片及可用的 CHM 高度先验。",
        "",
        "旧流程限制树冠半径并截断全域乔木数。学人馆自带场地与冻结水面整体退出软地采样，沿湖长岸的落点被挤到一侧。修订分别约束树根及树冠，允许够高的羽叶悬过水面或步道。阔叶树有实体树干、一级枝、末枝和闭合叶片，叶簇以实例保存。",
        "",
        "## 两块浅白地面的来源",
        "",
        "| 旧图位置 | 保存场景射线回读 | 更新后的场地 |",
        "| --- | --- | --- |",
        "| 学人馆前与侧边 | 建筑自带的接地与入口承托面 local-frozen-land-display-contact-and-entry-transition，原来整面使用统一浅灰材质 | 入口和湖侧通路用灰石，服务铺面用细粒面。在实际植被带恢复树下土和矮植 |",
        "| 牌坊与广场下方 | R15/NORTH/R07-PAVING-UNITS 与 R15/NORTH/PLAZA-BEARING-DECK，隧道上广场的铺装与闭合承托 | 中轴、横向步道和牌坊前集散面用石铺，花坛和林下绿岛按图恢复 |",
        "",
        f"米制凹凸、粗糙度和草底色场覆盖 {len(proof['saved_ground_pbr'])} 个来源地表对象的指定材质槽。牌坊地表与机动车道有各自的垂直层级。 {reference('FERM-2016-KAIFENG')} · {reference('SYSU-GATE-TUNNEL')}",
        "",
        "## 保存版复核",
        "",
        f"- 重开 Blender 文件，核对 {proof['unchanged_non_landscape_meshes']:,} 个原场景网格的顶点、拓扑、世界矩阵和显隐状态。R15 原始场景 SHA-256 为 {BASE_SHA}。",
        f"- {proof['planting']['new_tree_root_ray_tests']} 棵新乔木和 {proof['planting']['lower_palm_contact_checks']} 株矮棕榈均做根点回读，乔木最大接地差为 {proof['planting']['max_tree_ground_error_m']:.5f} 米。另抽查 {proof['planting']['understory_and_grass_contacts']:,} 处草灌根点。",
        f"- 校园路、下穿机动车道 {road_tests:,} 个路面点、下穿慢行道及滨江步道通过原物理验收。五个牌坊通口无结构阻挡，广场承托面闭合。",
        f"- 本轮按照片增加独立的临水窄石缘。岸缘沿 R15 内侧显示水面落实，显示水面约 {share:,.0f} m²，冻结 OSM 北湖外轮廓约 {gis_area:,.0f} m²。形状和水位的校准仍需独立的岸线资料。旧航片日期及单株树木精确登记仍待核。",
        "",
        "## 验收图和复现",
        "",
        "- [全区与正射同机位对照](预览/01_全区与正射对照.jpg)",
        "- [北湖与学人馆近景](预览/02_北湖与学人馆近景.jpg)",
        "- [牌坊与滨江近景](预览/03_牌坊与滨江近景.jpg)",
        "- [树冠分布修订图](预览/树冠分布修订图.png)",
        "- [保存场景回读](复核/R15.1保存场景复核.json)",
        "- [同址资料目录](场地数据/公开资料与取证指纹.json)",
        "",
        "场景已内嵌贴图，可以直接打开。工程复现时将交付目录放到与 R15、R12、R10、R09 同级的 V02 下，先用 Blender 后台运行 build_r151.py，再运行 verify_r151.py。两步共用归档内保存的米制场地索引和冠群登记。重新判读资料时，经 register_r151.py、alignment_r151.py、plan_r151.py 更新独立显示图层。",
        "",
    ]
    (ROOT/"R15.1实景复核报告.md").write_text("\n".join(record),encoding="utf-8")
    with (CHECK/"分区树木显示统计.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(("分区","R15 乔木根数","R15.1 重配根数","R15 冠幅中位数_m","R15.1 冠幅中位数_m",
                         "R15 区内冠幅并集_m2","R15.1 区内冠幅并集_m2"))
        for z,item in stats.items():
            a,b=item["r15"],item["r151"]
            writer.writerow([z,a["root_count"],b["root_count"],a["median_crown_diameter_m"],b["median_crown_diameter_m"],
                             a["projected_crown_union_m2"],b["projected_crown_union_m2"]])
    photo=WORK/"影像/地面照片出处及指纹.json"
    write(ART/"公开资料与取证指纹.json",{"sources":{k:{"title":v[0],"url":v[1],"supports":v[2]} for k,v in SOURCES.items()},
          "aerial_tile_ledger":read(WORK/"影像/影像元数据.json"),
          "local_visual_source_fingerprints":read(photo) if photo.is_file() else {},
          "r15_scene_sha256":BASE_SHA,"same_site_building_received":"SYSU-SC-DRAFT-PART-000049",
          "references_accessed":"2026-12-12"})
    write(CHECK/"R15.1交付摘要.json",
          {"R15_tree_count":len(old),"R15.1_tree_count":count,"R15.1_new_tree_count":len(after),
           "R15_planting_median_crown_m":before_crown,"R15.1_planting_median_crown_m":med_diameter,
           "palm_root_count":sum(palms.values()),"palm_counts_by_group":dict(palms),"low_palm_count":low,"understory":under,
           "overall_old_model_height_median_m":before_height,"overall_new_model_height_median_m":med_height,
           "display_pond_area_m2":share,"frozen_OSM_pond_area_m2":gis_area,
           "protected_mesh_count":proof["unchanged_non_landscape_meshes"],
           "new_tree_root_tests":proof["planting"]["new_tree_root_ray_tests"],"saved_scene_sha256":digest(OUT)})
    print("report written",count,sum(palms.values()),low,road_tests)


if __name__=="__main__":
    run()
