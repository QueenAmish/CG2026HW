"""Independently sample the saved 219 white model and scene-finish library."""

import argparse
from collections import Counter
import hashlib
import json
from math import cos, sin, pi
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT.parents[1]/"共享"))

import basis219 as b
import check_link
import check_model
import update_review
from exterior219 import FRAMES, WEST_ROOM_DOORS, side_windows
from interior219 import CAR_DECK, CAR_WHEELS, CAR_X
from site219 import WEST_DOOR, Ground


def mesh_index():
    collection = bpy.data.collections["Campus_Model"]
    return {obj["component_id"].split("/",1)[1]:obj for obj in collection.all_objects if obj.type=="MESH"}


def trees(mesh):
    deps = bpy.context.evaluated_depsgraph_get()
    return {key:check_model.make_tree([mesh[key]],deps) for key in mesh}


def shot(tree, origin, local_direction, distance=50.0):
    u,v,q=local_direction
    east,north=b.AXIS
    direction=Vector((u*east-v*north,u*north+v*east,q)).normalized()
    return tree.ray_cast(Vector(b.world(*origin)),direction,distance)[0]


def at_z(tree,u,v, *, below=False, start=None):
    if start is None:
        start=11 if below else 32
    hit=shot(tree,(u,v,start),(0,0,1 if below else -1))
    return None if hit is None else hit.z


def verify_openings(tree):
    counts = {}
    controls = []
    for side,sign in (("north",1),("south",-1)):
        wall=tree[f"wall.hall.{side}"]
        lights=side_windows(sign>0)
        for a,c,lo,hi in lights:
            center=(a+c)*.5
            check_model.check(shot(wall,(center,sign*5.66,(lo+hi)*.5),(0,-sign,0),.76) is None,
                              f"Blocked {side} aperture at {center}")
            struck=shot(wall,(center,sign*5.66,lo-.12),(0,-sign,0),.78)
            check_model.check(struck is not None,f"Missing window skirt at {center}")
            controls.append(abs(b.station(struck.x,struck.y)[1]-sign*5.34))
        counts[side]=len(lights)
    doors=[("roll-up", "wall.hall.east", b.EAST, b.ENTRY_Y, -1),
           ("west-maintenance", "wall.annex-west", b.WEST, WEST_DOOR, 1)]
    doors.extend((f"annex-{i+1}","wall.hall.west",b.JOIN,v,1) for i,(v,_width) in enumerate(WEST_ROOM_DOORS))
    for label,key,u,v,direction in doors:
        for shoulder in (-.28,0,.28):
            for head in (.19,1.15,1.94):
                coll=shot(tree[key],(u-direction*.12,v+shoulder,b.FLOOR+head),(direction,0,0),.58)
                check_model.check(coll is None,f"Blocked saved door mesh {label}, {shoulder}, {head}")
    return {"side_window_openings":counts,"wall_below_window_max_xy_error_m":max(controls),"door_rays":len(doors)*9}


