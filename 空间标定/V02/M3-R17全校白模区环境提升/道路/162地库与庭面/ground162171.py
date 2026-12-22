"""Reversible display-only soil exclusion and exterior support for 162."""

from pathlib import Path
import hashlib
import json

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
PLAN = HERE / '162显示修订控制.npz'
RECORD = HERE / '162显示修订依据.json'
SOIL = 'CAMPUS/TERRAIN/2/1/0'
LAYER = 'R17.1 · 162 地库与庭面接合'
MODIFIER = '162 地库与首层 · 公共地表局部退出'
MASK = 'r171_ground_162_preview_removed'
STAMP = 'r171_ground_162_signature'
PREFIX = 'R171/162/SITE/'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def source(scene):
    objects = [obj for obj in scene.objects if obj.type == 'MESH' and
               (SOIL in (obj.get('feature_id'), obj.get('component_id'), obj.get('stable_id'))
                or obj.name.startswith('E+02 N+01 · 接地与绿地'))]
    if len(objects) != 1:
        raise ValueError(('expected one writable E+02 N+01 soil display', [o.name for o in objects]))
    return objects[0]


def matrices(obj):
    raw = np.empty((len(obj.data.vertices), 3), np.float32)
    obj.data.vertices.foreach_get('co', raw.ravel())
    trans = np.asarray(obj.matrix_world, dtype=np.float64)
    return raw @ trans[:3,:3].T + trans[:3,3], trans


def vertex_indices(mesh):
    mesh.calc_loop_triangles()
    indices = np.empty((len(mesh.loop_triangles),3), np.int32)
    owners = np.empty(len(mesh.loop_triangles), np.int32)
    corners = np.empty_like(indices)
    mesh.loop_triangles.foreach_get('vertices', indices.ravel())
    mesh.loop_triangles.foreach_get('polygon_index', owners)
    mesh.loop_triangles.foreach_get('loops', corners.ravel())
    return indices, owners, corners


def face_key(tri):
    points = np.rint(tri*10000.).astype(np.int64)
    return tuple(sorted(tuple(point) for point in points))


def match(ob, selected, material_codes):
    mesh = ob.data
    xyz, transform = matrices(ob)
    tri, owners, corners = vertex_indices(mesh)
    face_xyz = xyz[tri]
    lo = selected.min((0,1)) - .004
    hi = selected.max((0,1)) + .004
    maybe = np.flatnonzero(((face_xyz.max(1)>=lo) & (face_xyz.min(1)<=hi)).all(1))
    code = mesh.attributes.get('source_surface_code')
    marker = np.empty(len(mesh.polygons), dtype=np.int32)
    code.data.foreach_get('value', marker)
    lookup = {}
    for row in maybe:
        lookup.setdefault(face_key(face_xyz[row]), []).append(row)
    result = []
    aligned = []
    for original, declared in zip(selected, material_codes):
        possible = lookup.get(face_key(original), [])
        found = [idx for idx in possible if len(mesh.polygons[owners[idx]].vertices) == 3
                 and marker[owners[idx]] == declared[0] and mesh.polygons[owners[idx]].material_index == declared[1]]
        if len(found)!=1:
            raise ValueError(('162 signed physical soil face changed', original.mean(0).tolist(), len(found), declared.tolist()))
        result.append(found[0])
        # Preserve source corner normals through the portions of a face that remain visible.
        actual = face_xyz[found[0]]
        order = np.linalg.norm(actual[None,:,:]-original[:,None,:], axis=2).argmin(1)
        aligned.append(corners[found[0],order])
    if len(set(owners[result])) != len(selected):
        raise ValueError('162 matching selected a public face more than once')
    normals = np.empty((len(mesh.corner_normals),3), dtype=np.float32)
    mesh.corner_normals.foreach_get('vector', normals.ravel())
    return owners[result], transform, normals[np.asarray(aligned)]


def filter_graph():
    g = bpy.data.node_groups.new(MODIFIER, 'GeometryNodeTree')
    g.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    g.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    start = g.nodes.new('NodeGroupInput')
    tag = g.nodes.new('GeometryNodeInputNamedAttribute'); tag.data_type = 'BOOLEAN'
    tag.inputs['Name'].default_value = MASK
    delete = g.nodes.new('GeometryNodeDeleteGeometry')
    delete.domain = 'FACE'
    end = g.nodes.new('NodeGroupOutput')
    start.location = (-420.,140.); tag.location = (-420.,-40.)
    delete.location = (-110.,140.); end.location = (220.,140.)
    g.links.new(start.outputs['Geometry'], delete.inputs['Geometry'])
    g.links.new(tag.outputs['Attribute'], delete.inputs['Selection'])
    g.links.new(delete.outputs['Geometry'], end.inputs['Geometry'])
    return g


