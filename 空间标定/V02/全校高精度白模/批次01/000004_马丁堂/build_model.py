"""Save the edit-ready Blender scene and render geometry-only orthos and cuts."""

import argparse
import gzip
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector


HERE=Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def own_mesh(name, vertices, faces):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    return mesh


def register(obj,row,part):
    obj["component_id"]=row["id"]
    obj["part_id"]=part
    obj["role"]=row["role"]
    obj["evidence_state"]=row["state"]
    obj["source_ids_json"]=json.dumps(row["sources"],ensure_ascii=False)
    obj["level_id"]=row.get("level") or "shell"
    if row.get("room"):
        obj["room_id"]=row["room"]
    if row.get("walk"):
        obj["walk_role"]=row["walk"]
    if row.get("notes"):
        obj["source_notes"]=row["notes"]
    for key in ("placement_state","placement_observation","exhibit_shape"):
        if row.get(key):
            obj[key]=row[key]


def transform(record):
    p=record["origin_xy"];u=record["local_east"];v=record["local_north"]
    return Matrix(((u[0],v[0],0,p[0]),(u[1],v[1],0,p[1]),(0,0,1,0),(0,0,0,1)))


def camera_config():
    return {
        "south":((0,-67,26.68),(0,6,26.68),58.7,(1500,850)),
        "north":((0,83,26.49),(0,12,26.49),58.7,(1500,850)),
        "east":((64,9.55,26.68),(0,9.55,26.68),28.5,(1180,900)),
        "west":((-65,9.55,26.68),(0,9.55,26.68),28.5,(1180,900)),
        "exterior":((-45,-51,42.2),(1.1,8,23.9),70.2,(1500,935)),
        "wall_site":((-33.25,-8.50,24.65),(-20.96,1.65,21.49),15.57,(1440,900)),
        "south_door":((-4.8,-10.8,27.6),(0,-.48,22.35),14.0,(1350,915)),
        "north_door":((7.65,27.4,28.15),(.62,19.19,22.64),13.15,(1350,915)),
        "north_road_connection":((10.94,30.47,32.98),(-2.95,19.89,22.26),17.55,(1440,930)),
        "roof":((-27.05,-15.66,43.57),(-16.22,3.8,32.82),25.50,(1420,890)),
        "entrance_lions":((-4.77,2.06,22.17),(-1.16,3.32,21.83),None,(1400,875)),
        "entrance_context":((.52,6.90,23.43),(-.03,2.47,21.96),None,(1400,875)),
        "interior":((5.23,10.48,26.55),(-3.14,13.31,26.49),None,(1400,875)),
        "lab_equipment":((-12.2,11.17,30.13),(-13.9,15.98,29.61),None,(1400,875)),
        "section":((-9.5,-44,36.4),(0,11.6,26.45),60.0,(1500,870)),
        "section_stair":((-26.8,11.9,29.62),(-6.57,7.7,25.0),21.5,(1350,1040)),
        "floor_B1":((0,9.62,63.19),(0,9.62,18.52),54.6,(1500,760)),
        "floor_L1":((0,9.62,63.19),(0,9.62,20.95),54.6,(1500,760)),
        "floor_L2":((0,9.62,66.19),(0,9.62,24.85),54.6,(1500,760)),
        "floor_L3":((0,9.62,67.19),(0,9.62,28.61),54.6,(1500,760)),
    }


def create_view_camera(scene, collection, basis, name, camera_row):
    location,target,scale,size=camera_row
    data=bpy.data.cameras.new(name)
    cam=bpy.data.objects.new(name,data)
    collection.objects.link(cam)
    cam.location=basis@Vector(location)
    if abs(location[0]-target[0])+abs(location[1]-target[1])<1e-6:
        # Keep local E to the right and N at the top of the plan.
        cam.rotation_euler=basis.to_3x3().to_euler()
    else:
        direction=(basis@Vector(target))-cam.location
        cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    data.clip_start=.037
    data.clip_end=2000
    if scale:
        data.type="ORTHO"
        data.ortho_scale=scale
    else:
        data.type="PERSP"
        lengths={"lab_equipment":21.,"entrance_lions":20.5,"entrance_context":19.}
        data.lens=lengths.get(name,19.5)
    cam["resolution_xy"]=list(size)
    return cam


