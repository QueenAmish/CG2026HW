"""Reopen the deliverable and identify geometry at route and room acceptance samples."""
import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from geometry import DISPLAY_Z_OFFSET, Z, local, world


def tree(objects):
    names, points, faces = [], [], []
    for obj in objects:
        start = len(points)
        points.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        for f in obj.data.polygons:
            faces.append([start + j for j in f.vertices])
            names.append(obj["component_id"])
    return BVHTree.FromPolygons(points, faces), names


def west_facade(objects,model):
    by_id={o.get("component_id"):o for o in objects}
    east=Vector(model["orientation"]["unit_east"])
    center=(11.511+34.650)/2
    rise=Z[1]-Z[0]
    local_depth_values={}
    definitions=(
        ("arcade_front","W-ARCADE-WALL",16.06,18.62,-1.01),
        ("arcade_rear_wall","W-FOYER-RECESSED-WALL",16.06,18.62,1.50),
        ("arcade_rear_glazing","W-ARCADE-RECESSED-W2-GLASS",17.84,18.62,1.69),
        ("central_wall_front","W-CENTRAL-PROJECTING-MASONRY",center,25.17,-.66),
        ("recessed_wall","W-RECESSED-S-L4-WALL",14.62,26.71,.33),
        ("ribbon_body","W-RIBBON-SOLID-GLAZING-BODY",15.13,30.24,-1.03),
        ("ribbon_beam","W-RIBBON-PROJECTING-CONTINUOUS-BEAM",15.13,29.62,-1.061),
    )
    for key,component,y,z,expected in definitions:
        bvh,_=tree([by_id[component]])
        p=bvh.ray_cast(world(-4.5,y,z+rise),east,8)[0]
        x=None if p is None else local(*p)[0]
        local_depth_values[key]={"component_id":component,"local_x_m":x,"probe_y_m":y,
                                 "probe_z_m":z+rise+DISPLAY_Z_OFFSET,"expected_x_m":expected,
                                 "coordinate_readback_pass":x is not None and abs(x-expected)<=.020}
    dp={
        label:local_depth_values[back]["local_x_m"]-local_depth_values[front]["local_x_m"]
        for label,front,back in (
            ("arcade_clear_front_to_window_wall","arcade_front","arcade_rear_wall"),
            ("central_wall_projection_from_window_wall","central_wall_front","recessed_wall"),
            ("ribbon_body_projection_from_window_wall","ribbon_body","recessed_wall"),
            ("ribbon_beam_projection_from_window_wall","ribbon_beam","recessed_wall"),
        ) if local_depth_values[front]["local_x_m"] is not None
          and local_depth_values[back]["local_x_m"] is not None
    }
    beam,_=tree([by_id["W-RIBBON-PROJECTING-CONTINUOUS-BEAM"]])
    soffit_hits=[]
    for y in (12.50,14.65,17.55,19.12,23.09,26.97,29.53,32.16,33.60):
        p=beam.ray_cast(world(-.82,y,28.97+rise),(0,0,1),1.05)[0]
        soffit_hits.append(None if p is None else p.z)
    pier_data=[]
    for side in ("S","N"):
        for index in (1,2):
            key=f"W-RECESSED-{side}-CONTINUOUS-PIER-{index}"
            obj=by_id[key]
            coords=[local(*(obj.matrix_world@v.co)) for v in obj.data.vertices]
            low=min(z for x,y,z in coords)
            high=max(z for x,y,z in coords)
            mid=(min(y for x,y,z in coords)+max(y for x,y,z in coords))*.5
            adj={v.index:set() for v in obj.data.vertices}
            for edge in obj.data.edges:
                a,c=edge.vertices
                adj[a].add(c)
                adj[c].add(a)
            remain=set(adj)
            components=0
            while remain:
                components+=1
                queue=[remain.pop()]
                while queue:
                    which=queue.pop()
                    found=remain & adj[which]
                    remain-=found
                    queue.extend(found)
            core,_=tree([obj])
            ledge,_=tree([by_id[f"W-RECESSED-{side}-ARCADE-DECK-TO-PIER"]])
            bearing,_=tree([by_id[f"W-RECESSED-{side}-BEAM-BEARING-{index}"]])
            samples=[20.68+rise+i*.137 for i in range(65)]
            hits=[core.ray_cast(world(-2.3,mid,z),east,5)[0] for z in samples]
            pier_data.append({"component_id":key,"base_z_m":low+DISPLAY_Z_OFFSET,"head_z_m":high+DISPLAY_Z_OFFSET,
                              "connected_mesh_pieces":components,"uninterrupted_ray_stations":sum(p is not None for p in hits),
                              "lower_ledge_mesh_intersection":bool(core.overlap(ledge)),
                              "upper_bearing_mesh_intersection":bool(core.overlap(bearing))})
    passing=(all(r["coordinate_readback_pass"] for r in local_depth_values.values())
             and len(dp)==4 and min(dp.values())>.90 and dp["arcade_clear_front_to_window_wall"]>2.47
             and all(p is not None and abs(p-(29.507+rise+DISPLAY_Z_OFFSET))<.009 for p in soffit_hits)
             and all(r["connected_mesh_pieces"]==1 and r["uninterrupted_ray_stations"]==65
                     and r["lower_ledge_mesh_intersection"] and r["upper_bearing_mesh_intersection"] for r in pier_data))
    return {"passed":passing,"evidence_state":"photo_estimated",
            "saved_depth_probes":local_depth_values,"saved_wall_plane_differences_m":dp,
            "ribbon_underside_z_m_from_saved_mesh":soffit_hits,"pier_continuity":pier_data}


