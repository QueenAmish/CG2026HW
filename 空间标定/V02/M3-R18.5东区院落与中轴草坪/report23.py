from base23 import *
import collections
from gallery23 import nf,geo,ref2016,ground
def docs():
    plan=read(QA/'广场与短路方案.json');p=plan['plaza'];note=read(QA/'现场取证.json')
    routes=read(QA/'实铺断面.json')
    canopy=read(QA/'树位与影像.json');stats=canopy['overview'];g=read(QA/'地被复验.json')
    sectors=read(QA/'场地分类.json');b=read(QA/'分段看台重建.json');mask=read(QA/'看台避让.json')
    plants=np.load(WORK/'finalplants.npz')['spawn'];iswood=plants[:,3]>=20
    orig=read(QA/'original-看台读数.json');final=read(QA/'final-看台读数.json')
    top=read(QA/'花格正投射线.json');grey=read(QA/'截图反查.json')
    csv=['场地,受检部位,行走方向,检查点数,没有承托,中段露地,最大相邻高差毫米']
    for row in routes:csv.append(','.join(map(str,['怀士堂'if row['line']in ['apron','steps']else'东区',row['line'],row['offset'],row['count'],row['none'],row['uncovered'],round(row['max_delta']*1000,2)])))
    (QA/'通路复验.csv').write_text('\n'.join(csv)+'\n','utf-8-sig')
    photoRows='\n'.join(f"|{q['label']}|{q['observations']}|[{q['credit']}]({q['link']})|"for q in note['photos'])
    regionRows='\n'.join("|%s|%s|%.1f|"%(r['key'],', '.join(str(x) for x in r['key'].split('/')[2:4]),r['area'])for r in sectors)
    perzone=[]
    for q in range(3):
        part=plants[:,7]==q
        perzone.append('|%s|%d|%d|'%(['东区','怀士堂','中轴周边'][q],sum(part&iswood),sum(part&~iswood)))
    written=read(QA/'492北立面.json')
    text=f"""# 南校园 R18.5 · 看台、前场与树位

本轮保留 R18.4 原件。修改以 V01 局部坐标、米制比例和 EGM2008 显示标高为准。冻结基准、楼号与白模验收状态未改。以下数值来自模型复验，不能充当现场测量。

## 1　从地面照片判断树与场地的位置

|视角|采用的可见关系|出处|
|---|---|---|
{photoRows}

怀士堂照片中的校庆展陈有特定时间背景，本轮没有将陈设固定在草坪。场地赛事照片用于比较座排与树干的前后关系。人物、临时棚和运动会布景不进入模型。补充资料包括[英东运动场更新视频](https://www.bilibili.com/video/BV1UEdVYYExc/)及[总务部关于 161、162 栋东侧绿化的公告]({ground})。公告的范围没有外推为所有宿舍的逐株记录。

## 2　怀士堂 492 栋与北广场

北面外壳取回原 000129 构件的坐标，保留已有墙洞、室内、侧后体量和三座通风亭。双塔前原绿色通花条的外沿在 45 毫米处，实心砖墩到 73 毫米，导致正面被遮。按本栋照片重做分段陶格、深色背衬、券眉与石饰、门廊通花栏板、柱头、木窗分格、门牌及灯具。保留原瓦面节奏，将两侧山顶半宽由 {written['old_half_width']:.2f} 米调至 {written['new_half_width']:.3f} 米，补出挑檐托与连续转弯的落水管。徽记为简化浮雕，色彩、局部纹样和构件尺寸属照片估计。

外壳正投抽查 {len(top)} 个花格高度截面，共 {13*len(top)} 条射线，其中 {sum(x[2] for x in top)} 条先命中新塔面构件。另存正北、正南、正东、正西、屋顶、后斜、檐托和柱头的中性读形图。读形图隐藏了其他楼和植被。

旧入口铺面投影约 {p['registered']:.1f} 平方米，外侧另有旧场地的浅色底面。按原台阶、原标高和两侧校道重做横向前场，调整后约 {p['finished']:.1f} 平方米。用 7 个可见弧边点检查轮廓，照片有透视和配准误差。弧线正中距北立面模型坐标约 12 米。撤回两个缺乏照片支持的旧树位，补回约 {plan['filled_notch_m2']:.1f} 平方米的旧让树凹口。弧前开敞，树群留在楼两肩。新增株位和精确外缘均为推定。

## 3　英东田径场

原始网格检查检出 {len(orig['crossings'])} 处树干或枝条与座席相交。旧生成器还有 {b['prior']} 个按推测树位略过的采样站，致使 {sum(q['sections_old']>1 for q in b['segments'])} 段座排断开。按原有分段、台阶、颜色和测高基面重新放样。12 段各自连续，段间保留通道和 11 处楼梯。

本轮对运动面、看台和间隙共停用 {len(mask['affected_tree_positions'])} 个存量乔木位置与 {mask['low_points']} 个低植被控制点，源坐标仍在。复验包含 12 段弧形看台及 2 座主看台。对范围内 {final['instances']} 个实际展开的木质实例做三角面相交和落点检查，记录 {len(final['crossings'])} 处相交、{len(final['controls'])} 个仍在座席投影内的活动控制点。检查范围不等同于对每片树叶或全校所有树逐一测绘。看台后保留原有棕榈和绿带。

## 4　东区步道、树带与中轴场地

|原路编号|模型补接长度|宽度|最近原树中心至路边|
|---|---:|---:|---:|
"""+'\n'.join('|%s|%.2f m|%.2f m|%.2f m|'%(q['id'],q['length'],q['width'],q['trunk_gap'])for q in plan['links'])+f"""

三段接至园东路的走向是模型推定，保留原端头及路宽。弯段先绕开树干，再沿原三角面分块铺筑。一处切线交接发现约 5 厘米宽的小楔口，已补齐。三条步道加广场横向及台阶方向共 {len(routes)} 条检查线、{sum(r['count']for r in routes):,} 个采样点，间距 17 至 22 毫米。无承托 {sum(t['none']for t in routes)} 点，中段露地 {sum(t['uncovered']for t in routes)} 点，最大相邻高差 {1000*max(t['max_delta']for t in routes):.1f} 毫米，含板缝和压边。

原截图中的灰色混合了真实铺装、入口台地与通用场地底面。图书馆旁两处对应 335 · Grade，激光光学大楼旁有 558 / site，爪哇堂和马丁堂旁也有通用槽。槽名只能证明模型来源。原入口、明确铺装、通行带与缺少证据的部分区域继续保留。本轮分离的是相关地块中经筛选的部分，未把全部灰带一律改绿。

|地形对象|地块 XY|划入种植面的投影面积 m²|
|---|---|---:|
"""+regionRows+f"""

合计约 {sum(q['area']for q in sectors):,.1f} 平方米，包含广场周围与各楼侧的软地候选面，后续硬地遮罩还会退让。属于模型内分类的三角面面积，不是现场新增绿化面积。拆分继承原三角面高度，切线附近仅调整分面及材质分配。楼侧的实际材料、庭院内部通行权限和部分维修边界仍需实地核实。

|范围|新增乔木位置|低灌及地被位置|
|---|---:|---:|
"""+'\n'.join(perzone)+f"""

使用工作站已有图像和 [Esri World Imagery](https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer) 的同址补充图像限定树带和开敞缺口。正射影像的实际拍摄时间待核。比对校内照片、树冠连续性、色彩和局部纹理，{stats['moved_to_crown_band']} 个新增候选点在原位置附近移向更有冠层依据的区段，另有 {stats['keep_open']} 个撤回。地面照片优先修正遮挡与树池的位置，所有新株仍标为推定。

对保存的公共地表复测 {g['candidates']:,} 个新增位置，{g['over3mm']} 个超过 3 毫米，最大高程偏差 {g['peak']*1000:.3f} 毫米。这是程序生成和装配精度，不能由此推断现实树种、树龄、精确坐标或整株净空。

## 5　复验与交付

总图和八个分区均按 129 个相对链接库、115 个饰面登记部件以及原有分区室内清单检查。保留旧版复核资料以便追溯。新增记录在 复核/东区与怀士堂，逐入口的结果在 复核/重开。按同一位置记录的近景以 Cycles 出图，远处裁景只在内存生效。正交鸟瞰用视口材质代表色。旧版页面保留原版本标识。

在交付目录内，可用 Blender 5.2 执行 `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P 独立复核.py -- 0`，数字 1 到 8 分别核对分区。另可用 Python 3.11 以上版本运行 `归档核验.py`。工作站生成脚本依赖 V02 原工程、历史批次、参考影像和工作缓存，普通浏览和独立核验不依赖这些文件。
"""
    for p in [HOME,DELIVERY]:(p/'技术报告.md').write_text(text,'utf8')
    (DELIVERY/'打开说明.md').write_text(f"""# 南校园 R18.5

先打开 [现场对照](现场对照.html)。拖动白线查看场地前后变化，点原图可放大。地面照片的来源链接放在每组模型下方。现场原图不随发布包分发。

完整解压至短路径，保留同级的装配、公共设施和连片分区。用 Blender 5.2 打开 [{MAIN.name}]({MAIN.name})。本版支持禁用自动脚本打开。

在大纲视图中搜索「场地复核 · 怀士堂广场」「场地复核 · 英东看台」或「场地复核 · 东区步道」。选中相机，Ctrl + 小键盘 0 设为活动相机，切到渲染视图看材质。细草密度随活动相机切换。自由移动视口时可手动运行随包的林下视点工具刷新。

[技术记录](技术报告.md) · [校园导览](校园导览.html) · [现场依据](复核/东区与怀士堂/现场取证.json)
""",'utf8')
if __name__=='__main__':docs()
