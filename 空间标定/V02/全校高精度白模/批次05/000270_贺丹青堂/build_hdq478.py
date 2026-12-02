"""Build the editable 478 white model and derive diagnostics from its saved geometry."""
from __future__ import annotations

import argparse
from collections import deque
from hashlib import file_digest
import gzip
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

DIR=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(DIR))

from hdq_dimensions import (FRAME,HALL,L1,LEVELS,ROOFS,SHELL,SITE_Y,STAIRS,STAIR_Y_START,STUDY,U,V,
                            to_world,to_local)
from metric_geometry import Builder,MeshBuffer,materials
from hdq_shell import exterior,follow_grade,roof,slab
from hdq_rooms import arrange_general,beam_ceiling,interior_partitions,plates,register_rooms,stair
from hdq_auditorium import auditorium,meeting_103

UP=Vector((0,0,1))


def json_read(name):
    return json.loads((DIR/name).read_text(encoding='utf-8'))


def gz_read(name):
    with gzip.open(DIR/name,'rt',encoding='utf-8') as f:
        return json.load(f)


def world(point):
    return Vector((*to_world(point[0],point[1]),point[2]))


def local(point):
    return (*to_local(point[0],point[1]),point[2])


def tree(objects):
    coords,faces=[],[]
    for obj in objects:
        offset=len(coords)
        coords.extend(obj.matrix_world@v.co for v in obj.data.vertices)
        faces.extend(tuple(offset+k for k in p.vertices) for p in obj.data.polygons)
    if not faces:
        raise ValueError('No model geometry for spatial check')
    return BVHTree.FromPolygons(coords,faces)


def free_segment(obst,a,b,width=.156):
    diff=b-a
    if diff.length<1.e-7:
        return True
    vector=diff.normalized()
    shoulder=Vector((-vector.y,vector.x,0))
    if shoulder.length:
        shoulder.normalize()
    for h in (.64,1.48):
        for side in (0.,width,-width):
            if obst.ray_cast(a+UP*h+shoulder*side,vector,diff.length)[0] is not None:
                return False
    return True


def ground_at(geometry,x,y):
    hit=geometry.ray_cast(world((x,y,16.945)),-UP,4.5)[0]
    return None if hit is None else hit.z


def polygon_mesh(builder,inputs):
    data=inputs['site']
    m=MeshBuffer()
    m.vertices.extend(tuple(v) for v in data['vertices'])
    m.faces.extend(tuple(f) for f in data['faces'])
    m.colors.extend(data['materials'])
    m.smooths.extend(True for _ in data['faces'])
    builder.emit('SITE-478-OWNED','独立负责地表、入口窄坡与东侧通路',m,'site',('HDQ-02','HDQ-03','HDQ-05'),
                 'photo_estimated',walk='support',group='478 独立地面')


def context_475(scene,all_materials):
    data=gz_read('邻475保存场地与底板读回.json.gz')
    context=bpy.data.collections.new('475 既有地面与坡道 · 独立对照')
    scene.collection.children.link(context)
    for key in ('COURTYARD-DISPLAY','ENTRY-RAMP'):
        origin=data['components'][key]
        remap={}
        pts=[]
        triangles=[]
        for f in origin['triangles']:
            coords=[origin['vertices_xyz_v01'][i] for i in f]
            if max(t[1] for t in coords)<-395.10:
                continue
            faces=[]
            for index,p in zip(f,coords,strict=True):
                if index not in remap:
                    remap[index]=len(pts)
                    pts.append(p)
                faces.append(remap[index])
            triangles.append(faces)
        mesh=bpy.data.meshes.new(key+' 475 原地面')
        mesh.from_pydata(pts,[],triangles)
        mesh.materials.append(all_materials['edge'] if key=='COURTYARD-DISPLAY' else all_materials['lining'])
        obj=bpy.data.objects.new(key+'（来自475，仅在独立场景对照）',mesh)
        obj['neighbor_saved_scene_sha256']=data['source_scene_sha256']
        obj['reference_context']=True
        context.objects.link(obj)
    return context.name


