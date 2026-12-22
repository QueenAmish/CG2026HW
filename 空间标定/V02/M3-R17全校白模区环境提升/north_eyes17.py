"""Neutral inspections from measured, interpolated and public-photo camera controls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from north_join17 import *
from white_views17 import lib,WITH
from views17 import steps
def survey_views():
    views={'F01':F01()}
    views.update({k:steps()[k]for k in ['N01','N03']})
    for k,name,eye,aim,lens,scale in [
        ('N06','北湖南横道向西路与地形',[159.,480.3,5.02],[124.,486.3,4.61],31,None),
        ('N07','纵坡接西道',[116.5,464.8,9.42],[122.4,490.7,5.67],31,None),
        ('N08','学人馆入口与池岸',[143.,570.,6.1],[108.,573.,6.94],27,None),
        ('N09','驳岸与水面局部',[139.1,486.,4.31],[137.4,494.8,2.92],39,None),
        ('N10','保留广场与校道的实际交界',[180.4,634.,4.32],[187.9,714.7,7.7],31,None),
        ('N11','南端草坡与铺地近俯视',[92.,429.,63.],[144.,484.,4.25],33,99.),
        ('N12','学校至滨江连续地表',[154.,620.,430.],[154.,620.,3.3],33,342.),
        ('N13','逸仙路东道缓坡',[164.,452.,10.92],[170.,487.,5.12],33,None),
        ('N14','二教西台阶与花池入口',[165.2,460.3,8.21],[186.,458.,8.54],28,None),
        ('N15','二教西坡道与路面入口',[164.8,450.5,9.06],[176.45,456.8,7.72],31,None),
        ('N16','二教入口俯视接缝',[173.,457.,49.],[173.,457.,7.3],30,42.)]:
        views[k]=dict(name=name,eye=eye,aim=aim,lens=lens,ortho=scale,source='现场局部推定观察方向')
    return views
def run():
    bpy.ops.wm.open_mainfile(filepath=str(WHITE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    old=bpy.data.collections.get("全校林荫 · 分枝树冠试配")
    old.hide_render=old.hide_viewport=True
    add=north_gate17.apply(scene,False)
    for b in ['000049','000011','000289']:lib(scene,b,WITH)
    scene.view_layers[0].update()
    ok=north_gate17.review(scene)
    write(D/'北门并入白模射线.json',ok)
    assert ok['passed']
    scene.render.engine='BLENDER_WORKBENCH';scene.display.render_aa='5'
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB';scene.render.image_settings.color_depth='8'
    st=scene.display.shading;st.light='STUDIO';st.studio_light='outdoor.sl';st.color_type='MATERIAL'
    st.show_cavity=True;st.cavity_type='BOTH';st.show_specular_highlight=False;st.cavity_valley_factor=.6;st.cavity_ridge_factor=.54
    scene.view_settings.view_transform='Standard';scene.view_settings.look='None';scene.view_settings.exposure=0.
    scene.render.film_transparent=False;scene.world.color=(.68,.74,.78)
    out=D/'中性检查';out.mkdir(exist_ok=True);views=survey_views()
    for key,data in views.items():
        o=cam(scene,key,data)
        scene.render.resolution_x=1000
        scene.render.resolution_y=667 if key!='N12' else 1120
        scene.render.resolution_percentage=100
        file=out/(key+'_'+data['name']+'.png')
        scene.render.filepath=str(file);bpy.ops.render.render(write_still=True)
        data.update(file=file.name,signature=digest(file))
    write(D/'白模朝向与对照.json',dict(file=digest(WHITE),views=views,attached=add))
if __name__=='__main__':run()
