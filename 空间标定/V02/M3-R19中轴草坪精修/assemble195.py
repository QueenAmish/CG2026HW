"""Branch from the saved R19.4, no change to original or to the frozen campus geometry."""
from pathlib import Path
import sys,bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from views195 import *
import room195,lining195,ground195,gates195,cycle195,module195
from mathutils import Vector
def control(s):
    rows=views()
    known={o['r193_shot']:o for o in s.objects if o.get('r193_shot')}
    col=next(o for o in s.collection.children if '62机位'in o.name)
    for k,title,p,q,f,kind in rows.values():
        if k in known:continue
        cam=bpy.data.cameras.new('R195/'+k);cam.clip_start=.044;cam.clip_end=1150;cam.lens=f
        ob=bpy.data.objects.new(k+' · '+title,cam);ob['r193_shot']=k
        ob.location=p;ob.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
        col.objects.link(ob)
    col.name='核对 · 14区 '+str(len(rows))+'机位'
    s['r193_review']='R19.5 · '+str(len(rows))+' 个固定机位'
    wr('全部相机',rows)
    s['室内灯光']=1.0
    s.id_properties_ui('室内灯光').update(min=0.,max=1.,description='本轮投入使用的室内灯光，0 为关闭，1 为检查亮度')
    def switch(obj,name,energy):
        dr=obj.driver_add(name).driver
        var=dr.variables.new();var.name='occupancy'
        var.targets[0].id_type='SCENE';var.targets[0].id=s;var.targets[0].data_path='["室内灯光"]'
        dr.expression='occupancy * '+str(energy)
    for ob in s.objects:
        if ob.type=='LIGHT'and ob.get('active_day') and ob.get('r195_unit'):switch(ob.data,'energy',float(ob.data.energy))
    m=module195.bank['lit'];bs=m.node_tree.nodes.get('Principled BSDF');switch(bs.inputs['Emission Strength'],'default_value',2.412)
    t=bpy.data.texts['全区取景.py']
    body=t.as_string().replace("p=ctx.window_manager.r193_view\n    self.layout.prop(p,'index'","p=ctx.window_manager.r193_view\n    if '室内灯光' in ctx.scene:self.layout.prop(ctx.scene,'[\\\"室内灯光\\\"]',slider=True)\n    self.layout.prop(p,'index'")
    compile(body,'全区取景.py','exec');t.clear();t.write(body);(R/'全区取景.py').write_text(body,'utf8')
def build():
 assert sha(baseline)==sig0
 s=openfile(baseline)
 ground195.run(s)
 room195.decorate(s)
 lining195.apply_sides(s)
 gates195.run(s)
 cycle195.run(s)
 control(s)
 import align195
 align195.run(s)
 s.name='康乐园 · 中轴片区 R19.5'
 s['R19_stage']='R19.5 · 门庭、会谈与候诊';s['source194']=sig0
 s.view_layers[0].update()
 assert not bpy.data.libraries
 save(delivery)
 note('assembled',len(s.objects),sha(delivery))
if __name__=='__main__':build()
