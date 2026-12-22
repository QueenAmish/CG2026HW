"""Reopen the final 258 file in Blender for four orientations, room cuts and source close-ups."""
import argparse
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from data_258 import HEIGHTS, MAIN_Y, PLAN, U, V, world
from mesh_258 import Face


def section(obj,origin,normal,cap):
    old=obj.data
    mesh=old.copy()
    inverse=obj.matrix_world.inverted()
    p=inverse@Vector(origin)
    n=(inverse.to_3x3()@Vector(normal)).normalized()
    edit=bmesh.new()
    edit.from_mesh(mesh)
    report=bmesh.ops.bisect_plane(edit,geom=[*edit.verts,*edit.edges,*edit.faces],
                                 dist=.00003,plane_co=p,plane_no=n,
                                 clear_outer=True,clear_inner=False)
    edges=[e for e in report["geom_cut"] if isinstance(e,bmesh.types.BMEdge)
           and e.is_valid and e.is_boundary]
    if edges:
        mesh.materials.append(cap)
        formed=bmesh.ops.holes_fill(edit,edges=edges,sides=0)
        for face in formed["faces"]:
            face.material_index=len(mesh.materials)-1
    edit.to_mesh(mesh)
    edit.free()
    obj.data=mesh
    return old


def render(source,filter_names,baseline=False):
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    out=ROOT/("visual_comparison" if baseline else "visual")
    out.mkdir(exist_ok=True)
    cam=sc.camera
    cam.data.clip_end=350.
    sc.render.engine="BLENDER_WORKBENCH"
    sh=sc.display.shading
    sh.light="STUDIO"
    sh.color_type="MATERIAL"
    sh.show_cavity=True
    sh.cavity_type="BOTH"
    sh.curvature_ridge_factor=1.07
    sh.curvature_valley_factor=.94
    sh.cavity_ridge_factor=1.10
    sh.cavity_valley_factor=1.16
    sh.show_shadows=False
    sh.show_specular_highlight=False
    sc.world.color=(.837,.841,.834)
    studio=ROOT/"neutral_white_model.sl"
    if studio.is_file():
        prefs=bpy.context.preferences.studio_lights
        if prefs.get(studio.name) is None:
            prefs.load(str(studio),"STUDIO")
        sh.studio_light=studio.name
    sc.view_settings.view_transform="Standard"
    sc.view_settings.look="None"
    sc.display.render_aa="11"
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG"
    sc.render.image_settings.color_mode="RGB"
    sc.render.image_settings.compression=32
    sc.render.film_transparent=False
    objects=list(bpy.data.collections["Campus_Model"].all_objects)
    cap=bpy.data.materials.new("Cut plane colour")
    cap.diffuse_color=(.344,.37,.368,1.)
    z=HEIGHTS
    west=Face(PLAN[-1],PLAN[0])
    center=west.length*.5
    views={
        "attic_front": (west.p(center,34.33,-99),west.p(center,34.33,0),56.8,35,None,"axis",(1920,600)),
        "attic_center": (west.p(center,35.05,-65),west.p(center,35.05,0),18.6,35,None,"axis",(1510,920)),
        "attic_north_node": ((-7.42,35.78,35.75),(-.21,30.24,35.17),None,56,None,"axis",(1450,1000)),
        "attic_south_node": ((-7.48,15.90,35.76),(-.26,21.88,35.11),None,56,None,"axis",(1450,1000)),
        "attic_outer_node": ((-6.35,43.61,35.46),(-.18,38.21,35.15),None,58,None,"axis",(1300,980)),
        "south": ((16.,-90.,25.9),(16.,19.,25.9),49.,35,None,"axis",(1310,900)),
        "east": ((126.,25.96,25.95),(16.7,25.96,25.95),60.,35,None,"axis",(1500,850)),
        "north": ((15.9,154.,25.98),(15.9,30.,25.98),49.,35,None,"axis",(1310,900)),
        "west": ((-103,25.96,25.92),(12.,25.96,25.92),60.,35,None,"axis",(1540,910)),
        "exterior": ((-58,-31,47.3),(13.8,25.4,24.2),77.,35,None,"axis",(1570,1050)),
        "corner_sw": ((-35,-22,33.7),(7.10,13.25,25.2),55,35,None,"axis",(1380,1010)),
        "corner_ne": ((55,78,40.3),(22.4,39.6,25.0),53,35,None,"axis",(1380,985)),
        "roof": ((15.65,26.32,107.),(15.65,26.32,25.),81.,35,None,"top",(1510,1130)),
        "wall_site": ((-17.2,9.16,19.64),(-.12,19.78,17.43),30.,35,None,"axis",(1300,850)),
        "entry": ((-16.29,26.24,19.08),(-.10,25.96,20.09),None,28.6,None,"axis",(1420,1010)),
        "photo_west_axis": ((-37.09,25.08,17.14),(1.34,25.97,25.37),None,31.,None,"axis",(1540,980)),
        "photo_west_oblique": ((-26.15,37.74,17.26),(-.96,25.94,24.44),None,29.5,None,"axis",(1480,1010)),
        "portico_columns": ((-6.63,19.52,21.16),(-2.42,22.39,20.74),None,32,None,"axis",(1310,940)),
        "capital_north": ((-5.13,30.68,21.45),(-2.57,29.80,21.61),None,56,None,"axis",(1300,940)),
        "capital_south": ((-5.27,20.24,21.41),(-2.57,22.14,21.57),None,54,None,"axis",(1300,940)),
        "curtain_wall": ((-20.09,31.48,26.47),(.4,25.90,29.05),None,43,None,"axis",(1290,1040)),
        "east_entry": ((43.72,28.18,21.07),(32.30,30.97,18.2),23.5,35,None,"axis",(1300,930)),
        "section": ((16.04,-56.51,33.2),(16.04,26.43,26.18),46.,35,"south-cut","axis",(1360,1050)),
        "section_hall": ((-48.45,43.7,27.7),(12.0,44.08,26.10),35,36,"transverse-cut","axis",(1270,1015)),
        "interior": ((2.40,26.11,z[0]+1.63),(20.9,26.0,z[0]+4.11),None,23.0,None,"axis",(1490,1020)),
        "atrium_gallery": ((8.22,26.91,z[1]+1.54),(18.89,25.08,z[1]+4.99),None,22,None,"axis",(1520,1010)),
        "bust_front": ((18.0,26.17,z[0]+1.56),(23.14,25.98,z[0]+1.91),None,49,None,"axis",(1360,1000)),
        "bust_turn": ((19.4,29.04,z[0]+1.72),(23.22,25.96,z[0]+1.87),None,42,None,"axis",(1360,1000)),
        "bust_portrait": ((18.78,25.96,z[0]+2.115),(23.05,25.96,z[0]+1.715),None,79,None,"axis",(1340,1060)),
        "bust_left": ((22.58,29.15,z[0]+2.114),(23.12,25.96,z[0]+1.72),None,58,None,"axis",(1280,1010)),
        "bust_right": ((22.48,22.52,z[0]+2.137),(23.12,25.96,z[0]+1.72),None,61,None,"axis",(1280,1010)),
        "bust_seat": ((20.40,28.46,z[0]+1.44),(23.12,25.96,z[0]+1.145),None,68,None,"axis",(1280,930)),
        "hall_101": ((10.68,40.24,z[0]+2.79),(27.19,44.73,z[0]+1.38),None,24,None,"axis",(1450,985)),
        "photo_101_from_stage": ((28.41,41.91,z[0]+2.17),(13.84,46.15,z[0]+1.80),None,25,None,"axis",(1510,1000)),
        "stage_101": ((20.89,41.38,z[0]+1.75),(29.31,44.26,z[0]+1.22),None,25,None,"axis",(1400,915)),
        "hall_315": ((9.51,46.15,z[2]+2.03),(26.71,44.88,z[2]+1.15),None,25,None,"axis",(1450,970)),
        "hall_210": ((9.02,39.23,z[1]+1.59),(12.04,46.78,z[1]+.92),None,25,None,"axis",(1370,946)),
        "alumni_entry": ((6.71,21.57,z[0]+1.65),(4.85,14.42,z[0]+1.92),None,28,None,"axis",(1320,955)),
        "alumni_room": ((8.28,13.1,z[0]+1.69),(3.98,5.92,z[0]+1.18),None,26,None,"axis",(1380,928)),
        "interpreting": ((16.51,12.59,z[1]+1.58),(12.84,5.81,z[1]+1.10),None,26,None,"axis",(1380,945)),
        "history_gallery": ((8.33,42.15,z[4]+1.62),(23.57,47.07,z[4]+1.46),None,26.8,None,"axis",(1470,935)),
        "room_606": ((28.76,39.75,z[5]+1.65),(27.37,47.16,z[5]+1.10),None,24,None,"axis",(1370,972)),
        "stair": ((3.45,36.22,z[0]+1.62),(3.44,42.43,z[0]+1.83),None,25,None,"axis",(1340,965)),
        "upper_crest": ((-12.51,26.23,36.13),(-.117,25.97,36.09),None,38,None,"axis",(1330,860)),
        "skylight_detail": ((39.90,27.44,52.26),(17.47,26.11,37.17),31.,35,None,"axis",(1460,980)),
    }
    for i,level_z in enumerate(z):
        key=f"L{i+1}"
        views["floor_"+key]=((16.18,26.0,level_z+81),(16.18,26.00,level_z),
                             72.,35,key,"top",(1490,1250))
    clip_roles={"wall","window","window_frame","window_sill","facade_trim","door","door_frame"}
    for key,(eye,target,ortho,lens,cut,mode,res) in views.items():
        if filter_names and key not in filter_names:
            continue
        cam.location=world(*eye)
        aim=Vector(world(*target))
        if mode=="top":
            cam.rotation_euler=(0,0,math.atan2(U[1],U[0]))
        else:
            cam.rotation_euler=(aim-cam.location).to_track_quat("-Z","Y").to_euler()
        cam.data.type="ORTHO" if ortho else "PERSP"
        cam.data.ortho_scale=ortho or 55.
        cam.data.lens=lens
        cam.data.clip_start=.043
        sc.render.resolution_x,sc.render.resolution_y=res
        restores=[]
        for ob in objects:
            role=ob.get("role")
            floor=ob.get("model_level","")
            ob.hide_render=False
            if cut in {"south-cut","transverse-cut"}:
                if role in {"brickwork","light_fixture","roof_equipment","sign","capital","column"}:
                    ob.hide_render=True
                elif cut=="south-cut":
                    restores.append((ob,section(ob,world(0,MAIN_Y,0.),(-V[0],-V[1],0.),cap)))
                else:
                    restores.append((ob,section(ob,world(1.01,0,0),(-U[0],-U[1],0.),cap)))
            elif cut:
                prior=floor==f"L{int(cut[-1])-1}" and role in {"stair","railing"}
                ob.hide_render=(floor!=cut and not prior) or role in {
                    "roof","roof_eave","roof_truss","site","light_fixture","foundation",
                    "capital","column","canopy","sign","brickwork","site_detail"}
                if not ob.hide_render and role in clip_roles:
                    cut_z=z[int(cut[-1])-1]+1.224
                    restores.append((ob,section(ob,(0,0,cut_z),(0,0,1),cap)))
        print("258 RENDER",key,flush=True)
        sc.render.filepath=str(out/(key+".png"))
        bpy.ops.render.render(write_still=True)
        for ob,old in restores:
            sliced=ob.data
            ob.data=old
            bpy.data.meshes.remove(sliced)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline",type=Path)
    parser.add_argument("views",nargs="*")
    cli=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if cli.baseline and not cli.views:
        parser.error("Select views for baseline comparison")
    render(cli.baseline or ROOT/"model.blend",set(cli.views),bool(cli.baseline))