def text_as_mesh(scene, collection, matrix, material, part, prefix, text, xyz, width, size, source):
    fonts=[Path("C:/Windows/Fonts/simkai.ttf"),Path("C:/Windows/Fonts/simhei.ttf"),Path("C:/Windows/Fonts/msyh.ttc")]
    selected=next((p for p in fonts if p.is_file()),None)
    if any(ord(x)>127 for x in text) and not selected:
        return
    curve=bpy.data.curves.new(prefix,type="FONT")
    curve.body=text
    if selected and any(ord(x)>127 for x in text):
        curve.font=bpy.data.fonts.load(str(selected),check_existing=True)
    curve.size=size
    curve.extrude=.0016
    curve.bevel_depth=.0009
    curve.align_x="CENTER"
    curve.align_y="CENTER"
    ob=bpy.data.objects.new(prefix,curve)
    collection.objects.link(ob)
    ob.rotation_euler=(math.pi/2,0,0)
    ob.location=xyz
    bpy.context.view_layer.update()
    if ob.dimensions.x>width:
        ob.scale*=width/ob.dimensions.x
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active=ob
    bpy.ops.object.convert(target="MESH")
    ob=bpy.context.object
    ob.matrix_world=matrix@ob.matrix_world
    ob.data.materials.append(material)
    register(ob,{"id":prefix,"role":"sign","state":"photo_estimated","sources":[source],"level":"shell",
                 "notes":"照片公开题名，数字字体的实体转译"},part)
    ob.select_set(False)


def configure(scene):
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1
    scene.unit_settings.length_unit='METERS'
    scene.render.engine='BLENDER_WORKBENCH'
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.film_transparent=False
    scene.render.resolution_percentage=100
    scene.display.render_aa='16'
    scene.display.light_direction=(-.482,-.566,.669)
    scene.display.shadow_shift=.072
    scene.display.shadow_focus=.41
    style=scene.display.shading
    style.type='SOLID'
    style.color_type='MATERIAL'
    style.light='STUDIO'
    style.studio_light='outdoor.sl'
    style.show_shadows=True
    style.show_cavity=True
    style.cavity_type='BOTH'
    style.curvature_ridge_factor=1.32
    style.curvature_valley_factor=1.02
    style.cavity_ridge_factor=1.22
    style.cavity_valley_factor=1.28
    style.show_specular_highlight=False
    style.background_type='WORLD'
    if not scene.world:
        scene.world=bpy.data.worlds.new('White stage')
    scene.world.color=(.14,.151,.157)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with gzip.open(HERE/'model_meshes.json.gz','rt',encoding='utf-8') as f:
        payload=json.load(f)
    model=read(HERE/'model.json')
    scene=bpy.context.scene
    scene.name=payload['scene']
    configure(scene)
    campus=bpy.data.collections.new('Campus_Model')
    visits=bpy.data.collections.new('QA_Cameras')
    scene.collection.children.link(campus)
    scene.collection.children.link(visits)
    basis=transform(payload['basis'])
    mats={}
    for name,color in payload['palette'].items():
        m=bpy.data.materials.new(name)
        m.diffuse_color=tuple(color)+(.69 if name=='frost' else 1.,)
        mats[name]=m
    layer={}
    for row in payload['rows']:
        ident=row['id']
        layer_id=row.get('level') or 'shell'
        if layer_id not in layer:
            cc=bpy.data.collections.new('MT '+layer_id)
            campus.children.link(cc)
            layer[layer_id]=cc
        obj=bpy.data.objects.new(ident,own_mesh(ident,row['vertices'],row['faces']))
        layer[layer_id].objects.link(obj)
        obj.matrix_world=basis
        for key in row.get('materials',[row['material']]):
            obj.data.materials.append(mats[key])
        if row.get('face_materials'):
            obj.data.polygons.foreach_set('material_index',row['face_materials'])
        if row.get('smooth'):
            for face in obj.data.polygons:
                face.use_smooth=True
        register(obj,row,payload['part_id'])
    text_as_mesh(scene, layer['shell'], basis,mats['dark'],payload['part_id'],'ext.south.plaque.lettering',
                 '中山大学人类学系',(0.,1.390,24.506),3.16,.288,'MT-S1')
    text_as_mesh(scene, layer['shell'], basis,mats['dark'],payload['part_id'],'ext.south.corner.year.lettering',
                 'AD 1905',(-24.827,1.336,20.795),.613,.145,'MT-P1')
    text_as_mesh(scene, layer['shell'], basis,mats['dark'],payload['part_id'],'ext.south.number.lettering',
                 '334',(1.91,1.433,23.13),.222,.137,'MT-S1')
    for unused in tuple(bpy.data.fonts):
        if unused.users==0 and unused.filepath not in {'<builtin>',''}:
            bpy.data.fonts.remove(unused)
    for name,cam in camera_config().items():
        create_view_camera(scene,visits,basis,name,cam)
    scene.camera=bpy.data.objects['exterior']
    scene.render.resolution_x,scene.render.resolution_y=(1500,935)
    scene['campus_display_datum']='EPSG:32649 X East + Y North, EGM2008 display datum, metres'
    scene['model_phase']='Independent white-model asset. Record floor datum and full modern East facade as respective inferences.'
    for e in bpy.data.screens:
        for area in e.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'model.blend'),compress=True)


