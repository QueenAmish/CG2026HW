"""Replace the named Lingnan entrance sculptures in an independent saved scene."""

import argparse
from array import array
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "批次03" / "000038_岭南堂"
SETTINGS = "石狮装配设置.json"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def mesh_set():
    return {obj["component_id"]: obj for obj in bpy.data.collections["Campus_Model"].all_objects
            if obj.type == "MESH"}


def mesh_digest(obj):
    data = obj.data
    digest = hashlib.sha256()
    fields = ((data.vertices,"co",'f',3),(data.loops,"vertex_index",'i',1),
              (data.polygons,"loop_total",'i',1),(data.polygons,"material_index",'i',1))
    for source,key,typecode,width in fields:
        elements = array(typecode, [0]) * (len(source)*width)
        source.foreach_get(key, elements)
        digest.update(elements.tobytes())
    digest.update(array('f', (value for row in obj.matrix_world for value in row)).tobytes())
    return digest.hexdigest()


def bounds(points):
    return (Vector(tuple(min(p[i] for p in points) for i in range(3))),
            Vector(tuple(max(p[i] for p in points) for i in range(3))))


def hall_axes(campus):
    ring = campus["frozen_plan"]["coordinates"][0]
    east = (Vector((*ring[2],0.0)) - Vector((*ring[0],0.0))).normalized()
    return east, Vector((-east.y,east.x,0.0))


def local_points(objects, east, north):
    points = [obj.matrix_world @ v.co for obj in objects for v in obj.data.vertices]
    return [Vector((p.dot(east), p.dot(north), p.z)) for p in points]


def import_form(path, settings):
    check(sha(path)==settings["sha256"], f"雕塑原始 GLB 校验失败 {path.name}")
    previous = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    bpy.context.view_layer.update()
    added = set(bpy.data.objects)-previous
    objects = [obj for obj in added if obj.type=="MESH"]
    check(len(objects)==1, f"预期一个连续雕塑网格 {path.name}")
    src = objects[0]
    form = bmesh.new()
    form.from_mesh(src.data)
    orientation = Matrix.Rotation(math.radians(settings["yaw_deg_in_hall_frame"]),4,'Z') @ src.matrix_world
    form.transform(orientation)
    for obj in added:
        bpy.data.objects.remove(obj,do_unlink=True)
    check(all(edge.is_manifold for edge in form.edges), f"原始雕塑网格需闭合 {path.name}")
    lo,hi = bounds([v.co for v in form.verts])
    cut = lo.z+(hi.z-lo.z)*settings["trim_fraction_of_height"]
    result = bmesh.ops.bisect_plane(form, geom=[*form.verts,*form.edges,*form.faces], dist=1e-6,
                                    plane_co=(0,0,cut), plane_no=(0,0,1), clear_inner=True)
    seam = [item for item in result["geom_cut"] if isinstance(item,bmesh.types.BMEdge) and item.is_boundary]
    check(len(seam)>=3, f"座底切面未形成 {path.name}")
    foot_vertices = set(v for edge in seam for v in edge.verts)
    filled = bmesh.ops.holes_fill(form,edges=seam,sides=0)["faces"]
    check(filled and all(edge.is_manifold for edge in form.edges), f"切面封底失败 {path.name}")
    return form, foot_vertices, (lo,hi), cut, filled


def cast_z(tree,x,y,z):
    hit = tree.ray_cast(Vector((x,y,z+1.0)),Vector((0,0,-1)),3.0)[0]
    check(hit is not None, "石狮落座区域没有地表覆盖")
    return hit.z


