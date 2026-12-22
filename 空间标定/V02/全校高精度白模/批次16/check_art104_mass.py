"""Read back the revised west entrance and east courtyard from the saved mesh."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def main():
    folder, output = [Path(arg) for arg in sys.argv[sys.argv.index("--")+1:]]
    scene_path = folder / "model.blend"
    model = json.loads((folder/"model.json").read_text(encoding="utf-8-sig"))
    bpy.ops.wm.open_mainfile(filepath=str(scene_path), load_ui=False, use_scripts=False)
    assets = [o for o in bpy.data.collections[model["collection"]].all_objects if o.type=="MESH"]
    registered = {o.get("component_id"):o for o in assets}
    orientation = model["orientation"]
    origin = Vector(orientation["origin_world_m"])
    east, north = Vector(orientation["unit_east"]), Vector(orientation["unit_north"])
    vertical = Vector((0,0,1))

    def world(x,y,z):
        return origin + x*east + y*north + z*vertical

    def local(point):
        offset = point - origin
        return (float(offset.dot(east)),float(offset.dot(north)),float(offset.z))

    def surface(objects):
        vertices, faces = [], []
        for ob in objects:
            count = len(vertices)
            vertices.extend(ob.matrix_world @ v.co for v in ob.data.vertices)
            faces.extend(tuple(count+i for i in f.vertices) for f in ob.data.polygons)
        return BVHTree.FromPolygons(vertices, faces)

    def ray(tree,start,direction,limit):
        return tree.ray_cast(world(*start), direction, limit)[0]

    def x_extents(key):
        obj = registered[key]
        row = [local(obj.matrix_world @ v.co)[0] for v in obj.data.vertices]
        return [round(min(row),5),round(max(row),5)]

    portal = x_extents("W-UPPER-ARCH-GLAZING")
    main_sign = x_extents("W-PORTAL-SIGN-EN")
    assert portal[1] < .2 and main_sign[1] < .2
    solid = surface(o for o in assets if o.get("role") in
        {"wall","window","window_frame","guardrail","pilaster","door","column","floor","foundation","roof"})
    roofs = surface(registered[k] for k in ("ROOF-N-FLAT-DECK", "ROOF-S-FLAT-DECK",
                    "ROOF-S-OCT-FLAT-DECK", "ROOF-WEST-TERRACE-FLAT-DECK"))
    roof_hits = {}
    for key,xy in {"south_annex":(13.5,-5.2),"north_wing":(29.4,39.6),"south_wing":(29.4,6.2),
                   "west_link":(3.0,21.8),"open_court":(21.7,23.5)}.items():
        hit=ray(roofs,(*xy,58.),-vertical,42)
        roof_hits[key] = round(hit.z,5) if hit else None
    assert roof_hits["open_court"] is None and all(roof_hits[k] is not None for k in roof_hits if k!="open_court"),roof_hits
    lower_wing = min(roof_hits["north_wing"], roof_hits["south_wing"])
    assert lower_wing - roof_hits["south_annex"] > 8 and lower_wing - roof_hits["west_link"] > 2
    upper_difference = max(roof_hits["north_wing"], roof_hits["south_wing"]) - roof_hits["west_link"]
    upper_story = model["levels"][-1]["floor_z_m"] - model["levels"][-2]["floor_z_m"]
    assert .65*upper_story < upper_difference < 1.4*upper_story, (upper_difference,upper_story,roof_hits)
    site = surface(o for o in assets if o.get("role") in {"site","site_stair","site_path"})
    courtyard_finish=[]
    for x in (7.94,8.18,8.43,8.67,8.92,9.25,10.2):
        hit = ray(site,(x,23.08,27.),-vertical,25.)
        assert hit is not None, x
        courtyard_finish.append(round(hit.z,5))
    assert max(courtyard_finish)-min(courtyard_finish)<.20,courtyard_finish
    eaves={}
    for tag in ("N","S"):
        deck=registered[f"ROOF-{tag}-FLAT-DECK"]
        corner_edges=set()
        for edge in deck.data.edges:
            a,c=(local(deck.matrix_world @ deck.data.vertices[i].co) for i in edge.vertices)
            dx,dy=abs(c[0]-a[0]),abs(c[1]-a[1])
            if min(dx,dy)>.2 and abs(c[2]-a[2])<.02 and max(a[0],c[0])<12:
                corner_edges.add(tuple(sorted([tuple(round(v,3) for v in a[:2]),tuple(round(v,3) for v in c[:2])])))
        pitched=registered[f"ROOF-{tag}-PITCHED-TILE-SKIRT"]
        rising=[float((pitched.matrix_world @ v.co).z) for v in pitched.data.vertices]
        eaves[tag]={"skirt_height_range_m":round(max(rising)-min(rising),4),
                    "western_diagonal_corner_edges":sorted(corner_edges)}
        assert eaves[tag]["skirt_height_range_m"]>.25 and corner_edges,tag

    observations=[]
    for i in (2,3,4):
        z=float(model["levels"][i]["floor_z_m"])
        for label,sign,front,floor in (("north",1,34.65,35.57),("south",-1,11.51,10.57)):
            stations=[]
            for x in (13.22,18.61,24.23,28.78):
                clear = ray(solid,(x,front-sign*.52,z+1.53),sign*north,1.38) is None
                guard = ray(solid,(x,front-sign*.52,z+.54),sign*north,1.05)
                step = ray(solid,(x,floor,z+.14),-vertical,.37)
                level_contact = step is not None and abs(step.z-z)<.03
                stations.append({"local_x_m":x,"open_at_shoulder":clear,"guard_in_ray":guard is not None,
                                 "floor_contact":level_contact})
            observations.append({"level":i+1,"wing":label,"stations":stations})
            assert sum(r["open_at_shoulder"] and r["guard_in_ray"] and r["floor_contact"] for r in stations)>=2,(i,label,stations)
    with scene_path.open("rb") as file:
        sha = hashlib.file_digest(file,"sha256").hexdigest()
    report={"passed":True,"part_id":model["part_id"],"model_sha256":sha,"arch_west_local_x_m":portal,
            "sign_west_local_x_m":main_sign,"roof_readback_display_z_m":roof_hits,
            "highest_wing_above_west_link_m":round(upper_difference,5),"local_upper_story_m":round(upper_story,5),
            "eaves_and_diagonal_corners":eaves,
            "courtyard_west_wall_even_finish_z_m":courtyard_finish,
            "upper_courtyard_gallery_readback":observations,
            "measurement_scope":"Saved geometry at selected points. Height values are display values."}
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


main()
