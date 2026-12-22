"""Read the saved model's wall openings, room doors, support and approach clearances."""

from collections import Counter
from functools import lru_cache
import json
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


ROOT=Path(__file__).resolve().parent
MANIFEST=json.loads((ROOT/"model.json").read_text(encoding="utf-8"))
TESTS=json.loads((ROOT/"构造定位与路径.json").read_text(encoding="utf-8"))
bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False)
bpy.context.view_layer.update()
mesh={obj["component_id"]:obj for obj in bpy.data.collections[MANIFEST["collection"]].all_objects if obj.type=="MESH"}


def tree(objects):
    verts=[]
    polys=[]
    owners=[]
    for obj in objects:
        start=len(verts)
        verts.extend(obj.matrix_world@v.co for v in obj.data.vertices)
        polys.extend(tuple(start+i for i in p.vertices) for p in obj.data.polygons)
        owners.extend([obj["component_id"]]*len(obj.data.polygons))
    return BVHTree.FromPolygons(verts,polys),owners


support,_=tree(obj for obj in mesh.values() if obj.get("walk_role") in {"support","both"})
barriers,names=tree(obj for obj in mesh.values() if obj.get("walk_role") in {"obstacle","both"})
faults=[]
max_error=0.
ray_count=0


def height_delta(point):
    p=Vector(point)
    hit=support.ray_cast(p+Vector((0.,0.,.08)),Vector((0.,0.,-1.)),.25)[0]
    return None if hit is None else abs(hit.z-p.z)


for route in MANIFEST["paths"]:
    coords=list(map(Vector,route["points"]))
    for index,p in enumerate(coords,1):
        error=height_delta(p)
        if error is None or error>.03:
            faults.append(dict(route=route["id"],station=index,xyz=list(p),kind="support",error=error))
        else:
            max_error=max(max_error,error)
    for index,(a,b) in enumerate(zip(coords,coords[1:]),1):
        d=b-a
        if d.length<1.e-6:
            continue
        side=Vector((-d.y,d.x,0.))
        if side.length:
            side.normalize()
        for n in (0.,route["clearance_m"],-route["clearance_m"]):
            for height in (.64,1.48):
                ray_count+=1
                hit=barriers.ray_cast(a+side*n+Vector((0.,0.,height)),d.normalized(),d.length)
                if hit[0] is not None:
                    record=dict(route=route["id"],segment=index,start=list(a),end=list(b),side_m=n,height_m=height,hit=list(hit[0]),component=names[hit[2]],kind="collision")
                    faults.append(record)


@lru_cache(maxsize=None)
def wall_surface(ident):
    return tree((mesh[ident],))[0]


blocks=[]
counts=Counter()
for opening in TESTS["openings"]:
    issue=opening["wall_id"]
    counts[opening["kind"]]+=1
    a,b=Vector(opening["outer"]),Vector(opening["inner"])
    direction=b-a
    hit=wall_surface(issue).ray_cast(a,direction.normalized(),direction.length)[0]
    if hit is not None:
        blocks.append(dict(wall=issue,xyz=list(hit)))

recess_details=[]
for opening in TESTS["north_arch_recesses"]:
    coast, inside=Vector(opening["outside"]),Vector(opening["inside"])
    vector=inside-coast
    hit=wall_surface(opening["back_id"]).ray_cast(coast,vector.normalized(),vector.length)
    recess_details.append({"width_m":opening["width_m"],"height_m":opening["height_m"],"radius_m":opening["crown_m"],
       "closed_back_hit_m":hit[3],"backing_detected":hit[0] is not None})
bearings=[{"id":p["id"],"ground_error_m":height_delta(p["expected"])} for p in TESTS["pillar_contacts"]]

