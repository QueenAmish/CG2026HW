"""Append and verify plantings for the physical campus basins present in the active scene."""

from collections import defaultdict
import ctypes
import json
import os
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PLAN = HERE / '实体花池种植定位.json'
GEOMETRY = HERE / '花池激活面及泥层.npz'
LIBRARY = HERE / 'R17实体花池独立小库.blend'
PREFIX = 'R17 · 实体花池 · '
STAMP = 'r17_planter_receipt'
ROLE = 'r17_planter_role'
BED = 'r17_planter_id'
sys.path.insert(0, str(HERE))
from identify_planters17 import read, sha
from planter_stock17 import FORMS, material, stock, tea_soil
from scan_planter_meshes17 import binary, geometry


def record_plan():
    info = read(PLAN)
    if sha(GEOMETRY) != info['geometry_sha256']:
        raise ValueError('The saved soil layer differs from the approved planting plan.')
    return info


def name_part(obj):
    built = obj.get('part_id')
    if built and str(built)[-6:].isdigit():
        return str(built)[-6:]
    name = obj.name
    if name.startswith('R17_Out_'):
        return name[8:14]
    return None


def candidates_in(scene, planned_codes):
    out = set()
    for obj in scene.objects:
        if obj.hide_render or obj.type != 'MESH':
            continue
        value = name_part(obj)
        if value in planned_codes:
            out.add(value)
        for c in obj.users_collection:
            if c.name.startswith('Exterior_'):
                name = c.name[9:15]
                if name in planned_codes:
                    out.add(name)
    return out


def append_layers(scene, source):
    notes = record_plan()
    wanted = candidates_in(scene, set(notes['counts']))
    current = {c.get('r17_planter_part'): c for c in scene.collection.children if c.get('r17_planter_part')}
    unchanged = sorted(set(current) & wanted)
    built = []
    need_file = []
    tag = sha(PLAN)
    for code in sorted(wanted):
        c = current.get(code) or bpy.data.collections.get(PREFIX + code)
        if c:
            if c.get(STAMP) != tag:
                raise ValueError(f'Flower-bed geometry and source receipt are different for {code}.')
            if code not in current:
                scene.collection.children.link(c)
                built.append(code)
        else:
            need_file.append(PREFIX + code)
    if need_file:
        with bpy.data.libraries.load(str(source), link=False) as (available, local):
            if set(need_file) - set(available.collections):
                raise ValueError('The planter library lacks an active building layer.')
            local.collections = list(need_file)
        for c in local.collections:
            if c.get(STAMP) != tag:
                raise ValueError(f'The saved planter library is not from this plan: {c.name}.')
        for c in local.collections:
            scene.collection.children.link(c)
            built.append(c['r17_planter_part'])
    return dict(passed=True, active_building_parts=sorted(wanted), added=sorted(built), retained=unchanged,
                beds=sum(notes['counts'][c] for c in wanted))


def apply(scene):
    """Append the independent layers for the building bodies that are active here."""
    return append_layers(scene, LIBRARY)


def attribute(mesh, name, kind, values, channel):
    out = mesh.attributes.new(name, kind, 'POINT')
    out.data.foreach_set(channel, np.asarray(values).ravel())
    return out


def polygon_sets(geometry):
    coordinates = geometry['coordinates']
    return [coordinates] if geometry['type'] == 'Polygon' else coordinates


def contains(points, geometry):
    points = np.asarray(points, dtype=float).reshape(-1, 2)
    x,y = points.T

    def winding(ring):
        inside = np.zeros(len(points), dtype=bool)
        for (ax,ay),(bx,by) in zip(ring,ring[1:]):
            if abs(ay-by) > 1.e-11:
                inside ^= ((ay > y) != (by > y)) & (x < ax + (y-ay)*(bx-ax)/(by-ay))
        return inside

    allowed = np.zeros(len(points), dtype=bool)
    for exterior,*holes in polygon_sets(geometry):
        found = winding(exterior)
        for hole in holes:
            found &= ~winding(hole)
        allowed |= found
    return allowed


def clearance(points, geometry):
    points = np.asarray(points, dtype=float).reshape(-1, 2)
    edges = [np.asarray(ring) for poly in polygon_sets(geometry) for ring in poly]
    head = np.concatenate([corners[:-1] for corners in edges])
    moves = np.concatenate([corners[1:] - corners[:-1] for corners in edges])
    steps = np.maximum(1.e-18, np.sum(moves**2,axis=1))
    offset = points[:,None,:]-head[None,:,:]
    ratio = np.clip(np.einsum('nkj,kj->nk',offset,moves)/steps[None,:],0.,1.)
    return np.min(np.linalg.norm(offset-ratio[:,:,None]*moves[None,:,:],axis=2),axis=1)


