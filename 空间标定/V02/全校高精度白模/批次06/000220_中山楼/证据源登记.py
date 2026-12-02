"""Register the evidence read for the 474 Zhongshan administrative building."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


HERE=Path(__file__).resolve().parent
V02=HERE.parents[2]
P=HERE/"取证暂存"
PHOTO_RIGHTS="公开参考可读，未获得再分发许可，原图保留在本地取证。"
ARCHIVE_STAIR="https://zwc.sysu.edu.cn/article/765"
PLAN_2021_NOTICE="https://zwc.sysu.edu.cn/article/372"
SCENE_URL="https://www.720yun.com/t/05vktqp9rdl?scene_id=74100117"


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def archive(p,rights=PHOTO_RIGHTS):
    return dict(path=Path(os.path.relpath(p,HERE)).as_posix(),bytes=p.stat().st_size,sha256=sha(p),rights=rights)


def evidence(id,title,publisher,url,kind,era,observations,limits,**details):
    return dict(id=id,title=title,publisher=publisher,url=url,kind=kind,era=era,observations=observations,limits=limits,**details)


def build():
    docs=read(P/"正式资料下载.json")
    photos=[]
    for filename in ("取证网页及图片目录.json","取证网页及图片目录_二轮.json"):
        photos.extend(read(P/filename)["images"])
    photo_index={(r['tag'],r['n']):r for r in photos}

    def media(key,*indices):
        rows=[photo_index[key,index] for index in indices]
        return [{"url":r['url'],"frame":r['name'],"native_size":r['size'],**archive(P/"资料影像"/r['name'])} for r in rows]

    def pdf(key):
        return archive(P/(key+".pdf"))

    r=[
        evidence("ZS-R001","冻结 R001 地形和平面输入","校区 V01 与 V02 工程","campus_input.json","frozen_v01_reference","V01 至白模阶段",
                 ["474／way/301470853／SYSU-SC-DRAFT-PART-000220，连续 C 形轮廓 2345.259 m²。",
                  "局部坐标为 EPSG:32649 米制同源平移，EGM2008 场景显示 H0=0。"],
                 ["真实基底和整体高度字段为空；校园旧场景没有分解钟塔和翼体不同的屋顶。"],
                 archive=[archive(HERE/"campus_input.json","project frozen input"),archive(HERE/"terrain_input.json.gz","project frozen input")]),
        evidence("ZS-GBA","冻结 GBA 参考高度 000230","GlobalBuildingAtlas 与工程冻结配对",
                 "../../../M2审查/osm_gba_matches_v01.json","unapproved_remote_sensing_relative_height","V01 参照",
                 ["R001 对应 B1.1 条目 SYSU-SC-DRAFT-HEIGHT-000230，参考高度 23.319 m。",
                  "源 osm/301470853，IoU 0.9999999999288447，产品原始 variance 14.7225，pending / approved_for_blockout=false。"],
                 ["源高度为整个 OSM 母形的一项估计，不能当作钟塔顶及各楼翼的米制实测值。"],
                 archive=[archive(V02/"M2审查/osm_gba_matches_v01.json","project frozen input"),
                          archive(V02/"M2-B1/building_registry_b1_1_draft.sqlite","project frozen input")]),
        evidence("ZS-ID","校方楼号身份索引","中山大学网络与信息中心、总务部",
                 "https://inc.sysu.edu.cn/article/481","official_identity_crosscheck","2020/2026",
                 ["474 栋为中山楼。另列 486 张弼士堂、487 梁銶琚堂、488 学生宿舍。",
                  "2026 校方停水抢修通知把 474 中山楼与 488 分列，排除误用宿舍高 27.2 m、十二层等资料。"],
                 ["用途分类和楼号获证。具体的内部一期、二期边界需图纸。"],
                 corroboration=["https://zwc.sysu.edu.cn/article/835","https://sese.sysu.edu.cn/article/2900"],
                 archive=[pdf("校2025_校园考点图")]),
        evidence("ZS-488-EXCLUDE","488 宿舍修缮工程文物批复和中标公告","广州市文物局、中国政府采购网",
                 "https://wglj.gz.gov.cn/gkmlpt/content/10/10786/post_10786737.html","official_exclusion_neighbour_project","2026",
                 ["对象为 488 栋学生宿舍和与保护地带的关系，2026-10-29 公布中标。单独对应工程 part 000137。"],
                 ["488 改造工程与 474 中山楼分开，不把施工、屋面及住用内容作为本栋设计来源。"],
                 corroboration=["https://www.ccgp.gov.cn/cggg/zygg/zbgg/202610/t20261029_27587415.htm"],
                 archive=[archive(P/"邻楼488批复.html")]),
        evidence("ZS-FOUNDATION13","中山楼 2002 落成校史及前期斜航拍","中山大学教育发展基金会",
                 "https://edf-edaao.sysu.edu.cn/article/637","official_history_and_historic_aerial","2013 发布，照片拍摄日期未明；追述 2002-11-09",
                 ["曾宪梓先生捐资兴建，2002 年 11 月 9 日举行落成；办公用途。钟楼部分参考原中大钟楼。",
                  "照片辨认东立面、可见一翼外侧窗、旧白色墙身、较深色前部玻璃、两侧旧小顶及中塔。"],
                 ["旧外观与 2021/2026 近期立面有差异，旧幕墙和橙色小亭顶保留对照。照片出版日期不能认作拆改日期。"],
                 frames=media("基金会637",1),
                 corroboration=["https://www.sysu.edu.cn/news/info/1971/247101.htm","https://ggw.sysu.edu.cn/wlyd/wl04/1124608.htm",
                                "https://news.sohu.com/80/24/news204232480.shtml"]),
        evidence("ZS-DRONE-CURRENT","中山医学院官方相册的中山楼近正面航拍","中山大学中山医学院",
                 "https://zssom.sysu.edu.cn/Gallery","official_oblique_aerial_photo","未标拍摄日期，外观与 2021/2026 当前形制相符",
                 ["夕阳原图有现塔顶部小方亭及浅圆拱顶，中央塔身、初层裙门厅和两侧垂直窗场分别可辨。",
                  "用于带误差的立面比尺。测点像素坐标和按 R001 东立面长边反算的结果进取证计算.json。"],
                 ["斜航拍有透视缩放，所得高度和塔宽按估计状态保存。"],frames=media("医学院相册",15)),
        evidence("ZS-FRONT23","迎新交通攻略的中山楼地面正立面","中山大学供稿、中国教育在线",
                 "https://fgw.sysu.edu.cn/zhuhai/article/2667","official_credited_front_photo","2023 报道，原拍摄日未标",
                 ["完好可辨东面三拱、近面的双层山墙门廊、中部高拱窗、两端折角主体、分层色带和阶梯／前场。",
                  "前场中心宽阶、两端接较低侧路，中间两个浅景观分隔带。"],
                 ["低角度存在较强透视，入口外檐宽作另一路交叉估计。塔冠顶部有遮挡。"],
                 frames=media("交通攻略",20),corroboration=["https://www.eol.cn/guangdong/gdgd/202308/t20230802_2455408.shtml"]),
        evidence("ZS-VR21","校方云招生公开 360 度实景中山楼机位","中山大学招生公开资料、中国教育在线与 720 云",
                 SCENE_URL,"official_public_panorama_browser_checked","2021-06-14 发布；截取时为 2026-12-02",
                 ["已在公开播放器点选正门机位 74100117，真实图可辨成组窗、夹在窗格的金属百叶、两柱间拱券、中轴门厅及广场铺地。",
                  "校园全貌 74100127 覆盖同区域，支持建筑与东侧场坪、北邻礼堂的关系。"],
                 ["地面 360 度为同机位转动。背向或远处绿荫不能从该机位独立确认西立面细部。截图只用于核证。"],
                 archive=[archive(P/"中大校园全景入口.html"),
                          archive(P/".playwright-cli/page-2026-12-01T21-59-41-383Z.png"),
                          archive(P/".playwright-cli/page-2026-12-01T21-58-23-140Z.png")],
                 corroboration=["https://psy.sysu.edu.cn/article/1027","https://www.720yun.com/t/05vktqp9rdl?scene_id=74100127"]),
        evidence("ZS-VR-NW","西区体育场全景远望中山楼西北侧","中山大学云招生公开资料、中国教育在线与 720 云",
                 "https://www.720yun.com/t/05vktqp9rdl?scene_id=74100125","official_cross_view_behind_trees","2021-06-14 发布；截取时为 2026-12-02",
                 ["操场场地机位朝建筑方向看，474 钟塔背面上部及部分黄色翼体屋面出现在树冠上。",
                  "与校园全貌、正射片交叉确认西北方向的屋顶上轮廓。确认并非 488 宿舍。"],
                 ["这一机位距楼较远，树叶遮住下部，不能从中复原后立面窗口和独立西门。"],
                 archive=[archive(P/".playwright-cli/page-2026-12-01T22-08-18-830Z.png")]),
        evidence("ZS-NOV26","2026 年中山楼门前广州日报实拍","广州日报、花城+",
                 "https://huacheng.gz-cmc.com/pages/2026/11/19/50dc395dd0b44fd68138d9fb1548516f.html","press_photograph_on_site","2026-11-19 发布",
                 ["东部入口三拱中的两侧组及入口内方柱、白拱券、青灰侧石座、栏侧弧形石边、落地门玻璃及校徽、近地分段台阶。",
                  "窗内细格和红砖水平饰带是近期实景，2021 VR 呈同类外观。"],
                 ["树遮挡各张照片的一部分。未含后院全面和钟塔完整计量。"],frames=media("近日木棉",5,8,9,11)),
        evidence("ZS-ORTHO25","Esri World Imagery 2025-04-02 中山楼屋面","Esri World Imagery / Vantor WV02",
                 "https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9","published_geographic_imagery_visual_reference","2025-04-02 collection，2026.R01 发布",
                 ["实读 Z19 局部影像。由可见屋面辨识东向连接带、南北翼、西开内院、折角端体和南／东外车场。",
                  "官方元数据 GSD 0.5 m、位置精度字段 8.47 m。屋面像素有高物侧移，维持已有 R001 地面边线。"],
                 ["影像只用于形制核对，地理精度字段及像元大小各有口径；研发临时原图不作为新校园法定底图。"],
                 archive=[archive(P/"Esri实景研究_z19.png"),archive(P/"Esri_Z19来源.json")]),
        evidence("ZS-ROADS24","西区道路工程施工图阶段总平面","中山大学总务部、道路工程设计单位",
                 docs["总务2024_西区道路施工"]["url"],"official_ground_plan_with_linkages","2024-03，2024 发布",
                 ["图面分别标出 474、486、487、488、大榕路，474 北缘存在连续梯段和位于西侧的路段，东有车场方向。",
                  "记下北阶图素，经两基点拟合映射到 R001，连接台试显。"],
                 ["本页是道路范围图，建筑轮廓保真性与表记时态未知。独立校核的角点偏差进取证计算.json。"],
                 archive=[pdf("总务2024_西区道路施工")]),
        evidence("ZS-ECO21","474 南侧生态停车场施工和绕行","中山大学总务部",
                 PLAN_2021_NOTICE,"official_site_work_notice","2021-06 至 07",
                 ["明确工程围场在中山楼南侧，绿化带设植草砖、贺丹青堂通道及道路范围。本文用图核南侧近场。"],
                 ["施工围栏和过渡交通示意属于当年临时措施。旧态只保留证据。"],
                 archive=[archive(P/"生态场372.html"),pdf("总务2021_生态停车场围闭")]),
        evidence("ZS-L1-CAD21","生态停车工程附图中的南翼首层建筑详底","中山大学总务部",
                 docs["总务2021_生态停车场围闭"]["url"],"official_partial_ground_floor_architectural_plan","2021-06 图面",
                 ["顶部实际可见分隔墙、门扇旋向、靠南外墙的连续窗型、窗口号 C2231 等。近南侧有成排办公组、长廊工作台、卫生间和可见梯段。",
                  "图示标高 17.50、17.46、邻近室外 15.04、17.34 等按图保留；可画相对坡度。"],
                 ["楼层底图有裁切。工程官网未发现完整室内竣工包及该标高的垂直高程基准，绝对值不能与 EGM2008 直接混用。"],
                 archive=[pdf("总务2021_生态停车场围闭")]),
        evidence("ZS-STAIR25","一期电梯更换施工公告","中山大学总务部",
                 ARCHIVE_STAIR,"official_circulation_writeup","2025-07-30 至 2025-09-06",
                 ["一期有两台电梯更换。施工期间可使用中山楼西侧电梯或楼梯。"],
                 ["电梯和楼梯同时提供通行。电梯井精确位置、品牌及现状改造细部尚待原图。"],
                 archive=[archive(P/"电梯765.html")]),
        evidence("ZS-USC21","大学服务中心搬新址后的物件和大厅","中山大学新闻网及数字报",
                 "https://www.sysu.edu.cn/news/info/1201/77341.htm","official_service_lobby_photos","2021",
                 ["照片证实暖色饰面构造节奏、弧壳太空舱座椅、视线可穿的行列窗、阅览角、便民设备、多机位打印、一套大型主屏和弧形柜台。",
                  "按现有白模目标用实际厚度、座椅轮廓、屏框和浅浮雕，不引入贴图。"],
                 ["同层用途和物件有来源，已知没有完整房间测图。某些配图为事件或网站界面，不能进正式模型。"],
                 frames=media("服务大厅77",4,5,8)+media("服务大厅4397",14,15,19,20,22),
                 corroboration=["https://xiaobao.sysu.edu.cn/index.aspx?conid=4397"]),
        evidence("ZS-USC25","国际学生服务中心办理地点及自助区实景","中山大学国际学生部门",
                 docs["校2025_国际生手册"]["url"]+"#page=47","official_access_destination","2025",
                 ["南校园大学服务中心在中山楼二期一层，独立操作区域和自助打印机受公开照片支持。"],
                 ["办理地址确认楼层，尚不能把空间定位到几何北翼或南翼。"],
                 archive=[pdf("校2025_国际生手册")]),
        evidence("ZS-PHASE2-EARLY","二期业务日期下限","中山大学教务部/电子与信息工程学院",
                 "https://jwb.sysu.edu.cn/jwb-prod/sites/default/files/2021-09/%E4%BA%A4%E6%8D%A2%E7%94%9F%E7%A6%BB%E6%A0%A1%E9%80%80%E5%AE%BF%E6%8C%87%E5%BC%95.pdf#page=2",
                 "official_historic_use_floor","2017 指南、2018 通知",
                 ["原指南载南校园服务地中山楼二期一楼，2018 科研公告载二期 305，支持二期于 2018 已有三楼功能。"],
                 ["项目批复开工日期、整个扩建边界未知。"],corroboration=["https://seit.sysu.edu.cn/article/1551"]),
        evidence("ZS-GUIDE25","中山楼二层财务对外服务","中山大学国际学生部门",
                 docs["校2025_国际生手册"]["url"]+"#page=15","official_floored_public_office","2025",
                 ["集中核算服务 221 地址在南校园中山楼。楼层口径可进入功能表。"],
                 ["房号指向咨询地点，没有可公开验证的空间对应，仅示意室内功能。"],archive=[pdf("校2025_国际生手册")]),
        evidence("ZS-PROC-DOC22","原学校采购书中的二期财务窗口地址","中山大学",
                 "https://qccdata.qichacha.com/tender/attach/0b2bdec4ebdea22767cf17a1c5c748ac.pdf#page=77","primary_issued_document_on_public_mirror","约 2022",
                 ["学校原文明确二期 2 楼综合受理窗口，交叉验证公开二层业务。"],
                 ["尽取空间信息，没有公开转载文件内无关的账户、联系方式或窗口动线细节。"]),
        evidence("ZS-RESEARCH","一期三层的科研管理办公","中山大学科学研究院",
                 "https://research.sysu.edu.cn/contact-us","official_department_address","网页现行",
                 ["科研院联系方式有一期 308 和其他三层服务用房，支持科研行政工作环境。"],
                 ["房号资料不代表已知门洞坐标和完整各房界线。"]),
        evidence("ZS-STAFF24","机关职工小家公开照片和楼层","中山大学党委机关委员会",
                 "https://jgdw.sysu.edu.cn/article/1751","official_staff_space_and_photos","2024 报道，回溯2023",
                 ["有 431 公共教职工空间，二期三、四楼电梯口旁有阅览、运动、文化使用。采用图片支持的不同椅形与健身设施。"],
                 ["新闻包含多处其他活动照，只使用与此空间可区分的一张相关实景。不同年份设施状态保持来源。"],
                 frames=media("职工小家1751",6)),
        evidence("ZS-INTERNATIONAL14","中山楼访客会见室历史用途","中山大学英文网",
                 "https://www.sysu.edu.cn/newsen/info/1691/48431.htm","official_historical_vip_room_reference","2014",
                 ["同楼历史有可接待国际访客的会谈空间。可作为通用会谈场景参考。"],
                 ["没有已核现状房间门号、层位和家具布置图。后期会谈演示按现状办公类型设计。"],
                 archive=[archive(P/"礼宾会谈2014.html")]),
        evidence("ZS-PERSONNEL","南校园中山楼一期 5 层办公用途","中山大学人力资源管理处",
                 "https://rcb.sysu.edu.cn/lxwm","official_office_address","现行网页",
                 ["公布一期五层业务地点，支持五层办公。"],["办公室隔墙、人员名单、设备未经核，采用无个人信息的合理补足。"]),
        evidence("ZS-AUDIT","二期五层审计办公用途","中山大学审计处",
                 "https://audit.sysu.edu.cn/about/duty","official_office_address","现行网页",
                 ["二期五层审计办公室地点确认。"],["没有平面门洞和现状室内照片的对应。"],archive=[archive(P/"审计处.html")]),
        evidence("ZS-AUDIT6","六层会议室的家具和设备照片","中山大学审计处",
                 "https://audit.sysu.edu.cn/article/386","official_photo_meeting_room","2024-09",
                 ["明确为中山楼六楼会议，室内长桌及会议设施照片可核。另一条同楼层业务会议公告支持空间用途。"],
                 ["容量、固定房号、同时拍摄的桌椅接边及窗位置未经可靠测绘。"],frames=media("审计六楼386",1),
                 corroboration=["https://audit.sysu.edu.cn/article/400"]),
        evidence("ZS-PHASE1-L6","一期六楼办公室资料","中山大学党委机关委员会",
                 "https://jgdw.sysu.edu.cn/article/623","official_phase_floor_use","2020",
                 ["公告使用一期 606-2，记录一期存在至少六楼。"],["不能由该门号定位楼翼或推断第七层是否覆盖一期。"]),
        evidence("ZS-MEDIA7","二期七楼的新闻与行政会议","中山大学校报、党委宣传部、工会",
                 "https://xcb.sysu.edu.cn/lxwm/index.htm","official_upper_floor_use","2021–现行资料",
                 ["校报编辑部刊物底页有二期 719，宣传部公布中山楼七楼地址，历史工会资料有七楼会谈。"],
                 ["楼层存在有证，现状房间布局、七层全平面和楼帽内部层位尚未完整取得。"],
                 archive=[pdf("校报2021_七楼标识"),archive(P/"七楼宣传部.html")],
                 corroboration=["https://zdgh.sysu.edu.cn/search?page=193"]),
        evidence("ZS-GARAGE24","总务部现用车库记录","中山大学总务部",
                 "https://zwc.sysu.edu.cn/node/660","official_facility_confirmation","2024-08",
                 ["通知单列 474 中山楼车库，校方资料支持这一设施存在。"],
                 ["地下或半地下范围、坡道口和竖向分隔还未确认。露天车场与车库各自登记。"]),
    ]
    input_data=read(HERE/"campus_input.json")
    assert len({q['id'] for q in r})==len(r)
    return dict(part_id=input_data["part_id"],entity_id=input_data["entity_id"],geometry_revision=input_data["geometry_revision"],
                campus_number=474,display_name="中山楼",source_dissemination=PHOTO_RIGHTS,records=r)


if __name__=="__main__":
    (HERE/"evidence.json").write_text(json.dumps(build(),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
