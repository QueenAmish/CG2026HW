"""Inspect Tripo geometry and apply reviewed replacements to the sealed 475 scene."""

from __future__ import annotations

import argparse
from array import array
from collections import Counter
from hashlib import file_digest, sha256
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

DIR = Path(__file__).resolve().parent
SEALED = DIR.parents[1] / '批次03' / DIR.name
SEALED_HASH = '941cda86aa29f9511d5beb593e7e91e94f9eef6f177b75424d288829e519528a'
TARGETS = {
    'PORTRAIT-MA': {'heading': -2.23, 'axis': (0., 1.), 'size_axis': 'height', 'checks': ('brow', 'seat')},
    'PORTRAIT-PU': {'heading': math.pi, 'axis': (0., 1.), 'size_axis': 'height', 'checks': ('brow', 'seat')},
    'MARINE-TURTLE': {'heading': .81, 'axis': (1., 0.), 'size_axis': 'length', 'checks': ('beak', 'shell', 'flippers')},
}
UP = Vector((0., 0., 1.))
REVISION = 'MWH475-SCULPTURE-PREVIEW-01'

sys.dont_write_bytecode = True
sys.path.insert(0, str(SEALED))
from museum_dimensions import U, V


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def digest(path):
    with path.open('rb') as source:
        return file_digest(source, 'sha256').hexdigest()


def campus_objects():
    objects = [ob for ob in bpy.data.collections['Campus_Model'].all_objects
               if ob is not None and ob.type == 'MESH']
    result = {ob['component_id']: ob for ob in objects}
    if len(objects) != len(result):
        raise ValueError('Duplicate Campus_Model component IDs')
    return result


def vertices(ob):
    return [ob.matrix_world @ v.co for v in ob.data.vertices]


def bounds(points):
    return [Vector([limit(p[i] for p in points) for i in range(3)]) for limit in (min, max)]


def span(points, axis):
    values = [p.dot(axis) for p in points]
    return max(values)-min(values)


def forward(component):
    x, y = TARGETS[component]['axis']
    heading = TARGETS[component]['heading']
    a = x*math.cos(heading)-y*math.sin(heading)
    b = x*math.sin(heading)+y*math.cos(heading)
    return Vector((U[0]*a+V[0]*b, U[1]*a+V[1]*b, 0))


def mesh_tree(ob):
    ob.data.calc_loop_triangles()
    face_indices = [tuple(p.vertices) for p in ob.data.loop_triangles]
    return BVHTree.FromPolygons(vertices(ob), face_indices, all_triangles=True)


def mount_data(base, expected):
    surface = mesh_tree(base)
    hit = surface.ray_cast(expected+UP*.22, -UP, .44)[0]
    if hit is None:
        raise ValueError(f'No active support under {base["component_id"]}')
    if abs(hit.z-expected.z) > .055:
        raise ValueError(f'Unexpected support height under {base["component_id"]}')
    return Vector((expected.x, expected.y, hit.z))


def baseline_data(out=None):
    source = SEALED / 'model.blend'
    if digest(source) != SEALED_HASH:
        raise ValueError('Sealed model SHA256 differs from the reviewed input')
    model = read(SEALED / 'model.json')
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    scene = bpy.data.scenes[model['scene']]
    bpy.context.window.scene = scene
    objs = campus_objects()
    anchors = {}
    for tag, spec in TARGETS.items():
        ob = objs[tag]
        relation = next(row for row in model['asset_contacts'] if row['subject'] == tag)
        base = objs[relation['support']]
        pts = vertices(ob)
        low, high = bounds(pts)
        anchor = mount_data(base,Vector(relation['expected']['world_xyz']))
        anchors[tag] = {
            'object_label': ob.name, 'component_id': tag, 'room_id': ob['room_id'],
            'source_ids': json.loads(ob['source_ids_json']), 'shape_world_bounds_xyz_m': [list(low), list(high)],
            'shape_front_vector_xy': list(forward(tag)[:2]), 'shape_height_m': high.z-low.z,
            'shape_length_front_axis_m': span(pts,forward(tag)),
            'support_component_id': base['component_id'], 'support_world_anchor_xyz_m': list(anchor),
            'support_object_world_bounds_xyz_m': [list(v) for v in bounds(vertices(base))],
            'contact_expected_world_xyz_m': relation['expected']['world_xyz'], 'comparison_features': spec['checks'],
        }
    if out:
        write(out, {'sealed_sha256':SEALED_HASH, 'scene':scene.name, 'components':anchors})
    return model, scene, objs, anchors


