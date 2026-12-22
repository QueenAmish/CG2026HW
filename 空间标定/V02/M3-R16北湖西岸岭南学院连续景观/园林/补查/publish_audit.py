"""Publish the local XY findings and cited source register for the targeted white-model audit."""

from hashlib import file_digest
import json
from pathlib import Path

from shapely.geometry import LineString, MultiPoint, Point, Polygon, mapping


HERE=Path(__file__).resolve().parent
R16=HERE.parents[1]
WORK=HERE/"工作"
COORD={"name":"V01 local XY", "parent_crs":"EPSG:32649", "axis":["east X","north Y"],"unit":"m",
       "origin_E_N_m":[734809.8384190148,2556389.1946327644]}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(name,data):
    (HERE/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")


def digest(path):
    with path.open("rb") as source:
        return file_digest(source,"sha256").hexdigest()


def photo(url,asset,epoch,direction,seen):
    return {"url":url,"private_asset":asset.relative_to(HERE,walk_up=True).as_posix(),
            "sha256":digest(asset),"when":epoch,"view":direction,"observation":seen}


def feature(key, name, geometry, sources, status, verdict, observation, **rest):
    assert geometry.is_valid and not geometry.is_empty
    full=f"R16/LANDSCAPE/SUPP/{key}"
    return {"type":"Feature","id":full,"geometry":mapping(geometry),"properties":{
        "component_id":full,"label":name,"evidence":sources,"status":status,"verdict":verdict,
        "observation":observation,**rest}}


def evidence_register():
    orig=HERE.parent/"工作"
    photos={
        "N-2017":photo("https://lingnan.sysu.edu.cn/alumni/article/118",WORK/"alumni-ln-2017-16.jpg","2017-07-08 活动",
                       "由北向南面对岭南堂北门，正文点名北门","合影两端有多球灯，画面中为大阶和石狮。"),
        "N-COLLEGE":photo("https://lingnan.sysu.edu.cn/node/3224",orig/"LN-college.png","2025 发布，拍摄未标",
                           "北庭斜向，玻璃门楣、台阶和成对石狮定向","多球灯成对，庭铺外太阳草和矮灌，画面左翼有两级低石床边。"),
        "N-2024":photo("https://huacheng.gz-cmc.com/pages/2024/11/11/SF12901525cb9b97328aef476aa1aafc.html",
                        orig/"LN-2024.jpg","2024-11-11 发布","北面正向，幕墙有北侧学人馆方向反射",
                        "双狮、低篱、白团球罩和林缘围合开敞前庭。镜面反射不作为实际地物。"),
        "WEST-2016":photo("https://ce.sysu.edu.cn/zh-hans/article/4041",orig/"FS-2016-a.jpg","2016-12-19 活动",
                            "双联图左为丰盛堂台阶附近向东／东北，见 586 端墙；右图为东南往西北",
                            "东前场开放，反打两根黑色多球灯、绿丛和树干。完整灯基和最北路线被人物、树冠遮挡。"),
        "S-2005":photo("https://ce.sysu.edu.cn/zh-hans/article/1238",WORK/"chem-campus-15.png","2005-07-28 发布，拍摄未标",
                        "从超泉南面沿轴向北，中央岭南堂门楣及玻璃弧面，两翼互证",
                        "透过前景开面和喷泉庭，左右列有多株直干羽状棕榈及外围阔叶树。"),
        "S-2016":photo("https://pages.stat.wisc.edu/~zjz/FERM2016/transportation.html",orig/"LN-2016.jpg","2016 会务页，拍摄未标",
                        "超泉南侧隔池向岭南堂南门，蓝池沿与 2005 学院图的喷泉庭方位互证",
                        "前景矮灌，视觉上两侧各见至少两根可辨高干羽状棕榈，留中央门庭及池景。"),
        "S-2017-AXIS":photo("https://k.sina.cn/article_1497087080_593bbc680340035pr.html",WORK/"sina-2017-axis.jpg",
                            "2017-07-28 发布","按惺亭与北侧轴线组合推定由北向南斜拍",
                            "近处圆形池／花坛与两边成熟树带，远处惺亭和开敞中轴。图中树足受遮，主要用于前后关系。"),
        "S-FOUNTAIN":photo("https://lingnan.sysu.edu.cn/node/3224",orig/"LN-fountain.png","2025 发布，拍摄未标",
                             "超泉东南侧斜拍，背后右边与 576 东立面相符",
                             "外坛低叶及背岸直干羽状棕榈。照片给树形，冠心读图不能定现存株数。"),
    }
    old=read(HERE.parent/"evidence.json")["sources"]
    for key in ("CAD21","MAP25","GREEN24"):
        photos[key]={k:old[key][k] for k in ("title","url","when","view","observation","limits")}
    photos["WEST-2024-PLANT"]={"url":"https://zwc.sysu.edu.cn/article/629","when":"2024-01-10",
                                "observation":"校方清单明确‘丰盛堂专变房’及主供关系，未附平面和地块，不能用来定蓝白矩形用途。"}
    photos["WHITE"]={"relpath":"保存件小品与地表回读.json","role":"Blender 独立保存件读回"}
    photos["GROUND"]={"relpath":"白模地表路线读数.json","role":"同 SHA 支承三角测点和冻结道路配准"}
    editions=read(WORK/"补查原始来源.json")["wayback"]["unique"]
    meta=read(WORK/"航片采集期查询及补页.json")["queries"]
    legacy=R16.parent/"M3-北湖西侧岭南学院R16/工作/航片取证"
    for e in editions:
        release=e["release_date"]
        sample=[m for m in meta if m["release_date"]==release]
        entries={r["region"]:next(l["attributes"] for l in r["layer_matches"] if l["id"]==4) for r in sample}
        acquisition={p["SRC_DATE"] for p in entries.values()}
        assert len(acquisition)==1
        d=acquisition.pop()
        stamp=f"{d[:4]}-{d[4:6]}-{d[6:]}"
        sample_source=entries["north"]
        assert int(sample_source["MaxMapLevel"])>=19>=int(sample_source["MinMapLevel"])
        tiles=[{k:t[k] for k in ("file","url","sha256")} for t in e["tiles"] if "sha256" in t]
        photos[f"AIR-{d[:4]}"]={"url":e["arcgis_item"],"view":"V01 正射北上，Z19；三个点的 30cm 采样层同源",
                               "observed_capture_date":stamp,"wayback_release_date":release,
                               "metadata_query":e["metadata_url"]+"/identify", "source_gsd_m":float(sample_source["SRC_RES"]),
                               "source_accuracy_m":float(sample_source["SRC_ACC"]),"sensor":sample_source["SRC_DESC"],
                               "tile_hashes_and_links":tiles}
        if d=="20250402":
            same=sum(digest(legacy/("影像_"+"_".join(t["file"].split("-")[-2:])))==t["sha256"] for t in tiles)
            photos[f"AIR-{d[:4]}"]["same_sha_as_project_original_tiles"]=same
    return photos


def findings(roads):
    line=lambda name:LineString(roads[name]["approximate_control_line"])
    return [
        feature("NORTH-GRASS", "北湖南缘至岭南堂北庭草芯", Polygon([(126,437),(135,436),(143,440),(145,448),
            (142.5,458),(144,468),(138.5,477.8),(128.5,478),(125.5,470),(127,459),(126,447)]),
            ("AIR-2025","AIR-2022","AIR-2019","AIR-2017","AIR-2012","GROUND","CAD21"),
            "photo_estimated","keep_lawn_with_separate_crowns",
            "多期见两翼密冠和中段开敞地。现白模草芯地面无硬地轴或实体小品。保留草坪、透光的分离冠和两端道路。"),
        feature("NORTH-FORECOURT", "岭南堂北部门庭及横路相接的硬地", Polygon([(123,421),(128,419),(138.5,418.5),
            (142.3,422.5),(140,430),(136.7,435.8),(131.5,435.5),(125.5,432.9),(121.7,426.5)]),
            ("AIR-2025","AIR-2022","N-2017","N-COLLEGE","N-2024","WHITE","CAD21"),
            "photo_estimated","keep_open_hardscape_check_north_paver_edge",
            "2017 和 2024 北门实照可辨阶、双狮、灯、铺地。最北圆边或斜边可参考 2022 航片。暗斑时有，庭中央保持开敞。"),
        feature("NORTH-OUTER-HARD-PAD", "岭南堂北横路以北硬铺鼓包候选", Polygon([(121.8,426.1),(126.5,425.4),
            (132,424.5),(139.4,425.1),(141.9,428.4),(139.9,433.5),(136.5,435.9),(131.7,435.5),(125.5,432.9)]),
            ("AIR-2022","AIR-2025","CAD21","WHITE","GROUND"),"photo_estimated","verify_and_continue_hardscape",
            "2022 航片大块浅亮庭地在横路北侧伸向草芯，2021 校务旧图有相同鼓边。保存断面 Y425.66–435.40 的21个中线点为码0。",
            xy_uncertainty_m=2.8),
        feature("NORTH-DARK-TRACE", "北庭多期不连续暗斑", Point(134.1,432.6),
            ("AIR-2025","AIR-2022","AIR-2017","AIR-2012","WHITE","N-2024"),"photo_estimated","identity_unverified",
            "2025 现航片和 2017 影像有暗斑伴小亮点；2022 同处偏白，2012 影像见模糊深块。无可确认同物近照。",
            xy_uncertainty_m=4.0, saved_native_z_m=10.585),
        feature("NORTH-LAMPS", "北阶现有两根多球庭灯", MultiPoint([(126.3,417.7),(139.0,415.45)]),
            ("N-2017","N-COLLEGE","N-2024","WHITE"),"documented","retain_existing_components",
            "门阶两侧灯从 2017 已能辨认，R16 保留支柱与球罩；两端是工程模型约位。",
            saved_component_stem="site.lanterns_north", saved_combined_bbox_3d_m=[[125.86,414.99,10.55],[139.47,418.18,13.25]]),
        feature("NORTH-RAISED-BED", "北阶东侧可辨低石种植床", Polygon([(139,416.1),(143,415.3),
            (145.5,416.1),(144.7,418.45),(140,419.6)]),
            ("N-COLLEGE","N-2024","WHITE"),"photo_estimated","white_geometry_candidate_check_edges",
            "定向照片画面左翼有浅灰两级床边，接红褐矮灌，内侧远离门阶净宽。边缘在本模型为待核候选。",
            xy_uncertainty_m=2.5, curb_height_m=[.25,.5]),
        feature("NORTH-LAKE-CROSS", "既有北湖南岸横路", line("北湖南缘横路"),
            ("AIR-2025","AIR-2022","CAD21","GROUND"),"documented","retain_existing_route",
            "开敞横道为草坡北边的实际隔断，保存地面可读沥青、慢行硬面。"),
        feature("JT-W-SPINE", "伍沾德堂西纵廊复验带", line("伍沾德西校道"),
            ("AIR-2022","AIR-2017","AIR-2019","CAD21","WEST-2016","GROUND"),"documented","confirm_continuous_paved_surface",
            "西纵路连通关系明确；保存件只在 13/112 的中线点读到 road.001，其余是代码 151。",
            reference_clear_width_m=2.2),
        feature("JT-W-GATE-JOIN", "接伍沾德堂西门阶脚", line("伍沾德西门横接"),
            ("AIR-2022","AIR-2017","CAD21","GROUND","WHITE"),"photo_estimated","preserve_step_join_verify_short_surface",
            "西门、台基及承托均在保存件。最西数站仍为通用地表，铺装现状需结合纵廊边线。"),
        feature("FS-N-BLUE-COVER", "丰盛堂北圆端外蓝白盖面", Polygon([(44.5,478),(47,476),(54.5,477.8),
            (55.5,484.9),(51,486.8),(45,485.5)]),
            ("AIR-2025","AIR-2022","AIR-2019","AIR-2017","AIR-2012","WEST-2024-PLANT","WHITE"),
            "photo_estimated","hold_unknown_small_structure",
            "多期反复见直边蓝白矩形及深边，跨期有偏移。保存件该处只见地面。实体可能是小附房、棚或设备盖，具体用途、檐口和高度未证。",
            xy_uncertainty_m=4.5, approx_candidate_plan_m=[9,7]),
        feature("FS-E-PHOTO-LAMPS", "丰盛堂东前场反打见多球庭灯", Polygon([(48,427),(62,425),(70,436),(62,451),(52,446)]),
            ("WEST-2016","AIR-2022","AIR-2025","WHITE"),"photo_estimated","verify_current_foot_positions",
            "2016 同址反打可辨两根深杆的多球庭灯，与门口树丛相邻。候选区只表示照片内容的场地范围。"),
        feature("SOUTH-WALK", "岭南堂南门至超泉北缘步道", line("岭南堂南纵向铺面"),
            ("AIR-2022","AIR-2025","AIR-2019","S-2005","S-2016","CAD21","GROUND"),
            "photo_estimated","confirm_continuous_paved_surface",
            "最清楚影像为 2022-09-24；可追南横路前后及向北接硬庭。当前白模可走地面连续，但 44/57 中线点为码 0。",
            reference_clear_width_m=2.8, supplement_uncertainty_m=3),
        feature("SOUTH-FOUNTAIN-RETURN", "超泉北翼浅色折接", line("超泉北翼折接"),
            ("AIR-2022","AIR-2017","AIR-2025","CAD21","GROUND"),"photo_estimated","check_turn_connection_to_ring",
            "2022 航片在 Y351–356 显示横向短折，接南纵径再转向池北开口，2017 局部可见。25 个中线点有码 0 的支承。",
            supplement_uncertainty_m=3),
        feature("SOUTH-PALMS", "超泉南庭两翼历史羽状棕榈", MultiPoint([(109.5,374.3),(116.1,372.7),
            (129.2,370.6),(136.5,369.2)]),
            ("S-2005","S-2016","S-2017-AXIS","S-FOUNTAIN","CAD21","AIR-2022","AIR-2025"),
            "photo_estimated","verify_current_individuals",
            "历史两翼高干羽状棕榈可见，2021 底图支持南阶前分列树位。最高辨识度影像可保留冠带，2025 航片树影重叠，现生每株未定。",
            candidate_height_m=[10,16],candidate_crown_diameter_m=[4.5,7],xy_uncertainty_m=5),
        feature("FOUNTAIN-CENTRE", "超泉保存中心", Point(113.6331950067,334.663725662),
            ("S-FOUNTAIN","AIR-2022","WHITE"),"documented","retain_saved_geometry",
            "保存件沿用冻结超泉中心，2022 航片可以辨认池缘与向北折接。"),
    ]


if __name__=="__main__":
    sources=evidence_register()
    audit=read(HERE/"白模地表路线读数.json")
    data=findings(audit["point_probes"])
    ids=[r["id"] for r in data]
    assert len(ids)==len(set(ids))
    assert all(set(r["properties"]["evidence"])<=sources.keys() for r in data)
    scene_hash=audit["source_white_sha256"]
    assert scene_hash==read(HERE/"保存件小品与地表回读.json")["sha256"]
    write("补查位置.geojson",{"type":"FeatureCollection","coordinate_reference":COORD,"source_white_sha256":scene_hash,
                            "evidence_file":"补查证据.json","features":data})
    write("补查证据.json",{"as_of":"2026-12-12","coordinate_reference":COORD,"source_white_sha256":scene_hash,
                            "sources":sources,"saved_readbacks":["保存件小品与地表回读.json","白模地表路线读数.json"],
                            "source_media_policy":"原图和叠底图仅用于工作站内部核对。"})
    print(len(data),"local audit features",scene_hash,flush=True)