def gallery_checks(objects):
    support_objects=[o for o in objects if o.get("walk_role") in ("support", "both")]
    support,support_names=tree(support_objects)
    result=[]
    for side, entrance_y, station_y, direction in (
        ("N",34.16,35.90,1),("S",11.98,9.65,-1),("C",8.35,6.35,-1)
    ):
        for level in range(2, 7 if side=="C" else 8):
            if side=="S" and level in (2,7):
                continue
            z=Z[level-1]
            prefix=f"E-{side}-GALLERY-L{level}-"
            front, names=tree([o for o in objects if o["component_id"].startswith(prefix)
                              and o.get("walk_role")=="obstacle"])
            back, back_names=tree([o for o in objects if o.get("level")==f"L{level}"
                                   and "-PARTITION-" in o["component_id"] and o.get("role")=="wall"])
            samples=[]
            for coordinate in (12.56,15.12,17.38,19.74,21.90,24.37,27.50,29.90,31.93):
                point=(entrance_y,coordinate) if side=="C" else (coordinate,entrance_y)
                lane=(station_y,coordinate) if side=="C" else (coordinate,station_y)
                end=(point[0]+direction,point[1]) if side=="C" else (point[0],point[1]+direction)
                axis=Vector(world(*end,0))-Vector(world(*point,0))
                axis.normalize()
                lo,_,lo_id,_=front.ray_cast(world(*point,z+.997),axis,1.5)
                hi,_,_,_=front.ray_cast(world(*point,z+1.54),axis,1.5)
                rear,_,rear_id,_=back.ray_cast(world(*point,z+1.54),axis,5.0)
                ground,_,g_id,_=support.ray_cast(world(*lane,z+.08),(0,0,-1),.25)
                difference=None if ground is None else abs(ground.z-(z+DISPLAY_Z_OFFSET))
                if lo is None or hi is not None or rear is None or difference is None or difference>.03:
                    continue
                gap=(rear-Vector((lo.x,lo.y,rear.z))).length
                if "GUARDRAIL" in names[lo_id] and gap>1.9:
                    samples.append({"local_station_m":coordinate,
                                    "back_wall_component_id":back_names[rear_id],
                                    "clear_recess_m":gap,"support_component_id":support_names[g_id],
                                    "support_difference_m":difference})
            result.append({"side":side,"level":level,"passed":len(samples)>=2,"samples":samples})
    profile=[]
    for level in range(5,8):
        subset=[o for o in objects if o["component_id"].startswith(f"E-N-GALLERY-L{level}-")
                and o.get("walk_role")=="obstacle"]
        edge,edge_ids=tree(subset)
        z=Z[level-1]
        hits={"upper_jamb":0,"cap_rail":0,"infill_hits":0,"infill_openings":0}
        axis=Vector(world(1,1,0))-Vector(world(1,0,0))
        axis.normalize()
        for position in (.17+i*.139 for i in range(180)):
            x=8.25+position
            high=edge.ray_cast(world(x,34.21,z+1.74),axis,.87)[0]
            cap=edge.ray_cast(world(x,34.21,z+.99),axis,.87)[0]
            infill=edge.ray_cast(world(x,34.21,z+.44),axis,.87)[0]
            hits["upper_jamb"]+=int(high is not None)
            hits["cap_rail"]+=int(cap is not None)
            hits["infill_hits"]+=int(infill is not None)
            hits["infill_openings"]+=int(infill is None)
        profile.append({"level":level,"samples":180,**hits,
                        "passed":hits["upper_jamb"]<=3 and hits["cap_rail"]>=174
                                 and hits["infill_hits"]>=18 and hits["infill_openings"]>=75})
    passed=all(r["passed"] for r in result) and all(r["passed"] for r in profile)
    lights=[o["component_id"] for o in objects if "-LOW-GALLERY-LIGHT-GLASS" in o["component_id"]]
    windows_ok=sorted(lights)==["L6-N-ARCHIVE-PARTITION-S-LOW-GALLERY-LIGHT-GLASS",
                                "L6-N-MEETING-PARTITION-S-LOW-GALLERY-LIGHT-GLASS"]
    return {"passed":passed and windows_ok,"open_bay_support_and_backwall":result,
            "north_upper_railing_profile":profile,"north_l6_recessed_lights":lights}



