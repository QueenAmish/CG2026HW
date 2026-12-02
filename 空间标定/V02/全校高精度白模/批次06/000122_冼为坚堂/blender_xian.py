"""Save and photograph the editable marker-wise 260 asset in Blender."""

import argparse
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"批次03/000038_岭南堂"))
import blender_lingnan as review


BASE_DISPLAY=review.display
review.HERE=HERE
review.PALETTE.update({"masonry":(.718,.716,.693),"masonry_edge":(.817,.817,.802),"warm_stone":(.674,.666,.634),
                       "rough_stone":(.607,.615,.597),"terrace_tile":(.725,.731,.708),
                       "marquee_joint":(.528,.540,.525),"mullion":(.439,.471,.466),
                       "upholstery":(.732,.734,.709),"display":(.623,.673,.668),
                       "sculpture":(.714,.706,.683),"fabric":(.623,.650,.642)})
review.INTERIORS.update({"hall_reverse","media_117","media_111","room203","meeting_L3","foyer","main_stair",
                         "yang_front","yang_side"})


def lighting(scene,inside=False):
    BASE_DISPLAY(scene,inside)
    key=scene.camera.name if scene.camera else ""
    shade=scene.display.shading
    scene.render.film_transparent=key in review.ELEVATIONS
    scene.render.image_settings.color_mode="RGBA" if scene.render.film_transparent else "RGB"
    if key in review.INTERIORS or key in review.ELEVATIONS or key.startswith("floor_"):
        p=HERE.parents[1]/"批次05/000070_中文堂/neutral_white_model.sl"
        studio=bpy.context.preferences.studio_lights
        if studio.get(p.name) is None:
            studio.load(str(p),"STUDIO")
        shade.studio_light=p.name
        if key.startswith("floor_"):
            scene.view_settings.view_transform="Standard"
            shade.color_type="OBJECT"
            shade.show_object_outline=True
            shade.object_outline_color=(.465,.469,.451)
            level_shades={"floor":.824,"wall":.492,"door":.445,"trim":.600,"stair":.627,
                          "furniture":.668,"equipment":.588,"railing":.513,"sculpture":.583}
            for item in bpy.data.collections["Campus_Model"].all_objects:
                if item.type=="MESH":
                    gray=level_shades.get(item.get("role"),.66)
                    item.color=(gray,gray,gray,1.)
        elif key in review.ELEVATIONS:
            shade.color_type="OBJECT"
            shade.show_object_outline=True
            shade.object_outline_color=(.498,.50,.485)
            evidence_tone={"limestone":.777,"masonry":.689,"masonry_edge":.771,"warm_stone":.610,
                           "curtain_soft":.435,"glass":.435,"mullion":.397,"marquee_joint":.506,
                           "rough_stone":.588,"relief":.506}
            for item in bpy.data.collections["Campus_Model"].all_objects:
                if item.type=="MESH":
                    tone=evidence_tone.get(item.get("component_id","").rsplit("/",1)[-1],.675)
                    item.color=(tone,tone,tone,1.)
    else:
        shade.studio_light="studio.sl"
        shade.cavity_ridge_factor=.86
        shade.cavity_valley_factor=.93
    scene.world.color=(.856,.863,.849) if not inside else (.795,.802,.792)
    shade.show_shadows=False


def section(objects,at):
    plan=json.loads((HERE/"平面高程与构件.json").read_text(encoding="utf-8"))
    coordinate=Vector(plan["local_origin_v01_m"])
    north=Vector(plan["world_axes_matrix"][1])
    world=Vector((coordinate.x,coordinate.y,0))+at*Vector((north.x,north.y,0))
    normal=-Vector((north.x,north.y,0))
    for ob in objects:
        if ob.get("role") in ("roof","site","foundation","canopy") or ob.get("component_id","").startswith("site."):
            ob.hide_render=True
            continue
        projected=[normal.dot(ob.matrix_world@Vector(v)-world) for v in ob.bound_box]
        if min(projected)>.0003:
            ob.hide_render=True
        elif max(projected)>.0003:
            bm=bmesh.new()
            bm.from_mesh(ob.data)
            co=ob.matrix_world.inverted()@world
            no=(ob.matrix_world.to_3x3().transposed()@normal).normalized()
            bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.00015,plane_co=co,plane_no=no,clear_outer=True)
            g=ob.data.copy()
            bm.to_mesh(g)
            bm.free()
            ob.data=g


def visibility(objects,level,key,cut):
    for obj in objects:
        ident=obj["component_id"]
        if key in review.ELEVATIONS:
            visible=ident.startswith(("facade.","roof.","site.main_three","site.entry.outer","site.accessible","site.ramp"))
        elif level:
            visible=obj.get("level")==level and obj.get("role")!="ceiling" and not (
                ident.endswith("/light") or ".interior_lighting/" in ident or "architecture_and_lighting/plaster" in ident)
        else:
            visible=True
        obj.hide_render=not visible
    if cut is not None:
        section(objects,cut)


review.display=lighting
review.select=visibility


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("build","render"))
    p.add_argument("--views",nargs="*")
    p.add_argument("--quick",action="store_true")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if a.action=="build":
        review.build()
    else:
        review.render(a.views,a.quick)
