from sector27 import *
import subprocess
folder=next((SCHOOLS/'批次29').glob('000103*'))
main=read(folder/'主审回读.json')|read(folder/'主审指纹.json')
assert main['passed'] and main['required_views_verified']>=9 and main['sha']==digest(folder/'model.blend')and main['scene_hash']==digest(folder/'scene.blend')
assert read(folder/'主审联查.json')['passed']
a=read(TRACE/'试验厅场地0.json')
assert a['intrusion']==0 and max(x['peak'] for x in a['contact'])<.03
p=folder/'主审结论.md'
p.write_text("""# 219 栋拖曳水池 · 项目白模复核

按 R18.9 保存总图、原始单栋与地形交接记录，准入本期白模范围。验收针对几何及本期校园显示用途，不作为现场测量或竣工档案。

2021 年施工图 56421 的 219 栋力学系试验水池、校方报道及 2024 年飞翔 xmfly 航拍约 2 分 53 秒相符。长墙以低檐、矩形高窗与砖柱为主。核对了独栋南北墙窗格、东西门洞、低附屋、转角、坡屋面、落水管和护栏连接，深浅水池剖面、轨道及拖车详见制作回读。东端卷门位置、西侧附屋和深水段方向为推定。内部净空、灯具位置及器材属同物结构近似。

用正式保存版重新运行共享检查，87 个网格、4 个空间、27 项设施、19 处接点、239 个导览点及 1,410 条净空测试通过。与 000286 在同坐标载入后控制点最大差小于 0.1 毫米。整合版单独裁掉单栋场地与校园硬铺的重复部分，接校内原草土材质。池内 4,452 个地表侵入样点为零，外缘四侧成对测高最大差 7.5 毫米以内。东门到实验台路径在校内场景重验通过。室内工作照度需另行校核。独立记录见主审回读.json、主审联查.json，区域记录另存于 M3-R18.7岭南路与北湖东岸/复核/沿街。

审批不改变冻结几何或公开授权。工作站取证仅作本地审查。
""",'utf8')
subprocess.run([sys.executable,'-B',str(SCHOOLS/'共享/update_review.py'),'--verify-frozen','--part-id',main['part_id'],'--state','accepted_white_model','--report',str(p)],check=True)
print('registry accepted',main['part_id'])
