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
    lamp(scene,az or(-29,-11,27),(0,0,0),2.69 if clr else 2.23,.059,(1.,.940,.872)if clr else(1.,.97,.943),'SUN','diagnostic sun')
    for x,y,z,w,span in [(-4.55,-1.23,2.82,122,2.26),(4.56,-1.23,2.822,103,2.229),(-4,3.,2.84,87,2.4),(0.,.21,2.96,100,1.982),(4.76,2.72,6.12,149,1.9),
      (-4.45,-1.13,6.16,116,2.34),(4.38,-1.26,6.24,120,2.3),(-3.86,2.855,6.18,86,1.99),(0.,.63,6.20,93,1.94),(-10.63,.59,3.244,102,1.99),(-11.42,3.24,2.893,73,1.79)]:
        lamp(scene,(x,y,z),(x,y,z-2.),w if interior else .4*w,span,(1.,.934,.833)if clr else(1.,.989,.953))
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

