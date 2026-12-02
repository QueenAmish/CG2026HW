"""Independently read the 275 blend and ray-check continuity, seats and open courtyards."""

import argparse
from bisect import bisect_right
from collections import Counter
from hashlib import file_digest
import gzip
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from wenke_program import world


class Occupancy:
    def __init__(self, objects):
        scene=bpy.context.evaluated_depsgraph_get()
        positions=[]; faces=[]
        self.ids=[]; self.start=[]
        for ob in objects:
            ev=ob.evaluated_get(scene)
            mesh=ev.to_mesh()
            try:
                self.start.append(len(faces))
                self.ids.append(ob['component_id'])
                first=len(positions)
                positions.extend(ev.matrix_world@v.co for v in mesh.vertices)
                faces.extend([first+j for j in face.vertices] for face in mesh.polygons)
            finally:
                ev.to_mesh_clear()
        self.bvh=BVHTree.FromPolygons(positions,faces)

    def ray(self, point,direction,dist):
        q,normal,index,r=self.bvh.ray_cast(Vector(point),Vector(direction),dist)
        if q is None:
            return None
        return q,self.ids[bisect_right(self.start,index)-1],r


def read_json(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def hashfile(path):
    with path.open('rb') as s:
        return file_digest(s,'sha256').hexdigest()


def check_foot(support,points):
    max_gap=0.
    bad=[]
    for n,a in enumerate(points):
        cast=support.ray(a+Vector((0.,0.,.078)),(0.,0.,-1.),.255)
        error=None if cast is None else abs(a.z-cast[0].z)
        if error is None or error>.030:
            bad.append({'point':n+1,'point_xyz':list(a),'difference_m':error,
                        'support_obj':None if cast is None else cast[1]})
        if error is not None:
            max_gap=max(max_gap,error)
    return max_gap,bad


def check_clearance(obstacles,points,shoulder,heights):
    hits=[];nrays=0
    for j,(a,b) in enumerate(zip(points,points[1:]),1):
        d=b-a
        if d.length<1e-6:
            continue
        n=Vector((-d.y,d.x,0.0)).normalized()
        for offset in (0.,shoulder,-shoulder):
            for h in heights:
                nrays+=1
                cast=obstacles.ray(a+n*offset+Vector((0.,0.,h)),d.normalized(),d.length)
                if cast:
                    hits.append({'segment':j,'height_m':h,'side_m':offset,'component':cast[1],
                                 'hit_xyz':list(cast[0]),'start_xyz':list(a),'end_xyz':list(b),'t_m':cast[2]})
    return nrays,hits


def certify_seats(seat_components):
    records={}
    for obj in seat_components:
        rid=obj['room_id']
        points=json.loads(obj['seat_points_json'])
        occupants=Occupancy([obj]); ranges=[]; errors=[]
        for p in points:
            x,y,z=p
            seat=occupants.ray((x,y,z+.66),(0,0,-1),.29)
            if seat is None or not .39<seat[0].z-z<.57:
                errors.append({'position':p,'reason':'座面下射未命中' if seat is None else f'座面高 {seat[0].z-z:.4f}'})
            else:
                ranges.append(seat[0].z-z)
        records[rid]={'component_id':obj['component_id'],'registered':int(obj['seat_count']),
                      'observed':len(ranges),'unique_centers':len({tuple(a) for a in points}),'errors':errors,
                      'seat_height_m_range':[min(ranges),max(ranges)] if ranges else []}
    return records


def read_layout_geometry(root):
    with gzip.open(root/'文科大楼空间底稿.json.gz','rt',encoding='utf-8') as stream:
        return json.load(stream)


def slab_contact_check(source, model, components):
    outlines=source['slabs']['L1']['outer']['rings'][0]
    contacts=model['entrance_contacts_local_xyz']
    ground=Occupancy([components[v] for v in ('WK-GRADED-SITE','WK-SOUTH-STEPS','WK-WEST-STEPS')])
    relevant=[o for k,o in components.items() if k.startswith('WK-EXT-L1') and k.endswith('-wall')]
    relevant.append(components['WK-GRADE-PLINTH'])
    wall=Occupancy(relevant)
    tests=0
    no_support=[]
    misses=[]
    for index,ring in enumerate(outlines):
        sign=1 if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(ring,ring[1:]))>0 else -1
        if index:
            sign=-sign
        for a,b in zip(ring,ring[1:]):
            length=math.dist(a,b)
            if length < .14:
                continue
            nx=sign*(b[1]-a[1])/length
            ny=sign*(a[0]-b[0])/length
            pieces=max(1,math.ceil(length/.52))
            for i in range(pieces):
                t=(i+.5)/pieces
                x=a[0]+(b[0]-a[0])*t
                y=a[1]+(b[1]-a[1])*t
                if any(math.dist((x,y),c[:2]) < (2.26 if n in ('west','south') else 1.01) for n,c in contacts.items()):
                    continue
                tests+=1
                exterior=world(x+nx*.116,y+ny*.116,20.79)
                soil=ground.ray(exterior,(0,0,-1),6.0)
                if soil is None:
                    no_support.append([x,y])
                    continue
                z=soil[0].z+.041
                ray_start=world(x+nx*.116,y+ny*.116,z)
                target=Vector(world(x-nx*.24,y-ny*.24,z))-Vector(ray_start)
                hit=wall.ray(ray_start,target.normalized(),target.length)
                if hit is None:
                    misses.append({'xy_m':list(world(x,y)[:2]),'floor_relative_z_m':z-source['slabs']['L1']['elevation_m']})
    return {'n_cross_wall_samples':tests,'missing_ground':no_support,'open_gaps':misses}


