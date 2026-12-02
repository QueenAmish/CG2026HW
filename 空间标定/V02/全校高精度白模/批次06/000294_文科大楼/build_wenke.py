"""Generate and render the editable white model for Liberal Arts Building 275."""

import argparse
from hashlib import file_digest
import gzip
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

from metric_geometry import Builder, MeshBuffer, materials
from wenke_architecture import SITE, floor_shell, roofs, stair_route_and_geometry, surface
from wenke_furniture import rooms_and_paths
from wenke_program import CENTRAL_CORRIDOR, NORTH_CORRIDOR, SOUTH_CORRIDOR, TRANSFORM, door_xy, world


SCENE='文科大楼 275 · 双院、讲学厅与八层交通'
SIDES=('north','south','east','west')
PAIR=('paired_274_275','paired_road')
INTERIORS={'interior','hall225_reverse','classroom223','conference307','conference310','conference401','common501',
           'hall624','hall811','stair_detail','court_east','court_west'}
REQUIRED=('north','south','east','west','exterior','wall_site','section','interior')


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def layout():
    with gzip.open(HERE/'文科大楼空间底稿.json.gz','rt',encoding='utf-8') as stream:
        return json.load(stream)


def hashfile(path):
    with path.open('rb') as stream:
        return file_digest(stream,'sha256').hexdigest()


def support_mesh(objects):
    points=[];faces=[]
    for o in objects:
        vertices=[o.matrix_world@v.co for v in o.data.vertices]
        offset=len(points)
        points.extend(vertices)
        faces.extend([i+offset for i in p.vertices] for p in o.data.polygons)
    return BVHTree.FromPolygons(points,faces)


def augment_paths(b, contacts):
    bpy.context.view_layer.update()
    tree=support_mesh([o for o in b.objects.values() if o.get('walk_role')=='support'])
    z=b.records['levels'][0]['floor_z_m']

    def foot(a,c, upper=20.20):
        wx,wy,_=b.xyz((a,c,0.0))
        hit=tree.ray_cast(Vector((wx,wy,upper)),Vector((0.,0.,-1.)),5.)[0]
        if hit is None:
            raise ValueError(f'{a},{c} 无连续地面支承')
        return (a,c,hit.z)

    west=contacts['west']
    south=contacts['south']
    b.path('WEST-WALK-APPROACH','L1',[foot(x,west[1]) for x in (-37.15,-36.72,-35.92,-35.23,-34.81,-34.17)],.20)
    b.path('SOUTH-WALK-APPROACH','L1',[foot(south[0],y) for y in (-31.80,-30.25,-28.7,-27.2,-25.81,-24.66)],.23)
    for key,direction,dist in [('court_w',-1,2.45),('court_e',1,3.75)]:
        x,y,_=contacts[key]
        points=[(CENTRAL_CORRIDOR,y,z),(x-direction*.44,y,z),(x-direction*.077,y,z)]
        points.extend(foot(x+direction*d,y) for d in (.225,.50,.96,1.55,dist))
        b.path('COURTYARD-DOOR-'+key,'L1',points,.162)


def text_as_real_mesh(b, section, value,size, at, facing, mat, level=None):
    data=bpy.data.curves.new(section,'FONT')
    fontpath=Path('C:/Windows/Fonts/msyh.ttc')
    if fontpath.exists():
        if 'Microsoft YaHei' not in bpy.data.fonts:
            ft=bpy.data.fonts.load(str(fontpath),check_existing=True)
            ft.name='Microsoft YaHei'
        data.font=bpy.data.fonts['Microsoft YaHei']
    elif not value.isascii():
        return
    data.body=value
    data.size=size
    data.align_x='CENTER'
    data.extrude=.0025
    ob=bpy.data.objects.new(section,data)
    b.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    ev=ob.evaluated_get(dg)
    mesh=ev.to_mesh()
    m=MeshBuffer()
    x,y,z=at
    if facing not in ('south','north'):
        raise ValueError(f'不支持牌面方向 {facing}')
    sign=1 if facing=='south' else -1
    m.add([(x+sign*v.co.x,y-sign*v.co.z,z+v.co.y) for v in mesh.vertices],
          [tuple(poly.vertices) for poly in mesh.polygons],mat)
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.curves.remove(data)
    if m.faces:
        b.emit(section,'可编辑的空间标识 '+value,m,'signage',('WK-MAP','WK-NUM'),'inferred_display_only',level or '')