def weathered_leaves():
    shades = []
    for color,label in (((.105,.048,.019),'腐叶'), ((.208,.123,.054),'干叶'), ((.172,.128,.055),'浅叶'),
                        ((.093,.058,.030),'泥团'), ((.188,.137,.084),'细矿粒')):
        mat,tree,new=material('R17花池 · ' + label)
        if new:
            mat.diffuse_color=(*color,1.)
            p = tree.nodes.get('Principled BSDF')
            p.inputs['Base Color'].default_value=mat.diffuse_color
            p.inputs['Roughness'].default_value=.89
            p.inputs['Specular IOR Level'].default_value=.19
        shades.append(mat)
    return shades


def small_clods(rn, soil, body, box, count, verts, faces, modes):
    xa,ya,xb,yb=box
    placed = 0
    for _ in range(count*6):
        if placed >= count:
            break
        p = np.array([rn.uniform(xa,xb),rn.uniform(ya,yb)])
        width=rn.uniform(.0035,.0128)
        angle = np.linspace(0.,math.tau,7,endpoint=False) + rn.uniform(0.,math.tau)
        rims = p+(np.c_[np.cos(angle),np.sin(angle)]*width)*np.array([rn.uniform(.75,1.16) for _ in angle])[:,None]
        if not contains(rims,soil).all():
            continue
        soil_contacts=[body.ray_cast((x,y,35.),(0.,0.,-1.),40.)[0] for x,y in rims]
        if any(z is None for z in soil_contacts):
            continue
        crest=body.ray_cast((*p,35.),(0.,0.,-1.),40.)[0]
        if crest is None:
            continue
        begin=len(verts)
        height=min(.0095,width*rn.uniform(.36,.85))
        verts.extend([(q.x,q.y,q.z-.0019) for q in soil_contacts] +
                     [(crest.x,crest.y,crest.z+height)])
        faces.extend((begin+j,begin+(j+1)%7,begin+7) for j in range(7))
        faces.append(tuple(range(begin+6,begin-1,-1)))
        modes.extend([3 if rn.random()<.77 else 4]*8)
        placed += 1
    return placed


def strew(parent, bed, body, shade):
    rn = random.Random(bed['seed']+3110)
    soil = bed['planting_domain']
    xa,ya,xb,yb = bed['original_bounds']
    verts, faces, modes = [], [], []
    count=round(8.*bed['activated_area_m2'])+4
    scattered = 0
    clumps = [(rn.uniform(xa,xb),rn.uniform(ya,yb)) for _ in range(max(3,round(bed['activated_area_m2']*1.3)))]
    for i in range(count*8):
        if scattered >= count:
            break
        if rn.random() < .73:
            anchor=clumps[i%len(clumps)]
            x,y=anchor[0]+rn.gauss(0,.19),anchor[1]+rn.gauss(0,.16)
        else:
            x,y=rn.uniform(xa,xb),rn.uniform(ya,yb)
        angle=rn.uniform(0.,math.tau)
        stem = np.asarray((math.cos(angle),math.sin(angle)))
        side = np.asarray((-stem[1],stem[0]))
        length=rn.uniform(.011,.036)
        width=length*rn.uniform(.25,.52)
        p=np.array([x,y])
        ends=np.asarray([p-stem*length*.47,p-stem*length*.14+side*width*.49,p+stem*length*.34+side*width*.36,
                         p+stem*length*.52,p+stem*length*.15-side*width*.46,p-stem*length*.28-side*width*.43,p])
        if not contains(ends,soil).all():
            continue
        actual = [body.ray_cast((a,b,35.),(0.,0.,-1.),40.)[0] for a,b in ends]
        if any(z is None for z in actual):
            continue
        start=len(verts)
        h=rn.uniform(.0014,.0038)
        verts.extend((q.x,q.y,q.z+(.0009 if j<6 else h)+rn.uniform(.0,.00055)) for j,q in enumerate(actual))
        verts.extend((q.x,q.y,q.z+.0003) for q in actual[:6])
        faces.extend(tuple(start+k for k in (j,(j+1)%6,6)) for j in range(6))
        faces.extend(tuple(start+k for k in (j+7,(j+1)%6+7,(j+1)%6,j)) for j in range(6))
        faces.append(tuple(range(start+12,start+6,-1)))
        modes.extend([rn.choices((0,1,2),(5,2,3))[0]]*13)
        scattered += 1
    grit = small_clods(rn,soil,body,bed['original_bounds'],round(13.*bed['activated_area_m2'])+3,verts,faces,modes)
    if not faces:
        return
    mesh=bpy.data.meshes.new(bed['id']+' 碎叶')
    mesh.from_pydata(verts,[],faces)
    for mat in shade:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',np.asarray(modes,dtype=np.int32))
    mesh.update()
    obj=bpy.data.objects.new(mesh.name,mesh)
    obj[ROLE],obj[BED]='litter',bed['id']
    obj['r17_planter_litter_fragments'] = scattered
    obj['r17_planter_soil_crumbs'] = grit
    parent.objects.link(obj)


