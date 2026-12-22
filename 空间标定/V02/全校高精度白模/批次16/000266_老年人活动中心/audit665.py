"""Check 665 openings, grade seams, house number, and sky court from the saved mesh."""
import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent


def mapped(obj):
    return [obj.matrix_world@v.co for v in obj.data.vertices]


def tree(objects):
    vertices,faces=[],[]
    for obj in objects:
        n=len(vertices)
        vertices.extend(mapped(obj))
        faces.extend([n+k for k in p.vertices] for p in obj.data.polygons)
    return BVHTree.FromPolygons(vertices,faces)


def average(values):
    return sum(values,Vector())/len(values)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder",type=Path,nargs="?",default=ROOT)
    ap.add_argument("--out",type=Path)
    args=ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    folder=args.folder.resolve()
    data=json.loads((folder/"model.json").read_text(encoding="utf8"))
    grade_data=json.loads((folder/"接地剖面.json").read_text(encoding="utf8"))
    frozen=json.loads(gzip.decompress((folder/"terrain_input.json.gz").read_bytes()).decode("utf8"))
    native=BVHTree.FromPolygons([Vector(v) for v in frozen["vertices"]],frozen["faces"])
    blend=folder/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    objs={ob["component_id"]:ob for ob in bpy.data.collections["Campus_Model"].all_objects}
    frame=data["transform"]
    t,u,v=(frame[k] for k in ("translation","u","v"))
    def world(x,y,z):
        return Vector((t[0]+x*u[0]+y*v[0],t[1]+x*u[1]+y*v[1],z))
    def local(p):
        return ((p.x-t[0])*u[0]+(p.y-t[1])*u[1],(p.x-t[0])*v[0]+(p.y-t[1])*v[1],p.z)
    walls={k:tree([ob]) for k,ob in objs.items() if ob["role"]=="wall"}
    result={"door_openings":0,"window_openings":0}
    for key,item in objs.items():
        role=item["role"]
        if role=="window":
            parent=key.rsplit("-opening-",1)[0]
            corners=mapped(item)
            focus=average(corners)+Vector((0,0,.13))
            normal=(average(corners[4:8])-average(corners[:4])).normalized()
        elif role=="door_frame" and "-jamb" in key and not key.startswith("L1-gate-"):
            parent=re.sub(r"(-door|-opening-\d+)-jamb$","",key)
            corners=mapped(item)
            focus=average(corners[:16])+Vector((0,0,.23))
            normal=(average(corners[4:8])-average(corners[:4])).normalized()
        else:
            continue
        hull=walls[parent]
        hit=hull.ray_cast(focus-normal*.45,normal,.95)[0]
        verify=Vector((focus.x,focus.y,max(v.z for v in corners)+.075))
        lintel=hull.ray_cast(verify-normal*.45,normal,.95)[0]
        if hit is not None or lintel is None:
            raise ValueError(f"Saved mesh does not show a physical opening: {key}")
        result["window_openings" if role=="window" else "door_openings"]+=1
    grade=tree([objs["site-feathered-road-and-665-court-entry"]])
    def z_at(subject,x,y):
        hit=subject.ray_cast(world(x,y,46),Vector((0,0,-1)),54)[0]
        if hit is None:
            raise ValueError(f"Missing saved surface at {x:.3f}, {y:.3f}")
        return hit.z
    x0,x1,y0,y1=grade_data["patch_bounds_local"]
    cx,cy=grade_data["southeast_clip_local"]
    outlines=((x0,y0),(cx,y0),(cx,cy),(x1,cy),(x1,y1),(x0,y1))
    seam=[]
    for a,b in zip(outlines,outlines[1:]+outlines[:1]):
        dx,dy=b[0]-a[0],b[1]-a[1]
        n=math.hypot(dx,dy)
        for j in range(83):
            share=(j+.5)/83
            x=a[0]+share*dx-dy/n*.001
            y=a[1]+share*dy+dx/n*.001
            seam.append(abs(z_at(grade,x,y)-z_at(native,x,y)))
    if max(seam)>.030:
        raise ValueError(f"Saved site grade seam exceeds tolerance by {max(seam):.6f} m")
    z=data["floor_first_display_m"]
    x,y,g=data["entry_portal_local_xyz"]
    stair=tree([objs["L1-entrance-three-solid-stair-treads-and-apron"]])
    tread=[z_at(stair,21.629-(i+.5)*.344,y) for i in range(3)]
    if max(abs(a-(z-.51+.17*(i+1))) for i,a in enumerate(tread))>.03:
        raise ValueError(f"Tread top inconsistent {tread}")
    outline=data["primary_world_outline"]
    footing=mapped(objs["foundation-plinth-and-main-sole"])
    actual_outline=[list(p)[:2] for p in footing[:len(outline)]]
    a,b,c,d=data["court_local_rectangle"]
    sky=tree(list(objs.values()))
    court_queries=[]
    for yy in (c+.73,(c+d)/2,d-.75):
        for xx in (a+1.20,(a+b)/2,b-1.21):
            start=world(xx,yy,z+.64)
            collision=sky.ray_cast(start,Vector((0,0,1)),29)[0]
            if collision is not None:
                raise ValueError(f"Court is occluded in the saved file at {xx:.2f},{yy:.2f}")
            court_queries.append([xx,yy])
    shelf=tree([objs["L1-six-wall-plaques-and-house-number-backing"]])
    sign=tree([objs["L1-building-name-and-665-carved-lettering"]])
    plaque_layer=[]
    for yy in (-11.615,-11.54,-11.465,-11.39,-11.315):
        for height in (1.82,1.86,1.90,1.94):
            origin=world(g+.16,yy,z+height)
            direction=Vector((-u[0],-u[1],0))
            digit=sign.ray_cast(origin,direction,.26)[0]
            backing=shelf.ray_cast(origin,direction,.26)[0]
            if digit is not None:
                if backing is None:
                    raise ValueError("House number crosses outside its backing plate")
                plaque_layer.append(local(digit)[0]-local(backing)[0])
    if not plaque_layer:
        raise ValueError("No saved digit could be paired with the plaque backing")
    floor_points=[]
    for level in ("L2","L3","L4"):
        slab=tree([objs[level+"-concrete-slab"]])
        expected=next(row["floor_z_m"] for row in data["levels"] if row["id"]==level)
        inner=((a-.071,(c+d)/2),(b+.071,(c+d)/2),((a+b)/2,c-.071),((a+b)/2,d+.071))
        floor_points+= [abs(z_at(slab,xx,yy)-expected) for xx,yy in inner]
    if max(floor_points)>.03:
        raise ValueError("Court rail foot records do not meet floor slab")
    with blend.open("rb") as stream:
        fingerprint=hashlib.file_digest(stream,"sha256").hexdigest()
    report={"passed":True,"model_sha256":fingerprint,"part_id":data["part_id"],"opening_checks":result,
            "open_court_vertical_clear_queries":court_queries,"court_rail_foot_support_m":floor_points,
            "digit_front_to_plaque_surface_m":plaque_layer,
            "terrain_boundary_probes":len(seam),"max_terrain_boundary_delta_m":max(seam),
            "entrance_tread_tops_m":tread,"saved_foundation_outline_xy":actual_outline}
    print(json.dumps(report,ensure_ascii=False))
    if args.out:
        args.out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