def bank_material():
    name = '162 北门 · 步坡下实心灰基'
    style = bpy.data.materials.get(name)
    if style is not None:
        return style
    style = bpy.data.materials.new(name)
    style.use_nodes = True
    style.diffuse_color=(.29,.274,.236,1.)
    nodes, links = style.node_tree.nodes, style.node_tree.links
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = .86
    bsdf.inputs['Specular IOR Level'].default_value = .22
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 46.
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (.205,.191,.157,1.)
    ramp.color_ramp.elements[1].color = (.371,.355,.303,1.)
    links.new(noise.outputs['Fac'],ramp.inputs[0])
    links.new(ramp.outputs[0],bsdf.inputs['Base Color'])
    bump=nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value = .002
    bump.inputs['Strength'].default_value = .28
    links.new(noise.outputs['Fac'],bump.inputs['Height'])
    links.new(bump.outputs[0],bsdf.inputs['Normal'])
    return style


def mark(obj, suffix, inference):
    obj['component_id'] = PREFIX+suffix
    obj['part_id'] = 'SYSU-SC-DRAFT-PART-000282'
    obj['environment_role'] = 'local_contact_display'
    obj['evidence_state'] = inference


def show_fragments(group, ground, control, transform, normals):
    faces = np.r_[control['outside'],control['mouths']]
    source_order = np.r_[control['outside_from'],control['mouths_from']]
    tags = control['source_codes'][source_order]
    inv = np.linalg.inv(transform)
    coords = faces.reshape(-1,3) @ inv[:3,:3].T + inv[:3,3]
    tris = np.arange(len(coords),dtype=np.int32).reshape(-1,3)
    name = '162 · 留土裁边与车槽短接'
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(coords.tolist(),[],tris.tolist())
    mesh.update()
    for slot in ground.material_slots:
        mesh.materials.append(slot.material)
    mesh.polygons.foreach_set('material_index', np.ascontiguousarray(tags[:,1],dtype=np.int32))
    attr = mesh.attributes.new('source_surface_code','INT','FACE')
    attr.data.foreach_set('value',np.ascontiguousarray(tags[:,0],dtype=np.int32))
    mesh.polygons.foreach_set('use_smooth', np.ones(len(faces), dtype=bool))
    base_xyz = control['source'][source_order]
    arms = base_xyz[:,1:,:2]-base_xyz[:,0:1,:2]
    delta = faces[:,:,:2]-base_xyz[:,0:1,:2]
    bary = np.linalg.solve(np.transpose(arms,(0,2,1)), np.transpose(delta,(0,2,1))).transpose(0,2,1)
    bary = np.concatenate((1.-bary.sum(2,keepdims=True),bary),axis=2)
    smooth = np.einsum('fvw,fwz->fvz',bary,normals[source_order])
    shape_point = len(control['outside'])
    lift = faces[shape_point:] - control['mouths_native']
    moved = np.max(np.abs(lift[:,:,2]),axis=1)>.00001
    if np.any(moved):
        added = coords.reshape(-1,3,3)[shape_point:][moved]
        q = np.cross(added[:,1]-added[:,0], added[:,2]-added[:,0])
        smooth[shape_point:][moved] = q[:,None,:]
    smooth /= np.maximum(np.linalg.norm(smooth,axis=2,keepdims=True),1.0e-12)
    mesh.normals_split_custom_set(smooth.reshape(-1,3).tolist())
    result = bpy.data.objects.new(name, mesh)
    result.matrix_world = ground.matrix_world.copy()
    mark(result, 'SOIL-REJOIN','measured_points_inferred_local_join')
    group.objects.link(result)
    return result


def support(group, controls):
    points, quad = controls['support'], controls['support_faces']
    center = np.round(np.mean(points,axis=0))
    name = '162 · 北门原步坡下承托'
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata((points-center).tolist(),[],quad.tolist())
    mesh.materials.append(bank_material())
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    obj.location = center
    mark(obj,'NORTH-WALK-BEDDING','inferred_against_saved_walk_and_terrain')
    group.objects.link(obj)
    return obj


def apply(scene):
    sig = sha(PLAN)
    rec = json.loads(RECORD.read_text(encoding='utf-8'))
    if sig != rec['control_sha256']:
        return {'passed':False,'reason':'Local 162 display coordinates no longer match the signed receipt'}
    obj = source(scene)
    active = scene.collection.children.get(LAYER)
    if active is not None:
        if active.get(STAMP) != sig:
            return {'passed':False,'reason':'The attached 162 display patch uses a different plan'}
        return dict(review(scene),reused=True)
    if obj.library or obj.override_library or obj.data.library:
        return {'passed':False,'reason':'162 requires the writable public terrain stage'}
    controls = np.load(PLAN)
    picked, transform, normals = match(obj,controls['source'],controls['source_codes'])
    if MASK in obj.data.attributes or obj.modifiers.get(MODIFIER):
        return {'passed':False,'reason':'An incomplete previous 162 attachment is still on this source object'}
    group = bpy.data.collections.new(LAYER)
    try:
        show_fragments(group,obj,controls,transform,normals)
        support(group,controls)
        group[STAMP] = sig
        attr = obj.data.attributes.new(MASK,'BOOLEAN','FACE')
        values = np.zeros(len(obj.data.polygons),dtype=bool)
        values[picked] = True
        attr.data.foreach_set('value', values)
        mod = obj.modifiers.new(MODIFIER,'NODES')
        mod.node_group = filter_graph()
        scene.collection.children.link(group)
        obj.data.update()
        scene.view_layers[0].update()
        answer=review(scene)
        if not answer['passed']:
            revert(scene)
        return dict(answer,reused=False)
    except Exception:
        detach(scene,obj,group)
        raise


