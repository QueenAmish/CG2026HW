from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from finish19 import make
from probe19 import *
def add(s):
 rec=read(TMP/'horizon.json');src=read(TMP/'field.json')
 c=bpy.data.collections.new('巡览借景 · 北侧原位林冠');s.collection.children.link(c)
 c['r19_borrow']=True;c.hide_viewport=True;c.hide_render=True
 c['source']='R18.9 original surface and tree anchors. Background only.'
 for name,tag,kind in rec['ground']:
    old=s.objects[name];a=np.load(TMP/tag)
    m=old.data.materials
    if kind=='soil':mat=next((q for q in m if q and ('土草'in q.name or '地被'in q.name or '草坪'in q.name)),m[0])
    else:mat=bpy.data.materials.get('R186 · path3')or m[0]
    obj=make('林带基准 · '+name,a['v'].tolist(),a['f'].tolist(),[mat],[],c,tag)
    obj['r19_borrow']=True;obj['evidence']='documented model positions / reduced view'
    obj['source']='R18.9 crop / '+name
    note('strip',name,mat.name)
 trees=collections.defaultdict(list)
 for j,pt,scale,rot,var in rec['trees']:trees[j].append((pt,scale,rot,var))
 for j,a in trees.items():
    host=s.objects[src[j]['name']]
    o=make('借景 · '+str(j)+' · '+str(len(a))+' 株',[v[0]for v in a],[],[],[],c,'HORIZON/%d'%j)
    o['r19_borrow']=True;o['source']='R18.9 / '+host.name;o['r190_plants']=len(a)
    o['evidence']='inferred trees from R18.9'
    m=o.data
    for name,ty,val in [('plant_variant','INT',[v[3]for v in a]),('plant_lod_bias','FLOAT',np.sin(np.arange(len(a)))*3),('plant_rotation','FLOAT_VECTOR',[v[2]for v in a]),('plant_scale','FLOAT_VECTOR',[v[1]for v in a])]:
        attr=m.attributes.new(name,ty,'POINT');attr.data.foreach_set('vector'if ty=='FLOAT_VECTOR'else'value',np.array(val,'i' if ty=='INT'else'f').ravel())
    o.modifiers.new('原型 · 远近切换','NODES').node_group=host.modifiers[-1].node_group
    m.update()
 note('backdrop',len(rec['trees']),len(c.objects))
 dump(QA/'北侧借景.json',dict(anchor_count=len(rec['trees']),source='05 / R18.9 ground and in-situ host point positions',limits='仅北侧 121 至 246 米的地表、植被视线缓冲。原建筑所在位置没有补楼，不计入九公顷选区。',samples=rec['trees']))
