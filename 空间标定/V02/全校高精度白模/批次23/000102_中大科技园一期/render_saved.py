"""Render from the complete saved original, with in-memory assessment cuts."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

FLOOR_SIZES=(1420,710)
VIEWS={
    "south":(1480,1110),"east":(1260,1110),"north":(1480,1110),"west":(1260,1110),
    "roof":(1480,850),"exterior":(1480,1060),"wall_site":(1420,960),"section":(1480,1130),
    "interior":(1400,960),"match_south":(1440,1160),"match_southwest":(1450,1170),
    "southwest_arc_detail":(1400,1040),"southeast_crown_detail":(1400,990),
    "entry_west":(1400,940),"entry_east":(1400,940),"metro_portal":(1400,940),
    "L2_reading":(1400,940),"L2_training":(1400,950),"L2_meeting":(1400,950),
    "L15_round_office":(1400,950),"stair_section":(1300,1100),"site_section":(1400,940),
    "L16_roof_classroom":(1400,950),"match_east_upper":(1400,980),
    "east_roof_recess_near":(1350,950),"match_L2_stage":(1400,960),
    "L2_hall_ceiling":(1400,960),"L2_stage_monitor":(1350,950),
}

def level_objects(l):
    return set(bpy.data.collections["628 A · "+l].all_objects)

def cut_object(obj,plane,normal):
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    geom=list(bm.verts)+list(bm.edges)+list(bm.faces)
    cuts=bmesh.ops.bisect_plane(bm,geom=geom,dist=.00002,plane_co=plane,plane_no=normal,
                              clear_inner=True,clear_outer=False)
    edges=[e for e in cuts["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
    if edges:
        try:
            bmesh.ops.holes_fill(bm,edges=edges,sides=0)
        except RuntimeError:
            pass
    if bm.faces:
        parent=obj.data
        modified=parent.copy()
        bm.to_mesh(modified)
        obj.data=modified
    else:
        parent=None
        obj.hide_render=True
    bm.free()
    return parent

def select_for(name,all_mesh,scene):
    roof=set(bpy.data.collections["628 A · roof envelope and crowns"].all_objects)
    site=set(bpy.data.collections["628 A · local site display"].all_objects)
    if name.startswith("floor_"):
        level=name.removeprefix("floor_")
        visible=level_objects(level)
        # Isolate occupied interiors below eye level; the upper faces of solid treads remain.
        hide=all_mesh-visible
        if level=="RF":
            hide -= {o for o in roof if o.name=="RF-terrace-boundary-caps"}
        return hide,None
    if name in {"section","stair_section","site_section"}:
        normal,offset=((0,1,0),13.16) if name=="section" else (((1,0,0),2.93) if name=="stair_section" else ((0,1,0),10.32))
        plane=Vector(normal)*offset
        hide=set()
        if name in ("site_section","stair_section"):
            visible_levels={"B1","L1","L2"} if name=="site_section" else {"L3","L4","L5","L6","L7"}
            keep=set().union(*(level_objects(l) for l in visible_levels))
            hide=all_mesh-(keep|site)
        return hide,(plane,Vector(normal))
    if name in ("match_south", "match_southwest","roof"):
        return level_objects("B1")|{obj for obj in all_mesh if obj.name=="Frozen display terrain beyond work"},None
    if name in ("south","west","east","north","exterior","wall_site"):
        return level_objects("B1"),None
    return set(),None

def render(work,views):
    saved=work/"model.blend"
    hash_=hashlib.sha256(saved.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(saved),load_ui=False)
    scene=bpy.context.scene
    cams={o.name:o for o in scene.objects if o.type=="CAMERA"}
    all_mesh={obj for obj in scene.objects if obj.type=="MESH"}
    dest=work/"visual"
    dest.mkdir(exist_ok=True)
    if not views:
        views=list(VIEWS)+sorted(k for k in cams if k.startswith("floor_"))
    old={}
    manifest_path=work/"渲染来源.json"
    if manifest_path.is_file():
        old=json.loads(manifest_path.read_text(encoding="utf-8"))
    results=old.get("images",{}) if old.get("model_blend_sha256")==hash_ else {}
    for name in views:
        hide,clip=select_for(name,all_mesh,scene)
        for obj in all_mesh:
            obj.hide_render=obj in hide
        prev={}
        if clip:
            plane,normal=clip
            for obj in all_mesh-hide:
                if "part_id" not in obj and name!="section":
                    continue
                inv=obj.matrix_world.inverted()
                holder=bpy.data.objects["L1-continuous-concrete-slab"]
                plane_w=holder.matrix_world@plane
                world_normal=(holder.matrix_world.to_3x3()@normal).normalized()
                n=(obj.matrix_world.to_3x3().transposed()@world_normal).normalized()
                p=inv@plane_w
                bb=[Vector(v) for v in obj.bound_box]
                values=[(q-p).dot(n) for q in bb]
                if max(values)<-.00005:
                    obj.hide_render=True
                elif min(values)<-.00005:
                    data=cut_object(obj,p,n)
                    if data is not None:
                        prev[obj]=data
        scene.camera=cams[name]
        scene.display.shading.show_shadows=not (name.startswith("floor_") or name=="roof")
        scene.view_settings.exposure=.34 if name.startswith("floor_") else .93 if name in {"interior","L2_reading","L2_training","L2_meeting","L15_round_office","L16_roof_classroom","match_L2_stage","L2_hall_ceiling","L2_stage_monitor"} else .59
        scene.render.resolution_x,scene.render.resolution_y=VIEWS.get(name,FLOOR_SIZES)
        scene.render.filepath=str((dest/(name+".png")).resolve())
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
        for obj,mesh in prev.items():
            tmp=obj.data
            obj.data=mesh
            bpy.data.meshes.remove(tmp)
        f=dest/(name+".png")
        results[name]={"sha256":hashlib.sha256(f.read_bytes()).hexdigest(),"size":[scene.render.resolution_x,scene.render.resolution_y],
                       "assessment_cut":name if clip else None,
                       "camera_location_world_m":[round(v,5) for v in scene.camera.location]}
    manifest_path.write_text(json.dumps({"model_blend_sha256":hash_,"images":results},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work",type=Path,default=Path(__file__).resolve().parent)
    parser.add_argument("views",nargs="*")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    render(args.work.resolve(),args.views)


