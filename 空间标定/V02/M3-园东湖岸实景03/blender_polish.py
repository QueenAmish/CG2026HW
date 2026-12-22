"""Assemble, reopen and inspect the editable R03 east-bank scene."""

import argparse
from collections import Counter
import gzip
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


ROOT = Path(__file__).resolve().parent
BEFORE = "R02 · 东岸与步道接续"
AFTER = "R03 · 岸边铺装与接点精修"
R01 = "R01 · 石栏与铺面试配"
VEGETATION = "林荫范围试配 · 遥感参照"
SOURCE = ROOT.parent / "M3-园东湖岸实景02" / "园东湖东岸_岸弯与场地接续02.blend"
BLEND = "园东湖东岸_岸边与步道精修03.blend"
DATA = "R03精修几何.json.gz"
AUDIT = "保存版终审.json"
UP = Vector((0., 0., 1.))
DOWN = -UP


def read(path):
    op = gzip.open if path.suffix == ".gz" else open
    with op(path, "rt", encoding="utf-8-sig") as stream:
        return json.load(stream)


def write(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n", "utf-8")


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def show(before=False, canopy=False):
    for key,flag in ((BEFORE,before),(AFTER,not before),(R01,False),(VEGETATION,canopy and not before)):
        model=bpy.data.collections.get(key)
        if model is not None:
            model.hide_render = model.hide_viewport = not flag


def attach(group,name):
    child=bpy.data.collections.new(name)
    group.children.link(child)
    return child


def mesh(group,name,data,mats,smooth=False):
    body=bpy.data.meshes.new(name)
    body.from_pydata(data["vertices"],[],[f[:3] for f in data["faces"]])
    for mat in mats:
        body.materials.append(mat)
    if len(mats)>1:
        body.polygons.foreach_set("material_index",[face[3] for face in data["faces"]])
    if smooth:
        for poly in body.polygons:
            poly.use_smooth=True
    body.update()
    if body.validate(verbose=False):
        raise ValueError(f"网格须修复 {name}")
    obj=bpy.data.objects.new(name,body)
    group.objects.link(obj)
    return obj


def material(hex_color):
    name="岸边白模 · "+hex_color
    mat=bpy.data.materials.get(name)
    if mat is None:
        mat=bpy.data.materials.new(name)
        rgb=[int(hex_color[i:i+2],16)/255 for i in (1,3,5)]
        mat.diffuse_color=tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb)+(1.,)
    return mat


def add_camera(parent, name, here, target, focal):
    data=bpy.data.cameras.new(name)
    data.lens=focal
    data.clip_start=.057
    data.clip_end=950.
    obj=bpy.data.objects.new(name,data)
    parent.objects.link(obj)
    obj.location=Vector(here)
    obj.rotation_mode="QUATERNION"
    obj.rotation_quaternion=(Vector(target)-obj.location).to_track_quat("-Z","Y")
    return name


def viewpoints(scene):
    group=attach(scene.collection,"R03 · 收口与铺装审阅")
    north=add_camera(group,"R03 · 从园东路进入",(602.17,-67.58,18.18),(595.73,-70.92,16.24),29.)
    south=add_camera(group,"R03 · 南端平台转接",(589.72,-101.39,17.72),(586.01,-96.21,16.51),32.)
    blocks=add_camera(group,"R03 · 压顶与水际近景",(579.12,-88.52,16.90),(582.52,-85.72,16.26),41.)
    reverse=add_camera(group,"R03 · 由园东路回看湖岸",(596.87,-71.46,17.91),(584.92,-86.65,16.45),34.)
    eye="R02 · 步道与岸弯正向"
    ortho="R02 · 北向正射"
    scene.camera=bpy.data.objects[eye]
    view={
        "01_沿岸顺行":[eye,"R03",1540,1020,False],
        "02_同位修前":[eye,"R02",1540,1020,False],
        "03_沿岸回看":[reverse,"R03",1540,1020,False],
        "04_园东路入口":[north,"R03",1540,1020,False],
        "05_南端接点":[south,"R03",1540,1020,False],
        "06_压顶和坡脚":[blocks,"R03",1540,1020,False],
        "07_同坐标俯视":[ortho,"R03",1410,1218,False],
        "08_旧版同范围俯视":[ortho,"R02",1410,1218,False],
    }
    if bpy.data.collections.get(VEGETATION):
        shaded=add_camera(group,"R03 · 林荫试配眼高",(588.40,-95.35,17.78),(585.48,-82.55,18.02),28.)
        grove=add_camera(group,"R03 · 湖岸林荫斜俯",(614.22,-117.63,41.),(582.51,-83.40,18.19),36.)
        view["09_林荫试配眼高"]=[shaded,"R03",1540,1020,True]
        view["10_林荫试配斜视"]=[grove,"R03",1600,1040,True]
    return view