def roof_checks(objects):
    index={o["component_id"]:o for o in objects}
    def elevations(key):
        obj=index[key]
        return [local(*(obj.matrix_world@v.co))[2] for v in obj.data.vertices]
    terrace=max(elevations("ROOF-WEST-TERRACE-FLAT-DECK"))
    wings=[max(elevations(f"ROOF-{side}-FLAT-DECK")) for side in ("N","S")]
    octagon=max(elevations("ROOF-S-OCT-FLAT-DECK"))
    eave=elevations("ROOF-WEST-EAVE")
    fold_extents={}
    for wing in ("N","S"):
        pts=[local(*(obj.matrix_world@v.co)) for key,obj in index.items()
             if key.startswith(f"W-{wing}-FOLD-") and key.endswith("-L7-MASONRY")
             for v in obj.data.vertices]
        fold_extents[wing]=max(p[0] for p in pts)-min(p[0] for p in pts)
    return {"passed":all(3.02<z-terrace<3.55 for z in wings) and abs(octagon-Z[2])<.01
                     and max(eave)-min(eave)>.75 and min(fold_extents.values())>.70,
            "terrace_z_m":terrace+DISPLAY_Z_OFFSET,
            "wing_flat_z_m":[z+DISPLAY_Z_OFFSET for z in wings],
            "annex_flat_z_m":octagon+DISPLAY_Z_OFFSET,
            "west_tiled_eave_vertical_extent_m":max(eave)-min(eave),
            "western_wing_masonry_depth_ranges_m":fold_extents}


def ground_access_and_303(objects,model):
    index={o["component_id"]:o for o in objects}
    path_map={item["id"]:item for item in model["paths"]}
    def extent(obj):
        points=[local(*(obj.matrix_world@vertex.co)) for vertex in obj.data.vertices]
        return [max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)]
    room="L3-303"
    floor=index[room+"-WOOD-FINISH"]
    size=extent(floor)
    lights=[name for name in index if name.startswith(room+"-RECESSED-OVAL-LIGHT-")]
    curtains=[name for name in index if name.startswith(room+"-") and "-CURTAIN-" in name]
    desks=[item for item in objects if item.get("room_id")==room and item.get("movable")
           and "-TABLE-" in item["component_id"]]
    chair_count=sum(1 for item in objects if item.get("room_id")==room and item.get("movable")
                    and "-CHAIR-" in item["component_id"])
    deck,_=tree([floor])
    support_errors=[]
    for desk in desks:
        p=desk.matrix_world.translation
        foot=min((desk.matrix_world@v.co).z for v in desk.data.vertices)
        hit=deck.ray_cast(Vector((p.x,p.y,foot+.12)),(0,0,-1),.258)[0]
        support_errors.append(None if hit is None else abs(hit.z-foot))
    court=[]
    for side,route_id,gate_x,gate_y,end in (
        ("N","EAST-COURT-TO-NORTH-STAIR",24.30,34.652,"NORTH-STAIR-L1-TREADS-AND-MIDLANDING"),
        ("S","EAST-COURT-TO-SOUTH-STAIR",25.68,11.508,"SOUTH-STAIR-L1-TREADS-AND-MIDLANDING")
    ):
        shell,_=tree([index[f"E-{side}-COURT-L1-MASONRY-OPENING"]])
        sign=1 if side=="N" else -1
        out=Vector(world(1,sign,0))-Vector(world(1,0,0))
        center=world(gate_x,gate_y-.38*sign,Z[0]+1.28)
        shoulders=[shell.ray_cast(world(gate_x+dx,gate_y-.38*sign,Z[0]+1.28),out,.84)[0]
                   is None for dx in (0.,-.33,.33)]
        margin=shell.ray_cast(world(gate_x,gate_y-.38*sign,Z[0]+2.36),out,.84)[0] is not None
        endpoint=Vector(path_map[route_id]["points"][-1])
        flight,_=tree([index[end]])
        first_riser=flight.ray_cast(endpoint+Vector((0,0,.11)),out,1.3)[0] is not None
        court.append({"wing":side,"real_threshold_opening":all(shoulders) and margin,
                      "route_stations":len(path_map[route_id]["points"]),"end_stair":end,
                      "first_stair_riser_ahead":first_riser})
    room_ok=(size[0]>13.45 and size[1]>6.10 and len(lights)==4 and len(curtains)>=4
             and len(desks)>=16 and chair_count>=20
             and all(delta is not None and delta<=.03 for delta in support_errors))
    return {"passed":room_ok and all(r["real_threshold_opening"] and r["first_stair_riser_ahead"] for r in court)
                         and "SITE-COURT-LOW-TRANSITION" not in index,
            "courtyard_two_wing_routes":court,
            "room_303":{"walkable_room_span_from_floor_m":size[:2],"ceiling_wells":lights,
                        "curtain_meshes":len(curtains),"movable_tables":len(desks),"movable_chairs":chair_count,
                        "entry_to_center_stations":len(path_map["L3-303-TO-OPEN-CENTRE"]["points"]),
                        "maximum_table_support_gap_m":None if None in support_errors else max(support_errors)}}