def site_approaches(builder,data,items,ground):
    d=data['site']['entrance']
    start=d['stair_source_road_u'];end=items['apron_start'][0]
    v=SITE_Y
    outside=[]
    for i in range(28):
        x=start+(end-start)*i/27.
        z=ground_at(ground,x,v)
        if z is None:
            raise ValueError('Exterior path has missing terrain')
        outside.append((x,v,z))
    inside=items['threshold'][0]-.96
    points=[*outside,*items['stair_treads'],tuple(items['stair_top']),tuple(items['threshold']),(inside,v,L1)]
    builder.path('FROM-EAST-ROAD-STEPS','L1',points,.233)
    low,high,y,az=items['ramp_body']
    sloped=[(high+(low-high)*i/28,y,az+(L1-az)*i/28) for i in range(29)]
    x=d['entrance_wall_u']+.215
    sloped.extend([(x,y,L1),(x,SITE_Y,L1),(inside,SITE_Y,L1)])
    builder.path('FROM-EAST-ACCESS-RAMP','L1',sloped,.165)
    return points[-1]


def geometry_floor_routes(builder,support,obstacles,headroom,scene_inputs,ground_arrival):
    polygon=scene_inputs['shell']
    checks=[]
    order=list(LEVELS)
    for index,lev in enumerate(order):
        z=LEVELS[lev]
        parts=polygon['ground' if index==0 else 'a6']
        xmin=min(p[0] for p in parts)+.305;xmax=max(p[0] for p in parts)-.305
        ymin=min(p[1] for p in parts)+.305;ymax=max(p[1] for p in parts)-.305
        h=.265
        uv0=ground_arrival if index==0 else (STAIRS['east'][1],STAIR_Y_START+.274,z)
        origin=world(uv0)
        grid={}
        for ix in range(1+int((xmax-xmin)/h)):
            x=xmin+h*ix
            for iy in range(1+int((ymax-ymin)/h)):
                y=ymin+h*iy
                in_hall=lev=='L1' and HALL[0]+.20<=x<=HALL[2]-.19 and HALL[1]+.13<=y<=HALL[3]-.13
                p=world((x,y,z))
                foot=support.ray_cast(p+UP*.071,-UP,.92 if in_hall else .161)[0]
                if foot is None or (not in_hall and abs(foot.z-z)>.028):
                    continue
                at=(x,y,foot.z)
                loc=world(at)
                if headroom.ray_cast(loc+UP*.038,UP,1.752)[0] is not None:
                    continue
                if not all(free_segment(obstacles,loc-Vec*.090,loc+Vec*.090,.136)
                       for Vec in (Vector((*U,0)),Vector((*V,0)))):
                    continue
                grid[(ix,iy)]=(at,loc)
        seed=None
        for c in sorted(grid,key=lambda k:(grid[k][1]-origin).length):
            d=(grid[c][1]-origin).length
            if d>.80:break
            if free_segment(obstacles,origin,grid[c][1]):
                seed=c
                break
        if seed is None:
            raise RuntimeError('Could not enter the valid floor grid on '+lev)
        parents={seed:None}
        todo=deque([seed])
        while todo:
            p=todo.popleft()
            a=grid[p][1]
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                k=(p[0]+dx,p[1]+dy)
                if k not in grid or k in parents:
                    continue
                b=grid[k][1]
                if abs(a.z-b.z)>.20 or not free_segment(obstacles,a,b):
                    continue
                parents[k]=p
                todo.append(k)
        for room in [m for m in builder.records['rooms'] if m['level']==lev]:
            rid=room['id'];a,b,c,d=room['local_limits_xy_m']
            t=(a+c)*.5,(b+d)*.5
            candidates=[p for p in parents if a+.065<=grid[p][0][0]<=c-.061 and b+.066<=grid[p][0][1]<=d-.061]
            if not candidates:
                checks.append({'room_id':rid,'level':lev,'verified':False,'floor_cells_reached':len(parents)})
                continue
            chosen=min(candidates,key=lambda p:math.hypot(grid[p][0][0]-t[0],grid[p][0][1]-t[1]))
            dest=chosen
            path=[]
            while dest is not None:
                path.append(grid[dest][0])
                dest=parents[dest]
            path=[uv0,*reversed(path)]
            builder.path('WALK-'+rid,lev,path,.154)
            checks.append({'room_id':rid,'level':lev,'verified':True,'floor_cells_reached':len(parents),
                           'footprint_target_uvz':path[-1],'stations':len(path)})
        # Close the graph-to-stair gap by proving both arrivals and both departures.
        for side,lanes in STAIRS.items():
            for j,lane in enumerate(lanes):
                exit_point=world((lane,STAIR_Y_START+(.274 if j else .254),z))
                matching=[p for p in parents if (grid[p][1]-exit_point).length<.697 and free_segment(obstacles,grid[p][1],exit_point,.144)]
                if not matching:
                    checks.append({'room_id':f'{lev}-{side}-stair-{j}','level':lev,'verified':False})
                    continue
                n=min(matching,key=lambda p:(grid[p][1]-exit_point).length)
                path=[]
                while n is not None:
                    path.append(grid[n][0])
                    n=parents[n]
                builder.path(f'JOIN-{lev}-{side}-{j}',lev,[uv0,*reversed(path),local(exit_point)],.141)
    return checks


