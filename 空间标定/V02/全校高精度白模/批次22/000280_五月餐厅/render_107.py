
"""Generate inspection views by reopening the exact 107 asset."""
from pathlib import Path
import argparse
import json
import math
import sys

import bpy
import bmesh
from mathutils import Euler, Vector

ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('--only',nargs='+')
p.add_argument('--draft',action='store_true')
args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
spec=json.loads((ROOT/'骨架与通行草图.json').read_text(encoding='utf-8'))
origin=spec['anchor_v01_xy']
ang=math.radians(spec['axis_local_x_from_east_deg'])
c,s=math.cos(ang),math.sin(ang)
def xy(q):
    x,y,z=q
    return Vector((origin[0]+c*x-s*y,origin[1]+s*x+c*y,z))

bpy.ops.wm.open_mainfile(filepath=str(ROOT/'model.blend'),load_ui=False)
scene=bpy.context.scene
asset=bpy.data.collections['Campus_Model']
children=tuple(asset.all_objects)
scene.render.engine='BLENDER_WORKBENCH'
scene.render.resolution_percentage=100
scene.render.film_transparent=False
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.display.render_aa='8' if args.draft else '16'
scene.world.color=(.86,.88,.875)
scene.view_settings.view_transform='Standard'
scene.view_settings.look='None'
sh=scene.display.shading
sh.light='STUDIO'
profile=ROOT/'private'/'107-neutral-review.sl'
profile.parent.mkdir(exist_ok=True)
sources=[
    ((-.24,.46,.85),.71,.205,.58),
    ((.63,-.06,.77),.28,.10,.59),
    ((.14,-.81,-.52),.31,.055,.78),
    ((-.52,-.24,-.82),.34,.06,.65),
]
lighting=['version 1']
for i,k in enumerate('xyz'):
    lighting.append(f'light_ambient.{k} 0.136')
for i,(direction,energy,specular,softness) in enumerate(sources):
    lighting.extend([f'light[{i}].flag 1',f'light[{i}].smooth {softness:.6f}'])
    for k,v in zip('xyz',direction):
        lighting.extend([f'light[{i}].col.{k} {energy:.6f}',f'light[{i}].spec.{k} {specular:.6f}',f'light[{i}].vec.{k} {v:.6f}'])
profile.write_text('\n'.join(lighting)+'\n',encoding='ascii')
preset=bpy.context.preferences.studio_lights.load(str(profile),'STUDIO')
sh.studio_light=preset.name
sh.color_type='MATERIAL'
sh.background_type='WORLD'
sh.show_cavity=True
sh.cavity_type='BOTH'
sh.show_shadows=True
sh.shadow_intensity=.18
sh.cavity_ridge_factor=.89
sh.cavity_valley_factor=1.06
sh.curvature_ridge_factor=.93
sh.curvature_valley_factor=.98
sh.show_specular_highlight=True
sh.show_object_outline=False
camera=bpy.data.cameras.new('107 Review')
cam=bpy.data.objects.new('107 Review', camera)
scene.collection.objects.link(cam)
scene.camera=cam
target_dir=ROOT/('private/draft_views' if args.draft else 'visual')
target_dir.mkdir(parents=True,exist_ok=True)

def camera_at(eye,aim,framing,persp=False,top=False):
    cam.location=eye
    if top:
        cam.rotation_euler=Euler((0,0,ang),'XYZ')
    else:
        cam.rotation_euler=(aim-eye).to_track_quat('-Z','Y').to_euler()
    camera.type='PERSP' if persp else 'ORTHO'
    camera.sensor_fit='HORIZONTAL'
    camera.clip_start=.035
    camera.clip_end=260
    if persp:
        camera.lens=framing
    else:
        camera.ortho_scale=framing

def actual(name,w=1500,h=930):
    if args.draft:
        w,h=max(750,int(w*.59)),max(490,int(h*.59))
    scene.render.resolution_x=w
    scene.render.resolution_y=h
    scene.render.filepath=str(target_dir/f'{name}.png')
    bpy.ops.render.render(write_still=True)
    print('Rendered 107',name,flush=True)

def reset():
    for ob in children:
        ob.hide_render=False
    for ob in bpy.data.collections['Reference only'].all_objects:
        ob.hide_render=True

