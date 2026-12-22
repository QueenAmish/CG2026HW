"""Save and reopen an independent R16 campus-road white-model test scene."""

import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from capture_r16 import WORK, digest, load, write
from road_r16 import CODE, DATA, PLAN, Surface, apply, int_attr, review_final, site_support

FIXTURE=WORK/"道路白模独立底地.npz"
INDEX=WORK/"道路白模独立底地索引.json"
BEFORE=WORK/"道路白模修前独立场景.blend"
AFTER=WORK/"道路白模修后独立场景.blend"
REPORT=HERE/"道路白模独立保存复验.json"
PREVIEW=HERE/"白模局部近景"
VIEWS={
 "01_伍舜德图书馆东短接":((101.72,365.07),(94.67,367.11),1.37,38.),
 "02_北湖西侧R15裁缝":((119.92,483.60),(122.15,494.85),1.48,35.),
 "03_伍沾德堂东侧石铺":((113.80,451.25),(115.75,461.10),1.48,38.),
 "04_伍沾德堂东口接边":((116.75,460.56),(112.78,461.04),1.09,37.),
}
CARS={2,9}
STONES={123,144,152,153}
WALKS={1,17,44,68}


def style(name,x):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(x,x,x,1.)
    m.use_nodes=True
    surface=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    surface.inputs["Base Color"].default_value=(x,x,x,1.)
    surface.inputs["Roughness"].default_value=.84
    return m


def load_fixture():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system="METRIC"
    scene.name="道路白模保存复验"
    names=(
        ("原连续承托",.58),("原服务通道",.42),("原花岗岩缝底",.65),
        ("原步行硬地",.62),("原水体试显",.34),
    )
    meta=json.loads(INDEX.read_text(encoding="utf-8"))
    with np.load(FIXTURE) as ds:
        for s in meta["surfaces"]:
            p=s["prefix"]
            v,f,c=[ds[p+n] for n in ("_v","_f","_code")]
            m=bpy.data.meshes.new(s["key"])
            m.from_pydata(v.tolist(),[],f.tolist())
            m.update()
            o=bpy.data.objects.new(s["key"],m)
            scene.collection.objects.link(o)
            o["component_id"]=s["key"]
            for name,shade in names:
                m.materials.append(style(name,shade))
            slots=np.zeros(len(c),np.int32)
            slots[np.isin(c,list(CARS))]=1
            slots[np.isin(c,list(STONES))]=2
            slots[np.isin(c,list(WALKS))]=3
            slots[c==3]=4
            if p+"_walk" in ds:
                walk=ds[p+"_walk"]
                int_attr(m,"r16_entry_walk_surface",walk)
                slots[walk>0]=3
            m.polygons.foreach_set("material_index",slots)
            int_attr(m,CODE,c)
    bpy.context.view_layer.update()
    return scene


def retain_incompletely_paved_bed(scene):
    p=json.loads(PLAN.read_text(encoding="utf-8"))
    with np.load(DATA) as mesh:
        for row in p["objects"]["bed_patches"]:
            prefix=row["prefix"]
            name="复验已有软地 · "+row["id"]
            base=bpy.data.meshes.new(name)
            base.from_pydata(mesh[prefix+"_v"].tolist(),[],mesh[prefix+"_f"].tolist())
            base.materials.append(style("原漏铺段 · 软地中性灰",.48))
            obj=bpy.data.objects.new(name,base)
            obj["r16_road_fixture_before_bed"]=True
            scene.collection.objects.link(obj)


def save(scene,dst):
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dst),relative_remap=False,compress=True)


def poses(scene):
    ray=Surface(o for o in scene.objects if site_support(o))
    out={}
    for name,(eye,look,height,lens) in VIEWS.items():
        h,*_=ray.down(eye)
        z,*_=ray.down(look)
        if h is None:
            raise ValueError(f"复验机位缺原承托 {name}")
        out[name]={"eye":[*eye,h+height],"target":[*look,(h if z is None else z)+.10],"lens_mm":lens}
    return out


