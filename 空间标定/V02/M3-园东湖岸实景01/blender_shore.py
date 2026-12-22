"""Build, independently reopen, and render the editable shoreline review scene."""

import argparse
import gzip
from hashlib import file_digest
import json
from math import cos, sin, radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "M3-校园地图与环境试制"
BLEND = "园东湖东岸_石栏与铺面_试配01.blend"
AFTER = "R01 · 石栏与铺面试配"
BEFORE = "R00 · 上轮场地试显"


def read(path):
    loader = gzip.open if path.suffix == ".gz" else open
    with loader(path,"rt",encoding="utf-8-sig") as stream:
        return json.load(stream)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n","utf-8")


def current_assets(scene, context, tools):
    buildings = tools.attach(scene.collection, "同坐标建筑背景 · 局部")
    selected = {row["part_id"]:row for row in context["assets"]}
    mass = bpy.data.collections["Building_Massing"]
    x0,y0,x1,y1 = context["scope"]
    for obj in list(mass.objects):
        part = obj.get("part_id")
        bounds = [obj.matrix_world @ Vector(v) for v in obj.bound_box]
        if part in selected or max(v.x for v in bounds)<x0 or min(v.x for v in bounds)>x1 or max(v.y for v in bounds)<y0 or min(v.y for v in bounds)>y1:
            mass.objects.unlink(obj)
    for asset in selected.values():
        source = BASE / asset["asset"]
        if digest(source) != asset["asset_sha256"]:
            raise ValueError(f"当前背景资产版本变化 {asset['name']}")
        with bpy.data.libraries.load(str(source), link=False) as (library, target):
            target.collections = [asset["exterior"]]
        loaded = target.collections[0]
        if not loaded or len([o for o in loaded.all_objects if o.type=="MESH"]) != asset["external_mesh_count"]:
            raise ValueError(f"局部建筑背景集合读回不同 {asset['name']}")
        buildings.children.link(loaded)


def select_state(original):
    for name,state in ((BEFORE,original),(AFTER,not original)):
        layer = bpy.data.collections[name]
        layer.hide_render = layer.hide_viewport = not state


def candidate_meshes(parent, data, tools):
    groups = {"post": "石柱与柱帽", "pierced_panel": "双孔栏板", "coping": "顶板和滴水边",
              "panel_moulding": "下栏板线脚", "panel_fields": "下栏板线脚", "paving": "错缝石板",
              "seam_terrain": "地表接边", "walk_underlay": "铺面承托", "shore_wall": "岸墙接续",
              "shore_trim": "岸墙接续", "water_connection": "水面显示接续"}
    collections = {}
    palette = {}
    for element in data["mesh_objects"]:
        group = groups[element["role"]]
        if group not in collections:
            collections[group] = tools.attach(parent, group)
        colored = element["material"], element["hex"]
        if colored not in palette:
            mat = bpy.data.materials.new(colored[0]); mat.diffuse_color = tools.rgba(colored[1]); palette[colored] = mat
        mesh = bpy.data.meshes.new(element["name"])
        mesh.from_pydata(element["vertices"], [], [f[:3] for f in element["faces"]]); mesh.update()
        mesh.materials.append(palette[colored])
        if mesh.validate(verbose=False):
            raise ValueError(f"需修正的构件网格 {element['name']}")
        obj = bpy.data.objects.new(element["name"],mesh)
        collections[group].objects.link(obj)
        obj["feature_id"] = element["id"]
        obj["role"] = element["role"]
        obj["positional_state"] = "photo_guided_candidate"
        obj["source_ids_json"] = json.dumps(["PHOTO26-44","OSM262345157","R00"])
        if element["role"]=="paving":
            # Leave the tiny edge rounding editable at the real tile size.
            modifier = obj.modifiers.new("石板浅倒棱", "BEVEL")
            modifier.limit_method = "ANGLE"
            modifier.width, modifier.segments = .0025, 2


def add_views(scene, data, tools):
    origin, along, land = [Vector((*data[k],0.)) for k in ["origin_xy","along_xy","land_xy"]]
    water = data["water_display_z_m"]
    cams = tools.attach(scene.collection,"岸段验收机位")
    hint = data["camera_hint"]
    pos = Vector((*hint["camera_xy"], water+hint["camera_relative_water_m"]))
    yaw,pitch = radians(hint["yaw_deg_ccw_from_east"]),radians(hint["pitch_deg"])
    look = pos+Vector((cos(yaw)*cos(pitch),sin(yaw)*cos(pitch),sin(pitch)))
    photo = tools.camera(cams, "01 · 校方画面近似机位", pos, look, lens=hint["focal_px"]*36./1080.)
    photo.data.sensor_fit = "HORIZONTAL"

    def xyz(u,v,z):
        return origin + u*along + v*land + Vector((0.,0.,z))

    eye = xyz(-2.5,2.52,water+1.65)
    bpy.context.view_layer.update()
    floor = tree([o for o in bpy.data.collections[AFTER].all_objects if o.get("role") in
        {"local_terrain","walk_reference","paving","walk_underlay","seam_terrain"}])
    hit = floor.ray_cast(Vector((eye.x,eye.y,water+5.)),Vector((0.,0.,-1.)),8.)[0]
    if hit is None:
        raise ValueError("眼高观察位没有地面支承")
    eye.z = hit.z+1.65
    walk = tools.camera(cams,"02 · 步道沿栏斜看",eye,xyz(3.6,.22,water+.74),lens=37.)
    walk["eye_height_m"]=1.65
    bank = tools.camera(cams,"03 · 水侧检查岸脚",xyz(2.85,-4.25,water+.65),xyz(3.6,.17,water+.60),lens=32.)
    landview = tools.camera(cams,"04 · 铺面接路俯看",xyz(3.1,2.8,water+22.),xyz(3.1,2.8,water),ortho=13.6)
    scene.camera = walk
    return {"同向机位":(photo.name,[900,1600]),"沿栏斜看":(walk.name,[1440,950]),
            "水侧近景":(bank.name,[1440,950]),"接地俯看":(landview.name,[1380,1000]),
            "修前同向":(photo.name,[900,1600])}


