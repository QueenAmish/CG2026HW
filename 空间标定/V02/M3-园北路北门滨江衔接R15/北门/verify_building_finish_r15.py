"""Check the signed R15 white scene, then reopen a scoped appearance test copy."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector


HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/"园北路与北门滨江_连续白模R15.blend"
WHITE_SHA="d75929bfe4b23f08052e479577cf8ef71bcd051f76f5996d3bbf49c23fa0cef8"
CHECKED=HERE/"取证暂存/建筑PBR独立保存R15.blend"
OUT=HERE/"建筑材质对照"
sys.path.insert(0,str(HERE))
from building_finish_r15 import HOTEL,NORTH,TEACHING,apply,component,eligible,mesh_fingerprint,review_final


POSES={"049_入口与石材":("000049","east_portal",HOTEL,False),
       "049_大堂":("000049","lobby",HOTEL,True),
       "049_客房":("000049","guest_room",HOTEL,True),
       "389_西广场与双翼":("000289","courtyard_photo",TEACHING,False),
       "389_106讲学厅":("000289","106_back_to_front",TEACHING,True),
       "题额_珠江向":("north","front_inscription",NORTH,False),
       "题额_校内向":("north","rear_inscription",NORTH,False)}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def protected_state(scene):
    return {o.name_full:(tuple(tuple(v) for v in o.matrix_world),
                         tuple((s.link,s.material.name_full if s.material else None) for s in o.material_slots))
            for o in scene.objects if not eligible(o)}


def prove():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    before={component(o):mesh_fingerprint(o) for o in scene.objects if eligible(o)}
    keep=protected_state(scene)
    received=apply(scene)
    reapplied=apply(scene)
    assert not any(x["refinished_slots"] for x in reapplied["parts"].values())
    CHECKED.parent.mkdir(exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(CHECKED),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(CHECKED),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    archive=review_final(scene,before)
    archive["white_input_sha256"]=WHITE_SHA
    archive["changed_finish_specimen_sha256"]=digest(CHECKED)
    archive["protected_objects_unchanged"]=keep==protected_state(scene)
    archive["apply_report"]=received
    archive["source_read_only"]=digest(SOURCE)==WHITE_SHA
    (HERE/"建筑PBR保存件回读.json").write_text(json.dumps(archive,ensure_ascii=False,indent=2),encoding="utf8")
    print("R15 STONE AND BUILDING MATERIALS",archive,flush=True)
    assert not archive["geometry_fingerprint_changes"] and archive["protected_objects_unchanged"] and archive["source_read_only"]
    assert archive["packed_images"] and all(archive["packed_images"].values())
    assert len(archive["engraving"])==2 and all(p["correct_disjoint_assignment"] for p in archive["engraving"].values())


def add_camera(scene,data):
    opt=bpy.data.cameras.new("Local verification camera")
    obj=bpy.data.objects.new(opt.name,opt)
    scene.collection.objects.link(obj)
    obj.location=data["eye"]
    q=(Vector(data["target"])-obj.location).to_track_quat("-Z","Y")
    obj.rotation_euler=(q@Quaternion((0,0,1),data.get("roll_radians",0.))).to_euler()
    opt.lens=data["lens_mm"]
    opt.clip_start=.034
    opt.clip_end=200.
    opt.shift_x,opt.shift_y=data.get("lens_shift",(0.,0.))
    scene.camera=obj


def studio(scene,part,data,indoors):
    opts=scene.render
    opts.engine="CYCLES"
    opts.threads_mode="FIXED"
    opts.threads=3
    scene.cycles.device="CPU"
    scene.cycles.samples=13
    scene.cycles.use_denoising=True
    scene.cycles.diffuse_bounces=3
    scene.cycles.glossy_bounces=3
    w,h=data.get("aspect_source",(1600,1000))
    opts.resolution_x,opts.resolution_y=840,round(840*h/w)
    opts.resolution_percentage=100
    opts.image_settings.file_format="PNG"
    scene.view_settings.view_transform="AgX"
    scene.view_settings.exposure=0.
    sky=bpy.data.worlds.new("Equal lighting for R15 material control")
    sky.use_nodes=True
    n=sky.node_tree.nodes.get("Background")
    n.inputs[0].default_value=(.60,.68,.78,1.)
    n.inputs[1].default_value=.56
    scene.world=sky
    for v in scene.view_layers:
        v.material_override=None
    for o in scene.objects:
        if o.type=="MESH":
            cid=component(o)
            is_context=cid=="R15/CONTEXT/GROUND" and not indoors
            if o.get("part_id")!=part and not is_context:
                o.hide_render=True
        elif o.type in {"LIGHT","EMPTY","CURVE","FONT","VOLUME"} and o.get("part_id")!=part:
            o.hide_render=True
    sun=bpy.data.lights.new("Local neutral daylight",type="SUN")
    sun.energy=2.25
    sun.angle=.16
    lamp=bpy.data.objects.new(sun.name,sun)
    scene.collection.objects.link(lamp)
    lamp.rotation_euler=(.60,-.45,-.30)
    if part==HOTEL and not indoors:
        lamp.rotation_euler=Vector((-.75,-.28,-.61)).to_track_quat("-Z","Y").to_euler()
    if indoors:
        a,b=Vector(data["eye"]),Vector(data["target"])
        z=12.28 if part==TEACHING else 7.17 if a.z<8. else 29.49
        if part==TEACHING:
            lid=next(o for o in scene.objects if component(o)=="L1-106-ceiling-beams")
            z=min((lid.matrix_world@Vector(p)).z for p in lid.bound_box)-.24
        meterages=(.14,.43,.73,.91) if part==TEACHING else (.48,)
        for along in meterages:
            a0=a.lerp(b,along)
            a0.z=z
            lampdata=bpy.data.lights.new("Equal indoor evaluation light",type="AREA")
            lampdata.energy=680. if part==TEACHING else 750. if z<8 else 290.
            lampdata.color=(1.,.91,.82) if part==HOTEL else (1.,.985,.955)
            lampdata.shape="DISK"
            lampdata.size=3.6 if z<20 else 2.8
            area=bpy.data.objects.new(lampdata.name,lampdata)
            scene.collection.objects.link(area)
            area.location=a0
        if part==TEACHING:
            lampdata=bpy.data.lights.new("Local diffuse room support",type="AREA")
            lampdata.size=2.8
            lampdata.energy=135.
            area=bpy.data.objects.new(lampdata.name,lampdata)
            scene.collection.objects.link(area)
            area.location=a.lerp(b,.10)
            area.rotation_euler=Vector((b.x-a.x,b.y-a.y,1.6)).to_track_quat("-Z","Y").to_euler()
    add_camera(scene,data)


def shoot(views,side):
    poses=json.loads((HERE/"材质对照备选机位.json").read_text(encoding="utf8"))
    poses["000049"]["east_portal"].update(target=(120.15,574.35,9.18),lens_mm=33.5)
    poses["000049"]["lobby"].update(target=(117.87,579.76,7.36),lens_mm=24.)
    OUT.mkdir(exist_ok=True)
    published={label:poses[part][key] for label,(part,key,_,_) in POSES.items()}
    (OUT/"同机位坐标.json").write_text(json.dumps(published,ensure_ascii=False,indent=2),encoding="utf8")
    for label in views:
        part,key,token,interior=POSES[label]
        file=SOURCE if side=="原槽" else CHECKED
        bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
        scene=bpy.context.scene
        studio(scene,token,poses[part][key],interior)
        target=OUT/(label+"_"+side+".png")
        print("R15 LOCAL MATERIAL CHECK",target.name,flush=True)
        scene.render.filepath=str(target)
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--render",nargs="*",choices=tuple(POSES))
    p.add_argument("--render-only",action="store_true")
    p.add_argument("--after-only",action="store_true")
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if digest(SOURCE)!=WHITE_SHA:
        raise RuntimeError("R15 white-model SHA-256 does not match the released baseline")
    if not args.render_only:
        prove()
    if args.render is not None:
        sought=args.render or list(POSES)
        if not args.after_only:
            shoot(sought,"原槽")
        shoot(sought,"PBR")