def mesh_hash(ob):
    mesh = ob.data
    xyz = array('f',[0.])*(3*len(mesh.vertices))
    mesh.vertices.foreach_get('co',xyz)
    face_vertices = array('i',[0])*len(mesh.loops)
    mesh.loops.foreach_get('vertex_index',face_vertices)
    face_lengths = array('i',[0])*len(mesh.polygons)
    mesh.polygons.foreach_get('loop_total',face_lengths)
    h = sha256()
    h.update(xyz.tobytes())
    h.update(face_vertices.tobytes())
    h.update(face_lengths.tobytes())
    h.update(str(tuple(tuple(v) for v in ob.matrix_world)).encode('ascii'))
    return h.hexdigest()


def import_mesh(path):
    if not path.is_file() or path.suffix.lower() != '.glb':
        raise ValueError(f'Missing GLB {path}')
    snapshots = {
        attr: {item.as_pointer() for item in getattr(bpy.data,attr)}
        for attr in ('objects','meshes','materials','images','collections')
    }
    bpy.ops.import_scene.gltf(filepath=str(path))
    imported = [p for p in bpy.data.objects if p.as_pointer() not in snapshots['objects']]
    faces, points = [], []
    deps = bpy.context.evaluated_depsgraph_get()
    for ob in imported:
        if ob.type != 'MESH':
            continue
        evaluated = ob.evaluated_get(deps)
        mesh = evaluated.to_mesh()
        offset = len(points)
        points.extend(evaluated.matrix_world @ v.co for v in mesh.vertices)
        faces.extend(tuple(index+offset for index in p.vertices) for p in mesh.polygons)
        evaluated.to_mesh_clear()
    for attr in snapshots:
        data = getattr(bpy.data,attr)
        for item in list(data):
            if item.as_pointer() not in snapshots[attr]:
                data.remove(item,do_unlink=True)
    if len(points)<50 or not faces or any(not math.isfinite(c) for p in points for c in p):
        raise ValueError('GLB does not contain finite editable sculpture geometry')
    return points,faces


def new_mesh(name, points, faces):
    m = bpy.data.meshes.new(name)
    m.from_pydata(points,[],faces)
    m.validate(verbose=False)
    m.update()
    for face in m.polygons:
        face.use_smooth=True
    return m


def aim(scene, pos, target, scale=None, lens=52.):
    data = bpy.data.cameras.new('修订检查相机')
    camera = bpy.data.objects.new(data.name,data)
    scene.collection.objects.link(camera)
    camera.location = pos
    camera.rotation_euler=(target-pos).to_track_quat('-Z','Y').to_euler()
    camera.data.lens=lens
    camera.data.clip_start=.14
    camera.data.clip_end=12.
    if scale:
        data.type='ORTHO'
        data.ortho_scale=scale
    scene.camera=camera
    return camera


def render_shot(scene, target_path, pos, target, ortho=None):
    old_camera, old_file = scene.camera, scene.render.filepath
    old_x, old_y, old_p = scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage
    camera = aim(scene,pos,target,ortho)
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage=1000,790,100
    scene.render.filepath=str(target_path)
    try:
        bpy.ops.render.render(write_still=True,scene=scene.name)
    finally:
        bpy.data.objects.remove(camera,do_unlink=True)
        scene.camera=old_camera
        scene.render.filepath=old_file
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage=old_x,old_y,old_p



def topology(points, faces):
    parent=list(range(len(points)))

    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i

    edges=Counter()
    for face in faces:
        first=root(face[0])
        for a,b in zip(face,face[1:]+face[:1]):
            edges[min(a,b),max(a,b)]+=1
            parent[root(b)]=first
    components=Counter(root(i) for i in range(len(points)))
    return {'shell_vertex_counts':sorted(components.values(),reverse=True),
            'boundary_edges':sum(k==1 for k in edges.values()),
            'edges_incident_to_more_than_two_faces':sum(k>2 for k in edges.values()),
            'euler_v_minus_e_plus_f':len(points)-len(edges)+len(faces)}


