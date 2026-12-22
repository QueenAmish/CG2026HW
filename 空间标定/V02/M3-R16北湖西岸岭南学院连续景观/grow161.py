"""Assembly starts from the independently verified R16.1 white file."""
from pathlib import Path
import sys,bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r16 import *
from base161 import D,OUT,S,VIS,W,F,save,B12,key
from finish_r16 import PARTS,add_lenses
import ground_finish16 as paving
import low_garden16 as low
from materials152 import detail_stone
TEMP=WORK/"西廊景观母版.blend"
def base():
    ok=read(OUT/"白模接地重开.json")
    assert ok["passed"] and ok["sha256"]==digest(W)
    assert digest(FINAL)==read(REVIEW/"成品综合验收.json")["scene_sha256"]
    bpy.ops.wm.open_mainfile(filepath=str(W),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    stamp={"white":ok["sha256"],"stage":"R16.1 display from sealed white"}
    for mod in PARTS:
        print("Apply",mod.__name__,flush=True)
        stamp[mod.__name__]=mod.apply(scene)
    footing=next(o for o in scene.objects if key(o)=="R161/RETURN/FS-C")
    paving.surface_single(footing,detail_stone("丰盛堂侧步下缘深灰石",(.112,.123,.12),(.236,.231,.20),True))
    stamp["low_garden16"]=low.apply(scene)
    add_lenses(scene)
    scene.camera=scene.objects[B12]
    scene["r16_white_sha256"]=ok["sha256"]
    scene["edition"]="R16.1-WEST-GARDEN"
    scene["照明 · 00 时段"]=0
    scene.frame_set(1);scene.update_tag()
    stamp["checkpoint"]=save(scene,TEMP)
    write(OUT/"西廊白模转材质.json",stamp)
    print("Ready",stamp["checkpoint"],flush=True)
def rebuild():
    import living161 as grove
    assert digest(TEMP)==read(OUT/"西廊白模转材质.json")["checkpoint"]
    bpy.ops.wm.open_mainfile(filepath=str(TEMP),load_ui=False,use_scripts=False)
    scene=bpy.context.scene;scene.frame_set(1);scene.view_layers[0].update()
    white=read(OUT/"白模接地重开.json")
    assert white["passed"] and white["sha256"]==digest(W)
    from base161 import stitch
    if not any(key(o)=="R161/RETURN/SIDE-FACING" for o in scene.objects):stitch(scene,True)
    else:
        target=next(o for o in scene.objects if key(o)=="R161/RETURN/SIDE-FACING")
        paving.surface_single(target,detail_stone("微接面腐土",(.038,.042,.014),(.092,.079,.036),True))
    scene["r16_white_sha256"]=white["sha256"]
    record=grove.apply(scene)
    scene.camera=scene.objects[B12]
    scene.render.resolution_x=1264;scene.render.resolution_y=790;scene.render.resolution_percentage=100
    scene.render.engine="CYCLES";scene.cycles.samples=32;scene.cycles.use_denoising=True
    scene.cycles.denoising_use_gpu=False;scene.cycles.debug_use_compact_bvh=True
    scene.cycles.use_auto_tile=True;scene.cycles.tile_size=512
    scene.view_settings.exposure=.12
    scene.render.filepath="//renders/R161_"
    scene.update_tag();scene.frame_set(1)
    bpy.context.view_layer.update()
    record["object_count"]=len(scene.objects);record["white"]=digest(W)
    record["scene_sha256"]=save(scene,F)
    write(OUT/"林缘装配.json",record)
    print("R16.1 saved",record["scene_sha256"],flush=True)
if __name__=="__main__":
    if "--trees" in sys.argv:rebuild()
    else:base()
