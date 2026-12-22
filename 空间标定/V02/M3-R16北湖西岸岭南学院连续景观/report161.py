"""Generate the review receipt from the accepted on-disk results."""
from project_r16 import *
from walk161 import D,OUT,SOURCE,VIS
import numpy as np

def run():
    q=read(OUT/"整区成品重开.json")
    b=read(OUT/"白模接地重开.json")
    reg=read(BUILD/"完模输入验签.json")
    assert b["passed"] and q["passed"]
    mods=q["buildings"];report=mods["integrated"]["buildings"]
    geo=read(SOURCE/"控制断面与裁边.json")
    t=q["actual_stems"];heights=[r["branch_level_m"] for r in t]
    root=q["canopy16"]["trees"]
    s=q["pairs"]["pairs"]
    x=q['edge_projection']
    cost=[geo["cost"][v] for v in ("a10","a12")]
    extra=sum(r["count"] for r in q["extra"].values())
    n_apron=int(sum(k.get("moved_triangles",0) for k in geo["cost"].values()))
    notes=f"""# R16.1　丰盛堂与伍沾德堂之间的西廊

**本轮只调整已有岭南学院片区。** 原截图机位 B12 在丰盛堂东庭，面向北偏东约 12°。起点 X 50.80、Y 418.22、Z 12.32 m，焦距 33 mm。先看 [拖动对照](../西廊审图.html)，再看 [外梯与铺装](预览/02_台阶及广场.jpg) 和 [地面断面](预览/西廊与外梯地面断面.png)。

## 取证与判读范围

- [丰盛堂活动资料](https://ce.sysu.edu.cn/zh-hans/article/4041) 的本机存档可见广阶、两侧绿化、球灯和邻楼。两张实拍分别从广阶向外看和从东南侧看入口。与 B12 有角度及年代差异。先以同楼台阶、曲线檐口、伍沾德堂砖墙和步道定位。
- [历史航片](https://livingatlas.arcgis.com/wayback/) 在 2012、2017、2019、2022、2025 五个取像期中能辨认西纵廊与北端林带。影像只用于确定冠群、开口和道路关系。保留 2021 年校务底图与照片配准结果。[来源、版本及原图摘要](../园林/补查/补查证据.json)
- [中大校报的逸仙路资料](https://xiaobao.sysu.edu.cn/phone/content.aspx?id=4774) 及 [校友关于校园树种的记录](https://lingnan.sysu.edu.cn/alumni/article/137) 用于借鉴南校园古木的侧枝、根系和树下尺度。西廊每株树的树种、年龄、根形、枝序和株高没有实测，本轮按影像和通行条件推定。
- 树皮采用 Poly Haven 的 [Bark Brown 02](https://polyhaven.com/a/bark_brown_02) 与 [Bark Willow 02](https://polyhaven.com/a/bark_willow_02) 两套 CC0 扫描。各含颜色、法线、粗糙度与位移通道。[8 张纹理和指纹](../材质/树皮纹理与许可.json)　[授权](https://polyhaven.com/license)。扫描的名称不作为校园树种证据。
- 可供现场定位的资料先决定道路、开间、入口和空地。细节缺图处以优美、生机勃勃、雅致自然为目标，给人行空间留出视线和树下净空，避免用平均树高、固定分杈和等距排布填满空地。未另行建造校界外的街区。

## 原图问题和处理

| 位置 | 发现 | 更新与回读 |
|---|---|---|
| 左侧圆厅 | C 座外梯底面水平，旧地表局部在其下十余厘米。能看见一道悬空间隙。 | 保留原踏步，按底面实形补内收石脚。{q["toe"]["grid"]} 个底面采样全部有承托。四条原来指向黑缝的射线都击中新基座。 |
| 入口广场 | 同一块铺地横向出现先平、突然折下再转平的形状。 | 以广阶前沿、林径纵断面和圆厅平台为控制，调整 {n_apron:,} 个铺装三角片的上表面和底面。坡度在两端渐变，保留板厚。 |
| 右侧草坡 | 不同长度的网格边在 XY 接触，沿边高度存在毫米至厘米级落差。截图亮线附近有约 12 mm 的短错台。 | 检查两边均有支承的位置，补 {x["vertical_quads"]:,} 段竖向接面，水平覆盖面积为零。局部 {x["rays"]:,} 条斜视射线中，{x['on_return']} 条直接击中侧面，近景未命中 {x["missing_near"]} 条。 |
| 近处树木 | 主干过直，侧枝在接近的高度开始，根颈和周围土面有圆形截边。 | 在原根位上重做 {len(t)} 株阔叶树。分干起点按树分别设计，记录范围约 {min(heights):.1f}–{max(heights):.1f} m。根侧收束到坡面，增加枝腋蕨叶、蜿蜒伏根、叶丛和枯落物。树皮跟随枝干弧长展开。 |
| 路尽头 | 从原图白带处反投的视线穿过了原校园裁切线。 | 保留原路网末点，校界内依航片补混合林缘。没有把校界外空白地带申报为校园地形。植被孔隙、高机位和背向场景仍可能看见界外背景。 |

本轮工作面估算填高 {sum(k["fill"] for k in cost):.2f} m³、削低 {sum(k["cut"] for k in cost):.2f} m³。这是相对上一版显示面的调整量。基座和接边构造为推定，不能用于工程放样、真实场地土方或实际基础结构判断。

## 模型复查

- 树木总数按本片新增登记为 {len(root)} 株，含 6 株保留的南庭棕榈。29 株原有接界树单独复核。{len(t)} 株重做阔叶树的根位相对上版最大变化 {max(a['station_delta_m'] for a in t):.5f} m，合计 {sum(a["solid_woody_faces"] for a in t):,} 个树干与枝根面。检查闭合边、冠体、低位木质部分的通道避让与根脚支承。[逐株数据](复核/105株乔木保存版数据.csv)
- 追加 {extra:,} 个低植、收边灌丛与枯落物布点。原有短草簇和林下点层分别回读。新布点落在所查实体道路的中心数和无地面承托数合计 {sum(a["failure"] for a in q["extra"].values())}。此项检查针对根点，枝叶可以合理伸出边界。
- 四栋原有建筑保留签版身份和房间布置，共 {sum(a['rooms'] for a in report.values())} 间登记空间、{sum(a['route_count'] for a in report.values())} 条路线。现场通行权限及房间推定未更新。重开检查楼板、入口、室内外连接、家具引用、灯组和相机。
- 四栋地块外缘与两处过渡共 {sum(a["count"] for a in s.values()):,} 对测点，最大高差 {1000*max(a["now_max_m"] for a in s.values()):.1f} mm。29 段道路累计 {sum(a["length_m"] for a in q["surfaces"]["routes"]):.1f} m，交叉口有重复路段。{sum(len(a["outside_crop"]) for a in q["surfaces"]["routes"])} 个采样位于片区裁边外。新增实体铺装上表面 {q["paving_samples"]:,} 个三角片重心复验，超限 {q["paving_outliers"]} 片。
- 末端边界仍按已有工程数据裁切。竖向收口保留相邻面的原高程差。内部接面采样最大局部落差约 24 厘米，含台基和地面间的侧面，不能按全图平顺路面理解。四栋外缘的 3 厘米验收口径只适用于相应接边对测点。
- 近看仍有可改进处。C03 的深色窄线是基座内收面，C05 斜视草坡可辨少量斑块边缘。部分次枝交接和远端树冠的疏密还可以结合更多实拍细化。本轮未做逐树测绘、真实夜灯时刻确认、无障碍认证或浏览器实时性能测试。

[白模复核](复核/白模接地重开.json)　[整区保存版复核](复核/整区成品重开.json)　[路面逐片记录](复核/铺装顶面逐三角复查.json)　[缝隙与侧面](复核/内接边细缝.json)

## 打开与重放

使用 Blender 5.2。直接打开上一级的 **北湖西侧岭南学院_西廊近景R16.1.blend**。B12 为默认相机，C01、C02、C03、C05、C07 依次检查树杈、板根、外梯、广场和北端。B14 为鸟瞰。采用实体视口打开较省内存。完成后的模型与白模都不依赖外部库。照明分区与喷柱演示沿用场景控制，默认为日间、静水。

出图可在 PowerShell 7 运行上一级的分机位脚本。该脚本只在当前渲染进程中释放远处室内细部和视锥外部分对象，保留周围投影缓冲。内存受限时，远处的反射与全量渲染可能略有差异。主体和树木在交付场景中完整保留。

脚本重建依赖原工程内相同目录的冻结输入、R09、R12、R14 与 R15.2。基线为 R16 阶段签版。保留上一轮来源文件，先用 inspect_view161.py 核查原图视线，运行 walk161.py、edges161.py、base161.py 和 base161.py --read。通过后运行 habitat161.py、grow161.py，再以 grow161.py --trees 加载分枝与林下，最后执行 verify161.py 和 render_r16.py --stage scene161。Python 3.13 负责数值规划，Blender 5.2 后台执行所有含 bpy 的脚本。独立场景和离线对照无需重跑管线。

- 近景 SHA-256 为 `{q["master_sha256"]}`。
- 复核白模 SHA-256 为 `{q["white_sha256"]}`。
- 上版 R16 SHA-256 为 `{q["retained_r16_sha256"]}`。
"""
    (D/"返修说明.md").write_text(notes,encoding="utf-8")
    ref={"revision":"R16.1","source_stage":q["retained_r16_sha256"],"final":q["master_sha256"],"white":q["white_sha256"],
         "site":"B12","source_records":[{"file":str(p.relative_to(ROOT)).replace(chr(92),"/"),"sha256":digest(p)} for p in
          (ROOT/"园林/工作/FS-2016-a.jpg",ROOT/"园林/工作/AXIS-2022-01.jpg",ROOT/"园林/补查/补查证据.json",
            ROOT/"园林/证据补充.json",ROOT/"材质/树皮纹理与许可.json",BUILD/"完模输入验签.json") if p.exists()],
         "assumptions":["individual tree morphology","root flares","ground grading","terminal planting","stair plinth"],
         "ground_truth_mutated":False}
    write(D/"evidence.json",ref)
    print("report",len(notes))
if __name__=="__main__":run()
