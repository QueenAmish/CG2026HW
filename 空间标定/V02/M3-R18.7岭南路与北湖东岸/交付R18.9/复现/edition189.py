from present28 import *
import hashlib,sys,os,datetime,zipfile
import csv,re
from collections import Counter
from urllib.parse import quote
codes={'000005':'史达理堂','000014':'十友堂','000286':'北湖东岸 392 与 394','000103':'219 拖曳水池','000133':'351 宿舍与商服','000275':'园东路沿街商铺'}
srcs={'000005':'施工图、学院沿革、实景照片','000014':'施工图、校史、实景照片','000103':'校方水池指标、航拍及现址','000133':'校图、招租、同址历史照片','000275':'对街走拍、一层窄铺与二层连廊','000286':'施工图双轮廓和同址航片'}
doc=RELEASE/'复核/版本记录'
def save_csv(dest,rows):
 with dest.open('w',encoding='utf-8-sig',newline='')as out:
    csv.writer(out).writerows(rows)
def library(k):
 if k in codes:return '装配/新增入图库/SCX'+k+'.blend'
 for adr in ('装配/实网格/','装配/新增入图库/'):
    if(RELEASE/(adr+k+'.blend')).exists():return adr+k+'.blend'
 if k in ['000083','000092','000120']:return '装配/英东运动场.blend'
 return '装配/原位体量与屋面.blend'
def stock():
 rows=read(SCHOOLS/'全校建筑推进台账.json')['parts']
 state={r['part_id'][-6:]:r for r in rows};ranged={r['code']:r for r in prior}
 review=[read(RELEASE/f'复核/重开/{i}.json')for i in range(9)]
 new=read(TRACE/'生活区装配.json');supplement={t['code']for t in new}
 register=[['部件号','场景对象','展示方式','主图或分区含室内集合','关联库','单栋台账','来源或待核说明','冻结轮廓中心X','冻结轮廓中心Y']]
 for k,r in sorted(state.items()):
    if k in codes:typ='换入单栋网格';memo=srcs[k]+'。非可见部分含推定'
    elif k not in ranged:typ='原有高模';memo='承接原项目的单栋状态和材料记录'
    elif k in supplement:typ='近街体量细化';memo='保留体量等级，饰面、窗件和屋面细部为推定'
    elif ranged[k]['tier']=='D':typ='运动场合并登记';memo='旧体量关闭，按整体田径场管理'
    else:typ='背景体量';memo='保留原体量和推定外观，未计入独栋'
    rooms=[str(i)if i else '总图' for i,v in enumerate(review)if k in v['interiors']]
    pt=shape(bodies[k]['shape']).centroid
    lib=library(k)
    assert (RELEASE/lib).exists(),lib
    register.append(['P'+k,codes.get(k,r['name']),typ,'、'.join(rooms)or '参见单栋及所属区域',lib,r['state'],memo,round(pt.x,3),round(pt.y,3)])
 assert len(register)==297
 print('register',Counter(x[2]for x in register[1:]),flush=True)
 save_csv(RELEASE/'分区与建筑.csv',register)
 save_csv(RELEASE/'漫游路径.csv',[['线路','显示名','用途','折线长 m','路径位置数','来源部件或道路']]+[[j+1,x['title'],x['type'],round(x['metres'],2),x['points'],x['source']]for j,x in enumerate(read(TALK/'巡览路线.json'))])
 return register[1:]
