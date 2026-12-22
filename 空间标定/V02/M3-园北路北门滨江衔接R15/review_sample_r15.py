"""Read the saved geometry independently at both elevations and across interfaces."""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r15 import BASE, BASE_SHA, CITY, FINAL, GATE, REVIEW, WHITE, digest, read, write
import north_gate
import road_r15
from crossfall_r15 import refine_review


def mesh_tree(objects):
    all_v,all_f=[],[]
    start=0
    for o in objects:
        assert o.type=="MESH",o.name
        xyz=np.empty(3*len(o.data.vertices),np.float32)
        o.data.vertices.foreach_get("co",xyz)
        mat=np.array(o.matrix_world)
        v=xyz.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
        o.data.calc_loop_triangles()
        indices=np.empty(3*len(o.data.loop_triangles),np.int32)
        o.data.loop_triangles.foreach_get("vertices",indices)
        all_v.append(v)
        all_f.append(indices.reshape(-1,3)+start)
        start+=len(v)
    return BVHTree.FromPolygons(np.vstack(all_v).tolist(),np.vstack(all_f).tolist(),all_triangles=True)


def shot(tree, x, y, z=20., direction=-1., distance=45.):
    r=tree.ray_cast((float(x),float(y),float(z)),(0.,0.,direction),distance)[0]
    return None if r is None else float(r.z)


def half_clearance(scene,by):
    record=read(CITY/"市政道路装配.json")
    asset="R15/CITY/"
    floor=mesh_tree([by[asset+"GROUND/carriageway"]])
    box=mesh_tree([by[asset+"STRUCT/BOX/ROOF"]])
    body=[o for k,o in by.items() if k.startswith(asset+"STRUCT/") and
          o.get("r15_role") in {"structure","hardware","lens"}]
    hard=mesh_tree(body)
    directions={}
    for key,p in record["carriage_route"].items():
        q=np.asarray(p)
        hits=[]
        clearance=[]
        for px,py,pz in q[2:-2]:
            for dy in (-1.5,0.,1.5):
                z=shot(floor,px,py+dy,pz+.45,distance=1.)
                assert z is not None,(key,px,py,dy,pz)
                hits.append(abs(z-pz))
                if 126.<px<224.:
                    roof=shot(box,px,py+dy,z+.15,1.,12.)
                    clear=shot(hard,px,py+dy,z+.15,1.,12.)
                    assert roof is not None and clear is not None,(key,px,py,dy)
                    clearance.append(clear-z)
                    assert clear-z>4.65,(px,py,dy,clear-z)
        pitch=np.linalg.norm(np.diff(q[:,:2],axis=0),axis=1)
        grades=np.diff(q[:,2])/pitch
        assert max(hits)<.06
        directions[key]={"floor_ray_count":len(hits),"max_crown_difference_m":max(hits),
                         "covered_clearance_probes":len(clearance),"min_clearance_m":min(clearance),
                         "max_model_long_grade_percent":float(max(abs(grades))*100.)}
    markings=[o for k,o in by.items() if k.startswith(asset+"MARKING/")]
    mark_errors=[]
    for o in markings:
        for p in list(o.data.vertices)[::23]:
            x,y,z=p.co
            road=shot(floor,x,y,z+.1,distance=.2)
            if road is not None:
                mark_errors.append(z-road)
    assert len(mark_errors)>100 and max(mark_errors)<.027 and min(mark_errors)>-.013
    return {"motor_lanes":directions,"marking_sample_count":len(mark_errors),
            "marking_relief_range_m":[min(mark_errors),max(mark_errors)]}


