"""Load the R11 baseline, apply the R12 display revisions and keep the original geographic controls."""
from pathlib import Path
import sys,json
import bpy
import numpy as np
from mathutils import Vector
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from site_io import ROOT,R11,BASE,PIN,FINAL,read,write,sha
from finish import normals,interior


def add_lenses(scene):
    from road_detail import Support
    from render_detail import VIEWS
    group=bpy.data.collections.new("R12 · 湖畔与铺面复核")
    scene.collection.children.link(group)
    plane=Support(scene)
    photo=read(ROOT/"临湖/同实照机位.json")
    poses=[('65_临湖原照方向',photo['eye'],photo['aim'],photo["lens_mm"]),
           ('66_弧翼与东梯',[290.40,358.88,14.47],[242.96,374.78,18.31],40.0),
           ('67_湖畔低层群落',[315.86,353.85,10.72],[318.30,358.4,9.84],33.0),
           ('68_临水架空柱廊',[278.36,352.51,11.25],[249.86,353.14,14.03],34.5),
           ('69_湖北树岸',[272.4,363.4,12.95],[274.,397.,16.45],31.0),
           ('70_林下与绿瓦',[301.75,334.4,13.03],[285.,343.,11.18],23.6),
           ('76_圆台与斜撑',[288.5,353.7,13.9],[256.3,354.3,12.0],38.5),
           ('77_广场沿校道',[407.,383.2,plane.tap(np.array((407.,383.2)))[0]+1.55],
              [376.,383.2,plane.tap(np.array((376.,383.2)))[0]+.72],32.)]
    for i,(k,(a,b,h1,h2,lens,info)) in enumerate(VIEWS.items()):
        p,q=[plane.tap(np.array(r))[0] for r in (a,b)]
        if p is None or q is None:raise RuntimeError("铺石机位缺承托 "+k)
        label={"N01":"两馆前场","S01":"南弧坡脚","D01":"雨箅与石框","E01":"善思堂阶前","E02":"西院入户"}
        poses.append((f"{71+i:02d}_"+label[k],[*a,float(p+h1)],[*b,float(q+h2)],lens))
    for name,eye,target,lens in poses:
        cam=bpy.data.cameras.new(name)
        cam.lens=lens
        cam.sensor_width=36
        cam.clip_start=.028
        cam.clip_end=1800.
        obj=bpy.data.objects.new(name,cam)
        group.objects.link(obj)
        obj.location=eye
        obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
    return poses


def main():
    test="--test" in sys.argv
    path=ROOT/"工作/合成试样.blend" if test else FINAL
    if sha(BASE)!=PIN:raise RuntimeError("R11 输入漂移")
    entry=read(R11/"复核/总装实体验收.json")
    if not entry["passed"] or entry['sha256']!=PIN:raise RuntimeError("白模预审文件与 R11 不符")
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene['edition']='R12'
    scene["source_R11_sha256"]=PIN
    receipt={"source_sha256":PIN,"structural_preflight":entry["passed"],"steps":{}}
    for mod in ("court_grade","road_detail","grate_joint","lake_front","forest_detail"):
        print("R12 APPLY",mod,flush=True)
        stage=__import__(mod)
        receipt["steps"][mod]=stage.apply(scene)
        bpy.context.view_layer.update()
    receipt["steps"]["road_detail"]=json.loads(scene["r12_road_receipt"])
    print("SURFACE AND INDOOR",flush=True)
    receipt['shading']=normals(scene)
    receipt["interior"]=interior(scene)
    receipt["poses"]=add_lenses(scene)
    scene["R12_review"]="65 善思堂湖畔 / 67 林下 / 71–75 真实铺石 / 58 五楼梯段 / 38 北拱"
    scene.camera=scene.objects["65_临湖原照方向"]
    scene.render.resolution_x=1600
    scene.render.resolution_y=900
    scene.frame_set(1)
    scene.update_tag()
    bpy.context.view_layer.update()
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version=0
    for image in bpy.data.images:
        if image.type=="IMAGE" and image.source=="FILE" and image.has_data and not image.packed_file:
            image.pack()
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    receipt["sha256"]=sha(path)
    receipt["counts"]=dict(Counter(o.type for o in scene.objects))
    sources=[p for p in ROOT.glob("*.py") if p.name in {"compose.py","finish.py","site_io.py","court_grade.py"}]
    for folder in ("植被","路面","临湖"):
        sources.extend(p for p in (ROOT/folder).iterdir() if p.suffix in {".py",".gz",".json"} and p.is_file())
    receipt["module_hashes"]={p.relative_to(ROOT).as_posix():sha(p) for p in sources}
    write(ROOT/("工作/合成试样.json" if test else "复核/装配记录.json"),receipt)
    print("R12 SAVED",receipt["sha256"],receipt['counts'],receipt['shading'],flush=True)

if __name__=="__main__":main()
