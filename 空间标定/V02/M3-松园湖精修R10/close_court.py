"""Append the garden close-up pass to the already verified complete R10 assembly."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene_io import ROOT,WORK,DATA,SCENE,digest,read,write
import inner_garden


def enhance(scene,receipt):
    receipt["revisions"]["court_details"]=inner_garden.apply(scene)
    poses=[
        {"key":"23_内院廊上对景","eye":[221.50,372.00,23.50],"aim":[220.64,378.55,11.8],"lens":15.55,"exposure":1.42},
        {"key":"24_绿伞与踏石","eye":[230.73,377.55,11.61],"aim":[223.21,373.35,11.04],"lens":22.,"exposure":1.45}]
    for s in poses:
        cam=bpy.data.cameras.new(s["key"])
        cam.lens=s["lens"]
        cam.clip_start=.033
        cam.clip_end=1800.
        o=bpy.data.objects.new(s["key"],cam)
        bpy.data.collections["06 · 相机"].objects.link(o)
        o.location=s["eye"]
        o.rotation_euler=(Vector(s["aim"])-o.location).to_track_quat("-Z","Y").to_euler()
    receipt["cameras"].extend(poses)
    bpy.context.view_layer.update()
    return receipt


def run():
    from collections import Counter
    data=read(DATA/"集成记录.json")
    if data["sha256"]!=digest(SCENE) or "court_details" in data["revisions"]:
        raise RuntimeError("预期尚未套用内院修订的完整样板")
    bpy.ops.wm.open_mainfile(filepath=str(SCENE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    data["parent_scene_sha256"]=data["sha256"]
    enhance(scene,data)
    target=WORK/"院景核对"
    target.mkdir(exist_ok=True,parents=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target/SCENE.name),compress=True,relative_remap=False)
    data["sha256"]=digest(target/SCENE.name)
    data["types"]=dict(Counter(o.type for o in scene.objects))
    data["scene_objects"]=len(scene.objects)
    data["material_count"]=len(bpy.data.materials)
    write(target/"集成记录.json",data)
    print("COURT APPROACH",data["sha256"],data["types"])


if __name__=="__main__":run()
