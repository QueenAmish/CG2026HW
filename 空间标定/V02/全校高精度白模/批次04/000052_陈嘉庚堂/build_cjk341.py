"""Build and read back the editable Chen Jiageng Hall white model with diagnostic views."""
from __future__ import annotations

import argparse
from collections import deque
import gzip
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DIR=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(DIR))
from cjk_dimensions import B1, L1, L2, LEVELS, HALF_LENGTH, HALF_WIDTH, FRAME, U, V, SHELL, STUDY, ROOF_ELEVATIONS, FLOOR_OUTLINES, to_world, to_local
from metric_geometry import Builder, materials
from cjk_shell import add_roofs, plaque_and_site, shell, stair_pair, street_lamp
from cjk_interiors import HISTORIC, floor_slabs, furniture, history, interiors, stair


UP=Vector((0,0,1))


def read(name):
    return json.loads((DIR/name).read_text(encoding='utf-8'))


def world(p):
    return Vector((*to_world(p[0],p[1]),p[2]))


def local(point):
    return (*to_local(point[0],point[1]),point[2])


def setup(scene):
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1.
    scene.render.engine='BLENDER_WORKBENCH'
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.resolution_percentage=100
    scene.display.render_aa='16'
    d=scene.display.shading
    d.light='STUDIO'
    d.studio_light='paint.sl'
    d.color_type='MATERIAL'
    d.show_shadows=True
    d.shadow_intensity=.326
    d.show_cavity=True
    d.cavity_type='BOTH'
    d.curvature_ridge_factor=1.10
    d.curvature_valley_factor=1.14
    d.cavity_ridge_factor=1.19
    d.cavity_valley_factor=1.14
    d.background_type='WORLD'
    if scene.world is None:
        scene.world=bpy.data.worlds.new('341 中性审图光')
    scene.world.color=(.855,.865,.874)
    scene.view_settings.view_transform='Standard'


def tree(objects):
    coords, polys=[],[]
    for ob in objects:
        offset=len(coords)
        m=ob.data
        coords.extend(ob.matrix_world@v.co for v in m.vertices)
        polys.extend(tuple(offset+i for i in f.vertices) for f in m.polygons)
    if not polys:
        raise ValueError('Missing retained mesh layer')
    return BVHTree.FromPolygons(coords,polys)


def support_z(support,q):
    hit=support.ray_cast(world(q)+UP*.078,-UP,.245)[0]
    return None if hit is None else hit.z


def cleared(obstacles,a,b,r):
    diff=b-a
    if diff.length<1.e-7:
        return True
    tangent=diff.normalized()
    shoulder=Vector((-tangent.y,tangent.x,0))
    if shoulder.length:
        shoulder.normalize()
    for height in (.64,1.48):
        for offset in (0.,-r,r):
            start=a+UP*height+shoulder*offset
            if obstacles.ray_cast(start,tangent,diff.length)[0] is not None:
                return False
    return True


