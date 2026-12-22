"""Render the saved editable 551 file in independent sections and the documented photo direction."""
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector


ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from data_551 import FLOORS, U, V, MAIN_ENTRY, NORTH_ENTRY, world


def section_mesh(obj,origin,normal,cap):
    original=obj.data
    replacement=original.copy()
    inverse=obj.matrix_world.inverted()
    point=inverse@Vector(origin)
    axis=(inverse.to_3x3()@Vector(normal)).normalized()
    mesh=bmesh.new()
    mesh.from_mesh(replacement)
    cut=bmesh.ops.bisect_plane(mesh,geom=[*mesh.verts,*mesh.edges,*mesh.faces],
                              dist=.00002,plane_co=point,plane_no=axis,
                              clear_outer=True,clear_inner=False)
    boundary=[old for old in cut["geom_cut"] if isinstance(old,bmesh.types.BMEdge)
              and old.is_valid and old.is_boundary]
    if boundary:
        replacement.materials.append(cap)
        filled=bmesh.ops.holes_fill(mesh,edges=boundary,sides=0)
        for face in filled["faces"]:
            face.material_index=len(replacement.materials)-1
    mesh.to_mesh(replacement)
    mesh.free()
    obj.data=replacement
    return original


def render():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    out=ROOT/"visual"
    out.mkdir(exist_ok=True)
    camera=scene.camera
    lens=camera.data
    z=FLOORS[0]
    l2=FLOORS[1]
    scene.render.engine="BLENDER_WORKBENCH"
    shade=scene.display.shading
    shade.light="STUDIO"
    shade.color_type="MATERIAL"
    shade.show_cavity=True
    shade.cavity_type="BOTH"
    shade.curvature_ridge_factor=.88
    shade.curvature_valley_factor=.96
    shade.cavity_ridge_factor=1.08
    shade.cavity_valley_factor=1.08
    shade.show_shadows=False
    shade.show_specular_highlight=True
    scene.world.color=(.838,.843,.84)
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    studio=ROOT/"neutral_white_model.sl"
    if bpy.context.preferences.studio_lights.get(studio.name) is None:
        bpy.context.preferences.studio_lights.load(str(studio),"STUDIO")
    shade.studio_light=studio.name
    scene.display.render_aa="11"
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.image_settings.compression=25
    scene.render.film_transparent=False
    cap=bpy.data.materials.new("Section cut material, neutral granite")
    cap.diffuse_color=(.345,.36,.36,1.)
    items=list(bpy.data.collections["Campus_Model"].all_objects)
    # eye, target, ortho width, focal length, cut, mode, output dimensions
    views={
        "south": ((32.87,-94,25.14),(32.87,10,25.14),73.3,35,None,"axis",(1540,780)),
        "east": ((130,16.13,25.3),(20,16.13,25.3),53,35,None,"axis",(1260,850)),
        "north": ((32.87,114,25.14),(32.87,5,25.14),73.3,35,None,"axis",(1540,780)),
        "west": ((-84,16.13,25.),(20,16.13,25.),53,35,None,"axis",(1260,850)),
        "exterior": ((76,-73,48),(32,13.,24.1),88,38,None,"perspective",(1540,980)),
        "roof": ((32.7,16.7,96),(32.7,16.7,26.3),76,35,None,"top",(1540,970)),
        "corner_ne": ((83,54,39),(49,21,25.),53,36,None,"axis",(1310,920)),
        "corner_sw": ((-20,-27,33),(17,9.,25.8),55,39,None,"axis",(1310,920)),
        "recess_sw": ((11.2,-10.55,27.33),(22.5,5.0,25.45),None,33,None,"perspective",(1400,1040)),
        "recess_se": ((56.2,-10.4,28.31),(40.22,5.14,25.63),None,34,None,"perspective",(1400,1040)),
        "porch_corbel": ((30.19,1.57,18.52),(32.75,4.57,18.93),None,31,None,"perspective",(1280,900)),
        "plinth_detail": ((55.48,-3.75,17.39),(50.62,5.07,16.68),None,29,None,"perspective",(1300,890)),
        "eaves": ((5,-5.3,32.2),(20,8.65,34.27),None,46,None,"perspective",(1250,850)),
        "entry_south": ((38.65,-3.65,20.04),(MAIN_ENTRY,5.1,18.08),None,28,None,"perspective",(1260,855)),
        "entry_north": ((29.3,34.7,19.18),(NORTH_ENTRY,26.15,18.15),None,33,None,"perspective",(1260,855)),
        "wall_site": ((-13.9,-8.1,19.21),(9.85,1.65,16.31),30,40,None,"axis",(1350,860)),
        "photo_south_2026": ((49.3658,-34.3133,17.54),(37.45,5.1,24.8),None,25.3,None,"perspective",(1450,1088)),
        "photo_south_2026_context": ((49.3658,-34.3133,17.54),(37.45,5.1,24.8),None,25.3,None,"perspective",(1450,1088)),
        "museum_foreground": ((45.80,-27.50,18.05),(43.22,-17.92,16.74),None,29,None,"perspective",(1300,850)),
        "section": ((37.1,-54,36.9),(32.,19.6,25.2),74,36,"long-cut","axis",(1540,870)),
        "section_stair": ((-28,26.0,25.7),(16.95,21.,25.7),28.2,35,"stair-cut","axis",(1060,1030)),
        "interior": ((31.35,8.46,18.13),(36.42,15.75,17.86),None,25,None,"perspective",(1390,920)),
        "equip_102": ((11.85,3.72,z+1.60),(9.97,7.03,z+1.25),None,31.0,None,"perspective",(1280,915)),
        "equip_102_side_lab": ((7.55,11.35,z+1.77),(10.63,7.69,z+1.18),None,25,None,"perspective",(1350,935)),
        "equip_104": ((14.90,6.28,z+1.60),(17.02,9.62,z+1.14),None,29,None,"perspective",(1280,915)),
        "equip_223": ((54.62,21.02,l2+1.60),(53.83,25.57,l2+.98),None,33,None,"perspective",(1280,921)),
        "equip_223_vme": ((54.62,23.67,l2+1.37),(54.37,25.58,l2+.86),None,40,None,"perspective",(1220,905)),
        "teaching": ((3.93,12.20,l2+1.60),(3.57,5.83,l2+.91),None,27,None,"perspective",(1370,935)),
        "stair": ((17.54,16.11,z+1.63),(16.5,22.19,z+1.66),None,24,None,"perspective",(1320,900)),
    }
    for index,z_level in enumerate(FLOORS):
        level=f"L{index+1}"
        is_top=index==4
        focus=15.72 if is_top else 16.08
        views["floor_"+level]=((32.79,focus,z_level+69),(32.79,focus,z_level),
                               45 if is_top else 71.5,35,level,"top",(1600,1050))
    want=set(sys.argv[sys.argv.index("--")+1:]) if "--" in sys.argv else set()
    reference=bpy.data.collections.get("551 | 南侧博物馆前景对照")
    floor_cut_roles={"wall","door","door_frame","window","window_frame","window_sill","facade_trim"}
    for name,(eye,target,ortho,focal,cut,mode,resolution) in views.items():
        if want and name not in want:
            continue
        if reference is not None:
            reference.hide_render=name not in {"museum_foreground","photo_south_2026_context"}
        camera.location=world(*eye)
        focus=Vector(world(*target))
        lens.type="ORTHO" if ortho else "PERSP"
        lens.ortho_scale=ortho or 40
        lens.lens=focal
        lens.clip_start=.048
        lens.clip_end=400
        if mode=="top":
            camera.rotation_euler=(0,0,math.atan2(U[1],U[0]))
        else:
            camera.rotation_euler=(focus-camera.location).to_track_quat("-Z","Y").to_euler()
        scene.render.resolution_x,scene.render.resolution_y=resolution
        modified=[]
        for ob in items:
            level=ob.get("model_level","")
            role=ob.get("role")
            ob.hide_render=False
            if cut and cut in {"long-cut","stair-cut"}:
                origin,normal=(world(0,17.05,0.),(-V[0],-V[1],0.)) if cut=="long-cut" else (
                    world(14.51,0.,0.),(-U[0],-U[1],0.))
                if role in {"brickwork","roof_tile","roof_bracket","light_fixture"}:
                    ob.hide_render=True
                else:
                    modified.append((ob,section_mesh(ob,origin,normal,cap)))
            elif cut:
                up_from_below=level==f"L{int(cut[-1])-1}" and role in {"stair","railing"}
                ob.hide_render=(level!=cut and not up_from_below) or role in {
                    "brickwork","ceiling","light_fixture","foundation","canopy","sign","site"}
                if not ob.hide_render and role in floor_cut_roles:
                    use_z=FLOORS[int(cut[-1])-1]+1.23
                    modified.append((ob,section_mesh(ob,(0,0,use_z),(0,0,1),cap)))
        print("551-RENDER",name,flush=True)
        scene.render.filepath=str(out/(name+".png"))
        bpy.ops.render.render(write_still=True)
        for obj,old in modified:
            cache=obj.data
            obj.data=old
            bpy.data.meshes.remove(cache)


if __name__=="__main__":
    render()