def instance_graph(prototypes):
    tree = bpy.data.node_groups.new('R17 · 矮灌和地被的共享几何', 'GeometryNodeTree')
    for side in ('INPUT', 'OUTPUT'):
        tree.interface.new_socket(name='Geometry', socket_type='NodeSocketGeometry', in_out=side)
    links, nodes = tree.links, tree.nodes
    source = nodes.new('NodeGroupInput')
    output = nodes.new('NodeGroupOutput')
    stable = nodes.new('GeometryNodeCollectionInfo')
    stable.inputs['Collection'].default_value = prototypes
    stable.inputs['Separate Children'].default_value = True
    stable.inputs['Reset Children'].default_value = True
    place = nodes.new('GeometryNodeInstanceOnPoints')
    place.inputs['Pick Instance'].default_value = True
    links.new(source.outputs[0], place.inputs['Points'])
    links.new(stable.outputs['Instances'], place.inputs['Instance'])
    for key, style, entry in [('stock','INT','Instance Index'), ('size','FLOAT_VECTOR','Scale'), ('turn','FLOAT_VECTOR','Rotation')]:
        field = nodes.new('GeometryNodeInputNamedAttribute')
        field.data_type = style
        field.inputs['Name'].default_value = 'planter_' + key
        if key == 'turn':
            rotation = nodes.new('FunctionNodeEulerToRotation')
            links.new(field.outputs['Attribute'], rotation.inputs[0])
            links.new(rotation.outputs[0], place.inputs[entry])
        else:
            links.new(field.outputs['Attribute'], place.inputs[entry])
    links.new(place.outputs[0], output.inputs[0])
    tree['r17_planter_native_instances'] = True
    return tree


def soil_and_roots(parent, bed, poses, data, graph, palette, shade):
    label = bed['id']
    block = bed['token']
    verts, top, wall = (data[block + suffix] for suffix in ('_v','_f','_walls'))
    n = len(verts) // 2
    faces = top.tolist() + (top[:,::-1] + n).tolist() + wall.tolist()
    soil_data = bpy.data.meshes.new(label + ' 土层')
    soil_data.from_pydata(verts.tolist(), [], faces)
    soil_data.materials.append(palette)
    soil_data.update()
    soil = bpy.data.objects.new(soil_data.name, soil_data)
    soil[ROLE], soil[BED] = 'soil', label
    soil['r17_planter_top_face_count'] = len(top)
    parent.objects.link(soil)
    body = BVHTree.FromPolygons(verts.tolist(), top.tolist(), all_triangles=True)
    strew(parent, bed, body, shade)
    positions, sizes, angles, species = [], [], [], []
    for row in poses:
        x,y,z = row['xyz_m']
        point = body.ray_cast((x,y,z+1.), (0.,0.,-1.), 2.)[0]
        if point is None or abs(point.z - z) > .007:
            raise ValueError(f'Unstable soil-to-root attachment at {row["id"]}')
        adjusted = min(row['height_m'], row['height_limit_m'] - point.z - .002)
        if adjusted <= .011:
            raise ValueError(f'Insufficient growing space at {row["id"]}')
        positions.append((x,y,point.z-.0018))
        sizes.append((row['radius_m'],row['radius_m'],adjusted))
        angles.append((0.,0.,row['yaw_rad']))
        species.append(FORMS.index(row['form'])*3+row['variant'])
    centers = bpy.data.meshes.new(label + ' 实根位')
    centers.from_pydata(positions, [], [])
    attribute(centers,'planter_stock','INT',np.asarray(species,dtype=np.int32),'value')
    attribute(centers,'planter_size','FLOAT_VECTOR',np.asarray(sizes,dtype=np.float32),'vector')
    attribute(centers,'planter_turn','FLOAT_VECTOR',np.asarray(angles,dtype=np.float32),'vector')
    centers.update()
    shoot = bpy.data.objects.new(centers.name, centers)
    shoot[ROLE], shoot[BED] = 'seed_points', label
    shoot['r17_planter_point_ids'] = [row['id'] for row in poses]
    parent.objects.link(shoot)
    shoot.modifiers.new('合并共享实叶和枝干', 'NODES').node_group = graph


