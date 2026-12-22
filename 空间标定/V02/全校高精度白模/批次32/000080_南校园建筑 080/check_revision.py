"""Reopen R19.4 and R19.6, verify the actual change set and basement details."""

from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Vector


ROOT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT.parent.parent/'共享'))
from check_model import make_tree


def objects():
    return {o['component_id']:o for o in bpy.data.collections['Campus_Model'].all_objects if o.type=='MESH'}


def signatures(mesh):
    info={}
    for key,obj in mesh.items():
        h=sha256()
        for vertex in obj.data.vertices:
            h.update(struct.pack('<3f',*(obj.matrix_world@vertex.co)))
        for poly in obj.data.polygons:
            h.update(struct.pack(f'<{len(poly.vertices)+2}I',len(poly.vertices),poly.material_index,*poly.vertices))
        materials=tuple(slot.material.name for slot in obj.material_slots if slot.material)
        h.update(str(materials).encode())
        info[key]={'signature':h.hexdigest(),'materials':materials,'role':obj.get('role'),
                   'evidence_state':obj.get('evidence_state'),'sources':json.loads(obj.get('source_ids_json','[]'))}
    return info


def verify():
    old=ROOT/'R19.4单栋底稿.blend'
    bpy.ops.wm.open_mainfile(filepath=str(old),load_ui=False)
    previous=signatures(objects())
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'model.blend'),load_ui=False)
    current_objects=objects()
    current=signatures(current_objects)
    stay=previous.keys()&current.keys()
    added=sorted(current.keys()-previous.keys())
    removed=sorted(previous.keys()-current.keys())
    replaced=sorted(k for k in stay if previous[k]['signature']!=current[k]['signature'])
    evidence_only=sorted(k for k in stay if k not in replaced and previous[k]!=current[k])
    preserved=[k for k in stay if k not in replaced and k not in evidence_only]
    locked=[k for k in stay if k.startswith(('080-Entry-','080-Portico','080-Roof-porch','080-Fit-L','080-Stair-L1-L2','080-Stair-L2-L3'))]
    if not set(locked)<=set(preserved):
        raise ValueError('North portico or retained interior changed')
    before=json.loads((ROOT/'R19.4单栋清单.json').read_text(encoding='utf-8'))
    model=json.loads((ROOT/'model.json').read_text(encoding='utf-8'))
    paths={r['id']:r for r in model['paths']}
    if before['primary_entry']!=model['primary_entry'] or any(paths[oldpath['id']]!=oldpath for oldpath in before['paths']):
        raise ValueError('An original route or the north entry moved')

    frame=model['review_frame']
    base=Vector((*frame['origin'],0.))
    u=Vector((*frame['u'],0.))
    v=Vector((*frame['v'],0.))
    down=Vector((0,0,-1))
    def station(x,y,z):
        return base+x*u+y*v+Vector((0,0,z))
    graph=bpy.context.evaluated_depsgraph_get()
    plinth=make_tree([current_objects['080-Plinth-W']],graph)
    site=make_tree([current_objects['080-R196-W-grade']],graph)
    contacts=[]
    for number,window in enumerate(model['west_daylight_openings'],1):
        start=Vector(window['sill_world'])
        across=(start-base).dot(v)
        z=start.z+.151
        if plinth.ray_cast(station(-.4,across,z),u,.90)[0] is not None:
            raise ValueError(f'Basement window {number} remains closed by plinth')
        jamb=plinth.ray_cast(station(-.4,across+window['width_m']/2+.078,z),u,.90)[0]
        if jamb is None:
            raise ValueError(f'Basement window {number} lacks a real jamb')
        clip=make_tree([current_objects[f'080-Opening-W-B1-{number:02d}']],graph)
        glass=clip.ray_cast(station(-.4,across,z),u,.90)[0]
        ground=site.ray_cast(station(-.19,across,20.70),down,3.)[0]
        if glass is None or ground is None or abs(ground.z-19.202)>.030 or start.z-ground.z<.17:
            raise ValueError(f'Basement window {number} failed sash or exposure check')
        contacts.append({'window_id':f'080-Opening-W-B1-{number:02d}','wall_rebate_depth_m':(glass-jamb).dot(u),
                         'sill_z_m':start.z,'approach_z_m':ground.z,'clear_below_sill_m':start.z-ground.z})
    landing=make_tree([current_objects['080-Floor-L1']],graph)
    if landing.ray_cast(station(12.18,1.24,21.23),down,.40)[0] is not None or landing.ray_cast(station(14.56,1.24,21.23),down,.40)[0] is None:
        raise ValueError('L1 stair opening or landing invalid')
    previous_materials={m for info in previous.values() for m in info['materials']}
    current_materials={m for info in current.values() for m in info['materials']}
    report={'passed':True,'old_model_sha256':sha256(old.read_bytes()).hexdigest(),
            'new_model_sha256':sha256((ROOT/'model.blend').read_bytes()).hexdigest(),
            'added':[{**{'component_id':k},**{f:current[k][f] for f in ('materials','role')}} for k in added],
            'removed':removed,'replaced':[{'component_id':k,'materials':current[k]['materials'],'role':current[k]['role']} for k in replaced],
            'evidence_only':evidence_only,'unchanged_components':len(preserved),'north_entry_and_interior_lock_checks':len(locked),
            'retained_paths_identical':len(before['paths']),'added_materials':sorted(current_materials-previous_materials),
            'west_windows':contacts,'original_floor_opening_passed':True}
    (ROOT/'构件变更与保存网格复验.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print({k:v for k,v in report.items() if k not in ('added','replaced','old_model_sha256','new_model_sha256')})


if __name__=='__main__':
    verify()
