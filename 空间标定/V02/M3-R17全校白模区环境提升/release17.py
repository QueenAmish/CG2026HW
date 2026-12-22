"""Release separate display tasks on the strength of as-saved white models. Not factual approval."""
from project17 import *
from views17 import KEYS
from datetime import datetime,timezone
FIRST={'heritage_axis':('H01 H02 H03 H04 H05 H06 H07 H08','怀士堂门托、马丁堂下口补件已保存回读。圆厅、山墙入口、草坪侧界以站立视图及轴向图检查。格兰堂的原登记状态不变。'),
'west_courts':('C01 C02','前庭、侧基与廊口用两向视图核对。直立构件和真正开口保留，树脚另验。'),
'southern_academic':('S01 S02 S03 S04 S05','紫荆园入口凸窗、门前挑檐和铺地，外院廊门、博物馆场地及道路交接，结合旧接缝回读检查。'),
'east_residences':('D02 D04 D05 D06','首次 D01 被前楼挡住，D03 落地之下。以 D05 地面及 D06 门前补验，前后院均查。复用各栋保存库，树池和入口实际高差在地被定位时再验。')}
SECOND={'library_axis':('L01 L02 L03 L04 L05 L06 L07 L08 L09 L10','一教西阶草坡与数学楼前步带，要重看；图书馆北部采光檐斜杆下端遮挡，缺可靠依据，保持待核。'),
'west_lake_gate':('W01 W02 W03 W04','餐厅南庭共面与园西湖桥落点要在更新的网格上复查。'),
'east_lake_hill':('E01 E03 E04 E05 E06 E07','英东场北原眼位低于地面，E06 补；核广寒宫檐，E04 位于水面上方，岸边补 E07。'),
'north_lakes':('N01 N02 N03 N04 N05','伍沾德阶前、墙基及松园湖东岸要逐面检查。')}
def gate(second=False):
    path=PRE/'分区放行.json'
    data=read(path);resources=read(PRE/'场地叠面R09再查.json')
    assert resources['scene']==BASE_SHA and resources['tin']==digest(TIN)
    assert read(ROOT/'道路/R17道路白模保存版回读.json')['passed']
    first=digest(ROOT/'道路/R17道路白模.blend')
    assert not data['garden'] or second
    chosen={}
    if second:
        review=read(PRE/'分区补验.json')
        assert review['passed'] and all(k in review['visual'] for k in SECOND)
    new=[]
    for k,g in data['regions'].items():
        folder=PRE/'白模机位'/k
        vis=read(folder/'回读.json')
        assert vis['base']==first
        views,reason=(FIRST|SECOND)[k]
        for key in views.split()+['TOP_'+k]:
            v=vis['images'][key]
            assert digest(folder/v['file'])==v['sha']
        for b in g['parts']:
            rec=read(PRE/'白模保存复查'/(b+'.json'))
            assert rec['passed'] and rec['new_components_passed'] and rec['max_error']<=.01
            assert rec['white_sha256']==digest(ROOT/'预审白模库'/(b+'.blend'))
            assert b in resources['parts']
        ok=k in FIRST or second
        if ok:new+=g['parts']
        g.update(eligible_parts=g['parts'] if ok else [],roads=second,garden=second,white_stage="checked_for_display" if ok else "geometry_rework",
          views=views.split(),check_notes=reason,paired_recheck='分区补验.json' if k in SECOND and second else None)
    data.update(status="display_work" if second else "phased_white_check",eligible_parts=sorted(new),garden=second,roads=second,
        first_pass_file=digest(PRE/'场地叠面R09再查.json'),solid_angle_checks="8 组俯视及代表性校道、人眼、局部构造和室内诊断。只许可显示工序，仍需全图复验，未认证全部房间和无障碍条件。")
    write(path,data)
    write(PRE/('白模接驳复查后放行.json' if second else '首批片区显示许可.json'),data)
    print('eligible',len(new),data['status'])
if __name__=='__main__':gate('--final' in sys.argv)
