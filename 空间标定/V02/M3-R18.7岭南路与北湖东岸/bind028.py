from sites28 import *
import subprocess
q=read(RELEASE/'复核/重开/0.json')
assert q['passed'] and q['components286']==1210 and q['B28']==2
notes={
 '000014':"""# 537 栋十友堂 · 复核结论

本期准入单栋白模。按 1929 年原农学院建筑、后续教学使用和现有工程图定位，保留北门、东阶和地下一层至阁楼的连续通路。正式低层外轮廓按同栋图纸与首层尺度登记。建筑绝对标高和无图区域属于工程推定。

审阅北门扇窗、砖柱、端阶和屋顶老虎窗、正背立面、东西端墙、两个转角、墙脚、下层外阶、楼梯平台、会议室和阶梯教室。制作方细杆复验含 2302 个闭合扫掠件，门窗洞口抽查记录为空墙击中 0 项。独立重开白模 1574 个构件和 19 个控制点，58 个空间及 426 项设施与 549 个站点的检查通过。与史达理堂的同坐标追加通过。独栋局部场地由进入校园后的公共地表接管，总图分区另验。""",
 '000286':"""# 北湖东岸 392 与 394 · 复核结论

本期按一个冻结部件登记两个相邻建筑的保真白模。依据同址 2021 年施工图分开处理 392 转折主翼、两处高出部分和 394 的三层轮廓。对照了四面、屋顶、院侧窗墙、北立面退入、入口平台、讲学空间与独立楼层图。施工图配准、非可见室内分隔、楼号在同翼内的边界及陈设均保留来源记录。

单栋几何实测读回 1210 个构件，105 个空间登记，477 件与房间匹配的家具或设备。48 处接地、76 个控制点、775 个通行站位和 3900 条净空射线通过，共有十处室外连接。独立保存版复建后对比控制、网格计数、陈设和实走，并与试验水池楼在校园坐标下追加复验。R18.8 曾逐入口回读外阶 92 个扶手接点，R18.9 保留这些公共面与院落网格。批准白模仅指本次工程建模验收。室内与屋面设备推定未转为现场事实。"""}
for k,content in notes.items():
 p=H[k]if k in H else B29
 d=read(p/'主审回读.json');r=read(p/'主审指纹.json')
 assert read(p/'主审联查.json')['passed']and d['passed']and d['required_views_verified']>=13
 assert digest(p/'model.blend')==r['sha'] and digest(p/'scene.blend')==r['scene_hash']
 assert d['maximum_world_roundtrip_m']<=.01 and d['max_support_difference_m']<=.03
 f=p/'主审结论.md';f.write_text(content+'\n','utf8')
 subprocess.run([sys.executable,'-B','-X','utf8',str(SCHOOLS/'共享/update_review.py'),'--verify-frozen','--part-id',d['part_id'],'--state','accepted_white_model','--report',str(f)],check=True)
 print('passed',k)
