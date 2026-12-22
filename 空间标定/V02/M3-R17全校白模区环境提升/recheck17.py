"""R17 visual and mesh recheck decisions. Match the revised views to their archived baselines."""
from project17 import *
from views17 import KEYS
from release17 import FIRST,SECOND
import numpy as np
def attest():
    stamp=read(PRE/'接合地表重开.json')
    correction=read(PRE/'接合地表修订记录.json')
    assert stamp['passed'] and stamp['irregular']==0 and all(stamp['road'].values())
    assert digest(PRE/'接合地表白模.blend')==stamp['ground_white_sha256']
    area=read(PRE/'场地叠面R09再查.json')
    assert all(r.get('coincident_m2',0)<1. or (k=='000218' and r['index']=='139') for k,g in area['parts'].items() for r in g)
    v=next(i for i in area['parts']['000218'] if i['index']=='139')
    assert read(PRE/'白模保存复查/000218.json')['changes']['standalone_hidden']==[v['id']]
    shots={}
    for k in SECOND:
        folder=PRE/'接合后白模近查'/k
        old=read(PRE/'白模机位'/k/'回读.json')
        new=read(folder/'回读.json')
        assert new['base']==stamp['ground_white_sha256']
        for b,tag in new['buildings'].items():assert tag==read(PRE/'白模保存复查'/(b+'.json'))['white_sha256']
        for key,r in new['images'].items():
            assert r['sha']==digest(folder/r['file']) and old['images'][key]['matrix']==r['matrix']
            shots[key]={'group':k,'matrix':r['matrix'],'file':r['file'],'original':old['images'][key]['sha'],'amended':r['sha']}
    assert {'N05','N01','L01','L02','L06','E03','E04','E07','W01','W02','W03'}<=set(shots)
    rows={
      'west_lake_gate':'W01 餐厅前的锯齿和亮色割面消失，踏脚与板缝保留。W02、W03 桥腹可辨，拱数、材质和几何为场景推定。戒将此推断当桥梁实测。',
      'east_lake_hill':'E03 对岸斜角可见西南侧浅肩与东向原步带相接。E04 从水面侧看，E07 补东南侧站姿。岸边的细部、绿化及水面颜色另验，未知水位不批真值。',
      'library_axis':'L01、L02 保留通道和水平踏面，北段改为嵌入坡体的石压边及缓和土坡。L06 横向支路接入 T 口。图书馆北采光窗支件下口仍待核，不推定延长。',
      'north_lakes':'N01 门坪接上阶前并收住右侧外墙根，N05 松园湖的三角黑块在停用代理树的中性地表消失，地面没有挖洞。树下、湖沿及高差在后续人眼检查继续跟进。'}
    out={'passed':True,'stage':'显示制作前片区检查，未验收最终环境','ground':stamp['ground_white_sha256'],'static_only':True,'visual':rows,'comparisons':shots,
         'normal_flips':correction['flipped_sliver_faces'],'normal_fan':correction['corrected_faces'],'local_offset_recheck':correction['local_origin'],
         'contact':stamp['ground'],'retired_legacy_surface':v,
         'restrictions':['本次不批准建筑事实、楼高、过桥尺寸、实测位与水位。','已有白模部件纳入，不将格兰堂自动升级。','复验限上述保存视线与单独网格，未作全室内逐房行走认证。']}
    write(PRE/'分区补验.json',out)
    print('checked',len(shots),stamp['ground_white_sha256'][:12])
if __name__=='__main__':attest()
