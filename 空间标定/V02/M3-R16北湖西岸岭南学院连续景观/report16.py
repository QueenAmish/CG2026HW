"""Rebuild the technical notes from the independent re-open records."""
from project_r16 import *
import numpy as np

def make():
    r=read(REVIEW/"成品综合验收.json")
    a=read(REVIEW/"精修场景装配.json")
    u=read(REVIEW/"接缝复查白模预审.json")
    info=read(BUILD/"完模输入验签.json")
    p=read(REVIEW/"铺装顶面逐三角复查.json")
    assert r["passed"] and r["finish"]["passed"] and p["sha256"]==r["scene_sha256"]==a["sha256"]
    assert u["passed"] and u["scene_sha256"]==a["white_sha256"]
    assert digest(BASE)==BASE_SHA
    for x in info.values():
        for k in ("model","manifest"):assert digest(V02/x[k+"_path"])==x[k+"_sha256"]
    rooms=r["structures"]["integrated"]["buildings"]
    out=r["perimeter"]["pairs"]
    plants=r["finish"]["canopy16"]
    turf=r["finish"]["low_garden16"]
    fixture=r["structures"]["independent_modules"]
    records=r["road"]["routes"]
    context=read(REVIEW/"四栋外缘调坡计划.json")
    old=read(REVIEW/"整坡前验收.json")
    m=r["finish"]["building_pbr16"]
    nplates=sum(e["panels"] for e in r["road"]["new_stone"].values())
    def pct(name,source):
        return next(i for i in source["road"]["routes"] if i["name"]==name)["max_center_grade_percent"]
    register="\n".join(f'| {k} | {info[k]["name"]} | {x["count"]} | {x["rooms"]} | {x["fixtures"]} | {x["route_count"]} |' for k,x in rooms.items())
    pairs="\n".join(f'| {name} | {out[k]["count"]} | {out[k]["prior_max_m"]:.3f} | {out[k]["now_max_m"]:.3f} | {out[k]["now_p95_m"]:.3f} |' for k,name in
          [("a08","伍舜德图书馆"),("a09","伍沾德堂"),("a10","丰盛堂"),("a11","岭南堂"),("a13","伍沾德堂东门过渡"),("a14","伍沾德堂西门过渡")])
    notes="、".join(v["name"]+" %.1f%%"%v["max_center_grade_percent"] for v in sorted(records,key=lambda t:-t["max_center_grade_percent"])[:4])
    record=read(ROOT/"园林/乔木根位与冠幅R16.json")
    q=[t["height_m"] for t in record["trees"]]
    seam=r["seam_round2"]
    nf=len(fixture["fountain"]["nozzle_and_plinth_support"])
    receipt={"review_scope":"SYSU-SC-R16","white":u["scene_sha256"],"primary":a["sha256"],"earlier_R15_2":BASE_SHA,
        "parts":{k:{s:v[s] for s in ("name","entity_id","part_id","geometry_revision","model_sha256","manifest_sha256")} for k,v in info.items()},
        "evidence":["材质/evidence.json","园林/evidence.json","园林/补查/补查证据.json","道路/evidence.json","建筑/超泉/evidence.json","建筑/岭南堂入口/evidence.json"],
        "controls":["复核/接续/冻结数据指纹.json","复核/接续/接缝复查白模预审.json","复核/接续/成品综合验收.json","复核/接续/铺装顶面逐三角复查.json"],
        "status":"local display study, human review pending","field_measurement_approvals":0}
    write(ROOT/"evidence.json",receipt)
    report=f"""# R16　北湖西岸至岭南学院

**本轮把四栋既有高精度白模和北湖西岸接成同一份场景。** 首选 [离线导览](打开导览.html) 比较前后。同一机位的白模、材质、光照和整坡前后图均来自保存后的 Blender 文件。独立白模和精修版均保留四栋内部空间，旧区保持原有显示状态。

## 打开与定位

- [完整场景](北湖西侧岭南学院_环境精修R16.blend) 用 Blender 5.2 打开，默认日间。静水启用，喷柱关闭。B14 为片区斜视。B03 查看伍沾德堂东门，B04 查看岭南堂北庭，B05 从超泉看向岭南堂，B12 查看西侧林路。H10、H11、H37、H38 为门厅或中庭，I10、I11、I37、I38 为房间。
- [接地复核白模](北湖西侧岭南学院_接缝复查白模R16.blend) 可独立打开。原有邻区的历史材质继续保留。中性白模预览在出图时使用统一工作室光照和灰阶。
- [导览地图](预览/导览/四栋与北湖接续图.png)　[三处墙边剖面](预览/导览/三处外墙接地剖面.png)　[五条道路纵剖](预览/导览/五条步行纵剖.png)　[29 段检查表](预览/导览/29段路面检查.csv)
- [实景与取证范围](资料与建模依据.md)　[装配与复查入口](重放说明.md)　[图像和资料索引](evidence.json)

## 白模与各层通行

| 登记部件 | 楼名 | 片区构件 | 房间 | 陈设与设备登记 | 路线 |
|---|---|---:|---:|---:|---:|
{register}

四栋原签件共 2,678 个构件。伍沾德堂两侧另设入口承托。房间数按原单栋登记汇总，房间推定与实景有资料的部分保持区分。累计 {sum(t["route_count"] for t in rooms.values())} 条路线、{sum(t["clearance_ray_count"] for t in rooms.values()):,} 条通行净空射线、{sum(t["floor_probe_count"] for t in rooms.values()):,} 个室内地表探针。有效路线未解支承、通行净空命中、地表高出楼板 3 厘米以上及陈设引用缺失均为 0。岭南堂北庭原有三处室外控制点随弧阶版本更替，改用三线共 399 个站点复查。旧控制点异常原样留在 [原始回读](复核/接续/成品综合验收.json) 的路线明细中。

- **伍舜德图书馆**　修采光顶两侧和脊部的玻璃接头，{len(fixture['roof_576']['closure_rays'])} 条封合检查射线中有 {fixture['roof_576']['closure_ray_misses']} 条漏失。核对东门、五道高窗、入馆阶脚和原地下层。
- **伍沾德堂**　退下横穿北湖来路的旧裁边。东雨篷 {fixture["rain_cover_586"]["passed_recesses"]} 个嵌灯位逐项检查，复核门廊、柱脚、入口平台和室内铜像厅。东墙外露的旧地表窄带在材质试片中显得突出，后续执行了全周调坡。
- **丰盛堂**　复查入口弧廊、广阶全宽、圆厅首级与两翼路口，保留原楼内各分区和设备。
- **岭南堂与超泉**　结合北庭近照补下部四道弧阶和双狮承托。南侧短径对接八边形池岸，保留池壁、分段压顶、内衬和喷头。喷头支承检查 {nf} 处。13.83352 m 是静水显示高程，实际水位、喷头数量和运行时段未获实测。喷柱为几何演示，未模拟完整管网水力。

## 墙边地形与道路

| 边界 | 成对测点 | 初版最大差 m | 修后最大差 m | 修后 P95 m |
|---|---:|---:|---:|---:|
{pairs}

沿场地边界在两侧各偏移 16 mm 实射，汇总 {sum(a['count'] for a in out.values()):,} 对。排除墙内回边和有意设置的踏步，踏步另验。第一次只查入口中心和片区交界，遗漏了伍沾德堂悬出的狭带。追加外缘复查后按邻接面和入口控制高度放坡。板下原面按面索引单独保留，防止同位置的室内三角随外地面上抬。石板用原三角面插算四角。 [边界明细](复核/接续/外缘重开复验.json)　[调坡网格统计](复核/接续/四栋外缘调坡计划.json)

本次外缘过渡相对初装的显示网格，按三角面平均高差估计抬高体积约 {sum(t['fill_m3'] for t in context['quantity'].values()):,.1f} m³，压低约 {sum(t['cut_m3'] for t in context['quantity'].values()):.1f} m³。主要改动是恢复旧场地深槽与外墙脚之间的接合，不能用作现场土方估算。北湖交接的 {r['site']['count']} 对原测点均有承托，最大高差 {r['site']['max_height_delta_m']*1000:.1f} mm。东侧两版地表间单独补接约 191.3 m²，沿逸仙路和支路的 432 个点由 147 个失托降为 0。侧边 {seam['side_pairs']} 对最大差 {seam['side_max_dz_m']*1000:.1f} mm。

保留 {sum(t["units"] for t in r["road"]["retained_original_units"]):,} 件原有闭合石板和齐平边，另制 {nplates:,} 件分块铺装及东侧接头。道路包含石面、砖面、花岗岩、服务路和实体护边。板件按承托面分片，纹理和法线按米制坐标映射。对新增道路 {p['centroids']:,} 片顶面三角重心另做全量支承核对，触发复查 {p['exceptions']} 片，投影面积合计 {p['exception_m2']:.6f} m²。[逐三角检查](复核/接续/铺装顶面逐三角复查.json)

29 段主线和支路的累计检查长度为 {sum(t['length_m'] for t in records):.1f} m，含交叉口重复路段。中心和两侧共 {3*sum(t['stations'] for t in records):,} 个测点，{sum(t['in_scope_and_backed'] for t in records):,} 个有地表支承，另 {sum(len(t['outside_crop']) for t in records)} 个落在场景裁边外。西纵廊最大局部坡度由 {pct('YARD-W-SPINE',old):.1f}% 降为 {pct('YARD-W-SPINE',r):.1f}%。仍需实地核对的短距离陡段包括 {notes}。取样包含接头和阶前短段，不能由此判定无障碍等级或实际开放范围。

### 丰盛堂广阶北端的补查

第一轮全部板片复查找到 21 个切分残片，合计投影面积 0.0000464 m²。另有约 24 m² 石铺局部坡度超过 60%，主要集中在丰盛堂广阶侧面到北圆厅的过渡处。终版清退这些残片，保留原铺装块编号，单独调整侧坡及其上板件。此次局部显示网格另计抬高约 163.2 m³、压低约 12.6 m³。[初查残片及坡度](复核/接续/初查铺装顶面.json)　[二次过渡](复核/接续/丰盛堂台阶北侧与圆厅过渡.json)

## 树群、草皮和灯光

[树冠高度与偏移](预览/导览/树冠高度与偏移.png)　[105 株单独回读](预览/导览/105株乔木与偏冠回读.csv)　[调坡后重新落位](复核/接续/乔木重落与保留.json)

西纵廊人眼高度的首轮图出现校界外的背景留白。回读冻结校园裁切线，沿丰盛堂北端、两楼间西纵廊和岭南堂北庭进行第二次选位。对照同址航片与现有路廊，22 个补植候选中 20 个在边界内有净空和承托。余下两个保留未放置状态。西纵廊北端仍止于冻结道路末点，不向界外延伸。[对照与补植清单](复核/接续/西廊补植清单.json)　[同向试片与交付版](预览/审看/06_林缘与广场补查.jpg)

- 新增 {plants['tree_count']} 株乔木，复核 {len(plants['legacy_support']['rows'])} 株接界既有树。模型参考高度 {min(q):.2f} 至 {max(q):.2f} m。六株榕式主景体现粗干、分杈和板根，南庭两列共六株棕榈。依照林缘与空地调整枝下高与偏冠，{sum(bool(t.get('crown_response')) for t in plants['trees'])} 株阔叶树采用相邻树冠影响，受限位置保留既有形态。调坡后 7 株重新落地，平面树位不变。树种、胸径、树高和树龄特征按画面推定。
- {turf["counts"]["garden_layer"]:,} 个林下、低篱、花簇及枯落物布点。短草有 {turf["counts"]["folded_blade_centres"]:,} 个草簇中心，按坡面法线和边距分别落位。草叶和草底共用阴湿分区与斑驳色场。新草簇和下木布点没有压在所检查的实体铺装上。 [实际根脚、冠幅、灯组和材质槽](复核/接续/成品材质光照与园林.json)
- {len(m["materials"])} 种建筑材质，复验 {len(m["packed_cc0_maps"])} 张嵌入的建筑 CC0 通道图。地面另用颜色、粗糙度和 OpenGL 法线贴图。室内灯面和四栋分区绑定，白天、傍晚及夜间的活动室内光源分别为 172、172、64，其中包括天窗补光。新增两座五球庭灯日间关闭。室内总强度和房间分区可单独调节，运行策略为展示用推定。
- 超泉向南能看到裁切边。照片对照使用近似同向视角，树冠背面、历史改造及遮挡处仍有不确定性。长草和灌木不能替代应有的开阔草坪。后续适合逐株核对重点树，继续核实院间横坡、路口和西纵廊北端。

## 逐图复看时的保留意见

1. 伍沾德堂东门试片看清了入口、标字、柱脚和花池。实景斜照的窗玻璃更绿，当前相机较近，未收进顶层拱券。照片与场景没有采用同一光照标定。伍舜德馆前窗的透射和门前高差也需结合其他天气继续核对。
2. 岭南堂北门 2024 年实景两侧树冠更密，台阶两旁的绿篱更饱满。当前版本保留航片能指认的冠群和北草坪开口，局部枝下遮挡尚有差异。应依近照补冠形、分枝、沿阶矮篱，保留步道净宽。
3. 本次使用五期航片和已有树冠高度资料限定树群。个体生长方向来自邻冠关系，不能理解为现场每棵树的实测。丰盛堂草缘的疏密斑块及远端层级切换仍需在运动视角下观察。

## 复验范围

所有技术检查均面向本次 Blender 保存网格。取证及核验不构成现场测量、施工依据、最终审美批准或浏览器实时性能验收。冻结输入 {len(read(REVIEW/"冻结数据指纹.json"))} 份与基线一致。原有建筑库和 R15.2 场景保持不变。

- 精修文件 SHA-256 为 `{a["sha256"]}`。
- 白模文件 SHA-256 为 `{a["white_sha256"]}`。
- [场景回读](复核/接续/成品综合验收.json)　[冻结文件指纹](复核/接续/冻结数据指纹.json)　[归档内文件指纹](文件指纹.json)
"""
    (ROOT/"R16技术报告.md").write_text(report,encoding="utf-8")
if __name__=="__main__":make()