def validate(verbose,output):
    path=ROOT/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    model=json.loads((ROOT/"model.json").read_text(encoding="utf8"))
    details=json.loads((ROOT/"detail_sample_points.json").read_text(encoding="utf8"))
    objects=list(bpy.data.collections["Campus_Model"].all_objects)
    bvh,names=tree([obj for obj in objects if obj.get("walk_role") in ("obstacle","both")])
    support,snames=tree([obj for obj in objects if obj.get("walk_role") in ("support","both")])
    errors,stats={},Counter()

    def support_error(p):
        pos,_,idx,_=support.ray_cast(p+Vector((0,0,.08)),(0,0,-1),.25)
        return (None,None) if pos is None else (abs(p.z-pos.z),snames[idx])

    for row in model["paths"]:
        coords=[Vector(p) for p in row["points"]]
        for i,p in enumerate(coords,1):
            error, source=support_error(p)
            if error is None or error>.03:
                desc=(row["id"],"support",round(error,4) if error is not None else None,source)
                errors.setdefault(desc,[i,tuple(round(s,3) for s in local(*p))])
        for i,(a,b) in enumerate(zip(coords,coords[1:]),1):
            diff=b-a
            if diff.length<.00001:
                continue
            side=Vector((-diff.y,diff.x,0))
            if side.length:
                side.normalize()
            for shoulder in (0,row["clearance_m"],-row["clearance_m"]):
                for height in (.64,1.48):
                    pos,_,idx,_=bvh.ray_cast(a+side*shoulder+Vector((0,0,height)),diff.normalized(),diff.length)
                    if pos is not None:
                        key=(row["id"],"collision",names[idx])
                        errors.setdefault(key,[i,tuple(round(s,3) for s in local(*pos)),shoulder,height])
    for k,v in errors.items():
        stats[k[1]]+=1
        if verbose:
            print(k,v)
    seats=[obj for obj in objects if obj.get("room_id")=="L2-206" and obj.get("seat_index")]
    tread_errors=[]
    for obj in seats:
        index=obj["seat_index"]
        xyz=Vector(world(*details["aud206_seat_feet_local"][index-1]))
        expected_min=min((obj.matrix_world@v.co).z for v in obj.data.vertices)
        diff, name=support_error(xyz)
        if diff is None or diff>.03 or abs(xyz.z-expected_min)>.01:
            tread_errors.append([index,diff,name,abs(xyz.z-expected_min)])
    keys=[obj for obj in objects if obj.get("room_id")=="L3-301" and obj.get("piano_kind")]
    stage_xyz=Vector(world(*details["aud206_stage_support_local"]))
    stage_error,stage_component=support_error(stage_xyz)
    decks,d_names=tree([o for o in objects if o["component_id"].endswith("-DECK")
                        and o["role"]=="floor"])
    courtyard_hits=[]
    for x in (10.3,14.0,18.5,23.0,27.0,31.7):
        for y in (13.2,16.8,21.0,26.5,31.7,33.5):
            hit,_,idx,_=decks.ray_cast(world(x,y,44),(0,0,-1),27.55)
            if hit is not None:
                courtyard_hits.append({"local_xy":[x,y],"component":d_names[idx]})
    arcade_obj=next(o for o in objects if o["component_id"]=="W-ARCADE-WALL")
    masonry,_=tree([arcade_obj])
    span_center=(11.511+34.650)/2
    arch_tests=[]
    for label,y,z,open_ in (
        ("south_arch_1",14.17,18.97,True),("south_arch_2",18.02,19.25,True),
        ("north_arch_1",28.14,19.25,True),("north_arch_2",32.02,18.97,True),
        ("door_clear_center",span_center,18.20,True),
        ("solid_between_arches",16.06,18.97,False),
        ("solid_over_arch",14.17,20.10,False),
    ):
        hit=masonry.ray_cast(world(-1.3,y,z+Z[1]-Z[0]),Vector(world(1,0,0))-Vector(world(0,0,0)),2.9)[0]
        arch_tests.append({"test":label,"expected_masonry_opening":open_,"pass":(hit is None)==open_})
    ids={o["component_id"] for o in objects}
    acoustic=["L7-701-PARTITION-E-DOUBLE-OBSERVATION-FRAME","L7-702-PHYSICAL-MIXING-CONSOLE",
              "L7-701-MIC-AND-TRIPOD-1","L2-206-PROJECTOR","L2-206-FRONT-ACOUSTIC-SLATS",
              "L2-206-GRAND-PIANO","L2-206-LECTERN-AND-MIC"]
    item_missing=[item for item in acoustic if item not in ids]
    west_route=next(r for r in model["paths"] if r["id"]=="WEST-ENTRY-TO-L2-FOYER")
    approach=[Vector(p) for p in west_route["points"] if local(*p)[0]<-3.32]
    footprint=[support.ray_cast(p+Vector((0,0,.08)),(0,0,-1),.25)[0] for p in approach]
    slopes=[]
    for a,b in zip(footprint,footprint[1:]):
        if a is not None and b is not None:
            run=math.hypot(a.x-b.x,a.y-b.y)
            if run>=.075:
                slopes.append((b.z-a.z)/run)
    site,s_names=tree([o for o in objects if o.get("role")=="site"])
    duplicate_hits=[]
    for x in (11.4,16.1,23.3,31.4):
        for y in (13.1,17.2,29.3,32.8):
            first=site.ray_cast(world(x,y,55),(0,0,-1),50)[0]
            second=None if first is None else site.ray_cast(first-Vector((0,0,.002)),(0,0,-1),3)[0]
            if first is None or second is not None:
                duplicate_hits.append([x,y])
    terrain={"max_walkway_uphill_grade":max(slopes),"max_walkway_absolute_grade":max(map(abs,slopes)),
             "walkway_segments":len(slopes),"single_terrain_component_ids":sorted(set(s_names)),
             "duplicate_or_missing_ground_probes":duplicate_hits,"ground_probe_count":16}
    site_pass=(len(slopes)>=35 and max(map(abs,slopes))<.10 and not duplicate_hits)
    report={"passed":not (errors or tread_errors or courtyard_hits or item_missing
                            or len(seats)!=154 or len({o["seat_index"] for o in seats})!=154
                            or any(not row["pass"] for row in arch_tests)
                            or stage_error is None or stage_error>.03),
            "part_id":model["part_id"],"routes":len(model["paths"]),"route_issues":stats,
            "seats":len(seats),"seat_indexes_unique":len({obj["seat_index"] for obj in seats}),
            "seat_support_errors":tread_errors,"electric_pianos":Counter(obj["piano_kind"] for obj in keys),
            "stage":{"support_component":stage_component,"support_error_m":stage_error},
            "open_courtyard_vertical_rays":{"count":36,"unexpected_floor_hits":courtyard_hits},
            "ground_level_arch_probes":arch_tests,"missing_registered_equipment":item_missing}
    report["courtyard_and_303"] = ground_access_and_303(objects,model)
    report["site_grade_and_single_surface"] = terrain
    report["passed"] &= site_pass and report["courtyard_and_303"]["passed"]
    report["west_facade_depth_and_continuity"] = west_facade(objects, model)
    report["east_court_gallery"] = gallery_checks(objects)
    report["roof_and_folds"] = roof_checks(objects)
    report["passed"] &= (report["electric_pianos"] == {"teaching":12,"master":1}
                         and report["west_facade_depth_and_continuity"]["passed"]
                         and report["east_court_gallery"]["passed"] and report["roof_and_folds"]["passed"])
    text=json.dumps(report,ensure_ascii=False,indent=2)+"\n"
    print(text)
    if output:
        output.write_text(text,encoding="utf8")
    if not report["passed"]:
        raise ValueError("Building 104 detailed geometry readback failed.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verbose",action="store_true")
    parser.add_argument("--output",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    validate(args.verbose,args.output)
