import bpy,sys
from pathlib import Path
from collections import Counter
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from settings import *
import sward
import colour


def cameras(scene):
    o=next(q for q in scene.objects if q.get("component_id")=="R11/SITE/GROUND/359-BASEMENT-CLIP")
    def height(xy,dz):
        f,p,n,idx=o.ray_cast((*xy,49.),(0,0,-1),distance=80.)
        if not f:raise ValueError(xy)
        return (xy[0],xy[1],p.z+dz)
    group=bpy.data.collections.new("R13 · 草地观察机位");scene.collection.children.link(group)
    views=[
        ("78_路边草尖",(314.8,352.4),(313.8,353.76),.285,.044,43.),
        ("79_同舟轩树下",(323.70,364.34),(330.80,368.20),.425,.060,30.),
        ("80_松园路剪边",(257.11,314.1),(262.44,313.36),.41,.051,29.),
        ("81_南弧高树脚",(399.45,291.60),(403.11,294.85),.54,.105,36.),
        ("82_裸眼高度望林径",(313.15,350.61),(316.17,354.32),1.51,.23,31.),
        ("83_斜伏细叶近看",(398.2,291.18),(398.01,292.05),.19,.03,47.),
        ("84_草地交接",(314.01,352.85),(315.15,353.00),.28,.02,44.)]
    poses=[]
    for key,eye_xy,end_xy,height0,height1,focal in views:
        eye,aim=height(eye_xy,height0),height(end_xy,height1)
        c=bpy.data.cameras.new(key);c.lens=focal;c.sensor_width=36;c.clip_start=.008;c.clip_end=1000.
        cam=bpy.data.objects.new(key,c);group.objects.link(cam)
        cam.location=eye;cam.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat("-Z","Y").to_euler()
        poses.append({"key":key,"eye":eye,"target":aim,"lens":focal})
    return poses


def main():
    if digest(SOURCE)!=PIN:raise ValueError("R12 SHA-256 mismatch")
    trial="--trial" in sys.argv
    before="--before" in sys.argv
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene["parent_scene_sha256"]=PIN
    poses=cameras(scene)
    edit={} if before else sward.apply(scene,trial)
    if not before:edit["palette"]=colour.apply(scene)
    scene["edition"]="R12 cameras" if before else "R13"
    scene["turf_status"]="Photo-constrained procedural turf, estimated, no ground survey"
    scene.camera=bpy.data.objects["45_湖东林径低视角"]
    scene.render.resolution_x=1536
    scene.render.resolution_y=960
    scene.frame_set(1)
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version=0
    bpy.data.orphans_purge(do_recursive=True)
    target=ROOT/"工作/原样.blend" if before else ROOT/"工作/草地试样.blend" if trial else FINAL
    receipt=target.with_suffix('.json') if (before or trial) else ROOT/"复核/装配记录.json"
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
    stamp=digest(target)
    save(receipt,{"baseline":PIN,"scene":stamp,"turf":edit,"poses":poses,"types":dict(Counter(o.type for o in scene.objects))})
    print("R13 READY",stamp,target,flush=True)
if __name__=="__main__":main()
