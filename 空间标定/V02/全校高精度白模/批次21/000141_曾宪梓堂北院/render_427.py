"""Reopen 427 and render its fixed cameras and nondestructive review cuts."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector


HERE=Path(__file__).resolve().parent
DEFAULT=("south","east","north","west","exterior","wall_site","section","interior",
         "floor_L1","floor_L2","floor_L3","floor_L4","floor_L5","floor_L6",
         "roof","near_SW","near_NE","near_eave","entry","entry_detail",
         "corridor_L5","room_504","room_101","room_117","west_court","section_stair","annex_off")


def cut_object(obj, origin, normal, answer):
    original=obj.data
    bm=bmesh.new()
    bm.from_mesh(original)
    local_origin=obj.matrix_world.inverted()@origin
    local_normal=obj.matrix_world.to_3x3().transposed()@normal
    outcome=bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],
                 dist=.000025,plane_co=local_origin,plane_no=local_normal,clear_outer=True, clear_inner=False)
    if not bm.faces:
        obj.hide_render=True
        bm.free()
        return
    cut=[item for item in outcome["geom_cut"] if isinstance(item,bmesh.types.BMEdge) and item.is_boundary]
    if cut and obj.get("role") in {"wall","stair","floor","column","furniture","equipment","roof"}:
        try:
            bmesh.ops.holes_fill(bm,edges=cut,sides=0)
        except ValueError:
            pass
    disposable=original.copy()
    bm.to_mesh(disposable)
    bm.free()
    disposable.update()
    obj.data=disposable
    answer[obj]=original


def read_z_bounds(obj,origin,normal):
    values=[((obj.matrix_world@Vector(co))-origin).dot(normal) for co in obj.bound_box]
    return min(values),max(values)


def cut_plane(obs,origin,normal,restore):
    for obj in obs:
        if obj.hide_render:
            continue
        minimum,maximum=read_z_bounds(obj,origin,normal)
        if minimum>.00002:
            obj.hide_render=True
        elif maximum>.00002:
            cut_object(obj,origin,normal,restore)


def render_one(scene,name,objects,levels,u,v,base,output):
    restore={}
    for obj in objects:
        obj.hide_render=False
    colors={obj:tuple(obj.color) for obj in objects}
    shading=scene.display.shading
    shading.light="STUDIO"
    shading.color_type="MATERIAL"
    shading.show_shadows=True
    shading.show_cavity=True
    shading.cavity_type="BOTH"
    shading.studio_light="paint.sl"
    scene.world.color=(.86,.873,.889)
    scene.view_settings.view_transform="AgX"
    scene.render.resolution_x=1560
    scene.render.resolution_y=930
    if name in {"east","west","near_NE","near_eave","room_101","room_117","room_504","entry_detail","section_stair"}:
        scene.render.resolution_x=1280
        scene.render.resolution_y=1050
    if name in {"south","north","exterior"}:
        scene.render.resolution_x=1660
        scene.render.resolution_y=900
    if name in {"corridor_L5","entry"}:
        scene.render.resolution_x=1480
        scene.render.resolution_y=1000
    if name in {"interior","section_stair"} or name.startswith("floor_"):
        shading.show_shadows=False
    if name.startswith("floor_") or name=="interior":
        lv=name.split("_")[-1] if name.startswith("floor_") else "L1"
        limit=levels[lv]+(1.46 if name.startswith("floor_") else 1.96)
        if name.startswith("floor_"):
            scene.render.resolution_x=1700
            scene.render.resolution_y=900
            shading.light="FLAT"
            scene.view_settings.view_transform="Standard"
            shading.cavity_type="WORLD"
            scene.world.color=(.94,.948,.953)
            floor_tones={"slab":.84,"paint":.51,"plaster":.50,"wall":.46,"stone":.70,"metal":.46,"glass":.58,"wood":.56,"cabinet":.67,"fixture":.52,"soft":.58,"roof":.82,"rail":.66}
            for mat in bpy.data.materials:
                f=floor_tones.get(mat.name.removeprefix("427 "),.63)
                mat.diffuse_color=(f,f,f,1)
        for obj in objects:
            part=obj.get("level_id")
            cid=obj["component_id"]
            ancillary=(lv=="L1" and cid.startswith("427.entry.")) or (lv=="L6" and cid.startswith("427.roof."))
            if (part!=lv and not ancillary) or obj.get("role")=="site" or "foundation-" in obj.name:
                obj.hide_render=True
        cut_plane(objects,Vector((0.,0.,limit)),Vector((0.,0.,1.)),restore)
    elif name=="section":
        scene.render.resolution_x=1580
        scene.render.resolution_y=1040
        cut_plane(objects,base+v*8.46,-v,restore)
    elif name=="section_stair":
        cut_plane(objects,base+u*3.1,-u,restore)
    elif name=="annex_off":
        for obj in objects:
            if obj["component_id"].startswith("427.candidate-"):
                obj.hide_render=True
    elif name in {"corridor_L5","room_101","room_117","room_504"}:
        shading.studio_light="427_neutral.sl"
        shading.studiolight_rotate_z=.19
        shading.show_shadows=False
        shading.cavity_ridge_factor=1.04
        shading.cavity_valley_factor=.88
    else:
        shading.studiolight_rotate_z=.0
    scene.camera=bpy.data.objects["CAM427."+name]
    scene.render.filepath=str(output/f"{name}.png")
    bpy.ops.render.render(write_still=True)
    for obj,original in restore.items():
        temp=obj.data
        obj.data=original
        bpy.data.meshes.remove(temp)
    for obj,rgba in colors.items():
        obj.color=rgba


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--size",type=int,default=100)
    p.add_argument("--output",type=Path,default=HERE/"visual")
    p.add_argument("--views",nargs="+",choices=DEFAULT)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    output=a.output.resolve()
    output.mkdir(exist_ok=True,parents=True)
    model=HERE/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False)
    manifest=json.loads((HERE/"model.json").read_text(encoding="utf8"))
    design=json.loads((HERE/"开工图坐标.json").read_text(encoding="utf8"))
    scene=bpy.data.scenes[manifest["scene"]]
    bpy.context.window.scene=scene
    scene.render.resolution_percentage=a.size
    bpy.context.preferences.studio_lights.load(str(HERE/"427_neutral.sl"),"STUDIO")
    axes=design["axes"]
    u,v=Vector((*axes["u_unit"],0.)),Vector((*axes["v_unit"],0.))
    base=Vector((*axes["anchor_xy_m"],0.))
    levels={row["id"]:row["floor_z_m"] for row in manifest["levels"]}
    objects=[item for item in bpy.data.collections[manifest["collection"]].all_objects if item.type=="MESH"]
    for name in a.views or DEFAULT:
        render_one(scene,name,objects,levels,u,v,base,output)
    if not a.views and a.size==100 and output==(HERE/"visual").resolve():
        def digest(path):
            return sha256(path.read_bytes()).hexdigest()
        receipts={"model_sha256":digest(model),"views":[{"name":f"{view}.png","sha256":digest(output/f"{view}.png")} for view in DEFAULT]}
        (HERE/"渲染来源.json").write_text(json.dumps(receipts,ensure_ascii=False,indent=2)+"\n",encoding="utf8")

if __name__=="__main__":
    main()