ORTHO = {
    'exterior':((-44,-43,44),(17.9,-9.5,18.25),56),
    'wall_site':((-14,-25,24),(1.2,-6.1,17.7),26),
    'southeast_wing':((58,-44,34),(30.5,-14.8,18.1),32),
    'northeast_corner':((51,12,27),(35.9,-3.05,18.8),20),
    'north_link_context':((-32,14,34),(17.6,-4.93,19.5),53),
    'roof':((21.45,-10.05,98),(21.45,-10.05,17.1),55),
}
PERSPECTIVE = {
    'west_front_2017':((-10.77,-4.22,16.94),(0,-4.64,18.99),27.4),
    'canopy_steel_and_arch':((-5.92,-1.23,17.09),(-1.76,-4.55,18.24),27),
    'west_turn_stair':((-7.35,-15.83,21.35),(-.86,-7.55,17.97),33),
    'interior':((1.20,-2.37,17.19),(11.8,-5.63,17.23),25),
    'kitchen':((21.25,-3.35,17.31),(25.55,-8.41,16.76),21),
    'interior_l2':((3.26,-8.70,20.99),(12.4,-4.65,20.39),26),
    'room_l2_vip2':((28.49,-17.05,20.95),(32.45,-17.09,20.34),25),
    'entry_foot':((-7.75,-9.89,16.57),(-2.65,-5.37,16.03),30),
}
CARDINAL={
    'south':((21.5,-11.1,18.25),(0,-1,0),54),
    'east':((25.4,-12.7,18.4),(1,0,0),39),
    'north':((21.2,-10.4,18.4),(0,1,0),53),
    'west':((18.8,-12.0,18.4),(-1,0,0),38),
}
floor_names=('floor_L1','floor_L2')
order=(*CARDINAL,*ORTHO,*PERSPECTIVE,*floor_names,'section')
def cut_mesh(plane,normal):
    for ob in children:
        if ob.type!='MESH' or ob.hide_render:
            continue
        checks=[(ob.matrix_world @ Vector(v)-plane).dot(normal) for v in ob.bound_box]
        if min(checks)>.0001:
            ob.hide_render=True
            continue
        if max(checks)<-.0001:
            continue
        # Every operation in this script affects the reopened render copy only.
        ob.data=ob.data.copy()
        bm=bmesh.new()
        bm.from_mesh(ob.data)
        if not bm.faces:
            bm.free()
            continue
        cut=bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.0002,
                                  plane_co=ob.matrix_world.inverted()@plane,
                                  plane_no=ob.matrix_world.to_3x3().inverted()@normal,
                                  clear_outer=True,clear_inner=False)
        boundary=[e for e in cut.get('geom_cut',[]) if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
        if boundary and ob.get('component_id')!='SITE-107':
            bmesh.ops.holes_fill(bm,edges=boundary,sides=0)
        bm.normal_update()
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()
        if not ob.data.polygons:
            ob.hide_render=True

for name in order:
    if args.only and name not in args.only:
        continue
    reset()
    sh.show_shadows=name not in floor_names and name not in {'roof','interior','interior_l2','room_l2_vip2','kitchen','section'}
    sh.show_object_outline=name in floor_names or name=='roof'
    sh.object_outline_color=(.21,.225,.232)
    w,h=1500,930
    if name in CARDINAL:
        aim,direction,framing=CARDINAL[name]
        look=xy(aim)
        eye=look+Vector(direction)*90
        camera_at(eye,look,framing)
    elif name in ORTHO:
        eye,look,framing=ORTHO[name]
        if name=='north_link_context':
            for ob in bpy.data.collections['Reference only'].all_objects:
                ob.hide_render=False
        camera_at(xy(eye),xy(look),framing,top=name=='roof')
    elif name in PERSPECTIVE:
        eye,look,lens=PERSPECTIVE[name]
        camera_at(xy(eye),xy(look),lens,True)
        if name=='west_front_2017':
            w,h=1080,1620
        elif name in ('canopy_steel_and_arch','entry_foot','room_l2_vip2'):
            w,h=1400,1000
    elif name in floor_names:
        level=name[-2:]
        for ob in children:
            lvl=ob.get('display_level')
            cid=ob.get('component_id','')
            if lvl not in ('',level,'ENTRY') or cid.startswith(('BOW','STAIR-ROOF')):
                ob.hide_render=True
            if level=='L1' and cid.startswith(('STAIR-02','STAIR-UP','STAIR-POST-3','STAIR-POST-4','STAIR-POST-5')):
                ob.hide_render=True
            if cid=='SITE-107' or ob.get('role') in {'lighting','ceiling'}:
                ob.hide_render=True
        camera_at(xy((20.0,-11.0,93)),xy((20.0,-11.0,17)),53,top=True)
        w,h=1500,1030
    elif name=='section':
        section_co=xy((0,-8.72,18.2))
        section_no=(xy((0,-9.72,18.2))-section_co).normalized()
        cut_mesh(section_co,section_no)
        camera_at(xy((1,-59,33)),xy((20.2,-5.8,17.95)),55)
        w,h=1580,1030
    actual(name,w,h)

