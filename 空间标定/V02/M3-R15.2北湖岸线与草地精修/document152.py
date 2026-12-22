"""Prepare the handoff using the measurements of the reopened scene."""
from site152 import ASSETS, BASE, BASE_SHA, CHECK, DATA, DISPLAY_Z, OUT, PREVIEW, R09, R13, R15, R151, ROOT, WORK, digest, read, write

PHOTO="https://bus.sysu.edu.cn/sites/default/files/2020-09/North%20Gate.jpg"
TURF="https://math.sysu.edu.cn/article/3566"
WORKS="https://zwc.sysu.edu.cn/article/687"
NORTH="https://zfcj.gz.gov.cn/zjdt/zjxw/content/mpost_10532523.html"
HOTEL="https://pages.stat.wisc.edu/~zjz/FERM2016/accommodation.html"


def md(name,paragraphs):
    (ROOT/name).write_text("\n".join(paragraphs).strip()+"\n",encoding="utf8")


def reference_notes():
    source=read(R151/"工作/影像/地面照片出处及指纹.json")
    assets=read(ASSETS/"公开资产与指纹.json")
    feature=read(DATA/"北湖岸线版本.geojson")
    assert len(feature["features"])==4
    rows=[
        {"id":"SYSU-BUS-NORTH-GATE","url":PHOTO,"role":"主视觉参照","when":"拍摄日期未标，校方图库路径为 2020-09",
         "view":"自北湖南端向北，左为学人馆，远端为北门牌坊","validated":"双侧长岸、低石缘、高干羽状棕榈、下层矮棕榈和灌草",
         "original_sha256":source["管院校园风光_北门与北湖"]["original_sha256"]},
        {"id":"AERIAL-ESRI-X19","url":"https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9",
         "when":"瓦片拍摄日期未给出","role":"同址平面和岸线走向","view":"V01 正射配准",
         "tile_manifest_sha256":digest(R151/"工作/影像/影像元数据.json")},
        {"id":"OSM-WATER-291549766","url":"https://www.openstreetmap.org/way/291549766","role":"水平轮廓",
         "source_sha256":digest(R09/"冻结空间索引.json"),"validated":"作为水平参照的冻结 polygon，登记的显示水位来自旧模型"},
        {"id":"SYSU-ZWC-687","url":WORKS,"role":"2024 年北湖周边景观植物提升公告","validated":"地点及绿化工程安排"},
        {"id":"FERM-KAIFENG-2016","url":HOTEL,"role":"2016 年会议接待页的同栋入口和外部石栏照片",
         "original_sha256":source["2016学人馆参会现场"]["original_sha256"]},
        {"id":"GZ-NORTH-GARDEN","url":NORTH,"role":"2025 年滨水改造回顾","validated":"北门林下休憩与滨江慢行空间"},
        {"id":"SYSU-TURF-COMPARISON","url":TURF,"role":"同校园同舟轩活动照的修剪草地近景，作为草尖和草底的类比",
         "local_reference":"M3-松园湖实景深化R12/短草/实景/短草实照对照.md"},
    ]
    write(ROOT/"evidence.json",{"region":"R15 北湖、学人馆东前庭、北门及接续人行路",
        "horizontal":"EPSG:32649, V01 origin; east X north Y","vertical_display":"EGM2008, H0=0, metre",
        "sources":rows,"nonlocal_material_assets":assets,
        "unknowns":["照片拍摄日期和原镜头参数","实测水位、池底与岸坡标高","树种、确切株位和修剪日期","近园墙的竣工尺寸"]})
    md("资料与建模依据.md",[
        "# 北湖岸线、棕榈与草地的建模依据","",
        f"校方北湖原照自南向北。画面左侧可辨学人馆，远端石坊有五处可辨柱顶。长岸水面在前景占画面下半部，石岸只露窄边。两侧有连续高冠棕榈，矮棕榈、低灌和匍匐地被遮住大部分树脚。 [中山大学管理学院原照]({PHOTO})",
        "",f"配准航片核实长岸长度、北端圆弧及树列方向。水平控制采用工程内冻结的 OSM 轮廓。照片与航片各自在自己的像素和坐标范围内用于定位，精确的单株树位和水位仍待核。[北湖轮廓来源](https://www.openstreetmap.org/way/291549766) · [北湖景观提升公告]({WORKS})",
        "",f"北端近处的石柱、低栏与较远的大牌坊在透视中分属两层。近石柱根据可见柱顶和入口位置估算，东侧通行宽度用现场地图节点校核。学人馆前的灰石铺地及开敞步行区参考同栋照片。 [同栋接待资料]({HOTEL}) · [北门公共空间资料]({NORTH})",
        "",f"光照斑块、伏叶、少量旧叶和薄土孔参考校内修剪草地近景。北湖植物与相邻草地的种属、养护周期和实际毫米高度属于未核项目。微表面采用 ambientCG Grass001 的程序化 PBR 资产，资产标定幅面约 1.4 米。日间环境选用 CC0 积云天空，太阳和原有夜间照明可分别控制。 [校园草地类比]({TURF}) · [Grass001](https://ambientcg.com/view?id=Grass001) · [Poly Haven 天空](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky)",
        "","证据登记含来源、拍摄方向、已知年代和指纹。带版权的实景原照留在工作站，随包提供原始链接。[证据清单](evidence.json)"])


