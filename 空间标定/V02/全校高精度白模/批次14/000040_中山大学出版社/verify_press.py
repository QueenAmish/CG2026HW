"""Supplementary saved-mesh checks for the 343 envelope, roof and paving.

Blender -b --python-exit-code 1 -P verify_press.py
"""
from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


ROOT=Path(__file__).resolve().parent
model=json.loads((ROOT/"model.json").read_text(encoding="utf-8"))
frame=model["frame"]
origin=Vector(frame["origin_xy_m"])
x_axis,y_axis=Vector(frame["x_axis"]),Vector(frame["y_axis"])
L,W=frame["plan_length_m"],frame["plan_depth_m"]
UP=Vector((0,0,1))
DOWN=-UP


def world(x,y,z):
    p=origin+x*x_axis+y*y_axis
    return Vector((p.x,p.y,z))


def local(p):
    xy=Vector((p.x,p.y))-origin
    return xy.dot(x_axis),xy.dot(y_axis),p.z


def tree(objects):
    vertices=[]
    faces=[]
    for obj in objects:
        offset=len(vertices)
        vertices.extend(obj.matrix_world@vertex.co for vertex in obj.data.vertices)
        faces.extend([offset+i for i in face.vertices] for face in obj.data.polygons)
    return BVHTree.FromPolygons(vertices,faces)


def z_hit(bvh,point,direction=DOWN,distance=20):
    result=bvh.ray_cast(point,direction,distance)[0]
    if result is None:
        raise ValueError(f"No mesh contact at {list(point)}")
    return result.z


def assert_within(value,tolerance,message):
    if abs(value)>tolerance:
        raise ValueError(f"{message} ({value:.7f} m)")


bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False)
bpy.context.window.scene=bpy.data.scenes[model["scene"]]
bpy.context.view_layer.update()
campus=bpy.data.collections["Campus_Model"]
meshes={obj["component_id"]:obj for obj in campus.all_objects if obj.type=="MESH"}
assert all(obj.get("entity_id")==model["entity_id"] and obj.get("geometry_revision")==model["geometry_revision"]
           for obj in meshes.values())
footprint=[local(Vector((*p,0))) for p in model["site_model"]["replaces_frozen_surface_inside_xy"]]
xb=(min(p[0] for p in footprint),max(p[0] for p in footprint))
yb=(min(p[1] for p in footprint),max(p[1] for p in footprint))
with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf-8") as stream:
    frozen=json.load(stream)
native=BVHTree.FromPolygons([Vector(p) for p in frozen["vertices"]],frozen["faces"])
site=tree([meshes["site-native-cut"]])

seam_diffs=[]
for t in [i/35 for i in range(1,35)]:
    x=xb[0]+t*(xb[1]-xb[0])
    y=yb[0]+t*(yb[1]-yb[0])
    for a,b in ((x,yb[0]+.003),(x,yb[1]-.003),(xb[0]+.003,y),(xb[1]-.003,y)):
        p=world(a,b,30)
        seam_diffs.append(z_hit(site,p)-z_hit(native,p))
assert_within(max(map(abs,seam_diffs)),.03,"Terrain seam drift")
foot_diffs=[]
foot_heights=[]
base=[row["floor_z_m"] for row in model["levels"] if row["id"]=="B1"][0]
for t in [i/32 for i in range(1,32)]:
    for x,y in ((t*L,-.025),(t*L,W+.025),(-.025,t*W),(L+.025,t*W)):
        p=world(x,y,30)
        z=z_hit(site,p)
        foot_diffs.append(z-z_hit(native,p))
        foot_heights.append(z)
        if z<base-.23:
            raise ValueError(f"Terrain below the modeled foundation at {(x,y)}")
assert_within(max(map(abs,foot_diffs)),.03,"Frozen grade at wall footing")

paving=tree([meshes["entry-footway"]])
paving_gaps=[]
paving_thickness=[]
roads=next(row for row in model["paths"] if row["id"]=="campus_road_to_L1")["points"]
for point in roads[:27]:
    p=Vector(point)
    surface=z_hit(paving,p+UP*.10)
    underside=z_hit(paving,p-UP*.12,UP,.14)
    support=z_hit(native,p+UP*.10)
    paving_gaps.append(underside-support)
    paving_thickness.append(surface-underside)
assert max(paving_gaps)<0
assert_within(max(abs(d-.029) for d in paving_thickness),.003,"Paving thickness")