seminars=[]
for room_id,expected_width,expected_height in (("L4-403",2.169,1.220),("L5-503",6.0,2.0)):
    prefix=f"494.Int.{room_id}."
    geometry=TESTS["seminar_features"][room_id]
    floor=next(r["floor_z_m"] for r in MANIFEST["levels"] if r["id"]==room_id[:2])
    chairs=[obj for ident,obj in mesh.items() if ident.startswith(prefix+"ChairRow")]
    desks=[obj for ident,obj in mesh.items() if ident.startswith(prefix+"DeskRow")]
    # Rounded seat pan base, caster sidewalls and the full-width vertical modesty panels.
    chair_count=sum(p.loop_total==24 and p.normal.z<-.98 and abs(p.center.z-floor-.433)<.008 for o in chairs for p in o.data.polygons)
    wheel_faces=sum(p.loop_total==12 and abs(p.normal.y)>.97 and abs(p.center.z-floor-.034)<.014 for o in chairs for p in o.data.polygons)
    desk_panels=sum(p.loop_total==24 and p.normal.x<-.98 and abs(p.center.z-floor-.456)<.022 for o in desks for p in o.data.polygons)
    front=[p.co for p in mesh[prefix+"TeachingAV"].data.vertices[8:16]]
    width=max(p.y for p in front)-min(p.y for p in front)
    height=max(p.z for p in front)-min(p.z for p in front)
    ceiling=mesh[geometry["ceiling_id"]]
    actual_ceiling,_=tree((ceiling,mesh[geometry["lighting_id"]],mesh[geometry["air_id"]]))

    def inspect_ceiling(xyz):
        expected=Vector(xyz)
        point,normal,_,_=actual_ceiling.ray_cast(expected-Vector((0,0,.40)),Vector((0,0,1)),.79)
        return {"hit_z_m":point.z if point else None,"underside_normal_z":normal.z if normal else None,
                "passed":point is not None and normal.z<-.97 and abs(point.z-expected.z)<.014}

    face=inspect_ceiling(geometry["field"])
    border=inspect_ceiling(geometry["border"])
    slots=[inspect_ceiling(p) for p in geometry["transverse_light_slots"]]
    edges=[inspect_ceiling(geometry["edge_slot"])]
    air_channels=[inspect_ceiling(p) for p in geometry["air_channels"]]
    score_ceiling=all(p["passed"] for p in [face,border,*slots,*edges,*air_channels])
    neutral=all(max(mat.diffuse_color[:3])-min(mat.diffuse_color[:3])<.00001 for mat in ceiling.data.materials)
    back_apertures=0
    for opening in geometry["chair_openings"]:
        a,b=Vector(opening["front"]),Vector(opening["back"])
        ray=b-a
        if wall_surface(opening["row_id"]).ray_cast(a,ray.normalized(),ray.length)[0] is None:
            back_apertures+=1
    first,last=map(Vector,geometry["aisle"])
    direction=last-first
    side=Vector((-direction.y,direction.x,0)).normalized()
    clear=all(barriers.ray_cast(first+side*ext+Vector((0,0,h)),direction.normalized(),direction.length)[0] is None
              for ext in (-.49,0,.49) for h in (.31,.64,1.48))
    touch=sum(ident.startswith(prefix+"SideTouch55.") for ident in mesh)
    side=sum(ident.startswith(prefix+"SideProjection80.") for ident in mesh)
    rear=sum(ident.startswith(prefix+"RearTouch80.") for ident in mesh)
    media=touch==3 and (side,rear)==((3,0) if room_id=="L4-403" else (0,2))
    seminars.append({"room_id":room_id,"chair_count_from_saved_mesh":chair_count,"casters_from_saved_mesh":wheel_faces//2,
        "desk_modesty_panels":desk_panels,"tested_backrest_apertures":back_apertures,"screen_width_m":width,"screen_height_m":height,
        "wall_terminal_count":touch,"side_projection_count":side,"rear_terminal_count":rear,"central_aisle_width_test_m":.98,
        "central_aisle_clear":clear,"neutral_ceiling_materials":neutral,"ceiling_field":face,"ceiling_drop_border":border,
        "crosswise_light_slots":slots,"edge_light_slots":edges,"air_channels":air_channels,
        "passed":chair_count==40 and wheel_faces==320 and desk_panels==20 and back_apertures==len(geometry["chair_openings"])
            and abs(width-expected_width)<.008 and abs(height-expected_height)<.008 and score_ceiling and neutral and clear and media})

group_count=0
fixture_unsupported=[]
for room in MANIFEST["rooms"]:
    fixtures=[mesh[k] for k in room["fixture_ids"] if mesh[k].get("role") in ("furniture","equipment")]
    floor=next(l["floor_z_m"] for l in MANIFEST["levels"] if l["id"]==room["level"])
    for obj in fixtures:
        feet=[obj.matrix_world@v.co for v in obj.data.vertices if abs((obj.matrix_world@v.co).z-floor)<.065]
        if feet:
            group_count+=1
            if not any((error:=height_delta((p.x,p.y,floor))) is not None and error<.03 for p in feet[::max(len(feet)//8,1)]):
                fixture_unsupported.append(obj["component_id"])

result={"passed":not (faults or blocks or fixture_unsupported or not all(p["backing_detected"] for p in recess_details) or any(p["ground_error_m"] is None or p["ground_error_m"]>.03 for p in bearings) or not all(p["passed"] for p in seminars)),"routes":len(MANIFEST["paths"]),"rays":ray_count,
    "maximum_support_error_m":max_error,"wall_openings_by_kind":dict(counts),"blocked_openings":blocks,"stair_flights_and_exterior_runs":len(TESTS["stair_support"]),
    "physical_room_doors":len(TESTS["doors"]),"floor_mounted_fixture_groups_checked":group_count,
    "unsupported_fixture_groups":fixture_unsupported,"route_issues":faults,"grading":TESTS["site_grading"],"arch_recess_support":recess_details,"pier_ground_support":bearings,"seminars":seminars}
(ROOT/"实体专项回读.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps({key:value for key,value in result.items() if key!="route_issues"},ensure_ascii=False))
for item,count in Counter((f["route"],f.get("component",f["kind"])) for f in faults).most_common(32):
    print(item,count)
