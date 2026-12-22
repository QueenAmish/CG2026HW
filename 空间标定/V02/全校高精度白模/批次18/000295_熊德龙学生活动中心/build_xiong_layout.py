
"""Compile the approved planar study into millimetre-scale extrusion data for Blender."""
from __future__ import annotations

import gzip
import json
from hashlib import file_digest
from pathlib import Path
from shutil import copyfile

import numpy as np
from matplotlib.tri import LinearTriInterpolator, Triangulation
from shapely import constrained_delaunay_triangles
from shapely.geometry import LineString, Point, Polygon, box, shape
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent
V02 = ROOT.parents[2]
FROZEN = V02 / '全校高精度白模/批次18/000295_熊德龙学生活动中心'

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=None, allow_nan=False)+'\n', encoding='utf-8')

plan = read(ROOT/'骨架与通行草图.json')
evidence = read(ROOT/'evidence.json')
for name in ('campus_input.json','terrain_input.json.gz'):
    src, dst = FROZEN/name, ROOT/name
    contract_key='source_sha256' if name=='campus_input.json' else 'terrain_sha256'
    expected=plan['frozen_reference'][contract_key]
    if src.exists():
        with src.open('rb') as source:
            if file_digest(source,'sha256').hexdigest()!=expected:
                raise ValueError(f'冻结输入指纹已变 {name}')
    if dst.exists():
        with dst.open('rb') as output:
            if file_digest(output,'sha256').hexdigest() != expected:
                raise ValueError(f'冻结工作副本内容不一致 {name}')
    else:
        copyfile(src,dst)
if 'records' not in evidence:
    evidence['records'] = evidence.pop('sources')
    evidence['status'] = 'preapproval_passed_build_in_progress'
    write(ROOT/'evidence.json', evidence)

axes = plan['architecture_axes']
origin = np.asarray(axes['origin_local_xy_m'])
basis = np.asarray([axes['u_axis_east'],axes['s_axis_south']])
def transform_in(xy):
    return (np.asarray(xy) - origin) @ basis.T

def transform_out(us):
    return np.asarray(us) @ basis + origin

def pt(coords):
    return [round(float(v),6) for v in coords]

def members(g):
    if g.is_empty:
        return []
    if g.geom_type=='Polygon':
        return [g]
    return [p for item in g.geoms for p in members(item)] if hasattr(g,'geoms') else []

def triangle_points(g):
    return [list(t.exterior.coords)[:3] for t in constrained_delaunay_triangles(g).geoms]

def face_data(g, minimum=.001):
    data=[]
    for p in members(g):
        if p.area<minimum:
            continue
        p=orient(p,sign=1)
        rings = [[pt(v) for v in list(r.coords)[:-1]] for r in [p.exterior,*p.interiors]]
        tris = [[pt(v) for v in t] for t in triangle_points(p)]
        data.append({'rings':rings,'triangles':tris,'area_m2':round(p.area,5)})
    return data

def open_ring(g):
    return [[pt(o) for o in e.exterior.coords] for e in members(g)]

def catmull_arc(pts, steps=4):
    extended=[2*pts[0]-pts[1],*pts,2*pts[-1]-pts[-2]]
    out=[]
    for k in range(len(pts)-1):
        a,b,c,d=extended[k:k+4]
        for j in range(steps):
            q=j/steps
            out.append(.5*((2*b)+(-a+c)*q+(2*a-5*b+4*c-d)*q*q+(-a+3*b-3*c+d)*q*q*q))
    return [*out,pts[-1]]

old = shape(plan['frozen_reference']['plan'])
old_outer = transform_in(old.exterior.coords)
old_inner = transform_in(old.interiors[0].coords)
arc = np.asarray(catmull_arc(old_outer[:10]))
foot_outer = np.concatenate((arc,old_outer[10:]))
foot = Polygon(foot_outer, [old_inner])
outer_only=Polygon(foot_outer)
lvl_data={r['id']:r for r in plan['levels']}
level_z={key:row['floor_z_m'] for key,row in lvl_data.items()}
levels={}
shell={}
for lid, row in lvl_data.items():
    parts=[]
    for segment in row['occupiable_zone_segments_local_xy_m']:
        segment=[transform_in(ring) for ring in segment]
        parts.append(Polygon(segment[0],segment[1:]))
    levels[lid]=unary_union(parts)