def mount(side, settings, original, terrain, east, north, model):
    key = f"guardian.{side}."
    old = [obj for identity,obj in original.items() if identity.startswith(key)]
    seat = original[key+"pedestal/limestone"]
    body = original[key+"body/sculpture"]
    materials = body.data.materials[:1]
    destination = body.users_collection[0]
    old_lo,old_hi = bounds(local_points([seat],east,north))
    _,old_top = bounds(local_points(old,east,north))
    origin_uv = (old_lo+old_hi)*.5
    base_x = east.x*origin_uv.x+north.x*origin_uv.y
    base_y = east.y*origin_uv.x+north.y*origin_uv.y
    base_z = cast_z(terrain,base_x,base_y,old_lo.z)

    raw = HERE/settings["file"]
    form,foot,(lo,hi),cut,cap = import_form(raw,settings)
    low,high = bounds([v.co for v in form.verts])
    size = high-low
    center = (low+high)*.5
    display_h = old_top.z-base_z
    display_w = display_h*settings["photo_width_height_ratio"]
    display_d = display_h*settings["photo_depth_height_ratio"]
    check(display_w<=1.05*(old_hi.x-old_lo.x) and display_d<=1.05*(old_hi.y-old_lo.y),
          f"照片比例将越过原放置边界 {side}")
    width,depth,height = display_w/size.x,display_d/size.y,display_h/(hi.z-cut)
    shifts=[]
    for vertex in form.verts:
        u = (vertex.co.x-center.x)*width
        v = (vertex.co.y-center.y)*depth
        x = base_x+east.x*u+north.x*v
        y = base_y+east.y*u+north.y*v
        if vertex in foot:
            ground = cast_z(terrain,x,y,base_z)
            shifts.append(ground-base_z)
            z = ground-.004
        else:
            z = base_z+(vertex.co.z-cut)*height-.004
        vertex.co = (x,y,z)
    check(max(abs(d) for d in shifts)<=.045, f"基座应另做找平分析 {side}")
    bmesh.ops.triangulate(form,faces=cap)
    bmesh.ops.recalc_face_normals(form,faces=list(form.faces))
    check(all(edge.is_manifold for edge in form.edges), f"落座模型存在开放边 {side}")
    form.verts.index_update()
    foot_ids = sorted(v.index for v in foot)
    targets = (min(foot,key=lambda v: v.co.dot(east)), max(foot,key=lambda v: v.co.dot(east)),
               max(form.verts,key=lambda v: v.co.z))
    checks = [{"component_id":key+"body/sculpture", "vertex_index":v.index,
               "expected_xyz":list(v.co)} for v in targets]
    source_ids = json.loads(body["source_ids_json"])+["LN-TRIPO-GUARDIAN-"+side.upper()]
    for obj in old:
        bpy.data.objects.remove(obj,do_unlink=True)
    data = bpy.data.meshes.new(key+"photo_sculpture")
    form.to_mesh(data)
    form.free()
    data.update()
    data.polygons.foreach_set("use_smooth",[True]*len(data.polygons))
    for material in materials:
        data.materials.append(material)
    obj = bpy.data.objects.new(key+"body/sculpture",data)
    destination.objects.link(obj)
    for prop in ("part_id","entity_id","geometry_revision"):
        obj[prop] = model[prop]
    obj["component_id"] = key+"body/sculpture"
    obj["role"] = "sculpture"
    obj["evidence_state"] = "photo_estimated"
    obj["source_ids_json"] = json.dumps(source_ids,ensure_ascii=False)
    obj["walk_role"] = "obstacle"
    obj["asset_revision"] = "photo_guided_tripo_and_site_fit_r1"
    obj["surveyed_size"] = False
    obj["raw_glb_sha256"] = sha(raw)
    model["control_points"] = [row for row in model["control_points"] if not row["component_id"].startswith(key)]
    model["control_points"].extend(checks)
    return {
        "component_id":obj["component_id"],"source_sha256":sha(raw),"studio_job":settings["studio_job"],
        "modeled_base_center_world_m":[base_x,base_y,base_z], "max_original_z_m":old_top.z,
        "placed_width_depth_and_height_m":[size.x*width,size.y*depth,size.z*height],
        "display_scale_xyz":[width,depth,height],"raw_dimension_xyz":list(hi-lo),"raw_base_trim":cut-lo.z,
        "terrain_variation_at_foot_m":[min(shifts),max(shifts)],"planned_seating_overlap_m":.004,
        "foot_vertex_indices":foot_ids,"new_mesh_counts":[len(data.vertices),len(data.polygons)],
        "replaced_component_ids":[identity for identity in original if identity.startswith(key)]
    }


def add_view(scene, name, eye, target, scale):
    cam_data = bpy.data.cameras.new(name)
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = scale
    cam_data.clip_start = .04
    cam_data.clip_end = 23.
    cam = bpy.data.objects.new(name,cam_data)
    scene.collection.objects.link(cam)
    cam.location = eye
    cam.rotation_euler = (target-eye).to_track_quat('-Z','Y').to_euler()