def previews(root,poses):
    PREVIEW.mkdir(exist_ok=True)
    for name,path in (("修前",BEFORE),("修后",AFTER)):
        scene=load(path)
        scene.render.engine="CYCLES"
        scene.render.resolution_x,scene.render.resolution_y=864,540
        scene.render.resolution_percentage=100
        scene.render.threads_mode="FIXED"
        scene.render.threads=3
        scene.render.image_settings.file_format="PNG"
        scene.cycles.device="CPU"
        scene.cycles.samples=12
        scene.cycles.use_denoising=True
        world=bpy.data.worlds.new("白模天空补光")
        world.use_nodes=True
        world.node_tree.nodes["Background"].inputs["Color"].default_value=(.48,.51,.55,1.)
        world.node_tree.nodes["Background"].inputs["Strength"].default_value=.58
        scene.world=world
        sun=bpy.data.lights.new("白模掠射光","SUN")
        sun.energy=2.0
        sun.angle=.16
        light=bpy.data.objects.new(sun.name,sun)
        scene.collection.objects.link(light)
        light.rotation_euler=(.62,-.48,-.55)
        for k,cfg in poses.items():
            camera=bpy.data.cameras.new(k)
            camera.lens=cfg["lens_mm"]
            camera.clip_start=.035
            camera.clip_end=145.
            o=bpy.data.objects.new(k,camera)
            scene.collection.objects.link(o)
            o.location=cfg["eye"]
            o.rotation_euler=(Vector(cfg["target"])-o.location).to_track_quat("-Z","Y").to_euler()
            scene.camera=o
            image=PREVIEW/(k+"_"+name+".png")
            scene.render.filepath=str(image)
            bpy.ops.render.render(write_still=True)
            root.append({"view":k,"stage":name,"file":image.name,"sha256":digest(image),**cfg})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--render",action="store_true")
    p.add_argument("--assembled",type=Path)
    p.add_argument("--reopen-only",action="store_true")
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if args.assembled:
        scene=load(args.assembled)
        proof=review_final(scene)
        write(REPORT.with_name("道路装配保存件复验.json"),{"saved_scene_sha256":digest(args.assembled),"review":proof})
        return
    if args.reopen_only:
        existing=json.loads(REPORT.read_text(encoding="utf-8"))
        if digest(AFTER)!=existing["after_sha256"] or digest(BEFORE)!=existing["before_sha256"]:
            raise ValueError("道路独立复件不是原登记版本。")
        existing["saved_review"]=review_final(load(AFTER))
        write(REPORT,existing)
        return
    scene=load_fixture()
    retain_incompletely_paved_bed(scene)
    save(scene,BEFORE)
    # First save and reopen the baseline itself. The repaired scene is a
    # separate saved artifact and is read from disk with auto-run disabled.
    scene=load(BEFORE)
    before_bed=[o for o in scene.objects if o.get("r16_road_fixture_before_bed")]
    for obj in before_bed:
        bpy.data.objects.remove(obj,do_unlink=True)
    receipt=apply(scene)
    if receipt!=apply(scene):
        raise ValueError("R16 道路增量重复执行回执不同")
    save(scene,AFTER)
    scene=load(AFTER)
    proof=review_final(scene)
    result={"before_sha256":digest(BEFORE),"after_sha256":digest(AFTER),"applied":receipt,"saved_review":proof}
    write(REPORT,result)
    print("R16 ROAD WHITE SAVED",proof["primary_routes"],flush=True)
    if args.render:
        images=[]
        previews(images,poses(scene))
        write(PREVIEW/"同机位与图像指纹.json",{"baseline_scene_sha256":result["before_sha256"],
                                             "reviewed_scene_sha256":result["after_sha256"],"images":images})


if __name__=="__main__":
    main()
