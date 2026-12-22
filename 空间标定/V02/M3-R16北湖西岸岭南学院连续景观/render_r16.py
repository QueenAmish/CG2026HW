"""Produce matched clay/finished renders from the saved Blender stages."""

import argparse
import sys
import time
from pathlib import Path

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r16 import FINAL,PREVIEW,WHITE,WORK,digest,write


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--stage",choices=("before","white","sealed","final","checkpoint","white161","scene161"),required=True)
    p.add_argument("--phase",type=int,choices=(0,1,2),default=0)
    p.add_argument("--jets",action="store_true")
    p.add_argument("--resident",action="store_true")
    p.add_argument("--persistent",action="store_true")
    p.add_argument("--views",nargs="+",required=True)
    p.add_argument("--width",type=int,default=1328)
    p.add_argument("--samples",type=int,default=19)
    p.add_argument("--out",required=True)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    TARGET=WHITE.with_name("北湖西侧岭南学院_接缝复查白模R16.blend")
    model={"white":WHITE,"sealed":TARGET,"before":WORK/"白模修前.blend","final":FINAL,"checkpoint":WORK/"建筑与冠层检查点.blend",
           "white161":WHITE.with_name("北湖西侧岭南学院_西廊白模R16.1.blend"),"scene161":FINAL.with_name("北湖西侧岭南学院_西廊近景R16.1.blend")}[a.stage]
    stamp=digest(model)
    bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    if a.stage=="before" and any(k.startswith("B") for k in a.views):
        from join_r16 import cameras
        cameras(scene)
    if a.stage in ("sealed","white","checkpoint") and any(v.startswith("K") for v in a.views):
        from finish_r16 import add_lenses
        add_lenses(scene)
    if a.stage in ("before","white","sealed","white161"):
        for obj in scene.objects:
            if obj.type!="MESH":continue
            cid=obj.get("component_id","")
            if cid.startswith(("R15/GREEN/","R151/LANDSCAPE/","R152/TURF/","R152/NORTH/ROUNDED-TREE/","R152/SHORE/LOW-PALM/","R152/SHORE/UNDERSTORY/")) or any(m.type=="NODES" for m in obj.modifiers):
                obj.hide_render=True
                obj.hide_viewport=True
            tone=.76 if cid.startswith(("R16/ROAD/PAVING/","R16/WALK/")) else .56 if cid in ("R16/SITE/NATIVE","R15/CONTEXT/GROUND") else .715
            obj.color=(tone,tone,tone*.975,1.)
        scene.render.engine="BLENDER_WORKBENCH"
        shade=scene.display.shading
        shade.type="SOLID"
        shade.light="STUDIO"
        shade.color_type="OBJECT"
        shade.single_color=(.73,.733,.704)
        shade.show_shadows=False
        shade.show_cavity=True
        shade.cavity_type="BOTH"
        shade.background_type="VIEWPORT"
        shade.background_color=(.57,.59,.58)
        scene.display.render_aa="8"
        scene.view_settings.view_transform="Standard"
        scene.view_settings.look="None"
        scene.view_settings.exposure=0.
        scene.world.color=(.72,.75,.75)
    else:
        scene.render.engine="CYCLES"
        scene.cycles.samples=a.samples
        scene.cycles.use_denoising=True
        scene.cycles.adaptive_threshold=.026
        scene.cycles.adaptive_min_samples=min(6,a.samples)
        scene.cycles.device="CPU"
        scene.cycles.denoiser="OPENIMAGEDENOISE"
        scene.cycles.denoising_use_gpu=False
        scene.cycles.debug_use_compact_bvh=True
        if hasattr(scene.cycles,"use_auto_tile"):scene.cycles.use_auto_tile=True
        if hasattr(scene.cycles,"tile_size"):scene.cycles.tile_size=448
        scene.render.use_persistent_data=a.persistent
        scene.view_settings.exposure=.12
    scene.render.resolution_x=a.width
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_depth="8"
    scene["照明 · 00 时段"]=a.phase
    if a.jets:
        from fountain_16 import display
        display(scene,water=True,jets=True)
    scene.update_tag()
    scene.frame_set(1)
    budget={}
    if a.resident:
        from stream16 import prepare
        budget=prepare(scene,a.views)
    out=(PREVIEW.parent/"西廊近景R16.1/预览" if a.stage in ("white161","scene161") else PREVIEW)/a.out
    out.mkdir(exist_ok=True,parents=True)
    from project_r16 import read
    info=out/"保存件出图记录.json"
    log=read(info) if info.exists() else {}
    if log.get("source_sha256")!=stamp:
        log={"source_sha256":stamp,"engine":scene.render.engine,"views":{}}
    for cam in a.views:
        scene.camera=next(o for o in scene.objects if o.type=="CAMERA" and o.name.startswith(cam+"_"))
        if cam[0] not in "HI":
            scene.camera.data.clip_start=2. if scene.camera.data.type=="ORTHO" else .065
            scene.camera.data.clip_end=1800.
        scene.render.resolution_y=round(a.width*(.81 if cam in ("A01","A07","B15","B14","B09","B18") else .625))
        scene.frame_set(1)
        bpy.context.view_layer.update()
        file=out/(scene.camera.name+".png")
        scene.render.filepath=str(file)
        print("R16 RENDER",cam,scene.cycles.device,flush=True)
        started=time.perf_counter()
        bpy.ops.render.render(write_still=True)
        log["views"][file.name]={"sha256":digest(file),"time_s":round(time.perf_counter()-started,2),
                                 "phase":a.phase,"jets":a.jets,"samples":a.samples,"residency":budget,
                                 "matrix":[v for row in scene.camera.matrix_world for v in row],
                                 "lens_mm":scene.camera.data.lens,"ortho_scale":scene.camera.data.ortho_scale}
        write(out/"保存件出图记录.json",log)


if __name__=="__main__":
    main()