apertures=[]
side_normals={
    "S":Vector((y_axis.x,y_axis.y,0)),
    "N":Vector((-y_axis.x,-y_axis.y,0)),
    "W":Vector((x_axis.x,x_axis.y,0)),
    "E":Vector((-x_axis.x,-x_axis.y,0)),
}
background={}
for ident,obj in meshes.items():
    if not ident.startswith(("window-","louver-","door-frame-L1-S")):
        continue
    sec=ident.split("-")
    lev,side=sec[-3:-1]
    shell_id=f"envelope-{lev}-{side}"
    if shell_id not in background:
        background[shell_id]=tree([meshes[shell_id]])
    knots=[local(obj.matrix_world@v.co) for v in obj.data.vertices]
    lo=[min(p[i] for p in knots) for i in range(3)]
    hi=[max(p[i] for p in knots) for i in range(3)]
    x,y,z=[(lo[i]+hi[i])/2 for i in range(3)]
    if side in "SN":
        y=0 if side=="S" else W
    else:
        x=0 if side=="W" else L
    n=side_normals[side]
    for fraction in (-.18,0,.18):
        xx,yy=(x+(hi[0]-lo[0])*fraction,y) if side in "SN" else (x,y+(hi[1]-lo[1])*fraction)
        hit=background[shell_id].ray_cast(world(xx,yy,z)-n*.15,n,.61)[0]
        if hit is not None:
            raise ValueError(f"{ident} opening blocked by envelope at {(xx,yy,z)}")
    apertures.append(ident)

roof=tree([obj for obj in meshes.values() if obj.get("role")=="roof"])
bearing=tree([meshes[f"roof-wall-seat-{side}"] for side in "SNWE"])
eave_infill=[]
for side in "SNWE":
    wall=meshes[f"envelope-L2-{side}"]
    wall_top=max((wall.matrix_world@v.co).z for v in wall.data.vertices)
    for t in [i/30 for i in range(1,30)]:
        if side in "SN":
            x,y=L*t,.055 if side=="S" else W-.055
        else:
            x,y=.055 if side=="W" else L-.055,W*t
        cover=z_hit(roof,world(x,y,wall_top-.35),UP,.72)
        seat_top=z_hit(bearing,world(x,y,cover+.25),DOWN,.50)
        eave_infill.append(cover-seat_top)
assert_within(max(0,max(eave_infill)),.03,"Wall head to roof skin")

meeting_fixture=tree([meshes["L2-SE-furnishings"]])
meeting_wall=tree([meshes["envelope-L2-E"]])
screen_contact=[]
for y in (.756,2.48):
    sample=world(L-.52,y,22.08+2.572)
    east=Vector((x_axis.x,x_axis.y,0))
    wall_surface=meeting_wall.ray_cast(sample,east,.34)[0]
    bracket=meeting_fixture.ray_cast(sample+east*.28,-east,.16)[0]
    if wall_surface is None or bracket is None:
        raise ValueError(f"Missing meeting screen wall bracket at {y}")
    overlap=(bracket-wall_surface).dot(east)
    if overlap<.005:
        raise ValueError(f"Meeting screen mounting bracket misses wall by {overlap} m")
    screen_contact.append(overlap)

grade_profiles={}
for ident,x in (("entry_axis",L/2),("east_corner",L-.30),("west_corner",.30)):
    pts=[]
    for k in range(27):
        y=-4.1+k*(W+6.6)/26
        z=z_hit(native,world(x,y,30))
        entry=not W>y>0
        pts.append({"world_xyz":list(world(x,y,z)),"grade_outside_envelope":entry})
    grade_profiles[ident]=pts

basement_depths=[]
for i in range(18):
    for j in range(8):
        x=(i+.5)*L/18
        y=(j+.5)*W/8
        basement_depths.append(z_hit(native,world(x,y,30))-(base-.285))

report={
    "passed":True,
    "model_sha256":hashlib.sha256((ROOT/"model.blend").read_bytes()).hexdigest(),
    "checks":{
        "original_grade_wall_footing_samples":len(foot_diffs),
        "original_grade_wall_footing_max_delta_m":max(map(abs,foot_diffs)),
        "outer_site_seam_samples":len(seam_diffs),
        "outer_site_seam_max_delta_m":max(map(abs,seam_diffs)),
        "ground_range_at_343_walls_m":[min(foot_heights),max(foot_heights)],
        "paving_support_cross_sections":len(paving_gaps),
        "paving_underside_relative_to_native_m":[min(paving_gaps),max(paving_gaps)],
        "paving_thickness_m":[min(paving_thickness),max(paving_thickness)],
        "through_wall_openings":len(apertures),
        "through_wall_cast_count":3*len(apertures),
        "roof_to_wall_head_samples":len(eave_infill),
        "eave_skin_walls_min_overlap_m":-max(eave_infill),
        "meeting_screen_bracket_overlap_m":screen_contact,
    },
    "display_earthwork":{
        "external_ground_cut_and_fill_m3":0,
        "basement_sample_count":len(basement_depths),
        "inside_footprint_grade_to_foundation_underside_m":[min(basement_depths),max(basement_depths)],
        "inside_footprint_volume_proxy_m3":round(sum(basement_depths)/len(basement_depths)*L*W,3),
        "state":"inferred",
        "basis":"midpoint samples of the frozen TIN above the modeled submerged floor underside",
    },
    "grade_profiles":grade_profiles,
    "verified_wall_opening_component_ids":apertures,
}
(ROOT/"构造和接地回读.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps(report["checks"],ensure_ascii=False))

