"""Import a candidate GLB as a neutral, isolated Blender sculpture for visual checks."""

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector


def inspect(source, output, yaw):
    if output.exists():
        raise FileExistsError(output)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source))
    objects = [item for item in bpy.context.scene.objects if item.type == "MESH"]
    if not objects:
        raise ValueError("The source contains no Blender meshes")

    transforms = {item: item.matrix_world.copy() for item in objects}
    rotation = Matrix.Rotation(math.radians(yaw), 4, "Z")
    corners = [rotation @ transforms[item] @ Vector(corner) for item in objects for corner in item.bound_box]
    low = Vector(tuple(min(p[i] for p in corners) for i in range(3)))
    high = Vector(tuple(max(p[i] for p in corners) for i in range(3)))
    size = high - low
    if min(size) <= 1e-6:
        raise ValueError("Degenerate source bounds")
    floor_center = Vector(((low.x + high.x) * .5, (low.y + high.y) * .5, low.z))
    origin = Matrix.Translation(-floor_center) @ rotation

    neutral = bpy.data.materials.new("试验 · 中性白模")
    neutral.diffuse_color = (.72, .72, .72, 1.0)
    dimensions = []
    for item in objects:
        item.parent = None
        item.matrix_world = origin @ transforms[item]
        item.data.materials.clear()
        item.data.materials.append(neutral)
        item.data.polygons.foreach_set("material_index", [0] * len(item.data.polygons))
        item["evidence_state"] = "generated_test_geometry"
        item["source_kind"] = "Tripo Studio"
        data = item.data
        data.calc_loop_triangles()
        mesh = bmesh.new()
        try:
            mesh.from_mesh(data)
            boundary = [e for e in mesh.edges if e.is_boundary]
            detail = {"object": item.name, "source_vertices": len(data.vertices),
                      "source_triangles": len(data.loop_triangles), "source_boundary_edges": len(boundary),
                      "source_nonmanifold_edges": sum(not e.is_manifold for e in mesh.edges)}
            if len(boundary) == 3 and len({v for e in boundary for v in e.verts}) == 3:
                lengths = [(item.matrix_world @ e.verts[0].co - item.matrix_world @ e.verts[1].co).length
                           for e in boundary]
                detail["source_open_triangle_edge_lengths"] = lengths
            detail.update({"review_triangles": len(data.loop_triangles),
                           "review_boundary_edges": sum(e.is_boundary for e in mesh.edges),
                           "review_nonmanifold_edges": sum(not e.is_manifold for e in mesh.edges)})
            dimensions.append(detail)
        finally:
            mesh.free()

    scene = bpy.context.scene
    for item in list(scene.objects):
        if item.type != "MESH":
            bpy.data.objects.remove(item, do_unlink=True)
    scene.unit_settings.system = "METRIC"
    scene["scale_status"] = "GLB source scale, no field dimensions asserted"
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = scene.render.resolution_y = 768
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.show_shadows = True
    scene.display.render_aa = "32"
    scene.world = bpy.data.worlds.new("Preview world")
    scene.world.color = (.22, .22, .22)
    target = Vector((0, 0, size.z * .50))
    radius = size.length
    views = {"front": (0, -1, .10), "side": (1, 0, .10), "back": (0, 1, .10),
             "threequarter": (1, -1, .48), "base_oblique": (1, -1, -.34)}
    cameras = {}
    for name, axis in views.items():
        data = bpy.data.cameras.new(name)
        data.type = "ORTHO"
        data.ortho_scale = 1.09 * radius
        cameras[name] = camera = bpy.data.objects.new(name, data)
        scene.collection.objects.link(camera)
        camera.location = target + Vector(axis).normalized() * radius * 2
        camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()

    output.mkdir(parents=True)
    blend = output / "Tripo雕塑试验.blend"
    scene.camera = cameras["threequarter"]
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.wm.open_mainfile(filepath=str(blend), load_ui=False)
    scene = bpy.context.scene
    for name in views:
        scene.camera = bpy.data.objects[name]
        scene.render.filepath = str(output / (name + ".png"))
        bpy.ops.render.render(write_still=True)

    with source.open("rb") as file:
        sha = hashlib.file_digest(file, "sha256").hexdigest()
    report = {"source": source.name, "sha256": sha, "modeled_dimensions_in_imported_units": tuple(size),
              "height_status": scene["scale_status"], "yaw_deg_for_review": yaw,
              "mesh_objects": dimensions, "views": list(views)}
    (output / "网格回读.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--yaw-deg", type=float, default=0)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    inspect(args.source.resolve(), args.output.resolve(), args.yaw_deg)
