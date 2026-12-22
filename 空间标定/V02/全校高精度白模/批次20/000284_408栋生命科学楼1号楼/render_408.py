"""Reopen and render the final scene. Section cuts are applied to temporary mesh copies."""

import argparse
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument("--views",nargs="+")
parser.add_argument("--size",type=int,default=100)
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
description=json.loads((HERE/"model.json").read_text(encoding="utf-8"))
diagram=json.loads((HERE/"开工图坐标.json").read_text(encoding="utf-8"))
scene=bpy.data.scenes[description["scene"]]
bpy.context.window.scene=scene
mesh_objects=[o for o in bpy.data.collections[description["collection"]].all_objects if o.type=="MESH"]
rootz=diagram["candidate_floor_z_m"]
floors={row["id"]:row["floor_z_m"] for row in description["levels"]}
path=HERE/"visual"
path.mkdir(exist_ok=True)
flat_preview = {
    "floor":(.62,.63,.64,1), "plaster":(.87,.87,.85,1), "brick":(.77,.77,.75,1),
    "stone":(.85,.85,.83,1), "furn":(.50,.49,.47,1), "soft":(.51,.51,.51,1),
    "metal":(.46,.46,.46,1), "trim":(.70,.70,.69,1), "white":(.91,.91,.90,1)
}
original_colors={name:tuple(bpy.data.materials[name].diffuse_color) for name in flat_preview}
scene.render.resolution_percentage=args.size
scene.display.render_aa="8"
uaxis=Vector((*diagram["u_axis"],0))
vaxis=Vector((*diagram["v_axis"],0))
basis=Vector((*diagram["origin_xy_m"],rootz))
DEFAULT=["south","east","north","west","exterior","wall_site","section","interior",
         "floor_L1","floor_L2","floor_L3","floor_L4","roof","near_NE","near_SE",
         "east_entry","north_entry","west_joint","hall_124","hall_stage","teaching_L4",
         "site_east","site_north","site_south","site_west","near_NE_eave","near_E_paired_arches"]

def cut(obj, point, normal, restore):
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    local_point=obj.matrix_world.inverted()@point
    local_normal=obj.matrix_world.to_3x3().transposed()@normal
    ops=bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.00002,
                    plane_co=local_point,plane_no=local_normal,clear_outer=True,clear_inner=False)
    if not bm.faces:
        obj.hide_render=True
        bm.free()
        return
    edge_cut=[edge for edge in ops["geom_cut"] if isinstance(edge,bmesh.types.BMEdge) and edge.is_boundary]
    if edge_cut and obj.get("role") not in {"site","window","railing","trim"}:
        try:
            bmesh.ops.holes_fill(bm,edges=edge_cut,sides=0)
        except ValueError:
            pass
    original=obj.data
    clone=original.copy()
    bm.to_mesh(clone)
    bm.free()
    clone.update()
    restore[obj]=original
    obj.data=clone

for view in (args.views or DEFAULT):
    restore={}
    for obj in mesh_objects:
        obj.hide_render=False
    if view.startswith("floor_") or view=="interior":
        level=view.split("_")[-1] if view.startswith("floor_") else "L1"
        limit=floors[level]+1.85 if view!="interior" else floors[level]+2.36
        for obj in mesh_objects:
            role=obj.get("role")
            lev=obj.get("level_id")
            if role in {"site","foundation","connection"} or (lev and lev!=level):
                obj.hide_render=True
                continue
            if view=="interior" and obj.get("component_id","").startswith("L1.124.") and role=="equipment":
                # Visible low objects remain, and the hall wall section is still open.
                limit_pos=floors[level]+3.7
            else:
                limit_pos=limit
            bounds=[obj.matrix_world@Vector(corner) for corner in obj.bound_box]
            if min(v.z for v in bounds)>limit_pos:
                obj.hide_render=True
            elif max(v.z for v in bounds)>limit_pos:
                cut(obj,Vector((0,0,limit_pos)),Vector((0,0,1)),restore)
    elif view=="section":
        point=basis+vaxis*41.0
        plane=-vaxis
        for obj in mesh_objects:
            bounds=[obj.matrix_world@Vector(corner) for corner in obj.bound_box]
            values=[(p-point).dot(plane) for p in bounds]
            if min(values)>.0001:
                obj.hide_render=True
            elif max(values)>.0001:
                cut(obj,point,plane,restore)
    shading=scene.display.shading
    if view.startswith("floor_"):
        shading.light="FLAT"
        shading.show_shadows=False
        for name,value in flat_preview.items():
            bpy.data.materials[name].diffuse_color=value
    else:
        shading.light="STUDIO"
        shading.show_shadows=True
        for name,value in original_colors.items():
            bpy.data.materials[name].diffuse_color=value
    shading.studio_light="paint.sl" if view.startswith("near_") else "studio.sl"
    scene.camera=bpy.data.objects[view]
    scene.render.filepath=str(path/f"{view}.png")
    bpy.ops.render.render(write_still=True)
    for obj,original in restore.items():
        clone=obj.data
        obj.data=original
        bpy.data.meshes.remove(clone)




if args.views is None:
    import hashlib
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    sources={"model_sha256":digest(HERE/"model.blend"),
             "views":[{"name":f"{name}.png","sha256":digest(path/f"{name}.png")} for name in DEFAULT]}
    (HERE/"渲染来源.json").write_text(json.dumps(sources,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