def setup(scene):
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1.
    scene.render.engine='BLENDER_WORKBENCH'
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.display.render_aa='16'
    d=scene.display.shading
    d.light='STUDIO';d.studio_light='paint.sl';d.color_type='MATERIAL';d.show_shadows=True
    d.show_cavity=True;d.cavity_type='BOTH';d.shadow_intensity=.315
    d.background_type='WORLD'
    d.curvature_ridge_factor=1.15;d.curvature_valley_factor=1.13
    d.cavity_ridge_factor=1.12;d.cavity_valley_factor=1.09
    if scene.world is None:
        scene.world=bpy.data.worlds.new('贺丹青堂 审图白光')
    scene.world.color=(.877,.886,.898)
    scene.view_settings.view_transform='Standard'


def camera(scene,name,eye,target,scale=None,lens=38):
    settings=bpy.data.cameras.new(name)
    obj=bpy.data.objects.new(name,settings)
    scene.collection.objects.link(obj)
    obj.location=world(eye)
    obj.rotation_euler=(world(target)-obj.location).to_track_quat('-Z','Y').to_euler()
    settings.clip_start=.090
    settings.clip_end=215.
    settings.lens=lens
    if scale:
        settings.type='ORTHO';settings.ortho_scale=scale
    return obj


def cameras():
    return {
        'south':((-.9,-61.,25.3),(-1.1,0.,25.3),54.,43.),
        'east':((67.,.25,25.52),(0.,.25,25.52),48.,43.),
        'north':((-.9,62.,25.3),(-1.1,0.,25.3),54.,43.),
        'west':((-65.,-.4,24.8),(0.,-.4,24.8),48.,43.),
        'exterior':((44.5,-37.2,32.54),(-1.78,.15,25.02),None,36.),
        'opposite_corner':((-41.7,41.75,33.07),(-1.84,3.02,26.15),None,47.),
        'east_entry':((21.75,-13.31,20.55),(10.59,-9.15,19.57),None,30.),
        'wall_site':((19.64,-15.44,18.72),(10.77,-8.95,16.79),None,37.),
        'sibling_gap':((24.46,-25.04,24.11),(8.42,-15.88,19.65),None,32.),
        'ramp_and_entry':((24.56,.56,19.72),(13.49,-6.50,17.91),None,35.),
        'round_glazing':((23.71,-7.50,28.60),(15.65,1.11,27.64),None,34.),
        'roof':((-.31,.55,76.47),(-.28,.57,27.7),50.0,45.),
        'roof_oblique':((31.6,-21.2,45.72),(-1.98,2.26,31.31),None,46.),
        'plaque':((17.71,-13.17,20.84),(10.99,-13.20,20.71),4.30,53.),
        'foyer':((9.78,-9.40,L1+1.66),(6.87,-4.07,L1+.96),None,23.),
        'interior':((4.38,-8.95,L1+1.69),(-17.23,-9.24,18.34),None,36.),
        'hall_reverse':((-15.55,-8.81,17.72),(1.62,-9.22,17.79),None,29.),
        'podium':((-13.89,-12.34,17.67),(-16.46,-13.18,16.89),None,49.),
        'acoustic_ceiling':((-7.94,-9.97,L1+1.88),(-9.18,-8.13,21.62),None,22.),
        'meeting_103':((1.64,8.62,L1+1.58),(1.62,13.28,L1+1.071),None,23.),
        'interior_stair':((13.33,6.61,LEVELS['L3']+1.58),(13.31,2.48,LEVELS['L3']+.90),None,29.),
        'upper_2':((.98,8.70,LEVELS['L2']+1.65),(-.62,12.20,LEVELS['L2']+1.01),None,26.),
        'upper_3':((.88,8.65,LEVELS['L3']+1.62),(-.31,12.31,LEVELS['L3']+1.00),None,25.),
        'upper_4':((8.16,8.69,LEVELS['L4']+1.65),(6.88,12.21,LEVELS['L4']+.99),None,26.),
        'upper_5':((-1.17,8.64,LEVELS['L5']+1.63),(-.05,12.28,LEVELS['L5']+1.03),None,25.),
        'upper_6':((8.11,8.74,LEVELS['L6']+1.67),(6.85,12.25,LEVELS['L6']+.95),None,27.),
    }


