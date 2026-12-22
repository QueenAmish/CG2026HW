
"""Saved-mesh checks for the original Songtao Garden facade, atrium and site."""

import argparse
import gzip
import hashlib
import json
from itertools import pairwise
from math import ceil, isfinite, radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from songtao_geometry import ESC_BOTTOM_Y, ESC_LANES, ESC_TOP_Y, LEVELS
from songtao_architecture import EAST, NORTH_EAST, NORTH_MID, NORTH_WEST, SOUTH_ARC, WEST, NORTH_ENTRY_BAY


def require(value,message):
    if not value:
        raise ValueError(message)


def assemble_tree(objects):
    vertices,faces=[],[]
    for obj in objects:
        offset=len(vertices)
        vertices.extend(tuple(obj.matrix_world@p.co) for p in obj.data.vertices)
        faces.extend(tuple(offset+i for i in poly.vertices) for poly in obj.data.polygons)
    return BVHTree.FromPolygons(vertices,faces)


def point_at(tree,x,y,z,d=.30):
    hit=tree.ray_cast(Vector((x,y,z+.08)),Vector((0,0,-1)),d)[0]
    return None if hit is None else float(hit.z)


def check_support(tree,coords,role,maximum=.030):
    errors=[]
    for x,y,z in coords:
        actual=point_at(tree,x,y,z)
        require(actual is not None and abs(actual-z)<=maximum,
                f"{role} has no compatible surface {(x,y,z)}, received {actual}")
        errors.append(abs(actual-z))
    return max(errors,default=0.0)


def check_aperture(objects,comp,line,d,blank,z):
    mesh_tree=assemble_tree([objects[comp]])
    stamps=[]
    for local in (d,blank):
        start=Vector((*line.at(local,-.76),z))
        end=Vector((*line.at(local,.67),z))
        course=end-start
        hit=mesh_tree.ray_cast(start,course.normalized(),course.length)[0]
        stamps.append(None if hit is None else list(hit))
    require(stamps[0] is None and stamps[1] is not None,
            f"{comp} has no open aperture and adjacent real reveal at the sampled bay")
    return {"component_id":comp,"clear_aperture_test_at_m":list(line.at(d)),
            "adjacent_solid_hit_xyz_m":stamps[1],"test_z_m":z}


def landing_tests(objects):
    row=[]
    for (ground,upper),coords in ESC_LANES.items():
        low,high=LEVELS[ground],LEVELS[upper]
        d=1
        y0,y1=ESC_BOTTOM_Y,ESC_TOP_Y
        for side,x in enumerate(coords,1):
            stem=f"escalator-{ground}-{upper}-{side}"
            t=assemble_tree([objects[f"{stem}-treads"]])
            guards=assemble_tree([objects[f"{stem}-sides"]])
            count=ceil((high-low)/.174)
            tread_points=[[x,y0+(y1-y0)*(j+.50)/count,low+(high-low)*(j+1)/count]
                          for j in range(count)]
            under=check_support(t,tread_points,stem)
            bottom=assemble_tree([objects[f"slab-{ground}"]])
            top=assemble_tree([objects[f"slab-{upper}"]])
            lower_error=check_support(bottom,[[x,y0-d*.222,low]],f"{stem} lower landing")
            upper_error=check_support(top,[[x,y1+d*.222,high]],f"{stem} upper landing")
            ray_checks=0
            course=[[x,y0-d*.169,low],*tread_points,[x,y1+d*.170,high]]
            for a,b in pairwise(course):
                start,end=Vector(a),Vector(b)
                diff=end-start
                for shoulder in (-.23,0,.23):
                    for height in (.666,1.50):
                        origin=start+Vector((shoulder,0,height))
                        hit=guards.ray_cast(origin,diff.normalized(),diff.length)[0]
                        require(hit is None,f"{stem} intersects its own clear riding envelope at {tuple(origin)}")
                        ray_checks+=1
            row.append({"component_id":stem,"physical_treads":count,
                        "lower_landing_support_max_difference_m":lower_error,
                        "upper_landing_support_max_difference_m":upper_error,
                        "tread_support_max_difference_m":under,"tread_clearance_rays":ray_checks})
    return row


def read_outline(obj,z):
    vertices=[tuple(obj.matrix_world@v.co) for v in obj.data.vertices]
    edge_count={}
    for face in obj.data.polygons:
        ids=list(face.vertices)
        if max(abs(vertices[i][2]-z) for i in ids)>.0025:
            continue
        for a,b in pairwise(ids+[ids[0]]):
            key=tuple(sorted((a,b)))
            edge_count[key]=edge_count.get(key,0)+1
    return [[[round(field,4) for field in vertices[i][:2]] for i in edge]
            for edge,num in edge_count.items() if num==1]


def read_profile(saved,reference,tracks):
    derived=[]
    for name,x,y0,y1 in tracks:
        rows=[]
        for step in range(int((y1-y0)*2)+1):
            y=y0+step*.5
            arg=(Vector((x,y,49)),Vector((0,0,-1)),47)
            old=reference.ray_cast(*arg)[0]
            new=saved.ray_cast(*arg)[0]
            rows.append([y,round(old.z,4) if old else None,round(new.z,4) if new else None])
        derived.append({"id":name,"x_m":x,"data_y_and_z_m":rows})
    return derived