def description():
 data=stock()
 poses=read(TALK/'实走图册.json');rout=read(TALK/'巡览路线.json')
 cards=Counter(r['zone'] for r in poses)
 totals=read(RELEASE/'复核/重开/0.json')
 wf=read(TRACE/'西片树群.json')
 details=totals['play'];shots=totals['neighborhood']
 facts=[('121','使用独立网格的登记部件','115 个原有部件加 6 个换入部件。一个部件可能含多幢楼。'),('36','可操作的巡览路线','23 条校道和 13 条进楼路线，合计约 7.57 公里，含共用路段。'),('9','保存后重开的入口','1 份总图和 8 份分区，共用 136 个相对路径库。'),(str(len(poses)),'现场检查视角',f'含 {sum(bool(r["before"])for r in poses)} 组前后对照。所有画面均为模型。')]
 parts=[('园东路 · 351 和对街商铺',
 '顺客隆在 351 栋首层。南翼入口、内退灯顶和快递站平进玻璃门，以不同年份的同址影像和营业信息交叉核对。站内保留中性识别牌。对街商铺按两层连廊复原，楼号 142、部分门店和房间配置仍待核。', ['shop','post','stores','school']),
 ('广寒宫网球场与拖曳水池',
 '旧体育标签与同址影像冲突。蓝色外场和四条白色矩形线框并排可见，校工会也有广寒宫网球场的记录。保留原用地边界，改为四片双打场地和三座候选遮阳棚。网高与线宽参照 ITF 规则，灯柱、门位与棚下坐凳为推定。219 长楼依据校方资料复原拖曳水池，深浅段朝向和端部配房为推定。',['tennis','itf','tank']),
 ('春晖园与松涛园',
 '用同一组路面三角面修复松园路旧铺板穿插。春晖园前约 27.6 米抽查段，中心纵坡峰值从 15.7% 降至 10.5%，两侧三米跨度横坡峰值从 21.7% 降至 8.3%。仍有起伏，角度指模型估计。松涛园弧墙与台阶下补实承托，保持原门槛和弧形踏步。',['spring','song']),
 ('北湖与岭南路',
 '北湖东岸按 2021 年工程图分辨 392、394 的轮廓、门口与楼高变化。史达理堂和十友堂接回校园原位，入口作了地下层裁地和坡脚接合。教学房间与不可见屋面的部分构造属于推定。',['lake','hall','hall2']),
 ('蒲园与西片',
 '16 个临街体量沿原有 4,482 处窗位补件。21 处体量的屋顶移除了模型内部切分产生的重复压顶。西片增加 234 株乔木与 11,449 个低层种植点，按支承面、建筑、路缘、冠幅和日照条件落位。树种和个体位置都含推定。',['west'])]
 info=[]
 for j,(title,desc,tags) in enumerate(parts):
    link=''.join(f'<a target="_blank" rel="noopener" href="{html.escape(u)}">{html.escape(t)} ↗</a>'for k in tags for t,u in links[k])
    if j==1:link+=''.join(f'<a target="_blank" href="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/19/227556/{i}">同址图幅 {i} ↗</a>'for i in [427144,427145])
    k=next(i for i,x in enumerate(poses)if x['zone']==j)
    info.append(f'<section><a href="南校园实走.html#{k+1}"><img alt="{title}" src="{poses[k]["img"]}"></a><div><h2>{title}</h2><p>{desc}</p><nav>{link}</nav></div></section>')
 stat=''.join(f'<div><strong>{v}</strong><h3>{n}</h3><p>{d}</p></div>'for v,n,d in facts)
 checks=[
 ('351 外门','6 处 · 1,092 条净空探针','门口穿过旧地表的残带已裁掉。金属门按开启状态检查。'),
 ('351 与校园地表','3,148 对边缘采样','最大相邻差 9.25 毫米以内。另查 6,290 个室内投影点。'),
 ('沿街商铺','11 段店前交接','63 条横向接路和 868 处纵向支承。入口与树穴分开。'),
 ('网球场','117 个支座 · 585 处承托检查','两入口实测路径共 1,092 个样点，最大相邻高差低于 8 毫米。'),
 ('松涛园南弧','545 处接地复查','最低埋入约 0.30 米，楼侧支承伸入原构件至少 19 毫米。'),
 ('219 拖曳水池','4,452 个场地投影点','地表未侵入受检池内区域。校道到池内的 239 处落脚点已验。'),
 ('西片绿化','11,683 个新增种植点','每个位置 9 点取高。乔木主干离建筑至少 3.13 米，离路面边缘至少 1.73 米。')]
 basetable=''.join('<tr>'+''.join('<td>'+s+'</td>'for s in r)+'</tr>'for r in checks)
 records=''.join('<tr><td>'+q[0]+'</td><td>'+html.escape(q[1])+'</td><td>'+q[2]+'</td><td>'+q[3]+'</td></tr>'for q in data)
 layout=(W/'inventory28.html').read_text('utf8').replace('<!--cards-->',stat).replace('<!--chapters-->',''.join(info)).replace('<!--checks-->',basetable).replace('<!--rows-->',records)
 (RELEASE/'范围与资料.html').write_text(layout,'utf8')