def build(root):
    sys.path.insert(0, str(BASE))
    import blender_map as tools

    trial = read(root/"岸段几何.json.gz")
    context = read(root/"局部地图背景.json.gz")
    if digest(BASE/"底图输入.blend") != context["inputs"]["底图输入.blend"]:
        raise ValueError("冻结地图底图指纹不同")
    bpy.ops.wm.open_mainfile(filepath=str(BASE/"底图输入.blend"), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.name = "园东湖 · 东岸石栏试配 01"
    scene["part_id"] = trial["case"]
    scene["coordinates"] = "V01 EPSG:32649 / EGM2008 display / metre"
    scene["massing_stage"] = "局部实景试配"
    for name in ("Terrain_Display","Vegetation_Procedural_Proxies","Deck_Preview","Missing_Footprint_Reference"):
        col = bpy.data.collections.get(name)
        if col:
            col.hide_viewport = col.hide_render = True
    current_assets(scene,context,tools)
    before,after = tools.attach(scene.collection,BEFORE),tools.attach(scene.collection,AFTER)
    common = tools.attach(scene.collection,"园东样段背景铺面")
    for name,layer in (("original",before),("revised",after)):
        g = context["frames"][name]
        terrain = tools.mesh_object(layer,"组合地表 · "+name,g["vertices"],g["faces"],context["materials"])
        terrain["role"] = "local_terrain"
        for item in context["legacy_trial_layers"][name]:
            obj=tools.mesh_object(layer,item["name"],item["vertices"],item["faces"],[item])
            obj["role"] = "walk_reference" if item["key"]=="walk" else "previous_trial"
    for item in context["legacy_trial_layers"]["common"]:
        tools.mesh_object(common,item["name"],item["vertices"],item["faces"],[item])
    patch = tools.attach(after,"EASTBANK-R01 · 可编辑石构与过渡")
    candidate_meshes(patch,trial,tools)
    select_state(False)
    views = add_views(scene,trial,tools)
    write(root/"验收机位.json", views)
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.filepath = "//"
    scene.display.render_aa = "8"
    sc = scene.display.shading
    sc.light, sc.studio_light, sc.color_type = "STUDIO", "outdoor.sl", "MATERIAL"
    sc.show_shadows = sc.show_cavity = sc.show_specular_highlight = False
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=="VIEW_3D":
                view=a.spaces.active
                view.shading.color_type = "MATERIAL"
                view.shading.show_shadows = False
                view.clip_end = 500.
                view.overlay.show_floor = view.overlay.show_extras = False
                view.region_3d.view_perspective="CAMERA"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(root/BLEND), compress=True)


def tree(objects):
    vertices, faces = [], []
    for obj in objects:
        if obj.type != "MESH":
            continue
        base=len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend([base+i for i in face.vertices] for face in obj.data.polygons)
    return BVHTree.FromPolygons(vertices,faces)


