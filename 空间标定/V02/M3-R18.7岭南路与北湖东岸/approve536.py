from sector27 import *
import subprocess
p=H['000005']
check=read(REPORT/'000005独立白模.json');pair=read(REPORT/'同坐标联查.json')
h=digest(p/'model.blend');job=read(p/'保存版构件接合.json')
assert h==job['white_sha256']==read(p/'细杆接头实测.json')['model_sha256']
assert h=='19de397cd622a15a61fd6cb16ed5ef3ff7cb7fe80b30409cddea4d3420997686'
assert not (job['unconnected_to_structure']or job['boundary_edge_alerts']or job['inverted_volume_alerts'])
assert check['passed'] and pair['passed']and check['required_views_verified']==13
check['sha']=h;check['scene_hash']=digest(p/'scene.blend')
assert check['scene_hash']=='d7d9cbdcc9e5bec69689104aa2db3709318184b3374765458b970b99238193f2'
regional=[]
for i in range(9):
 t=read(REPORT/('集成回读%d.json'%i));r=t['buildings'][0]
 assert t['ok'] and r['part']=='000005'and r['contact_delta']<.03 and r['basement_max']<.01 and r['control_max']<.01
 assert r['routes']['path_clearance_rays']==2106
 regional.append(r)
check['regional']=regional
write(p/'主审指纹.json',{x:check.pop(x)for x in ('sha','scene_hash','regional') if x in check})
write(p/'主审回读.json',check);write(p/'主审联查.json',pair)
s=p/'主审结论.md'
s.write_text("""# 536 史达理堂白模独立复核

本次按南校园西北区 536 号改作物理教学实验楼后的可编辑白模验收。楼号、照片、2021 施工图、功能时期和定位见本栋资料与建模依据，保留同址推定的开间、隐蔽空间、室内器材布置及标高口径。

审阅了南北面窗列、南侧阁楼窗、两端门阶、四坡瓦面、烟囱、西北和东南檐口砖座、墙脚、主入口、南梯剖面和平台转折。十友堂同坐标追加通过。保存模型的 1,219 个构件、160 个控制点、5 层位、56 个空间与 387 件陈设均经独立程序回读。对照装配原件，构件接合记录无开边、反向体积和游离对象警告。制作方另核对 461 个细杆构件的 922 个端面，连接细节见细杆接头实测和对应近景。

R18.7 总图和八个分区分别回读此楼 1,710 个地下层地表样点、27 处场地接合，最大接地差 8.61 毫米以内。通行线共 409 站，净空检查 2,106 射线。三个方向入楼由总图顺接。原始日志见 M3-R18.7岭南路与北湖东岸/复核 下的集成回读和 000005 独立白模。三处台阶、侧墙与檐口重看后，本期准入白模，外部独立附房不在本部件范围。后续若新增图纸，仍按同址证据修订。
""",'utf8')
subprocess.run([sys.executable,'-B',str(SCHOOLS/'共享/update_review.py'),'--verify-frozen','--part-id',check['part_id'],'--state','accepted_white_model','--report',str(s)],check=True)
print('accepted',check['part_id'])