def upper_and_slow(by):
    p=read(CITY/"市政道路装配.json")
    asset="R15/CITY/"
    upper=[o for k,o in by.items() if (k.startswith(asset+"GROUND/") and o.get("network_layer")==0
           and o.get("r15_role")!="river") or k in ("R15/NORTH/PLAZA-BEARING-DECK","R15/CONTEXT/GROUND")]
    top=mesh_tree(upper)
    slow=[o for k,o in by.items() if k.startswith(asset+"GROUND/slow_")]
    slow=mesh_tree(slow)
    walk_roof=mesh_tree([by[asset+"STRUCT/SLOW/COVER/ROOF"]])
    wall_names=("STRUCT/SLOW/COVER/WALL-1","STRUCT/SLOW/COVER/WALL+1")
    walk_walls=mesh_tree([by[asset+name] for name in wall_names])
    barrier_names=[name for name in by if (name.startswith(asset+"STRUCT/PORTAL/") and "/PIER" in name)
                   or name.startswith(asset+"STRUCT/SLOW/COVER/HEAD/")]
    walk_barriers=mesh_tree([by[k] for k in barrier_names]+[by[asset+name] for name in wall_names])
    depth=[]
    walk_clear=[]
    lateral=[]
    for x,y,z in p["slow_stations"][1:-1]:
        h=shot(slow,x,y,z+.3,distance=.7)
        assert h is not None,(x,y,z)
        depth.append(abs(h-z))
        if 125.2<x<224.6:
            for offset in (-.72,0.,.72):
                overhead=shot(walk_roof,x,y+offset,h+.21,1.,7.)
                assert overhead is not None and overhead-h>2.7,(x,y,h,overhead)
                walk_clear.append(overhead-h)
            for side in (-1,1):
                hit=walk_walls.ray_cast((x,y,h+1.55),(0.,side,0.),2.05)[0]
                assert hit is not None and abs(hit.y-y)>1.37,(x,y,hit)
                lateral.append(abs(hit.y-y))
    slow_paths=np.asarray(p["slow_stations"])
    last=None
    body_paths=0
    for xyz in slow_paths[(slow_paths[:,0]>=120.)&(slow_paths[:,0]<=230.)]:
        reads=xyz+np.array([0.,0.,1.55])
        if last is not None:
            delta=reads-last
            length=np.linalg.norm(delta)
            for offset in (-.75,0.,.75):
                start=last+[0.,offset,0.]
                assert walk_barriers.ray_cast(start,delta/length,length)[0] is None,(start,reads)
                body_paths+=1
        last=reads
    assert max(depth)<.03,max(depth)
    overlap=[]
    floor=mesh_tree([by[asset+"GROUND/carriageway"]])
    for x in np.linspace(150.,206.,45):
        high=shot(top,x,661.7,12.)
        low=shot(floor,x,661.7,high-.72 if high is not None else 1.)
        assert high is not None and low is not None
        overlap.append(high-low)
    assert min(overlap)>5.
    # Verify the public walkway on the river side of the deck. One probe is taken
    # at every surveyed model station down the promenade, including ferry frontage.
    walk=[]
    for x,y,z in p["walk_edge_controls"]:
        h=shot(top,x,y,z+.30,distance=.85)
        walk.append({"xyz_m":[x,y,z],"has_ground":h is not None,"height_m":h})
    apron_contacts=[]
    edges=read(GATE/"广场四周接口.json")["edge_points_xyz_m"]["north"]
    for x,y,z in edges[2:-2:3]:
        a=shot(top,x,y-.06,z+.3,distance=.9)
        b=shot(top,x,y+.06,z+.3,distance=.9)
        apron_contacts.append({"xy":[x,y],"floor_south_m":a,"floor_north_m":b,
                               "gap_m":abs(a-b) if a is not None and b is not None else None})
    return {"slow_floor_controls":len(depth),"slow_height_error_max_m":max(depth),
            "above_road_overlap_samples":len(overlap),"vertical_separation_m":[min(overlap),max(overlap)],
            "slow_roof_controls":len(walk_clear),"slow_min_clearance_m":min(walk_clear),
            "slow_lateral_clearance_controls":len(lateral),"slow_through_portal_body_controls":body_paths,
            "waterfront_continuity":walk,"plaza_to_waterfront":apron_contacts}


def hall_contacts(by,stamp):
    terrain=mesh_tree([by["R15/CONTEXT/GROUND"]])
    detailed=mesh_tree([o for k,o in by.items() if o.get("r15_hall_source") or k=="R15/CONTEXT/GROUND"])
    control=[]
    for item in stamp["modules"]["campus_context"]["hall"]["site_contacts"]:
        x,y,z=item["xyz"]
        carried=shot(terrain,x,y,z+3.,distance=8.)
        arrived=shot(detailed,x,y,z+.075,distance=.7)
        control.append({"id":item["id"],"xyz_m":[x,y,z],"r09_adjacent_display_support_m":carried,
                        "native_difference_m":carried-z if carried is not None else None,
                        "integrated_support_m":arrived,"integrated_difference_m":arrived-z if arrived is not None else None})
    return control