def build_library(stage):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    notes = record_plan()
    root = bpy.data.collections.new('R17 · 实体花池可追加合集')
    bpy.context.scene.collection.children.link(root)
    planned = defaultdict(list)
    for row in notes['planting']:
        planned[row['id'].rsplit('/',1)[0]].append(row)
    children = {}
    for code in sorted(notes['counts']):
        c = bpy.data.collections.new(PREFIX + code)
        c[STAMP] = sha(PLAN)
        c['r17_planter_part'] = code
        root.children.link(c)
        children[code] = c
    graph = instance_graph(stock())
    soil = tea_soil()
    shade = weathered_leaves()
    with np.load(GEOMETRY, allow_pickle=False) as data:
        for row in notes['beds']:
            soil_and_roots(children[row['part']], row, planned[row['id']], data, graph, soil, shade)
    bpy.data.libraries.write(str(stage), {root}, fake_user=True, compress=True)


def sample_z(index, x, y, z):
    p = index.ray_cast((float(x),float(y),float(z)+1.), (0.,0.,-1.), 2.0)[0]
    return float(p.z) if p is not None else None


def source_readers(scene):
    objects = [o for o in scene.objects if o.type=='MESH' and not o.hide_render]
    direct = {str(o.get('component_id') or o.name):o for o in objects}
    packed = {o.name.split('.')[0]:o for o in objects if o.name.startswith('R17_Out_')}
    lookup, pages, result = {}, {}, {}

    def world_triangles(obj):
        if obj not in pages:
            pages[obj] = geometry(obj)[:2]
        return pages[obj]

    def find(part, key):
        identity = (part,key)
        if identity in result:
            return result[identity]
        if part not in lookup:
            data = read(ROOT / '装配/构件定位' / (part+'.json.gz'))
            lookup[part] = {entry[0]:entry for entry in data['parts']['R17_Out_' + part]}
        entry = lookup[part].get(key)
        if entry and entry[2] in packed:
            triangles, owner = world_triangles(packed[entry[2]])
            start, size = entry[5:7]
            tris = triangles[(owner>=start)&(owner<start+size)]
        elif key in direct:
            tris = world_triangles(direct[key])[0]
        else:
            return None
        if not len(tris):
            return None
        points = tris.reshape(-1,3)
        result[identity] = BVHTree.FromPolygons(points.tolist(), np.arange(len(points)).reshape(-1,3).tolist(), all_triangles=True)
        return result[identity]

    return find


def source_checks(region, get):
    issues = []
    largest = 0.
    for field, values, expected in [('soil_owner','source_pose_check','base_z_m'), ('coping','source_coping_check','z_m')]:
        index = get(region['part'], region[field])
        if index is None:
            issues.append({'source_component_missing':region[field]})
            continue
        for spot in region[values]:
            seen = sample_z(index, *spot['xy'], spot[expected])
            if seen is None or abs(seen-spot[expected]) > .005:
                issues.append({'source_component':region[field], 'xy_m':spot['xy'], 'expected_m':spot[expected], 'read_m':seen})
            elif seen is not None:
                largest=max(largest,abs(seen-spot[expected]))
    return issues, largest


def world_coords(obj):
    local = binary(obj.data.vertices, 'co', 'f4', 3)
    m = np.asarray(obj.matrix_world,dtype=np.float64)
    return local @ m[:3,:3].T + m[:3,3]


def asset_bounds(shoot):
    node = shoot.modifiers[0].node_group if shoot.modifiers and shoot.modifiers[0].type == 'NODES' else None
    if node is None or not node.get('r17_planter_native_instances'):
        return None
    collection = next((n.inputs['Collection'].default_value for n in node.nodes if n.bl_idname=='GeometryNodeCollectionInfo'),None)
    if collection is None:
        return None
    limits = {}
    for obj in collection.objects:
        if obj.library or obj.data.library:
            return None
        xyz = world_coords(obj)
        a = np.linalg.norm(xyz[:,:2],axis=1).max()
        b = xyz[:,2].max()
        limits[obj['r17_planter_stock_index']] = (float(a), float(b))
    return limits if len(limits)==12 else None