def reports():
    b=read(CHECK/"最终装配记录.json")
    proof=read(CHECK/"保存场景几何复验.json")
    pre=read(CHECK/"片区白模预审候选验收.json")
    final=read(CHECK/"片区白模实体验收.json")
    survey=read(CHECK/"湖岸显示几何计算.json")
    slopes=read(CHECK/"学人馆侧西岸坡度复查.json")
    art=read(CHECK/"实景与草地边界复验.json")
    palette=read(CHECK/"修剪草叶与草底颜色联动复验.json")
    assert palette["passed"] and palette["source"]==b["scene_sha256"]
    assert proof["passed"] and proof["scene_sha256"]==final["scene_sha256"]==b["scene_sha256"]==digest(OUT)
    assert digest(BASE)==BASE_SHA and pre["passed"] and pre["plan_sha256"]==digest(DATA/"湖岸显示装配.npz")
    west_before=slopes["draft"]["p95_slope"];west_after=slopes["neutral_candidate"]["p95_slope"]
    bench=art["geometry"]["north_walk_edge"]
    model1=final["buildings"]["SYSU-SC-DRAFT-PART-000049"]; model2=final["buildings"]["SYSU-SC-DRAFT-PART-000289"]
    room1=final["room_terrain"]["SYSU-SC-DRAFT-PART-000049"];room2=final["room_terrain"]["SYSU-SC-DRAFT-PART-000289"]
    total_pavement=sum(v["floor_ray_count"] for v in proof["road"]["motor"]["motor_lanes"].values())
    geom=proof["water"]
    forest=proof["plants"]
    low=sum(b["bank_plant_count"].values()); palm_low=sum(p["layer"]=="low" for p in b["palms"])
    palm_tall=len(b["palms"])-palm_low
    tips=forest["actual_grass_tips_mm_p05_p50_p95"]
    area=read(CHECK/"短草连续覆盖规划.json")["annotated_lawn_area_m2"]
    vol=survey["riparian_skin"]
    cut=sum(v["cut_ground_outside_water_m3"] for v in vol.values());fill=sum(v["fill_ground_outside_water_m3"] for v in vol.values())
    near_root=art["geometry"]["dry_soft_boundaries"]["root"]
    num_grass=sum(t["placed"] for t in b["turf"])
    md("片区白模预审记录.md",[
        "# 北湖片区白模预审与保存件复验","",
        "主审锁定北湖、学人馆东侧前庭、北门广场南段、轴线上可见的双排园柱和远端北门牌坊。片区既有地环大楼与接入园北路的南部模型一起做通行与地表复核。EPSG:32649 的平面控制和原点沿用 V01。",
        "",f"独立白模候选指纹为 {pre['scene_sha256']}。成品生成入口核对已审核地形数据的指纹，并逐一比较湖面、承托面、驳岸和近园柱的实际顶点、拓扑与世界变换。 [候选保存件验收](复核/片区白模预审候选验收.json)",
        "","| 专项 | 成因或参照 | 保存版复核 |","| --- | --- | --- |",
        f"| 水域与岸线 | 旧版有效水面被裁进冻结轮廓，正式候选的水面恢复到约 {geom['saved_water_area_m2']:,.0f} m² | 水体闭合，{geom['water_column_samples']:,} 个水域射线点均未见旱地穿入。压顶两侧共复验 {geom['seam_probe_count']} 处，陆侧接口最大显示高差 {geom['max_outer_grade_seam_delta_m']*100:.2f} 厘米 |",
        f"| 学人馆侧西岸 | 第一轮中性检查发现受旧场地边界影响的急折坡。前庭与岸坡按同一条过渡曲线衔接，约束真实模型中的台阶、铺面、外墙和接地控制点 | 地面七米植带的三角面坡度第 95 百分位从 {west_before:.1%} 改至 {west_after:.1%}，以保存网格逐面计算 |",
        f"| 学人馆本体与入口 | 参照同栋东立面、屋面及大堂资料，检查雨棚与砖门套实接、屋顶板和门前灰石面 | 雨棚与门套回读 {final['hotel_canopy_wall_triangle_intersections']} 对相交三角面，屋面有 {final['roof_surface_probe_count']} 个支承采样。{model1['levels']} 个建模层位和 {model1['routes']['path_stations']:,} 个路线测点通过，卧室及设施随保存件回读 |",
        f"| 邻楼及室内地表 | 地环大楼西南脚由接入的 R14 场地承托，按场地所有者核查地表和楼体 | 地环 {model2['levels']} 个建模层位、{model2['routes']['path_stations']:,} 个路线测点通过。两栋带保护域的室内分别抽查 {room1['stations_in_covered_building']:,} 和 {room2['stations_in_covered_building']:,} 个位置，室内地表穿入合计 {room1['room_volume_intersection_count']+room2['room_volume_intersection_count']} 处 |",
        f"| 北门通行与接点 | 近园柱与沿江五跨牌坊独立对位。园北路、逸仙路、下穿机动车及慢行道和滨江沿线由 R15 原路面接入 | 核对 {proof['road']['native_hard_triangles']:,} 个原硬铺三角面、{total_pavement:,} 个车道路面点、近园柱间 {proof['road']['forecourt_free_body_rays']} 条人体净空射线，五跨牌坊通口无结构遮堵 |",
        "| 三维视图 | 修前、候选和成品均独立打开原场景，暂时隔离植物及材质影响 | 顶视、岸坡斜视、入口近景和北门步道采用固定机位。取景边缘之外的道路在片区边界延续 |",
        "","[白模顶视](预览/白模修后/W01_北湖与庭前顶视.png) · [学人馆前庭与石岸](预览/白模修后/W02_入口石岸与高差.png) · [保存件结构回读](复核/片区白模实体验收.json) · [保存版横纵剖面](预览/03_北湖岸线平面与剖面.png)"])
    out=[
        "# R15.2 北湖岸线、草地与林下景观","",
        f"成品基于 R15.1 和已验建筑。北湖现在有完整长岸、实体分块石压顶、高干与低矮棕榈、连续地被，以及沿真实铺装边线收口的短草。默认从湖南端看向北门。 [打开 Blender 场景]({OUT.name}) · [校方同向实景]({PHOTO})",
        "","## 水面与岸坡","",
        "| 剖切北向坐标（米） | 旧版水宽（米） | 修订水宽（米） | 冻结参考宽度（米） |",
        "| ---: | ---: | ---: | ---: |"]
    for w in survey["width_checks"]:
        out.append(f"| {w['y_m']:.0f} | {w['old_water_width_m']:.2f} | {w['new_water_width_m']:.2f} | {w['source_width_m']:.2f} |")
    out += ["",
        f"实际水面从 {survey['original_water_area_m2']:,.0f} m² 改为 {geom['saved_water_area_m2']:,.0f} m²，冻结水面为 {survey['frozen_water_outline_area_m2']:,.0f} m²。冻结控制与显示石岸内边线的 Hausdorff 距离为 {survey['shore_hausdorff_m']:.2f} 米。照片中两岸的六处控制像素在同一拟合相机下，几何投影的均方根偏差由 {art['camera']['old_display']['width_control_error_rms_px']:.1f} 像素降至 {art['camera']['new_display']['width_control_error_rms_px']:.1f} 像素。该数值描述参考照上的拟合效果。",
        "",f"水位沿用 {DISPLAY_Z:.3f} 米的 EGM2008 显示候选。模型的光学深度为 1.42 米，水面以十四组不同方向、相位和波长的毛细重力波描述微小法线起伏。天空与倒影使用同一环境，湖水有吸收和轻微体散射。真实水位、深度、风速和拍摄日光照仍待核。",
        "",f"南端比较了 22、28、36 米三种过渡宽度，本版采用 {survey['chosen_south_transition_m']:.0f} 米。相对原显示面的陆侧调整量约为下调 {cut:,.0f} m³、上调 {fill:,.0f} m³。局部南端原坡与水线的显示高差达约 {abs(vol['context']['min_and_max_display_grade_delta_m'][0]):.1f} 米。这里有较大的旧模型高程偏差，现场资料不足以把这些改动解释为施工土方。 [几何与候选比较](复核/湖岸显示几何计算.json)",
        "","## 真实叶片和地表","",
        f"- 两条长岸共 {palm_tall} 株高干棕榈、{palm_low} 株低矮棕榈。高干与矮冠各有多种可编辑实体原型，树干含轮状叶痕及冠轴，羽状复叶含独立折叠小叶。林下另布置 {low:,} 个有真实根点的灌草和匍匐地被实例。",
        f"- 片区布置实体短草的显示范围约 {area/10000:.2f} 公顷。日晒、树荫、近水和偏干状态共同控制叶色、根层、密度、倾向及旧叶比例。实体折叶在叶簇边缘逐渐稀疏，保留 {num_grass:,} 个空间计算单元，远处由米制凹凸和粗糙度表达。保存件抽测的草尖高度第 5、50、95 百分位为 {tips[0]:.0f}、{tips[1]:.0f}、{tips[2]:.0f} 毫米。",
        f"- 北门步道边约 {bench['area_m2']:.1f} m² 的复核窗中，按实例覆盖外缘统计的面积覆盖从 {bench['old_nominal_patch_coverage']:.1%} 增至 {bench['new_nominal_patch_coverage']:.1%}。另从实际原型回读 {near_root['sample_count']:,} 个叶根，水面内为 {near_root['inside_water']} 点。最外侧叶尖允许在修剪边有毫米级探出。 [光照一致的草地近景](预览/02_草坪及步道同机位对照.jpg)",
        "","## 视觉与工程验收","",
        f"以北湖两侧水线和牌坊柱顶拟合观察方向。公开照片的确切镜头、时间和光照未知，当前云况用于评估树冠透光和水中倒影。近端园墙石柱和单株落位均按照片估读。历史照片和现状可能存在维护及修剪差异。远端城市天际线仍未纳入本片区的测绘复原。",
        "",f"冻结的 R15.1 源文件指纹为 {BASE_SHA}。重开成品后，复验了 {proof['protected_mesh_count']:,} 个受保护网格的顶点、拓扑、世界矩阵与显隐。成品内嵌 {proof['packed_images']} 项影像，复验文件见 [正式保存件几何检查](复核/保存场景几何复验.json) 和 [片区白模预审记录](片区白模预审记录.md)。",
        "","- [校方照片方向的成品图](预览/成品/F01_北湖校方实景方向.png)",
        "- [北湖修前修后同机位](预览/01_北湖岸线返工对照.jpg)",
        "- [草坪与铺装同机位](预览/02_草坪及步道同机位对照.jpg)",
        "- [水岸平面和剖面](预览/03_北湖岸线平面与剖面.png)",
        "- [同一处草叶与草底调色实渲](预览/04_草叶和草底色调联动.jpg)",
        "- [全区鸟瞰](预览/成品/N01_松园湖至滨江接续.png)",
        "","## 复现","",
        "解压后可直接打开成品场景。复装脚本需与 V02 中的 R15.1、R15、R13、R12、R10、R09 和原两栋白模同级。Python 计算使用 NumPy、SciPy、Shapely、Rasterio 和 Pillow，Blender 为 5.2.3 LTS。固定随机种子保存在各生成脚本中。",
        "","1. 用 Blender 后台运行 inspect152.py，从 R15.1 读取原网格。用 Python 依次运行 shore_plan152.py、camera_fit152.py、turf_plan152.py、bank_plan152.py、north_plan152.py。",
        "2. 用 Blender 后台运行 build152.py -- --white-stage，再运行 preflight152.py -- --candidate。检查片区白模候选及中性视图。",
        "3. 用 Blender 后台运行 build152.py、verify152.py、preflight152.py。打开成品选择 F01，可在 Cycles 中检查照片方向或在 F03 检查实际草叶。",
        "4. render152.py 从指定原版或成品出图。sections152.py 与 review152.py 汇总剖面、相机参数和前后对照。已打包的材质出处及再分发依据见[公开素材登记](材质/公开资产与指纹.json)。",
    ]
    md("R15.2北湖景观精修报告.md",out)
    write(CHECK/"本轮结果.json",{"scene":OUT.name,"sha256":b["scene_sha256"],"lake_area_m2":geom["saved_water_area_m2"],
             "old_lake_area_m2":survey["original_water_area_m2"],"high_palms":palm_tall,"low_palms":palm_low,
             "bank_plants":low,"turf_area_m2":area,"turf_kernels":num_grass,"protected_meshes":proof["protected_mesh_count"],
             "west_bank_p95_grade_before":west_before,"west_bank_p95_grade_after":west_after,
             "region_white_preflight":"passed","saved_world_geometry":"passed"})


if __name__=="__main__":
    reference_notes()
    reports()