def place_identity(b, tags, plan):
    x,y,z=tags['entrance_contacts_local_xyz']['south']
    text_as_real_mesh(b,'WK-SIGN-NAME','文科大楼',.53,(x,y-.125,z+3.08),'south','panelling')
    text_as_real_mesh(b,'WK-SIGN-NUMBER','275',.195,(x+2.73,y-.041,z+2.286),'south','frame')
    for level,rooms in plan['rooms'].items():
        for room in rooms:
            rid=room['id']
            if not rid.isnumeric():
                continue
            x,y=door_xy(room)
            h=plan['slabs'][level]['elevation_m']
            front=room['door']
            text_as_real_mesh(b,'WK-SIGN-'+rid,rid,.148,(x,y+(.023 if front=='north' else -.023),h+2.548),front,'frame',level)


def clipped_copy(obj,planes):
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    for point,normal,clear_outer in planes:
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.00001,
                              plane_co=point,plane_no=normal,clear_inner=not clear_outer,clear_outer=clear_outer)
    mesh=obj.data.copy()
    bm.to_mesh(mesh)
    bm.free()
    obj.data=mesh


def local_camera(scene, group, key, eye, target, ortho=None, lens=36.0, top=False):
    data=bpy.data.cameras.new(key)
    camera=bpy.data.objects.new(key,data)
    group.objects.link(camera)
    camera.location=world(*eye)
    data.lens=lens
    data.clip_start=.035
    data.clip_end=800
    data.type='ORTHO' if ortho else 'PERSP'
    if ortho:
        data.ortho_scale=ortho
    if top:
        u=Vector((*TRANSFORM['u'],0.));v=Vector((*TRANSFORM['v'],0.))
        camera.rotation_euler=Matrix((u,v,Vector((0.0,0.0,1.0)))).transposed().to_euler()
    else:
        direction=Vector(world(*target))-camera.location
        camera.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    return camera


def install_cameras(scene,d):
    c=bpy.data.collections.new('QA Cameras')
    scene.collection.children.link(c)
    views={
        'north':((1,113,32.51),(1,0,32.51),80.),
        'south':((1,-105,32.30),(1,0,32.30),80.),
        'east':((109,-.4,32.50),(0,-.4,32.50),56.0),
        'west':((-109,-.4,32.53),(0,-.4,32.53),56.0),
        'exterior':((-80,-93,76),(0,-1,30.9),99.),
        'north_oblique':((-37.7,88.1,64.6),(1.4,0,32.1),85.),
        'wall_site':((-16.4,-34.82,23.91),(-1.35,-22.4,20.51),None,47),
        'west_entry':((-42.7,-8.51,22.9),(-32.8,-.39,20.43),None,37),
        'roof':((1,-1,115.),(1,-1,25.),76.,35.,True),
        'section':((-67.34,-84.6,57.3),(1.,1.2,29.25),83.),
        'stair_detail':((11.05,12.68,19.87),(15.01,13.38,20.73),None,20),
        'court_west':((-14.96,5.72,19.77),(-7.77,.16,21.21),None,17),
        'court_east':((13.89,3.56,19.87),(6.54,-3.91,21.14),None,18),
        'paired_274_275':((105.,95.,88.),(35.,15.,30.),155.),
        'paired_road':((41.4,-29.85,25.16),(42.48,2.16,18.19),None,36),
    }
    rooms={r['id']:(level,r) for level,records in d['rooms'].items() for r in records}
    for name,rid in [('interior','225'),('classroom223','223'),('conference307','307'),('conference310','310'),
                     ('conference401','401'),('common501','501'),('hall624','624'),('hall811','811')]:
        level,r=rooms[rid]
        x0,y0,x1,y1=r['bounds'];z=d['slabs'][level]['elevation_m']
        if rid=='225':
            xx=door_xy(r)[0]
            views[name]=((xx+.20,y1-.68,z+2.10),((x0+x1)/2.,y0+3.02,z+1.37),None,21.)
            views['hall225_reverse']=((x0+2.56,y0+2.51,z+1.78),(x0+7.28,y1-.86,z+.98),None,23.)
        elif rid in ('624','811'):
            views[name]=((x0+1.25,y1-1.46,z+1.91),(x1-1.62,y0+2.65,z+1.13),None,26.)
        elif rid=='223':
            views[name]=((x0+2.11,y0+1.41,z+2.02),(x0+(x1-x0)*.53,y1-.85,z+1.13),None,21.)
        else:
            views[name]=((x0+1.52,y0+1.26,z+1.91),(x0+(x1-x0)*.70,y0+(y1-y0)*.68,z+1.02),None,23.)
    for level,row in d['slabs'].items():
        z=row['elevation_m']
        scale=76.0 if level in ('L1','L2') else 69.5 if level not in ('L7','L8') else 55.0
        views['floor_'+level]=((1.,-.4,z+65),(1.,-.4,z),scale,35.,True)
    for key,a in views.items():
        local_camera(scene,c,key,*a)
    scene.camera=c.objects.get('exterior')


