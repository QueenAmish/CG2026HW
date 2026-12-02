"""Blender-only stage. Receives typed mesh payloads and never writes GIS files."""

import hashlib
import json
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

PROPERTIES = (
    "entity_id", "part_id", "geometry_revision", "source_record_ids", "height_evidence_ids",
    "display_height_m", "display_height_range_m", "display_height_method", "display_height_status",
    "display_approval_id", "display_base_m", "vertical_status", "grouping_status", "separate_preview",
    "osm_source_id", "sample_role",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def collection(name, parent):
    layer = bpy.data.collections.new(name)
    parent.children.link(layer)
    return layer


def property_value(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")) if isinstance(value, list) else value


def add_objects(scene, payload):
    for item in list(bpy.data.objects):
        bpy.data.objects.remove(item, do_unlink=True)
    for material in list(bpy.data.materials):
        if material.users == 0:
            bpy.data.materials.remove(material)
    prefix = "B2 高度已审试制" if payload["state"] == "human_approved_display_plan" else "B2 待审体量预览"
    root = collection(prefix, scene.collection)
    cameras = collection("预览相机", scene.collection)
    groups, materials, building_objects = {}, {}, {}
    for row in payload["objects"]:
        key = row["entity_id"]
        if key not in groups:
            groups[key] = collection(f"{row['name']}  {key}", root)
        parent = groups[key]
        if row["grouping_status"] == "provisional":
            suffix = "独立核查部件" if row["separate_preview"] else "默认试看片段"
            parent = collection(f"{suffix}  {row['part_id']}", parent)
        geometry = bpy.data.meshes.new(f"Geometry {row['part_id']}")
        geometry.from_pydata(row["vertices"], row["edges"], row["faces"])
        geometry.update(calc_edges=True)
        require(not geometry.validate(verbose=False), f"Blender 修正了原始 Mesh {row['part_id']}")
        item = bpy.data.objects.new(f"{row['name']}  {row['part_id']}", geometry)
        parent.objects.link(item)
        item.location = row["location"]
        for name in PROPERTIES:
            if row[name] is not None:
                item[name] = property_value(row[name])
        item.hide_render = row["separate_preview"]
        item.hide_set(row["separate_preview"])
        method = row["display_height_method"]
        if method not in materials:
            mat = bpy.data.materials.new(method)
            mat.diffuse_color = payload["render"]["colors"].get(method, (0.53, 0.59, 0.62, 1))
            materials[method] = mat
        item.data.materials.append(materials[method])
        building_objects[row["part_id"]] = item
    scene["B2_state"] = payload["state"]
    scene["registry_sha256"] = payload["registry_sha256"]
    scene["mesh_payload_sha256"] = payload["mesh_payload_sha256"]
    scene["coordinates"] = "V01 local E/N in meters; Z is a display base"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    return building_objects, cameras


def configure_render(scene, options):
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.resolution_x = options["tile_width_px"]
    scene.render.resolution_y = options["tile_height_px"]
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    style = scene.display.shading
    style.light = "STUDIO"
    style.color_type = "MATERIAL"
    style.show_shadows = True
    style.show_cavity = True
    style.cavity_type = "BOTH"
    style.background_type = "WORLD"
    if scene.world is None:
        scene.world = bpy.data.worlds.new("B2 背景")
    scene.world.color = (.89, .91, .93)


def world_points(rows):
    return [Vector(row["location"]) + Vector(p) for row in rows for p in row["vertices"]]


def camera_setup(camera, points, direction, options):
    center = sum(points, Vector()) / len(points)
    forward = Vector(direction).normalized()
    rotation = Quaternion() if direction == (0, 0, 1) else (-forward).to_track_quat("-Z", "Y")
    local = [rotation.inverted() @ (v - center) for v in points]
    x0, x1 = min(v.x for v in local), max(v.x for v in local)
    y0, y1 = min(v.y for v in local), max(v.y for v in local)
    center += rotation @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
    distance = max(25, max((vec - center).length for vec in points) * 3)
    camera.location = center + forward * distance
    camera.rotation_mode = "QUATERNION"
    camera.rotation_quaternion = rotation
    camera.data.type = "ORTHO"
    camera.data.clip_end = 12000.0
    aspect = options["tile_width_px"] / options["tile_height_px"]
    camera.data.ortho_scale = max(x1 - x0, (y1 - y0) * aspect, 1) * options["pad_scale"]
    return center


def set_starting_view(camera, center):
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.region_3d.view_rotation = camera.rotation_quaternion
            space.region_3d.view_location = center
            space.region_3d.view_distance = camera.data.ortho_scale * 1.25
            space.region_3d.view_perspective = "ORTHO"
            space.overlay.show_floor = False
            space.overlay.show_axis_x = False
            space.overlay.show_axis_y = False
            space.shading.color_type = "MATERIAL"


def build(payload, output, render):
    scene = bpy.context.scene
    scene.name = "B2 建筑样本"
    items, cameras = add_objects(scene, payload)
    options = payload["render"]
    configure_render(scene, options)
    camera_data = bpy.data.cameras.new("样本正交相机")
    camera = bpy.data.objects.new("样本正交相机", camera_data)
    cameras.objects.link(camera)
    scene.camera = camera
    oblique = tuple(options["ortho_oblique_direction"])
    if render:
        tiles = output / "view_tiles"
        tiles.mkdir(exist_ok=True)
        info = {}
        for row in payload["objects"]:
            part = row["part_id"]
            if part not in payload["case_parts"]:
                continue
            for key, item in items.items():
                item.hide_render = key != part
            info[part] = {}
            for projection, direction in (("top", (0, 0, 1)), ("oblique", oblique)):
                camera_setup(camera, world_points([row]), direction, options)
                path = tiles / f"{part}_{projection}.png"
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
                require(path.is_file(), f"Blender 渲染未写出 {path}")
                info[part][projection] = {"image": path.relative_to(output).as_posix(),
                                          "ortho_scale_m": camera.data.ortho_scale}
        (output / "view_tiles.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    for row in payload["objects"]:
        items[row["part_id"]].hide_render = row["separate_preview"]
    center = camera_setup(camera, world_points(payload["objects"]), oblique, options)
    set_starting_view(camera, center)
    scene.render.filepath = "//"
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "B2_建筑样本.blend"), compress=True)


def verify(payload, output):
    bpy.ops.wm.open_mainfile(filepath=str(output / "B2_建筑样本.blend"), load_ui=False)
    bpy.context.view_layer.update()
    objs = [o for o in bpy.data.objects if o.type == "MESH"]
    by_part = {o.get("part_id"): o for o in objs}
    require(len(by_part) == len(objs) == len(payload["objects"]), "Blender 回读 Mesh 部件数量或唯一性异常")
    logical_data, results = [], []
    for row in payload["objects"]:
        item = by_part[row["part_id"]]
        mesh = item.data
        for name in PROPERTIES:
            expect = property_value(row[name]) if row[name] is not None else None
            require(item.get(name) == expect, f"回读属性不符 {row['part_id']} {name}")
        faces = [list(face.vertices) for face in mesh.polygons]
        require(faces == row["faces"], f"回读面绕向或连接改变 {row['part_id']}")
        require((len(mesh.vertices), len(mesh.edges), len(mesh.polygons)) ==
                tuple(row["qa"][k] for k in ("verts", "edges", "faces")), "回读拓扑数量不一致")
        world = [item.matrix_world @ v.co for v in mesh.vertices]
        # Compare on the original host double coordinates, not a float32 mathutils Vector.
        expected_double = [[a + b for a, b in zip(row["location"], p, strict=True)] for p in row["vertices"]]
        error = max(max(abs(float(p[i]) - target[i]) for i in range(3))
                    for p, target in zip(world, expected_double, strict=True))
        require(error <= payload["tolerance_m"], f"回读世界坐标超限 {row['part_id']}")
        require(item.hide_render == row["separate_preview"], f"独立核查部件默认可见性异常 {row['part_id']}")
        require(item.hide_get() == row["separate_preview"], f"独立核查部件视口隔离异常 {row['part_id']}")
        logical_data.append({"part_id": row["part_id"], "vertices": [[round(float(p[i]), 6) for i in range(3)] for p in world],
                             "faces": faces})
        results.append({k: row[k] for k in ("entity_id", "part_id", "name", "osm_source_id", "geometry_revision",
                                             "display_height_m", "display_height_method", "vertical_status",
                                             "separate_preview", "sample_role", "qa")} | {"blender_max_axis_error_m": error})
    checksum = hashlib.sha256(json.dumps(logical_data, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    receipt = {"status": "passed", "blender": bpy.app.version_string, "objects": results,
               "mesh_payload_sha256": payload["mesh_payload_sha256"], "readback_geometry_sha256": checksum,
               "max_axis_error_m": max(r["blender_max_axis_error_m"] for r in results)}
    (output / "blender_readback.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    mode, path, out, render_mode = sys.argv[sys.argv.index("--") + 1:]
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if mode == "build":
        build(payload, Path(out), render_mode == "render")
    elif mode == "verify":
        verify(payload, Path(out))
    else:
        raise ValueError(mode)
