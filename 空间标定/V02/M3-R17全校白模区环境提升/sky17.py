"""A linked sky and distant north context for the whole scene and the district entries.
No animation, frame sequence, or output engine settings are inherited from the previous production files.
"""
import bpy,sys,math,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
sys.path[:0]=[str(R16),str(R16/'随包工具'),str(V02/'M3-R15.2北湖岸线与草地精修')]
import depth162,weather162
from public17 import switches,CLOCK
from mathutils import Vector
DIR=ROOT/'装配'
SKY=DIR/'日照与远岸.blend'
CLOUD='照明 · 日间云量'
WNAME='南校园 · 天空与云量'
GROUP='R17 · 日照与北岸远景'
PREFIX='R162/DISTANCE/'
NAMES=['前航道视线延续','对岸地形','二沙岛与北岸远景','北向岸边林带']
def sunlight(s):
    sun=bpy.data.lights.new("南校园 · 日照","SUN")
    o=bpy.data.objects.new('南校园 · 日照方位',sun);o.location=(253.,490.,141.)
    s.collection.objects.link(o)
    return o
def convert(f):
    for var in list(f.driver.variables):
        key=var.targets[0].data_path
        if not key:continue
        if var.type=='CONTEXT_PROP': continue
        var.type='CONTEXT_PROP';q=var.targets[0];q.context_property='ACTIVE_SCENE'
        q.data_path=key.replace('R16.2 · 云量',CLOUD)
        q.use_fallback_value=True;q.fallback_value=0.
def install(s):
    switches(s)
    s[CLOUD]=.139;s.id_properties_ui(CLOUD).update(min=0.,max=1.,default=.139,description='晴天至阴天。立面和地表反射使用同一天空。')
def look(s,phase=0,cloud=.139):
    s[CLOCK]=int(phase);s[CLOUD]=float(cloud)
    s.update_tag();s.frame_set(s.frame_current);s.view_layers[0].update()
    return next(o for o in s.objects if o.name.startswith("南校园 · 日照方位")).data.energy
def exposure(s):
    # Video output is intentionally absent. This governs still diagnostic views.
    s.view_settings.view_transform='AgX'
    try:s.view_settings.look='AgX - Medium High Contrast'
    except Exception:pass
    try:
        s.view_settings.driver_remove('exposure')
        c=s.view_settings.driver_add('exposure')
        d=c.driver;d.type='SCRIPTED';v=d.variables.new();v.type='SINGLE_PROP';v.name='period'
        q=v.targets[0];q.id_type='SCENE';q.id=s;q.data_path='["'+CLOCK+'"]'
        d.expression='0.12 if period<0.5 else (0.35 if period<1.5 else 0.85)'
    except Exception:s.view_settings.exposure=.12
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    install(s);sun=sunlight(s)
    rows=read(R16/'参数/HDR辐亮度统计.json')
    row=next(a for a in rows if a['name']=='kloofendal_48d_partly_cloudy_puresky')
    path=R16/'天空'/row['file'];assert digest(path)==row['sha']
    img=bpy.data.images.load(str(path));img.pack();img['license']='CC0';img['source']='https://polyhaven.com/a/'+row['name']
    w=bpy.data.worlds.new('天空校准原件');w.use_nodes=True
    env=w.node_tree.nodes.new('ShaderNodeTexEnvironment');env.image=img;s.world=w
    # Reuse the earlier physical test. Replace the day lookup by its measured 2K counterpart.
    original=weather162.read
    def normalised(p):
        if str(p).endswith('HDR辐亮度统计.json'):return [r if r['name']!='day'else{**row,'name':'day'}for r in rows]
        return original(p)
    weather162.read=normalised
    climate=weather162.apply(s);weather162.read=original
    s.world.name=WNAME
    bpy.data.worlds.remove(w)
    # Retain only existing river context. R09 is now complete inside the campus extent.
    context=depth162.apply(s)
    col=next(x for x in s.collection.children if x.name.startswith('R16.2 · 周边参照'))
    for o in list(col.objects):
        if cid(o) not in [PREFIX+k for k in NAMES]:col.objects.unlink(o)
    assert len(col.objects)==4
    col.name=GROUP;col.objects.link(sun);s.collection.objects.unlink(sun)
    sun['component_id']='R17/SUN';sun['source']='R16.2 local angular test · inferred'
    for v in [sun,sun.data,s.world.node_tree]+[m.node_tree for m in bpy.data.materials if m.node_tree]:
        if v.animation_data:
            for c in list(v.animation_data.drivers):
                convert(c)
                if v==sun.data and c.data_path=='energy':
                    c.driver.expression='3.52*(1.-cloud)**2 if ph<.5 else (.78 if ph<1.5 else 0.)'
                if v==sun.data and c.data_path=='angle':
                    c.driver.expression='.029+.09*cloud if ph<.5 else .045'
    if weather162.CLOUD in s:del s[weather162.CLOUD]
    install(s);exposure(s)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(SKY),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(SKY),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    energy=[look(s,p)for p in range(3)]
    report=dict(sha256=digest(SKY),climate=climate,maps=len([a for a in bpy.data.images if a.packed_file]),solar_power=energy,
        context=[cid(o)for o in s.collection.children[GROUP].objects],river_osm=read(R16/'复核/远景数据.json')['source_osm'],provenance=read(R16/'参数/天光来源.json'),
        state='显示试设。校区主轴朝向沿用项目坐标，远景不并入建筑台账或碰撞。',checked=energy[0]>energy[1]>0 and energy[2]<.01)
    write(QA/'天光与对岸.json',report)
    print('sky',report['maps'],energy,report['context'])
    assert report['checked']and report['maps']==4
if __name__=='__main__':build()
