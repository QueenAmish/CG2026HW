from pathlib import Path
from dataclasses import dataclass
import hashlib
import json
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
plan=json.loads((ROOT/"开工图坐标.json").read_text(encoding="utf-8"))
axes=plan["frame_world"]
origin=axes["xy0_m"]
U=axes["positive_u"]
V=axes["positive_v"]

def world(q):
    u,v,z=q
    return Vector((origin[0]+u*U[0]+v*V[0],origin[1]+u*U[1]+v*V[1],z))

def view_uv(obj):
    location=obj.matrix_world.translation
    px=location[0]-origin[0]
    py=location[1]-origin[1]
    return px*U[0]+py*U[1],px*V[0]+py*V[1]

@dataclass(frozen=True)
class View:
    cam: tuple
    target: tuple
    size: float
    canvas: tuple=(1440,850)
    focal: float=0
    cut: str="open"

def define_views():
    z=[row["floor_z_m"] for row in plan["levels"]]
    return {
       "north": View((47.3,68,33.5),(47.3,0,23.4),107,(1640,790)),
       "south": View((47.3,-67,32.5),(47.3,0,23.4),107,(1640,790)),
       "east": View((130,-.1,24.4),(68,-.1,24.4),36,(1130,900)),
       "west": View((-35,-.1,24.4),(21,-.1,24.4),36,(1130,900)),
       "exterior": View((106,83,64),(46.9,-.1,21.1),108,(1600,970)),
       "roof": View((47.3,0,105),(47.3,0,25.1),109,(1450,780),cut="plan_roof"),
       "wall_site": View((54.8,34.7,22.0),(47.3,9.7,20.6),27,(1300,850),focal=34),
       "north_reference": View((47.35,39.5,17.12),(47.35,8.36,24.03),24,(900,1200),focal=30),
       "west_stair": View((6.19,.84,z[0]+1.79),(1.65,.48,z[0]+2.78),15,(1270,850),focal=21),
       "north_entry": View((47.1,25.8,18.3),(47.4,8.1,19.03),19,(1300,900),focal=42),
       "north_brackets": View((58.3,15.6,29.6),(52.0,8.32,30.9),15,(1150,880),focal=42),
       "south_entry": View((57.8,-27.8,20.0),(47.3,-8.7,20.3),27,(1320,840),focal=41),
       "east_corner": View((111,18,25.5),(86.9,2,23.75),34,(1320,840),focal=36),
       "west_corner": View((-15,-22,26.5),(7.8,-.4,22.7),42,(1320,840),focal=36),
       "section": View((47.8,-48,44),(47.2,0,22.3),107,(1640,870),cut="section"),
       "interior": View((8.45,-2.53,z[0]+1.72),(21.1,-2.22,z[0]+1.80),17,(1380,835),focal=23,cut="hall"),
       "hall_stage": View((24.88,-2.64,z[0]+2.40),(8.05,-2.22,z[0]+1.60),17,(1380,835),focal=24,cut="hall"),
       "room_417": View((40.85,3.12,z[3]+1.59),(30.13,5.04,z[3]+1.50),11,(1270,840),focal=22,cut="417"),
       "darwin_signature": View((47.29,26.08,16.45),(47.31,24.43,16.32),1.08,(1280,900),focal=54),
       "darwin_front": View((47.06,28.98,17.51),(47.35,24.10,16.60),3.25,(1050,1050),focal=62),
       "darwin_three_quarter": View((50.27,28.68,17.35),(47.35,24.10,16.60),3.15,(1050,1050),focal=63),
       "darwin_east": View((52.24,24.33,17.27),(47.35,24.10,16.62),3.22,(1050,1050),focal=59),
       "darwin_west": View((42.54,24.02,17.30),(47.35,24.10,16.62),3.22,(1050,1050),focal=59),
       "darwin_back": View((46.54,19.25,17.92),(47.35,24.10,16.67),3.22,(1050,1050),focal=61),
       **{
           f"floor_L{i+1}": View((47.3,0,83),(47.3,0,z[i]),102.6,(1600,735),cut=f"L{i+1}")
           for i in range(4)
       },
    }