def floor_routes(builder,support,obstacles,overhead):
    results=[]
    for lev,z in LEVELS.items():
        x0,y0,x1,y1=FLOOR_OUTLINES[lev]
        spacing=.193
        margin=.38
        limit=(math.floor((x1-x0-margin*2)/spacing),math.floor((y1-y0-margin*2)/spacing))
        candidate=(4.24,2.074) if lev=='B1' else (-7.45,0) if lev=='L1' else (4.22,3.114)
        starter=world((*candidate,z))
        room_list=[room for room in builder.records['rooms'] if room['level']==lev]
        positions={}
        for ix in range(limit[0]+1):
            for iy in range(limit[1]+1):
                x=x0+margin+ix*spacing
                y=y0+margin+iy*spacing
                gz=support_z(support,(x,y,z))
                if gz is None or abs(gz-z)>.022:
                    continue
                point=world((x,y,z))
                if overhead.ray_cast(point+UP*.044,UP,1.743)[0] is not None:
                    continue
                intersects=False
                for direction in (Vector((*U,0)),Vector((*V,0))):
                    if not cleared(obstacles,point-direction*.083,point+direction*.083,.147):
                        intersects=True
                        break
                if not intersects:
                    positions[(ix,iy)]=(x,y,point)
        for i,row in sorted(positions.items(),key=lambda a:(a[1][2]-starter).length):
            if (row[2]-starter).length>.75:
                raise ValueError(f'Could not start {lev} room-route graph at its stair or entrance')
            if cleared(obstacles,starter,row[2],.142):
                seed=i
                break
        else:
            raise ValueError('Could not find a geometric route seed')
        visited={seed:None}
        tail=deque([seed])
        for i in range(1_000_000):
            if not tail:
                break
            n=tail.popleft()
            p=positions[n][2]
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                node=(n[0]+dx,n[1]+dy)
                if node in positions and node not in visited:
                    q=positions[node][2]
                    if cleared(obstacles,p,q,.142):
                        visited[node]=n
                        tail.append(node)
        for room in room_list:
            rid=room['id']
            rx0,ry0,rx1,ry1=room['local_limits_xy_m']
            if 'STAIR' in rid:
                rx0=min(rx0,4.14)
            points=[n for n in visited if rx0+.068<=positions[n][0]<=rx1-.068 and ry0+.068<=positions[n][1]<=ry1-.068]
            if not points:
                results.append({'id':rid,'reached':False,'floor_cells_reached':len(visited)})
                continue
            mid=Vector(((rx0+rx1)*.5,(ry0+ry1)*.5))
            hit=min(points,key=lambda n:(Vector(positions[n][:2])-mid).length)
            target=hit
            path=[]
            while target is not None:
                path.append([*positions[target][:2],z])
                target=visited[target]
            path=list(reversed(path))
            path.insert(0,[*candidate,z])
            if len(path)>=2:
                builder.path('WALK-'+rid,lev,path,width=.142)
            results.append({'id':rid,'reached':True,'floor_cells_reached':len(visited),'sample_count':len(path),'target_local':path[-1]})
    return results


def camera(scene,name,pos,focus,ortho=None,lens=36):
    optics=bpy.data.cameras.new(name)
    ob=bpy.data.objects.new(name,optics)
    scene.collection.objects.link(ob)
    ob.location=world(pos)
    ob.rotation_euler=(world(focus)-ob.location).to_track_quat('-Z','Y').to_euler()
    optics.clip_start=.086
    optics.clip_end=110.
    if ortho:
        optics.type='ORTHO';optics.ortho_scale=ortho
    else:
        optics.lens=lens
    return ob


def view_specs():
    return {
        'west':((-28.,0,22.15),(0,0,22.15),19.,43.),
        'east':((28.,0,22.0),(0,0,22.0),19.,43.),
        'south':((0,-32,22.15),(0,0,22.15),24.,43.),
        'north':((0,32,22.15),(0,0,22.15),24.,43.),
        'exterior':((-25.4,-17.8,25.85),(-1.8,-.42,21.60),None,40.),
        'opposite_corner':((19.9,18.7,24.30),(1.0,.70,21.60),None,43.),
        'wall_site':((-14.36,-8.06,19.92),(-8.89,-2.95,19.26),None,33.),
        'entry':((-16.68,6.13,21.24),(-9.44,0.15,19.96),None,43.),
        'entry_secondary':((-14.75,-6.28,20.84),(-9.84,-.61,19.54),None,39.),
        'entry_from_inside':((-7.02,0.0,L1+1.49),(-11.43,0.0,L1+.87),None,25.),
        'eave_joint':((-11.47,-7.89,24.27),(-6.92,-3.66,23.76),None,50.),
        'roof':((-3.24,-.01,53.3),(-3.22,.01,22.3),22.4,44.),
        'roof_oblique':((-18.60,-12.1,35.36),(-1.88,.33,25.37),None,46.),
        'plaque':((-14.04,.03,L1-.442),(-11.55,.03,L1-.482),2.56,54.),
        'interior':((-4.76,-.24,L1+1.46),(3.51,-1.84,L1+.94),None,25.),
        'historical_furniture':((-4.76,-.24,L1+1.48),(3.49,-.96,L1+.90),None,24.),
        'reading':((-6.60,2.20,L1+1.55),(-7.19,4.38,L1+1.03),None,25.),
        'basement':((-4.63,.53,B1+1.57),(-4.60,3.91,B1+.90),None,28.),
        'instrument':((-4.58,2.15,B1+1.47),(-4.24,3.85,B1+.92),None,51.),
        'upper_office':((-5.03,.57,L2+1.56),(-5.10,-2.13,L2+.98),None,25.),
        'upper_data':((1.53,.79,L2+1.51),(1.46,-2.54,L2+1.04),None,25.),
        'interior_stair':((3.32,2.26,L1+1.53),(7.34,2.57,L1+.81),None,29.),
    }


