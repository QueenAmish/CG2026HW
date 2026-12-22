"""Build the handoff from the measured scene reports and published camera outputs."""

from pathlib import Path

from PIL import Image,ImageDraw,ImageFont,ImageOps

from project_r15 import BASE_SHA,CITY,FINAL,PREVIEW,REVIEW,ROOT,WHITE,digest,read,write


FONT=Path("C:/Windows/Fonts/msyh.ttc")


def font(size,bold=False):
    return ImageFont.truetype(str(FONT.with_name("msyhbd.ttc") if bold else FONT),size)


def shot(stage,cam):
    path=next((PREVIEW/stage).glob(cam+"_*.png"))
    key=read(PREVIEW/stage/"保存件出图记录.json")["shots"][path.name]
    assert key["sha256"]==digest(path)
    return path


def sheet(name,title,subtitle,items):
    width,col,x0,x1=1550,719,45,786
    pitch,thumb,origin=548,442,147
    im=Image.new("RGB",(width,origin+pitch*len(items)+33),"#f3f1e8")
    draw=ImageDraw.Draw(im)
    ink,text="#173c40","#485a58"
    draw.text((x0,22),title,fill=ink,font=font(40,True))
    draw.text((x0,78),subtitle,fill=text,font=font(20))
    draw.line((x0,118,width-x0,118),fill="#c2ccbf",width=2)
    refs={}
    for i,(label,note,left,right,t1,t2) in enumerate(items):
        y=origin+i*pitch
        for x,file,c in ((x0,left,t1),(x1,right,t2)):
            draw.text((x,y-11),c,fill=text,font=font(20,True))
            with Image.open(file) as src:
                frame=ImageOps.fit(src.convert("RGB"),(col,thumb),Image.Resampling.LANCZOS)
            im.paste(frame,(x,y+21))
            refs[file.relative_to(PREVIEW).as_posix()]=digest(file)
        draw.text((x0,y+469),label,fill=ink,font=font(24,True))
        draw.text((x0,y+504),note,fill=text,font=font(19))
    output=PREVIEW/name
    im.save(output,"JPEG",quality=94,optimize=True,subsampling=0)
    return {"file":name,"sha256":digest(output),"photos":refs}