def verify_pool(tree):
    basin=tree["pool.basin-floor"]
    curb=tree["pool.basin-edge"]
    water=tree["pool.water"]
    data=[]
    for u in (7.5,29,65,103.90,105.4,147,181.70,207.4):
        low=at_z(basin,u,0)
        surface=at_z(water,u,0)
        level=3.30 if u<b.DEEP_END else .80
        check_model.check(abs(surface-low-level)<.002,f"Bad depth at {u}: {surface-low}")
        edges=[shot(curb,(u,0,surface-.16),(0,n,0),3.5) for n in (-1,1)]
        width=(edges[1]-edges[0]).length
        check_model.check(abs(width-6.0)<.002,f"Bad clear width at {u}: {width}")
        data.append({"station_m":u,"depth_m":surface-low,"inside_width_m":width})
    mid=(b.POOL_BEGIN+b.POOL_END)/2
    ends=[shot(curb,(mid,0,b.WATER_Z-.40),(n,0,0),104.0) for n in (-1,1)]
    steps=shot(basin,(100,0,b.DEEP_Z+.22),(1,0,0),8.0)
    length=(ends[1]-ends[0]).length
    split=b.station(*steps[:2])[0]
    check_model.check(abs(length-204)<.004 and abs(split-b.DEEP_END)<.004,"Tank length or submerged transition shifted")

    rail, wheel, widths, bearing = [], [], [], []
    for sign,key in ((-1,"south"),(1,"north")):
        rail_head=tree[f"pool.rail-{key}-head"]
        rail_bed=tree[f"pool.rail-{key}-bed"]
        anchor=tree[f"pool.rail-{key}-anchors"]
        v=sign*b.RAIL_V
        for u in (7.3,31.,83.,143.,181.1,205.):
            rail_z=at_z(rail_head,u,v)
            water_z=at_z(water,u,0)
            rail.append(rail_z-water_z)
            inner=shot(curb,(u,sign*4.1,b.FLOOR+.46),(0,-sign,0),1.)
            wall=shot(tree[f"wall.hall.{key}"],(u,sign*4.1,b.FLOOR+.46),(0,sign,0),1.3)
            widths.append((wall-inner).length)
        for u in (b.POOL_BEGIN+.30,b.POOL_END-.30):
            stamp=at_z(anchor,u,v,below=True,start=b.CURB_TOP-.015)
            bed=at_z(rail_bed,u,v)
            found=at_z(curb,u,v)
            plate_bottom=at_z(rail_bed,u,v,below=True,start=b.CURB_TOP-.015)
            bearing.extend([abs(stamp-bed),abs(plate_bottom-found)])
        for u in CAR_WHEELS:
            for off in (-.029,0,.029):
                tread=at_z(tree["pool.carriage-wheels"],u,v+off,below=True,start=b.RAIL_TOP-.023)
                rail_z=at_z(rail_head,u,v+off)
                wheel.append((abs(tread-rail_z),(u,v+off)))
    worst_landing=max(wheel,key=lambda row:row[0])
    check_model.check(max(abs(h-.297) for h in rail)<.002,"Water-to-rail height drift")
    check_model.check(min(widths)>1.617 and worst_landing[0]<.002 and max(bearing)<.002,"Walkway or wheel bearing failed")
    return {"length_m":length,"deep_to_shallow_station_m":split,"water_and_depth_checks":data,
            "walkway_width_min_m":min(widths),"rail_above_water_m_range":[min(rail),max(rail)],
            "wheel_to_track_samples":len(wheel),"wheel_track_worst_difference_m":worst_landing[0],
            "wheel_track_worst_station_offset":worst_landing[1],"track_plate_contact_checks":len(bearing),
            "track_plate_max_difference_m":max(bearing)}


def verify_site(tree,mesh):
    ground=Ground()
    patch=tree["site.patch"]
    outside=next(obj for obj in bpy.context.scene.objects if obj.get("local_reference"))
    context=check_model.make_tree([outside],bpy.context.evaluated_depsgraph_get())
    shift=.002
    edge=[]
    for u in range(-11,222,3):
        for sign,v in ((-1,b.Y_SITE[0]),(1,b.Y_SITE[1])):
            edge.append((u,v-sign*shift,u,v+sign*shift))
    for i in range(1,23):
        v=b.Y_SITE[0]+i*(b.Y_SITE[1]-b.Y_SITE[0])/23
        for sign,u in ((-1,b.X_SITE[0]),(1,b.X_SITE[1])):
            edge.append((u-sign*shift,v,u+sign*shift,v))
    gaps=[]
    for a,c,u,v in edge:
        live=at_z(patch,a,c)
        frozen=at_z(context,u,v)
        check_model.check(live is not None and frozen is not None,f"Missing seam-side mesh {(a,c,u,v)}")
        gaps.append((abs(live-frozen),(a,c)))
    worst=max(gaps)
    check_model.check(worst[0]<.03,"Site seam height differs by over 0.03 m")

    # From just outside each straight wall run, hit the saved concrete toe above the actual patch.
    feet=[]
    for station in (-2.9,-1.5,1.8,3.82,*range(5,212,3)):
        low="wall.annex-south" if station<b.JOIN else "wall.hall.south"
        high="wall.annex-north" if station<b.JOIN else "wall.hall.north"
        for key,v,sign in ((low,b.SOUTH,-1),(high,b.ANNEX_NORTH if station<b.JOIN else b.NORTH,1)):
            feet.append((key,station,v,0,sign))
    for side,points,u,sign in (("wall.hall.east",(-4.77,-3.4,-.5,1.2,3.1,4.65), b.EAST,1),
                               ("wall.annex-west",(-4.8,-3.50,-2.53,-1.53,0,2.73),b.WEST,-1),
                               ("wall.hall.west",(3.35,4.10,4.83),b.JOIN,-1)):
        for v in points:
            feet.append((side,u,v,sign,0))
    above=[]
    inside=[]
    footings={key:min((mesh[key].matrix_world@vert.co).z for vert in mesh[key].data.vertices)
              for key in {item[0] for item in feet}}
    for key,u,v,dx,dy in feet:
        sample=(u+.016*dx,v+.016*dy)
        top=at_z(patch,*sample)
        check_model.check(top is not None,f"No patch outside wall {key} at {(u,v)}")
        foot=footings[key]
        toe=shot(tree[key],(*sample,top+.018),(-dx,-dy,0),.36)
        threshold=(key=="wall.hall.east" and abs(v-b.ENTRY_Y)<b.ENTRY_WIDTH/2)
        if not threshold:
            check_model.check(toe is not None and top-foot>.03,f"Open toe at {key} {(u,v)}")
        above.append((top-foot,(u,v)))
        inside.append(at_z(patch,u-.021*dx,v-.021*dy))
        check_model.check(abs(ground.frozen_z(*sample)-top)<.28,"Foot grade shifted unexpectedly")
    check_model.check(all(z is None for z in inside),"Display terrain penetrates the building void")
    return {"boundary_pair_count":len(edge),"max_world_seam_m":worst[0],"worst_station_offset":worst[1],
            "supported_wall_toe_samples":len(feet),"minimum_wall_embedment_below_grade_m":min(above)[0],
            "interior_terrain_intrusions":sum(z is not None for z in inside)}