def create():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name=SHELL
    setup(scene)
    campus=read('campus_input.json')
    with gzip.open(DIR/'场地与匾额网格输入.json.gz','rt',encoding='utf-8') as in_file:
        assets=json.load(in_file)
    b=Builder(scene,campus,{'transformation':FRAME},materials())
    wall=shell(b)
    floor_slabs(b)
    add_roofs(b)
    plaque=plaque_and_site(b,assets)
    entry=stair_pair(b,assets['terrain'])
    int_doors=interiors(b)
    furniture(b)
    int_stair=stair(b)
    optional=history(b)
    bpy.context.view_layer.update()
    ground=tree([b.objects['SITE-REFERENCE-DISPLAY']])
    def site_height(x,y):
        ray=ground.ray_cast(world((x,y,19.10)),-UP,3.)[0]
        if ray is None:
            raise ValueError(f'No local ground triangulation in site at {x} {y}')
        return ray.z
    street_lamp(b,site_height)
    b.records['levels']=[{'id':lev,'floor_z_m':z,'state':'inferred','existence_known':True} for lev,z in LEVELS.items()]
    for i,row in enumerate(entry,1):
        y=row['lane'];u0=row['start'];t0=row['treads'][0][0]-.186
        q=[(u0+(t0-u0)*j/9,y,site_height(u0+(t0-u0)*j/9,y)) for j in range(10)]
        q+=row['treads']+[(-10.31,y,L1),(-10.31,0,L1),(-9.64,0,L1),(-8.83,0,L1),(-7.45,0,L1)]
        b.path(f'ARRIVE-WEST-{i}','L1',q,.173)
    b.path('STAIR-TRANSFER-L1','L1',[(4.315,3.115,L1),(4.315,2.075,L1),(4.355,2.075,L1)],.13)
    b.path('STAIR-ARRIVAL-L2','L2',[(4.315,3.115,L2),(4.22,3.114,L2),(3.84,3.114,L2),(3.29,2.56,L2)],.143)
    bpy.context.view_layer.update()
    support=tree([o for o in b.objects.values() if o.get('walk_role') in ('support','both')])
    obst=tree([o for o in b.objects.values() if o.get('walk_role') in ('obstacle','both')])
    overhead=tree(o for k,o in b.objects.items() if k.startswith(('PLATE-','CEIL-','STAIRS-','INT-WALL-')))
    availability=floor_routes(b,support,obst,overhead)
    for key,index in [('WALL-L1-N',0),('WALL-L1-S',1),('PLATE-L2',0),('PLATE-B1',4),('RIDGE-MAIN',5-1),('PORCH-LANDING',1)]:
        b.control(key,index)
    contacts=[]
    for name,x,y in [('northwest',-HALF_LENGTH-.092,HALF_WIDTH+.11),('southwest',-HALF_LENGTH-.091,-HALF_WIDTH-.108),
                    ('northeast',HALF_LENGTH+.112,HALF_WIDTH+.126),('southeast',HALF_LENGTH+.111,-HALF_WIDTH-.12),
                    ('east_axis',HALF_LENGTH+.099,0.),('road_west',entry[0]['start'],entry[0]['lane'])]:
        contacts.append({'id':name,'xyz':list(world((x,y,site_height(x,y))))})
    contacts.append({'id':'west_sill','xyz':list(world((-HALF_LENGTH-.074,0,L1)))})
    b.records.update({k:campus[k] for k in ('part_id','entity_id','geometry_revision')})
    b.records.update({'scene':SHELL,'collection':'Campus_Model','site_contacts':contacts,
                      'display_geometry_revision':STUDY['candidate_revision'],'base_height_unapproved':True,'true_base_H_m':None,'true_height_m':None,
                      'historic_furniture_collection':optional,'historic_furniture_default_visible':False,'historic_seats_preview':48,
                      'historic_furniture_swap':{'modern_room_id':'L1-HALL','rule':'show the historic collection only when contemporary hall fixtures are hidden'},
                      'local_site_works':assets['terrain']['site_works'],'entry_stairs':entry,'interior_stairs':int_stair,
                      'geometry_and_route_status':'photo-constrained distinct display geometry; room-level fit is inferred',
                      'geometry_sources':['CJK-01','CJK-05','CJK-06','CJK-08','CJK-15'],
                      'window_probes':wall['window_probes'],'entry_arch':wall['entry_arch'],'plaque':plaque,
                      'explicit_room_route_checks':availability,'interior_door_thresholds':int_doors,
                      'levels_fact_basis':['CJK-04','CJK-12'],'frozen_input_sha256':STUDY['frozen_input_sha256']})
    for label,params in view_specs().items():
        camera(scene,label,*params)
    scene.camera=bpy.data.objects['exterior']
    scene['part_id']=campus['part_id']
    scene['active_inside_furnishings']='contemporary_research_preview'
    scene['datum_status']='reference elevation preview only'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(DIR/'model.blend'))
    (DIR/'model.json').write_text(json.dumps(b.records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'components':len(b.objects),'rooms':len(availability),'reachable':sum(x['reached'] for x in availability),
                      'missing_room_routes':[p['id'] for p in availability if not p['reached']], 'paths':len(b.records['paths']),
                      'historical_furnishings':len(bpy.data.collections[optional].objects)},ensure_ascii=False))