def export_site(root,components,model_sha):
    out={'source_sha256':model_sha,'objects':{}}
    for key in ('WK-GRADED-SITE','WK-GRADE-PLINTH','WK-SOUTH-STEPS','WK-WEST-STEPS','WK-FLOOR-L1'):
        ob=components[key]
        ob.data.calc_loop_triangles()
        out['objects'][key]={'vertices':[list(ob.matrix_world@v.co) for v in ob.data.vertices],
                             'triangles':[list(u.vertices) for u in ob.data.loop_triangles]}
    data=json.dumps(out,ensure_ascii=False,separators=(',',':')).encode('utf-8')
    (root/'275保存后现场网格.json.gz').write_bytes(gzip.compress(data,8,mtime=0))


def portal_clearance(obstacle, contacts):
    axes={'south':(0.,1.),'west':(1.,0.),'court_w':(-1.,0.),'court_e':(1.,0.)}
    results={}
    for name,(dx,dy) in axes.items():
        x,y,z=contacts[name]
        ray_count=0; blocked=[]
        for s in (-.34,0.,.34):
            a=Vector(world(x-dx*.55-dy*s,y-dy*.55+dx*s,z))
            b=Vector(world(x+dx*.67-dy*s,y+dy*.67+dx*s,z))
            movement=b-a
            for h in (.52,1.13,1.83,2.065):
                ray_count+=1
                ray=obstacle.ray(a+Vector((0,0,h)),movement.normalized(),movement.length)
                if ray:
                    blocked.append({'width_offset_m':s,'height_m':h,'component':ray[1]})
        results[name]={'ray_count':ray_count,'evaluated_width_m':.68,'evaluated_height_m':2.065,'hits':blocked}
    return results