def check_one(region, obj, anchors, get):
    issues, source_error = source_checks(region,get)
    soil, shoots, litter = (obj.get(role) for role in ('soil','seed_points','litter'))
    if soil is None or shoots is None:
        return {'passed':False,'errors':issues+['missing soil or native plant layer']}
    if soil.library or soil.data.library or shoots.library or shoots.data.library:
        issues.append('planter mesh depends on an external library')
    head = soil['r17_planter_top_face_count']
    earth = world_coords(soil)
    if not contains(earth[:,:2], region['opening']).all():
        issues.append('the added soil crosses the observed coping opening')
    soil_faces = [tuple(f.vertices) for f in list(soil.data.polygons)[:head]]
    skin = BVHTree.FromPolygons(earth.tolist(),soil_faces,all_triangles=True)
    t = earth[np.asarray(soil_faces),:2]
    u,v = t[:,1]-t[:,0],t[:,2]-t[:,0]
    activated = float(abs(u[:,0]*v[:,1]-u[:,1]*v[:,0]).sum()/2.)
    if abs(activated-region['activated_area_m2']) > .008:
        issues.append('the local dirt area differs from the examined footprint')
    root_ids = list(shoots.get('r17_planter_point_ids', ()))
    now = world_coords(shoots)
    if len(root_ids)!=len(now) or len(root_ids)!=region['roots'] or len(set(root_ids)) != len(root_ids):
        issues.append('root count or identity differs from the signed result')
        return {'passed':False, 'roots':len(now), 'errors':issues}
    actual_keys = binary(shoots.data.attributes['planter_stock'].data,'value','i4')
    actual_scales = binary(shoots.data.attributes['planter_size'].data,'vector','f4',3)
    limit = asset_bounds(shoots)
    if limit is None or missing_in(actual_keys, limit):
        return {'passed':False,'errors':issues+['missing or non-portable shared plant meshes']}
    known_limits = np.asarray([limit[i] for i in actual_keys])
    leaf_radius = np.maximum(actual_scales[:,0],actual_scales[:,1])*known_limits[:,0]
    growing_top = now[:,2]+actual_scales[:,2]*known_limits[:,1]
    opening = region['planting_domain']
    if not contains(now[:,:2],opening).all() or np.any(clearance(now[:,:2],opening) < leaf_radius+.001):
        issues.append('a mature leaf radius crosses the safe soil domain')
    cap_margin = .1
    worst_ground = 0.
    bad = []
    for i,key in enumerate(root_ids):
        if key not in anchors:
            bad.append({'id':key, 'reason':'unknown root identity'})
            continue
        pose=anchors[key]
        point=now[i]
        edge = float(pose['height_limit_m']-growing_top[i])
        cap_margin=min(cap_margin,edge)
        h=sample_z(skin,*point)
        dz = None if h is None else abs(h-point[2]-.0018)
        xy = np.linalg.norm(point[:2] - np.asarray(pose['xyz_m'][:2]))
        form_id = FORMS.index(pose['form'])*3+pose['variant']
        if edge < .0004 or dz is None or dz > .003 or xy > .003 or actual_keys[i] != form_id:
            bad.append({'id':key,'cap_gap_m':edge,'root_soil_error_m':dz,'xy_error_m':float(xy)})
        if dz is not None:
            worst_ground=max(worst_ground,float(dz))
    fragments=0
    crumbs=0
    if litter is not None:
        fragments=int(litter.get('r17_planter_litter_fragments',0))
        crumbs=int(litter.get('r17_planter_soil_crumbs',0))
        litter_points=world_coords(litter)
        if not contains(litter_points[:,:2],opening).all():
            issues.append('a detached leaf fragment crosses the soil boundary')
        for x,y,z in litter_points:
            h = sample_z(skin,x,y,z)
            if h is None or z-h > .012 or z-h < -.003:
                issues.append('loose leaf fragment lacks soil contact')
                break
    return dict(passed=not issues and not bad, roots=len(root_ids), loose_fragments=fragments, soil_crumbs=crumbs, activated_area_m2=activated,
                largest_root_soil_error_m=worst_ground, source_owner_error_m=source_error,
                minimum_saved_growth_clearance_m=cap_margin, failed_roots=bad, errors=issues)


