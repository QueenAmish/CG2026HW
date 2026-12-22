"""Independently inspect saved wall openings, floor meshes, contact, roof and campus clearances."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def vertex_world(obj):
    return [obj.matrix_world@vertex.co for vertex in obj.data.vertices]


def tree(obj):
    return BVHTree.FromPolygons(vertex_world(obj),[tuple(face.vertices) for face in obj.data.polygons])


def hit_z(index,xy,z,height):
    return index.ray_cast(Vector((*xy,z)),Vector((0,0,-1)),height)[0]


def require(predicate,description):
    if not predicate:
        raise RuntimeError(description)


def bbox(vertices):
    return list(zip(*( (min(p[i] for p in vertices),max(p[i] for p in vertices)) for i in range(3))))


def shell_box(collection):
    solids=[point for obj in collection.all_objects if obj.type=="MESH" and obj.get("role")=="wall"
            for point in vertex_world(obj)]
    require(solids,"Campus_Model contains no wall mesh")
    return bbox(solids)


def nearest_boxes(a,b):
    return math.hypot(*(max(0,b[0][i]-a[1][i],a[0][i]-b[1][i]) for i in range(2)))


def verify(root,neighbors):
    manifest=read(root/"model.json")
    source=read(root/"campus_input.json")
    grade=read(root/"场地采样与挖填.json")
    bpy.ops.wm.open_mainfile(filepath=str(root/"model.blend"),load_ui=False,use_scripts=False)
    group=bpy.data.collections["Campus_Model"]
    meshes={m["component_id"]:m for m in group.all_objects if m.type=="MESH"}
    initial_count=len(meshes)

    windows=Counter()
    window_indexes={}
    for row in manifest["opening_samples"]:
        tag=row["wall"]
        if tag not in windows:
            windows[tag]=0
        p=Vector(row["outside"])
        v=Vector(row["inside"])-p
        if tag not in window_indexes:
            window_indexes[tag]=tree(meshes[tag])
        index=window_indexes[tag]
        opening=index.ray_cast(p,v.normalized(),v.length)[0]
        require(opening is None,"opaque wall through an architectural opening "+row["id"])
        windows[tag]+=1

    walls=[obj for key,obj in meshes.items() if key.startswith("L1-") and obj.name.endswith("exterior wall")]
    points=[p for obj in walls for p in vertex_world(obj)]
    corners=source["frozen_plan"]["coordinates"][0][:-1]
    errors=[min(math.hypot(px-x,py-y) for px,py,_ in points) for x,y in corners]
    require(max(errors)<=.0002,"first-storey wall corner differs from exported frozen footprint")

    foundation=tree(meshes["site-foundation"])
    site=tree(meshes["site-display-grade"])
    embedment=[]
    for station in grade["foundation_stations"]:
        x,y=station["xy"]
        z=station["z_expected"]
        ground=hit_z(site,(x,y),z+.1,.25)
        bottom=hit_z(foundation,(x,y),z+.02,.22)
        require(ground is not None and bottom is not None,f"missing contact {station['id']}")
        embedment.append(float(ground.z-bottom.z))
    require(min(embedment)>=0 and max(embedment)<.16,"plinth projects beyond the site contact tolerance")

    risers=Counter()
    for route in manifest["paths"]:
        name=route["id"]
        if "-stair-" not in name or "-to-" not in name:
            continue
        key=name.rsplit("-to-",1)[0]+"-concrete"
        flights=tree(meshes[key])
        indices=[*range(3,13),*range(15,25)]
        for i in indices:
            x,y,z=route["points"][i]
            point=hit_z(flights,(x,y),z+.045,.1)
            require(point is not None and abs(point.z-z)<=.012,f"tread support {name} {i}")
        risers[name]=len(indices)

    fixture_heights=[]
    levels={row["id"]:row["floor_z_m"] for row in manifest["levels"]}
    for room in manifest["rooms"]:
        for component in room["fixture_ids"]:
            obj=meshes[component]
            delta=min(p.z for p in vertex_world(obj))-levels[room["level"]]
            require(-.024<delta<.038,f"fixture floats or passes through its room slab {component} {delta:.3f}")
            fixture_heights.append(delta)

    axes=manifest["transform_local_to_world"]
    def xy_local(x,y):
        t,u,v=(axes[k] for k in ("translation","u","v"))
        return tuple(t[i]+x*u[i]+y*v[i] for i in range(2))
    central=hit_z(tree(meshes["roof-main-structure"]),xy_local(32.7,15.645),43.,16.)
    west=hit_z(tree(meshes["roof-west-deck"]),xy_local(7.1,10.88),43.,16.)
    east=hit_z(tree(meshes["roof-east-deck"]),xy_local(60.5,19.02),43.,16.)
    require(central is not None and west is not None and east is not None,"roof surface missing")
    require(central.z-min(west.z,east.z)>4.,"central roof and both four-storey wing decks")
    modeled_peak=max(point.z for tag,obj in meshes.items() if tag.startswith("roof-") for point in vertex_world(obj))

    basis=manifest["transform_local_to_world"]
    origin=basis["translation"]
    axis_u,axis_v=basis["u"],basis["v"]

    def local_x(v):
        return (v[0]-origin[0])*axis_u[0]+(v[1]-origin[1])*axis_u[1]

    def local_y(v):
        return (v[0]-origin[0])*axis_v[0]+(v[1]-origin[1])*axis_v[1]

    def depth_ray(obj,x,z):
        start=Vector((origin[0]+x*axis_u[0]+2.*axis_v[0],
                      origin[1]+x*axis_u[1]+2.*axis_v[1],z))
        hit=tree(obj).ray_cast(start,Vector((*axis_v,0.)),4.5)[0]
        require(hit is not None,f"Missing south relief ray at {obj.name}")
        return local_y(hit)

    principal_piers=[]
    for i in range(1,10):
        pier=meshes[f"south-pier-{i:02d}"]
        crown=meshes[f"south-top-shallow-pier-{i:02d}"]
        points=vertex_world(pier)
        x=.5*(min(local_x(p) for p in points)+max(local_x(p) for p in points))
        core=depth_ray(meshes["L3-south-main-wall"],x,24.05)
        mid=depth_ray(pier,x,24.05)
        upper=depth_ray(crown,x,31.02)
        require(.244<core-mid<.312 and .085<core-upper<.143,"Relief tiers lost at "+pier.name)
        principal_piers.append({"id":pier["component_id"],"middle_projection_m":core-mid,
                                "upper_projection_m":core-upper})
    cap_depth=depth_ray(meshes["south-continuous-drip-L4"],33.3,29.962)
    wall_depth=depth_ray(meshes["L4-south-main-wall"],33.3,29.962)
    require(.48<wall_depth-cap_depth<.60,"South continuous concrete drip does not project as drawn")
    brackets=tree(meshes["roof-main-eave-brackets"])
    cornice=tree(meshes["roof-main-eaves-and-fascia"])
    bracket_intersections=len(brackets.overlap(cornice))
    require(bracket_intersections>4,"Roof fascia and soffit brackets fail to intersect")
    porch=tree(meshes["main-south-canopy"])
    porch_brackets=tree(meshes["main-south-carved-corbelwork"])
    porch_piers=tree(meshes["main-south-portal-piers"])
    porch_connections=(len(porch.overlap(porch_brackets)),len(porch_brackets.overlap(porch_piers)))
    require(min(porch_connections)>4,"Porch roof and corbels or brick bearing piers are disconnected")

    section_y=12.0
    major_roofs=[tree(meshes[k]) for k in ("roof-main-structure","roof-west-deck","roof-east-deck")]
    roof_section=[]
    for i in range(265):
        x=.15+i*(65.40/264)
        levels=[sample.z for roof_tree in major_roofs
                if (sample:=hit_z(roof_tree,xy_local(x,section_y),44.,16.)) is not None]
        if levels:
            roof_section.append([x,max(levels)])
    require(len(roof_section)>240,"Missing display section samples along A—A′")

    home_box=shell_box(group)
    neighbors_checked=[]
    for folder in neighbors:
        data=read(folder/"model.json")
        with bpy.data.libraries.load(str(folder/"model.blend"),link=False) as (available,chosen):
            require(data["collection"] in available.collections,"other building collection missing")
            chosen.collections=[data["collection"]]
        other=chosen.collections[0]
        bpy.context.scene.collection.children.link(other)
        bpy.context.view_layer.update()
        box=shell_box(other)
        minimum_gap=nearest_boxes(home_box,box)
        require(minimum_gap>.03,"551 and nearest comparison overlap at the envelope bounding boxes")
        neighbors_checked.append({"part_id":data["part_id"],"saved_shell_xy_gap_lower_bound_m":minimum_gap,
                                  "saved_shell_bounds_world_m":box,
                                  "name":folder.name})
    return {"passed":True,"saved_model":root.name+"/model.blend","blender":bpy.app.version_string,
            "subject_mesh_components":initial_count,
            "saved_ground_floor_corners":len(errors),"max_saved_frozen_corner_difference_m":max(errors),
            "wall_apertures_tested":sum(windows.values()),"wall_meshes_with_apertures":len(windows),
            "foundation_ray_count":len(embedment),"foundation_embedment_range_m":[min(embedment),max(embedment)],
            "tested_flight_stairs":dict(risers),"individual_saved_treads":sum(risers.values()),
            "fixture_base_supports":len(fixture_heights),"fixture_base_delta_range_m":[min(fixture_heights),max(fixture_heights)],
            "upper_roof_surfaces_display_z_m":{"central_ridge_sample":central.z,"west_deck":west.z,"east_deck":east.z,
                                               "highest_ridge_component":modeled_peak},
            "section_A_roof_xy_local_z_m":{"y_m":section_y,"samples_x_z_m":roof_section},
            "south_relief":{"pilaster_rechecks":principal_piers,
                             "continuous_L4_drip_projection_m":wall_depth-cap_depth,
                             "eaves_bracket_and_fascia_overlaps":bracket_intersections,
                             "porch_soffit_bracket_and_bearing_overlaps":porch_connections},
            "551_saved_shell_bounds_world_m":home_box,"neighbor_saved_shell_comparison":neighbors_checked}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    parser.add_argument("neighbors",type=Path,nargs="*")
    parser.add_argument("--output",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    result=verify(args.building.resolve(),[path.resolve() for path in args.neighbors])
    out=json.dumps(result,ensure_ascii=False,indent=2)+"\n"
    print(out)
    if args.output:
        args.output.write_text(out,encoding="utf8")