def shading(scene,kind='exterior'):
    scene.render.engine='BLENDER_WORKBENCH'
    s=scene.display.shading
    s.light='STUDIO'
    lightfile=HERE/'neutral_white_model.sl'
    lights=bpy.context.preferences.studio_lights
    if lights.get(lightfile.name) is None:
        lights.load(str(lightfile),'STUDIO')
    s.studio_light=lightfile.name
    s.color_type='MATERIAL'
    s.background_type='WORLD';scene.world.color=(.86,.872,.854)
    s.show_cavity=True;s.cavity_type='BOTH';s.cavity_ridge_factor=.42 if kind in INTERIORS else .62
    s.cavity_valley_factor=.51 if kind in INTERIORS else .69
    s.curvature_ridge_factor=.52;s.curvature_valley_factor=.67
    s.show_shadows=False;s.show_specular_highlight=True
    s.show_object_outline=kind.startswith('floor_')
    s.object_outline_color=(.44,.455,.441)
    scene.render.film_transparent=kind in SIDES
    scene.view_settings.view_transform='Standard'
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA' if kind in SIDES else 'RGB'
    scene.display.render_aa='32'
    scene.render.resolution_x=1550
    scene.render.resolution_y=1070
    if kind in ('roof',*SIDES):
        scene.render.resolution_x=1460
        scene.render.resolution_y=900
    if kind.startswith('floor_'):
        scene.render.resolution_x=1660
        scene.render.resolution_y=1230
        s.object_outline_color=(.27,.278,.267)
        floor_tones={'floor_alt':.96,'floor':.85,'panelling':.48,'fabric':.48,'mortar':.49,'plaster':.84,
                     'stone':.62,'lining':.69,'equipment':.39,'glass_mid':.54,'glass_light':.65,'frame':.29,'iron':.36,
                     'stone_light':.82,'site':.80,'walk':.68}
        for material in bpy.data.materials:
            key=material.name.removeprefix('275 / ')
            if key in floor_tones:
                v=floor_tones[key]
                material.diffuse_color=(v,v,v,1.)


