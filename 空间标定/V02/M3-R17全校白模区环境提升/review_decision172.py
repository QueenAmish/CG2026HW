"""Freeze the review record for a named, inspected model only.
Acceptance is a modelling-stage decision. Neither a registration nor a height is approved."""
from phase171 import *
import sys
sys.dont_write_bytecode=True;sys.path.insert(0,str(HIGH/'共享'))
import update_review
CHECKED={
 '000046':('338 栋 · 马岗堂','核了东门券口、折返坡阶、南庭三窗及两侧廊、蓝瓦山墙与屋面交谷，室内另查桁架、通行、会议座和讲台。针对退回的话筒核了脚座、连续挠管、拾音头和侧后轮廓。转角扶手、吊灯、投影杆及安装盘也有分件近景。','采用近年办公、会议状态。历史礼拜堂、接待及地下服务范围单列。真实管线、内部分隔、家具与设备使用为推定。庭前坡与麦冬属于总图显示试验，与本白模分开。'),
 '000087':('332 栋 · 惠师礼屋','已对读四向拱窗、转角屏廊、窄侧窗、水平腰线、西侧低附屋、两处屋脊气楼、主门返梯与南向短阶。检查了灯下插座、楼梯回弯、栏杆横杆交会、资料与研讨陈设。','依据历史住宅图像与校方地图表现教学科研用途。摄影方位、实际开放层、半地下使用与修缮后的细部有推定。'),
 '000100':('329 栋 · 威林宾屋','复看砖券、山花木架、两组三段拱窗、单侧露台、屋面突窗与双烟道。斜坡上的门阶、灶管弯接与入墙收边、露台转角及折梯扶手有独立近景。起居、卧室和备餐室与地下层有实际通行记录。','历史住宅展示。主视方向由航拍特征推断，实际房间用途、炉灶与管线路径、遮挡的南面不能当作现场记录。'),
 '000112':('328 栋 · 马岗顶教工住宅','以 1982 年、C4 红线核对两端退进、南北凸段。北口外推阶、门牌、立面压顶与屋面梯亭、转折扶手、焊接处及外机托臂有近景。逐层复看分户、卫生间、厨房与客厅陈设。','四住层，屋面仅列梯亭通达。各户布局、门窗、设备、樘宽和显示层高来自用途与外廓推定。'),
 '000082':('324 栋 · 白德理屋','同栋史照与南、西、屋面和上层剖面对照了双烟道、低翼、百叶、门上承托和退廊。R2.1 的折梯扶手转弯已成连续曲线，另核正反侧栏杆插座、吊灯顶盘、壁灯和龙头，与两级高差联络、卧室客厅及设备接合。','以校方旧 53 号住宅史照为时期依据，现况背面、二层卧室布局、住用陈设、色彩及档案未覆盖的转角细部仍为推定，不当作今日教学科研办公原状。'),
 '000044':('344 栋 · 第五栋原附小','四向核了南廊柱、单坡小雨棚、灰绿色主瓦面、檐下承木和西面挑窗，回读落地台阶、坡脚与室内沙龙座位、档案及访谈房。门扇按真实开启弧检查。','2021 施工图含学报编辑和出版研究标记，保留 2011 沙龙记录。现管理单位、房间配置、讲台与座位为用途推定。CAD 红框与 R001 的尺寸差独立保留，不作为测绘尺寸。'),
 '000039':('340 栋 · 历史人类学研究空间','按同址近景检查底部西阶、南向三拱开廊、白弧带和东侧小窗。门头有独立徽记和砖套，身后讲室实体陈设与接道分开。','单层线、外轮廓用 2021 施工图与楼号实图约束，36 座、设施和地下层细分、入口权限仍为推定。'),
 '000041':('345 栋 · 第六栋旧校舍','核过四面连续砖带、入口弧扇、长短坡的交脊与高侧采光。正面随场地遮去部分底层，斜角与剖面另核低侧窗、出版样书柜和东段楼梯。','以 1930 年旧校舍和出版办公证据约束，地下室当前通行、上口位置、陈列与座席并未经实测。'),
 '000042':('342 栋 · 旧校舍','核过两山墙端面、雨水管弯脚、实坡与勒脚开口、梁托和双向楼梯。第一版投影支座错误及门扇扫掠冲突已改。另核档案柜、会议室和台阶端头。','原校舍位置和历史有资料，室内功能、采光窗、檐高与勒脚分段为推定。'),
 '000053':('331 栋 · 马岗顶','北门楼号从室外正读为 331。首版镜像已改。南面两组阳台、门内双折楼梯、厨卫收口、入户门扇与电器实体均已看过。新图确认桌椅、收边与柜侧板。','屋面航片只约束组团尺度。四个住层加屋面，不将屋面记成第五住层。每层两户的安排、内部家具与楼号位置未取得施工图。'),
 '000054':('327 栋 · 马岗顶','核过北侧两端生活阳台、中间窄窗、厨区外开口、实体门阶、层间折返和两侧退界。雨棚与信箱无目视交叠。','生活阳台深度、室内分户、窗型和四个住层综合邻屋和组团高度推定，屋面另列。'),
 '000055':('330 栋 · 马岗顶','侧向通廊、斜向进户、两端生活阳台、偏西梯间和厨房有独立落位。复看墙脚和隔层关系，屋面分缝须在强光下继续观察。','室外机位置、室内家电和四住层平面有推定。屋顶不计入住层。'),
 '000056':('326 栋 · 马岗顶','两端深廊、北坡较长的台阶与另一侧低脚分开核查。门厅进梯及南侧长窗与相邻户型的间隔已对照不同楼层。','按四住层试显，航片檐口是高度参照。北门的真实踏步及高差仍需测绘。'),
 '000057':('325 栋 · 马岗顶','核过北面双阶、南面中部两户洗晒廊、三层屋顶伸出部位及短梯。最后一个折角与 326 栋共享步行接驳，未铺重复通道。','按三住层和独立屋面处理，内部用途、阳台、遮棚及分户均属推定。'),
 '000058':('323 栋 · 马岗顶','正交图可见坡地遮挡，另用东南斜角与切开剖面对照。高侧进户，低侧通气、外露石勒脚、坡上支点和室内楼板均有实体。','四个住层和随坡高差为模型试显。各点地形来自既有公共场地。东南侧石基、支点和通气口为合理推定。初阶横坡较大，作为复测项，不宣称无障碍通行。'),
 '000050':('336 北侧单层厅 · 旧二教 R2','按 2021 校道施工图撤回了首版北门。现状候选采用东西短阶、南中接廊、北面讲台。剖面与实网检查屋架、实座、投幕、楼间廊柱和原窗间距。原 336 北墙及开窗未改。','CAD 约束单层厅和南接体的平面关系，门扇、楼梯上行方向、教学习惯及 240 席为历史场景推定。最外侧座位仍有斜看。不能据模型认定两处具有内部通道。名称不与现二教 389 或 339 混同。'),
 '000045':('346 栋 · 通讯楼','以 2010 北面实照和 2021 施工底图对照长阶、题字转角、窗洞防护、双层与三层接口和东端低翼。首版压顶缝和遮窗设备已返修。','历史雨篷、旧铭字和现时继续教育办公构成跨期试显，讲堂与 42 席为布局推定。'),
}
def review(batch,sel,notes):
    rows=read(LEDGER)
    active=read(VER/'全图原位重开.json')
    assert active['passed']
    checks=update_review.current_fingerprints(HIGH)
    assert len(checks)>=11
    joined=read(VER/('第'+batch+'批同坐标组合.json'))
    assert joined['passed']
    selected=[]
    for k in sel:
        rec=next(x for x in rows['parts'] if x['part_id'][-6:]==k)
        assert rec['batch']==batch
        name,observations,limits=notes[k]
        directory=HIGH/rec['directory'];scan=read(directory/'主审几何比对.json')
        assert any(x['part_id']==rec['part_id']for x in joined['parts'])
        stamp=next(v for v in active['control']['new_details']if v['code']==k)
        assert stamp['source_sha']==digest(directory/'scene.blend')==scan['in_map_sha']
        assert scan['passed']and scan['required_views_verified']>=8 and scan['vertex_and_face_identity']
        assert scan['maximum_world_roundtrip_m']<=.01 and scan['max_support_difference_m']<=.03
        for f,b in [('model.blend','white_sha'),('model.json','manifest_sha'),('evidence.json','evidence_sha')]:
            assert digest(directory/f)==scan[b]
        assert all(digest(directory/'visual'/j)==sig for j,sig in scan['images'].items())
        body=f"""# {name} · 白模阶段主审

通过保存模型与原位入图的工程复核，登记为 accepted_white_model。适用范围限数字场景，不作竣工图、测高结论或现状用途证明。独立记录中的原始来源、推定与待核项继续保留。

{observations}

{limits}

## 原位与室内

- 以 {rec['part_id']} 和 {rec['geometry_revision']} 匹配。主审从禁脚本环境打开模型、入图库及全图。已对照 {scan['component_ids_matched']} 个实物构件的世界坐标顶点、面索引和稳定身份。仅有单栋复核时的公共地面参照允许退出。
- 读得 {scan['levels']} 个建模层位，{scan['rooms']} 个空间记录，{scan['physical_room_fixtures']} 组关联设施，{scan['path_stations']} 个通行站点，{scan['path_clearance_rays']} 条净空射线。空间记录包括过厅、楼梯或屋面时不重复计作功能房。
- 模型 {scan['control_point_count']} 个控制点最大偏差 {scan['maximum_world_roundtrip_m']*1000:.4f} 毫米。接合抽核 {scan['site_contact_checks']} 点，最大偏差 {scan['max_support_difference_m']*1000:.3f} 毫米。整图入库同组控制点最大偏差 {stamp['control_max_m']*1000:.4f} 毫米。
- 已同坐标追加复验，{len(checks)} 个冻结文件哈希一致，未启用正式显示基底。材料、老化和视效另列为场景审查项。

## 版本

白模 SHA256 `{scan['white_sha']}`

入图库 SHA256 `{scan['in_map_sha']}`

主审时总图 SHA256 `{active['scene']}`

实证与推定说明见同目录 资料与建模依据.md、evidence.json、主审回读.json。
"""
        selected.append((rec,directory,body))
    for rec,directory,body in selected:
        out=directory/'主审结论.md'
        if rec['state']=='accepted_white_model':
            assert out.is_file()
            continue
        out.write_text(body,'utf8')
        update_review.update(rec['part_id'],'accepted_white_model',out)
        print('accepted',rec['part_id'],flush=True)
if __name__=='__main__':review(sys.argv[1],[v.zfill(6)for v in sys.argv[2:]],CHECKED)
