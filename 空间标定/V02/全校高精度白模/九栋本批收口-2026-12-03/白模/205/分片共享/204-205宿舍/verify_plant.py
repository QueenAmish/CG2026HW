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
    tank_assembly = doc.get("roof_tank_assembly")
    points = (tank_assembly["bearing_contacts_local_m"] if tank_assembly else
              [(x-.26,y-.45,north_z+.491),(x+.26,y+.45,north_z+.491)])
    gap=[]
    for u,v,bearing_z in points:
        p=Vector(frame.xyz((u,v,bearing_z)))
        a,*_=top.ray_cast(p-Vector((0,0,.06)),(0,0,1),.14)
        b,*_=frame_plant.ray_cast(p+Vector((0,0,.07)),(0,0,-1),.14)
        assert a is not None and b is not None and abs(a.z-b.z)<.03,(u,v,a,b)
        gap.append(round(a.z-b.z,4))
    extra = {}
    if tank_assembly:
        shoes = bvh([objects["roof-water-tank-pipe-shoes"]])
        pipes = bvh([objects["roof-water-tank-pipes"]])
        pipe_gaps = []
        for u,v,_ in tank_assembly["uprights"]:
            p=Vector(frame.xyz((u,v,north_z)))
            a,*_=pipes.ray_cast(p,(0,0,1),.15)
            b,*_=shoes.ray_cast(p+Vector((0,0,.14)),(0,0,-1),.14)
            assert a is not None and b is not None and abs(a.z-b.z)<.030,(u,v,a,b)
            pipe_gaps.append(round(a.z-b.z,4))
        tank=objects["roof-water-tank"]
        highest=max((tank.matrix_world@v.co).z for v in tank.data.vertices)
        highest_error=abs(highest-tank_assembly["highest_elevation_m"])
        assert highest_error<.01,highest_error
        seat=objects["roof-water-tank-bearing-frame"]
        rack=objects["roof-east-rack-raised-frame"]
        assert not bvh([seat]).overlap(bvh([rack])), "East rack intrudes into tank seat"
        extra={
            "pipe_shoe_signed_gap_m":pipe_gaps,
            "tank_top_world_z_m":highest,
            "tank_top_mesh_roundtrip_m":highest_error,
            "east_rack_seat_intersection_count":0,
        }
    result={'passed':True,'saved_blend_sha256':sha256((root/'model.blend').read_bytes()).hexdigest(),
            'roof_support_contacts':anchors,'physical_north_arcade_openings_l4':sky,
            'tank_bearing_signed_gap_m':gap,
            'mesh_objects':len(objects),'modeled_levels':len(doc['levels']),
            'designed_beds':doc['dorm_capacity_basis']['design_beds'],**extra}
    (root/'屋面与开间专项回读.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(result)


if __name__=='__main__':report(Path(sys.argv[-1]).resolve())
