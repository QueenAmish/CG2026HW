from detail22 import *
def prepare():
 original=ROOT/'道路/运动场地'
 a=read(NOTES/'围网分段.json')
 d=read(NOTES/'接触带.json')
 f=read(NOTES/'生命科学楼北侧.json')
 refs=[dict(url='https://zwc.sysu.edu.cn/article/476',date='2022-05-23',type='documented',visible='南校园广寒宫、三号和园东区球场维修范围含场地、照明与排水。没有提供围网高度、门数或门位。'),
 dict(url='https://tiyu.sysu.edu.cn/about/history',type='documented',visible='南校园英东体育中心的场馆类别，用于区分广州南校园和广州东校园。'),
 dict(id='user_observation',type='documented',visible='用户指出园东湖对岸篮球场及部分球场有围栏。所附图为模型回读，未当作现场照片。'),
 dict(id='prior_court_evidence',type='documented',path='M3-R17全校白模区环境提升/道路/运动场地/资料与建模依据.md',sha256=digest(original/'资料与建模依据.md'),visible='沿用同址底图、英东区域航片判读和已登记的球场设施。开口位置与构造另列为推定。'),
 dict(id='registered_fixtures',type='inferred',sha256=digest(original/'工作/运动场地拟合数据.json'),visible='已有篮架、球网和标线是模型内避让依据，未进行实地测量。')]
 write(NOTES/'evidence.json',dict(references=refs,display='EPSG:32649 V01, EGM2008 project display only, metres',boundaries='unchanged',scene_source=digest(SCENE),model_readback=f,physical_sources='复核/近景/土层补图.json + 复核/扫描清单R181.json + 复核/绿地/evidence.json',inferred=['各围网板高、门位、立柱间距、网孔及颜色','场界收边宽度、通行铺板、南区排水箅和缝宽','树根具体轮廓、林下叶序、枯枝、湿度及饰面修缮程度'],held=a['held']))
 write(NOTES/'分段量化.json',dict(sides=len(a['courts'])*4,perimeter_m=sum(q[2]for q in d['courts']),columns=sum(len(c['uprights'])for c in a['courts']),rails=sum(len(c['spans'])*2 for c in a['courts']),entries=sum(len(c['gates'])for c in a['courts']),wires=sum(c['wires']for c in a['courts']),approach_area_m2=d['hard_m2'],connected=len(d['approaches'])))
if __name__=='__main__':prepare()
