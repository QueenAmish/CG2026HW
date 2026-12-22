"""Validate the linked local scene from a separate disabled-autoexec Blender session."""

from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_west_step171 import BUILDINGS, CODES, HERE, SURFACE, Reader, append_scene, axis_for, sha, view
import west_lake_return171 as patch

LOCAL=HERE/"西湖桥南岸小窗回读.blend"
REPORT=HERE/"保存重开与原材质回读.json"
MARGINS={"W09": (420,286,523,372), "W10": (663,308,797,410)}


def digest_inputs(scene):
    original={}
    for o in scene.objects:
        if o.library is None or o.type!="MESH":
            continue
        h=sha256()
        h.update(o.data.name.encode())
        h.update(repr(tuple(tuple(row) for row in o.matrix_world)).encode())
        h.update(repr([(p.material.name,p.material.library.filepath if p.material.library else None)
                       if p.material else None for p in o.material_slots]).encode())
        original[o.name]={"source":o.library.filepath,"vertices":len(o.data.vertices),
                          "polygons":len(o.data.polygons),"data_and_slots_sha256":h.hexdigest()}
    return original


def lights(scene):
    w=bpy.data.worlds.new("西湖桥局部 · 同设置日间比对")
    w.use_nodes=True
    bg=w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value=(.62,.69,.75,1.)
    bg.inputs["Strength"].default_value=.54
    scene.world=w
    sun=bpy.data.lights.new("局部样张日光","SUN")
    sun.energy=1.85
    sun.angle=.16
    sun.color=(1.,.93,.82)
    obj=bpy.data.objects.new("局部样张日光",sun)
    scene.collection.objects.link(obj)
    obj.rotation_euler=(.57,-.48,-.4)
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=18
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=6
    scene.render.threads_mode="FIXED"
    scene.render.threads=2
    scene.view_settings.view_transform="AgX"
    scene.render.use_file_extension=True


def shot(scene, name, camera, w, h, branch):
    x0,y0,x1,y1=MARGINS[name]
    scene.camera=camera
    scene.render.resolution_percentage=100
    scene.render.resolution_x=w
    scene.render.resolution_y=h
    scene.render.use_border=True
    scene.render.use_crop_to_border=True
    scene.render.border_min_x=x0/w
    scene.render.border_max_x=x1/w
    scene.render.border_min_y=1.-y1/h
    scene.render.border_max_y=1.-y0/h
    scene.render.filepath=str(HERE/f"{name}_{branch}.png")
    bpy.ops.render.render(write_still=True)


def hits(scene, name, camera, w, h, detail=False):
    samples=patch._plan()["views"][name]
    reader=Reader(scene)
    eye=camera.matrix_world.translation
    hits={}
    for label in ("previously_unobstructed","untouched","refinished","secondary_unobstructed"):
        output=[]
        for sample in samples[label]:
            pixel=sample["pixel"]
            found=reader.trace(eye,axis_for(scene,camera,w,h,pixel),1)
            first=found[0] if found else None
            result={"pixel":pixel,"hit":first and first["key"],"xyz":first and first["xyz"]}
            if detail and first:
                result["material"]=first["material"]
            output.append(result)
        hits[label]=output
    return hits


def cameras(scene):
    return {n:view(scene,n)[:3] for n in MARGINS}


def build(render):
    scene,_=append_scene()
    lights(scene)
    shots=cameras(scene)
    original=digest_inputs(scene)
    baseline={n:hits(scene,n,*s) for n,s in shots.items()}
    assert all(not x["hit"] for n in baseline.values() for k in ("previously_unobstructed","secondary_unobstructed") for x in n[k])
    result=patch.apply(scene)
    assert result["passed"] and result["status"]=="applied"
    assert patch.apply(scene)["status"]=="already_applied"
    joined={n:hits(scene,n,*s,detail=True) for n,s in shots.items()}
    verify_match(baseline,joined)
    assert digest_inputs(scene)==original
    assert len(patch.undo(scene)["removed"])==3
    assert not patch.review(scene)["passed"]
    assert digest_inputs(scene)==original
    assert {n:hits(scene,n,*s) for n,s in shots.items()}==baseline
    if render:
        for n,s in shots.items():
            shot(scene,n,*s,"局部原接合")
    patch.apply(scene)
    scene.render.use_border=False
    scene.render.use_crop_to_border=False
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(LOCAL),compress=True,relative_remap=False)
    meta={"source_sha256":{"terrain":sha(SURFACE),**{c:sha(BUILDINGS/(c+".blend")) for c in CODES}},
          "before":baseline,"after_first_open":joined,"undo_same_as_original":True,"reapply_adds_no_duplicate":True,
          "source_link_meshes_and_material_slots_equal":len(original)}
    REPORT.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("West Lake build passed",len(original),LOCAL.stat().st_size,flush=True)


def verify_match(baseline,joined):
    plan=patch._plan()
    for name,j in joined.items():
        assert all(x["hit"]==plan["component_id"] for x in j["previously_unobstructed"]), (name,j)
        unchanged=[{k:v for k,v in x.items() if k!="material"} for x in j["untouched"]]
        assert unchanged==baseline[name]["untouched"],(name,unchanged,baseline[name]["untouched"])
        assert all(x["hit"]==plan["facing"]["component_id"] for x in j["refinished"]), (name,j)
        assert all(x["hit"]==plan["secondary"]["component_id"] for x in j["secondary_unobstructed"]), (name,j)


