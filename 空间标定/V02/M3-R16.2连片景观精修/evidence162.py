from project162 import *
from datetime import datetime,timezone
import os,csv,re
def run():
    a=read(ROOT/'建筑年代/影像判读.json')
    b=read(ROOT/'建筑年代/年代和维护分项.json')
    history=b if isinstance(b,list) else next(v for v in b.values() if isinstance(v,list))
    mat=read(CHECK/'主审回读.json')['architecture']['buildings']
    ledger=read(V02/"全校高精度白模/全校建筑推进台账.json")
    cur=read(CHECK/"冻结输入当前指纹.json")
    frozen=ledger['frozen_inputs_sha256']
    assert all(cur.get(k)==v for k,v in frozen.items())
    items=ledger['parts'];items=list(items.values()) if isinstance(items,dict)else items
    inventory=[]
    for code,r in mat.items():
        entry=dict(code=code,number=r['number'],title=r['name'],references=a[code]['references'],mesh_objects=r['objects'],
                   aging=[x for x in history if x.get('part_id')==code])
        if code!='GATE':
            candidate=next((v for v in items if str(v.get("part_id")).endswith(code)),None)
            if candidate:entry['sources']={k:candidate.get(k) for k in ('part_id','entity_id','geometry_revision','status','state') if k in candidate}
        inventory.append(entry)
    links=[
     ("SUTRO", "https://x.com/sharifshameem/status/2131470229683548483","画面与镜头研究，未再分发原片"),
     ("CAPTURE","https://x.com/sharifshameem/status/2131472455046930477","作者技术补充"),
     ("HISTORIC","https://www.nps.gov/goga/learn/historyculture/sutro-baths.htm","空间尺度与历史语境"),
     ("ELECTRIC","https://www.unrealengine.com/electric-dreams-environment?lang=en-US","程序化景观组织和远近层次"),
     ("SUN","https://gml.noaa.gov/grad/solcalc/solareqns.PDF","分数年、时差、太阳高度与方位近似"),
     ("H371-ACT","https://math.sysu.edu.cn/article/3566","树下草面、零星裸土、栽植状态"),
     ("S-CAMPUS","https://news.southcn.com/node_54a44f01a2/82bfeca167.shtml","南校园树形与逸仙路树冠，校内类型参照"),
     ("AXIS-2022","https://xiaobao.sysu.edu.cn/phone/content.aspx?id=4774","道路沿革与步道乔木"),
     ("AXIS21","https://zwc.sysu.edu.cn/article/377","施工范围和时期"),
     ("NORTH-PEARL","https://www.sysu.edu.cn/news/info/2171/568161.htm","北门车行与地上集散分层"),
     ("NORTH-BANK","https://bus.sysu.edu.cn/sites/default/files/2020-09/North%20Gate.jpg","北湖棕榈与校门视轴"),
     ("SONG-FRONT","https://bus.sysu.edu.cn/sites/default/files/2020-09/SYSBS%281%29.jpg","善思堂与松园湖正面"),
     ("CHAO","https://lingnan.sysu.edu.cn/node/3224","超泉、学院东面、树下入口"),
     ("GARDEN","https://zwc.sysu.edu.cn/article/687","园林大类与工程时段"),
     ("LAKES","https://zwc.sysu.edu.cn/node/686","人工湖治理范围，未作水深依据"),
     ("TERRA","https://polyhaven.com/license","CC0 扫描表面与光环境"),
     ("RIVER","https://www.openstreetmap.org/copyright","© OpenStreetMap contributors，ODbL 1.0")]
    data=dict(revision="SYSU-SC-ENV-R162",root_scene=OUT.name,sha256=digest(OUT),base=BASE.name,base_sha256=digest(BASE),
      frozen_matches={k:cur[k] for k in frozen},additional_fingerprints={k:v for k,v in cur.items() if k not in frozen},
      horizontal="EPSG:32649 / 734809.838419 E, 2556389.194633 N / X east Y north",vertical="EGM2008 display, H0=0m, 1 Blender unit per metre",
      scope=inventory,legend={"documented":"原文件、同址图片所示","photo_estimated":"按形态或比例估计，非现场量测","inferred":"按功能、环境与画面推定"},
      field_sources=[dict(id=k,url=link,use=note) for k,link,note in links],more=["路面水景/evidence.json","生活细节/evidence.json","建筑年代/evidence.json"],
      ground_scans=read(DATA/'地表扫描来源.json'),sky=read(DATA/'天光来源.json'),
      nonmatching=["单树冠形、年龄与叶面状况","个别活动空间布置和盆栽","天气、时段、灯位和强度","材料老化幅度","部分岸口细节和对岸高度"])
    write(ROOT/'evidence.json',data)
    print(len(inventory),len(history),len(data['frozen_matches']),[v.get("sources",{}).get("part_id","")for v in inventory][:2])
if __name__=='__main__':run()