for lid in ('L1','L2','L3'):
    levels[lid] = foot if lid!='L3' else foot.difference(box(19.7,23.60,39.1,51.10))
    shell[lid]=foot
# The 2014 southeast photo puts the south connecting mass below the two upper wings.
levels['L5']=levels['L5'].intersection(unary_union([box(-4,-4,41,7.80),box(-4,6.30,8.20,26.54),
                                                   box(27.25,7.08,38.3,24.36)]))
for lid in ('L4','L5'):
    shell[lid]=levels[lid]
stair_hi=box(29.43,8.67,33.62,14.25)
stair_south=box(29.36,53.54,34.05,56.54)
floor_mesh = {}
for lid, area in levels.items():
    cut = area
    if lid!='L1':
        cut=cut.difference(stair_hi)
    if lid=='L2':
        cut=cut.difference(stair_south)
    floor_mesh[lid] = face_data(cut)

opening_top=Point(30.6,10.2).buffer(4.68,quad_segs=24)
roof_mesh={}
for lid, z, g in [
    ('R3', 28.75,foot.difference(shell['L4'])),
    ('R4', 30.32,shell['L4'].difference(shell['L5'])),
    ('R5', 33.55,shell['L5'].difference(opening_top)),
]:
    roof_mesh[lid]={'z_m':z,'area':face_data(g)}
court_floor = Polygon(old_inner).difference(Point(30.6,10.2).buffer(4.85,quad_segs=16))
s_terrace=outer_only.buffer(1.48,join_style='round').difference(outer_only).intersection(box(-6,48.3,49,65))
w_terrace=outer_only.buffer(1.10,join_style='round').difference(outer_only).intersection(box(-5,28.05,5.05,41.0))
entry_extension=box(39.6,14,41.34,21.2).difference(outer_only)
old_world_origin=transform_out([0.0,0.0])
ground_section = {
    'court': face_data(court_floor),
    'south_terrace': face_data(s_terrace),
    'west_terrace': face_data(w_terrace),
    'entry_landing_extension': face_data(entry_extension),
}

# Compile clipped facets without rewriting the shared frozen terrain.
with gzip.open(ROOT/'terrain_input.json.gz','rt',encoding='utf-8') as fh:
    terrain=json.load(fh)
xyz=np.asarray(terrain['vertices'])
mesh_tri=np.asarray(terrain['faces'])
interp=LinearTriInterpolator(Triangulation(xyz[:,0],xyz[:,1],mesh_tri),xyz[:,2])
water=shape(plan['ground_checks']['water_ring'])
outline_world=Polygon(transform_out(foot_outer))
def to_geom(polygon):
    return Polygon(transform_out(polygon.exterior.coords),[transform_out(ring.coords) for ring in polygon.interiors])
infield=to_geom(box(40.8,11.9,58.2,23.4))
boundary=outline_world.buffer(3.45,join_style='round').union(infield).difference(water)
entry_center_line=LineString(transform_out([(41.1,17.6),(57.6,17.6)]))
near_water_boundary=water.boundary
section_max=0.0
def fitted_z(x,y,z):
    pos=Point(x,y)
    shore=near_water_boundary.distance(pos)
    outside=outline_world.exterior.distance(pos)
    footing=1-max(0.,min(1.,(outside-.40)/2.85))
    to_shore=max(0.,min(1.,shore/0.8))
    z_target=15.19 if y> -53 else 15.29
    z_one=z+(z_target-z)*footing*to_shore*.82
    align=max(0.,min(1.,1-entry_center_line.distance(pos)/3.55))
    u,s=transform_in([x,y])
    align *= max(0.0,min(1.0,(58.2-u)/1.65))
    patio_top=15.325+max(0,min(1,(u-43.1)/(57.5-43.1)))*.015
    z_under=patio_top-.10
    return z_one+(min(z_one,z_under)-z_one)*align