def add_canopy(scene, data, root):
    path=root/"林荫试配几何.json.gz"
    if not path.is_file():
        return
    collection=attach(scene.collection,VEGETATION)
    canopy=read(path)
    for row in canopy["objects"]:
        obj=mesh(collection,row["name"],row,[material(row["hex"])],True)
        obj["feature_id"]=row["id"]
        obj["role"]=row["role"]
        obj["display_state"]="inferred_canopy_trial"
        obj["source_ids_json"]=json.dumps(row["source_ids"],ensure_ascii=False)
        obj["coordinates"]=data["coordinates"]


def build(root, source):
    data=read(root/DATA)
    if digest(source)!=data["previous_sha256"]:
        raise ValueError("R02 保存版与精修输入不一致")
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.name="园东湖东岸 · 场地精修 03"
    scene["coordinates"]=data["coordinates"]
    scene["shore_study_id"]=data["case"]
    scene["shore_study_state"]="photo_guided_polished_site_candidate"
    scene["R02_scene_sha256"]=data["previous_sha256"]
    before=bpy.data.collections[BEFORE]
    current=attach(scene.collection,AFTER)
    retained=attach(current,"原石栏、岸壁、水面和基础")
    clipped=attach(current,"限域裁切的上轮地表")
    finished=attach(current,"错缝矩形石板")
    grade=attach(current,"接点承托与陆侧过渡")
    coping=attach(current,"压顶石倒棱与接缝")
    omit={row["source_name"] for row in data["replace_objects"]}
    replace_stones=set(data["replaced_ids"])
    vivid_caps=set(data["cap_ids"])
    for obj in before.all_objects:
        old_id=obj.get("feature_id")
        if old_id in vivid_caps:
            item=obj.copy()
            item.data=obj.data.copy()
            item.name=obj.name+" · R03"
            item["geometry_revision"]="R03-coping"
            item["display_state"]="finished_coping_candidate"
            mod=item.modifiers.new("压顶外缘 9 mm 倒棱","BEVEL")
            mod.width,mod.segments=.009,3
            mod.limit_method="ANGLE"
            mod.harden_normals=True
            coping.objects.link(item)
        elif obj.name not in omit and old_id not in replace_stones:
            retained.objects.link(obj)
    for row in data["replace_objects"]:
        obj=bpy.data.objects[row["source_name"]]
        role=obj["role"]
        item=mesh(clipped,"R03 地表裁切 · "+obj.name,row,obj.data.materials,role!="walk_reference")
        item["source_mesh"]=obj.name
        item["role"]=role
        item["display_state"]="trimmed_r02_display_surface"
    for row in data["new_meshes"]:
        role=row["role"]
        group=finished if role=="finish_stone" else grade
        item=mesh(group,row["name"],row,[material(row["hex"])],role=="local_grade")
        item["role"]=role
        item["feature_id"]=row["feature_id"]
        item["coordinates"]=data["coordinates"]
        item["source_ids_json"]=json.dumps(row["source_ids"],ensure_ascii=False)
        item["display_state"]=data["state"]
    add_canopy(scene,data,root)
    show()
    write(root/"验收机位.json",viewpoints(scene))
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.filepath="//"
    scene.display.render_aa="16"
    shading=scene.display.shading
    shading.studio_light="outdoor.sl"
    shading.color_type="MATERIAL"
    shading.show_cavity=True
    shading.cavity_type="WORLD"
    shading.cavity_ridge_factor=.45
    shading.cavity_valley_factor=.52
    shading.curvature_ridge_factor=.23
    shading.curvature_valley_factor=.26
    shading.show_shadows=False
    shading.background_type="WORLD"
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(root/BLEND),compress=True)


def tree(items, selector=None):
    points, faces = [], []
    for item in sorted(items,key=lambda o:o.name):
        if item.type!="MESH":
            continue
        offset=len(points)
        points.extend(item.matrix_world @ v.co for v in item.data.vertices)
        faces.extend([offset+i for i in f.vertices] for f in item.data.polygons if selector is None or selector(f))
    return BVHTree.FromPolygons(points,faces)


def ray_z(surface, xy, high=31.):
    hit=surface.ray_cast(Vector((xy[0],xy[1],high)),DOWN,24.)[0]
    return hit.z if hit is not None else None


def height(surface, xy, name):
    val=ray_z(surface,xy)
    if val is None:
        raise ValueError(f"{name} 无实际网格支承 {xy[:2]}")
    return val


def roles(objects,*wanted):
    return [obj for obj in objects if obj.get("role") in wanted]


