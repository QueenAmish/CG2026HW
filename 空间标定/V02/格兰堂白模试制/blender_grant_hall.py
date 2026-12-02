"""Render and verify the entrance and foyer trial without changing the campus model."""

import gzip
import json
import math
import sys
from bisect import bisect_right
from pathlib import Path

import bpy
from bpy_extras.anim_utils import action_get_channelbag_for_slot
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "M2-B3-B1"))
from blender_prototype import (add_mesh, attach_camera, check, configure, json_file, make_camera, material,
                               rgb, vector_error, world_vertex)

BLEND = "格兰堂333栋_入口门厅白模试制.blend"
OUTSIDE, F2, WALK = "01 格兰堂外部白模", "02 二楼轴线剖开", "03 从步道进入门厅"


def payload(root):
    with gzip.open(root / "格兰堂试制场景数据.json.gz", "rt", encoding="utf-8") as f:
        return json.load(f)


def scene_setup(scene, label, data):
    scene.name = label
    configure(scene, {
        "crs": "EPSG:32649", "origin_v01": data["scene_reference_origin"], "vertical_datum": "EGM2008",
        "vertical_crs": "EPSG:3855", "h0_display_m": 0.0, "v01_plan_status": data["config"]["geometry_status"],
    })
    scene["scope_id"] = data["config"]["registered_part_id"]
    scene["dimension_status"] = data["config"]["geometry_status"]
    scene["active_display_profile"] = "null"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "outdoor.sl"
    scene.display.shading.show_specular_highlight = False
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "WORLD"
    scene.display.shading.cavity_valley_factor = .65
    scene.display.shading.cavity_ridge_factor = .55
    scene.world.color = rgb("#edf0eb")


def perspective(name, group, pos, target, lens, resolution):
    b = bpy.data.cameras.new(name)
    c = bpy.data.objects.new(name,b)
    group.objects.link(c)
    c.location = pos
    c.rotation_mode = "QUATERNION"
    c.rotation_quaternion = (Vector(target)-c.location).to_track_quat("-Z","Y")
    b.lens, b.clip_start, b.clip_end = lens, .035, 1000
    c["resolution_px"] = list(resolution)
    return c


def walker(scene, group, route, eye):
    points = [Vector(x["xyz"]) for x in route]
    stations = [0.]
    for a,b in zip(points,points[1:]):
        stations.append(stations[-1]+math.hypot(b.x-a.x,b.y-a.y))
    length = stations[-1]
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = math.ceil(length / 1.13 * 24)+1
    camera = perspective("内外连续行走", group, points[0]+Vector((0,0,eye)), points[1]+Vector((0,0,1.64)), 32, (1500,1000))

    def evaluate(distance):
        index = min(len(points)-2,max(0,bisect_right(stations,distance)-1))
        return points[index].lerp(points[index+1],(distance-stations[index])/(stations[index+1]-stations[index]))

    for f in range(scene.frame_start,scene.frame_end+1):
        s = length * (f-1)/(scene.frame_end-1)
        camera.location = evaluate(s)+Vector((0,0,eye))
        d = evaluate(min(s+2.0,length))-evaluate(max(0,s-.40))
        d.z = -.025 * math.hypot(d.x,d.y)
        camera.rotation_quaternion = d.to_track_quat("-Z","Y")
        camera.keyframe_insert(data_path="location",frame=f)
        camera.keyframe_insert(data_path="rotation_quaternion",frame=f)
    anim = camera.animation_data
    channels = action_get_channelbag_for_slot(anim.action,anim.action_slot)
    for fc in channels.fcurves:
        for keyframe in fc.keyframe_points:
            keyframe.interpolation = "LINEAR"
    return camera


