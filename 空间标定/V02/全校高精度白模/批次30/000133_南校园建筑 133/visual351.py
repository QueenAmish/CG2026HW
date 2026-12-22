"""Reopen the final file and render views from the saved geometry."""

import json
from pathlib import Path
import sys
from math import atan2

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))

import basis351 as b


OUTPUT=b.HERE/"visual"
HISTORIC={"post_historic":("B1/post.letters","ref/post.2017",(-8.97,42.02,14.41),(-.19,42.18,14.55),36),
          "shop_historic":("L1/shop.letters","ref/shop.2019",(61.89,3.58,16.47),(55.27,3.43,16.87),40)}


def camera(scene,eye,target,lens=37,scale=None,name="351 · 复验机位"):
    obj=bpy.data.objects.get(name)
    if obj is None:
        obj=bpy.data.objects.new(name,bpy.data.cameras.new(name))
        scene.collection.objects.link(obj)
    obj.location=b.world(*eye)
    obj.rotation_euler=(Vector(b.world(*target))-obj.location).to_track_quat("-Z","Y").to_euler()
    obj.data.type="ORTHO" if scale else "PERSP"
    obj.data.lens=lens
    obj.data.clip_start=.024
    obj.data.clip_end=620
    if scale:
        obj.data.ortho_scale=scale
    scene.camera=obj
    return obj


def render(scene,name,dimensions=(1140,760)):
    scene.render.resolution_x,scene.render.resolution_y=dimensions
    scene.render.resolution_percentage=100
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.compression=26
    destination=OUTPUT/f"{name}.png"
    staged=OUTPUT/f".r03-{name}.png"
    scene.render.filepath=str(staged)
    print("351 render",name,flush=True)
    bpy.ops.render.render(write_still=True)
    staged.replace(destination)


def display(scene,color=False):
    scene.render.engine="BLENDER_WORKBENCH"
    scene.view_settings.view_transform="Standard"
    scene.display.render_aa="8"
    scene.display.shading.studio_light="paint.sl"
    scene.display.shading.background_type="WORLD"
    scene.display.shading.show_shadows=True
    scene.display.shading.show_cavity=True
    scene.display.shading.cavity_type="BOTH"
    scene.display.shading.cavity_ridge_factor=1.20
    scene.display.shading.cavity_valley_factor=1.28
    scene.display.shading.curvature_ridge_factor=1.15
    scene.display.shading.curvature_valley_factor=1.05
    scene.display.shading.show_object_outline=False
    scene.display.shading.color_type="MATERIAL"
    scene.world.color=(.67,.71,.75) if color else (.73,.74,.75)


def actual_matrix(obj, path):
    if not path.exists():
        return False
    info=json.loads(path.read_text(encoding="utf-8"))
    obj.matrix_world=Matrix(info["camera"])
    obj.data.type="PERSP"
    obj.data.lens=info["lens"]
    return True


def historic_vis(scene,current,prefix,show):
    for obj in scene.objects:
        cid=obj.get("component_id","")
        if cid==f"351/{current}":
            obj.hide_render=show
        elif cid.startswith(f"351/{prefix}"):
            obj.hide_render=not show


def white(only):
    scene=bpy.context.scene
    display(scene)
    collection=bpy.data.collections["Campus_Model"]
    meshes=[o for o in collection.all_objects if o.type=="MESH"]
    base=bpy.data.objects.get("351 · 冻结显示地形 · 接边外")
    target=(27.5,28.3,26.)
    orientation={"south":((27.5,-139.,26.0),79),"north":((27.5,151.0,26.0),79),
                 "east":((160.,28.3,26.0),79),"west":((-125.,28.3,26.0),79)}
    for direction,(eye,scale) in orientation.items():
        if only and direction not in only:
            continue
        camera(scene,eye,target,scale=scale)
        render(scene,direction)

    perspectives={
        "exterior": ((-62,-48,66),(26,28,25.8),36),
        "roof": ((82,-19,104),(27.5,28.0,34.5),33),
        "wall_site": ((-10.8,38.32,14.35),(-.42,42.22,14.28),32),
        "wall_site_high": ((-11.4,36.69,20.25),(-2.72,42.28,13.81),31),
        "post_planter_north": ((-2.90,43.91,13.90),(-1.00,46.23,13.09),37),
        "post_planter_south": ((-2.75,38.02,13.87),(-.72,37.25,13.05),42),
        "entry_shop": ((67.66,1.56,16.31),(55.04,3.76,16.85),34),
        "entry_dorm": ((15.6,-11.15,15.74),(21.18,-1.32,16.63),29),
        "corner_southwest": ((-2.6,-14.9,23.30),(24.60,10.30,24.00),27),
        "corner_northwest": ((-13.4,68.4,31.78),(10.09,46.55,27.83),32),
        "interior": ((10.17,49.54,19.96),(12.65,55.07,19.27),26),
        "parcel_interior": ((5.47,42.52,14.21),(13.74,44.72,14.08),26),
        "shop_interior": ((53.03,3.66,16.80),(37.15,3.46,16.55),26),
        "stair_main": ((25.03,21.46,16.74),(29.19,22.04,16.95),26),
        "stair_rail_detail": ((25.09,21.57,17.02),(28.75,22.01,17.07),43),
    }
    for name,(eye,aim,lens) in perspectives.items():
        if only and name not in only:
            continue
        camera(scene,eye,aim,lens=lens)
        render(scene,name)

    if not only or {"same_view"} & only:
        prior=b.HERE.parents[2]/"M3-R18.6中央草坪与纪念建筑"/"对照"/"P000133_实观.json"
        obj=camera(scene,(-40,63,15.61),(26,30,27),lens=28)
        if actual_matrix(obj,prior):
            render(scene,"same_view",(1152,720))

    for key,(current,old,eye,aim,lens) in HISTORIC.items():
        if only and key not in only:
            continue
        historic_vis(scene,current,old,True)
        camera(scene,eye,aim,lens=lens)
        render(scene,key,(1160,810))
        historic_vis(scene,current,old,False)

    def mask(condition):
        for obj in meshes:
            obj.hide_render=not condition(obj)

    levels=(*b.LEVELS,"RF")
    for level in levels:
        name=f"floor_{level}"
        if only and name not in only:
            continue
        selected=lambda obj: (obj.get("level_id")==level and "/circulation.light" not in obj.get("component_id", ""))
        mask(selected)
        if base:
            base.hide_render=True
        center=(16.,39.,b.LEVELS["B1"]) if level=="B1" else (27.3,28.4,23.0)
        cam=camera(scene,(center[0],center[1],center[2]+100),center,scale=72.4 if level!="B1" else 61.2)
        cam.rotation_euler=(0,0,atan2(b.AXIS[1],b.AXIS[0]))
        render(scene,name,(935,938))

    if not only or {"section","section_node"} & only:
        mask(lambda _:True)
        if base:
            base.hide_render=False
        section(scene,meshes,base,only)


