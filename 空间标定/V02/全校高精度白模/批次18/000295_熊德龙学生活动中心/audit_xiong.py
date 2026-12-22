
"""Report every route/contact failure from a reopened 301 model, with hitting component IDs."""
from __future__ import annotations
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
model=json.loads((ROOT/'model.json').read_text(encoding='utf-8'))

def tree(items, depsgraph):
    vertices=[]; faces=[]; owners=[]
    for o in items:
        obj=o.evaluated_get(depsgraph)
        mesh=obj.to_mesh()
        off=len(vertices)
        vertices.extend(obj.matrix_world@v.co for v in mesh.vertices)
        for face in mesh.polygons:
            faces.append([off+j for j in face.vertices])
            owners.append(o['component_id'])
        obj.to_mesh_clear()
    return BVHTree.FromPolygons(vertices,faces),owners

def scan():
    scene=bpy.context.scene
    campus=bpy.data.collections['Campus_Model']
    objs=[o for o in campus.all_objects if o.type=='MESH']
    graph=bpy.context.evaluated_depsgraph_get()
    support,support_ids=tree([o for o in objs if o.get('walk_role') in ('support','both')],graph)
    obstacle,obstacle_ids=tree([o for o in objs if o.get('walk_role') in ('obstacle','both')],graph)
    failures=[]; route_stats=Counter()
    support_errors=[]; support_components=Counter()
    for route in [*model['paths'],{'id':'SITE_CONTACTS','points':[x['xyz'] for x in model['site_contacts']]}]:
        key=route['id']
        coords=list(map(Vector,route['points']))
        for i,loc in enumerate(coords):
            pb, _, ix, _=support.ray_cast(loc+Vector((0,0,.08)),Vector((0,0,-1)),.25)
            delta=abs(loc.z-pb.z) if pb is not None else None
            if delta is None or delta>.03:
                failures.append([key,'support',i+1,float(delta) if delta is not None else None,support_ids[ix] if ix is not None else None])
            else:
                support_errors.append(delta)
                support_components[support_ids[ix]]+=1
        if key=='SITE_CONTACTS':
            continue
        for j,(a,b) in enumerate(zip(coords,coords[1:])):
            diff=b-a
            side=Vector((-diff.y,diff.x,0.))
            if side.length>1e-8:
                side.normalize()
            if diff.length<=1e-5:
                continue
            for w in (0,route['clearance_m'],-route['clearance_m']):
                for h in (.64,1.48):
                    p,normal,index,d=obstacle.ray_cast(a+side*w+Vector((0,0,h)),diff.normalized(),diff.length)
                    route_stats[key]+=1
                    if p is not None:
                        failures.append([key,'hit',j+1,w,h,obstacle_ids[index],list(p)])
    observed_stage=[o for o in objs if o['component_id'].startswith('L2-205.Row')]
    seat_groups=Counter(x['seat_count'] for x in observed_stage)
    components=Counter(o['role'] for o in objs)
    total_seats=sum(o['seat_count'] for o in observed_stage)
    probes={c['id']:c for c in model['site_contacts']}
    pillars={}
    for col in [o for o in objs if o.get('role')=='column' and 'entry-column' in o['component_id'] and o.get('level_id')=='L1']:
        pp=[col.matrix_world@v.co for v in col.data.vertices]
        low=min(p.z for p in pp)
        base=[p for p in pp if abs(p.z-low)<.003]
        point=Vector((sum(p.x for p in base)/len(base),sum(p.y for p in base)/len(base),low))
        hit,_,ix,_=support.ray_cast(point+Vector((0,0,.045)),Vector((0,0,-1)),.18)
        pillars[col['component_id']]={'base_xyz':list(point),'support_object':support_ids[ix] if ix is not None else None,
                                     'z_delta_m':None if hit is None else abs(low-hit.z)}
    stitch={key:{tuple(round(vv,5) for vv in (obj.matrix_world@v.co)[:2]):
                          float((obj.matrix_world@v.co).z) for v in obj.data.vertices}
             for key,obj in [(name,bpy.data.objects[name]) for name in ('site.display.patch','context.frozen.terrain')]}
    aa,bb=stitch['site.display.patch'],stitch['context.frozen.terrain']
    seam=set(aa)&set(bb)
    seam_error=max((abs(aa[xy]-bb[xy]) for xy in seam),default=None)
    print('PATCH STITCH',len(seam),seam_error)
    print('FAILED ROUTE/RAYS',len(failures))
    for row in failures:
        print(row)
    print('Seats', total_seats, 'components',len(objs),'Tread/route rays',sum(route_stats.values()),'Pillar foot',pillars)
    with (ROOT/'model.blend').open('rb') as f:
        hash_blend=file_digest(f,'sha256').hexdigest()
    report={'model_sha256':hash_blend,'passed':not failures and total_seats==450 and seam_error is not None and seam_error<.00002 and
            all(x['z_delta_m'] is not None and x['z_delta_m']<=.03 for x in pillars.values()),
            'failures':failures,'terrain_seam_saved_vertices':len(seam),'terrain_seam_max_z_difference_m':seam_error,'sampled_floor_max_delta_m':max(support_errors,default=None),
            'validated_floor_stations':sum(support_components.values()),
            'clearance_rays':sum(route_stats.values()),'physical_205_seats':total_seats,
            'physical_seat_group_count':len(observed_stage),'seat_groups_by_capacity':dict(seat_groups),
            'entry_column_mesh_feet':pillars,'roles':dict(components),'room_count':len(model['rooms']),
            'lakeside_sites':{key:val for key,val in probes.items() if key.startswith('lake')}}
    (ROOT/'保存网格专项回读.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    scan()