def create():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.name=SHELL
    setup(s)
    mat=materials()
    inputs=gz_read('贺丹青堂可复现网格底稿.json.gz')
    campus=json_read('campus_input.json')
    b=Builder(s,campus,{'transformation':FRAME},mat)
    b.records['levels']=[{'id':lv,'floor_z_m':z,'state':'inferred','existence_documented':True} for lv,z in LEVELS.items()]
    register_rooms(b)
    polygon_mesh(b,inputs)
    b.save_context_name=context_475(s,mat)
    ground=tree([b.objects['SITE-478-OWNED']])
    exterior_details=exterior(b,inputs)
    roof(b,inputs)
    plates(b,inputs)
    doorway_rules=interior_partitions(b)
    lifts=stair(b)
    hall=auditorium(b,inputs)
    meeting=meeting_103(b)
    arrange_general(b)
    beam_ceiling(b)
    approach=follow_grade(b,inputs['site'],lambda x,y:ground_at(ground,x,y))
    origin=site_approaches(b,inputs,approach,ground)
    bpy.context.view_layer.update()
    support=tree([o for o in b.objects.values() if o.get('walk_role') in ('support','both')])
    obstacles=tree([o for o in b.objects.values() if o.get('walk_role') in ('obstacle','both')])
    overhead=tree([o for k,o in b.objects.items() if o.get('role') in ('ceiling','floor','stair') or k.startswith(('PARTITION','LIFT'))])
    available=geometry_floor_routes(b,support,obstacles,overhead,inputs,origin)
    b.records['site_contacts']=[]
    entry=inputs['site']['entrance']['entrance_wall_u']
    for name,x,y in (('north-west',-21.77,14.52),('north-east',17.22,15.21),('west-edge',-21.97,7.58),
            ('south-west',-20.51,-17.10),('east-corner',17.86,8.18),('main-road',inputs['site']['entrance']['stair_source_road_u'],SITE_Y),
            ('east-stair-toe',inputs['site']['entrance']['stair_toe_u']+.075,SITE_Y)):
        hit=ground_at(ground,x,y)
        if hit is not None:
            b.records['site_contacts'].append({'id':name,'xyz':list(world((x,y,hit)))})
    b.records['site_contacts'].append({'id':'entry-threshold','xyz':list(world((entry+.15,SITE_Y,L1)))})
    for key,index in (('SITE-478-OWNED',0),('PLATE-L2',1),('PLATE-L1',0),('ROOF-A6',1),('ENTRY-THREE-STEPS',4),('101-LECTERN',2)):
        b.control(key,index)
    b.records.update({k:campus[k] for k in ('part_id','entity_id','geometry_revision')})
    b.records.update({'scene':SHELL,'collection':'Campus_Model','display_geometry_revision':STUDY['working_display_revision'],
                      'true_base_H_m':None,'true_height_m':None,'altitude_display_state':'inferred','context_reference_collection':b.save_context_name,
                      'auditorium_101':hall,'meeting_103':{'seats':meeting},'exterior_details':exterior_details,'site_approach':approach,
                      'partitions':doorway_rules,'stair_links':lifts,'room_routing':available,'local_display_grading':inputs['site']['works'],'owned_terrain_topology':inputs['site']['topology'],
                      'working_outline_sizes_m2':inputs['shell']['xy_areas_m2'],'direct_neighbour_475_sha256':STUDY['related_475_source_sha256'],
                      'seam_source_state':'owned outside 475 actual mesh; nearby original ground retained as read-only separate context',
                      'area_projection_method':'2022 source with prior local registration, north wing arcs smoothed only, lower shared gap adjusted'})
    for key,v in cameras().items():
        camera(s,key,*v)
    s.camera=bpy.data.objects['exterior']
    s['part_id']=campus['part_id']
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(DIR/'model.blend'))
    (DIR/'model.json').write_text(json.dumps(b.records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'components':len(b.objects),'rooms':len(b.records['rooms']),'routes':len(b.records['paths']),
        'failed_rooms':[m for m in available if not m['verified']],'seats':len(hall['seats']), 'conference_seats':len(meeting)},ensure_ascii=False))


