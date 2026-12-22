"""Save and independently reopen the small linked 348 contact test."""

import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_under348 import Audit, BUILDING, ENV, HERE, append_scene, camera, digest, direction, projected, world
import west_plinth348 as plinth

BASE=HERE/"一教西廊板下小窗.blend"
RECEIPT=HERE/"同位保存复验.json"
WINDOW={"L25":(585,525,844,638),"L26":(660,429,948,561)}


def setup(scene):
    w=bpy.data.worlds.new("同位复核中性日间")
    w.use_nodes=True
    base=w.node_tree.nodes.get("Background")
    base.inputs["Color"].default_value=(.61,.67,.73,1.)
    base.inputs["Strength"].default_value=.63
    scene.world=w
    sun=bpy.data.lights.new("同位复核日光","SUN")
    sun.energy=1.55
    sun.angle=.17
    o=bpy.data.objects.new(sun.name,sun)
    scene.collection.objects.link(o)
    o.rotation_euler=(.53,-.65,-.31)
    for station in WINDOW:
        data=camera(station)
        optic=bpy.data.cameras.new(station)
        optic.lens=data[-1]["lens"]
        obj=bpy.data.objects.new(station,optic)
        scene.collection.objects.link(obj)
        obj.matrix_world=data[0]
    optic=bpy.data.cameras.new("板下近看")
    optic.lens=38.
    obj=bpy.data.objects.new(optic.name,optic)
    scene.collection.objects.link(obj)
    obj.location=world(-2.12,-11.20,17.80)
    obj.rotation_euler=(world(-4.55,-9.15,17.47)-obj.location).to_track_quat("-Z","Y").to_euler()
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=14
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=5
    scene.render.threads_mode="FIXED"
    scene.render.threads=2
    scene.view_settings.view_transform="AgX"
    bpy.context.view_layer.update()


def render(scene,state):
    for key in (*WINDOW,"板下近看"):
        scene.camera=bpy.data.objects[key]
        if key in WINDOW:
            _,_,w,h,_=camera(key)
            x0,y0,x1,y1=WINDOW[key]
            scene.render.resolution_x=w
            scene.render.resolution_y=h
            scene.render.resolution_percentage=135
            scene.render.use_border=True
            scene.render.use_crop_to_border=True
            scene.render.border_min_x=x0/w
            scene.render.border_max_x=x1/w
            scene.render.border_min_y=1.-y1/h
            scene.render.border_max_y=1.-y0/h
        else:
            scene.render.resolution_x=448
            scene.render.resolution_y=246
            scene.render.resolution_percentage=100
            scene.render.use_border=False
            scene.render.use_crop_to_border=False
        scene.render.filepath=str(HERE/f"{key}_{state}.png")
        bpy.ops.render.render(write_still=True)


def observe(scene):
    audit=Audit(scene)
    protocol={}
    for name in WINDOW:
        cam=camera(name)
        rays=[]
        for u in (-11.5,-10.75,-10.,-9.5,-9.,-8.5,-8.,-7.85,-7.716,-7.40):
            for z in (17.32,17.46,17.48,17.50,17.52,17.63,17.81):
                uv=projected(cam,world(-4.522,u,z))
                if 0<=uv[0]<cam[2] and 0<=uv[1]<cam[3]:
                    ray=direction(cam,(uv[0]-.5,uv[1]-.5))
                    acts=audit.trace(cam[0].translation,ray,38.,9)
                    rays.append({"uz":[u,z],"pixel":uv,"hits":[{"id":p["id"],"pos":p["pos"],"axes":p["axes"]} for p in acts]})
        protocol[name]=rays
    return protocol


def native(scene):
    return {o.name:{"object":o.name,"faces":len(o.data.polygons),"verts":len(o.data.vertices),
                    "slots":[mat.material.name if mat.material else None for mat in o.material_slots]}
            for o in scene.objects if o.type=="MESH" and o.library is not None}


def compare(before,after,key):
    controls={}
    for name,rows in after.items():
        delta=[]
        for a,b in zip(rows,before[name],strict=True):
            assert a["pixel"]==b["pixel"]
            loc=[i for i,r in enumerate(a["hits"]) if r["id"]==key]
            if loc:
                delta.append({"pixel":a["pixel"],"seen_as_first":loc[0]==0,"depth_rank":loc[0]+1})
            if a["uz"][0]>=-7.72 or a["uz"][1]>=17.63:
                assert not loc,(name,a,b)
        assert delta,name
        controls[name]={"sample_count":len(rows),"new_plinth_ray_hits":len(delta),
                        "new_plinth_first_hit":sum(r["seen_as_first"] for r in delta),"changed":delta}
    return controls


def build(draw):
    scene,_,_=append_scene(parking=True)
    setup(scene)
    original=native(scene)
    old=observe(scene)
    done=plinth.apply(scene)
    assert done["passed"],done
    assert plinth.apply(scene)["status"]=="already_applied"
    changed=observe(scene)
    comparison=compare(old,changed,done["component_id"])
    assert native(scene)==original
    assert plinth.undo(scene)["removed"]==[done["component_id"]]
    assert observe(scene)==old
    if draw:
        render(scene,"原接合")
    assert plinth.apply(scene)["passed"]
    bpy.context.preferences.filepaths.save_version=0
    scene.render.use_border=False
    scene.render.use_crop_to_border=False
    bpy.ops.wm.save_as_mainfile(filepath=str(BASE),compress=True,relative_remap=False)
    initial={"source_sha256":{"terrain":digest(ENV),"packed_348":digest(BUILDING)},"before":old,"after":changed,
             "comparison":comparison,"unchanged_linked_mesh_records":len(original),"undo_identical":True,"result":done}
    RECEIPT.write_text(json.dumps(initial,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("348 local support",done["support"],[(n,x["new_plinth_first_hit"]) for n,x in comparison.items()],flush=True)


def reopen(draw):
    scene=bpy.context.scene
    result=plinth.review(scene)
    assert result["passed"],result
    receipt=json.loads(RECEIPT.read_text("utf-8"))
    reread=observe(scene)
    assert reread==receipt["after"]
    receipt.update({"reopened_with_autoexec_disabled":True,"reopened_scene_size":BASE.stat().st_size,
                    "reopened_scene_sha256":digest(BASE),"reopened_result":result})
    if draw:
        render(scene,"保存重开")
        receipt["sample_signatures"]={p.name:digest(p) for p in HERE.glob("*接合.png")}
        receipt["sample_signatures"].update({p.name:digest(p) for p in HERE.glob("*重开.png")})
    RECEIPT.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("348 local independent reopen",result["bounds_world_m"],result["faces"],flush=True)


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    {"build":build,"reopen":reopen}[args[0]]("--render" in args)
