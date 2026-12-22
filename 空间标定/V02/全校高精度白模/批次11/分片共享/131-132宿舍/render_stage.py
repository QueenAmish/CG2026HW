"""Render the saved courtyard model and its project-specific door or elevator details."""

import argparse
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

here=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(here),str(here.parent/"批八构件基准")]
import render_yard as standard
from courtyard_variant import CourtyardFrame


def inspect_lift_section(review,middle,back):
    origin=review.point((middle-.084,back,review.z))
    direction=(review.point((middle+1.,back,review.z))-origin).normalized()
    bpy.context.view_layer.update()
    for item in review.scene.objects:
        if item.type!="MESH":
            continue
        dist=[(item.matrix_world@Vector(p)-origin).dot(direction) for p in item.bound_box]
        if max(dist)<-1.e-5:
            item.hide_render=True
        elif min(dist)<-1.e-5:
            geo=bmesh.new()
            geo.from_mesh(item.data)
            norm=(item.matrix_world.to_3x3().transposed()@direction).normalized()
            bmesh.ops.bisect_plane(geo,geom=[*geo.verts,*geo.edges,*geo.faces],dist=.00007,
                                   plane_co=item.matrix_world.inverted()@origin,plane_no=norm,
                                   clear_inner=True,clear_outer=False)
            geo.to_mesh(item.data)
            geo.free()
    review.render("lift_section",(middle,back*.68,review.z+10.17),(middle-82,back*.68,review.z+10.17),
                  scale=36.,res=(1290,1030))


def show_lift(review,entry):
    l,old,r,div=entry["gallery_local_uv_bounds_m"]
    back=entry["shaft_local_uv_bounds_m"][3]
    x=(l+r)/2.
    z=review.z
    review.render("lift_exterior",(x,div-1.1,z+10.35),(x-11.4,back+20.3,z+15.91),
                  scale=34.8,res=(1480,1030))
    review.render("lift_gallery_side",(x,old+1.29,z+14.54),(x+10.3,back+7.15,z+18.52),
                  scale=17.9,res=(1490,1010))
    shade=review.scene.display.shading
    original=shade.studio_light,shade.show_shadows
    shade.studio_light="studio.sl"
    shade.show_shadows=False
    up=review.model["levels"][1]["floor_z_m"]
    review.render("lift_landing_closed",(x+.14,div+.147,up+1.19),(x-.371,old+.431,up+1.52),lens=19.)
    review.render("lift_parked_car",(x+.098,div+1.73,z+1.184),(x-.278,div-.679,z+1.561),lens=17.)
    shade.studio_light,shade.show_shadows=original


def show_131_door(review):
    z=review.model["levels"][1]["floor_z_m"]
    x=(review.opts["bays"][2]+review.opts["bays"][3])*.5*review.l
    c=review.f.corridor_south
    shade=review.scene.display.shading
    shade.studio_light="studio.sl"
    shade.show_shadows=False
    review.render("room_entry_braced_door",(x+.453,c-.342,z+1.35),
                  (x-.424,c+.842,z+1.50),lens=18.,res=(1410,920))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    parser.add_argument("--only-extras",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    standard.YardPlan=CourtyardFrame
    review=standard.Review(args.building.resolve())
    if not args.only_extras:
        review.exteriors()
        review.interiors()
        review.plans()
    if lift:=review.model.get("elevator_attachment"):
        show_lift(review,lift)
    else:
        show_131_door(review)
    if not args.only_extras:
        review.section()
    if lift:
        # Reopen again to keep the shaft cut independent of the original stair section.
        review=standard.Review(args.building.resolve(),["lift_section"])
        l,_,r,back=lift["shaft_local_uv_bounds_m"]
        inspect_lift_section(review,(l+r)/2.,back)
