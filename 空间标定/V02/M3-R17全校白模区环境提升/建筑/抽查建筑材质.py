"""在单栋批准后，以保存材质库进行 CPU 小尺寸抽查。"""

import argparse
from hashlib import file_digest
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
BASE = V02 / "全校高精度白模"
sys.path.insert(0, str(HERE))
from fabric17 import controls, require_release
from 应用建筑材质 import reopen_current_library
from supplement004 import MartinAxes
from supplement129 import BuildingAxes


TARGET = HERE / "材质抽查"
LIBRARY_CAMERAS = BASE / "335重制-2026-12-10" / "000288_南校园图书馆" / "views.json"
TEACHING_CAMERAS = BASE / "三栋最终白模-2026-12-03" / "白模" / "348" / "building" / "model.json"
MUSEUM_REFERENCES = BASE / "批次03" / "000271_马文辉堂（生物博物馆）"
DORM_REFERENCES = BASE / "批次24" / "000282_162栋"
YONGFANG_REFERENCES = BASE / "批次02" / "000136_永芳堂"
GYM_REFERENCES = BASE / "批次18" / "000277_新体育馆"
GYM_FRAMES = {
    "gym_bowl": ((28.8, 1.7, 16.2), (-10.2, -7.2, 13.8), 20.),
    "gym_floor_edge": ((16.25, 1.55, 9.85), (21.75, .42, 9.55), 27.),
    "gym_east_access": ((26.9, .35, 10.30), (19.8, -.55, 10.1), 23.),
    "gym_west_access": ((-26.7, .29, 10.30), (-20.4, -.30, 10.), 23.),
}
LIBRARY_FRAMES = {"entry_west", "entry_east", "scholar_west", "scholar_east", "scholar_roundels", "reading_L3"}
ORTHO_DIRECTIONS = {"north": (0, 1), "south": (0, -1), "east": (1, 0), "west": (-1, 0)}
NORTH_LAKE_FRAMES = {
    "000011": {"wuzhan_east": ((111.88, 461.32, 10.21), (98.9, 464.55, 10.48), 35, False),
               "wuzhan_214": ((82.883, 449.132, 13.8), (88.872, 449.470, 13.665), 24, True)},
    "000037": {"fengsheng_portico": ((53.9, 425.5, 11.77), (34.6, 431.4, 13.99), 32, False),
               "fengsheng_a101": ((20.570, 415.012, 11.86), (17.665, 405.444, 11.723), 23, True)},
    "000274": {"tongzhou_west": ((326., 370.7, 10.72), (334.8, 371.9, 11.03), 42, False)},
}
CLIPPED_ROOMS = {"museum_gallery", "fossil_gallery", "dorm_341", "reading_L3", "1308", "wuzhan_214", "fengsheng_a101"}
EXTERIOR_GROUP_ONLY = {"museum_front", "dorm_northwest", "yongfang_east", "wuzhan_east", "fengsheng_portico", "tongzhou_west"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def teaching_camera():
    doc = read(TEACHING_CAMERAS)
    room = next(room for room in doc["rooms"] if room["name"] == "308 多媒体教室")
    x0, y0, x1, _ = room["local_room_bounds_m"]
    mid = (x0 + x1) / 2
    floor = next(level["floor_z_m"] for level in doc["levels"] if level["id"] == "L3")
    frame = doc["reconstruction_frame"]

    def world(u, v, z):
        x, y = frame["origin_xy"]
        return Vector((x + frame["u"][0] * u + frame["v"][0] * v,
                       y + frame["u"][1] * u + frame["v"][1] * v, z))

    return world(mid - .31, y0 + 5.81, floor + 1.70), world(mid - .65, y0 + .30, floor + 1.28), 18.5, None, True


def museum_camera(kind):
    study = read(MUSEUM_REFERENCES / "新旧平面与近场证据.json")
    frozen = read(MUSEUM_REFERENCES / "campus_input.json")["frozen_plan"]["coordinates"][0]
    ox, oy = study["candidate_front_geometry"]["curve_center_xy_m"]
    dx, dy = frozen[6][0] - frozen[5][0], frozen[6][1] - frozen[5][1]
    angle = math.atan2(dy, dx)
    c, s = math.cos(angle), math.sin(angle)

    def world(p):
        x, y, z = p
        return Vector((ox + x * c - y * s, oy + x * s + y * c, z))

    views = {
        "museum_front": ((27.76, -25.6, 19.1), (3.8, -7.7, 23.10), 31, False),
        "museum_gallery": ((6.08, -6.28, 17.67), (-2.95, -7.15, 17.65), 23, True),
        "fossil_gallery": ((4.11, 8.56, 17.52), (2.27, 20.88, 17.58), 24, True),
    }
    eye, goal, lens, inside = views[kind]
    return world(eye), world(goal), lens, None, inside


def dorm_camera(kind):
    spec = read(DORM_REFERENCES / "设计定位.json")
    a = math.radians(spec["u_azimuth_ccw_from_world_east_deg"])
    c, s = math.cos(a), math.sin(a)
    x0, y0 = spec["origin_xy_m"]
    l3 = spec["levels_z_m"]["L3"]
    room = read(DORM_REFERENCES / "model.json")["physical_measures"]["reference_suite"]
    u, v = room["center_u"], room["balcony_wall_v"]
    if kind == "dorm_341":
        eye, gaze, lens, ortho, inside = (u+.08, -2.95, l3+1.56), (u-.12, v-.74, l3+1.31), 19, None, True
    else:
        eye, gaze, lens, ortho, inside = (-78., 65., 64.), (-4, 0, 31.), 25, 126., False

    def world(p):
        return Vector((x0 + c*p[0] - s*p[1], y0 + s*p[0] + c*p[1], p[2]))

    return world(eye), world(gaze), lens, ortho, inside


def yongfang_camera(kind):
    outline = read(YONGFANG_REFERENCES / "campus_input.json")["frozen_plan"]["coordinates"][0]
    center = [sum(p[i] for p in outline[1:12]) / 11. for i in range(2)]
    dx, dy = (outline[1][i] - outline[4][i] for i in range(2))
    length = math.hypot(dx, dy)
    c, s = dx / length, dy / length

    def world(p):
        return Vector((center[0] + c*p[0] - s*p[1], center[1] + s*p[0] + c*p[1], p[2]))

    if kind == "yongfang_east":
        return world((105., -1.2, 25.8)), world((0., -1.2, 25.8)), 40, 47., False
    return world((-14.8, -8.45, 21.63)), world((6.3, -8.2, 21.70)), 22, None, True


def gym_camera(kind):
    frame = read(GYM_REFERENCES / "model.json")["coordinate_detail"]

    def world(x, y, z):
        return Vector((*[frame["center_xy"][i] + x * frame["u_east"][i] + y * frame["v_north"][i] for i in range(2)], z))

    eye, target, lens = GYM_FRAMES[kind]
    return world(*eye), world(*target), lens, None, True


def exterior_camera(code, kind):
    group = bpy.data.collections[f"Exterior_{code}"]
    selected = [o for o in group.all_objects if o.type == "MESH" and
                str(o.get("role", "")).lower() in {"wall", "column", "roof", "window", "roof_tile", "trim"}]
    items = selected or [o for o in group.all_objects if o.type == "MESH"]
    coords = [obj.matrix_world @ Vector(point) for obj in items for point in obj.bound_box]
    lo, hi = (Vector([reducer(p[i] for p in coords) for i in range(3)]) for reducer in (min, max))
    origin = lo.lerp(hi, .5)
    extent = hi - lo
    if kind == "oblique":
        return origin + Vector((.83, -1.16, .67)) * max(extent), origin, 34., max(extent) * 1.24, False
    sign_x, sign_y = ORTHO_DIRECTIONS[kind]
    width = max(extent[:2])
    eye = origin + Vector((sign_x * width * 1.25, sign_y * width * 1.25, .11 * extent.z))
    return eye, origin, 34., max(extent.x if sign_x == 0 else extent.y, extent.z) * 1.13, False


def view(code, kind):
    if kind in NORTH_LAKE_FRAMES.get(code, {}):
        eye, target, lens, inside = NORTH_LAKE_FRAMES[code][kind]
        return Vector(eye), Vector(target), lens, None, inside
    if code == "000288" and kind in LIBRARY_FRAMES:
        pose = read(LIBRARY_CAMERAS)[kind]
        return Vector(pose["eye"]), Vector(pose["look"]), pose["lens"], pose.get("ortho"), pose.get("inside", False)
    if code == "000291" and kind == "1308":
        return teaching_camera()
    if code == "000277" and kind in GYM_FRAMES:
        return gym_camera(kind)
    if code == "000004" and kind == "martin_door":
        axes = MartinAxes()
        return axes.world((-.18, -9.13, 21.02)), axes.world((0.02, 1.62, 22.49)), 36., None, False
    if code == "000129" and kind in {"swasey_north", "swasey_stage"}:
        axes = BuildingAxes()
        if kind == "swasey_north":
            return axes.world((.0, 25.8, 19.20)), axes.world((.0, -1.9, 25.78)), 34., None, False
        return axes.world((.26, -9.21, 20.90)), axes.world((.31, -26.9, 21.85)), 23.5, None, True
    if code == "000271" and kind in {"museum_front", "museum_gallery", "fossil_gallery"}:
        return museum_camera(kind)
    if code == "000282" and kind in {"dorm_341", "dorm_northwest"}:
        return dorm_camera(kind)
    if code == "000136" and kind in {"yongfang_east", "yongfang_233"}:
        return yongfang_camera(kind)
    if kind == "oblique" or kind in ORTHO_DIRECTIONS:
        return exterior_camera(code, kind)
    raise ValueError(f"没有为 {code} 登记机位 {kind}")


def preview_scene(model, code, kind, names):
    proof = read(model.parent / "回读" / f"{code}.json")
    with model.open("rb") as file:
        if not proof["passed"] or file_digest(file, "sha256").hexdigest() != proof["library_sha256"]:
            raise ValueError("所查材质库与保存回读指纹不一致")
    if kind not in EXTERIOR_GROUP_ONLY and kind not in CLIPPED_ROOMS:
        return reopen_current_library(model, names)
    if kind in EXTERIOR_GROUP_ONLY:
        upper_components = []
        if kind == "yongfang_east":
            reopen_current_library(model, names)
            influence = ("roof", "ridge", "eaves", "tile", "瓦", "屋顶", "屋面", "檐")
            for obj in bpy.data.collections[names[1]].all_objects:
                role = str(obj.get("role", "")).lower()
                token = str(obj.get("component_id", "")).lower() + obj.name.lower()
                if obj.type == "MESH" and any(word in role or word in token for word in influence):
                    upper_components.append(obj.name)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        with bpy.data.libraries.load(str(model), link=False) as (_, selected):
            selected.collections = [names[0]]
            selected.objects = sorted(upper_components)
        scene.collection.children.link(selected.collections[0])
        for obj in selected.objects:
            if scene.objects.get(obj.name) is None:
                scene.collection.objects.link(obj)
        bpy.context.view_layer.update()
        return scene

    eye, target, *_ = view(code, kind)
    center = eye.lerp(target, .5)
    margin = (9.4, 10.5, 5.8) if code == "000271" else (14., 13., 5.9)

    def close(minimum, maximum):
        return all(maximum[i] > center[i] - margin[i] and minimum[i] < center[i] + margin[i] for i in range(3))

    chosen = set()
    inventory_path = HERE / "工作" / "R09小库回读" / f"{code}.json"
    if inventory_path.is_file():
        inventory = read(inventory_path)["types"]
        for group in inventory.values():
            for record in group["components"]:
                minimum, maximum = record["world_bounds_m"]
                if close(minimum, maximum):
                    chosen.add(record["object"])
    else:
        scene = reopen_current_library(model, names)
        for obj in scene.objects:
            if obj.type == "MESH":
                points = [obj.matrix_world @ Vector(pt) for pt in obj.bound_box]
                minimum = [min(p[i] for p in points) for i in range(3)]
                maximum = [max(p[i] for p in points) for i in range(3)]
                if close(minimum, maximum):
                    chosen.add(obj.name)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    with bpy.data.libraries.load(str(model), link=False) as (available, selected):
        selected.objects = sorted(chosen.intersection(available.objects))
    if len(selected.objects) < 35:
        raise ValueError(f"{code} 抽查机位的实用构件数异常")
    for obj in selected.objects:
        scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return scene


def set_view(scene, code, kind):
    eye, target, lens, ortho, inside = view(code, kind)
    data = bpy.data.cameras.new("R17 材质复核")
    data.lens = lens
    if ortho:
        data.type = "ORTHO"
        data.ortho_scale = ortho
    data.clip_start = .04
    camera = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(camera)
    camera.location = eye
    camera.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera

    if scene.world is None:
        scene.world = bpy.data.worlds.new("R17 局部材质复核天光")
    if scene.world.node_tree is None:
        scene.world.use_nodes = True
    if scene.world.node_tree.nodes.get("Background"):
        background = scene.world.node_tree.nodes["Background"]
        background.inputs["Color"].default_value = (.41, .44, .47, 1.0)
        background.inputs["Strength"].default_value = .38 if inside else .61
    if inside:
        distance = (target - eye).length
        for percent, share in ((.19, .58), (.69, .42)):
            key = bpy.data.lights.new("R17 室内柔光抽查", "AREA")
            key.energy = max(105., 29. * distance) * share
            key.shape = "DISK"
            key.size = min(5., 2.0 + .16 * distance)
            light = bpy.data.objects.new(key.name, key)
            scene.collection.objects.link(light)
            light.location = eye.lerp(target, percent) + Vector((0., 0., .76))
            look = eye.lerp(target, min(1.0, percent + .2)) - Vector((0., 0., .3))
            light.rotation_euler = (look - light.location).to_track_quat("-Z", "Y").to_euler()
        if kind == "museum_gallery":
            accent = bpy.data.lights.new("R17 标本上方抽查照明", "AREA")
            accent.energy = 183.
            accent.color = (1., .92, .8)
            accent.shape = "DISK"
            accent.size = 3.3
            lamp = bpy.data.objects.new(accent.name, accent)
            scene.collection.objects.link(lamp)
            lamp.location = eye.lerp(target, .79) + Vector((0., 0., 2.02))
            lamp.rotation_euler = (target - lamp.location).to_track_quat("-Z", "Y").to_euler()
        if code == "000277":
            center = target if kind == "gym_bowl" else Vector((422.06858976, 450.7363509, 13.8))
            for x, y in ((-14., -9.), (-14., 18.), (11., -9.), (11., 18.)):
                panel = bpy.data.lights.new("R17 主馆漫射复核灯", "AREA")
                panel.energy = 4400.
                panel.shape = "DISK"
                panel.size = 11.
                lamp = bpy.data.objects.new(panel.name, panel)
                scene.collection.objects.link(lamp)
                lamp.location = center + Vector((x, y, 10.))
    else:
        key = bpy.data.lights.new("R17 建筑漫射日光", "SUN")
        key.energy = 2.1
        key.angle = .14
        light = bpy.data.objects.new(key.name, key)
        scene.collection.objects.link(light)
        source = (eye - target).normalized() + Vector((.07, -.28, .86)) if kind == "yongfang_east" else Vector(
            (.72, -.17, .68) if kind == "wuzhan_east" else (-.74, -.29, .59))
        light.rotation_euler = (-source).to_track_quat("-Z", "Y").to_euler()

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    compact = code in {"000136", "000271", "000277", "000282", "000288", "000291"} or code in NORTH_LAKE_FRAMES
    scene.cycles.samples = 7 if compact else 9
    scene.cycles.use_denoising = True
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = False
    scene.cycles.max_bounces = 6
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.resolution_x = 680 if kind == "wuzhan_east" else (800 if compact else 900)
    scene.render.resolution_y = 470 if kind == "wuzhan_east" else (605 if compact else 660)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    return {"eye": list(eye), "target": list(target), "lens": lens, "ortho": ortho, "inside": inside}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("code", choices=tuple(controls()))
    parser.add_argument("views", nargs="+")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    require_release(args.code)
    selected = controls()[args.code]
    model = HERE / "材质库" / (args.code + ".blend")
    path = TARGET / args.code
    path.mkdir(parents=True, exist_ok=True)
    record = path / "机位记录.json"
    cameras = read(record) if record.is_file() else {}
    proof = read(model.parent / "回读" / f"{args.code}.json")
    for kind in args.views:
        scene = preview_scene(model, args.code, kind, selected["building_collection_names"])
        frame = set_view(scene, args.code, kind)
        output = path / (kind + ".png")
        scene.render.filepath = str(output)
        bpy.ops.render.render(write_still=True)
        with output.open("rb") as file:
            frame["preview_sha256"] = file_digest(file, "sha256").hexdigest()
        frame["source_material_library_sha256"] = proof["library_sha256"]
        cameras[kind] = frame
        record.write_text(json.dumps(cameras, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
