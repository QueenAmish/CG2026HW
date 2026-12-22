"""Blender background entry point for the independent R14 sample."""
import argparse
from collections import Counter
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r14 import BASE, FINAL, R13_HASH, REPORTS, ROOT, WORK, digest, read, write
import turf_detail_r14


def cameras(scene):
    group = bpy.data.collections.new("R14 · 样板观察机位")
    scene.collection.children.link(group)
    road = read(ROOT/"道路/同机位近景/R14_复验机位.json")
    poses = [
        ("87_松涛园北广场与新体育馆", (407.2,378.1,14.2), (417.2,401.3,16.6), 27.),
        ("88_广场到体育馆南梯", (416.9,385.7,11.6), (417.7,395.4,12.0), 27.),
        ("89_松园湖片区正射", (320.5,396.0,460), (320.5,396.0,7.3), 36., 405.0),
        ("90_湖畔低叶与曲岸", (300.75,367.65,10.35),(296.52,372.68,8.72), 32.),
        ("94_园北路西接口", (374.6,499.55,10.02), (376.3,514.6,7.42), 36.),
        ("95_园北路东接口", (484.41,499.62,10.81), (495.45,501.08,8.56), 36.),
        ("96_松园湖样板全景", (344.,146.,261.), (320.5,396.,11.), 36., 410.),
        ("97_园北路沿新体育馆", (421.90,511.99,9.67), (475.80,505.65,8.90), 35.),
        ("98_园北路与东西夹道", (521.50,567.20,46.50), (431.90,506.35,8.20), 33.),
        ("99_新体育馆北侧完整接合", (434.0,581.5,83.), (431.1,488.5,16.), 36., 148.),
    ]
    for name,key in (("85_体育馆西侧车行与路肩","west"),("86_体育馆东侧车行与步带","east"),
                     ("91_东横道与球场", "court"),("92_松园路与原东北支路","songyuan"),
                     ("93_既有西侧T口","t")):
        row=next(item for old,item in road.items() if old.startswith(key+"_"))
        poses.append((name,row["eye"],row["target"],row["lens_mm"]))
    for name,eye,look,lens,*ortho in poses:
        cam=bpy.data.cameras.new(name)
        cam.lens=lens
        cam.clip_start=.025
        cam.clip_end=1000.
        if ortho:
            cam.type='ORTHO'
            cam.ortho_scale=ortho[0]
        obj=bpy.data.objects.new(name,cam)
        group.objects.link(obj)
        obj.location=eye
        obj.rotation_euler=(Vector(look)-obj.location).to_track_quat("-Z","Y").to_euler()
    return [{"name":n,"eye":list(e),"target":list(l),"lens":f} for n,e,l,f,*_ in poses]


def arguments():
    parser=argparse.ArgumentParser()
    parser.add_argument("--lod-test",action="store_true")
    parser.add_argument("--before",action="store_true")
    return parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])


def main():
    opts=arguments()
    if digest(BASE)!=R13_HASH:
        raise ValueError("R13 的模型指纹不符")
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(1)
    data={"source_hash":R13_HASH,"stages":{}}
    if not opts.lod_test and not opts.before:
        import road_r14
        import road_edges_r14
        import yuanbei_link_r14
        import north_apron_r14
        import building_touchups
        import vegetation_r14
        import planting_clearance
        for name,fn in [
            ("roads",road_r14.apply),("north_road_edges",road_edges_r14.apply),
            ("north_corridor",yuanbei_link_r14.apply),
            ("gym_north_apron",north_apron_r14.apply),
            ("building_touches",building_touchups.apply),("planting",vegetation_r14.apply),
            ("short_grass_clearance",planting_clearance.apply),
        ]:
            print("R14",name,flush=True)
            data["stages"][name]=fn(scene)
            bpy.context.view_layer.update()
    data["cameras"]=cameras(scene)
    if not opts.before:
        data["stages"]["grass_detail"]=turf_detail_r14.apply(scene)
    scene.camera=bpy.data.objects["45_湖东林径低视角"]
    if not opts.before and not opts.lod_test:
        scene["edition"]="R14"
        scene["R14_review"]="85／86 两侧车行，87／88 南阶，94／95 园北路接头，45 湖岸植被，89 正射"
    scene.render.resolution_x=1440
    scene.render.resolution_y=900
    scene.unit_settings.system='METRIC'
    scene.frame_set(1)
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version=0
    out=WORK/"分级试样.blend" if opts.lod_test else WORK/"R13同机位.blend" if opts.before else FINAL
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=False)
    data["scene_hash"]=digest(out)
    data["types"]=dict(Counter(obj.type for obj in scene.objects))
    data["packed_images"]=sum(bool(i.packed_file)for i in bpy.data.images)
    receipt=REPORTS/"装配记录.json" if out==FINAL else out.with_suffix(".json")
    write(receipt,data)
    print("R14 SAVED",out,data["scene_hash"],flush=True)


if __name__=="__main__":
    main()