def main():
    result=read(REVIEW/"精修保存件验收.json")
    result_build=read(REVIEW/"R15精修装配记录.json")
    stamp=digest(FINAL)
    assert result["scene_sha256"]==stamp==result_build["scene_sha256"]
    assert read(PREVIEW/"白模/保存件出图记录.json")["source"]==digest(WHITE)
    assert read(PREVIEW/"精修/保存件出图记录.json")["source"]==stamp
    roads=[
        ("N02","R14 西接口至园北路","沿原地表接回西段沥青道，保留路肩及既有走线。"),
        ("N03","逸仙路湖东侧通行带","局部缓和横坡、原中心线纵向不动。浅灰花岗岩保留已有实体拼缝。"),
        ("N06","滨江东路西口","公路、挡墙、标线和慢行走廊分层。小尺度沥青颗粒使用实扫。"),
        ("N11","并行慢行下穿","沿实体混凝土衬面通向洞内，保留独立净空和分段路面。"),
    ]
    road_page=sheet("道路白模与PBR同机位.jpg","道路从白模到实扫材质","同一保存坐标  /  校园道路、城市车行与慢行",
                    [(title,note,shot("白模",key),shot("精修",key),"白模","精修") for key,title,note in roads])
    greens=sheet("北门滨江与植被近景.jpg","从北湖走到临江","北湖岸、校门和上盖广场同址取证",
                 [("北湖、入口和北门", "沿原路保持可走路径。通过真实地表保留植被、开敞铺面和近地层。",
                   shot("精修","N10"),shot("精修","N05"),"北湖与学人馆","面向珠江的北门石坊"),
                  ("滨水步道与道路分层","河岸压顶和栏杆是实体构件，远处道路两端按选区边线结束。",
                   shot("精修","N09"),shot("精修","N12"),"滨江眼高","东洞口与地上支路")])
    write(PREVIEW/"R15图册指纹.json",{"white":digest(WHITE),"final":stamp,"pages":[road_page,greens]})
    plant=result_build["stages"]["campus_planting"]
    understory=sum(plant["understory"].values())
    art=result["material_and_planting"]
    z=result["grade_separation"]
    upper_gap=z["vertical_separation_m"]
    drives=result["city"]["motor_lanes"]
    motor_rays=sum(a["floor_ray_count"] for a in drives.values())
    city_clear=min(a["min_clearance_m"] for a in drives.values())
    sward=plant["sward"]["processed_patch_count"]
    pbr=result_build["stages"]["city_material"]
    title="# 松园湖至北门滨江 R15 技术交接"
    report=f"""{title}

本轮在 R14 新体育馆西侧的原路口继续向北西接，从园北路经逸仙路到北门、滨江步道与中大北门隧道。白模、复验后场地及 PBR 精修均有独立可打开的保存件。空间基准沿用 V01 的 EPSG:32649 米制原点、东向 X、北向 Y、上 Z 和项目 EGM2008 显示高程。 [选区与证据](选区与市政调查.md) · [整体道路分层](预览/道路与滨江分层总图.png)

## 道路和场地的验收

| 对象 | 保存版结果 |
|---|---|
| 校园道路 | 园北路西段约 192.74 m，逸仙路东线约 96.66 m。再经转接石铺和短步段到实际校门。1,650 个原轨迹点复验和 1,358 个闭合石板与边石复验通过。 |
| 湖东路幅 | 在原 R09 显示路面局部把约 13% 的横坡缓和至约 2%–2.5%。保持中心纵断和两端接口。显示挖方 10.351 m³、填方 10.558 m³，净填约 0.21 m³。 |
| 地上北门 | 实际校园门禁的位置与距它约 70 米的江侧牌坊分别处理。五跨、十二柱、原题额实体凹槽及上盖步行面从保存件复验。 |
| 城市下穿路 | 两条对向线路合计四车道。{motor_rays:,} 个机动车道投影和层面探针通过。临时模型净空最小值约 {city_clear:.2f} m。地上广场至车行面的保存件读数差约 {upper_gap[0]:.2f}–{upper_gap[1]:.2f} m。 |
| 慢行下穿 | 沿 2026 交通管理资料表达洞内水泥面、洞外沥青。修补独立侧墙和上盖，洞口端柱避开有效步行带。{z["slow_floor_controls"]} 个原面采样、{z["slow_roof_controls"]} 个顶板探针和 {z["slow_through_portal_body_controls"]} 个入洞净空探针通过，显示净空最小约 {z["slow_min_clearance_m"]:.2f} m。 |
| 建筑接地 | 地环与 R14 交界只保留已有承托。原校内土面和两栋自带场地按精确投影去重。学人馆首层和 B1 的显示地表隔离后，20,041 个检查点不再穿入。地环大楼 14,237 个保护域点均通过复验。 |

[道路白模与材质同机位](预览/道路白模与PBR同机位.jpg) · [公路纵断](预览/滨江东路与慢行下穿纵断.png) · [保存版交叉验收](复核/精修保存件验收.json) · [室内地表保护复验](复核/室内地表保护终验.json) · [接地去重依据](北门/建筑自带接地投影.md)

这次使用的道路照片、航片和施工报道用来判读路缘、坡道与构造关系。地形贴合的数字来源于模型；市政实测纵断面、逐车道路幅、门禁设备和现场通行规定仍待补充。模型中珠江的岸壁、地上步道、码头临水廊桥和地下道路属于不同几何层。地环及学人馆的已验白模继续保留原模型室内、台阶和细部。 [改造后市政坡道](https://jtj.gz.gov.cn/gkmlpt/content/10/10696/post_10696116.html) · [校方隧道工程回顾](https://www.sysu.edu.cn/news/info/2171/568161.htm)

## 材质、水面和植被

- 新区域用 {pbr["scan_maps"]} 张 CC0 实扫图表达沥青和两类混凝土，按米制设置 Base Color、Roughness 与 OpenGL 法线。逸仙路与广场可近看真实铺石边缘。两栋建筑与牌坊细部按构件分配外砖、石材、玻璃、室内墙或金属，照相能确认江侧题额暗朱红，校内侧保持低对比深石凹槽。 [扫描来源与许可](材质贴图/扫描资源署名及指纹.json) · [校园道路材质](道路/校园道路PBR材质与复验.md) · [建筑材质](北门/建筑PBR状态与复验.md)
- 在本轮新增范围中布置 {plant["tree_count"]} 株生成式实体乔木、{understory} 组灌叶、蕨叶或枯叶和 {sward:,} 个短草实例。树干、分叉和叶片为三维几何。树位由树冠高度参考与同址可植域筛选，并按保存地表重新定根。高度、品种和未获实照单株的根位均为显示推定。短草沿用 R14 相机距离分级，叶片、草底与 {plant["sward"]["natural_road_shoulder_faces"]:,} 个可植路肩面共用世界坐标色场。硬铺、湖面和室内有独立排除。 [林下与滨水近景](预览/北门滨江与植被近景.jpg) · [北门滨水改造依据](https://zfcj.gz.gov.cn/zjdt/zjxw/content/mpost_10532523.html)
- 北湖沿用旧版水平显示水面。珠江与北湖采用折射、粗糙度和随帧变化的微浪法线。岸壁与护栏绘制有实体厚度。新增 {pbr["covered_road_and_walk_lights"]} 盏配光属于下穿空间的视觉预览。全局光照用 Cycles 检查，浏览器性能和实际水位尚待实测。 [正射与标高](预览/滨江东路与慢行下穿纵断.png)

## 可复现与交接

从独立 ZIP 打开 Blender 文件即可检查。工程再装配保留父目录 R14、R09、R12、原验收学人馆和地环文件。先运行场地及市政规划，再合成白模并重开，原室内保护域用独立射线复验。通过后合成材质、光照及植被。精修重开后白模原有 {result["preserved_white_mesh_objects"]:,} 个 Mesh 对象的几何和世界变换逐一比对。私有工作图保留在原工作目录。

| 内容 | SHA-256 |
|---|---|
| 冻结松园湖 R14 | {BASE_SHA} |
| 独立白模 | {digest(WHITE)} |
| R15 完成场景 | {stamp} |

[分层 GeoJSON](复核/R15校园及市政分层路网.geojson) · [项目装配清单](复核/R15精修装配记录.json) · [OSM 贡献者和许可](https://www.openstreetmap.org/copyright)
"""
    (ROOT/"R15技术与交接.md").write_text(report,encoding="utf-8")
    guide="""# 松园湖至北门滨江 R15

在 Blender 5.2 打开 [接续精修场景](松园湖至北门滨江_接续精修R15.blend)，或打开 [独立白模](园北路与北门滨江_连续白模R15.blend) 核对接地和道路线形。默认活动相机为 N01 整体，数字小键盘 0 切换相机。选中场景相机后可用 Ctrl 和数字小键盘 0 改看该机位。

| 想检查的内容 | 入口 |
|---|---|
| 整体片区 | [全景](预览/精修/N01_松园湖至滨江接续.png) · [道路地图](预览/道路与滨江分层总图.png) |
| 校内与滨江东路 | [白模与材质同机位](预览/道路白模与PBR同机位.jpg) · [机动车与慢行纵断](预览/滨江东路与慢行下穿纵断.png) |
| 北湖、学校北门与临江 | [植被和近景](预览/北门滨江与植被近景.jpg) |
| 室内、地表与验收 | [中文技术交接](R15技术与交接.md) · [保存件复验](复核/精修保存件验收.json) |

场景自定义属性保留草坪颜色、干枯比例、明度和距离分级。照明时段可切换白天、傍晚与夜景。场景中的市政道路和建筑基底是项目显示工程数据，现场尺寸和交通规则参见技术交接。
"""
    (ROOT/"先读我.md").write_text(guide,encoding="utf-8")


if __name__=="__main__":
    main()
