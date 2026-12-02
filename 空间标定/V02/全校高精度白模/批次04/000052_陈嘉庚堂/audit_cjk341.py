"""Independent saved-geometry checks for the plaque, entry, rooms, roof and grading at 341."""
from __future__ import annotations

from hashlib import file_digest
import gzip
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

DIR=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(DIR))
from build_cjk341 import B1, L1, L2, SHELL, HALF_LENGTH, HALF_WIDTH, read, local, world, tree, cleared

UP=Vector((0,0,1))


def sha(name):
    with (DIR/name).open('rb') as f:
        return file_digest(f,'sha256').hexdigest()


def view_cast(scene, point, axis, max_length):
    hit,xyz,_,_,ob,_=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),world(point),axis,distance=max_length)
    return ((ob.get('component_id'),list(local(xyz))) if hit and ob is not None else (None,None))


def audit():
    m=read('model.json'); stud=read('平面高程与路线策划.json')
    bpy.ops.wm.open_mainfile(filepath=str(DIR/'model.blend'),load_ui=False)
    scene=bpy.data.scenes[SHELL];bpy.context.window.scene=scene
    bpy.context.view_layer.update()
    by_id={o['component_id']:o for o in bpy.data.collections['Campus_Model'].all_objects if o is not None and o.type=='MESH'}
    support=tree(o for o in by_id.values() if o.get('walk_role') in ('support','both'))
    obstacles=tree(o for o in by_id.values() if o.get('walk_role') in ('obstacle','both'))
    buildings=tree(o for k,o in by_id.items() if k.startswith('WALL-'))
    origin=world((0,0,0));direction=(world((1.,0,0))-origin).normalized()
    plaque=[]
    for item in m['plaque']['probe_points']:
        code,p=view_cast(scene,item['xy_z'],direction,.33)
        depth=None if p is None else p[0]-m['plaque']['front_x_m']
        error=None if depth is None else abs(item['expected_depth_m']-depth)
        plaque.append({'label':item['label'],'first_hit_component':code,'depth_m':depth,'depth_error_m':error,
                       'passed':code=='PLAQUE-INSCRIBED' and error is not None and error<=.0007})
    windows=[]
    wall_trees={}
    for item in m['window_probes']:
        side='-'.join(item['id'].split('-')[:2])
        if side not in wall_trees:
            wall_trees[side]=tree([by_id['WALL-'+side]])
        u,v=item['direction']
        az=(world((u,v,0))-origin).normalized()
        abc=world(item['xy_z'])
        # Separate irreversible brickwall geometry from the intended wooden and glass inserts.
        body_hit=wall_trees[side].ray_cast(abc,az,.66)[0]
        name,loc=view_cast(scene,item['xy_z'],az,.55)
        windows.append({'id':item['id'],'structural_depth_open':body_hit is None,'first_hit_component':name,
                        'actual_reveal_probe':loc,'passed':body_hit is None})
    arch=[]
    for y in (-.57,-.42,-.23,0.,.23,.42,.57):
        for h in (.44,1.48,1.96):
            p=world((-HALF_LENGTH-.12,y,L1+h)); hit=obstacles.ray_cast(p,direction,.92)[0]
            arch.append({'y_m':y,'height_above_sill_m':h,'clear':hit is None})
    thresholds=[]
    for x in (-10.49,-9.97,-9.42,-9.08,-8.88,-8.63,-8.38):
        for y in (-.315,0.,.315):
            q=world((x,y,L1+.075));hit=support.ray_cast(q,-UP,.23)[0]
            err=None if hit is None else abs(hit.z-L1)
            thresholds.append({'x_m':x,'y_m':y,'z_error_m':err,'passed':err is not None and err<=.009})
    rooms=[]
    min_clear=[]
    overhead=tree(o for k,o in by_id.items() if k.startswith(('PLATE-','CEIL-','STAIRS-','INT-WALL-')))
    for route in m['paths']:
        coords=[Vector(p) for p in route['points']]
        ray_width=route['clearance_m']
        heads=[]
        for a in coords:
            hit=overhead.ray_cast(a+UP*.046,UP,3.)[0]
            if hit is not None:
                heads.append(hit.z-a.z)
        ok=all(cleared(obstacles,t,u,ray_width) for t,u in zip(coords,coords[1:]))
        errs=[]
        for p in coords:
            earth=support.ray_cast(p+UP*.076,-UP,.23)[0]
            errs.append(None if earth is None else abs(earth.z-p.z))
        count=sum(e is not None and e<=.03 for e in errs)
        valid=[v for v in errs if v is not None]
        min_clear+=heads
        rooms.append({'route_id':route['id'],'points':len(coords),'supported':count,
                      'max_height_error_m':max(valid,default=None),'min_headroom_m':min(heads,default=None),
                      'passed':ok and count==len(coords) and (not heads or min(heads)>=1.73)})
    foot=[]
    dirs=(('W',(-1,0),HALF_LENGTH,HALF_WIDTH),('E',(1,0),HALF_LENGTH,HALF_WIDTH),('S',(0,-1),HALF_WIDTH,HALF_LENGTH),('N',(0,1),HALF_WIDTH,HALF_LENGTH))
    site=tree([by_id['SITE-REFERENCE-DISPLAY']]);
    for side,(nx,ny),span,length in dirs:
        seam_tree=tree([by_id['WALL-B1-'+side]])
        perpendicular=(world((-nx,-ny,0))-origin).normalized()
        for t in (-.86,-.68,-.34,.0,.34,.68,.86):
            if side=='W' and .29<abs(t)<.48:
                continue  # Photo-supported window wells use separate lowered floors.
            tangent=(-ny,nx)
            x=nx*(span+.108)+tangent[0]*t*length
            y=ny*(span+.108)+tangent[1]*t*length
            q=world((x,y,19.35));out=site.ray_cast(q,-UP,3.0)[0]
            ht=None if out is None else out.z
            brick=None if out is None else seam_tree.ray_cast(out-UP*.024,perpendicular,.291)[0]
            foot.append({'side':side,'local_xy':[x,y],'ground_z_m':ht,'supporting_wall_hit':brick is not None,
                         'passed':ht is not None and brick is not None})
    fittings={}
    room_meta={r['id']:r for r in m['rooms']}
    for rid,d in room_meta.items():
        if rid.endswith('STAIR'):
            continue
        works=[]
        for cid in d['fixture_ids']:
            obj=by_id[cid]
            points=[local(obj.matrix_world@v.co) for v in obj.data.vertices]
            xy=[.5*(max(a[i] for a in points)+min(a[i] for a in points)) for i in range(2)]
            rect=d['local_limits_xy_m']
            within=all(rect[i]-.013<=xy[i]<=rect[i+2]+.013 for i in range(2))
            works.append({'component_id':cid,'local_center_xy_m':xy,'within_room':within})
        fittings[rid]={'fixtures':works,'passed':bool(works) and all(v['within_room'] for v in works)}
    history=bpy.data.collections[m['historic_furniture_collection']]
    historical=list(o for o in history.objects if o.name.startswith('HISTORIC-CHAIR-'))
    old=tree([o for o in by_id.values() if o.get('room_id')!='L1-HALL' and o.get('walk_role') in ('obstacle','both')]+list(history.objects))
    old_route=[world(q) for q in ((-5.23,0,L1),(-4.56,.0,L1),(-4.31,-.48,L1),(1.88,-.48,L1))]
    history_check={'seats':len(historical),'enabled_by_default':not (history.hide_render and history.hide_viewport),
                   'central_aisle_clear':all(cleared(old,a,b,.187) for a,b in zip(old_route,old_route[1:])),
                   'attached_to_ground':all(abs(min(v.co.z for v in o.data.vertices)-L1)<.005 for o in historical),
                   'outside_default_campus_geometry':all(o not in by_id.values() for o in historical)}
    slab=by_id['PLATE-B1']
    bottom=[local(slab.matrix_world @ v.co) for v in slab.data.vertices]
    xmin,xmax=min(x[0] for x in bottom),max(x[0] for x in bottom)
    ymin,ymax=min(x[1] for x in bottom),max(x[1] for x in bottom)
    actual_area=(xmax-xmin)*(ymax-ymin)
    plan={'saved_slab_xy_dimensions_m':[xmax-xmin,ymax-ymin],'saved_slab_area_m2':actual_area,
          'same_plan_display_reconstruction':abs(actual_area-stud['registered_wall_candidate']['area_m2'])<.012,
          'frozen_original_area_m2':stud['frozen_wall_proxy']['area_m2'],'frozen_vs_candidate_iou':stud['registered_wall_candidate']['vs_frozen_iou']}
    entry_profiles=[]
    for row in m['entry_stairs']:
        start,finish=row['start'],-8.997
        points=[]
        for num in range(113):
            x=start+(finish-start)*num/112
            hit=support.ray_cast(world((x,row['lane'],L1+.103)),-UP,2.41)[0]
            points.append({'u_m':x,'v_m':row['lane'],'actual_support_z_m':None if hit is None else hit.z})
        entry_profiles.append({'lane':'north' if row['lane']>0 else 'south','points':points,'turn_on_landing_z_m':L1})
    roof=list(ob for ob in by_id.values() if ob.get('role') in ('roof','roof_detail'))
    chimney_contacts=len(tree([by_id['CHIMNEY']]).overlap(tree(ob for ob in roof if ob.get('role')=='roof')))
    roof_z_range=[limit((ob.matrix_world@vertex.co).z for ob in roof for vertex in ob.data.vertices) for limit in (min,max)]
    hashes={n:sha(n)==h for n,h in stud['frozen_input_sha256'].items()}
    passed=(chimney_contacts>0 and all(hashes.values()) and plan['same_plan_display_reconstruction'] and
            history_check['seats']==48 and not history_check['enabled_by_default'] and history_check['central_aisle_clear'] and history_check['attached_to_ground'] and history_check['outside_default_campus_geometry'] and
            all(r['passed'] for r in plaque+windows+thresholds+rooms+foot+list(fittings.values())) and all(r['clear'] for r in arch) and
            all(r['reached'] for r in m['explicit_room_route_checks']))
    record={'passed':passed,'saved_blend_sha256':sha('model.blend'),'frozen_inputs_hash_match':hashes,'footprint_readback':plan,
            'plaque_first_hits':plaque,'wall_apertures':windows,'west_arch_clearance_rays':arch,'sill_level_contact':thresholds,
            'saved_floor_and_stair_routes':rooms,'entry_profiles_from_saved_mesh':entry_profiles,'foot_contact':foot,'modular_hall_layout':history_check,'registered_room_fixtures':fittings,
            'min_headroom_sampled_m':min(min_clear,default=None),'saved_roof_mesh_z_range_m':roof_z_range,'chimney_to_roof_contact_face_pairs':chimney_contacts,'site_works':m['local_site_works']}
    (DIR/'保存实读与空间复核.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':passed,'plaque_misses':[i for i in plaque if not i['passed']],
                      'blocked_shell_opening':[i for i in windows if not i['passed']], 'failed_arch':[i for i in arch if not i['clear']],
                      'failed_sill':[i for i in thresholds if not i['passed']],
                      'failed_rooms':[p['id'] for p in m['explicit_room_route_checks'] if not p['reached']],
                      'failed_routes':[r for r in rooms if not r['passed']], 'failed_foot':[i for i in foot if not i['passed']],
                      'failed_fittings':[k for k,v in fittings.items() if not v['passed']],
                      'history':history_check, 'measured_headroom_m':min(min_clear,default=None)},ensure_ascii=False),flush=True)
    if '--strict' in sys.argv and not passed:
        raise RuntimeError('Saved sculptural/architectural diagnostic found defects')


if __name__=='__main__':
    audit()