def slice_mesh(obj,name,planes):
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    cap=obj.get('role') in {'wall','wall_base','floor','stair','roof','ceiling'}
    mats=list(obj.data.materials)
    if cap:
        mats.append(bpy.data.materials['BS / frame'])
    for point,normal in planes:
        elements=[*bm.verts,*bm.edges,*bm.faces]
        if not elements:break
        cut=bmesh.ops.bisect_plane(bm,geom=elements,dist=.00043,plane_co=point,plane_no=normal,clear_outer=True)
        if cap:
            cut_edges=[a for a in cut['geom_cut'] if isinstance(a,bmesh.types.BMEdge) and a.is_valid and a.is_boundary]
            if cut_edges:
                for face in bmesh.ops.holes_fill(bm,edges=cut_edges,sides=0)['faces']:
                    face.material_index=len(mats)-1
    if not bm.faces:
        bm.free()
        return None
    mesh=bpy.data.meshes.new(name+' / '+obj.name)
    for mat in mats:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    return bpy.data.objects.new(mesh.name,mesh)


def section_view(name):
    special=bpy.data.scenes.new('保留几何剖面 '+name)
    setup(special)
    items=[o for o in bpy.data.collections['Campus_Model'].all_objects if o is not None and o.type=='MESH']
    if name.startswith('floor_'):
        lev=name.split('_',1)[1]
        z=LEVELS[lev]
        special.display.shading.show_shadows=False
        special.display.shading.cavity_type='WORLD'
        for ob in items:
            group=ob.get('component_group')
            if group in {'478 独立地面','高低屋顶','外立面设备','窗玻璃','东入口地面','东入口玻璃与雨篷','东入口匾额'}:
                continue
            if ob.get('model_level')!=lev:
                continue
            sch=-1.025 if lev=='L1' else -.212
            high=z+1.24
            lower=z+sch
            vals=[v.co.z for v in ob.data.vertices]
            if min(vals)>high or max(vals)<lower:
                continue
            child=ob if min(vals)>=lower and max(vals)<=high else slice_mesh(ob,name,[((0,0,high),(0,0,1)),((0,0,lower),(0,0,-1))])
            if child:
                special.collection.objects.link(child)
        target=(0.,0.25,z) if lev=='L1' else (0.,6.43,z)
        special.camera=camera(special,name,(target[0],target[1],z+46.),target,51.50 if lev=='L1' else 46.8,54)
        special.camera.rotation_euler=Matrix((Vector((*U,0)),Vector((*V,0)),UP)).transposed().to_euler()
    else:
        ground_plan=name=='section'
        origin=world((-2.046,0.,22.0)) if ground_plan else world((0.,-9.04,18.0))
        vector=Vector((*U,0)) if ground_plan else Vector((-V[0],-V[1],0))
        for ob in items:
            if ob.get('component_group') in {'478 独立地面','窗玻璃','外立面设备'}:
                continue
            positions=[(v.co-origin).dot(vector) for v in ob.data.vertices]
            if min(positions)>.0002:
                continue
            child=ob if max(positions)<-.0002 else slice_mesh(ob,name,[(origin,vector)])
            if child:
                special.collection.objects.link(child)
        special.camera=camera(special,name,(51.8,-16.04,37.47),(-5.61,1.18,24.76),48.,44.) if ground_plan else camera(
                                    special,name,(-1.15,-60.5,30.02),(-2.06,-3.48,24.08),55.6,44.)
    return special


