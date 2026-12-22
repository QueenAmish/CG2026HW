"""Before/after V01 frame in the R17 public terrain. No camera or comparison enters a library."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
from cross_check import HERE,R,TARGETS,load,read,sha,save
import bpy, numpy as np
from mathutils import Vector
def material(name,v):
    m=bpy.data.materials.new(name);m.diffuse_color=(*v,1);return m
def obj(name,v,f,m):
    q=bpy.data.meshes.new(name);q.from_pydata(v,[],f);q.update()
    o=bpy.data.objects.new(name,q);q.materials.append(m);bpy.context.scene.collection.objects.link(o);return o
def render():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1.
    masses=read(R/'全图推进/体量与公共面接合/198体量保存网格.json')
    record=read(HERE/'对比原位记录.json')
    assert record['parent']==masses['source_sha256']
    assert sha(HERE/'对比图原位场地.npz')==record['sha256']
    source=np.load(HERE/'对比图原位场地.npz')
    for j,col in enumerate([(.47,.488,.453),(.32,.342,.356)]):
        t=source['tri'][source['k']==j]
        obj('ContextOnly.'+str(j),t.reshape(-1,3).tolist(),np.arange(3*len(t)).reshape(-1,3).tolist(),material(str(j),col))
    grey=material('Frozen massing',(.753,.753,.743))
    old=[]
    for q in masses['objects']:
        if q['part_id'][-6:] in TARGETS:
            old.append(obj(q['part_id'],q['vertices_world'],q['triangles'],grey))
    assert len(old)==3
    for code in ['000040','000052','000291']:
        load(R/'实景精修/装配/实网格'/(code+'.blend'),['R17_Out_'+code])
    sc.world=bpy.data.worlds.new('White');sc.world.color=(.905,.908,.9)
    sc.render.engine='BLENDER_WORKBENCH';sc.render.image_settings.color_mode='RGB'
    sh=sc.display.shading;sh.light='STUDIO';sh.color_type='MATERIAL'
    bpy.context.preferences.studio_lights.load(str(HERE/'EastRedNeutral.sl'),'STUDIO')
    sh.studio_light='EastRedNeutral.sl';sh.show_specular_highlight=False;sh.show_object_outline=False
    sh.show_cavity=True;sh.cavity_type='BOTH';sh.cavity_valley_factor=1.1;sh.curvature_ridge_factor=.5
    sc.display.render_aa='8';sc.view_settings.view_transform='Standard'
    cam=bpy.data.objects.new('ContextCamera',bpy.data.cameras.new('ContextCamera'))
    sc.collection.objects.link(cam);sc.camera=cam
    cam.data.type='ORTHO';cam.data.ortho_scale=138;cam.data.clip_end=600.
    cam.location=(320.,129.,161.);cam.rotation_euler=(Vector((224.1,242.5,20.2))-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.resolution_percentage=100
    sc.render.resolution_x=1752;sc.render.resolution_y=821
    def shot(name):
        sc.render.filepath=str(HERE/(name+'.png'))
        bpy.ops.render.render(write_still=True)
    shot('斜列前身')
    for o in old:o.hide_render=True
    for code in TARGETS:
        path=next(HERE.parent.glob(code+'_*'))
        load(path/'scene.blend',['R172_Out_'+code,'R172_In_'+code])
    shot('斜列同位')
    sh.color_type='SINGLE';sh.single_color=(.73,.73,.73)
    shot('斜列白模')
    record['eye']=list(cam.location);record['target']=[224.1,242.5,20.2];record['ortho_scale']=138
    record['before']='斜列前身.png';record['after']='斜列同位.png'
    record['white']='斜列白模.png'
    save(HERE/'对比原位记录.json',record)
if __name__=='__main__':render()
