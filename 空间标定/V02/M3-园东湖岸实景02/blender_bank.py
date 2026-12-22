"""Assemble, reopen and render the editable R02 shore study."""

import argparse
import gzip
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


ROOT=Path(__file__).resolve().parent
BEFORE="R01 · 石栏与铺面试配"
AFTER="R02 · 东岸与步道接续"
BLEND="园东湖东岸_岸弯与场地接续02.blend"
DATA="岸弯与接续网格.json.gz"
AUDIT="保存版回读.json"
DOWN=Vector((0.,0.,-1.))
UP=-DOWN


def read(path):
    loader=gzip.open if path.suffix==".gz" else open
    with loader(path,"rt",encoding="utf-8-sig") as stream:
        return json.load(stream)


def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n","utf-8")


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def layer_state(after):
    for name,on in ((AFTER,after),(BEFORE,not after)):
        layer=bpy.data.collections[name]
        layer.hide_render=layer.hide_viewport=not on


def attach_mesh(group, name, data, materials):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(data["vertices"],[],[face[:3] for face in data["faces"]])
    for material in materials:
        mesh.materials.append(material)
    if len(materials)>1:
        mesh.polygons.foreach_set("material_index",[int(face[3]) for face in data["faces"]])
    mesh.update()
    if mesh.validate(verbose=False):
        raise ValueError(f"Invalid faces in {name}")
    obj=bpy.data.objects.new(name,mesh)
    group.objects.link(obj)
    return obj


def add_viewpoints(scene, tools, group, data):
    rows=data["path_stations"]
    gate=rows[0]
    walk_focus=(584.8,-83.5,16.73)
    junction=tools.camera(group,"R02 · 步道与岸弯正向",
        (gate["x_m"]+.35,gate["y_m"]-4.15,gate["walk_z_m"]+1.65),walk_focus,lens=30.)
    inverse=tools.camera(group,"R02 · 步道回看",
        (590.85,-75.14,17.87),(584.45,-87.25,16.57),lens=33.)
    water=tools.camera(group,"R02 · 水侧收口",
        (570.95,-94.35,17.43),(580.6,-81.5,16.98),lens=34.)
    layout=tools.camera(group,"R02 · 北向正射",
        (581.8,-83.0,103.0),(581.8,-83.0,16.0),ortho=48.)
    source=tools.camera(group,"R02 · 东南侧航拍关系",
        (647.0,-151.0,61.0),(570.2,-72.0,19.8),lens=46.)
    blend=tools.camera(group,"R02 · 步道北接点",
        (597.7,-69.9,17.90),(590.2,-75.6,16.10),lens=34.)
    scene.camera=junction
    return {
        "岸弯顺看":[junction.name,"R02",1456,960],
        "修前同机位":[junction.name,"R01",1456,960],
        "岸弯回看":[inverse.name,"R02",1456,960],
        "水侧收口":[water.name,"R02",1456,960],
        "同坐标正射":[layout.name,"R02",1320,1140],
        "活动中心与岸弯":[source.name,"R02",1520,1000],
        "北端接续":[blend.name,"R02",1456,960],
    }


