"""Rebuild the R15.2 scene in an independent file from the pinned R15.1 source."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from site152 import BASE, BASE_SHA, CHECK, CTX, DATA, HALL, LAKE, OLD_GRASS, OUT, R15, ROAD, WORK, digest, put, read, write
put(R15)
from compose_finish_r15 import geometry
from materials152 import daylight, detail_stone, grass_materials, water_material, wet_stone
import north152
from planting152 import low_beds, reseat, revised_palms
from terrain152 import RIM_OLD, SiteSurface, replace_terrain, shoreline
import turf152

CAMERAS={"F01":"北湖校方实景方向","F02":"R15.1原长轴机位","F03":"北门步道路缘草叶","F04":"林下草坪与步道",
         "F05":"北湖护岸与地被"}


def photo_camera(scene,name,eye,target,lens):
    data=bpy.data.cameras.new(name)
    data.lens=lens;data.sensor_fit="HORIZONTAL";data.sensor_width=36.;data.clip_start=.055;data.clip_end=2000.
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.location=Vector(eye)
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
    return obj


def add_cameras(scene):
    fit=read(DATA/"校方北湖照片机位.json")
    items={"F01":(fit["eye_xyz"],fit["aim_xyz"],fit["lens_36mm_sensor_mm"]),
           "F02":((148.9,502.,4.36),(172.4,640.,5.96),28.5),
           "F03":((179.55,635.90,3.39),(178.15,639.45,2.60),44.),
           "F04":((181.2,550.7,5.05),(184.9,555.,4.36),39.),
           "F05":((181.20,631.80,4.24),(158.50,605.4,3.35),33.)}
    return {i:photo_camera(scene,i+"_"+CAMERAS[i],*q) for i,q in items.items()}


def protected(scene):
    index=geometry(scene)
    marks={CTX,ROAD,HALL,LAKE,RIM_OLD,*OLD_GRASS}
    prefixes=("R151/LANDSCAPE/TREE/","R151/LANDSCAPE/UNDERSTORY/","R151/LANDSCAPE/SHORE-PALM/","R15/GREEN/CAMPUS/T","R152/")
    return {k:v for k,v in index.items() if (cid:=str(scene.objects[k].get("component_id",""))) not in marks
            and not cid.startswith(prefixes)}


def signature(rows):
    return sha256(json.dumps(rows,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()


def white_signature(scene):
    physical=geometry(scene)
    keys={CTX,ROAD,HALL,LAKE,"R152/SHORE/CAP","R152/SHORE/MORTAR"}
    return signature({o.get("component_id"):physical[o.name] for o in scene.objects if o.type=="MESH" and
                      (o.get("component_id") in keys or str(o.get("component_id","")).startswith("R152/NORTH/FOREGROUND-PIER/"))})


def main():
    white="--white-stage" in sys.argv
    assert digest(BASE)==BASE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(1)
    before=protected(scene)
    by={o.get("component_id",o.name):o for o in scene.objects if not o.hide_render}
    plan=np.load(DATA/"湖岸显示装配.npz")
    source=np.load(WORK/"基线湖区三角及源属性.npz")
    surfaces={k:replace_terrain(by[cid],k,source,plan) for k,cid in (("context",CTX),("road",ROAD),("hall",HALL))}
    if white:
        neutral=bpy.data.materials.new("R15.2 · 几何预审中性表面")
        neutral.diffuse_color=(.64,.64,.62,1.)
        shoreline(scene,by,plan,neutral,neutral,[neutral]*4)
        bpy.context.view_layer.update()
        floor=SiteSurface(scene)
        from terrain152 import collection
        north152.piers(collection(scene,"R15.2 · 园墙构造预审"),floor,[neutral]*4)
        cam=add_cameras(scene);scene.camera=cam["F01"]
        scene["edition"]="R15.2-geometry"
        scene["r152_pending_source"]=BASE_SHA
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(WORK/"北湖岸线白模预审候选.blend"),compress=True,relative_remap=False)
        return
    accepted=read(CHECK/"片区白模预审候选验收.json")
    assert accepted["passed"] and accepted["plan_sha256"]==digest(DATA/"湖岸显示装配.npz")
    stones=[detail_stone("水线湿石",(.105,.104,.084),(.185,.178,.139),False),
            detail_stone("浅灰石压顶",(.221,.215,.172),(.363,.352,.284),False),
            detail_stone("自然暖灰压顶",(.194,.184,.145),(.318,.304,.242),False),
            detail_stone("斑驳花岗石",(.204,.208,.179),(.322,.324,.268),False)]
    mud=detail_stone("光学底泥",(.040,.058,.031),(.105,.123,.066),True)
    wet_stone(stones[0])
    shore=shoreline(scene,by,plan,water_material(),mud,stones)
    bpy.context.view_layer.update()
    floor=SiteSurface(scene)
    locations=reseat(scene,floor,by)
    print("R152 shore, grading and grounding ready",surfaces,flush=True)
    palms=revised_palms(scene,floor,by)
    beds=low_beds(scene,floor)
    pier_mats=[detail_stone("园墙灰石柱身",(.20,.21,.203),(.44,.45,.44),False),
               stones[1],detail_stone("园墙浅色檐石",(.45,.46,.433),(.65,.66,.62),False),
               detail_stone("园墙暗色栅面",(.028,.037,.033),(.069,.076,.066),False)]
    north=north152.apply(scene,floor,by,pier_mats)
    bpy.context.view_layer.update()
    assert white_signature(scene)==accepted["white_geometry_signature"]
    print("R152 palms and low beds",len(palms),beds,flush=True)
    pbr=grass_materials(scene)
    turf=turf152.build(scene,floor)
    print("R152 turf roots",[(q["component"],q["placed"]) for q in turf],flush=True)
    daylight(scene)
    cam=add_cameras(scene)
    scene.camera=cam["F01"]
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                space=area.spaces.active
                space.camera=cam["F01"]
                if space.region_3d: space.region_3d.view_perspective="CAMERA"
    scene["edition"]="R15.2"
    scene["r152_parent_sha256"]=BASE_SHA
    scene["r152_water_status"]="display water level and graded bank, image-supported horizontal outline"
    scene["照明 · 00 时段"]=0
    scene.frame_set(1)
    scene.render.resolution_x=1440;scene.render.resolution_y=960;scene.render.resolution_percentage=100
    scene.view_settings.exposure=.05
    scene.cycles.samples=32
    scene.cycles.use_denoising=True
    bpy.context.view_layer.update()
    frozen=protected(scene)
    assert frozen==before, [k for k in before.keys()|frozen.keys() if before.get(k)!=frozen.get(k)][:12]
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT),compress=True,relative_remap=False)
    # A readback signature also covers transforms on distant assets and indoor furnishing.
    write(CHECK/"最终装配记录.json",{"scene_sha256":digest(OUT),"source_sha256":BASE_SHA,
           "protected_mesh_count":len(before),"protected_geometry_sha256":signature(before),
           "terrain_counts":surfaces,"shore":shore,"reseated":locations,"palms":palms,"bank_plant_count":beds,"north":north,
           "pbr_slots":pbr,"turf":turf,"packed_images":sum(bool(i.packed_file) for i in bpy.data.images)})
    print("R152 saved",str(OUT),flush=True)


if __name__=="__main__":
    main()