def create():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    d=layout();campus=read_json(HERE/'campus_input.json');scene=bpy.context.scene
    scene.name=SCENE
    scene.world=bpy.data.worlds.new('中性白模环境')
    scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1.0
    b=Builder(scene,campus,d,materials())
    profile={}
    floor_shell(b,d,profile)
    roofs(b,d)
    profile['stairs']=stair_route_and_geometry(b,d)
    surface(b,d,profile)
    profile['seats']=rooms_and_paths(b,d,profile['exterior_windows_by_level'])
    augment_paths(b,profile['entrance_contacts_local_xyz'])
    place_identity(b,profile,d)
    font=bpy.data.fonts.get('Microsoft YaHei')
    if font is not None:
        bpy.data.fonts.remove(font,do_unlink=True)
    install_cameras(scene,d)
    shading(scene)
    scene['crs']=campus['coordinates']['crs'];scene['vertical_datum']='EGM2008 display H0=0.0 m'
    scene['facts_status']='independent white model, CAD alignment and scene grading';scene['design_revision']=d['display_revision']
    scene['source_geom']=campus['geometry_revision'];scene['nominal_model_height_candidate_m']=campus['nominal_relative_display_height_m']
    for ob in b.objects.values():
        ob['display_geometry_revision']=d['display_revision'];ob['display_height_source']='varied tier profiles, not measured'
    for component,j in [('WK-ROOF-A8-surface',0),('WK-GRADED-SITE',2)]:
        b.control(component,j)
    b.records.update({k:campus[k] for k in ('part_id','entity_id','geometry_revision')})
    b.records.update({'scene':SCENE,'collection':'Campus_Model','display_name':'文科大楼','design_id':d['display_revision'],
                      'coordinate_reference':campus['coordinates'],'display_grading':d['site']['grade_stats'],
                      'display_surface_partition':d['site']['surface_partition'],
                      'nearby_roads':d['site']['frozen_road_ids'],'entrance_contacts_local_xyz':profile['entrance_contacts_local_xyz'],
                      'stairs':profile['stairs'],'seat_payload':profile['seats'],'frozen_neighbor_sha256':d['site']['neighbor_sha256'],
                      'plinth_plan_samples':profile['plinth_samples'],
                      'evidence_note':'八层用途和公开容量可查，绝对基底与各部高度、内部墙线需核。',
                      'physical_true_base_H_m':None,'physical_true_height_m':None})
    payload=json.dumps(b.records,ensure_ascii=False,indent=2)+'\n'
    (HERE/'model.json').write_text(payload,encoding='utf-8')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'model.blend'),compress=True)
    print('275 生成完成',len(b.objects),'components', len(b.records['rooms']), 'rooms and',len(b.records['paths']), 'path lines')


def add_274(scene, other, expected):
    if other is not None and (not other.is_file() or hashfile(other)!=expected):
        raise ValueError('274 已封存模型的哈希不匹配')
    with gzip.open(HERE/'274保存外立面复核缓存.json.gz','rt',encoding='utf-8') as stream:
        source=json.load(stream)
    if source['source_sha256']!=expected:
        raise ValueError('并排用三角面与 274 保存哈希不一致')
    neighbor=bpy.data.collections.new('诊断图 · 274 保存外墙和地面只读三角面')
    scene.collection.children.link(neighbor)
    for i,(name,row) in enumerate(source['meshes_by_material'].items()):
        mesh=bpy.data.meshes.new('274 archived / '+name)
        mesh.from_pydata(row['vertices'],[],row['faces'])
        material=bpy.data.materials.new('274 / '+name)
        material.diffuse_color=tuple(row['rgba'])
        mesh.materials.append(material)
        for polygon,smooth in zip(mesh.polygons,row['smooth'],strict=True):
            polygon.use_smooth=smooth
        ob=bpy.data.objects.new(f'274 saved group {i+1}',mesh)
        neighbor.objects.link(ob)
        ob['part_id']=source['source_part_id']
        ob['source_sha256']=expected
    print('Paired diagnostic from',len(source['source_components']),'saved 274 geometry components')
    return neighbor


def visible(obj,key,level):
    component=obj.get('component_id','')
    role=obj.get('role','')
    if key in SIDES:
        return component.startswith(('WK-EXT-','WK-ROOF-','WK-SOUTH-','WK-WEST-','WK-STEP-','WK-GRADE-PLINTH','WK-SIGN-NAME','WK-SIGN-NUMBER'))
    if key=='roof':
        return component.startswith(('WK-EXT-','WK-ROOF-','WK-GRADED-','WK-SOUTH-','WK-WEST-','WK-COURT-'))
    if level:
        if level=='L8' and role in ('stair','rail') and obj.get('model_level')=='L7':
            return True
        return obj.get('model_level')==level and role!='ceiling'
    return True