def verify(root):
    data = read(root/"岸段几何.json.gz")
    scene_path=root/BLEND
    bpy.ops.wm.open_mainfile(filepath=str(scene_path),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    if bpy.data.libraries or not bpy.data.collections[BEFORE].hide_render or bpy.data.collections[AFTER].hide_render:
        raise ValueError("局部保存件的独立依赖或默认版本异常")
    active = bpy.data.collections[AFTER]
    by_id = {o.get("feature_id"):o for o in active.all_objects if o.get("feature_id")}
    if set(by_id)!= {row["id"] for row in data["mesh_objects"]}:
        raise ValueError("验收对象与设计记录不同")
    support = tree([o for o in active.all_objects if o.get("role") in {"walk_underlay","paving","walk_reference","seam_terrain"}])
    rail = tree([o for o in active.all_objects if o.get("role") in {"pierced_panel","coping","post","panel_moulding","panel_fields"}])
    clear = []
    downward=Vector((0,0,-1.))
    waterward=-Vector((*data["land_xy"],0.))
    for item in data["aperture_tests"]:
        hit=rail.ray_cast(Vector(item["open_ray_origin"]),waterward,1.02)[0]
        solid=rail.ray_cast(Vector(item["solid_ray_origin"]),waterward,1.02)[0]
        if hit is not None or solid is None:
            raise ValueError(f"双孔栏板的开口或实板失败 {item['id']}")
        clear.append(item["id"])

    errors=[]
    top_errors=[]
    for i,item in enumerate(data["controls"],start=1):
        xy=Vector(item["expected_pad_xyz"])
        base=support.ray_cast(xy + Vector((0,0,.14)),downward,.26)[0]
        col=by_id[f"{data['case'].replace('B3A-01/','SYSU-SC/B3A-01/')}/pier-{i}-base"]
        feet=[col.matrix_world @ v.co for v in col.data.vertices]
        actual=tree([col]).ray_cast(xy-Vector((0.,0.,.13)),-downward,.18)[0]
        if base is None or actual is None or min(v.z for v in feet)>base.z+.015:
            raise ValueError(f"石柱没有读到承托 {item['id']}")
        errors.append(abs(base.z-actual.z))
        wanted=Vector(item["intended_top_xyz"])
        found=rail.ray_cast(wanted + Vector((0,0,.10)),downward,.24)[0]
        if found is None:
            raise ValueError(f"柱帽缺顶部控制点 {item['id']}")
        top_errors.append(abs(found.z-wanted.z))

    tie = []
    edges = []
    for item in data["seam_tests"]:
        pair=[]
        for key in ("new_walk_expected_xyz","old_walk_expected_xyz"):
            coords=Vector(item[key])
            found=support.ray_cast(coords + Vector((0.,0.,.13)),downward,.28)[0]
            if found is None:
                raise ValueError(f"两代铺面出现地面断点 {item['u_m']:.3f} m")
            pair.append(found.z)
            edges.append(abs(found.z-coords.z))
        tie.append(abs(pair[0]-pair[1]))
    water_tree=tree([obj for obj in active.all_objects if obj.get("role") in {"water_connection","local_terrain"}])
    water_errors=[]
    for station in data["water_tests"]:
        point=Vector(station)
        hit=water_tree.ray_cast(point+Vector((0.,0.,.22)),downward,.40)[0]
        if hit is None:
            raise ValueError("试配岸边水面存在断点")
        water_errors.append(abs(point.z-hit.z))
    stone_tree=tree([obj for obj in by_id.values() if obj.get("role")=="paving"])
    bedding_tree=tree([obj for obj in by_id.values() if obj.get("role")=="walk_underlay"])
    gaps=[]
    for sample in data["paving_tests"]:
        point=Vector(sample)+Vector((0.,0.,.10))
        stone=stone_tree.ray_cast(point,downward,.20)[0]
        bedding=bedding_tree.ray_cast(point,downward,.23)[0]
        if stone is None or bedding is None or stone.z <= bedding.z:
            raise ValueError("铺面承托层穿出石板或缺失支承")
        gaps.append(stone.z-bedding.z)
    if max(tie+edges+errors)>.030 or max(top_errors)>.010 or max(water_errors)>.010:
        raise ValueError(f"石柱与铺面回读超出项目容差 {max(tie+edges+errors):.5f} m")
    report={"passed":True,"file_sha256":digest(scene_path),"model_state":"photo_guided_local_proposal",
            "editable_components":len(by_id),"independently_openable":True,"spans":data["rail_spans"],"length_m":data["rail_length_m"],
            "open_and_solid_paths_checked":len(clear),"post_bases_checked":len(errors),"paired_walk_seam_checks":len(tie),
            "maximum_column_support_delta_m":max(errors),"maximum_saved_top_delta_m":max(top_errors),
            "maximum_ground_side_height_diff_m":max(tie),"maximum_planned_walk_sample_z_error_m":max(edges),
            "water_plane_checks":len(water_errors),"maximum_water_plane_delta_m":max(water_errors),
            "paver_top_and_bedding_checks":len(gaps),"minimum_visible_paving_to_bedding_m":min(gaps),
            "map_background_asset_count":len(read(root/"局部地图背景.json.gz")["assets"])}
    write(root/"保存版接地回读.json",report)
    print(json.dumps(report,ensure_ascii=False))


def render(root):
    bpy.ops.wm.open_mainfile(filepath=str(root/BLEND),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    out=root/"预览"; out.mkdir(exist_ok=True)
    views=read(root/"验收机位.json")
    records={}
    for name,(cam,dims) in views.items():
        select_state(name=="修前同向")
        scene.camera=bpy.data.objects[cam]
        scene.render.resolution_x,scene.render.resolution_y=dims
        scene.render.resolution_percentage=100
        scene.render.image_settings.file_format="PNG"
        target=out/(name+".png")
        scene.render.filepath=str(target)
        bpy.ops.render.render(write_still=True)
        records[name]={"sha256":digest(target),"camera":cam,"size_px":dims}
    write(root/"预览图回读.json",{"model_sha256":digest(root/BLEND),"images":records})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("build","verify","render"))
    parser.add_argument("--root",type=Path,default=HERE)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    {"build":build,"verify":verify,"render":render}[args.action](args.root.resolve())
