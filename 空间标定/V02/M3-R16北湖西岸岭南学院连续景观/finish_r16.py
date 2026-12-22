"""Integrate the four approved models after the assembled region passes a fresh reopen."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r16 import *
sys.path[:0]=[str(BUILD/"四栋机位"),str(R152)]
import building_pbr16,interior_cameras,lights16,ground_finish16,canopy16
from seal16 import TARGET

PARTS=[building_pbr16,interior_cameras,lights16,ground_finish16,canopy16]
BASELINE=WORK/"建筑与冠层检查点.blend"
META=WORK/"建筑与冠层检查点.json"

def add_lenses(scene):
    collection=bpy.data.collections.new("R16 · 西岸行走与室外斜向复查")
    scene.collection.children.link(collection)
    for label,p,q,lens in (
        ("K01_伍舜德图书馆东门",(111.6,362.9,14.5),(75,371,19.6),28),
        ("K02_伍沾德堂东立面",(135,457,11.1),(91.5,466,16.1),31),
        ("K03_丰盛堂门前",(75,422,12.5),(22,427,17.8),25),
        ("K04_岭南堂北庭",(139,451,12.3),(133,419,17.7),29),
        ("K05_南园水景",(96.,325.,15.65),(112.,357.,16.4),36),
        ("K06_步行西脊",(58.45,440,14.8),(54.3,411,14.5),29),
        ("K07_北湖西眺",(171,446,42),(65,417,12),26),
        ("K08_超泉棕影",(131,332.5,14.9),(111,341,14.7),35),
        ("K09_东南向连续片区",(388.,211.,274.),(116.,409.,10.),40.),
    ):
        if bpy.data.objects.get(label):continue
        c=bpy.data.cameras.new(label)
        o=bpy.data.objects.new(label,c);collection.objects.link(o)
        o.location=p;o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat("-Z","Y").to_euler()
        c.lens=lens;c.clip_start=.069;c.clip_end=1800.
        o["component_id"]="R16/VIEW/"+label[:3]
        o["source_record_id"]="inspection sight line, not measured optics"

def checkpoint(scene,path):
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.view_layer.update()
    for lib in list(bpy.data.libraries):
        if not lib.users:bpy.data.libraries.remove(lib)
    assert not bpy.data.libraries
    assert all(im.packed_file for im in bpy.data.images if im.type=="IMAGE" and im.source=="FILE")
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    return digest(path)

def integrate():
    gate=read(REVIEW/"接缝复查白模预审.json")
    assert gate["passed"] and digest(TARGET)==gate["scene_sha256"] and digest(BASE)==BASE_SHA
    modules={module.__name__:digest(module.__file__) for module in PARTS}
    if "--resume" in sys.argv:
        stamp=read(META)
        assert stamp["white_sha256"]==gate["scene_sha256"] and stamp["modules"]==modules
        assert stamp["checkpoint"]==digest(BASELINE)
        bpy.ops.wm.open_mainfile(filepath=str(BASELINE),load_ui=False,use_scripts=False)
        scene=bpy.context.scene
    else:
        bpy.ops.wm.open_mainfile(filepath=str(TARGET),load_ui=False,use_scripts=False)
        scene=bpy.context.scene
        stamp={"white_sha256":gate["scene_sha256"],"modules":modules}
        for mod in PARTS:
            print("R16 applying",mod.__name__,flush=True)
            stamp[mod.__name__]=mod.apply(scene)
        stamp["checkpoint"]=checkpoint(scene,BASELINE)
        write(META,stamp)
        print("R16 checkpoint",stamp["checkpoint"],flush=True)
    if "--checkpoint" in sys.argv:return
    import low_garden16
    stamp["low_garden16"]=low_garden16.apply(scene)
    stamp["modules"]["low_garden16"]=digest(low_garden16.__file__)
    add_lenses(scene)
    scene.camera=next(o for o in scene.objects if o.type=="CAMERA" and o.name.startswith("B14_"))
    scene["edition"]="R16-Lingnan-Lake-01"
    scene["r16_white_sha256"]=gate["scene_sha256"]
    scene["照明 · 00 时段"]=0
    scene.update_tag();scene.frame_set(1)
    scene.render.engine="CYCLES"
    scene.render.resolution_x=1600;scene.render.resolution_y=1296;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG";scene.render.filepath="//renders/R16_"
    scene.cycles.samples=48;scene.cycles.use_denoising=True
    scene.view_settings.exposure=.12
    stamp["saved_objects"]=len(scene.objects)
    stamp["sha256"]=checkpoint(scene,FINAL)
    write(REVIEW/"精修场景装配.json",stamp)
    print("R16 saved",stamp["sha256"],flush=True)

def review_finish(scene):
    import low_garden16
    receipt=read(REVIEW/"精修场景装配.json")
    assert receipt["sha256"]==digest(FINAL)
    results={}
    for module in PARTS+[low_garden16]:
        name=module.__name__
        print("R16 reread",name,flush=True)
        assert receipt["modules"][name]==digest(module.__file__)
        results[name]=module.review(scene)
        print(name,results[name].get("passed"),flush=True)
    results["passed"]=all(v.get("passed") for v in results.values())
    write(REVIEW/"成品材质光照与园林.json",results)
    return results

if __name__=="__main__":integrate()