def add_floor_labels(scene,manifest,level):
    labels=bpy.data.collections.new('平面诊断 · 公开房号注记')
    scene.collection.children.link(labels)
    material=bpy.data.materials.new('打印注记墨色')
    material.diffuse_color=(.112,.118,.118,1.)
    z=next(row['floor_z_m'] for row in manifest['levels'] if row['id']==level)
    for entry in manifest['rooms']:
        if entry['level']!=level or entry['state']!='documented' or not entry['id'].isdigit():
            continue
        x0,y0,x1,y1=entry['local_limits_xy_m']
        font=bpy.data.curves.new('平面 '+entry['id'],'FONT')
        font.body=entry['id']
        font.size=.81
        font.materials.append(material)
        label=bpy.data.objects.new('公开房号 '+entry['id'],font)
        labels.objects.link(label)
        label.location=world(x0+.58,y1-.99,z+1.61)
        label.rotation_euler.z=math.atan2(TRANSFORM['u'][1],TRANSFORM['u'][0])


def refine_review_frame(camera,manifest,key):
    if key not in ('hall624','hall811'):
        return
    room=next(row for row in manifest['rooms'] if row['id']==key.removeprefix('hall'))
    z=next(row['floor_z_m'] for row in manifest['levels'] if row['id']==room['level'])
    x0,y0,x1,y1=room['local_limits_xy_m']
    if key=='hall624':
        eye=world(x0+4.1,y1-1.67,z+1.93)
        target=world(x1-1.94,y0+2.46,z+1.21)
    else:
        eye=world(x0+4.44,y1-1.33,z+2.17)
        target=world(x1-1.66,y0+2.37,z+.96)
    camera.location=eye
    camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.lens=25.0


def render(which,preview,neighbor_file):
    loaded=read_json(HERE/'model.json')
    (HERE/'visual').mkdir(exist_ok=True)
    for key in which:
        bpy.ops.wm.open_mainfile(filepath=str(HERE/'model.blend'),load_ui=False)
        scene=bpy.data.scenes[loaded['scene']]
        bpy.context.window.scene=scene
        if key not in scene.objects or scene.objects[key].type!='CAMERA':
            raise ValueError(f'不存在视角 {key}')
        scene.camera=scene.objects[key]
        refine_review_frame(scene.camera,loaded,key)
        shading(scene,key)
        scene.render.resolution_percentage=68 if preview else 100
        if key in PAIR:
            add_274(scene,neighbor_file,loaded['frozen_neighbor_sha256'])
        current=key.removeprefix('floor_') if key.startswith('floor_') else None
        models=bpy.data.collections['Campus_Model']
        for o in list(models.all_objects):
            if o is None:
                continue
            o.hide_render=not visible(o,key,current)
            if o.type!='MESH' or o.hide_render:
                continue
            if current and o.get('role') in ('wall','partition','stair_enclosure','frame','opening','door','glazing','facade_detail','signage'):
                z=next(v['floor_z_m'] for v in loaded['levels'] if v['id']==current)
                clipped_copy(o,[(Vector((0,0,z+1.40)),Vector((0,0,1)),True)])
            elif key=='section':
                p=Vector(world(0.,-15.10,0.))
                n=Vector((*TRANSFORM['v'],0.))
                clipped_copy(o,[(p,n,False)])
        if current:
            add_floor_labels(scene,loaded,current)
        scene.render.filepath=str(HERE/'visual'/(key+'.png'))
        bpy.ops.render.render(write_still=True)
        print('Saved verified source view',key)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('build','render'))
    cli.add_argument('--views',nargs='*')
    cli.add_argument('--preview',action='store_true')
    cli.add_argument('--neighbor',type=Path)
    args=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.action=='build':
        create()
    else:
        defaults=[*REQUIRED,'roof','north_oblique','west_entry','hall225_reverse','classroom223','conference307',
                  'conference310','conference401','common501','hall624','hall811','stair_detail','court_west','court_east',
                  *(f'floor_L{i}' for i in range(1,9))]
        render(args.views or defaults,args.preview,args.neighbor)


if __name__=='__main__':
    main()