def keep_section(objects, axis, location, direction):
    """Bisect a temporary overlay in local coordinates. Saved campus meshes stay editable."""
    normal=Vector((0,0,0));normal[axis]=direction
    anchor=Vector((0,0,0));anchor[axis]=location
    changed=[]
    for obj in objects:
        if obj.hide_render:
            continue
        lo,hi=[(min(v[axis] for v in obj.bound_box)-location)*direction,
               (max(v[axis] for v in obj.bound_box)-location)*direction]
        low,high=min(lo,hi),max(lo,hi)
        if high<=.00002:
            obj.hide_render=True
            continue
        if low>=-.00002:
            continue
        bm=bmesh.new()
        original=obj.data
        bm.from_mesh(original)
        bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.00004,plane_co=anchor,
                              plane_no=normal,clear_inner=True,clear_outer=False)
        edges=[e for e in bm.edges if e.is_boundary and all(abs(v.co[axis]-location)<.0003 for v in e.verts)]
        if edges:
            bmesh.ops.holes_fill(bm,edges=edges,sides=0)
        if bm.faces:
            temp=bpy.data.meshes.new('diagnostic cut '+obj.name)
            bm.to_mesh(temp)
            for mat in original.materials:
                temp.materials.append(mat)
            obj.data=temp
            changed.append((obj,original,temp))
        else:
            obj.hide_render=True
        bm.free()
    return changed


def light_rig(scene,basis,mode):
    """Temporary neutral softboxes used to inspect white-model ceilings and foyer geometry."""
    collection=bpy.data.collections.new("Internal QA lights")
    scene.collection.children.link(collection)
    if mode=="interior":
        record=[((-3.25,12.84,28.04),(-3.52,13.65,25.32),232,2.94),
                ((1.62,15.31,28.13),(1.14,14.13,25.11),260,3.28),
                ((2.13,11.94,25.62),(-1.98,13.16,28.36),188,3.02),
                ((-1.64,16.91,26.14),(-3.71,13.82,27.74),76,1.68)]
    else:
        record=[((-2.42,2.24,23.33),(-2.27,3.54,21.21),155,2.12),
                ((2.27,4.63,23.98),(1.47,3.44,21.38),221,2.66),
                ((-3.33,5.21,22.65),(-1.06,2.38,22.84),108,2.46)]
    for i,(at,target,watts,size) in enumerate(record):
        lamp=bpy.data.lights.new(f"QA softbox {i+1}",type="AREA")
        lamp.shape="DISK"
        lamp.size=size
        lamp.energy=watts
        lamp.color=(1,1,1)
        ob=bpy.data.objects.new(lamp.name,lamp)
        collection.objects.link(ob)
        ob.location=basis@Vector(at)
        ob.rotation_euler=((basis@Vector(target))-ob.location).to_track_quat('-Z','Y').to_euler()
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=18 if mode=="interior" else 16
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=6
    scene.cycles.diffuse_bounces=5
    scene.cycles.glossy_bounces=2
    scene.cycles.transparent_max_bounces=3
    scene.render.threads_mode="FIXED"
    scene.render.threads=6
    scene.view_settings.exposure=-.245 if mode=="interior" else -.335
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value=(.67,.688,.681,1)
    bg.inputs[1].default_value=.30
    for m in bpy.data.materials:
        if m.name not in {"Material","Dots Stroke"}:
            m.use_nodes=True
            bsdf=m.node_tree.nodes.get("Principled BSDF")
            if bsdf:
                col=tuple(m.diffuse_color)
                bsdf.inputs["Base Color"].default_value=(*col[:3],1)
                bsdf.inputs["Roughness"].default_value=.68
    return collection