def merged_site_owners(by):
    ground=mesh_tree([by["R15/CONTEXT/GROUND"]])
    hall=mesh_tree([by["local-frozen-land-display-contact-and-entry-transition"]])
    values=[]
    checks=[(122.58319092,567.22570801,3.88500047),(122.33555603,567.69335938,3.88499999),
            (122.54679108,568.36584473,3.88500023),(121.69316101,568.43499756,3.88500047),
            (122.08955383,569.09790039,3.88500023),(123.53137207,569.29754639,3.88417053),
            (124.36886597,569.18286133,3.87989330)]
    for x,y,z in checks:
        planted=shot(ground,x,y,z+.3,distance=.5)
        own=shot(hall,x,y,z+.3,distance=.5)
        assert planted is None and own is not None and abs(own-z)<.008,(x,y,planted,own)
        values.append([x,y,own])
    geoscience=mesh_tree([by["SITE-graded-surface"]])
    original=mesh_tree([by["R11/SITE/GROUND/359-BASEMENT-CLIP"]])
    seats=[]
    for x,y in ((207.90,428.05),(195.80,422.54),(175.40,432.08),(233.45,432.40)):
        a,b=shot(original,x,y),shot(geoscience,x,y)
        assert a is not None and b is None,(x,y,a,b)
        seats.append([x,y,a])
    return {"scholars_hall_unique_site_rays":values,"geosciences_prior_R14_support_only":seats}


def finish_checks(scene):
    import building_finish_r15
    import finish_roads_r15
    scanned=[m for m in bpy.data.materials if m.get("scan_source") and m.name.startswith("R15 PBR")]
    assert len(scanned)>=4
    passed={}
    for mat in scanned:
        nodes=mat.node_tree.nodes
        principled=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
        slots=("Base Color","Roughness","Normal")
        assert all(principled.inputs[k].is_linked for k in slots)
        maps=[n.image for n in nodes if n.type=="TEX_IMAGE"]
        assert len(maps)==3 and all(i.packed_file for i in maps)
        assert sum(i.colorspace_settings.name=="Non-Color" for i in maps)==2
        passed[mat.name]={"maps":[i.name for i in maps],"channels":list(slots),"metric_width":mat["width_m"]}
    lights=[o for o in scene.objects if o.type=="LIGHT" and str(o.get("component_id","")).startswith("R15/CITY/LIGHT/")]
    assert len(lights)>=42 and all(l.energy>0 for l in (o.data for o in lights))
    receipt={"city_scan_plus_PBR":passed,"covered_lights":len(lights),
             "roads":finish_roads_r15.review_final(scene),"building":building_finish_r15.review_final(scene)}
    from grow_campus_r15 import review_final
    receipt["campus_planting"]=review_final(scene)
    if not read(REVIEW/"R15精修装配记录.json")["stages"]["campus_planting"]["includes_city_wood_reference"]:
        import vegetation_r15
        if callable(check:=getattr(vegetation_r15,"review_final",None)):
            receipt["riverfront_planting"]=check(scene)
    return receipt


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--final",action="store_true")
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    model=FINAL if args.final else WHITE
    pin=digest(model)
    white=read(REVIEW/"白模装配记录.json")
    assert digest(BASE)==BASE_SHA and digest(WHITE)==white["saved_sha256"]
    if args.final:
        from compose_finish_r15 import geometry
        bpy.ops.wm.open_mainfile(filepath=str(WHITE),load_ui=False,use_scripts=False)
        before=geometry(bpy.context.scene)
    bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    assert not bpy.data.libraries and scene.unit_settings.scale_length==1.
    by={o.get("component_id",""):o for o in scene.objects if o.type=="MESH" and not o.hide_render}
    report={"scene_sha256":pin,"white_sha256":white["saved_sha256"]}
    report["city"]=half_clearance(scene,by)
    report["grade_separation"]=upper_and_slow(by)
    report["campus_routes"]=road_r15.review_final(scene)
    report["display_crossfall"]=refine_review(scene)
    if "north_lake_turn" in white["modules"]:
        from north_lake_turn_r15 import review_final
        report["north_lake_turn"]=review_final(scene)
    report["north_gate"]=north_gate.review_final(scene)
    report["hall_contact_reference"]=hall_contacts(by,white)
    report["site_merge"]=merged_site_owners(by)
    if args.final:
        after=geometry(scene)
        assert all(after.get(key)==value for key,value in before.items())
        assert not any(i.source=="FILE" and i.type=="IMAGE" and not i.packed_file for i in bpy.data.images)
        report["preserved_white_mesh_objects"]=len(before)
        report["material_and_planting"]=finish_checks(scene)
    report["passed"]=True
    city=report["grade_separation"]
    boundary=city["plaza_to_waterfront"]
    assert all(q["gap_m"] is not None and q["gap_m"]<.055 for q in boundary),boundary
    uncovered=[q for q in city["waterfront_continuity"] if not q["has_ground"]]
    assert not uncovered,uncovered[:15]
    assert digest(model)==pin and digest(BASE)==BASE_SHA
    write(REVIEW/("精修保存件验收.json" if args.final else "白模保存件验收.json"),report)
    print("PASS R15",pin,"motor and slow lane support, no upper-level intersections",flush=True)


if __name__=="__main__":
    main()
