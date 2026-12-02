"""Read evaluated meshes from the saved B2 scene and render temporary 109 views."""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

FOOD = "SYSU-SC-DRAFT-PART-000279"
DORM = "SYSU-SC-DRAFT-PART-000062"
ATTRIBUTES = (
    "entity_id", "part_id", "geometry_revision", "source_record_ids", "height_evidence_ids",
    "display_height_m", "display_height_range_m", "display_height_method", "display_height_status",
    "display_approval_id", "display_base_m", "vertical_status", "grouping_status",
    "separate_preview", "osm_source_id", "sample_role",
)


def decode(item, key):
    value = item.get(key)
    if isinstance(value, str) and key in ("source_record_ids", "height_evidence_ids", "display_height_range_m"):
        return json.loads(value)
    return value


def world_vertex(matrix, co):
    # Use double precision on Blender's stored local floats and evaluated matrix.
    return [sum(matrix[r][c] * float(co[c]) for c in range(3)) + matrix[r][3] for r in range(3)]


def readback(scene):
    meshes = [item for item in scene.objects if item.type == "MESH"]
    original_visibility = {item.name: {"hide_render": item.hide_render, "hide_viewport": item.hide_get()}
                           for item in meshes}
    for item in meshes:
        item.hide_set(False)
    bpy.context.view_layer.update()
    dep = bpy.context.evaluated_depsgraph_get()
    rows = []
    for item in sorted(meshes, key=lambda o: (o.get("part_id") or "", o.name)):
        evaluated = item.evaluated_get(dep)
        mesh = evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            matrix = [list(row) for row in evaluated.matrix_world]
            rows.append({
                **{key: decode(item, key) for key in ATTRIBUTES},
                "blender_object_name": item.name, "blender_mesh_name": mesh.name,
                "collections": [g.name for g in item.users_collection],
                "original_visibility": original_visibility[item.name],
                "matrix_world": matrix, "object_scale": list(item.scale),
                "modifiers": [m.type for m in item.modifiers],
                "world_vertices": [world_vertex(matrix, v.co) for v in mesh.vertices],
                "polygons": [list(face.vertices) for face in mesh.polygons],
                "loop_triangles": [list(face.vertices) for face in mesh.loop_triangles],
                "edge_count": len(mesh.edges),
            })
        finally:
            evaluated.to_mesh_clear()
    return {
        "blender_version": bpy.app.version_string,
        "scene": scene.name,
        "scene_properties": {key: scene.get(key) for key in ("B2_state", "registry_sha256", "mesh_payload_sha256", "coordinates")},
        "unit_scale_m": scene.unit_settings.scale_length,
        "meshes": rows,
    }, meshes


def common_109(scene, rows, meshes, scratch):
    selected = {row["part_id"]: row for row in rows if row["part_id"] in (FOOD, DORM)}
    if set(selected) != {FOOD, DORM}:
        raise ValueError("Missing one of the two unchanged 109 meshes")
    points = [Vector(v) for row in selected.values() for v in row["world_vertices"]]
    target = Vector(tuple((min(p[i] for p in points) + max(p[i] for p in points)) / 2 for i in range(3)))
    projections = {"top": Vector((0, 0, 1)), "oblique": Vector((1, -1.45, 1.28)).normalized()}
    rotations = {name: Quaternion() if name == "top" else (-direction).to_track_quat("-Z", "Y")
                 for name, direction in projections.items()}
    x, y = 900, 680
    aspect = x / y
    local = [rotation.inverted() @ (v - target) for rotation in rotations.values() for v in points]
    scale = 2 * max(max(abs(v.x), abs(v.y) * aspect) for v in local) * 1.22
    camera = bpy.data.objects.new("109 诊断相机", bpy.data.cameras.new("109 诊断相机"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = scale
    camera.data.clip_end = 4000.0
    camera.rotation_mode = "QUATERNION"
    scene.render.resolution_x, scene.render.resolution_y = x, y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    views = {}
    visibility = {"food": {FOOD}, "dorm": {DORM}, "both": {FOOD, DORM}}
    for key, direction in projections.items():
        camera.location = target + direction * 300
        camera.rotation_quaternion = rotations[key]
        bpy.context.view_layer.update()
        images = {}
        for view, part_ids in visibility.items():
            for item in meshes:
                item.hide_render = item.get("part_id") not in part_ids
            filename = scratch / f"109_{key}_{view}.png"
            scene.render.filepath = str(filename)
            bpy.ops.render.render(write_still=True)
            if not filename.is_file():
                raise ValueError(f"109 render not created {filename}")
            images[view] = filename.name
        views[key] = {"camera_matrix_world": [list(row) for row in camera.matrix_world],
                      "images": images}
    return {
        "camera_target_in_original_blender_world": list(target),
        "ortho_scale_m": camera.data.ortho_scale, "resolution_px": [x, y],
        "original_part_transforms_retained": True,
        "vertical_hypothesis": "同基底试显诊断。楼栋竖向关系仍待核。",
        "views": views,
    }


if __name__ == "__main__":
    blend, output, stage = map(Path, sys.argv[sys.argv.index("--") + 1:])
    bpy.ops.wm.open_mainfile(filepath=str(blend), load_ui=False)
    scene = bpy.context.scene
    data, meshes = readback(scene)
    data["shared_coordinate_camera"] = common_109(scene, data["meshes"], meshes, stage)
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
