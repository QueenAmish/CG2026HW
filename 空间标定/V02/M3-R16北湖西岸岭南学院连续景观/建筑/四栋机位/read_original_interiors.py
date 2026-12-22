"""Read the accepted originals and render matched interior camera checks in Blender."""

from collections import defaultdict
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[2]
RENDERS = HERE / "校核"
sys.path.insert(0, str(HERE))
import interior_cameras as interior


VIEWS = {
    "000010": [
        ("I10_伍舜德图书馆东南阅览自习区", "interior", None, "L1", "L1-E01", (1330, 864),
         {"阅览家具": ["L1-E01/space_specific_contents"], "实体顶灯": ["L1/reading/ceiling_and_bulkheads/light"]}),
        ("H10_伍舜德图书馆首层前厅至中庭", "576_导览", 307, "L1", "L1-E03", (1380, 892),
         {"中庭栏板": ["L2/atrium_banister", "L3/atrium_banister"]}),
    ],
    "000011": [
        ("I11_伍沾德堂214会议室", "meeting214", None, "L2", "L2-214", (1520, 1070),
         {"会议家具": ["fit-L2-214"], "室内吊顶": ["ceiling-L2"]}),
        ("H11_伍沾德堂首层纪念铜像厅", "interior", None, "L1", None, (1530, 1070),
         {"纪念铜像": ["wu-memorial-bust"], "门厅吊顶": ["ceiling-L1"]}),
    ],
    "000037": [
        ("I37_丰盛堂A101讲学厅", "A101_hall", None, "A1", "A1-101", (1610, 1030),
         {"讲学厅座椅及会务家具": ["A1-101-fixtures"], "厅顶": ["A101-acoustic-ceiling"]}),
        ("H37_丰盛堂B座天光中庭", "B_atrium_low", None, "B1", None, (1540, 1070),
         {"跨桥与天光庭栏板": [f"B{n}-atrium-guard" for n in range(2, 8)]}),
    ],
    "000038": [
        ("I38_岭南堂302讲学厅", "lecture_302", None, "L3", "302", (1380, 920),
         {"座椅": ["room.302.seat."], "讲台及幕面": ["lecture.302.visible_fittings"]}),
        ("H38_岭南堂首层圆形中庭", "interior", None, "L1", "L1-ATRIUM", (1380, 920),
         {"圆厅立柱": ["atrium.columns"], "中庭钢琴": ["atrium.grand_piano"]}),
    ],
}


FIXTURES = {
    "I10": {"electric": ("L1/reading/ceiling_and_bulkheads/light", "L1/ceiling_hardware/light")},
    "H10": {"electric": ("L1/ceiling_hardware/light",), "daylight": ("roof/raised_ridge_skylight/",)},
    "I11": {"electric": ("lights-L2",)},
    "H11": {"electric": ("lights-L1",)},
    "I37": {"electric": ("A101-acoustic-ceiling",)},
    "H37": {"daylight": ("B-skylight",)},
    "I38": {"electric": ("lecture.302.suspended_grid/light",)},
    "H38": {"daylight": ("roof.crown.circular_glazing/skylight",)},
}
FACE_MATERIALS = {
    "electric": {"light", "fixture_light"},
    "daylight": {"glass", "glazing", "glass_matte", "sky-glass", "skylight", "curtain_clear", "curtain_glass"},
}


def digest(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def write(name, data):
    (HERE / name).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                            encoding="utf-8")


def verified_path(row):
    source = V02 / row["model_path"]
    if digest(source) != row["model_sha256"]:
        raise ValueError(f"单栋保存件指纹校验失败 {source}")
    return source


def source_lamp(obj):
    data = obj.data
    world = obj.matrix_world
    return {"name": obj.name, "purpose": "archived_preview_light", "type": data.type,
            "world_xyz_m": list(world.translation),
            "world_direction": list((world.to_3x3() @ Vector((0, 0, -1))).normalized()),
            "matrix_world": [list(r) for r in world], "energy_raw": float(data.energy),
            "color_linear": list(data.color), "size_m": getattr(data, "size", None),
            "shape": getattr(data, "shape", None), "hide_render": obj.hide_render}


def mesh_emitting_areas(obj, kind):
    mesh = obj.data
    slot_names = [m.name.split(".")[0] if m else "" for m in mesh.materials]
    slots = {i for i, name in enumerate(slot_names) if name in FACE_MATERIALS[kind]}
    if not slots:
        return None
    parents = {}

    def root(i):
        start = parents.setdefault(i, i)
        if start != i:
            parents[i] = root(start)
        return parents[i]

    for face in mesh.polygons:
        if face.material_index in slots:
            indices = list(face.vertices)
            head = root(indices[0])
            for i in indices[1:]:
                parents[root(i)] = head
    by_piece = defaultdict(list)
    for index in parents:
        by_piece[root(index)].append(tuple(obj.matrix_world @ mesh.vertices[index].co))
    if not by_piece:
        return None
    areas = []
    for coords in by_piece.values():
        values = np.asarray(coords)
        lo, hi = values.min(axis=0), values.max(axis=0)
        areas.append({"face_bounds_world_m": [lo.tolist(), hi.tolist()],
                      "face_center_world_m": ((lo + hi) * .5).tolist(),
                      "lower_plane_world_z_m": float(lo[2]), "source_vertex_count": len(coords)})
    areas.sort(key=lambda a: a["face_center_world_m"])
    key = obj.get("component_id")
    return {"component_id": key, "kind": kind, "materials": sorted({slot_names[i] for i in slots}),
            "evidence": "saved_mesh_readback", "areas": areas}


