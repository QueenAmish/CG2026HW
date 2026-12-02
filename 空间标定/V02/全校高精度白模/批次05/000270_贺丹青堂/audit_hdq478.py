"""Verify the saved 478 geometry, including the older neighboring release."""
from __future__ import annotations

from hashlib import file_digest
import gzip
import json
from pathlib import Path
import statistics
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DIR=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(DIR))

from build_hdq478 import free_segment, gz_read, json_read, local, tree, world
from hdq_dimensions import L1, LEVELS, SITE_Y, STUDY, SHELL, to_local

UP=Vector((0,0,1))


def digest(name):
    with (DIR/name).open('rb') as f:
        return file_digest(f,'sha256').hexdigest()


def downward(tree,pz,limit=.35):
    return tree.ray_cast(Vector(pz),-UP,limit)[0]


def given_tree(record):
    return BVHTree.FromPolygons(record['world_xyz'],record['faces'],all_triangles=True)


def hit_scene(scene,local_pos,dir_vec,dist=1.):
    ok, point,_,_,ob,_=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),world(local_pos),dir_vec,distance=dist)
    return ((ob.get('component_id'),list(local(point))) if ok and ob is not None else (None,None))


def furniture_checks(rows,by_id,base,check_bank=False):
    samples=[]
    intervals={}
    for data in rows:
        name=data['id']
        ob=by_id[name]
        x,y,z=data['center_local']
        points=[local(ob.matrix_world@q.co) for q in ob.data.vertices]
        bottom=min(p[2] for p in points)
        foot=downward(base,world((x,y,bottom+.079)),.205)
        delta=None if foot is None else bottom-foot.z
        code=ob.get('component_id')
        span=[min(q[1] for q in points),max(q[1] for q in points)]
        sample={'id':code,'nominal_xyz':data['center_local'],'support_gap_m':delta,'mesh_faces':len(ob.data.polygons),
                'passed':delta is not None and -.003<delta<.018 and bool(ob.get('seat_index'))}
        if check_bank:
            row=int(data['row']);key=data['bank']
            if row not in intervals:
                intervals[row]={}
            spans=intervals[row].setdefault(key,[])
            spans.append(span)
        samples.append(sample)
    gaps=[]
    if check_bank:
        for row,banks in intervals.items():
            for left,right in (('S','M'),('M','N')):
                if left in banks and right in banks:
                    min_gap=min(q[0] for q in banks[right])-max(q[1] for q in banks[left])
                    gaps.append({'row':row,'from':left,'to':right,'aisle_width_m':min_gap})
    return samples,gaps


def store_actual_mesh(out,components):
    record={'source_sha256':digest('model.blend'),'collections':{}}
    for name,obj in components.items():
        obj.data.calc_loop_triangles()
        record['collections'][name]={'vertices_xyz_v01':[list(obj.matrix_world@p.co) for p in obj.data.vertices],
           'triangles':[list(p.vertices) for p in obj.data.loop_triangles]}
    out.write_bytes(gzip.compress(json.dumps(record,separators=(',',':'),ensure_ascii=False).encode(),compresslevel=6,mtime=0))