def inspect(glb, out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    points, faces = import_mesh(glb)
    low,high = bounds(points)
    center=(low+high)*.5
    size=max(high-low)
    # Fit a diagnostic copy to one visual unit. Bounds below are from the unscaled GLB.
    display=[(p-center)/size*2. for p in points]
    sculpture=bpy.data.objects.new('Tripo geometry',new_mesh('Tripo diagnostic',display,faces))
    scene.collection.objects.link(sculpture)
    scene.render.engine='BLENDER_WORKBENCH'
    scene.render.image_settings.file_format='PNG'
    shade=scene.display.shading
    shade.light='STUDIO'
    shade.studio_light='paint.sl'
    shade.color_type='SINGLE'
    shade.single_color=(.70,.70,.69)
    shade.show_cavity=True
    shade.cavity_type='BOTH'
    shade.show_shadows=True
    shade.background_type='WORLD'
    if scene.world is None:
        scene.world=bpy.data.worlds.new('Diagnostic white')
    scene.world.color=(.94,.94,.94)
    out.mkdir(parents=True,exist_ok=True)
    for label,direction in {'x_pos':(1,0,.06),'x_neg':(-1,0,.06),'y_pos':(0,1,.06),'y_neg':(0,-1,.06),
                            'oblique':(1,1,.24),'top':(.001,.02,1)}.items():
        render_shot(scene,out/(label+'.png'),Vector(direction).normalized()*4.3,Vector((0,0,0)),2.75)
    write(out/'GLB原始规格.json', {'source_name':glb.name, 'sha256':digest(glb), 'vertices':len(points), 'faces':len(faces),
                                 'raw_blender_xyz_bounds':[list(low),list(high)], 'raw_blender_extent_xyz':list(high-low),
                                 'topology':topology(points,faces),
                                 'angles_deg':{'x_pos':0,'y_pos':90,'x_neg':180,'y_neg':-90}})


def orient_and_place(points, config, source):
    kind = config['component_id']
    goal = forward(kind)
    azimuth = math.radians(config['glb_front_yaw_deg'])
    yaw = math.atan2(goal.y,goal.x)-azimuth
    rotation = Matrix.Rotation(yaw,3,'Z')
    rotated = [rotation @ p for p in points]
    low,high = bounds(rotated)
    anchor = Vector(source['support_world_anchor_xyz_m'])
    if TARGETS[kind]['size_axis'] == 'height':
        bottom_band = max(.001,(high.z-low.z)*.018)
        low_band = [p for p in rotated if p.z<=low.z+bottom_band]
        foot_limits=bounds(low_band)
        origin=(foot_limits[0]+foot_limits[1])*.5
        origin.z=low.z
        scale=source['shape_height_m']/(high.z-low.z)
    else:
        origin = rotation @ Vector(config['glb_belly_contact_xyz'])
        scale=source['shape_length_front_axis_m']/span(rotated,goal)
    if not 0.<scale<100. or not math.isfinite(scale):
        raise ValueError('Invalid GLB extent or integration scale')
    sleeve = config.get('scale_relative_to_reviewed_original',1.)
    if not .80<=sleeve<=1.20:
        raise ValueError('Need an explicit model update for a significant scale change')
    scale*=sleeve
    fitted=[anchor+(p-origin)*scale for p in rotated]
    return fitted, {'uniform_scale':scale,'glb_yaw_to_scene_deg':math.degrees(yaw),'rotated_glb_contact':list(origin)}


def fits(ob, support, staged_anchor, obstacles):
    pt=Vector(staged_anchor['support_world_anchor_xyz_m'])
    body=mesh_tree(ob)
    base=mesh_tree(support)
    seat_gaps=[]
    for x,y in ((0,0),(.011,0),(-.011,0),(0,.011),(0,-.011),(.020,.020),(-.020,-.020),(.020,-.020),(-.020,.020)):
        p=pt+Vector((x,y,0))
        floor = base.ray_cast(p+UP*.084,-UP,.168)[0]
        bottom = body.ray_cast(p-UP*.115,UP,.245)[0]
        if floor is not None and bottom is not None:
            seat_gaps.append(bottom.z-floor.z)
    low, high = bounds(vertices(ob))
    hits=[]
    for other in obstacles:
        lo, hi = bounds([other.matrix_world@Vector(p) for p in other.bound_box])
        if any(high[i]<lo[i] or hi[i]<low[i] for i in range(3)):
            continue
        intersections=body.overlap(mesh_tree(other))
        if intersections:
            hits.append({'component_id':other['component_id'],'triangle_pairs_intersecting':len(intersections)})
    passed=len(seat_gaps)>=4 and min(abs(x) for x in seat_gaps)<=.008 and min(seat_gaps)>=-.008 and not hits
    return {'passed':passed,'individual_contact_gaps_m':seat_gaps,'nearby_intersections':hits,
            'world_bounds_xyz_m':[list(low),list(high)],'vertex_count':len(ob.data.vertices),'face_count':len(ob.data.polygons)}


def view_set(scene, out, component, anchor, stage):
    glazings=[ob for ob in campus_objects().values() if ob.get('role')=='exhibit_glazing']
    saved=[(ob,ob.hide_render) for ob in glazings]
    shots=[]
    for ob,_ in saved:
        ob.hide_render=True
    try:
        if component=='MARINE-TURTLE':
            camera=bpy.data.objects['marine_turtle']
            facing=(camera.rotation_euler.to_matrix()@Vector((0,0,-1)))
            render_shot(scene,out/(component+'-'+stage+'-cabinet.png'),camera.location,camera.location+facing)
            return [{'view':'cabinet','visual_note':'glass sheets hidden temporarily', 'camera_xyz':list(camera.location)}]
        direction=forward(component)
        seat=Vector(anchor['support_world_anchor_xyz_m'])
        height=anchor['shape_height_m']
        focus=seat+UP*(height*.43)
        body=campus_objects()[component]
        brow_vertices=[p for p in vertices(body) if seat.z+.70*height<=p.z<=seat.z+.87*height]
        brow_range=bounds(brow_vertices)
        face_point=(brow_range[0]+brow_range[1])*.5
        deps=bpy.context.evaluated_depsgraph_get()
        for label,angle in (('front',0.),('left_threequarter',30.),('right_threequarter',-30.)):
            away=Matrix.Rotation(math.radians(angle),3,'Z')@direction
            pos=focus+away*max(1.2,height*2.75)+UP*.11
            ray=face_point-pos
            hit,_,_,_,obj,_=scene.ray_cast(deps,pos,ray.normalized(),distance=ray.length+.03)
            first=obj.get('component_id') if hit and obj is not None else None
            if first!=component:
                raise ValueError(f'{label} of {component} blocked by {first}')
            render_shot(scene,out/(component+'-'+stage+'-'+label+'.png'),pos,focus)
            shots.append({'view':label,'first_face_hit':first,'camera_xyz':list(pos)})
        return shots
    finally:
        for ob,value in saved:
            ob.hide_render=value


def integrate(config_path):
    out=DIR
    config=read(config_path)
    accepted=config.get('replacements',[])
    if not accepted:
        raise ValueError('No reviewed candidate requested')
    keys={r['component_id'] for r in accepted}
    if len(keys)!=len(accepted) or keys-TARGETS.keys():
        raise ValueError('Review case contains a duplicate or unknown replacement')
    model, scene, objs, anchors=baseline_data()
    baseline_meshes={key:mesh_hash(ob) for key,ob in objs.items()}
    baseline_sources=read(SEALED/'evidence.json')
    enrolled_ids={r['id'] for r in baseline_sources['records']}
    visuals=out/'visual'
    visuals.mkdir(exist_ok=True)
    records=[]
    for case in accepted:
        key=case['component_id']
        if case.get('review_status') != 'accepted_for_white_model_display' or not case.get('reviewer_note'):
            raise ValueError(f'Missing display review for {key}')
        if not set(case['source_ids'])<=enrolled_ids:
            raise ValueError(f'Unrecognized source IDs for {key}')
        glb=(out/case['glb']).resolve()
        if not glb.is_relative_to(out) or digest(glb)!=case['glb_sha256']:
            raise ValueError(f'GLB path or SHA256 invalid for {key}')
        old=objs[key]
        view_set(scene,visuals,key,anchors[key],'before')
        source_points,faces=import_mesh(glb)
        fitted,frame=orient_and_place(source_points,case,anchors[key])
        matrix=old.matrix_world.inverted()
        old_mesh=old.data
        old.data=new_mesh(old_mesh.name+' / '+REVISION,[matrix@p for p in fitted],faces)
        old.data.materials.append(bpy.data.materials['BS / stone'])
        if old_mesh.users==0:
            bpy.data.meshes.remove(old_mesh)
        old['sculpture_revision_id']=REVISION
        old['sculpture_method']='private_multiview_or_single_image_tripo_edited_mesh'
        old['sculpture_glb_sha256']=case['glb_sha256']
        old['sculpture_readback_status']='preview_reviewed'
        old['sculpture_likeness_state']='photo_based_approximation'
        old['source_ids_json']=json.dumps(sorted(set(json.loads(old['source_ids_json']))|set(case['source_ids'])))
        base=objs[anchors[key]['support_component_id']]
        nearby=[ob for other,ob in objs.items() if other not in {key,base['component_id']}]
        check=fits(old,base,anchors[key],nearby)
        records.append({'component':key,'input_glb_sha256':case['glb_sha256'],'fit':frame,
                        'seat_and_nearby_before_saving':check,'reviewer_note':case['reviewer_note'],
                        'platform_job_id':case.get('platform_job_id'),'evidence_records':case.get('evidence_records',[]) })
        if not check['passed']:
            write(out/'接入测试失败.json',records)
            raise ValueError(f'Support or adjacent geometry conflict for {key}')
    model['sculpture_display_revision']={'id':REVISION,'source_blend_sha256':SEALED_HASH,'replacements':records}
    write(out/'model.json', model)
    for name in ('campus_input.json','evidence.json'):
        (out/name).write_bytes((SEALED/name).read_bytes())
    bpy.context.preferences.filepaths.save_version=0
    destination=out/'model.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(destination))
    bpy.ops.wm.open_mainfile(filepath=str(destination),load_ui=False)
    saved_scene=bpy.data.scenes[model['scene']]
    bpy.context.window.scene=saved_scene
    saved=campus_objects()
    differing=[key for key,ob in saved.items() if key not in baseline_meshes or mesh_hash(ob)!=baseline_meshes[key]]
    readback={}
    for key in keys:
        seat_id=anchors[key]['support_component_id']
        neighbors=[ob for other,ob in saved.items() if other not in {key,seat_id}]
        readback[key]=fits(saved[key],saved[seat_id],anchors[key],neighbors)
        readback[key]['visual_probes']=view_set(saved_scene,visuals,key,anchors[key],'after')
    report={'passed':set(differing)==keys and len(saved)==len(objs) and all(p['passed'] for p in readback.values()),
            'display_revision_id':REVISION,'sealed_input_untouched':digest(SEALED/'model.blend')==SEALED_HASH,
            'original_sha256':SEALED_HASH,'revision_sha256':digest(destination),
            'components_changed':sorted(differing),'all_components':len(saved),'registered_supports':readback,
            'input_geometry':records}
    write(out/'替换版保存回读.json',report)
    if not report['passed'] or not report['sealed_input_untouched']:
        raise ValueError('Changed mesh scope or mount contact failed after reopening the saved model')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='operation',required=True)
    sub.add_parser('measure')
    i=sub.add_parser('inspect')
    i.add_argument('glb',type=Path)
    i.add_argument('output',type=Path)
    a=sub.add_parser('integrate')
    a.add_argument('config',type=Path)
    r=sub.add_parser('audit')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.operation=='measure':
        baseline_data(DIR/'上一版锚点与物件尺寸.json')
    elif args.operation=='inspect':
        inspect(args.glb.resolve(),args.output.resolve())
    elif args.operation=='integrate':
        integrate(args.config.resolve())
    else:
        import audit_museum
        audit_museum.DIR=DIR
        sys.argv=[str(Path(audit_museum.__file__)),'--','--rooms','--strict']
        audit_museum.run()


if __name__=='__main__':
    main()
