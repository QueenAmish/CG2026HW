from sites28 import *
import subprocess
review=read(RELEASE/'复核/重开/0.json')
assert review['sha256']==digest(MASTER) and review['passed'] and review['libraries']==136
opinions={
 '000133':"""# 351 栋 R03 白模复核

东北区 351 栋的位置以校图和同址航片为准，商服用途对照总务部门的招租记录。按南窄翼入口、宿舍入口和西侧低处快递口分别检查。2019 年羊城通图、运营方旧照与同址夜间走拍用于识别门头、两开间退入、沿街楼梯与营业口相对高差。现行门头字样与租户划分仍待核。没有把旧运营方标识写进默认展示。

检查过四面、屋顶双天井、外墙转角、三处门口、楼梯斜杆、分室和设备。原北翼错位以及快递口多余下沉踏步已经改正。第二次总图巡检查到宽 130 毫米的旧土带穿过快递门。R03 已裁除 1.391 平方米，门框和勒脚在开口处收止。六处外门 1092 条净空探针无阻断。最终总图再验 966 个门前与门内地表点，站坪没有旧地表压入。总图锚点和 3148 组地面接边通过，最大相邻差 9.25 毫米以内。四辆单车以两轮及脚撑实测。总图沿真实门槛重读步行线 2588 点和 15186 条净空射线。

批准本版白模及其接合。总图对公共边缘、陈设灯和铺装有单独修订，见复核日志。室内 485 项是空间登记数，含交通与服务空间，房间布置和外门精确朝向含推定。""",
 '000275':"""# 园东路沿街商铺白模复核

按 P000275 现场位置和用途验收。保留印证的窄长轮廓，根据 2023 年对街走拍采用沿街店面和二层外廊，撤下三层示意体量。可辨晨光文具、楼梯口、粉棕栏板、浅色短条与退廊。校方记录中的园东区 142 号仍属候选身份。楼号、楼梯以南的精确店名与铺序、二层细部分界、遮挡段和逐房陈设继续保留推定。

检查过正反立面及两端、屋面、扶手转角与落座、店前坡脚、两层剖面和营业设施。后墙空调托架已避窗。单栋及同坐标复验通过 427 件、20 个空间、56 组陈设和六处控制点。18 间功能房的门洞与室内用途另见制作验收。总图 11 段交接线覆盖 10 个首层沿街开间及楼梯口。63 条横向实测和 868 个纵向支承点均可通过，台阶和树穴不列作平坡。商户之间十处旧透绿短缝已由总图对接件沿两侧实高补齐。按本期可编辑白模准入，不作现状商户名录使用。"""}
for k,body in opinions.items():
 p=next((SCHOOLS/'批次30').glob(k+'*'));test=read(p/'主审回读.json')|read(p/'主审指纹.json')
 assert test['passed']and test['required_views_verified']>=10 and read(p/'主审联查.json')['passed']
 assert test['sha']==digest(p/'model.blend') and test['scene_hash']==digest(p/'scene.blend')
 assert test['maximum_world_roundtrip_m']<.01 and review['trade_routes'][k]['max_support_difference_m']<.03
 record=p/'主审结论.md'
 record.write_text(body+'\n\n白模及入图库的保存指纹见主审指纹文件。版本复核限于本校园模型，未改变冻结登记。\n','utf8')
 env=dict(os.environ,PYTHONIOENCODING='UTF-8')
 subprocess.run([sys.executable,'-B','-X','utf8',str(SCHOOLS/'共享/update_review.py'),'--verify-frozen','--part-id',test['part_id'],'--state','accepted_white_model','--report',str(record)],env=env,check=True)
 print('registered',k)