def verify_closed(mesh):
    edges, totals = Counter(), {}
    check = ("roof.hall.sheet", "roof.hall.gutters", "roof.hall.drainage", "hall.trusses", "hall.ties", "pool.carriage-guard",
             "pool.basin-floor", "pool.rail-south-head", "pool.rail-north-head", "room.service-pump")
    for key in check:
        edges.clear()
        for poly in mesh[key].data.polygons:
            edges.update(poly.edge_keys)
        open_edges=sum(n!=2 for n in edges.values())
        check_model.check(not open_edges,f"Section topology open at {key}: {open_edges}")
        totals[key]={"edges":len(edges),"nonmanifold_edges":open_edges}
    return totals


def verify_envelope(tree):
    roof=tree["roof.hall.sheet"]
    elevations=[]
    for u in (8.2,31.2,87.0,135.65,170.0,210.2):
        for v in (-5.57,-3.06,0,3.06,5.57):
            raised=at_z(roof,u,v)
            check_model.check(abs(raised-b.roof_z(v))<.0275,f"Missing or shifted roof panel {(u,v)}")
            elevations.append((u,v,raised))
    bearing=[]
    for u in FRAMES[::6]:
        for y in (-5.12,5.12):
            top=at_z(tree["roof.hall.eave-bearing"],u,y)
            underside=at_z(roof,u,y,below=True,start=top-.2)
            bearing.append(abs(top-underside))
    check_model.check(max(bearing)<.003,"Roof eave bearing gap")
    return {"roof_elevation_at_stations":elevations,"roof_wall_bearing_count":len(bearing),
            "roof_wall_max_bearing_gap_m":max(bearing)}


