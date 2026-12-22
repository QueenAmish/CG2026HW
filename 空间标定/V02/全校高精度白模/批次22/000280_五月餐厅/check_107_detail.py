
"""Detailed approach, doorway, and headroom verification after reopening model.blend."""
from collections import Counter
import importlib.util
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
rargs=sys.argv[sys.argv.index('--')+1:]
shared=Path(rargs[0])
spec=importlib.util.spec_from_file_location('shared_check',shared)
validate=importlib.util.module_from_spec(spec)
spec.loader.exec_module(validate)
model=json.loads((ROOT/'model.json').read_text(encoding='utf-8'))
plan=json.loads((ROOT/'骨架与通行草图.json').read_text(encoding='utf-8'))
origin=plan['anchor_v01_xy']
a=math.radians(plan['axis_local_x_from_east_deg'])
c,s=math.cos(a),math.sin(a)

def xy(p):
    return [round((p.x-origin[0])*c+(p.y-origin[1])*s,3),round(-(p.x-origin[0])*s+(p.y-origin[1])*c,3),round(p.z,3)]

bpy.ops.wm.open_mainfile(filepath=str(ROOT/'model.blend'),load_ui=False)
g=bpy.context.evaluated_depsgraph_get()
meshes=bpy.data.collections['Campus_Model'].all_objects
supports=validate.make_tree([o for o in meshes if o.get('walk_role') in {'support','both'}],g)
vertices=[]
faces=[]
names=[]
counts=Counter()
for ob in meshes:
    wants=ob.get('walk_role') in {'obstacle','both'}
    covered=ob.get('role') in {'canopy_skin','canopy_frame','rainwater','roof','ceiling','lighting','floor','landing'}
    ev=ob.evaluated_get(g)
    me=ev.to_mesh()
    try:
        if not (wants or covered):
            continue
        off=len(vertices)
        vertices.extend(ev.matrix_world@v.co for v in me.vertices)
        faces.extend([off+i for i in poly.vertices] for poly in me.polygons)
        names.extend([ob.get('component_id')]*len(me.polygons))
        counts['clearance_meshes']+=1
    finally:
        ev.to_mesh_clear()
tree=BVHTree.FromPolygons(vertices,faces)
faults=[]
for contact in model['site_contacts']:
    p=Vector(contact['xyz'])
    err=validate.point_z_error(supports,p)
    if err is None or err>.03:
        faults.append(['contact',contact['id'],xy(p),err])
min_head={}
for route in model['paths']:
    pid=route['id']
    points=[Vector(p) for p in route['points']]
    min_clear=4.0
    for p in points:
        err=validate.point_z_error(supports,p)
        if err is None or err>.030:
            faults.append(['path support',pid,xy(p),err])
        head=tree.ray_cast(p+Vector((0,0,.055)),Vector((0,0,1)),4)
        if head[0] is not None:
            dh=head[0].z-p.z
            min_clear=min(min_clear,dh)
            if dh<1.98:
                faults.append(['headroom',pid,xy(p),round(dh,3),names[head[2]]])
    min_head[pid]=round(min_clear,3)
    for k,(u,v) in enumerate(zip(points,points[1:])):
        diff=v-u
        side=Vector((-diff.y,diff.x,0))
        if not diff.length or not side.length:
            continue
        side.normalize()
        for shoulder in (0,route['clearance_m'],-route['clearance_m']):
            for h in (.64,1.48):
                hit=tree.ray_cast(u+shoulder*side+Vector((0,0,h)),diff.normalized(),diff.length)
                if hit[0] is not None:
                    faults.append(['clearance',pid,k+1,xy(hit[0]),names[hit[2]],shoulder,h])
                    break
report={'counts':counts,'minimum_headroom_by_route_m':min_head,'failures':faults}
(ROOT/'保存版通行细核.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))