def grade_mask(scene,name,site_surface):
    x_axis=name in ('west','east')
    s=-1 if name in ('west','south') else 1
    coords=[]
    faces=[]
    for i in range(301):
        t=-28.+56*i/300
        aim=(-21.0 if s<0 else 17.08) if x_axis else (-16.88 if s<0 else 15.41)
        a,b=(aim,t) if x_axis else (t,aim)
        z=ground_at(site_surface,a,b)
        z=15.54 if z is None else z
        q=s*(40.5 if x_axis else 31.4)
        m,n=(q,t) if x_axis else (t,q)
        coords.extend((world((m,n,z-.025)),world((m,n,8.))))
        k=2*i
        if i:faces.append((k-2,k,k+1,k-1))
    mesh=bpy.data.meshes.new('投影地坪约束')
    mesh.from_pydata(coords,[],faces)
    mesh.materials.append(bpy.data.materials['BS / plaster'])
    obj=bpy.data.objects.new(mesh.name,mesh)
    scene.collection.objects.link(obj)
    return obj



def install_neighbor_for_diagnostic(scene):
    cache=gz_read('475邻界三维碰撞参考.json.gz')
    path=DIR.parents[1]/cache['relative_reference_path']
    if path.is_file():
        with path.open('rb') as original:
            fingerprint=file_digest(original,'sha256').hexdigest()
        if fingerprint==cache['source_scene_sha256']:
            with bpy.data.libraries.load(str(path),link=False) as (contents,requested):
                if 'Campus_Model' in contents.collections:
                    requested.collections=['Campus_Model']
            if requested.collections:
                collection=requested.collections[0]
                scene.collection.children.link(collection)
                return collection,True
    collection=bpy.data.collections.new('邻栋 475 外皮 · 缓存切片仅供诊断')
    scene.collection.children.link(collection)
    for key,part in cache['components'].items():
        m=bpy.data.meshes.new(key+' old exterior')
        m.from_pydata(part['world_xyz'],[],part['faces'])
        m.materials.append(bpy.data.materials['BS / edge' if part['role']=='roof' else 'BS / plaster'])
        ob=bpy.data.objects.new(m.name,m)
        collection.objects.link(ob)
    return collection,False


def frame_pair(camera_object, own, neighbour, image_aspect=1300/900):
    basis=camera_object.rotation_euler.to_matrix()
    right=basis@Vector((1,0,0))
    up=basis@Vector((0,1,0))
    items=[o for o in list(own)+list(neighbour) if o is not None and o.type=='MESH' and o.get('role') not in ('site','site_detail')]
    coordinates=[o.matrix_world@Vector(p) for o in items for p in o.bound_box]
    horizontal=[p.dot(right) for p in coordinates]
    vertical=[p.dot(up) for p in coordinates]
    center_h=(min(horizontal)+max(horizontal))*.5
    center_v=(min(vertical)+max(vertical))*.5
    camera_object.location+=right*(center_h-camera_object.location.dot(right))+up*(center_v-camera_object.location.dot(up))
    width=max(horizontal)-min(horizontal)
    length=max(vertical)-min(vertical)
    camera_object.data.ortho_scale=max(width*1.14+3.0,(length*1.13+3.0)*image_aspect)