def build(root, data):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scenes = {OUTSIDE:bpy.context.scene,F2:bpy.data.scenes.new(F2),WALK:bpy.data.scenes.new(WALK)}
    for name,scene in scenes.items():
        scene_setup(scene,name,data)
    all_layers, cuts, palette = {}, {}, {}
    for row in data["records"]:
        label, color = row["layer"], row["color"]
        if color not in palette:
            palette[color] = material(label,color,None,root)
        if label not in all_layers:
            group = bpy.data.collections.new(label)
            all_layers[label] = group
            for scene in (scenes[OUTSIDE],scenes[WALK]):
                scene.collection.children.link(group)
        definition = row["mesh"] | {"stable_id": row["id"], "name":row["name"]}
        mesh = add_mesh(definition)
        mesh.materials.append(palette[color])
        obj = bpy.data.objects.new(row["name"],mesh)
        obj["stable_id"], obj["geometry_status"] = row["id"],row["geometry_status"]
        obj["sources"] = row["source_ids"]
        all_layers[label].objects.link(obj)
        if row["id"] not in {"roof","clock","clock-face","foyer-ceiling","side-wall","porch","archbands","apertures","lower-front"}:
            if label not in cuts:
                c = bpy.data.collections.new("剖开 · "+label)
                scenes[F2].collection.children.link(c)
                cuts[label] = c
            cuts[label].objects.link(obj)
    group = bpy.data.collections.new("Review_Cameras")
    for scene in scenes.values():
        scene.collection.children.link(group)
    basis = data["analytics"]["coordinate_frame"]
    u, v = Vector((*basis["east_local_x"],0)),Vector((*basis["inward_local_y"],0))
    front_orth = make_camera("格兰堂 · 南立面斜视",group,u*(-.42)+v*(-1.25)+Vector((0,0,.63)),
                             data["context_anchor_corners"], (1640,1140),1.09)
    cut_orth = make_camera("格兰堂 · 二楼轴线剖切",group,u*(-.22)+v*(-.96)+Vector((0,0,1.63)),
                           data["context_anchor_corners"], (1500,1100),1.04)
    inside = perspective("照片支持的门厅视角",group,data["foyer_eye_location"],data["foyer_eye_target"],18,(1500,1000))
    walk = walker(scenes[WALK],group,data["route"],data["config"]["view_eye_height_m"])
    folder = root/"Blender原图"
    folder.mkdir(exist_ok=True)
    views = {}
    for key,name,camera in (("outside",OUTSIDE,front_orth),("foyer",OUTSIDE,inside),("cutaway",F2,cut_orth)):
        current = scenes[name]
        bpy.context.window.scene = current
        attach_camera(current,camera)
        if key == "foyer":
            current.display.shading.studio_light = "paint.sl"
            current.display.shading.show_shadows = False
        else:
            current.display.shading.studio_light = "outdoor.sl"
            current.display.shading.show_shadows = True
        bpy.context.view_layer.update()
        file = folder/f"{key}.png"
        current.render.filepath = str(file)
        bpy.ops.render.render(write_still=True)
        views[key] = {"file":file.relative_to(root).as_posix(),"scene":name,"camera":camera.name,
                      "size":list(camera["resolution_px"])}
        current.render.filepath = "//"
    attach_camera(scenes[OUTSIDE],front_orth)
    scenes[OUTSIDE].display.shading.studio_light = "outdoor.sl"
    scenes[OUTSIDE].display.shading.show_shadows = True
    attach_camera(scenes[WALK],walk)
    scenes[WALK].frame_set(1)
    bpy.context.window.scene = scenes[OUTSIDE]
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                view=area.spaces.active
                view.region_3d.view_perspective="CAMERA"
                view.overlay.show_floor=view.overlay.show_axis_x=view.overlay.show_axis_y=view.overlay.show_extras=False
                view.shading.color_type="MATERIAL"
    json_file(root/"相机与渲染.json",views)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(root/BLEND),compress=True)