def render(selected):
    path=ROOT/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    scene=bpy.context.scene
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.film_transparent=False
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    scene.view_settings.exposure=.22
    shading=scene.display.shading
    shading.light="STUDIO"
    lights={v.name for v in bpy.context.preferences.studio_lights if v.type=="STUDIO"}
    if "paint.sl" in lights:
        shading.studio_light="paint.sl"
    shading.color_type="MATERIAL"
    shading.background_type="WORLD"
    shading.show_specular_highlight=True
    shading.show_shadows=False
    shading.show_cavity=True
    shading.cavity_type="BOTH"
    shading.cavity_ridge_factor=1.08
    shading.cavity_valley_factor=1.02
    shading.curvature_ridge_factor=.72
    shading.curvature_valley_factor=.92
    scene.display.render_aa="16"
    scene.display.light_direction=(.512,.53,.675)
    scene.display.shadow_shift=.16
    if scene.world is None:
        scene.world=bpy.data.worlds.new("Neutral display")
    scene.world.color=(.189,.210,.222)
    opts=define_views()
    visual=ROOT/"visual"
    visual.mkdir(exist_ok=True)
    history=ROOT/"渲染来源.json"
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    log={"blend_sha256":digest,"blender":bpy.app.version_string,"renders":{}}
    if history.exists():
        old=json.loads(history.read_text(encoding="utf-8"))
        if old["blend_sha256"]==digest:
            log=old
    camera_data=bpy.data.cameras.new("Review from saved model")
    camera=bpy.data.objects.new("Review camera",camera_data)
    scene.collection.objects.link(camera)
    scene.camera=camera
    objects=list(bpy.data.collections["Campus_Model"].all_objects)
    for name,v in opts.items():
        if selected and name not in selected:
            continue
        camera.location=world(v.cam)
        target=world(v.target)
        lens=camera_data
        if v.cut=="plan_roof" or v.cut in ("L1","L2","L3","L4"):
            # Screen right follows the building's east axis and the top of the image follows north.
            from mathutils import Matrix
            camera.rotation_euler=Matrix(((U[0],V[0],0),(U[1],V[1],0),(0,0,1))).to_euler()
        else:
            camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
        lens.type="PERSP" if v.focal else "ORTHO"
        lens.lens=max(17,v.focal)
        lens.ortho_scale=v.size
        lens.clip_start=.06
        lens.clip_end=500
        for o in objects:
            group=o.get("display_group")
            tag=o.get("display_tag")
            role=o.get("role")
            hide=False
            if v.cut in ("L1","L2","L3","L4"):
                hide=(group!=v.cut and (group!="Envelope" or tag!=v.cut)) or tag in (
                    "room_ceiling","hall_ceiling")
            elif v.cut=="section":
                hide=group in ("Roof","Statuary") or o.name.startswith(("A.S.","S.ENTRANCE"))
                hide |= tag in ("room_ceiling","hall_ceiling")
            elif v.cut=="hall":
                hide=(group in ("L2","L3","L4","Statuary","Roof","Site") or
                      (group=="L1" and o.get("room_id") not in ("L1-124",None)))
            elif v.cut=="417":
                hide=group in ("Roof","Statuary","Site","L1","L2","L3") or                      (group=="L4" and o.get("room_id") not in ("L4-417",None))
            o.hide_render=hide
        scene.render.resolution_x,scene.render.resolution_y=v.canvas
        scene.render.resolution_percentage=100
        dst=visual/(name+".png")
        scene.render.filepath=str(dst)
        bpy.ops.render.render(write_still=True)
        log["renders"][name]={"camera_uvz_m":v.cam,"target_uvz_m":v.target,"canvas":v.canvas,
                               "projection":lens.type,"cut":v.cut,"sha256":hashlib.sha256(dst.read_bytes()).hexdigest()}
        history.write_text(json.dumps(log,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print("Saved",name,flush=True)

if __name__=="__main__":
    selected=set(sys.argv[sys.argv.index("--")+1:]) if "--" in sys.argv else set()
    render(selected)
