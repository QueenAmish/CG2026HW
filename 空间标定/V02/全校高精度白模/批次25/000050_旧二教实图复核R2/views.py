"""Inspection cameras are diagnostics. No camera, lamp or reference object enters either scene library group."""
from position import *
import bpy,mathutils,math,sys
from mathutils import Vector,Matrix
def seteye(scene,name,eye,target,lens=34,orth=0,size=(1280,832),up=None):
    data=bpy.data.cameras.new(name)
    cam=bpy.data.objects.new(name,data);scene.collection.objects.link(cam)
    cam.location=xyz(*eye);vec=Vector(xyz(*target))-cam.location
    if up is None:cam.rotation_euler=vec.to_track_quat('-Z','Y').to_euler()
    else:cam.rotation_euler=(0.,0.,ALPHA)
    data.lens=lens;data.sensor_width=36.;data.clip_start=.025;data.clip_end=350.
    if orth:
        data.type='ORTHO';data.ortho_scale=orth
    scene.camera=cam
    scene.render.resolution_x,scene.render.resolution_y=size
    return cam
def lamp(scene,eye,aim,magnitude,size,color=(1,1,1),typ='AREA',name='review light',elong=None):
    d=bpy.data.lights.new(name,typ);ob=bpy.data.objects.new(name,d);scene.collection.objects.link(ob)
    ob.location=xyz(*eye);ob.rotation_euler=(Vector(xyz(*aim))-ob.location).to_track_quat('-Z','Y').to_euler()
    d.energy=magnitude;d.color=color
    if typ=='AREA':
        d.shape='RECTANGLE'if elong else 'DISK';d.size=size
        if elong:d.size_y=elong
    elif typ=='SUN':d.angle=size
    return ob
def lights(scene,interior=False,clr=False,az=None):
    sun=az or(-21,-18,29)
    lamp(scene,sun,(0,0,0),2.65 if clr else 2.08,.057,(1.,.92,.82) if clr else (1.,.99,.96),'SUN','review sun')
    if interior:
        for x in [-6.,0.,6.]:
            for y in (-3.,3.):lamp(scene,(x,y,3.94),(x,y,0.),164 if clr else 121,4.1,(1.,.947,.88)if clr else(1.,.995,.985),'AREA','review soft',4.7)
        lamp(scene,(.0,6.45,3.66),(0,9.56,1.42),61.,2.,(1.,1.,1.),'AREA','front fill',5.7)
    else:
        lamp(scene,(-3,0,3.55),(-2,0,0),220,8)
        lamp(scene,(6,0,3.55),(6,0,0),180,6)
def settings(s,samples=6,color=False):
    s.render.engine='CYCLES';s.cycles.device='CPU'
    s.render.threads_mode='FIXED';s.render.threads=2
    s.render.film_transparent=False
    s.cycles.samples=samples;s.cycles.use_denoising=True
    s.cycles.max_bounces=3;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=1
    s.cycles.transparent_max_bounces=7;s.cycles.transmission_bounces=2;s.cycles.sample_clamp_indirect=6.
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=.55 if color else .16
    env=s.world.node_tree.nodes.get('Background')
    env.inputs[0].default_value=(.77,.855,1.,1.) if color else(.948,.961,1.,1.)
    env.inputs[1].default_value=.69 if color else .74
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
    s.render.image_settings.compression=55;s.render.resolution_percentage=100
def paint(s,path):
    s.render.filepath=str(path);bpy.ops.render.render(write_still=True)
def remove_lights_and_camera(scene):
    for obj in list(scene.objects):
        if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)