def show_proof_room(objects, name, basis):
    """Keep the shared model intact while limiting the diagnostic ray-tracing context."""
    inverse=basis.inverted()
    if name=="interior":
        limits=((-6.70,6.70),(8.80,18.22),(24.45,28.71))
    else:
        limits=((-6.82,6.82),(-2.65,8.12),(19.52,24.93))
    for ob in objects:
        if ('brick_bond' in ob['component_id'] or ob['role']=='site_edge' or ob['level_id']=='roof'):
            ob.hide_render=True
            continue
        frame=inverse@ob.matrix_world
        coords=[frame@Vector(p) for p in ob.bound_box]
        for axis,(lo,hi) in enumerate(limits):
            if max(q[axis] for q in coords)<lo or min(q[axis] for q in coords)>hi:
                ob.hide_render=True
                break


def render_jobs(names):
    bpy.ops.wm.open_mainfile(filepath=str(HERE/'model.blend'),load_ui=False)
    scene=bpy.context.scene
    configure(scene)
    visual=HERE/'visual'
    visual.mkdir(exist_ok=True)
    ob=[o for o in bpy.data.collections['Campus_Model'].all_objects if o.type=='MESH']
    cameras=camera_config()
    data=read(HERE/'model.json')
    lvls={e['id']:e['floor_z_m'] for e in data['levels']}
    basis=transform(data['basis'])
    for name in (names or cameras):
        cam=bpy.data.objects[name]
        scene.camera=cam
        scene.render.resolution_x,scene.render.resolution_y=cam['resolution_xy']
        scene.render.filepath=str(visual/f"{name}.png")
        temp=[]
        rig=None
        scene.render.engine='BLENDER_WORKBENCH'
        scene.view_settings.exposure=0.
        for o in ob:
            o.hide_render=False
        if name in {'south','north','west','east'}:
            for o in ob:
                if o['role'] in ('site','site_edge'):
                    o.hide_render=True
        if name.startswith('floor_'):
            floor=name.split('_')[1]
            for o in ob:
                parent=o['level_id']
                o.hide_render = parent not in {floor,'shell'} or 'brick_bond' in o['component_id'] or o['role']=='sign'
                if '.upward.' in o.name or '.stanchions.' in o.name:
                    o.hide_render=True
            temp=keep_section(ob,2,lvls[floor]+1.39,-1)
        if name=='section':
            for o in ob:
                if 'brick_bond' in o.name:
                    o.hide_render=True
            temp=keep_section(ob,1,10.49,1)
        if name=='section_stair':
            for o in ob:
                if 'brick_bond' in o.name or (o['level_id']=='site' and o['role']!='site'):
                    o.hide_render=True
            p=keep_section(ob,0,-8.30,1)
            q=keep_section(ob,0,-4.90,-1)
            temp=p+q
        if name in {'interior','entrance_lions','entrance_context'}:
            show_proof_room(ob,name,basis)
            rig=light_rig(scene,basis,name)
        elif name=='lab_equipment':
            scene.display.shading.show_shadows=False
            scene.display.shading.cavity_ridge_factor=1.05
            scene.display.shading.cavity_valley_factor=1.0
        else:
            scene.display.shading.show_shadows=True
            scene.display.shading.cavity_ridge_factor=1.23
            scene.display.shading.cavity_valley_factor=1.28
        bpy.ops.render.render(write_still=True)
        if rig:
            for item in tuple(rig.objects):
                lamp=item.data
                bpy.data.objects.remove(item,do_unlink=True)
                bpy.data.lights.remove(lamp)
            bpy.data.collections.remove(rig)
        for obj,original,derivative in reversed(temp):
            obj.data=original
            bpy.data.meshes.remove(derivative)
        print(f"visual wrote {name}",flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=('build','render'))
    p.add_argument("--views",nargs="*")
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['build'])
    if args.action=='build':
        build()
    else:
        render_jobs(args.views)