def evaluated_bvh(scene, obj, bounds):
    depsgraph = scene.view_layers[0].depsgraph
    actual = obj.evaluated_get(depsgraph)
    verts, _ = matrices(actual)
    tris, _, _ = vertex_indices(actual.data)
    p = verts[tris]
    lo, hi = bounds
    valid = ((p.max(1)>=lo) & (p.min(1)<=hi)).all(1)
    tri = tris[valid]
    keep, labels = np.unique(tri,return_inverse=True)
    return BVHTree.FromPolygons(verts[keep].tolist(), labels.reshape(-1,3).tolist(), all_triangles=True)


def review(scene):
    group = scene.collection.children.get(LAYER)
    sig=sha(PLAN)
    if group is None or group.get(STAMP)!=sig:
        return {'passed':False,'reason':'162 local display layer absent'}
    scene.view_layers[0].update()
    obj=source(scene)
    if not obj.modifiers.get(MODIFIER) or MASK not in obj.data.attributes:
        return {'passed':False,'reason':'162 public-soil modifier and matching mask absent'}
    patch={r.get('component_id'):r for r in group.objects}
    if set(patch)!={PREFIX+'SOIL-REJOIN',PREFIX+'NORTH-WALK-BEDDING'}:
        return {'passed':False,'reason':'Missing native contact mesh'}
    a=np.load(PLAN)
    bounds = np.array([[580.,310.,2.],[711.,414.,20.]])
    visible=evaluated_bvh(scene,obj,bounds), evaluated_bvh(scene,patch[PREFIX+'SOIL-REJOIN'],bounds)
    bedding=evaluated_bvh(scene,patch[PREFIX+'NORTH-WALK-BEDDING'],bounds)
    def probe(x,y,bvhs=visible):
        values = [c.z for grid in bvhs if (c:=grid.ray_cast((x,y,16.),(0.,0.,-1.),16.0)[0]) is not None]
        return max(values,default=float('-inf'))

    def lower(name, limit, care):
        rows=a[name]
        differences=np.asarray([probe(x,y) for x,y,z in rows])-limit
        fail=differences>care
        return {'rays':len(rows),'fail':int(np.sum(fail)),
                'maximum_remaining_m':max(0.,float(np.max(differences))),
                'first_fail_xyz':rows[fail][:3].tolist()}

    def join(name, care, kind=visible):
        rows=a[name]
        differences=abs(np.asarray([probe(x,y,kind) for x,y,z in rows])-rows[:,2])
        fail=differences>care
        return {'rays':len(rows),'fail':int(np.sum(fail)), 'maximum_m':float(np.max(differences)),
                'first_fail_xyz':rows[fail][:3].tolist()}

    occupied={'l1':lower('l1',10.796,.0012),'central_stair':lower('shaft',4.42,.020),
              'both_drives':lower('ramps',a['ramps'][:,2],.019)}
    joins={'unchanged_surroundings':join('unchanged',.0012),'held_161_yard':join('patio',.0012),
           'two_mouths':join('lips',.012)}
    samples=np.asarray(json.loads(RECORD.read_text(encoding='utf-8'))['entry_support']['center_samples'])
    foot=np.asarray([probe(x,y,(bedding,)) for x,y,z in samples])
    gap=np.abs(foot-samples[:,2]); bad=gap>.0025
    joins['north_entrance_bedding']={'rays':len(gap),'fail':int(np.sum(bad)),'maximum_m':float(gap.max())}
    passed=not any(r['fail'] for r in [*occupied.values(),*joins.values()])
    return {'passed':passed,'geometry_tag':sig,'interior_ground':occupied,'exterior_connections':joins,
            'even_kept_area': 'E+02 N+01 soil, courtyard and street display height held outside local limits'}


def detach(scene, obj, group):
    mod = obj.modifiers.get(MODIFIER)
    if mod is not None:
        obj.modifiers.remove(mod)
    attr = obj.data.attributes.get(MASK)
    if attr is not None:
        obj.data.attributes.remove(attr)
    if group is not None and group.name in scene.collection.children:
        scene.collection.children.unlink(group)
    obj.data.update()
    scene.view_layers[0].update()


def revert(scene):
    group = scene.collection.children.get(LAYER)
    if group is None:
        return {'passed':True,'removed':False}
    obj=source(scene)
    detach(scene,obj,group)
    return {'passed':scene.collection.children.get(LAYER) is None and obj.modifiers.get(MODIFIER) is None,
            'removed':True}