def section(scene,meshes,base,only):
    """Cut through the two flights and through the exact saved grid at y=22.66."""
    cut=22.66
    touched=[]
    for obj in (*meshes,*([base] if base else [])):
        bounds=[co[1] for co in obj.bound_box]
        if max(bounds) <= cut:
            obj.hide_render=True
        elif min(bounds) < cut:
            original=obj.data
            made=original.copy()
            with_mesh=bmesh.new()
            with_mesh.from_mesh(made)
            info=bmesh.ops.bisect_plane(with_mesh,geom=[*with_mesh.verts,*with_mesh.edges,*with_mesh.faces],
                                        plane_co=(0,cut,0),plane_no=(0,1,0),clear_inner=True,dist=.000001)
            edges=[e for e in info["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
            if edges:
                bmesh.ops.holes_fill(with_mesh,edges=edges,sides=0)
            with_mesh.to_mesh(made)
            with_mesh.free()
            obj.data=made
            touched.append((obj,original,made))
    if not only or "section" in only:
        camera(scene,(34,-85,46),(26,30,23.5),scale=72)
        render(scene,"section")
    if not only or "section_node" in only:
        camera(scene,(44.10,-11.60,25.89),(27.21,26.3,22.71),scale=20)
        render(scene,"section_node",(1000,850))
    for obj,original,made in touched:
        obj.data=original
        bpy.data.meshes.remove(made)


def color(only, physical):
    scene=bpy.context.scene
    if physical:
        scene.render.engine="CYCLES"
        scene.cycles.device="CPU"
        scene.cycles.samples=14
        scene.cycles.use_denoising=True
        scene.cycles.max_bounces=6
        scene.cycles.transmission_bounces=3
        scene.view_settings.view_transform="AgX"
    else:
        display(scene,color=True)
    rows={"scene_aerial":((-63.44,-46.23,64.64),(27.57,29.4,25.0),34),
          "scene_shop_walk":((66.17,1.83,16.18),(55.1,3.60,16.85),33),
          "scene_post_walk":((-10.6,38.87,14.39),(-0.32,42.25,14.38),31),
          "post_planter_north":((-2.90,43.91,13.90),(-1.00,46.23,13.09),37),
          "post_planter_south":((-2.75,38.02,13.87),(-.72,37.25,13.05),42)}
    for name,(eye,aim,lens) in rows.items():
        if only and name not in only:
            continue
        camera(scene,eye,aim,lens=lens)
        render(scene,name,(1152,768))

    for name,(current,old,eye,aim,lens) in HISTORIC.items():
        label="color_"+name
        if only and label not in only:
            continue
        historic_vis(scene,current,old,True)
        camera(scene,eye,aim,lens=lens)
        render(scene,label,(1065,755))
        historic_vis(scene,current,old,False)


def postal_review(archived):
    source=(b.HERE/"私有取证/封存-R02-门槛回读/scene.blend" if archived else b.HERE/"scene.blend")
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    scene=bpy.context.scene
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=14
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=6
    obj=camera(scene,(-9.3,42.,14.3),(0.,42.,14.3),lens=28)
    reference=b.HERE/"post_review_camera.json"
    if not actual_matrix(obj,reference):
        raise FileNotFoundError(reference)
    spec=json.loads(reference.read_text(encoding="utf-8"))
    render(scene,"post_threshold_R02" if archived else "post_threshold_R03",spec["resolution"])


def run():
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    color_mode="--color" in args
    physical="--physical" in args
    compare_prior="--prior" in args
    only={a for a in args if not a.startswith("--")}
    source="scene.blend" if color_mode else "model.blend"
    if "--post-review" in args:
        OUTPUT.mkdir(exist_ok=True)
        postal_review("--archived" in args)
        return
    if compare_prior:
        archived=b.HERE/"私有取证/封存-R01-商服待修/model.blend"
        bpy.ops.wm.open_mainfile(filepath=str(archived),load_ui=False)
        scene=bpy.context.scene
        display(scene)
        for key,(current,old,eye,aim,lens) in HISTORIC.items():
            camera(scene,eye,aim,lens=lens)
            render(scene,key+"_R01",(1160,810))
        return
    OUTPUT.mkdir(exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(b.HERE/source),load_ui=False)
    if color_mode:
        color(only,physical)
    else:
        white(only)


if __name__ == "__main__":
    run()