def build(root,source):
    sys.path.insert(0,str(ROOT.parent/"M3-校园地图与环境试制"))
    import blender_map as tools

    data=read(root/DATA)
    if digest(source)!=data["references"]["R01_sha256"]:
        raise ValueError("R01 inputs differ from the audited scene")
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.name="园东湖东岸 · 岸弯与步道接续 02"
    scene["coordinates"]=data["references"]["coordinates"]
    scene["shore_study_id"]=data["case"]
    scene["shore_study_state"]="photo_guided_display_candidate"
    scene["water_display_z_m"]=data["metrics"]["water_display_z_m"]
    scene["R01_scene_sha256"]=data["references"]["R01_sha256"]

    before=bpy.data.collections[BEFORE]
    after=tools.attach(scene.collection,AFTER)
    keep=tools.attach(after,"沿用 R01 · 石栏与铺石")
    trim=tools.attach(after,"R02 · 限域裁切旧显示面")
    replacements={row["source_name"] for row in data["replacement_meshes"]}
    for obj in before.all_objects:
        if obj.name not in replacements:
            keep.objects.link(obj)
    for item in data["replacement_meshes"]:
        prev=bpy.data.objects[item["source_name"]]
        obj=attach_mesh(trim,"R02 裁切 · "+prev.name,item,prev.data.materials)
        obj["source_mesh"]=prev.name
        obj["role"]=prev.get("role","reference_surface")
        if obj["role"] in {"local_terrain","seam_terrain"}:
            for poly in obj.data.polygons:
                poly.use_smooth=True
        obj["feature_id"]="SYSU-SC/B3A-01/EASTBANK-R02/retained-surface-"+str(len(trim.objects))
        obj["source_ids_json"]=json.dumps(["BLENDER-R01","V01-OSM262345157"])
        obj["display_state"]="trimmed_previous_display"

    groups={
        "walk_bed":"步道几何与路基", "walk_subgrade":"步道几何与路基", "walk_slab":"步道几何与路基",
        "shore_cap":"岸脚与压顶", "shore_wall":"岸脚与压顶",
        "local_grade":"原地表接顺", "soft_shore_toe":"原地表接顺", "water":"显示水面接顺"
    }
    collections={name:tools.attach(after,name) for name in sorted(set(groups.values()))}
    palette={}
    for item in data["new_meshes"]:
        color=item["hex"]
        if color not in palette:
            mat=bpy.data.materials.new("R02 · "+color)
            mat.diffuse_color=tools.rgba(color)
            palette[color]=mat
        role=item["role"]
        obj=attach_mesh(collections[groups[role]],item["name"],item,[palette[color]])
        obj["feature_id"]=item["id"]
        obj["role"]=role
        obj["coordinates"]=data["references"]["coordinates"]
        obj["display_state"]="photo_guided_display_candidate"
        obj["source_ids_json"]=json.dumps(["BLENDER-R01","V01-OSM262345157","PHOTO2014","VIDEO2021","VIDEO2024","VIDEO2026"])
        if role=="local_grade":
            for poly in obj.data.polygons:
                poly.use_smooth=True
    layer_state(True)
    cameras=tools.attach(scene.collection,"R02 · 验收相机")
    views=add_viewpoints(scene,tools,cameras,data)
    write(root/"验收机位.json",views)

    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.filepath="//"
    scene.display.render_aa="16"
    shade=scene.display.shading
    shade.light,shade.studio_light,shade.color_type="STUDIO","outdoor.sl","MATERIAL"
    shade.show_cavity=True
    shade.cavity_type="WORLD"
    shade.cavity_ridge_factor=.65
    shade.cavity_valley_factor=.65
    shade.curvature_ridge_factor=.47
    shade.curvature_valley_factor=.40
    shade.show_shadows=shade.show_specular_highlight=False
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(root/BLEND),compress=True)


def bvh(objects):
    vertices,faces=[],[]
    for obj in sorted(objects,key=lambda item:item.name):
        if obj.type!="MESH":
            continue
        offset=len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend([offset+i for i in face.vertices] for face in obj.data.polygons)
    return BVHTree.FromPolygons(vertices,faces)


def height(tree,xy,cutoff=28.0):
    hit=tree.ray_cast(Vector((xy[0],xy[1],cutoff)),DOWN,20.0)[0]
    return hit.z if hit is not None else None


def required(tree,xy,label,cutoff=28.0):
    z=height(tree,xy,cutoff)
    if z is None:
        raise ValueError(f"No mesh support at {xy[:2]} for {label}")
    return z


def by_roles(objects,*roles):
    return [obj for obj in objects if obj.get("role") in roles]