def prepare_bvh(objects, names):
    vertices, faces = [], []
    for key in sorted(names):
        obj = objects[key]
        n = len(vertices)
        vertices.extend(world_vertex(obj.matrix_world,v.co) for v in obj.data.vertices)
        faces.extend([[n+i for i in f.vertices] for f in obj.data.polygons])
    return BVHTree.FromPolygons(vertices,faces)


def verify(root, data):
    bpy.ops.wm.open_mainfile(filepath=str(root/BLEND),load_ui=False)
    bpy.context.window.scene = bpy.data.scenes[OUTSIDE]
    bpy.context.view_layer.update()
    objects = {o["stable_id"]:o for o in bpy.data.scenes[OUTSIDE].objects if o.get("stable_id")}
    check(objects.keys() == {row["id"] for row in data["records"]}, "场景对象 ID 与试制数据不一致")
    errors = []
    for row in data["records"]:
        obj = objects[row["id"]]
        errors.append(max(vector_error(world_vertex(obj.matrix_world,v.co), target)
                          for v,target in zip(obj.data.vertices,row["mesh"]["vertices"],strict=True)))
        check([list(p.vertices) for p in obj.data.polygons] == row["mesh"]["faces"],"构件拓扑在保存后改变")
        check(obj["geometry_status"]==row["geometry_status"],"待核数据状态丢失")
        check(list(obj["sources"]) == row["source_ids"], "构件来源在保存后改变")
    check(objects["first-gallery"].name in bpy.data.collections["06 推定展厅"].objects,
          "推定展厅未保留独立图层")
    for name in (OUTSIDE, F2, WALK):
        scene = bpy.data.scenes[name]
        check(scene["scope_id"] == data["config"]["registered_part_id"] and scene["active_display_profile"] == "null",
              "试制空间身份或审批状态不一致")
    check(max(errors)<.001, "V01 场景中回读坐标不同")
    check(bpy.data.scenes[WALK].camera.animation_data is not None, "行走相机动画丢失")
    ground = prepare_bvh(objects,{"reference-ground","road","steps","level-two"})
    obstacle = prepare_bvh(objects,{"porch","apertures","foyer-walls","first-gallery","axis-marker","side-wall","plinths"})
    step_errors, collision = [], []
    for row in data["route"]:
        a = Vector(row["xyz"]) + Vector((0,0,.34))
        hit = ground.ray_cast(a,Vector((0,0,-1)),.60)[0]
        check(hit is not None,f"行走站点 {row['index']} 没有支撑")
        step_errors.append(abs(hit.z-row["xyz"][2]))
    for a,b in zip(data["route"],data["route"][1:]):
        for h in (.78,1.61):
            q = Vector(a["xyz"])+Vector((0,0,h))
            delta = Vector(b["xyz"])-Vector(a["xyz"])
            hit = obstacle.ray_cast(q,delta.normalized(),delta.length)[0]
            if hit is not None:
                collision.append([a["index"],b["index"],h])
    check(not collision and max(step_errors)<.003, f"试显路径穿墙或离地 {collision}/{max(step_errors)}")
    result = {"passed_visual_trial":True,"blender":bpy.app.version_string,"part_id":data["config"]["registered_part_id"],
              "mesh_count":len(objects),"tested_route_stations":len(step_errors),"wall_intersections":len(collision),
              "max_display_floor_error_m":max(step_errors),"coordinate_reopen_error_m":max(errors),
              "source_references_preserved":True,"provisional_gallery_layer_preserved":True,
              "survey_geometry_approved":False,"first_gallery_shape_confirmed":False,
              "animation_duration_s":(bpy.data.scenes[WALK].frame_end-1)/24}
    json_file(root/"Blender试制回读.json",result)
    print(json.dumps(result,ensure_ascii=False))


if __name__ == "__main__":
    mode, location = sys.argv[sys.argv.index("--")+1:]
    root = Path(location).resolve()
    {"build":build,"verify":verify}[mode](root,payload(root))