def audit():
    model=json_read('model.json')
    bpy.ops.wm.open_mainfile(filepath=str(DIR/'model.blend'),load_ui=False)
    scene=bpy.data.scenes[SHELL]
    bpy.context.window.scene=scene
    bpy.context.view_layer.update()
    by_id={o['component_id']:o for o in bpy.data.collections['Campus_Model'].all_objects if o is not None and o.type=='MESH'}
    support=tree(o for o in by_id.values() if o.get('walk_role') in ('support','both'))
    obstacle=tree(o for o in by_id.values() if o.get('walk_role') in ('obstacle','both'))
    ceiling=tree(o for k,o in by_id.items() if o.get('role') in ('ceiling','floor','stair') or k.startswith(('PARTITION','LIFT')))
    ground=tree([by_id['SITE-478-OWNED']])
    hall_ground=tree([by_id['HALL-DECK']])
    deck=tree([by_id['PLATE-L1']])
    checks_all,gaps=furniture_checks(model['auditorium_101']['seats'],by_id,hall_ground,True)
    checks_small,_=furniture_checks(model['meeting_103']['seats'],by_id,deck)
    simple=world((0,0,0))
    drive=world((1,0,0))-simple
    front=STUDY['foot_access']['display_entry_edge_xy_v01']
    original_u=to_local(*front)[0]
    true_u=model['site_approach']['threshold'][0]
    entry=[]
    for shift in (-.58,-.41,0,.41,.58):
        for x in (true_u+.72,true_u+.33,true_u-.024,true_u-.254,true_u-.551):
            p=world((x,SITE_Y+shift,L1+.055))
            h=downward(support,p,.205)
            d=None if h is None else abs(h.z-L1)
            entry.append({'u_m':x,'v_m':SITE_Y+shift,'display_height_error_m':d,'supported':d is not None and d<.009})
    entry_open=[]
    for y in (-.462,-.271,0,.271,.462):
        for h in (.68,1.52,2.12):
            p=world((true_u+.31,SITE_Y+y,L1+h))
            hit=obstacle.ray_cast(p,-drive,.92)[0]
            entry_open.append({'v_offset':y,'height_m':h,'clear':hit is None})

    survey_eye=(3.42,-9.19,18.69)
    actual_screen=(-17.662,-9.15,19.19)
    aimed=world(actual_screen)-world(survey_eye)
    ob,ui=hit_scene(scene,survey_eye,aimed.normalized(),aimed.length+.024)
    screen={'view_to_screen_first_hit':ob,'passed':ob=='101-SCREEN-STAGE','actual_local_hit':ui}
    plaques=[]
    for item in model['exterior_details']['sign_rays']:
        u,v=item['direction']
        angle=(world((u,v,0))-simple).normalized()
        key,xyz=hit_scene(scene,item['starter'],angle,.59)
        plaques.append({'expected_component':item['component'],'first_hit':key,'world_point_local':xyz,'passed':key==item['component']})

    window=[]
    body_trees={}
    for item in model['exterior_details']['window_samples']:
        key=item['body']
        if key not in body_trees:
            body_trees[key]=tree([by_id[key]])
        u,v=item['direction']
        direction=(world((u,v,0))-simple).normalized()
        item_dist=.45 if item['is_curved'] else .52
        first=body_trees[key].ray_cast(world(item['point']),direction,item_dist)[0]
        window.append({'component':key,'cell':item['cell'],'open_space_through_wall':first is None})

    aisles=[]
    for y in (-11.041,-7.271):
        stations=[]
        for i in range(129):
            x=4.0+(-14.645-4.0)*i/128
            at=downward(hall_ground,world((x,y,16.73)),1.14)
            if at is not None:
                stations.append(at)
        space=all(free_segment(obstacle,a,b,.229) for a,b in zip(stations,stations[1:]))
        aisles.append({'aisle_v_m':y,'stations_reached':len(stations),'clear':len(stations)==129 and space})

    routes=[]
    for row in model['paths']:
        coords=[Vector(q) for q in row['points']]
        head=[]
        misses=[]
        for i,p in enumerate(coords):
            hit=ceiling.ray_cast(p+UP*.044,UP,2.950)[0]
            if hit is not None:head.append(hit.z-p.z)
            foot=downward(support,p+UP*.080,.253)
            if foot is None or abs(foot.z-p.z)>.030:
                misses.append(i)
        blocked=[i for i,(a,b) in enumerate(zip(coords,coords[1:])) if not free_segment(obstacle,a,b,row['clearance_m'])]
        hmin=min(head,default=None)
        routes.append({'id':row['id'],'stations':len(coords),'blocked_segments':blocked[:14],'unsupported':misses[:14],
                       'min_sampled_headroom_m':hmin, 'passed':not blocked and not misses and (hmin is None or hmin>=1.73)})

    seam=[]
    for r in STUDY['coverage']['seam_samples']:
        x,y=r['x_y_v01'];z=r['preserved_475_display_z_m']
        near=[(0,0),(.003,0),(-.003,0),(0,.003),(0,-.003),(.009,0),(-.009,0),(0,.009),(0,-.009)]
        sample=None
        used=None
        for a,b in near:
            point=downward(ground,(x+a,y+b,16.65),2.53)
            if point is not None:
                sample=point.z
                used=[a,b]
                break
        d=None if sample is None else abs(sample-z)
        seam.append({'old_world_xy':[x,y],'old_Z_m':z,'new_Z_m':sample,'nearest_local_offset_xy':used,
                     'absolute_error_m':d,'passed':d is not None and d<=.022})

    old=gz_read('邻475保存场地与底板读回.json.gz')
    prior=old['components']['COURTYARD-DISPLAY']
    oldground=BVHTree.FromPolygons(prior['vertices_xyz_v01'],prior['triangles'],all_triangles=True)
    ends=[[-138.52322041466445,-394.72158869587605],STUDY['foot_access']['approach_road_center_xy_v01']]
    external=[]
    for i in range(81):
        a=i/80
        x,y=(ends[0][j]*(1-a)+ends[1][j]*a for j in range(2))
        one=downward(oldground,(x,y,17.78),4.41)
        two=downward(ground,(x,y,17.78),4.41)
        both=one is not None and two is not None
        z=one.z if one is not None else two.z if two is not None else None
        external.append({'xy_v01':[x,y],'display_z_m':z,'site':'475' if one is not None else '478' if two is not None else None,
                         'two_intersections':both,'same_if_double':not both or abs(one.z-two.z)<.022,'supported':z is not None})

    neighbour=gz_read('475邻界三维碰撞参考.json.gz')
    prev=[]
    for k,d in neighbour['components'].items():
        lim=[[limit(p[j] for p in d['world_xyz']) for j in range(3)] for limit in (min,max)]
        prev.append((k,lim,given_tree(d)))
    env={o.get('component_group') for o in by_id.values() if o.get('role') in ('roof','wall')}
    allowed={'立面围护','高低屋顶','实开窗与框','窗玻璃','圆角连续幕墙','外立面设备','东入口玻璃与雨篷','东入口地面','东入口匾额'}
    hits=[]
    pairs=0
    for name,ob in by_id.items():
        if ob.get('component_group') not in allowed:
            continue
        w=[ob.matrix_world@Vector(p) for p in ob.bound_box]
        own=[[limit(p[j] for p in w) for j in range(3)] for limit in (min,max)]
        nearby=[(k,t) for k,lim,t in prev if all(own[0][i]<=lim[1][i]+.015 and lim[0][i]<=own[1][i]+.015 for i in range(3))]
        if not nearby:
            continue
        target=tree([ob])
        for other,t in nearby:
            pairs+=1
            pair_count=len(t.overlap(target))
            if pair_count:
                hits.append({'new_component':name,'previous_component':other,'intersecting_face_pairs':pair_count})

    footprint_out=DIR/'478保存底板地面回读.json.gz'
    store_actual_mesh(footprint_out,{n:by_id[n] for n in ('PLATE-L1','HALL-DECK','SITE-478-OWNED')})
    hashes={n:digest(n)==s for n,s in STUDY['input_sha256'].items()}
    independent=(old['source_scene_sha256']==neighbour['source_scene_sha256']==STUDY['related_475_source_sha256'])
    passed=(
      all(hashes.values()) and independent and not hits and screen['passed'] and
      all(x['verified'] for x in model['room_routing']) and
      len(checks_all)==250 and len(checks_small)==40 and all(r['passed'] for r in checks_all+checks_small) and
      gaps and min(r['aisle_width_m'] for r in gaps)>=1.00 and
      all(t['clear'] for t in aisles+entry_open) and all(r['supported'] for r in entry) and
      all(a['open_space_through_wall'] for a in window) and all(a['passed'] for a in plaques+routes+seam) and
      all(r['supported'] and r['same_if_double'] for r in external))
    record={'passed':bool(passed),'saved_blend_sha256':digest('model.blend'),'frozen_inputs_match':hashes,
            'sealed_475_match':independent,'projection_screen_visibility':screen,'plaque_probes':plaques,'curved_and_other_true_openings':window,
            'hall_101_seats':checks_all,'room_103_seats':checks_small,'hall_actual_interbank_gap':gaps,
            'aisle_walks':aisles,'entry_sill_same_plane_checks':entry,'entry_clearance_rays':entry_open,
            'route_headroom_and_collisions':routes,'seam_475_478_reopened_probes':seam,'old_new_shared_road':external,
            'exterior_3d_intersection_with_475':hits,'neighbor_mesh_pair_checks':pairs,'geometry_projection_input':footprint_out.name}
    (DIR/'保存实读及邻界验证.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({
      'passed':bool(passed),'missed_spaces':[x['room_id'] for x in model['room_routing'] if not x['verified']],
      'plaque_misses':[e for e in plaques if not e['passed']],'blocked_apertures':[n['cell'] for n in window if not n['open_space_through_wall']],
      'cleared_aisle':aisles,'bad_entries':[x for x in entry_open if not x['clear']],
      'seat_failures_101':len([p for p in checks_all if not p['passed']]),'seat_failures_103':len([p for p in checks_small if not p['passed']]),
      'route_issues':[r for r in routes if not r['passed']][:20], 'failed_seam_points':len([r for r in seam if not r['passed']]),
      'road_no_support':len([r for r in external if not r['supported']]),'old_new_3d_contact_pairs':pairs,'contacts':hits,
      'max_seam_error_m':max((x['absolute_error_m'] for x in seam if x['absolute_error_m'] is not None),default=None)
      },ensure_ascii=False),flush=True)
    if '--strict' in sys.argv and not passed:
        raise RuntimeError('The saved model requires correction')

if __name__=='__main__':
    audit()
