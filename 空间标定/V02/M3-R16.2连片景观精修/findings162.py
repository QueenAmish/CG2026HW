from project162 import *
from datetime import datetime,timezone
J=ROOT/"视觉问题清单.json"
def issues(step,rows):
    z=read(J) if J.exists() else {}
    for k,shot,problem,action,status in rows:
        chain=z.setdefault(k,[])
        chain.append(dict(time=datetime.now(timezone.utc).isoformat(timespec='seconds'),stage=step,view=shot,problem=problem,work=action,verdict=status))
    write(J,z)
    txt=['# R16.2 视觉复查与返工','','判读依据为同一版的实际可见网格与保存相机。专项预检限定在对应工序，未据此宣称通过艺术终审。','','| 组 | 最新复验 | 机位 | 现象 | 处理 | 判定 |','|---|---|---|---|---|---|']
    for k,vv in z.items():
        v=vv[-1];txt.append(' | '.join(['',k,v['stage'],v['view'],v['problem'],v['work'],v['verdict'],'']))
    txt.extend(['','## 返工沿革',''])
    for k,vv in z.items():
        if len(vv)==1:continue
        txt.extend(['### '+k,''])
        for v in vv:txt.append('- '+v['stage']+'　'+v['view']+'　'+v['problem']+'　'+v['work']+'　'+v['verdict'])
        txt.append('')
    (ROOT/'视觉问题清单.md').write_text('\n'.join(txt)+'\n','utf8')
if __name__=='__main__' and not J.exists():
    issues('基线',[
    ('地形01','F05、北湖南岸','西南岸坡与石岸交界有局部错台。','恢复原北湖岸标高约束，校道控制点不动。489 个节点独立调高程，修后最大差 16.51 mm。','白模回读通过'),
    ('设施01','丰盛堂东庭','边缘车位地表过斜，二次试置又压到阶前留空区。','第三次整体迁至 45.0 / 431.3，朝向与前轮槽一起移动。复测 18 组设施，检查支承、活动区与路线。','试装通过'),
    ('影片01','B12','EEVEE 原时段反射漂白，林下过亮。','实网格做间接光与反射测试。','在做')])
    issues('初稿',[
    ('草木01','C02、45','林下叶片仍有硬亮边，近景叶脉不够可辨。','已沿真实叶面分配主脉与叶肉，继续查未覆盖的叶型、上下表面和卷边。','二修'),
    ('草木02','C02、C05、06、90','局部过粗，露土到草面的分层不够细，接缝处有规律条带。','检查草叶朝向、枯尖、土壤颗粒与近地腐叶的衔接。','二修'),
    ('乔木01','45、F04、N04','南北远片的近景树皮偏平，基部干形过直，裸土断面和树根贴合生硬。','按可辨树组保留主干与冠层位置，复核真实径向拓扑。','二修'),
    ('地形02','90','松园湖北岸接入口存在楔形黑缝和过高端面。','从保存网格取四角与下方高程。原台面靠湖端约 0.31 m 高差，需做踏步过渡。','待修'),
    ('远景01','F04、N04、B12','远处树下与江对岸天空贴地，缺少空间纵深。','检查全校体量和地形的保留范围，江对岸独立推定。','待修'),
    ('铺装01','90、N04','滨水侧道几何连续，但长段缺少伸缩缝，入口平台发白。','增加地面受力和使用方向的接缝、分档及边缘。','待修'),
    ('照明01','06、N04、F04','室内门厅比室外亮，树下细节发黑。','重新核对灯控、主光方向和分时天空之间的比例。','待修')])