def missing_in(keys, lookup):
    return bool(set(keys.tolist())-set(lookup))


def review(scene):
    notes=record_plan()
    active = candidates_in(scene, set(notes['counts']))
    tags = {c.get('r17_planter_part'):c for c in scene.collection.children if c.get('r17_planter_part')}
    assets = defaultdict(dict)
    duplicates = []
    for group in tags.values():
        for obj in group.all_objects:
            key,role = obj.get(BED),obj.get(ROLE)
            if key and role:
                if role in assets[key]:
                    duplicates.append(key)
                assets[key][role]=obj
    find=source_readers(scene)
    anchors={r['id']:r for r in notes['planting']}
    report={r['id']:check_one(r, assets.get(r['id'],{}), anchors, find) for r in notes['beds'] if r['part'] in active}
    incompleteness=sorted(active-set(tags))
    stale=sorted(c for c,g in tags.items() if c not in active or g.get(STAMP)!=sha(PLAN))
    return dict(passed=not stale and not incompleteness and not duplicates and all(v['passed'] for v in report.values()),
                active_parts=sorted(active), duplicate_beds=duplicates, missing_parts=incompleteness, stale_layers=stale,
                beds_reviewed=len(report), roots=sum(v.get('roots',0) for v in report.values()),
                fragments=sum(v.get('loose_fragments',0) for v in report.values()),
                soil_crumbs=sum(v.get('soil_crumbs',0) for v in report.values()),
                activated_area_m2=sum(v.get('activated_area_m2',0.) for v in report.values()), beds=report)


def fixtures(scene, parts):
    notes = record_plan()
    for code in sorted(parts):
        name='R17_Out_' + code
        components = {k for bed in notes['beds'] if bed['part'] == code for k in (bed['soil_owner'], bed['coping'])}
        lookup = read(ROOT / '装配/构件定位' / (code+'.json.gz'))['parts'][name]
        pages = sorted({entry[2] for entry in lookup if entry[0] in components})
        expected = {entry[0] for entry in lookup if entry[0] in components}
        if expected != components:
            raise ValueError(f'The approved drawing components changed in {code}.')
        with bpy.data.libraries.load(str(ROOT / '装配/实网格' / (code+'.blend')), link=False) as (available, local):
            if set(pages) - set(available.objects):
                raise ValueError(f'Approved exterior {code} is unavailable.')
            local.objects=list(pages)
        group = bpy.data.collections.new(name)
        scene.collection.children.link(group)
        for obj in local.objects:
            group.objects.link(obj)
    scene.view_layers[0].update()


def peak_rss_mib():
    if os.name!='nt':
        return None
    class Stats(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('faults',ctypes.c_ulong)]+[
            (x,ctypes.c_size_t) for x in ('peak_working','working','peak_paged','paged','peak_kernel','kernel','page','peak_page')]
    data=Stats()
    data.length=ctypes.sizeof(data)
    c=ctypes.windll.kernel32.GetCurrentProcess
    c.restype=ctypes.c_void_p
    if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(c()),ctypes.byref(data),data.length):
        return round(data.peak_working/2**20,1)
    return None


def main():
    stage = LIBRARY.with_name(LIBRARY.stem + '_准备.blend')
    build_library(stage)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    original=record_plan()
    fixtures(scene, set(original['counts']))
    installation=append_layers(scene, stage)
    repeat=append_layers(scene, stage)
    check=review(scene)
    full=(check['passed'] and check['beds_reviewed']==len(original['beds']) and not repeat['added'])
    proof=dict(passed=full, stage_sha256=sha(stage), size_bytes=stage.stat().st_size,
               installation=installation, repeat=repeat, real_saved_exteriors={r['part']:r['source_library_sha256'] for r in original['beds']},
               independent_readback=check, peak_rss_mib=peak_rss_mib())
    path = HERE / '花池小库独立追加回读.json'
    path.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if not full:
        print({k:v for k,v in check['beds'].items() if not v['passed']},flush=True)
        raise ValueError('One or more planter controls failed, inspect the independent readback.')
    stage.replace(LIBRARY)
    print('Planter release',check['beds_reviewed'],'beds,',check['roots'],'rooted plants,',check['fragments'],'leaf fragments.',flush=True)


if __name__=='__main__':
    main()