def verify(root):
    data=read(root/DATA)
    scene_path=root/BLEND
    bpy.ops.wm.open_mainfile(filepath=str(scene_path),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    if bpy.data.libraries or not bpy.data.collections[BEFORE].hide_render or bpy.data.collections[AFTER].hide_render:
        raise ValueError("Unexpected external dependency or default visibility")
    scene=bpy.context.scene
    old=list(bpy.data.collections[BEFORE].all_objects)
    new=list(bpy.data.collections[AFTER].all_objects)
    old_ids={o.get("feature_id"):o for o in old if o.get("feature_id")}
    new_ids={o.get("feature_id"):o for o in new if o.get("feature_id")}
    wanted={row["id"] for row in data["new_meshes"]} | set(data["retained_ids"])
    if not wanted.issubset(new_ids) or len(new_ids)!=len([o for o in new if o.get("feature_id")]):
        raise ValueError("Duplicate or missing R01 / R02 feature ID")
    shared=data["retained_ids"]
    if any(old_ids[key]!=new_ids[key] for key in shared):
        raise ValueError("A retained stone or piece of paving was replaced")
    if scene.get("R01_scene_sha256")!=data["references"]["R01_sha256"]:
        raise ValueError("The saved scene refers to a different R01 revision")

    earth=bvh(by_roles(new,"local_terrain","local_grade","seam_terrain"))
    walk=bvh(by_roles(new,"paving","walk_underlay","walk_slab","walk_bed","walk_reference"))
    prev_walk=bvh(by_roles(old,"paving","walk_underlay","walk_reference"))
    bed=bvh(by_roles(new,"walk_bed"))
    subgrade=bvh(by_roles(new,"walk_subgrade"))
    approach=[]
    for probe in data["seam_probes"]:
        a=required(prev_walk,probe["old_xyz"],"previous walk")
        b=required(walk,probe["new_xyz"],"R02 walk seam")
        approach.append({"edge":probe["edge"],"previous_z_m":a,"next_z_m":b,
                         "delta_m":abs(a-b),"target_error_m":abs(b-probe["new_xyz"][2])})

    slab_error,bed_overlap,ground_overlap,clearances=[],[],[],[]
    for probe in data["paving_probes"]:
        obj=new_ids[probe["id"]]
        p=probe["xyz"]
        tree=bvh([obj])
        walking_z=required(tree,p,"slab finish")
        stone_bottom=tree.ray_cast(Vector((p[0],p[1],p[2]-.18)),UP,.27)[0]
        supporting=required(bed,p,"paving bed")
        ground=required(subgrade,p,"walk subgrade")
        dry_surface=height(earth,p)
        slab_error.append(abs(walking_z-p[2]))
        bed_overlap.append(supporting-stone_bottom.z)
        v=bed.ray_cast(Vector((p[0],p[1],p[2]-.24)),UP,.25)[0]
        ground_overlap.append(ground-v.z)
        if dry_surface is not None:
            clearances.append(walking_z-dry_surface)
    if min(bed_overlap+ground_overlap)<.004 or (clearances and min(clearances)<-.003):
        raise ValueError("The walking surface either lacks support or meets an occluding terrain face")
    route_errors=[]
    for p in data["walk_traverse_probes"]:
        route_errors.append(abs(required(walk,p,"continuous walking band")-p[2]))
    if max(route_errors)>.017:
        raise ValueError("The saved path is missing a finish or continuity at one of its route samples")

    water=bvh(by_roles(new,"water","water_connection"))
    sight=bvh(by_roles(new,"water","water_connection","local_terrain","local_grade","seam_terrain"))
    level_errors=[]
    for p in data["water_probes"]:
        value=required(water,p,"horizontal lake face")
        visible=required(sight,p,"visible water")
        level_errors.append(max(abs(value-p[2]),abs(visible-p[2])))
    taper_clearance=[]
    toe=bvh(by_roles(new,"soft_shore_toe"))
    for item in data["softened_edge_probes"]:
        foot,wet=item["land_xyz"],item["water_xyz"]
        land_z=required(earth,foot,"soft shoreline grading")
        wet_z=required(sight,wet,"soft shoreline water")
        taper_clearance.append(land_z-wet_z)
        level_errors.append(abs(wet_z-wet[2]))
        contact=toe.ray_cast(Vector(item["toe_height_probe"]),Vector(item["landward_normal"]),.17)[0]
        if contact is None:
            raise ValueError(f"An exposed gap remains below the taper at {wet[:2]}")
    if min(taper_clearance)<-.003:
        raise ValueError("A tapered water edge remains above the neighbouring display ground")
    wall=bvh([obj for obj in by_roles(new,"shore_wall") if "EASTBANK-R02" in obj.get("feature_id","")])
    wall_errors=[]
    for probe in data["bank_probes"]:
        p=probe["head"]
        lo=wall.ray_cast(Vector((p[0],p[1],p[2]-.68)),UP,.8)[0]
        if lo is None or required(wall,p,"wall head")<p[2]-.05:
            raise ValueError("Missing wall material at a checked place on the bank")
        wall_errors.append(abs(lo.z-probe["bed"][2]))
    terrace=bvh([bpy.data.objects[data["terrace_probe_mesh"]]])
    terrace_errors=[abs(required(terrace,p,"retained terrace")-p[2]) for p in data["terrace_probes"]]
    verge_errors=[]
    for p in data["verge_probes"]:
        a=required(earth,p["inner_xyz"],"dry transition inside")
        b=required(earth,p["outer_xyz"],"dry transition outside")
        verge_errors.append(max(abs(a-b),abs(a-p["inner_xyz"][2]),abs(b-p["outer_xyz"][2])))

    delta=max(item["delta_m"] for item in approach)
    maxima={"max_walk_join_delta_m":delta,
            "max_new_finish_error_m":max(slab_error+[p["target_error_m"] for p in approach]),
            "max_water_error_m":max(level_errors),"max_wall_bottom_error_m":max(wall_errors),
            "max_saved_terrace_error_m":max(terrace_errors),"max_verge_join_delta_m":max(verge_errors)}
    if delta>.03 or max(slab_error+level_errors+wall_errors+terrace_errors)>.010 or max(verge_errors)>.030:
        raise ValueError(f"Saved geometry exceeds continuity tolerances {maxima}")

    before_ground=bvh(by_roles(old,"local_terrain","seam_terrain"))
    after_surface=bvh(by_roles(new,"local_terrain","local_grade","seam_terrain",
        "water","water_connection","soft_shore_toe","paving","walk_underlay","walk_bed","walk_slab","walk_reference"))
    bank_profile=bvh(by_roles(new,"shore_wall","shore_cap"))
    profiles={}
    profiles["walk_centerline"]=[
        {"s_m":row["s_m"],"xy":[row["x_m"],row["y_m"]],"previous_z_m":row["old_terrain_z_m"],
         "current_z_m":height(walk,(row["x_m"],row["y_m"])),
         "design_axis_m":row["walk_z_m"]}
        for row in data["path_stations"]]
    for key,(a,b) in data["section_inputs"].items():
        start,finish=Vector(a),Vector(b)
        rows=[]
        for i in range(281):
            p=start.lerp(finish,i/280.)
            rows.append({"s_m":(finish-start).length*i/280.,"xy":[p.x,p.y],
                "previous_z_m":height(before_ground,p),"current_z_m":height(after_surface,p),
                "path_z_m":height(walk,p),"lake_z_m":height(water,p),
                "terrace_z_m":height(terrace,p),"shore_wall_z_m":height(bank_profile,p)})
        profiles[key]=rows
    write(root/"保存版剖面采样.json",profiles)
    report={"passed":True,"file_sha256":digest(scene_path),"source_sha256":data["references"]["R01_sha256"],
        "reference_ids_retained":len(shared),"new_editable_objects":len(data["new_meshes"]),
        "walk_join_probes":approach,"slabs_checked":len(slab_error),"water_points_checked":len(level_errors),
        "softened_edge_points_checked":len(taper_clearance),"min_taper_soil_above_water_m":min(taper_clearance),
        "wall_points_checked":len(wall_errors),"terrace_points_checked":len(terrace_errors),
        "verge_points_checked":len(verge_errors),"minimum_slab_into_bed_m":min(bed_overlap),
        "walk_traverse_points_checked":len(route_errors),"max_walk_traverse_error_m":max(route_errors),
        "minimum_bed_into_subgrade_m":min(ground_overlap),**maxima}
    write(root/AUDIT,report)
    print(json.dumps(report | {"walk_join_probes":len(approach)},ensure_ascii=False),flush=True)


def render(root):
    source=root/BLEND
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    target=root/"预览"
    target.mkdir(exist_ok=True)
    views={}
    for key,(cam,version,w,h) in read(root/"验收机位.json").items():
        layer_state(version=="R02")
        scene.camera=bpy.data.objects[cam]
        scene.render.resolution_x,scene.render.resolution_y=w,h
        scene.render.resolution_percentage=100
        scene.render.image_settings.file_format="PNG"
        dest=target/f"{key}.png"
        scene.render.filepath=str(dest)
        bpy.ops.render.render(write_still=True)
        views[key]={"sha256":digest(dest),"camera":cam,"version":version,"pixels":[w,h]}
    write(root/"预览图回读.json",{"file_sha256":digest(source),"views":views})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("build","verify","render"))
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--source",type=Path,default=ROOT.parent/"M3-园东湖岸实景01"/"园东湖东岸_石栏与铺面_试配01.blend")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.action=="build":
        build(args.root,args.source)
    elif args.action=="verify":
        verify(args.root)
    else:
        render(args.root)