def fixture_data(part_id, views):
    objects = [o for o in bpy.data.objects if o.type == "MESH" and o.get("part_id") == part_id]
    features = {}
    assignments = {}
    for row in views:
        prefix = row["name"][:3]
        assignments[prefix] = {}
        for kind, wanted in FIXTURES[prefix].items():
            found = []
            for obj in objects:
                component = str(obj.get("component_id") or "")
                if not any(component == key or key.endswith("/") and component.startswith(key) for key in wanted):
                    continue
                if component not in features:
                    detail = mesh_emitting_areas(obj, kind)
                    if detail is None:
                        continue
                    features[component] = detail
                found.append(component)
            if not found:
                raise ValueError(f"机位 {prefix} 未找到可回读的 {kind} 实体")
            assignments[prefix][kind] = sorted(found)
    return {"fixture_components": features, "camera_fixture_components": assignments,
            "archived_preview_lights": [source_lamp(o) for o in bpy.data.objects if o.type == "LIGHT"]}


def source_pose(code, row, spec):
    name, source_camera, frame, level, room, resolution, subjects = spec
    camera = bpy.data.objects.get(source_camera)
    if camera is None or len(camera.users_scene) != 1:
        raise ValueError(f"{code} 原机位需在唯一保存场景中回读 {source_camera}")
    scene = camera.users_scene[0]
    bpy.context.window.scene = scene
    if frame is not None:
        scene.frame_set(frame)
    bpy.context.view_layer.update()
    evaluated = camera.evaluated_get(bpy.context.evaluated_depsgraph_get())
    data = evaluated.data
    slab = next(s for s in row["levels"] if s["id"] == level)
    return {"name": name, "part": code, "part_id": row["part_id"], "source_camera": source_camera,
            "source_frame": frame, "source_scene": scene.name, "source_model_path": row["model_path"],
            "source_model_sha256": row["model_sha256"], "optics": {k: getattr(data, k) for k in interior.OPTICS},
            "matrix_world": [list(r) for r in evaluated.matrix_world], "resolution": list(resolution),
            "level": level, "room_id": room, "floor_z_m": slab["floor_z_m"], "subject_prefixes": subjects}


def collect(sources):
    camera_rows, fixtures = [], {}
    for code, row in sources.items():
        bpy.ops.wm.open_mainfile(filepath=str(verified_path(row)), load_ui=False, use_scripts=False)
        poses = [source_pose(code, row, spec) for spec in VIEWS[code]]
        camera_rows.extend(poses)
        data = fixture_data(row["part_id"], poses)
        data.update({"model_path": row["model_path"], "model_sha256": row["model_sha256"],
                     "part_id": row["part_id"], "levels": row["levels"]})
        fixtures[code] = data
    write("室内机位.json", {"coordinate_system": "V01 East/North/Up metres, Blender world matrices",
                         "state": "saved_camera_readback", "views": camera_rows})
    write("室内灯位回读.json", {"positions": "Blender V01 metres using accepted saved meshes",
                           "fixture_evidence": "Saved geometry from original white models",
                           "preview_light_evidence": "Authored lights for original review imagery",
                           "parts": fixtures})


def workbench(scene, width, height):
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.image_settings.file_format = "PNG"
    scene.display.render_aa = "8"
    shade = scene.display.shading
    shade.light = "STUDIO"
    shade.studio_light = "studio.sl"
    shade.color_type = "SINGLE"
    shade.single_color = (.73, .73, .73)
    shade.show_shadows = False
    shade.show_cavity = True
    shade.cavity_type = "BOTH"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"


def check(sources):
    RENDERS.mkdir(exist_ok=True)
    review = {}
    rows = interior.catalog()
    for code, spec in sources.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        part = (spec["part_id"],)
        scene = bpy.context.scene
        scene.world = bpy.data.worlds.new("R16 室内校核背景")
        scene.world.color = (.72, .74, .76)
        with bpy.data.libraries.load(str(verified_path(spec)), link=False) as (source, target):
            if spec["collection"] not in source.collections:
                raise ValueError(f"{code} 单栋保存件缺少原 Campus_Model 建筑集合")
            target.collections = [spec["collection"]]
        scene.collection.children.link(target.collections[0])
        scene.frame_set(1)
        installed = interior.apply(scene, part)
        if any(d["created"] for d in interior.apply(scene, part)["cameras"].values()):
            raise ValueError(f"{code} 机位重复装配")
        for row in rows:
            if row["part"] != code:
                continue
            target = scene.objects[row["name"]]
            scene.camera = target
            width, height = row["resolution"]
            workbench(scene, 630, round(630 * height / width))
            scene.render.filepath = str(RENDERS / (target.name + ".png"))
            bpy.ops.render.render(write_still=True)
        readback = interior.review(scene, part)
        for name, result in readback["cameras"].items():
            image = RENDERS / (name + ".png")
            result.update({"check_image": image.relative_to(HERE).as_posix(), "image_sha256": digest(image)})
        review[code] = {"source_model_sha256": spec["model_sha256"], "application": installed, **readback}
    passed = all(row["passed"] for row in review.values())
    write("四栋室内机位校核.json", {"passed": passed, "blender_version": bpy.app.version_string,
                            "check_scope": "one accepted Campus_Model collection at a time", "parts": review})
    if not passed:
        raise ValueError("一处或多处室内机位未通过保存几何校核")


def main():
    sources = json.loads((HERE.parent / "完模输入验签.json").read_text(encoding="utf-8"))
    collect(sources)
    check(sources)


if __name__ == "__main__":
    main()
