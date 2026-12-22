"""Verify representative ceramic cavities from the saved 488 meshes."""
import json
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

BASE=Path(__file__).resolve().parent
layout=json.loads((BASE/'layout.json').read_text(encoding='utf-8'))
meta=json.loads((BASE/'model.json').read_text(encoding='utf-8'))


def xyz(u,v,z):
    o=layout['origin']; x=layout['east']; y=layout['north']
    return Vector((o[0]+u*x[0]+v*y[0],o[1]+u*x[1]+v*y[1],z))


def highest(obj,u,v,z0):
    mesh=obj.data
    coords=[obj.matrix_world@v.co for v in mesh.vertices]
    bvh=BVHTree.FromPolygons(coords,[tuple(f.vertices) for f in mesh.polygons])
    p,*meta=bvh.ray_cast(xyz(u,v,z0+2.1),Vector((0,0,-1)),2.1)
    if p is None:
        raise ValueError(f'No mesh on selected fixture at {u}/{v}')
    return p.z-z0


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BASE/'model.blend'),load_ui=False)
    model=bpy.data.collections['Campus_Model']
    obs={o.get('component_id'):o for o in model.all_objects if o.type=='MESH'}
    groups=['toilet-bowl-seat-and-cistern','curved-basin-and-pedestal','basin-faucet-and-waste','shower-head-hose-and-grate']
    counts={suffix:sum(key.endswith(suffix) for key in obs if key) for suffix in groups}
    assert all(count==198 for count in counts.values())
    prefix='L06-WS-03-'; z0=next(row['floor_z_m'] for row in meta['levels'] if row['id']=='L06')
    basin=obs[prefix+groups[1]]; bowl=obs[prefix+groups[0]]
    sink_center=highest(basin,11.16,4.453,z0); sink_rim=highest(basin,11.363,4.460,z0)
    bowl_center=highest(bowl,12.18,4.331,z0); bowl_rim=highest(bowl,12.35,4.332,z0)
    result={'scope':'saved geometric profiles and typical ensuite repetition, not field survey',
            'sample_room_id':'L06-WS-03-BATH','fixture_groups_by_suffix':counts,
            'basin_mesh_faces':len(basin.data.polygons),'toilet_mesh_faces':len(bowl.data.polygons),
            'basin_rim_minus_center_depth_m':round(sink_rim-sink_center,5),'toilet_seat_minus_cavity_depth_m':round(bowl_rim-bowl_center,5),
            'passed':sink_rim-sink_center>.07 and bowl_rim-bowl_center>.08}
    assert result['passed'],result
    (BASE/'独卫洁具保存版回读.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':
    main()
