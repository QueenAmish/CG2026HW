"""Independently reopen the 274 white model and probe seats, roof apertures and site joins."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"共享"))
from check_model import make_tree, point_z_error


def require(condition,message):
    if not condition:
        raise ValueError(message)


def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def probe(tree,q,z=85):
    hit=tree.ray_cast(Vector((q[0],q[1],z)),Vector((0,0,-1)),110)[0]
    return None if hit is None else hit.z


def test():
    model=read("model.json")
    proposal=read("平面高程与功能.json")
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    root=bpy.data.collections["Campus_Model"].all_objects
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    objects={o["component_id"]:o for o in root if o.type=="MESH"}
    supports=lambda collection: make_tree(collection,deps)
    origin=Vector(proposal["world_origin_at_building_xy_m"])
    u,v=map(Vector,proposal["local_axis_x_y"])
    def coordinate(x,y,z):
        xy=origin+u*x+v*y
        return Vector((*xy,z))

    stage=supports([o for key,o in objects.items() if key.startswith("structural.") and ".slab/" in key])
    actual=Counter()
    seats={}
    errors=[]
    for ident,obj in objects.items():
        match=re.fullmatch(r"room\.(\d+)\.seat\.(\d+)/metal",ident)
        if not match:
            continue
        room,seat=match.groups()
        xyz=[obj.matrix_world @ v.co for v in obj.data.vertices]
        lo=min(x.z for x in xyz)
        plate=[x for x in xyz if abs(x.z-lo)<.005]
        # A four-legged classroom chair needs four supported corners; a pedestal seat needs the whole plate.
        verify=sorted(plate,key=lambda x:(x.x,x.y))
        for p in verify[::max(1,len(verify)//5)]:
            diff=point_z_error(stage,p)
            require(diff is not None and diff < .026,f"chair support {room}.{seat} {diff}")
            errors.append(diff)
        actual[room]+=1
        seats[(room,seat)]=verify[0]
    expected={"105":382,"201":93,"203":48,"204":54,"206":143,"207":193,"301":66,"305":60}
    require(dict(actual)==expected,f"seat register mismatch {actual}")
    require(len({tuple(round(q,3) for q in p) for p in seats.values()})==1039,
            "duplicated installed seat location")
    floors={row["id"]:row["floor_z_m"] for row in model["levels"]}
    arcs=[]
    for level in ("L7","L8","L9"):
        mesh=supports([obj for name,obj in objects.items() if name.startswith(f"facade.S.arcade.{level}/")])
        for index in range(6):
            x=-11.86+(index+.5)*23.72/6
            start=coordinate(x,-22,floors[level]+1.71)
            hit=mesh.ray_cast(start,Vector((*v,0)),2.09)[0]
            require(hit is None,f"south arcade hole blocked {level} {index}")
            xpost=-11.86+index*23.72/6
            h=mesh.ray_cast(coordinate(xpost,-22,floors[level]+1.71),Vector((*v,0)),2.09)[0]
            require(h is not None,f"south arcade pier missing {level} {index}")
            arcs.append([level,index+1])

    ref=bpy.data.collections["Review_Reference"]
    central=supports([objects["site.terrain_contact_surface/terrain"]])
    exterior=supports([o for o in ref.all_objects if o.get("component_id")=="context.native_terrain/terrain"])
    patch=[Vector(p) for p in proposal["site"]["patch_xy_world"]]
    seam=[]
    centroid=sum(patch[:-1],Vector((0,0)))/len(patch[:-1])
    for a,b in zip(patch,patch[1:]):
        for i in range(1,26):
            q=a.lerp(b,i/26)
            inward=(centroid-q).normalized()
            zi=probe(central,q+inward*.023)
            zo=probe(exterior,q-inward*.023)
            require(zi is not None and zo is not None and abs(zi-zo)<.030,"terraing seam is open or discontinuous")
            seam.append(abs(zi-zo))
    statue=objects["sculpture.luxun.campus_photo_bust/sculpture"]
    mount=supports([obj for key,obj in objects.items() if key.startswith("sculpture.luxun.plinth/")])
    bust=[statue.matrix_world @ x.co for x in statue.data.vertices]
    min_z=min(x.z for x in bust)
    feet=[x for x in bust if x.z < min_z+.007]
    probed=[(p,probe(mount,p,min_z+.055)) for p in feet]
    contacts=[abs(q-p.z) for p,q in probed if q is not None]
    require(len(contacts)==len(feet) and max(contacts)<=.011, "sculpture base contact separated")
    bm=bmesh.new()
    bm.from_mesh(statue.data)
    n=sum(not e.is_manifold for e in bm.edges)
    bm.free()
    require(n==0,"sculpture must be a closed mesh at handoff")
    result={"passed":True,"source_blend":"model.blend","building_part":model["part_id"],
            "documented_room_installed_seats":dict(sorted(actual.items())),"installed_seats_total":sum(actual.values()),
            "seat_support_points":len(errors),"seat_support_max_abs_delta_m":max(errors),
            "open_south_arcade_paired_void_and_pier_checks":arcs,
            "site_patch_seam_pairs":len(seam),"max_terrain_step_over_46mm_m":max(seam),
            "statue_triangle_count":len(statue.data.polygons),"statue_non_manifold_edges":n,
            "statue_contact_points":len(contacts),"statue_contact_max_abs_delta_m":max(contacts)}
    (HERE/"中文堂专项保存回读.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))


if __name__=="__main__":
    test()