def section_mesh(obj,name,planes):
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    role=obj.get('role')
    add_cap=role in {'wall','wall_base','stair','floor','door','ceiling'}
    for loc,normal in planes:
        all_geometry=[*bm.verts,*bm.edges,*bm.faces]
        if not all_geometry:
            continue
        result=bmesh.ops.bisect_plane(bm,geom=all_geometry,dist=.0004,plane_co=loc,plane_no=normal,clear_outer=True)
        if add_cap:
            edge_slice=[e for e in result['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
            if edge_slice:
                for cap in bmesh.ops.holes_fill(bm,edges=edge_slice,sides=0)['faces']:
                    cap.material_index=len(obj.data.materials)
    if not bm.faces:
        bm.free()
        return None
    mesh=bpy.data.meshes.new(name+' / '+obj.name)
    for mat in obj.data.materials:
        mesh.materials.append(mat)
    if add_cap:
        mesh.materials.append(bpy.data.materials.get('BS / frame'))
    bm.to_mesh(mesh)
    bm.free()
    return bpy.data.objects.new(name+' / '+obj.name,mesh)


def cut_scene(label):
    scene=bpy.data.scenes.new('诊断切片 · '+label)
    setup(scene)
    objects=[o for o in bpy.data.collections['Campus_Model'].all_objects if o is not None and o.type=='MESH']
    if label=='section':
        pl=(world((0,-1.74,20.)),Vector((-V[0],-V[1],0)))
        for obj in objects:
            if obj.get('component_group') in {'窗玻璃','近场地面与道路'} or obj.get('component_id') in {'WEST-LAMP'}:
                continue
            positions=[(v.co-pl[0]).dot(pl[1]) for v in obj.data.vertices]
            if min(positions)>.0001:
                continue
            tip=obj if max(positions)<-.0001 else section_mesh(obj,label,[pl])
            if tip:
                scene.collection.objects.link(tip)
        scene.camera=camera(scene,label,(-10.17,-34.67,29.66),(-1.52,.58,21.01),27.0,43.)
    else:
        scene.display.shading.show_shadows=False
        scene.display.shading.cavity_type='WORLD'
        lev=label.split('_',1)[1]
        z=LEVELS[lev]
        for obj in objects:
            role=obj.get('role');key=obj.get('component_id')
            if obj.get('component_group') in {'窗玻璃','近场地面与道路','中楼顶瓦','腰檐与椽','西门场地'} or key.startswith('LIGHTING'):
                continue
            zz=[v.co.z for v in obj.data.vertices]
            if max(zz)<z-.203 or min(zz)>z+1.297:
                continue
            tip=obj if min(zz)>=z-.202 and max(zz)<=z+1.298 else section_mesh(obj,label,[((0,0,z+1.29),(0,0,1)),((0,0,z-.208),(0,0,-1))])
            if tip:
                scene.collection.objects.link(tip)
        scene.camera=camera(scene,label,(0,-.02,z+28.),(0,0,z),22.4,48.)
    return scene



def elevation_grade_projection(scene,name):
    objects={o['component_id']:o for o in bpy.data.collections['Campus_Model'].all_objects
             if o is not None and o.type=='MESH'}
    soil=tree([objects['SITE-REFERENCE-DISPLAY'],objects['SUNLIGHT-WELLS']])
    eastwest=name in ('west','east')
    sign=-1 if name in ('west','south') else 1
    extent=HALF_LENGTH if eastwest else HALF_WIDTH
    coords=[]
    faces=[]
    for i in range(257):
        side=-16.+32.*i/256
        near=sign*(extent+.15)
        xy=(near,side) if eastwest else (side,near)
        p=soil.ray_cast(world((*xy,19.12)),-UP,2.7)[0]
        height=p.z if p is not None else 18.18
        front=sign*(19.50 if eastwest else 14.52)
        out=(front,side) if eastwest else (side,front)
        coords.extend([world((*out,height-.012)),world((*out,12.00))])
        if i:
            k=2*i
            faces.append((k-2,k,k+1,k-1))
    mesh=bpy.data.meshes.new('正射地坪投影')
    mesh.from_pydata(coords,[],faces)
    mesh.materials.append(bpy.data.materials['BS / plaster'])
    obj=bpy.data.objects.new(mesh.name,mesh)
    scene.collection.objects.link(obj)
    return obj

def render(views):
    bpy.ops.wm.open_mainfile(filepath=str(DIR/'model.blend'),load_ui=False)
    primary=bpy.data.scenes[SHELL]
    folder=DIR/'visual'
    folder.mkdir(exist_ok=True)
    for name in views or [*view_specs(),'section',*('floor_'+lev for lev in LEVELS)]:
        cut=name=='section' or name.startswith('floor_')
        scene=cut_scene(name) if cut else primary
        bpy.context.window.scene=scene
        hidden=[]
        grade_display=None
        if not cut:
            scene.camera=bpy.data.objects[name]
            objects=list(o for o in bpy.data.collections['Campus_Model'].all_objects if o is not None)
            for obj in objects:
                role=obj.get('role');group=obj.get('component_group')
                if (name in ('roof','west','east','north','south') and group=='近场地面与道路' or
                   name=='historical_furniture' and obj.get('room_id')=='L1-HALL' or
                   name in ('entry_from_inside','interior','historical_furniture') and group=='窗玻璃'):
                    hidden.append((obj,obj.hide_render))
                    obj.hide_render=True
            if name in ('west','east','north','south'):
                grade_display=elevation_grade_projection(scene,name)
            if name=='historical_furniture':
                bpy.data.collections[HISTORIC].hide_render=False
                bpy.data.collections[HISTORIC].hide_viewport=False
        scene.render.resolution_x,scene.render.resolution_y=(1440,1010) if name in ('exterior','section','plaque','west') else (1300,898)
        scene.render.filepath=str(folder/(name+'.png'))
        try:
            bpy.ops.render.render(write_still=True,scene=scene.name)
        finally:
            for obj,z in hidden: obj.hide_render=z
            if grade_display is not None:
                mesh=grade_display.data
                bpy.data.objects.remove(grade_display,do_unlink=True)
                bpy.data.meshes.remove(mesh)
            if name=='historical_furniture':
                bpy.data.collections[HISTORIC].hide_render=True
                bpy.data.collections[HISTORIC].hide_viewport=True
        print('CJK341 RENDER',name,flush=True)
        if cut:
            bpy.context.window.scene=primary
            bpy.data.scenes.remove(scene)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('build','render'))
    p.add_argument('--views',nargs='*')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.action=='build':
        create()
    else:
        render(args.views)


if __name__=='__main__':
    main()