def render(which):
    bpy.ops.wm.open_mainfile(filepath=str(DIR/'model.blend'),load_ui=False)
    s=bpy.data.scenes[SHELL]
    result=DIR/'visual'
    result.mkdir(exist_ok=True)
    previews=which or [*cameras(),'neighbor_narrow_clearance','section','section_hall',*('floor_'+level for level in LEVELS)]
    context=bpy.data.collections[json_read('model.json')['context_reference_collection']]
    named={o.get('component_id'):o for o in bpy.data.collections['Campus_Model'].all_objects if o is not None}
    ground=tree([named['SITE-478-OWNED'],*list(context.objects)])
    pure={'north','south','east','west'}
    for label in previews:
        cut=label.startswith('floor_') or label.startswith('section')
        scene=section_view(label) if cut else s
        bpy.context.window.scene=scene
        saves=[]
        mask=None
        old_hide=context.hide_render
        neighbour=None
        temporary_camera=None
        old_light=scene.display.shading.light
        if label in ('sibling_gap','neighbor_narrow_clearance'):
            neighbour,full_reference=install_neighbor_for_diagnostic(scene)
            context.hide_render=full_reference
        if label in ('interior','hall_reverse','acoustic_ceiling','meeting_103'):
            scene.display.shading.light='FLAT'
        if not cut:
            if label=='neighbor_narrow_clearance':
                measured=json_read('邻缝保存面侧向测距.json')['smallest_cross_skin_measurement']
                x,y,_=local(measured['mid_v01'])
                temporary_camera=camera(scene,label,(x+4.32,y+.086,17.23),(x,y,16.91),None,19.)
                scene.camera=temporary_camera
            elif label=='sibling_gap':
                temporary_camera=camera(scene,label,(73.5,-71.2,78.4),(-6.24,-23.72,23.52),84.0,40.)
                bpy.context.view_layer.update()
                frame_pair(temporary_camera,named.values(),neighbour.all_objects)
                scene.camera=temporary_camera
            else:
                scene.camera=bpy.data.objects[label]
            if label in pure or label=='roof':
                context.hide_render=True
                obj=named['SITE-478-OWNED']
                saves.append((obj,obj.hide_render))
                obj.hide_render=True
            if label in pure:
                mask=grade_mask(scene,label,ground)
            if label in ('foyer','interior','hall_reverse','podium','acoustic_ceiling') or label.startswith('upper_') or label=='meeting_103':
                # Diagnostic glass hide reveals interiors while retaining all modeled apertures and frames.
                for obj in list(named.values()):
                    if obj.get('component_group')=='窗玻璃':
                        saves.append((obj,obj.hide_render))
                        obj.hide_render=True
        scene.render.resolution_x,scene.render.resolution_y=(1460,1007) if label in ('exterior','interior','plaque','section','section_hall') else (1300,900)
        scene.render.filepath=str(result/(label+'.png'))
        try:
            bpy.ops.render.render(write_still=True,scene=scene.name)
        finally:
            for obj,state in saves:
                obj.hide_render=state
            context.hide_render=old_hide
            scene.display.shading.light=old_light
            if neighbour is not None:
                scene.collection.children.unlink(neighbour)
            if temporary_camera is not None:
                settings=temporary_camera.data
                bpy.data.objects.remove(temporary_camera,do_unlink=True)
                bpy.data.cameras.remove(settings)
            if mask:
                mesh=mask.data
                bpy.data.objects.remove(mask,do_unlink=True)
                bpy.data.meshes.remove(mesh)
        if cut:
            bpy.context.window.scene=s
            bpy.data.scenes.remove(scene)
        print('RENDER 478',label,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('operation',choices=('build','render'))
    p.add_argument('--views',nargs='*')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.operation=='build':
        create()
    else:
        render(args.views)


if __name__=='__main__':
    main()