def verify(root):
    scene_path=root/BLEND
    data=read(root/DATA)
    bpy.ops.wm.open_mainfile(filepath=str(scene_path),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    scene=bpy.context.scene
    if bpy.data.libraries or not bpy.data.collections[BEFORE].hide_render or bpy.data.collections[AFTER].hide_render:
        raise ValueError("当前文件的外部依赖或默认集合不符")
    if scene.get("R02_scene_sha256")!=data["previous_sha256"]:
        raise ValueError("当前文件引用的 R02 指纹不同")
    older=list(bpy.data.collections[BEFORE].all_objects)
    newer=list(bpy.data.collections[AFTER].all_objects)
    index={o.get("feature_id"):o for o in newer if o.get("feature_id")}
    if len(index)!=len([obj for obj in newer if obj.get("feature_id")]):
        raise ValueError("R03 对象 ID 重复")
    omitted=set(data["replaced_ids"])
    if omitted.intersection(index):
        raise ValueError("旧铺面重复叠加到了精修场景")
    fixed=roles(older,"paving","post","pierced_panel","coping","shore_wall","water","water_connection","soft_shore_toe")
    if any(obj not in newer for obj in fixed):
        raise ValueError("原石栏、岸壁或已核水面被替换")
    deps=bpy.context.evaluated_depsgraph_get()
    for key in data["cap_ids"]:
        item=index[key]
        rounded=item.evaluated_get(deps)
        if len(rounded.data.polygons)<=len(item.data.polygons):
            raise ValueError(f"压顶倒棱未形成网格 {key}")

    earth=tree(roles(newer,"local_terrain","local_grade","seam_terrain"))
    all_path=tree(roles(newer,"finish_stone","walk_bed","extension_bed","paving","walk_underlay","walk_reference"))
    all_support=tree(roles(newer,"walk_bed","extension_bed"))
    road=tree(roles(newer,"local_terrain"),lambda f:f.material_index==2)
    old_pad=tree(roles(newer,"paving","walk_underlay"))
    deltas, embedding, exposures=[],[],[]
    for row in data["stone_probes"]:
        sample=row["xyz"]
        item=index[row["id"]]
        edges=Counter(tuple(sorted(edge)) for face in item.data.polygons for edge in face.edge_keys)
        if not edges or any(count!=2 for count in edges.values()):
            raise ValueError(f"保存版铺石检测到开放边 {item.name}")
        tile=tree([item])
        z=height(tile,sample,"铺石完成面")
        min_hit=tile.ray_cast(Vector((sample[0],sample[1],sample[2]-.23)),UP,.31)[0]
        if min_hit is None:
            raise ValueError(f"铺石未形成有厚度的实体 {row['id']}")
        deltas.append(abs(z-sample[2]))
        embedding.append(height(all_support,sample,"砂浆承托层")-min_hit.z)
        final_earth=ray_z(earth,sample)
        if final_earth is not None:
            exposures.append(z-final_earth)
    if min(embedding)<.022 or max(deltas)>.009 or (exposures and min(exposures)<-.003):
        raise ValueError(f"铺石实体、承托或地表遮挡不合格 {min(embedding):.5f}, {max(deltas):.5f}, {min(exposures, default=0):.5f}")

    seams={}
    for row in data["seam_probes"]:
        k=row["edge"]
        source=road if k=="road" else old_pad
        current=height(all_path,row["finished"],"新铺面接点")
        prior=height(source,row["existing"],"既有道路或石板")
        group=seams.setdefault(k,[])
        group.append(abs(current-prior))
    max_seam=max(max(v) for v in seams.values())
    if max_seam>.031:
        raise ValueError(f"保存版步道接点高差超出 31 mm {max_seam:.5f}")
    preserved_joins=[
        abs(height(all_path,row["old_xyz"],"原步道接点")-height(all_path,row["new_xyz"],"R03 步道接边"))
        for row in data["retained_join_probes"]]
    if max(preserved_joins)>.026:
        raise ValueError(f"R02 已验证的边界接高出现超差 {max(preserved_joins):.5f}")
    traverses=[abs(height(all_path,p,"步道通行带")-p[2]) for p in data["main_probes"]]
    if max(traverses)>.019:
        raise ValueError(f"步道连续性采样超差 {max(traverses):.5f}")
    verges=[]
    for item in data["verge_probes"]:
        a=height(earth,item["inner"],"缓坡内侧")
        b=height(earth,item["outer"],"原地表外侧")
        verges.append(abs(a-b))
    if not verges or max(verges)>.027:
        raise ValueError(f"地面的新旧缓坡超差 {max(verges,default=0.):.5f}")

    water=tree(roles(newer,"water","water_connection"))
    wet_errors=[abs(height(water,p,"园东湖显示水面")-p[2]) for p in data["water_probes"]]
    terrace=tree([bpy.data.objects[data["terrace_probe_mesh"]]])
    terrace_errors=[abs(height(terrace,p,"301 栋平台")-p[2]) for p in data["terrace_probes"]]
    if max(wet_errors+terrace_errors)>.009:
        raise ValueError("园东湖水位或 301 栋原平台的保存网格发生变化")
    previous_ground=tree(roles(older,"local_terrain","local_grade","seam_terrain"))
    previous_walk=tree(roles(older,"walk_bed","walk_slab","paving","walk_underlay","walk_reference"))
    cap_top=tree(roles(newer,"shore_cap","shore_wall"))
    sections={}
    for key,a,b in (
        ("road",(603.1,-67.0),(593.1,-73.48)),
        ("south",(584.74,-98.67),(589.93,-97.86)),
        ("bank",(579.2,-88.5),(589.85,-84.35)),
    ):
        start,end=Vector(a),Vector(b)
        rows=[]
        for i in range(241):
            p=start.lerp(end,i/240.)
            old=[val for layer in (previous_ground,previous_walk) if (val:=ray_z(layer,p)) is not None]
            fresh=[val for layer in (earth,all_path) if (val:=ray_z(layer,p)) is not None]
            rows.append({"s_m":(end-start).length*i/240.,"xy_m":[p.x,p.y],
                         "previous_z_m":max(old,default=None),"finished_z_m":max(fresh,default=None),
                         "stone_z_m":ray_z(all_path,p),"water_z_m":ray_z(water,p),
                         "cap_z_m":ray_z(cap_top,p),"road_z_m":ray_z(road,p)})
        sections[key]=rows
    write(root/"保存版接点剖面.json",sections)

    result={"passed":True,"blend_sha256":digest(scene_path),"source_sha256":data["previous_sha256"],
            "total_finished_stones":len(deltas),"max_stone_top_error_m":max(deltas),
            "min_paver_embed_m":min(embedding),"max_seam_difference_m":max_seam,
            "seams":{k:{"checked":len(v),"max_z_diff_m":max(v)} for k,v in seams.items()},
            "retained_r02_joins":{"checked":len(preserved_joins),"max_z_diff_m":max(preserved_joins)},
            "checked_path_samples":len(traverses),"max_path_surface_delta_m":max(traverses),
            "checked_grade_boundary_pairs":len(verges),"max_grade_boundary_delta_m":max(verges),
            "checked_unchanged_shore_objects":len(fixed),"checked_coping_stones":len(data["cap_ids"]),
            "checked_water_samples":len(wet_errors),"max_water_delta_m":max(wet_errors),
            "checked_original_terrace_samples":len(terrace_errors),"max_terrace_delta_m":max(terrace_errors)}
    if bpy.data.collections.get(VEGETATION):
        checked=verify_canopy(root,earth)
        result["canopy_trial"]=checked
    write(root/AUDIT,result)
    print(json.dumps(result,ensure_ascii=False),flush=True)


def verify_canopy(root, earth):
    plan=read(root/"林荫试配几何.json.gz")
    layer=bpy.data.collections[VEGETATION]
    if not layer.hide_render or not layer.hide_viewport:
        raise ValueError("默认几何复核层应保持树冠试配隐藏")
    realized={obj.get("feature_id"):obj for obj in layer.objects}
    foot=[]
    for row in plan["placements"]:
        p=row["foot_xyz"]
        obj=realized[row["trunk_id"]]
        foot.append(abs(height(earth,p,"林荫试配树脚地面")-p[2]))
        if ray_z(tree([obj]),p) is None:
            raise ValueError(f"试配树干缺少实际网格 {obj.name}")
    if max(foot,default=0.)>.035:
        raise ValueError("试配树脚脱离保存版陆侧地表")
    return {"groups":len(foot),"max_ground_error_m":max(foot,default=0.)}


def render(root):
    source=root/BLEND
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    preview=root/"预览"
    preview.mkdir(exist_ok=True)
    fingerprints={}
    for name,(camera,revision,width,height_px,vegetated) in read(root/"验收机位.json").items():
        show(revision=="R02",vegetated)
        scene.display.shading.show_shadows=vegetated
        scene.camera=bpy.data.objects[camera]
        scene.render.resolution_x,scene.render.resolution_y=width,height_px
        scene.render.resolution_percentage=100
        scene.render.image_settings.file_format="PNG"
        path=preview/f"{name}.png"
        scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        fingerprints[name]={"sha256":digest(path),"camera":camera,"revision":revision,"canopy":vegetated}
    write(root/"预览图索引.json",{"blend_sha256":digest(source),"images":fingerprints})


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("build","verify","render"))
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--source",type=Path,default=SOURCE)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.action=="build":
        build(args.root,args.source)
    elif args.action=="verify":
        verify(args.root)
    else:
        render(args.root)
