from context196 import *
from urllib.parse import unquote
import json,shutil
def notes():
 refs=readback('方位与原照')
 doc="""# 影像出处及使用范围

本页记录 R19.6 的比对资料。保留作者署名、来源页面与许可链接。项目内「实景」目录为原样的开放许可文件或维基共享资源提供的预览版本。模型取景由本次工程输出，照片只作参照，未投影到立面。并排比较图的照片列与对应来源保持同一许可。

## 随附开放影像

"""
 for k,r in refs.items():
    if r.get('private'):continue
    label=r['name']
    doc+=f"- [{label}]({r['source']})，{r['author']}，{r['date']}。[许可 {r['license']}]({r['rights']})。本地索引 [{k}]({r['file']})。\n"
 doc+="""
## 仅限本机核查的资料

[海珠区第一批传统风貌建筑保护利用图则，HZ_01_0069，PDF 第 71 页](https://www.haizhu.gov.cn/gzhzgh/attachment/7/7431/7431216/9000395.pdf#page=71) 收录中山大学医院旧址四向、外墙构件及保护范围。合并场景的本机对读页引用项目私有取证目录。轻量影像包保留指向图则的链接，不携带该页图片。

[文献与文化遗产管理部图文](https://wgb.sysu.edu.cn/article/222) 用于辨认希伦高屋与黑石屋、陈寅恪故居的位置关系及南侧券廊。[黑石屋与荣光堂](https://wgb.sysu.edu.cn/article/201) 用于核对黑石屋西门与入口构件。[广州市规划和自然资源局护养院资料](https://ghzyj.gz.gov.cn/gkmlpt/content/10/10678/post_10678213.html) 用于核对护养院主楼的地下层历史信息，不提供地下各房间的测绘尺寸。

[原始记录及文件指纹](核验/方位与原照.json) 保存拍摄资料。编号按工程部件与本次视角区分。没有有效定位的图像不显示器材位置。校图和道路来自本工程冻结数据，其中包含 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。
"""
 (root196/'图源与许可.md').write_text(doc,'utf8')
 a=readback('总图独立回读');cams=readback('最终相机核验');old=readback('原版相机核验');test=readback('室内漫游核验')
 report0=readback('窗洞内外及接校道复测')
 assert cams['sha']==a['sha']==test['sha']==report0['sha']==sha(target196)
 assert not any(t['fail']for t in test['trips'])
 assert cams['unique']==len(cams['catalog'])==96 and not cams['old_labels'] and not old['old_labels']
 assert old['unique']==75 and old['collections']=={'核对 · 14区 75机位':75}
 assert all(r['bad']==0 for r in readback('坡道实面抽查'))
 assert all(not v['high']for v in report0['windows'])
 counts={k:sum(q[k]for q in a['bodies'].values())for k in ['layers','rooms','controls','paths','samples','clearance_rays','footprint_samples','indoor_ground_high','fixtures']}
 for k in ['unpacked','missing','no_nodes','library','retained_old','tree_routes','crossings','legacy_footprints_in_access']:assert not a[k],k
 for row in a['bodies'].values():
    assert not any(row[k]for k in ['missing_fixtures','blockers','missing_paths','terrain_through_walk','absent_feet','indoor_ground_high'])
    if 'basement'in row:assert row['basement'][1]==0
    assert row['error_m']<.01
 assert all(v['miss']==0 for v in a['apron'])and all(v[2]==0 for v in a['walk'])
 # Each reported underlying substrate point coincides with a deliberately open 3 mm paver joint.
 def on_joint(x):
    return any(min(abs(x-(low+(high-low)*i/n-.0015))for i in range(1,n))<.00165 for low,high,n in [(-10.997,-4.682,20),(-4.687,-.121,14)])
 soil=[p for s in report0['west']for p in s['soil']]
 assert all(on_joint(p[0])for p in soil)
 journal('交付统计',dict(scene=target196.name,hash=a['sha'],base=parentSig,checks=counts,bodies=list(a['bodies']),studioCameras=cams['total']-cams['unique'],stations=cams['unique'],changed=21,walk_inputs=20,walk_test_rays=sum(r['rays']for r in test['trips']),walk_samples=test['camera_samples'],west_strip_samples=sum(r['samples']for r in report0['west']),joints=len(soil)))
 p=f"""# 康乐园中轴片区 · R19.6

## 先看变化

[实景与模型并排页](多向实景对照.html) 有 21 个新角度。在上方切换区域，或在地图点数字。按左右方向键移动。「实景对读」显示照片和修订模型，「前后并排」和「滑动对比」使用 R19.5 与 R19.6 同一组相机。查看树下暗部可开启「林下提亮」。提亮来自同一次线性渲染的额外输出，不会改变前后滑杆的曝光。

建议先看 **50a、30b、30a、35a、27f、79c**。这几处分别可判断社会学楼北门、旧居朝向、门额、百叶与檐口、医院菱花孔和下沉窗前通道。不同年代的照片会有树冠和设施变化。

## 机位与方向

在原 R19.5 中重开清点，原集合是「核对 · 14区 75机位」。本轮保留原编号，另设 21 个新角度。新文件的集合是 **核对 · 14区 96机位**。96 个巡检机位加上 {cams['total']-cams['unique']} 台既有辅助相机，共 {cams['total']} 台相机对象。面板只列出有巡检编号的 96 台。集合和机位未检出旧的 44 标签。[原版清单](核验/原版相机核验.json)　[现版清单](核验/最终相机核验.json)

[方位机位表](方位机位.csv) 记录模型位置、焦距、朝向、有定位来源的大致平面间距和角差。把公开照片 EXIF 坐标转到 EPSG:32649 后再减去 V01 原点，使用 100 米短线换算正北与网格北。照片坐标可能受树冠、市区卫星定位和拍摄姿态影响，不能等同于实测定位。模型位置有意调整以检查门窗及遮挡。保护图则的角度只按地物判读，未作精确摄影测量。21 个模型机位都保留同机位前后图。

## 本次改动

| 楼号 | 工作 | 仍待复核 |
|---|---|---|
| 501 | 一层拱形铁花窗、两层连续高窗和窗下小窗、左右砖墩、入口铁门、系牌、管线和山花 | 端部山花、其余三向部分开间，北侧补树的位置与冠幅 |
| 304 | 取消旧西门，在北侧开门，更新前庭、砖阶、透花墙、门额、蓝釉花格、转角木扇和外机；原室内动线改接北门 | 入口后侧分隔、院墙长度和东南立面 |
| 305 | 北侧入口间和双柱、二层阳台、百叶、组合屋面及棕榈 | 门廊进深、屋脊标高和侧翼高差 |
| 277 | 西北墙、窗列、外机、雨水管、东西阳台与南端门、两枚一组的镂空花砖 | 南端浅色门保持关闭，门后高差和东翼花栏范围为推定 |
| 279 | 西面拱心和双窗、采光窄窗、半地下层、折返坡面与接校道小径 | 室内储藏和设备间、折返位置及末端接法，均非实测 |
| 306 与逸仙路 | 保留已校正的楼位和室内，补色玻璃、弧石边及南侧院灯，按路侧镜头补横枝 | 历史与当前树形不同，树龄及精确位置未测 |

## 保存版与入楼

六栋合计 {counts['layers']} 个层位、{counts['rooms']} 个登记空间，包含交通空间。五栋本轮独立修订，306 号沿用原单体。原第 31 批、R19.5、冻结地面及登记编号都保留。新片区使用第 32 批显示方案。坐标沿用 V01 米制原点、东 X 北 Y 和 EGM2008 项目显示标高。

[总图核查](核验/总图独立回读.json) 覆盖 {counts['controls']} 个控制点、{counts['paths']} 条建筑路线及 {counts['samples']} 个脚面站。三处地下室在地形挖切区共抽检 {sum(q['basement'][0]for q in a['bodies'].values()if 'basement'in q):,} 点。另验 9 条校道的中心和两侧。检查只覆盖登记路线和采样范围。

- [入楼联测](核验/室内漫游核验.json) 覆盖 20 条入楼路线。304 号从西侧校道转向北门，305 号按凸出门廊重走。新增 279 地下层路线。以 1.63 m 眼高检查 {test['camera_samples']:,} 个相机位置。路线有重复段，未作任意漫游碰撞保证。
- [窗洞及校道衔接](核验/窗洞内外及接校道复测.json) 沿两扇窄窗从墙外到框内检查 1,802 点。修正了地形在墙厚内部回升的问题。西径三线共 1,443 个点，{len(soil)} 个落入设计的 3 mm 板缝，均与分缝位置吻合，接路处未见断路。
- [坡道实面](核验/坡道实面抽查.json) 复验两段中心和两侧合计 1,506 个位置，未再检测到原地形露出板面。坡道参数为画面假设，不用于无障碍设计或施工。
- 本次只对实景可确认的部分进行方向校准。楼内家具、功能分区与灯光沿用上版及本次局部推定。门扇按通行需要展示开启状态。切片边界外仍缺完整背景。

## 本机使用

直接打开同目录「{target196.name}」查看工程，Blender 5.2.3 LTS 验证。Windows 运行「去中轴漫游.cmd」会加载两个外部脚本，在三维视图按 N 打开「校园」面板。手动打开工程时，执行同目录「校园与入楼巡览.py」和「全区取景.py」即可使用新版面板。启动脚本提供 29 条路线。场景内早期内嵌的旧路线脚本未作替换，直接用旧脚本不会得到更新的入楼路线。

轻量影像包只包含照片、索引和核验记录。未获许可再分发的图则裁图留在本机，移动影像包中相应位置可经资料链接打开原始 PDF。详见 [图源与许可](图源与许可.md)。
"""
 (root196/'核验与说明.md').write_text(p.replace('；','，'),'utf8')
if __name__=='__main__':notes()