def read_scene(root):
    model=read_json(root/'model.json')
    campus=read_json(root/'campus_input.json')
    model_path=root/'model.blend'
    sha=hashfile(model_path)
    bpy.ops.wm.open_mainfile(filepath=str(model_path),load_ui=False)
    scene=bpy.data.scenes[model['scene']]
    bpy.context.window.scene=scene
    bpy.context.view_layer.update()
    objects={o.get('component_id'):o for o in bpy.data.collections['Campus_Model'].all_objects if o.type=='MESH'}
    solid=Occupancy([o for o in objects.values() if o.get('walk_role') in ('both','obstacle')])
    support=Occupancy([o for o in objects.values() if o.get('walk_role') in ('both','support')])
    covers=Occupancy([o for o in objects.values() if o.get('role') in ('roof','floor','ceiling')])
    footing={};obstacle={};quant={'total_support_stations':0,'max_support_error_m':0.,'ray_count':0,'site_pins':0}
    for row in model['paths']:
        points=list(map(Vector,row['points']))
        d,bad=check_foot(support,points)
        n,blocked=check_clearance(solid,points,row['clearance_m'],(.64,1.48,1.96))
        if bad:footing[row['id']]=bad
        if blocked:obstacle[row['id']]=blocked
        quant['total_support_stations']+=len(points)
        quant['max_support_error_m']=max(quant['max_support_error_m'],d)
        quant['ray_count']+=n
    d,bad=check_foot(support,[Vector(row['xyz']) for row in model['site_contacts']])
    if bad:
        footing['site_contacts']=bad
    quant['site_pins']=len(model['site_contacts'])
    sky={}
    for name,coords in {'west_court':[(-14.31,4.82),(-8.40,1.31),(-12.25,-6.72)],
                        'east_court':[(8.30,-2.42),(10.40,4.19),(13.60,-5.10)]}.items():
        sky[name]=[]
        for uv in coords:
            xyz=world(*uv,18.30)
            hit=covers.ray(xyz,(0,0,1),56.0)
            sky[name].append({'xy':list(xyz[:2]),'first_cover_component':hit[1] if hit else None,
                              'sky_accessible':not hit})
    seats=certify_seats([o for o in objects.values() if 'seat_points_json' in o and o.get('room_id') in {'223','225','307','310','624','811'}])
    capacity={r:seats.get(r,{}).get('observed')==target for r,target in (('223',60),('225',169),('307',30),('310',35))}
    remaining={k:o for k,o in objects.items() if o.get('part_id')!=campus['part_id'] or o.get('geometry_revision')!=campus['geometry_revision']
               or o.get('entity_id')!=campus['entity_id']}
    crown=max((o.matrix_world@v.co).z for o in objects.values() if o.get('role') in ('roof','roof_detail') for v in o.data.vertices)
    no_closure=all(row['sky_accessible'] for items in sky.values() for row in items)
    contact=slab_contact_check(read_layout_geometry(root),model,objects)
    port=portal_clearance(solid,model['entrance_contacts_local_xyz'])
    export_site(root,objects,sha)
    result={'passed':bool(not footing and not obstacle and all(capacity.values()) and no_closure and not remaining
                          and not contact['missing_ground'] and not contact['open_gaps'] and not any(q['hits'] for q in port.values())),
            'sha256_model':sha,'model_roles':dict(Counter(o['role'] for o in objects.values())),
            'objects':len(objects),'rooms':len(model['rooms']),'levels':len(model['levels']),'paths':len(model['paths']),
            'route_stats':quant,'footing_failures':footing,'clearance_failures':obstacle,'capacity_confirmed':capacity,
            'seat_geometry_by_room':seats,'courtyard_sky_samples':sky,'absolute_display_crown_z_m':crown,
            'identity_mismatches':list(remaining),'file_remained_equal':sha==hashfile(model_path),
            'plinth_contact':contact,'portal_clearances':port}
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--strict',action='store_true')
    p.add_argument('--output',type=Path,default=HERE/'文科大楼保存实读.json')
    ns=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    result=read_scene(HERE)
    ns.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Summary', {k:result[k] for k in ('passed','objects','rooms','levels','paths','capacity_confirmed','route_stats')})
    print('Missing support', {k:[s['point'] for s in a] for k,a in result['footing_failures'].items()})
    print('Obstructions', {x:sorted({p['component'] for p in rows}) for x,rows in result['clearance_failures'].items()})
    print('Wall-foot contacts',result['plinth_contact']['n_cross_wall_samples'], 'ground misses',len(result['plinth_contact']['missing_ground']),
          'wall misses',len(result['plinth_contact']['open_gaps']))
    if ns.strict and not result['passed']:
        raise ValueError('保存文件的整体检查未通过')


if __name__=='__main__':
    main()