def helptext():
 doc.mkdir(parents=True,exist_ok=True)
 descriptions=[f'- [总图]({MASTER.name})']+['- ['+f.stem+'](连片分区/'+f.name+')' for f in NEXT[1:]]
 summary=f"""# 康乐园 · 广州南校园 R18.9

先打开 [南校园实走](南校园实走.html)，切换六个片区，使用左右方向键换景。带“前后”标记的画面可拖动比较。点击定位小图可查看全校分布。[范围与资料](范围与资料.html) 收录实景出处、抽查结果与 296 项建筑索引。图片和地图可离线使用，来源链接需联网。

## 打开工程

1. 如使用压缩包，请完整解压，保留分区、装配和公共设施相对位置。建议使用 Blender 5.2，验收环境是 5.2.3 LTS。Windows 下可运行 [去校园漫游.cmd](去校园漫游.cmd)，也可直接打开 [总图]({MASTER.name})。
2. 进入 3D 视图，按 N 打开“校园”面板。手动打开模型时可先从文本编辑器运行 [校园巡览.py](校园巡览.py)。选路线与步行或低空，点“进入巡览”。拖动进度或使用步进键。进楼路线按保存版折线行走，可短距离前进、转头和调仰角。“退出并还原原相机”保留原场景。
3. 移动时建议先使用实体显示。停下后切换渲染预览查看扫描材质和法线。工作站的检查图为 CPU Cycles 局部取景，按内存裁去远处场景，实际总图保留外部环境。避免同时打开多个总图实例。
4. 需要看其它楼栋的房间时，按 [分区与建筑](分区与建筑.csv) 选择对应分区。主图常驻部分室内，八份分区载入各自周边室内。巡览不是碰撞物理控制器，转头、飞行和穿过关闭门扇均需自行调整。
5. 场景自定义属性“照明 · 00 时段”按 0、1、2 区分白天、傍晚和深夜。219 工作灯、351 商服、网球场和松涛南门另有开关。该控制调整灯组，不保证自动更换太阳方位或完整夜空。

{chr(10).join(descriptions)}

## 工作范围

- 以 R18.6 的存量高模和体量为基础，沿用 V01 原点和 EPSG 32649 东、北、上局部米制坐标。原有 115 个独立网格部件，本轮另有 6 项体量转为独立制作，包含北湖东岸组团、史达理堂、十友堂、219 拖曳水池、351 及园东沿街商铺。显示部件数量与实际楼栋数量含义不同。
- 另有 16 个体量补充了近街构件，156 个保留背景体量，3 项按运动场合并处理。现场未覆盖的内部分房、商户和设施、植物与部分地形按比例推断。建筑台账与展示状态分列。未承诺全校园逐楼高模或照片级等效。
- 使用地图时，较浅的绿灰色轮廓表示背景体量，棕红色标出本轮六项，深绿灰色标出既有高模。总图常驻 27 个室内集合，八个分区各自补充其余室内。新建六项的单栋白模由第 28、29、30 批分别归档，另有独立复核记录。\n- [漫游路径](漫游路径.csv) 记录 36 段原位路线，含共线段。旧道路节点、道路逐线清单和建筑材质清单保留原检查时点，不能代表此版另行核实了所有路端和立面材料。道路标线、绿化与校外环境还存在推定部分。
- 复核数据在 [版本记录](复核/版本记录/核验摘要.json)。[归档核验.py](归档核验.py) 读取 SHA256SUMS.txt。用 Blender 后台运行 [独立复核.py](独立复核.py)，双连字符后输入 0 至 8，分别检查主图和对应分区。超大场景建议串行检查。复现脚本依赖工作站原工程，已保存的场景与离线图册无需执行建模脚本。
- 工作站中有未更动的旧资产通过硬链接复用。编辑旧库请另存副本，或编辑完整解压包。原始照片、生成服务登录信息和临时数据不随包分发。资料仅用于项目核对，未授权转载或对外发布。地图来源包括 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，影像参考 Esri World Imagery。
"""
 (RELEASE/'打开说明.md').write_text(summary,'utf8')
if __name__=='__main__':description();helptext()