def verify_joints(tree):
    thresholds=[("hall.east","east-threshold",b.EAST-b.WALL/2,b.ENTRY_Y),
                ("annex-west","west-annex-threshold",b.WEST+b.WALL/2,WEST_DOOR),
                ("hall.west","control-threshold",b.JOIN+b.WALL/2,WEST_ROOM_DOORS[0][0]),
                ("hall.west","service-threshold",b.JOIN+b.WALL/2,WEST_ROOM_DOORS[1][0])]
    draft=[]
    for wall,floor,u,v in thresholds:
        for dv in (-.28,0,.28):
            slab=at_z(tree[f"floor.{floor}"],u,v+dv,start=b.FLOOR+.15)
            sill=at_z(tree[f"wall.{wall}"],u,v+dv,start=b.FLOOR-.02)
            draft.append(abs((slab-sill)-b.SLAB))
    check_model.check(max(draft)<.003,"Threshold slab and wall recess no longer match")

    bearing=[]
    for x in FRAMES[::7]:
        for y in (-3.05,-1.56,0,1.56,3.05):
            chord=at_z(tree["hall.trusses"],x,y)
            under_purlin=at_z(tree["hall.purlins"],x,y,below=True,start=chord-.25)
            bearing.append((chord-under_purlin,(x,y)))
    check_model.check(min(bearing)[0]>0.007 and max(bearing)[0]<.017,"Roof frame and purlin lost its seated connection")

    handrail=tree["pool.carriage-guard"]
    # Read the outer raised surface of the bent tube through three actual bend arcs.
    radius=.13
    left=CAR_X-2.94+.25
    right=CAR_X+2.94-.27
    arcs=((left+radius,-2.84+radius,-pi/2,-pi),(left+radius,2.84-radius,pi,pi/2),
          (right-radius,-2.84+radius,0,-pi/2))
    bends=[]
    for u,v,a,c in arcs:
        for i in (1,2,3,4,5):
            angle=a+(c-a)*i/6
            x,y=u+radius*cos(angle),v+radius*sin(angle)
            top=at_z(handrail,x,y)
            return_surface=at_z(handrail,x,y,below=True,start=CAR_DECK+.970)
            bends.append((top-return_surface,(x,y)))
    check_model.check(min(bends)[0]>.064 and max(bends)[0]<.068,"Bent railing cross-section has a gap or drift")
    return {"threshold_checks":len(draft),"threshold_recess_max_difference_m":max(draft),
            "truss_purlin_contacts":len(bearing),"min_seating_depth_m":min(bearing)[0],
            "bend_sections":len(bends),"min_bend_diameter_m":min(bends)[0],
            "min_bend_diameter_station_offset":min(bends)[1]}


def mesh_fingerprints(mesh):
    hashes={}
    for key,obj in mesh.items():
        digest=hashlib.sha256()
        for row in obj.matrix_world:
            digest.update(struct.pack("<4f",*row))
        for vertex in obj.data.vertices:
            digest.update(struct.pack("<3f",*vertex.co))
        for poly in obj.data.polygons:
            digest.update(struct.pack(f"<{len(poly.vertices)+1}I",len(poly.vertices),*poly.vertices))
        hashes[key]=digest.hexdigest()
    return hashes


def check_scene(white):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/"scene.blend"),load_ui=False)
    keys=("R172_Out_000103","R172_In_000103")
    meshes=mesh_index()
    groups={name:len(bpy.data.collections[name].all_objects) for name in keys}
    check_model.check(sum(groups.values())==len(white),"PBR groups are missing objects or overlap")
    check_model.check(white==mesh_fingerprints(meshes),"Geometry differs between white and PBR copies")
    return {"collections":groups,"mesh_geometry_equal":len(white),
            "procedural_materials_only":all(slot.material and "场景" in slot.material.name
                                            for obj in meshes.values() for slot in obj.material_slots)}


def write_report(file,document):
    file.write_text(json.dumps(document,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-images",action="store_true")
    parser.add_argument("--link-with",type=Path)
    parser.add_argument("--output",type=Path,default=ROOT/"制作回读.json")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    shared=check_model.validate(ROOT,args.skip_images)
    mesh=mesh_index()
    tree=trees(mesh)
    report={"passed":True,"scope":"pre-integration author readback","shared":shared,"apertures":verify_openings(tree),
            "pool":verify_pool(tree),"terrain":verify_site(tree,mesh),"roof":verify_envelope(tree),
            "closed_components":verify_closed(mesh),"joints":verify_joints(tree)}
    report["scene_library"]=check_scene(mesh_fingerprints(mesh))
    check_model.check(report["scene_library"]["procedural_materials_only"],"Scene library has unset finishes")
    if args.link_with:
        report["append_to_v01"]=check_link.test([ROOT,args.link_with.resolve()])
    report["sha256"]={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
                      for name in ("model.blend","scene.blend","model.json","evidence.json","campus_input.json","terrain_input.json.gz")}
    report["frozen_inputs_sha256"]=update_review.current_fingerprints(ROOT.parents[1])
    report["visual_sha256"]={file.name:hashlib.sha256(file.read_bytes()).hexdigest()
                             for file in sorted((ROOT/"visual").glob("*.png"))}
    write_report(args.output,report)
    print(json.dumps({"passed":True,"opens":report["apertures"],"site":report["terrain"],
                      "library":report["scene_library"]},ensure_ascii=False))