def reopen(render):
    scene=bpy.context.scene
    result=patch.review(scene)
    assert result["passed"],result
    names={n:(bpy.data.objects[n],*patch._plan()["views"][n]["resolution"]) for n in MARGINS}
    after={n:hits(scene,n,*s,detail=True) for n,s in names.items()}
    data=json.loads(REPORT.read_text(encoding="utf-8"))
    verify_match(data["before"],after)
    assert after==data["after_first_open"]
    data.update({"disabled_autoexec_reopened":True,"reopened_blend_bytes":LOCAL.stat().st_size,
                 "reopened_blend_sha256":sha(LOCAL),"reopened":result,"example_after":after})
    if render:
        for n,s in names.items():
            shot(scene,n,*s,"局部回读")
        data["samples"]={p.name:sha(p) for p in HERE.glob("W*_局部*.png")}
    REPORT.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("West Lake independently reopened",result["object_count"],result["bounds_world_m"],flush=True)


def extra(_render):
    scene=bpy.context.scene
    plan=patch._plan()
    camera_specs={n:(bpy.data.objects[n],*plan["views"][n]["resolution"]) for n in MARGINS}
    windows={"W09":(457,468,320,338),"W10":(718,729,343,355)}
    rim=[(437,328),(438,326),(439,324),(441,322),(442,320),(447,314),(449,312)]

    def scan():
        result={}
        for name,(camera,w,h) in camera_specs.items():
            reader=Reader(scene)
            eye=camera.matrix_world.translation
            x0,x1,y0,y1=windows[name]
            pixels=[(x,y) for x in range(x0,x1) for y in range(y0,y1)]
            if name=="W09":
                pixels+=rim
            result[name]={}
            for pixel in pixels:
                trace=reader.trace(eye,axis_for(scene,camera,w,h,pixel),1)
                result[name][pixel]=trace[0] if trace else None
        return result

    after=scan()
    patch.undo(scene)
    before=scan()
    patch.apply(scene)
    report=json.loads(REPORT.read_text(encoding="utf-8"))
    report["all_pixels_near_the_hole"]={n:{"total":len(before[n]),
        "old_hole_pixels":sum(hit is None for hit in before[n].values()),
        "still_open": [list(p) for p,hit in after[n].items() if hit is None],
        "newly_covered_by_stone":sum(hit is None and (after[n][p] or {}).get("key","").startswith(patch.OWNER)
                                     for p,hit in before[n].items())} for n in windows}
    report["adjacent_lit_rim_W09"]=[{"pixel":p,"first":before["W09"][p]} for p in rim]
    collection=patch._collection(scene)
    clash={}
    for obj in scene.objects:
        kind=obj.get("candidate_kind","")
        identity=obj.get("component_id","")
        if obj.type!="MESH" or not (kind.startswith("bridge_") or identity.startswith("R171/BRIDGE/609/")
                                    or obj.get("stable_id")=="way/301319408/bridge"):
            continue
        tree=BVHTree.FromPolygons([obj.matrix_world@v.co for v in obj.data.vertices],
                                  [tuple(poly.vertices) for poly in obj.data.polygons])
        clash[obj.name]=sum(len(patch._tree(q).overlap(tree)) for q in collection.objects)
    assert all(n==0 for n in clash.values()) and clash
    report["bridge_collision_pairs"]=clash
    assert all(not v["still_open"] for v in report["all_pixels_near_the_hole"].values())
    REPORT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("window closure",report["all_pixels_near_the_hole"],flush=True)
    print("W09 side rim",[(p,before["W09"][p]["key"],before["W09"][p]["xyz"])
                           for p in rim if before["W09"][p]],flush=True)
    print("bridge clash",clash,flush=True)


def close(_render):
    scene=bpy.context.scene
    camera=bpy.data.cameras.new("岸脚石面近看")
    camera.lens=39
    obj=bpy.data.objects.new(camera.name,camera)
    scene.collection.objects.link(obj)
    obj.location=(-459.9,-399.3,13.050)
    obj.rotation_euler=(Vector((-458.75,-403.1,12.24))-obj.location).to_track_quat("-Z","Y").to_euler()
    scene.camera=obj
    scene.render.resolution_percentage=100
    scene.render.resolution_x=480
    scene.render.resolution_y=270
    scene.render.use_border=False
    scene.render.use_crop_to_border=False
    scene.cycles.samples=24
    report=json.loads(REPORT.read_text(encoding="utf-8"))
    for state in ("回读","原接合"):
        if state=="原接合":
            patch.undo(scene)
        name=f"岸脚近看_{state}.png"
        target=HERE/name
        scene.render.filepath=str(target)
        bpy.ops.render.render(write_still=True)
        report["samples"][name]=sha(target)
    report["close_camera"]={"world_matrix":[list(r) for r in obj.matrix_world],"lens_mm":camera.lens,"size":[480,270]}
    REPORT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    {"build":build,"reopen":reopen,"extra":extra,"close":close}[args[0]]("--render" in args)
