"""Reopen a saved white model and make elevations, close-ups, and mesh sections."""

import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
import numpy as np

sys.dont_write_bytecode=True


def world(frame, point):
    x,y,z=point
    return Vector((frame['origin'][0]+frame['u'][0]*x+frame['v'][0]*y,
                   frame['origin'][1]+frame['u'][1]*x+frame['v'][1]*y,z))


def setup_camera(scene,frame,position,target,scale):
    camera=bpy.data.cameras.new('Review camera')
    obj=bpy.data.objects.new('Review camera',camera)
    scene.collection.objects.link(obj)
    obj.location=world(frame,position)
    obj.rotation_euler=(world(frame,target)-obj.location).to_track_quat('-Z','Y').to_euler()
    camera.clip_start=.035
    camera.clip_end=160
    if scale>0:
        camera.type='ORTHO'
        camera.ortho_scale=scale
    else:
        camera.lens=-scale
    scene.camera=obj
    return obj


def recombine_section(collection,planes,keep_site=False):
    mount=bpy.data.collections.new('Temporary mesh section')
    bpy.context.scene.collection.children.link(mount)
    hidden=[]
    for obj in list(collection.all_objects):
        if obj.type!='MESH' or obj.hide_render:
            continue
        if obj.get('role')=='site' and not keep_site:
            obj.hide_render=True
            hidden.append(obj)
            continue
        bounds=[obj.matrix_world@Vector(p) for p in obj.bound_box]
        strips=[]
        obj.hide_render=True
        hidden.append(obj)
        for point,normal in planes:
            values=[(p-point).dot(normal) for p in bounds]
            if min(values)>.0001:
                break
            if max(values)>.0001:
                strips.append((point,normal))
        else:
            if not strips:
                obj.hide_render=False
                hidden.pop()
                continue
            bm=bmesh.new()
            bm.from_mesh(obj.data)
            inv=obj.matrix_world.inverted()
            transform=obj.matrix_world.to_3x3().transposed()
            for point,normal in strips:
                if not bm.faces:
                    break
                cut=bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.00008,
                                          plane_co=inv@point,plane_no=(transform@normal).normalized(),clear_outer=True)
                border=[e for e in cut['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
                if border:
                    bmesh.ops.holes_fill(bm,edges=border,sides=0)
            if bm.faces:
                data=bpy.data.meshes.new('Section / '+obj.name)
                for mat in obj.data.materials:
                    data.materials.append(mat)
                bm.to_mesh(data)
                part=bpy.data.objects.new('Section / '+obj.name,data)
                mount.objects.link(part)
                part.matrix_world=obj.matrix_world.copy()
            bm.free()
    def clear():
        for obj in list(mount.objects):
            data=obj.data
            bpy.data.objects.remove(obj,do_unlink=True)
            bpy.data.meshes.remove(data)
        bpy.data.collections.remove(mount)
        for obj in hidden:
            obj.hide_render=False
    return clear


def old_shell(root,config):
    source=root/config['baseline_mesh']
    if not source.is_file():
        return None
    data=np.load(source)
    loops,start=data['loops'],data['start']
    offsets=[*start,len(loops)]
    faces=[loops[a:b].tolist() for a,b in zip(offsets,offsets[1:]) if b-a>=3]
    mesh=bpy.data.meshes.new('Before / R19.3 existing editable display')
    mesh.from_pydata(data['v'].tolist(),[],faces)
    material=bpy.data.materials.new('R19.3 comparison gray')
    material.diffuse_color=(.59,.58,.57,1)
    mesh.materials.append(material)
    obj=bpy.data.objects.new('Before / R19.3 display',mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def previous_collection(root,config):
    path=root/config['previous_blend']
    with bpy.data.libraries.load(str(path),link=False) as (source,target):
        target.collections=['Campus_Model']
    reference=target.collections[0]
    bpy.context.scene.collection.children.link(reference)
    def clear():
        children=list(reference.children_recursive)
        for obj in list(reference.all_objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        for child in reversed(children):
            bpy.data.collections.remove(child)
        bpy.data.collections.remove(reference)
    return clear


def west_context(scene,root,frame,lowered):
    sys.path.insert(0,str(root))
    from build_080 import Ground, west_grade

    ground=Ground(root/'site080.npz')
    x_stations=np.linspace(-10.65,-.114,33)
    y_stations=np.linspace(-8.0,15.2,68)
    vertices=[]
    indices={}
    for j,y in enumerate(y_stations):
        for i,x in enumerate(x_stations):
            try:
                z=ground.height(x,y)
            except ValueError:
                continue
            if lowered:
                z=west_grade(x,y,z)
            indices[i,j]=len(vertices)
            vertices.append(world(frame,(x,y,z+.002)))
    faces=[]
    for j in range(len(y_stations)-1):
        for i in range(len(x_stations)-1):
            corners=((i,j),(i+1,j),(i+1,j+1),(i,j+1))
            if all(p in indices for p in corners):
                faces.append(tuple(indices[p] for p in corners))
    mesh=bpy.data.meshes.new('West review context / sampled terrain')
    mesh.from_pydata(vertices,[],faces)
    mat=bpy.data.materials.new('Terrain review / neutral soil')
    mat.diffuse_color=(.59,.588,.556,1)
    mesh.materials.append(mat)
    context=bpy.data.objects.new('West review context / sampled terrain',mesh)
    scene.collection.objects.link(context)
    hidden=[obj for obj in scene.objects if obj.get('role')=='site' and not obj.hide_render]
    for obj in hidden:
        obj.hide_render=True
    def clear():
        bpy.data.objects.remove(context,do_unlink=True)
        bpy.data.meshes.remove(mesh)
        bpy.data.materials.remove(mat)
        for obj in hidden:
            obj.hide_render=False
    return clear


def review(root, only=None):
    model=json.loads((root/'model.json').read_text(encoding='utf-8'))
    config=json.loads((root/'review_views.json').read_text(encoding='utf-8'))
    bpy.ops.wm.open_mainfile(filepath=str(root/'model.blend'),load_ui=False)
    scene=bpy.data.scenes[model['scene']]
    collection=bpy.data.collections[model['collection']]
    scene.render.engine='BLENDER_WORKBENCH'
    scene.display.render_aa='8'
    scene.render.resolution_x=1100
    scene.render.resolution_y=756
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    output=root/'visual'
    output.mkdir(exist_ok=True)
    frame=model['review_frame']
    for name,(position,target,scale,*options) in config['views'].items():
        if only and name not in only:
            continue
        camera=setup_camera(scene,frame,position,target,scale)
        if name in config.get('photo_ratio_views',[]):
            scene.render.resolution_x=1280
            scene.render.resolution_y=960
        else:
            scene.render.resolution_x=1100
            scene.render.resolution_y=756
        clear=None
        before=None
        hidden=[]
        if options and isinstance(options[0],list):
            planes=[(world(frame,p),world(frame,d)-world(frame,(0,0,0))) for p,d in options[0]]
            clear=recombine_section(collection,planes,'retain_site' in options[1:])
        elif options and options[0]=='previous':
            hidden=[obj for obj in collection.all_objects if not obj.hide_render]
            for obj in hidden:
                obj.hide_render=True
            clear=previous_collection(root,config)
        elif options and options[0]=='baseline':
            before=old_shell(root,config)
            if before is None:
                raise FileNotFoundError(config['baseline_mesh'])
            hidden=[obj for obj in collection.all_objects if not obj.hide_render and obj.get('role')!='site']
            for obj in hidden:
                obj.hide_render=True
        clear_context=None
        if name in config.get('west_context_views',[]):
            clear_context=west_context(scene,root,frame,not name.startswith('before_'))
        scene.render.filepath=str(output/f'{name}.png')
        bpy.ops.render.render(write_still=True)
        if clear_context:
            clear_context()
        if clear:
            clear()
        if before:
            bpy.data.objects.remove(before,do_unlink=True)
        for obj in hidden:
            obj.hide_render=False
        bpy.data.objects.remove(camera,do_unlink=True)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    root=Path(args[0]).resolve() if args else Path(__file__).resolve().parent
    review(root,set(args[1:]))
