"""Independently read roof plant supports and external openings from the final Blender save."""

import json
from hashlib import sha256
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE/'reference')]
from registration import SiteFrame


def bvh(objects):
    points=[]
    polygons=[]
    for obj in objects:
        start=len(points)
        points.extend(obj.matrix_world@v.co for v in obj.data.vertices)
        polygons.extend(tuple(start+i for i in p.vertices) for p in obj.data.polygons)
    return BVHTree.FromPolygons(points,polygons)


def report(root):
    doc=json.loads((root/'model.json').read_text('utf-8'))
    frozen=json.loads((root/'campus_input.json').read_text('utf-8'))
    frame=SiteFrame(frozen['frozen_plan'],doc['geometry_design_variant'])
    bpy.ops.wm.open_mainfile(filepath=str(root/'model.blend'),load_ui=False)
    bpy.context.view_layer.update()
    objects={obj['component_id']:obj for obj in bpy.data.collections['Campus_Model'].all_objects}
    roof=bvh([objects['roof-structure-deck']])
    anchors=[]
    for row in doc['roof_mesh_support_checks']:
        x,y,z=row['xyz_local']
        obj=objects[row['component_id']]
        world_center=Vector(frame.xyz((x,y,z)))
        own=bvh([obj]); loc,_,_,err=own.find_nearest(world_center,.080)
        deck,_,_,_=roof.ray_cast(world_center+Vector((0,0,.06)),(0,0,-1),.14)
        assert loc is not None and deck is not None and err<.030,(row,err)
        assert abs(loc.z-deck.z)<.030,(row,loc.z,deck.z)
        anchors.append({**row,'control_error_m':round(err,7),'joint_gap_m':round(abs(loc.z-deck.z),7)})
    sky=[]
    z=doc['levels'][3]['floor_z_m']
    corridor=frame.spine
    wall=bvh([objects['L4-north-belt-masonry']])
    along_third=26.34 if frozen['part_id'].endswith('060') else 22.1
    for x in (11.47,16.52,along_third,31.65):
        world=Vector(frame.xyz((x,corridor+.75,z+1.58)))
        inward=(Vector(frame.xyz((x,corridor-.01,z+1.58)))-world).normalized()
        hit,*_=wall.ray_cast(world,inward,.962)
        assert hit is None,(x,hit)
        sky.append([x,corridor,z+1.58])
    north_z=doc['design_display_elevations_m']['main_roof']
    top=bvh([objects['roof-water-tank']])
    frame_plant=bvh([objects['roof-water-tank-bearing-frame']])
    stay=[p for p in doc['roof_mesh_support_checks'] if p['id'].startswith('roof-tank-')]
    x=sum(p['xyz_local'][0] for p in stay)/len(stay)
    y=sum(p['xyz_local'][1] for p in stay)/len(stay)
    gap=[]
    for dx,dy in [(-.26,-.45),(.26,.45)]:
        p=Vector(frame.xyz((x+dx,y+dy,north_z+.43)))
        a,*_=top.ray_cast(p,(0,0,1),.14)
        b,*_=frame_plant.ray_cast(p+Vector((0,0,.13)),(0,0,-1),.19)
        assert a is not None and b is not None and abs(a.z-b.z)<.03,(x,y,dx,dy,a,b)
        gap.append(round(a.z-b.z,4))
    result={'passed':True,'saved_blend_sha256':sha256((root/'model.blend').read_bytes()).hexdigest(),
            'roof_support_contacts':anchors,'physical_north_arcade_openings_l4':sky,
            'tank_bearing_signed_gap_m':gap,
            'mesh_objects':len(objects),'modeled_levels':len(doc['levels']),
            'designed_beds':doc['dorm_capacity_basis']['design_beds']}
    (root/'屋面与开间专项回读.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(result)


if __name__=='__main__':report(Path(sys.argv[-1]).resolve())
