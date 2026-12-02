"""Save and render the 274 campus white model using the approved level and metadata convention."""

import argparse
from pathlib import Path
import sys
import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"批次03/000038_岭南堂"))
import blender_lingnan as renders


base_display=renders.display


def neutral_review(scene,inside=False):
    base_display(scene,inside)
    shading=scene.display.shading
    key=scene.camera.name if scene.camera else ""
    scene.render.film_transparent=key in renders.ELEVATIONS
    scene.render.image_settings.color_mode="RGBA" if scene.render.film_transparent else "RGB"
    if key=="exterior":
        scene.world.color=(.86,.866,.857)
        shading.studio_light="studio.sl"
        shading.studiolight_rotate_z=.27
        shading.cavity_ridge_factor=.92
        shading.cavity_valley_factor=1.02
        shading.show_shadows=False
        return
    bulb=HERE/"neutral_white_model.sl"
    lights=bpy.context.preferences.studio_lights
    if lights.get(bulb.name) is None:
        lights.load(str(bulb),"STUDIO")
    shading.studio_light=bulb.name
    shading.studiolight_rotate_z=.16
    shading.cavity_ridge_factor=.67
    shading.show_shadows=False
    scene.world.color=(.94,.944,.936) if key in renders.ELEVATIONS else (.79,.794,.785)
    if key.startswith("floor_"):
        scene.view_settings.view_transform="Standard"
        shading.show_object_outline=True
        shading.object_outline_color=(.44,.442,.434)
    elif key in renders.ELEVATIONS:
        shading.show_object_outline=True
        shading.object_outline_color=(.576,.576,.567)


def visibility(objects,level,name,cut):
    for obj in objects:
        identity=obj["component_id"]
        if name in renders.ELEVATIONS:
            visible=identity.startswith(("facade.","roof.","site.entry.","site.masonry_grade"))
        elif level:
            visible=(obj.get("level")==level and obj.get("role")!="ceiling"
                     and ".ceiling_fittings/" not in identity and not identity.endswith("/light"))
        else:
            visible=True
        obj.hide_render=not visible
    if cut is not None:
        renders.cut_preview(objects,cut)


renders.HERE=HERE
renders.PALETTE.update({"masonry":(.723,.718,.691),"masonry_edge":(.674,.674,.651),
                        "rough_stone":(.618,.618,.595),"foot_pavers":(.576,.623,.606),
                        "fabric":(.744,.742,.714),"mullion":(.429,.459,.450),
                        "upholstery":(.720,.714,.686),"display":(.617,.665,.664)})
renders.INTERIORS.update({"hall105_stage","seminar206","conference301","history_gallery","study701","stair_core","foyer_display"})
renders.select=visibility
renders.display=neutral_review


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","render"))
    p.add_argument("--views",nargs="*")
    p.add_argument("--quick",action="store_true")
    p.add_argument("--cycles",action="store_true")
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.action=="build":
        renders.build()
    else:
        renders.render(args.views,args.quick,args.cycles)
