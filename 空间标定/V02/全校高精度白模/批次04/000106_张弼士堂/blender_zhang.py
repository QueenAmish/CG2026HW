"""Replay the saved campus white-model renderer with 486's scene and materials."""

import argparse
from pathlib import Path
import sys


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"批次03/000038_岭南堂"))
import blender_lingnan as render


def visibility(objects,level,key,cut):
    for ob in objects:
        identity=ob["component_id"]
        if key in render.ELEVATIONS:
            visible=identity.startswith(("facade.","roof.","site.entry."))
        elif level:
            visible=ob.get("level")==level and not (ob.get("role")=="ceiling" or identity.endswith("/light")
                                                   or identity.startswith("lecture.305.soffit"))
        else:
            visible=True
        ob.hide_render=not visible
    if cut is not None:
        render.cut_preview(objects,cut)


render.HERE=HERE
render.PALETTE.update({"masonry":(.724,.711,.677),"masonry_edge":(.661,.642,.594),
                       "masonry_joint":(.773,.759,.725),"fabric":(.732,.736,.709),
                       "roof_joint":(.533,.565,.538)})
render.INTERIORS.update({"room_305_screen","room_302","room_101","low_level","stair_core","arch_opening"})
render.select=visibility


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("build","render"))
    parser.add_argument("--views",nargs="*")
    parser.add_argument("--quick",action="store_true")
    parser.add_argument("--cycles",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.action=="build":render.build()
    else:render.render(args.views,args.quick,args.cycles)
