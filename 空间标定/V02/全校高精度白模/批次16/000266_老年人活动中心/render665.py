"""Build review images by reopening only the saved 665 mesh."""
from pathlib import Path
import argparse
import json
import math
import sys

import bmesh
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent


def clip(obj,co,direction,material):
    old=obj.data
    result=old.copy()
    bm=bmesh.new()
    bm.from_mesh(result)
    seam=bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.000016,
                               plane_co=co,plane_no=direction,clear_outer=True)
    boundaries=[i for i in seam["geom_cut"] if isinstance(i,bmesh.types.BMEdge) and i.is_valid and i.is_boundary]
    if boundaries and obj.get("role")!="site":
        cuts=bmesh.ops.holes_fill(bm,edges=boundaries,sides=0)["faces"]
        result.materials.append(material)
        for face in cuts:
            face.material_index=len(result.materials)-1
    bm.to_mesh(result)
    bm.free()
    obj.data=result
    return old,result


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--folder",type=Path,default=ROOT)
    ap.add_argument("--rooms",action="store_true")
    ap.add_argument("views",nargs="*")
    args=ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    d=args.folder.resolve()
    scene_data=json.loads((d/"model.json").read_text(encoding="utf8"))
    frame=scene_data["transform"]
    x=Vector((*frame["u"],0))
    y=Vector((*frame["v"],0))
    def world(p):
        return Vector((*frame["translation"],p[2]))+p[0]*x+p[1]*y
    levels={r["id"]:r["floor_z_m"] for r in scene_data["levels"]}
    one,two,three,four=(levels[k] for k in ("L1","L2","L3","L4"))
    bpy.ops.wm.open_mainfile(filepath=str(d/"model.blend"),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    collection=bpy.data.collections.new("665 final review (temporary)")
    scene.collection.children.link(collection)
    camera=bpy.data.objects.new("665 camera",bpy.data.cameras.new("665 lens"))
    collection.objects.link(camera)
    scene.camera=camera
    lens=camera.data
    scene.render.engine="BLENDER_WORKBENCH"
    shade=scene.display.shading
    shade.light="STUDIO"
    studio=ROOT/"neutral_white_model.sl"
    if bpy.context.preferences.studio_lights.get(studio.name) is None:
        bpy.context.preferences.studio_lights.load(str(studio),"STUDIO")
    shade.studio_light=studio.name
    shade.color_type="MATERIAL"
    shade.show_cavity=True
    shade.cavity_type="BOTH"
    shade.cavity_ridge_factor=1.06
    shade.cavity_valley_factor=1.21
    shade.curvature_ridge_factor=1.02
    shade.curvature_valley_factor=1.06
    shade.background_type="WORLD"
    scene.display.shadow_focus=.78
    scene.display.shadow_shift=.064
    scene.display.render_aa="16"
    scene.world=bpy.data.worlds.new("665 neutral review environment")
    scene.world.color=(.864,.88,.881)
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.resolution_percentage=100
    cap=bpy.data.materials.new("665 section cut")
    cap.diffuse_color=(.375,.418,.393,1)
    all_meshes=list(bpy.data.collections["Campus_Model"].all_objects)
    visual=d/"visual"
    visual.mkdir(exist_ok=True)
    views={
        "south":((6.7,-78,20.72),(6.7,-12,20.72),45.2,38,None),
        "east":((66,-12.09,20.67),(10,-12.09,20.67),46.0,38,None),
        "north":((6.20,58,20.87),(6.20,-3.6,20.87),42.8,38,None),
        "west":((-56,-12.46,20.89),(0,-12.46,20.89),44.5,38,None),
        "exterior":((54,-55,47.1),(8.65,-12.15,20.41),51.5,40,None),
        "roof":((7.42,-13.0,91),(7.42,-13.0,24),51.4,35,"top"),
        "entry":((33.86,-14.19,16.61),(19.95,-14.55,16.21),None,29,None),
        "entry_detail":((25.10,-10.30,16.80),(20.00,-11.64,16.77),None,32,None),
        "wall_site":((28.21,-21.01,18.36),(19.31,-14.79,15.70),None,27,None),
        "corner_ne":((41.75,24.0,32.90),(11,-3.39,20.52),35.0,35,None),
        "corner_sw":((-30.82,-43.6,34.90),(1.72,-15.93,20.30),35.5,35,None),
        "court":((6.23,-10.49,one+1.57),(11.12,-7.05,one+2.78),None,19,None),
        "court_upper":((5.16,-11.75,three+1.58),(9.76,-8.26,one+2.28),None,23,None),
        "court_high":((6.75,-11.88,33.38),(10.39,-7.06,22.10),None,23,None),
        "court_cutaway":((-15.65,-34.09,39.48),(8.5,-8.24,21.35),37.0,40,"court-opening"),
        "court_balconies":((6.16,-27.84,23.49),(12.1,-14.33,22.94),None,28,None),
        "section":((6.9,-60,20.91),(6.9,-8.4,20.91),43.5,38,"court-section"),
        "section_stair":((55,-13.3,20.52),(-2.6,-13.3,20.52),35.8,38,"stair-section"),
        "interior":((-3.71,-13.62,one+1.61),(-3.71,-20.15,one+1.57),None,21,None),
        "pingpong_108":((17.98,-3.88,one+1.52),(10.21,-2.35,one+1.39),None,24,None),
        "billiards_107":((-.94,-21.38,one+1.64),(-4.02,-24.69,one+1.13),None,23,None),
        "reading_208":((10.08,-4.27,two+1.63),(6.46,-1.61,two+1.24),None,23,None),
        "meeting_210":((-3.55,-20.21,two+1.64),(-4.01,-13.70,two+1.54),None,20,None),
        "meeting_210_window":((-1.57,-19.86,two+1.69),(-5.37,-14.54,two+1.66),None,22,None),
        "fitness_304":((10.48,-4.21,three+1.63),(6.77,-1.59,three+1.33),None,23,None),
        "billiards_312":((-.89,-14.25,three+1.66),(-4.25,-18.32,three+1.27),None,23,None),
        "rest_L4":((16.03,-7.37,four+1.58),(18.62,-5.97,four+.99),None,25,None),
        "study_L4":((17.99,-4.24,four+1.58),(13.64,-1.73,four+1.30),None,22,None),
        "stairs":((-2.25,-4.78,one+1.52),(-3.20,-8.34,one+2.13),None,19,None),
    }
    for level,height in levels.items():
        views["floor_"+level]=((6.77,-13.02,88),(6.77,-13.02,height+.9),50.4,36,level)
    if args.rooms:
        views={}
        for room in scene_data["rooms"]:
            if room["use"] in {"circulation","stairwell"}:
                continue
            xa,ya,xb,yb=room["bounds"]
            xspan,yspan=xb-xa,yb-ya
            z=levels[room["level"]]
            routes=[r for r in scene_data["paths"] if r["id"] in {room["id"]+"-entry",room["id"]+"-court-rest-access"}]
            if not routes and "court-rest" in room["id"]:
                routes=[r for r in scene_data["paths"] if r["id"]==room["level"]+"-court-rest-access"]
            if routes:
                station=Vector(routes[0]["points"][-1])-Vector((*frame["translation"],0))
                ex,ey=station.dot(x),station.dot(y)
                eye=(ex,ey,z+1.48)
            else:
                eye=(xa+xspan*.28,ya+yspan*.24,z+1.54)
            target=(xa+xspan*.54,ya+yspan*.52,z+1.12)
            views["room_"+room["id"]]=(eye,target,None,17 if min(xspan,yspan)<3.3 else 21,None)
    if unknown:=set(args.views).difference(views):
        raise ValueError("unknown review view "+str(unknown))
    for name,(eye,target,ortho,mm,cut) in views.items():
        if args.views and name not in args.views:
            continue
        camera.location=world(eye)
        camera.rotation_euler=(0,0,math.atan2(x.y,x.x)) if cut=="top" or cut in levels else (world(target)-camera.location).to_track_quat("-Z","Y").to_euler()
        lens.type="ORTHO" if ortho else "PERSP"
        lens.ortho_scale=ortho or 50
        lens.lens=mm
        lens.clip_start=.047
        lens.clip_end=350
        shade.show_shadows=cut is None and not args.rooms and not any(word in name for word in ("interior","reading","meeting","fitness","billiards","study","rest","stairs"))
        scene.render.resolution_x=1060 if args.rooms else 1460
        scene.render.resolution_y=770 if args.rooms else 1060
        for context in bpy.data.collections["Context_Reference"].all_objects:
            context.hide_render=cut in levels or cut in {"court-section","stair-section","court-opening"}
        swaps=[]
        for obj in all_meshes:
            obj.hide_render=False
            tier=obj.get("model_level","")
            role=obj.get("role","")
            key=obj.get("component_id","")
            if cut in levels:
                prior="L"+str(int(cut[1:])-1)
                before=tier==prior and "fold-stair" in key and role in {"stair","guard"}
                obj.hide_render=tier!=cut and not before
                if not obj.hide_render:
                    swaps.append((obj,*clip(obj,Vector((0,0,levels[cut]+1.36)),Vector((0,0,1)),cap)))
            elif cut=="court-section":
                swaps.append((obj,*clip(obj,world((0,-8.39,0)),-y,cap)))
            elif cut=="court-opening":
                swaps.append((obj,*clip(obj,world((0,-12.18,0)),-y,cap)))
            elif cut=="stair-section":
                swaps.append((obj,*clip(obj,world((-2.61,0,0)),x,cap)))
        scene.render.filepath=str(visual/(name+".png"))
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
        for obj,orig,copy in swaps:
            obj.data=orig
            bpy.data.meshes.remove(copy)


if __name__=="__main__":
    main()
