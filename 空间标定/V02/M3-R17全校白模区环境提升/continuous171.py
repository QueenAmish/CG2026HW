"""Compose the two-campus-lake interventions and checkpoint the before-/after-geometry signature."""
from pathlib import Path
import sys,bpy,math,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
import world171,micro171,shore171,reed_edge171,ramp161_171,west_bridge171,sward171
from metrics17 import mem
sys.path.insert(0,str(ROOT/'道路/康乐园餐厅湖脚'))
import dining_shore171 as lake
from ground17 import pull
from north_io17 import get_xyz
BASE=TEMP/'两湖与校道.blend'
TAKE=VER/'两湖与校道重开记录.json'
EXTRA=micro171.EXTRA+[('园东湖草砾',reed_edge171.review),('161坡道',ramp161_171.assay),('康乐园柱脚',lake.review),('园西湖石桥',west_bridge171.inspect)]
def compose():
    source=read(VER/'草土层合并复验.json')
    assert source['passed'] and source['sha256']==digest(micro171.OUT)
    info=read(ROOT/'道路/康乐园餐厅湖脚/609湖脚保存重开复核.json')
    assert info['low']['passed'] and info['local']['passed']
    bpy.ops.wm.open_mainfile(filepath=str(micro171.OUT),load_ui=False,use_scripts=False)
    s=bpy.context.scene;world171.work(s)
    store={'scene_source':source['sha256'],'legacy_lake_option':info['local']['sha256'],'low_lake_option':info['low']['sha256']}
    for title,act in [('园东湖湿岸',reed_edge171.apply),('东区161坡道',ramp161_171.apply),('小西湖岸',lambda sc:lake.apply(sc,mode='low')),('园西湖石桥',west_bridge171.apply)]:
        world171.apply_and_record(s,title,act,store)
    s.name='R17.1 · 校道与两湖 · 整合'
    s['西湖 · 方案']='low · 周边退土、整湖与桥足联合显示推定。没有实测水位。原水位试显仍可复建。'
    s['西湖 · 试显水位m']=11.78
    s['是否实测西湖水位']=False
    bpy.context.preferences.filepaths.save_version=0
    write(TAKE,store)
    bpy.ops.wm.save_as_mainfile(filepath=str(BASE),compress=True)
def validate():
    state=world171.reopen(BASE,'两湖与校道',EXTRA)
    assert state['passed']and state['route_amenities']['passed'],state['failed']
    assert state['assessments']['康乐园柱脚']['mode']=='low'
if __name__=='__main__':
    if 'verify'not in sys.argv:compose()
    validate()