def summary(root):
    manifest=json.loads((root/"model.json").read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(root/"model.blend"),load_ui=False)
    objects={o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects
             if o and o.type=="MESH"}
    arch_specs=[
      ("north-west-walls",NORTH_WEST,12.45,8.10,16.0),
      ("north-east-walls",NORTH_EAST,12.81,8.99,16.0),
      ("north-center-walls",NORTH_MID,NORTH_ENTRY_BAY,NORTH_ENTRY_BAY+3.19,15.0),
      ("south-walls",SOUTH_ARC,SOUTH_ARC.length*4.5/12,SOUTH_ARC.length*4/12+.09,23.18),
      ("east-walls",EAST,EAST.length*.095,EAST.length*.175,15.24),
      ("west-walls",WEST,WEST.length*.275,WEST.length*.355,15.24),
    ]
    apertures=[check_aperture(objects,*row) for row in arch_specs]

    p=objects["north-arcade-piers"]
    fs=[tuple(p.matrix_world@v.co) for v in p.data.vertices if abs((p.matrix_world@v.co).z-13.45)<.0025]
    require(len(fs)==32,"Eight stone pier bases should give 32 lowest actual mesh vertices")
    platform=assemble_tree([objects["north-arcade-platform"]])
    base_error=check_support(platform,fs,"all northern pier bases")
    landings=landing_tests(objects)

    voids=[]
    for floor,z in list(LEVELS.items())[2:]:
        f_tree=assemble_tree([objects[f"slab-{floor}"]])
        for x,y in ((394.0,333.8),(401.6,333.0),(406.2,330.1)):
            require(point_at(f_tree,x,y,z) is None,f"{floor} atrium void intersects the floor slab")
        voids.append({"level":floor,"void_probe_count":3,
                      "floor_support_reference_m":check_support(f_tree,[(402.0,346.5,z)],floor)})
    seam_check=[]
    for level,x in (("L2",392.726),("L3",393.255),("L4",393.746)):
        mesh=assemble_tree([objects[f"atrium-edge-{level}"]])
        actual=[]
        for dz in (.127,.266):
            v=mesh.ray_cast(Vector((x,ESC_TOP_Y-.31,LEVELS[level]-dz)),Vector((0,1,0)),.57)[0]
            require(v is not None, f"{level} front landing fascia recess has no closure")
            actual.append(round(v.y,5))
        require(.034<=ESC_TOP_Y-actual[0]<=.051 and .007<=ESC_TOP_Y-actual[1]<=.027,
                f"{level} landing cap or recess is coplanar with its structural edge: {actual}")
        seam_check.append({"level":level,"front_cap_y_m":actual[0],
                           "closed_recess_y_m":actual[1],"structural_edge_y_m":ESC_TOP_Y})
    countertop=assemble_tree([objects["L1-FOOD-base"]])
    cap_samples=[]
    for x,y in [(408.142,353.517),(410.53,352.305),(415.505,350.933)]:
        top=point_at(countertop,x,y,14.39)
        require(top is not None and abs(top-14.389)<.0045,"Raised steel counter plane not found")
        cap_samples.append({"xy_m":[x,y],"steel_z_m":round(top,5),"stone_z_m":14.381})

    roof=objects["atrium-skylight-grid"]
    require(len(roof.data.polygons)>1000,"The skylight grid has no individually editable members")

    all_verts=[(obj.matrix_world@v.co).z for obj in objects.values() if obj["role"]=="roof"
               for v in obj.data.vertices]
    all_verts=[z for z in all_verts if isfinite(z)]
    assert all_verts
    frozen=json.loads(gzip.decompress((root/"terrain_input.json.gz").read_bytes()))
    old_site=BVHTree.FromPolygons(frozen["vertices"],frozen["faces"],all_triangles=True)
    display=assemble_tree([objects["site-local-adjustment"]])
    plot_lines=read_profile(display,old_site,(("north_south_core",402.0,284,391),
                                               ("east_service",456.0,286,391)))
    outlines=read_outline(objects["slab-L1"],LEVELS["L1"])
    payload={
        "result":"passed","part_id":manifest["part_id"],
        "saved_blend_sha256":hashlib.sha256((root/"model.blend").read_bytes()).hexdigest(),
        "window_and_entry_openings":apertures,"north_pier_base_vertices_checked":len(fs),
        "north_pier_contact_max_difference_m":base_error,
        "mechanical_stair_groups":len(ESC_LANES),"mechanical_stair_flights":landings,
        "open_atrium_by_level":voids,"landing_fascia_backing":seam_check,
        "countertop_raised_insert":cap_samples,"skylight_mesh_polygons":len(roof.data.polygons),
        "actual_architectural_max_z_m":round(max(all_verts),4),
        "actual_architectural_height_display_from_north_grade_m":round(max(all_verts)-11.7,4),
        "actual_l1_projected_edge_segments":outlines,"site_profile":plot_lines,
    }
    return payload


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",nargs="?",type=Path,default=Path(__file__).resolve().parent)
    parser.add_argument("--output",type=Path)
    arg=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    data=summary(arg.folder.resolve())
    dst=arg.output or (arg.folder/"专项网格回读.json")
    dst.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print({"tests":"passed","escalators":len(data["mechanical_stair_flights"]),
           "atrium_levels":len(data["open_atrium_by_level"]),"pier_feet":data["north_pier_base_vertices_checked"],
           "saved_maximum_z_m":data["actual_architectural_max_z_m"]})