def build():
    settings = read(HERE/SETTINGS)
    baseline_hash = sha(BASE/"model.blend")
    check(baseline_hash==settings["source_blender_sha256"], "原始批次三岭南堂 .blend 不符合封存指纹")
    bpy.ops.wm.open_mainfile(filepath=str(BASE/"model.blend"),load_ui=False)
    model = read(BASE/"model.json")
    evidence = read(BASE/"evidence.json")
    east,north = hall_axes(read(BASE/"campus_input.json"))
    original = mesh_set()
    replace = tuple(f"guardian.{side}." for side in settings["assets"])
    unchanged = {key:mesh_digest(obj) for key,obj in original.items() if not key.startswith(replace)}
    site = next(obj for key,obj in original.items() if key.startswith("site.blended_approaches/"))
    terrain = BVHTree.FromPolygons([site.matrix_world@v.co for v in site.data.vertices],
                                   [tuple(p.vertices) for p in site.data.polygons])
    mounts = {}
    for side, asset in settings["assets"].items():
        entry = mount(side,asset,original,terrain,east,north,model)
        mounts[side] = entry
        evidence["records"].append({"id":"LN-TRIPO-GUARDIAN-"+side.upper(),"state":"photo_estimated",
             "title":"岭南堂北门"+("东" if side=="east" else "西")+"侧石狮实景图生与接地", "url":asset["source_url"],
             "source_image_url":asset["source_image_url"],"reference_view_url":asset["reference_view_url"],
             "generation_settings":asset,"limits":"展示尺度按上一版场地及同一实物照片定标，背面为推定。"})
        center=Vector(entry["modeled_base_center_world_m"])
        near=center+Vector((0,0,entry["placed_width_depth_and_height_m"][2]*.51))
        add_view(bpy.context.scene,f"{side}_portrait",near+north*4.90+Vector((0,0,.38)),near,2.30)
        outside = east if side=="east" else -east
        add_view(bpy.context.scene,f"{side}_profile",near+outside*4.5+north*.46+Vector((0,0,.57)),near,2.40)
        add_view(bpy.context.scene,f"{side}_seating",center+outside*3.1+north*3.95+Vector((0,0,.76)),
                 center+Vector((0,0,.28)),1.84)
    model["display_revision"] = "LN577_TRIPO_PHOTO_GUARDIANS_R1"
    model["asset_revisions"] = {side: entry["component_id"] for side,entry in mounts.items()}
    shutil.copyfile(BASE/"campus_input.json",HERE/"campus_input.json")
    write(HERE/"model.json",model)
    write(HERE/"evidence.json",evidence)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"model.blend"),compress=True)

    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    after=mesh_set()
    check({k:mesh_digest(after[k]) for k in unchanged}==unchanged, "未替换构件的网格与场地应一致")
    for side,entry in mounts.items():
        obj=after[entry["component_id"]]
        actual_foot=[obj.matrix_world@obj.data.vertices[i].co for i in entry["foot_vertex_indices"]]
        values=[cast_z(terrain,p.x,p.y,p.z)-p.z for p in actual_foot]
        check(max(abs(actual-.004) for actual in values)<.0001, f"落座接触偏差 {side}")
        points=[obj.matrix_world@v.co for v in obj.data.vertices]
        stone=BVHTree.FromPolygons(points,[tuple(p.vertices) for p in obj.data.polygons])
        center=Vector(entry["modeled_base_center_world_m"])
        width,depth,_=entry["placed_width_depth_and_height_m"]
        internal=[]
        for u in (-.30,-.15,0.,.15,.30):
            for v in (-.30,-.15,0.,.15,.30):
                xy=center+east*(width*u)+north*(depth*v)
                grade=cast_z(terrain,xy.x,xy.y,xy.z)
                contact=stone.ray_cast(Vector((xy.x,xy.y,grade-.08)),Vector((0,0,1)),.11)[0]
                check(contact is not None and abs(contact.z-grade)<.016, f"台座内出现接地缺口 {side}")
                internal.append(contact.z-grade)
        entry["saved_foot_support_sample_count"] = len(values)
        entry["saved_foot_overlap_minmax_m"] = [min(values),max(values)]
        entry["internal_contact_samples"] = len(internal)
        entry["internal_contact_gap_minmax_m"] = [min(internal),max(internal)]
        entry["saved_open_edges"] = 0
    report={"passed":True,"prior_blend_sha256":baseline_hash,"saved_blend_sha256":sha(HERE/"model.blend"),
            "other_component_data_hashes_unchanged":len(unchanged),"mounts":mounts}
    write(HERE/"石狮装配与回读.json",report)
    print(json.dumps({"updated":list(mounts),"protected_meshes":len(unchanged)},ensure_ascii=False))


def render(sets):
    sys.path.insert(0,str(BASE))
    import blender_lingnan
    blender_lingnan.HERE=HERE
    raw_archive=BASE/"model_meshes.json.gz"
    # The original generator supplies camera settings, while renders read the revised Blender scene.
    scene_data_func=blender_lingnan.scene_data
    def scene_data():
        import gzip
        with gzip.open(raw_archive,"rt",encoding="utf-8") as source:
            return read(HERE/"model.json"),json.load(source)
    blender_lingnan.scene_data=scene_data
    try:
        requested = None if sets=="all" else ["exterior","wall_site","guardian_east","guardian_west"]
        blender_lingnan.render(selected=requested)
    finally:
        blender_lingnan.scene_data=scene_data_func
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    scene=bpy.context.scene
    blender_lingnan.display(scene)
    scene.render.resolution_x=1100
    scene.render.resolution_y=960
    for side in read(HERE/SETTINGS)["assets"]:
        for detail in ("portrait","profile","seating"):
            name=f"{side}_{detail}"
            scene.camera=bpy.data.objects[name]
            scene.render.filepath=str(HERE/"visual"/(name+".png"))
            bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("build","render","preview"))
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.action=="build":
        build()
    else:
        render("all" if args.action=="render" else "preview")
