import bpy,sys,json,collections,math,time
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parent
R=D.parent/'M3-R18.7岭南路与北湖东岸/交付R18.9'
source=next((R/'连片分区').glob('05*.blend'))
def dump(p,x): (D/p).write_text(json.dumps(x,ensure_ascii=False),'utf8')
def lib(o):return Path(o.library.filepath).name if o and o.library else '-'
def bounds(o):
 pts=[o.matrix_world@Vector(p)for p in o.bound_box]
 return [round(f(p[i] for p in pts),3)for f in(min,max)for i in range(3)]
def go():
 t=time.time()
 bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
 s=bpy.context.scene;print('open',time.time()-t,len(s.objects),flush=True)
 bpy.context.view_layer.update()
 coll=[]
 def tree(l,d):
    c=l.collection
    coll.append([d,c.name,lib(c),len(c.objects),l.exclude,l.hide_viewport,c.hide_viewport,c.hide_render])
    for child in l.children:tree(child,d+1)
 tree(s.view_layers[0].layer_collection,0)
 dump('collections.json',coll)
 rows=[]
 for o in s.objects:
    m=o.data
    b=bounds(o)if o.type=='MESH'else [0]*6
    if b[0]>220 or b[1]>140 or b[3]<-120 or b[4]<-210:continue
    rows.append([o.name,lib(o),o.type,str(o.get('component_id',''))[:95],o.get('part_id',''),b,len(m.vertices) if o.type=='MESH'else 0,len(m.polygons) if o.type=='MESH'else 0,[x.type for x in o.modifiers],o.hide_render,o.hide_viewport,[x.name for x in o.users_collection[:2]],lib(m) if m else '',o.instance_type])
 dump('inventory.json',rows)
 print('items',len(rows),'collections',len(coll),'packed',len(bpy.data.images),'samples',list(s.keys())[:12],flush=True)
if __name__=='__main__':go()