def make_terrain():
    patch, rest=[],[]
    volume_up=volume_down=change_max=0.0
    for indices in mesh_tri:
        original=xyz[indices]
        tri=Polygon(original[:,:2])
        if tri.area<1e-10:
            continue
        f=np.linalg.solve(np.column_stack([original[:,:2],np.ones(3)]),original[:,2])
        for inside, container in [(True,patch),(False,rest)]:
            clip=tri.intersection(boundary) if inside else tri.difference(boundary)
            for shape_clip in members(clip):
                for triangle in triangle_points(shape_clip):
                    face=[]
                    difference=[]
                    for p in triangle:
                        x,y=p
                        base=float(np.dot([x,y,1.],f))
                        final=fitted_z(x,y,base) if inside else base
                        face.append([*pt(transform_in(p)),round(final,7)])
                        difference.append(final-base)
                    if inside:
                        moment=Polygon(triangle).area*float(np.mean(difference))
                        volume_up+=max(0,moment)
                        volume_down+=max(0,-moment)
                        change_max=max(change_max,max(abs(v) for v in difference))
                    container.append(face)
    return patch,rest,{'patch_plan_m2':round(boundary.area,3),
                      'estimated_tin_fill_m3':round(volume_up,5),'estimated_tin_cut_m3':round(volume_down,5),
                      'max_local_modified_display_z_m':round(change_max,5),
                      'method':'冻结三角网逐面裁切，边界按距离回归冻结面；体积用裁切三角面平均高度差。'}

terrain_patch, terrain_external, earthworks = make_terrain()
survey=[]
for row in plan['ground_checks']['frozen_display_samples']:
    x,y,z=row['local_xyz_m']
    survey.append({'id':row['id'],'design_architecture_xyz_m':[*pt(transform_in([x,y])),round(fitted_z(x,y,z),5)],'frozen_xyz_m':[x,y,z]})
# Orthogonal diagnostic grade profiles run through road and the southern ledge.
profiles={}
for tag,a,b in [('east_entry',(39.5,17.60),(58.0,17.60)),('south_arc',(30.35,55.0),(30.35,65.0)),('west_terrace',(-6,31.0),(5,31))]:
    stations=[]
    for u,s in np.linspace(a,b,31):
        x,y=transform_out([u,s])
        current=float(interp(x,y))
        stations.append({'u_s_m':pt([u,s]),'local_xy_m':pt([x,y]),'frozen_display_z_m':round(current,6),
                         'adjusted_display_z_m':round(fitted_z(x,y,current),6)})
    profiles[tag]=stations

outline_delta=foot.symmetric_difference(Polygon(old_outer,[old_inner]))
d = {'transform':axes,'level_z':level_z,'slabs':floor_mesh,'roofs':roof_mesh,
     'outer_foot':[pt(q) for q in foot_outer],
     'outer_frozen_nodes':[pt(q) for q in old_outer],
     'south_arc':[pt(q) for q in arc],
     'inner_court':[pt(q) for q in old_inner],
     'upper_walls':{lid:{'outside':open_ring(shell[lid]),
                         'holes':[[pt(q) for q in h.coords] for p in members(shell[lid]) for h in p.interiors]} for lid in ('L4','L5')},
     'ground':ground_section,'terrain_patch':terrain_patch,'terrain_review_context':terrain_external,
     'terrain_readback_plan':{'earthworks':earthworks,'terrain_samples':survey,'profiles':profiles},
     'contacts':survey,'frozen_area_m2':old.area,'candidate_wall_footprint_m2':foot.area,
     'same_coordinates_footprint_variance_m2':round(outline_delta.area,6),
     'rooms':plan['rooms'],'section_control_architecture_u_m':31.8}
write(ROOT/'layout_xiong.json',d)
write(ROOT/'场地挖填与剖面.json',d['terrain_readback_plan'])
print('楼板、屋面和地形数据完成', [(k,len(x)) for k,x in floor_mesh.items()],earthworks)
