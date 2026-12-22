"""Reopen or append the tree collection and independently check roots and shoots."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_trees import R09_GRID
from surface import Ground, load_court


DOWN = Vector((0, 0, -1))
EAST = Vector((1, 0, 0))


def world_bvh(tris):
    vertices = tris.reshape(-1, 3)
    polys = np.arange(len(vertices)).reshape(-1, 3)
    return BVHTree.FromPolygons(vertices.tolist(), polys.tolist(), all_triangles=True)


def include_box(bound, point):
    for axis in range(3):
        bound[0][axis] = min(bound[0][axis], point[axis])
        bound[1][axis] = max(bound[1][axis], point[axis])


def read_pavilion(path, collection, object_token):
    with bpy.data.libraries.load(str(path.resolve()), link=False) as (library, loaded):
        if collection not in library.collections:
            raise ValueError(f"No pavilion collection named {collection!r}")
        loaded.collections = [collection]
    shell = loaded.collections[0]
    bpy.context.scene.collection.children.link(shell)
    bpy.context.view_layer.update()
    vertices = []
    triangles = []
    for obj in shell.all_objects:
        if obj.type != "MESH" or (object_token not in obj.name and object_token != obj.get("component_id")):
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in mesh.vertices)
        triangles.extend([offset + i for i in poly.vertices] for poly in mesh.loop_triangles)
    if not triangles:
        raise ValueError(f"No pavilion meshes matched {object_token!r}")
    return BVHTree.FromPolygons(vertices, triangles, all_triangles=True)


def verify(args):
    scene = bpy.context.scene
    if args.append is not None:
        with bpy.data.libraries.load(str(args.append.resolve()), link=False) as (library, loaded):
            if "R10_Trees" not in library.collections:
                raise AssertionError("R10_Trees is missing")
            loaded.collections = ["R10_Trees"]
        scene.collection.children.link(loaded.collections[0])
    source_path = args.append or Path(bpy.data.filepath)
    root = bpy.data.collections["R10_Trees"]
    placement = json.loads(args.plan.read_text(encoding="utf-8"))
    plants = {p["id"]: p for p in placement["plants"]}
    nodes = list(root.all_objects)
    anchors = {obj["id"]: obj for obj in nodes if obj.type == "EMPTY"}
    actual_parts = defaultdict(dict)
    totals = Counter()
    bounds = {}
    for plant in anchors:
        bounds[plant] = [[float("inf")] * 3, [-float("inf")] * 3]
    for obj in nodes:
        if obj.type == "MESH":
            plant = obj.parent["id"]
            actual_parts[plant][obj["component_id"].rsplit("-", 1)[1]] = obj
    ground = Ground.load(R09_GRID, placement["bounds_xyxy_m"])
    court, _ = load_court(HERE / "court_support.json")
    terrain = world_bvh(ground.tris)
    court_mesh = world_bvh(court.tris)
    pavilion = (read_pavilion(args.pavilion, args.pavilion_collection, args.pavilion_object_token)
                if args.pavilion else None)
    bpy.context.view_layer.update()
    visual = Counter()
    shoot_sources = set()
    for entry in bpy.context.evaluated_depsgraph_get().object_instances:
        obj = entry.object.original
        if entry.is_instance:
            parent = entry.parent.original if entry.parent is not None else None
            if parent is None or parent.parent is None or parent.parent.name not in anchors:
                continue
            id_ = parent.parent["id"]
            visual[id_] += 1
            shoot_sources.add(obj.name)
        elif obj.parent is not None and obj.parent.name in anchors:
            id_ = obj.parent["id"]
            if obj.modifiers:
                totals["point_cloud_editable_objects"] += 1
                continue
        else:
            continue
        for corner in entry.object.bound_box:
            include_box(bounds[id_], entry.matrix_world @ Vector(corner))
    details = []
    failures = []
    for plant, anchor in anchors.items():
        row = plants[plant]
        reserved_xyz = row["xy_z_m"]
        z = anchor.matrix_world.translation.z
        origin = anchor.matrix_world.translation.copy()
        origin.z = 70.0
        expected = row["support"]["z_display_m"]
        runtime_source = row["support"]["kind"]
        gravity = None
        if runtime_source == "R09_surface":
            gravity = terrain.ray_cast(origin, DOWN, 150)[0]
        elif runtime_source == "R09_court_bed":
            gravity = court_mesh.ray_cast(origin, DOWN, 150)[0]
        elif pavilion is not None:
            gravity = pavilion.ray_cast(origin, DOWN, 150)[0]
        assigned_delta = abs(z - expected)
        ray_delta = abs(gravity.z - z) if gravity is not None else None
        if ray_delta is None and runtime_source != "R10_pavilion":
            failures.append((plant, "support_ray_missed"))
        if assigned_delta > .0001 or (ray_delta is not None and ray_delta > .03):
            failures.append((plant, "support height mismatch", assigned_delta, ray_delta))
        wood = actual_parts[plant]["wood"]
        r = max(.13, row["dbh_m"])
        a = wood.ray_cast(Vector((-3 * r, 0, 0)), EAST, distance=6 * r)
        b = wood.ray_cast(Vector((3 * r, 0, 0)), -EAST, distance=6 * r)
        footprint_hit = a[0] and b[0] and a[1].x < 0 < b[1].x
        if not footprint_hit or min(v.co.z for v in wood.data.vertices) >= -.04:
            failures.append((plant, "no embedded editable trunk"))
        native_fronds = len(actual_parts[plant]["fronds"].data.polygons) if "fronds" in actual_parts[plant] else None
        if native_fronds is None:
            planned_shoots = len(actual_parts[plant]["shoots"].data.vertices)
            if visual[plant] != planned_shoots:
                failures.append((plant, "shoot instances wrong count", planned_shoots, visual[plant]))
        if not np.isfinite(bounds[plant]).all():
            failures.append((plant, "plant bounding box missing"))
        else:
            totals["editable_trunk_meshes"] += 1
            totals["woody_faces"] += len(wood.data.polygons)
            totals["actual_shoot_instances"] += visual[plant]
            totals["editable_palm_faces"] += native_fronds or 0
        details.append({
            "id": plant, "xy_z_m": reserved_xyz, "support": runtime_source, "saved_anchor_delta_m": assigned_delta,
            "independent_surface_ray_delta_m": ray_delta, "wood_crosses_support_plane": bool(footprint_hit),
            "saved_bounds_m": [[round(v, 4) for v in lower] for lower in bounds[plant]],
            "actual_shoot_instances": visual[plant], "frond_faces": native_fronds,
        })
    if len(anchors) != len(plants) and not args.subset:
        failures.append(("plant_count", len(anchors), len(plants)))
    component_ids = [obj["component_id"] for obj in nodes if obj.type == "MESH"]
    if len(set(component_ids)) != len(component_ids):
        failures.append(("non_unique_component_ids",))
    sources_showing = [obj.name for obj in scene.objects if obj.name in shoot_sources]
    dependent = set(nodes) | {root} | set(root.children_recursive)
    dependent.update(bpy.data.objects[name] for name in shoot_sources)
    dependent.update(obj.data for obj in list(dependent) if isinstance(obj, bpy.types.Object) and obj.data is not None)
    dependent.update(mod.node_group for obj in nodes for mod in obj.modifiers if mod.type == "NODES")
    dependent.update(obj for obj in bpy.data.collections if "edit shoot meshes" in obj.name)
    materials = set(mat for obj in nodes if obj.type == "MESH" for mat in obj.data.materials)
    materials.update(mat for name in shoot_sources for mat in bpy.data.objects[name].data.materials)
    dependent.update(materials)
    linked = sorted({item.library.filepath for item in dependent if item.library is not None})
    external_images = [i.filepath for i in bpy.data.images if i.source == "FILE" and i.filepath and not i.packed_file]
    if sources_showing or linked or external_images:
        failures.append(("dependencies", sources_showing, linked, external_images))
    if not any(n.type == "BSDF_TRANSLUCENT" for m in materials for n in m.node_tree.nodes):
        failures.append(("no leaf scattering shader",))
    if not any(n.type == "BUMP" for m in materials for n in m.node_tree.nodes):
        failures.append(("no bark relief shader",))
    result = {
        "source": source_path.name, "sha256": sha256(source_path.read_bytes()).hexdigest(),
        "method": "append local library and read evaluated meshes" if args.append else "reopen saved library",
        "totals": dict(totals), "plant_count": len(anchors), "shoot_prototype_meshes": len(shoot_sources),
        "material_count": len(materials), "visible_template_objects": sources_showing, "external_blender_libraries": linked,
        "append_origin_registry": [Path(lib.filepath).name for lib in bpy.data.libraries],
        "external_texture_images": external_images,
        "independently_rayed_supports": len([d for d in details if d["independent_surface_ray_delta_m"] is not None]),
        "max_independent_surface_delta_m": max(d["independent_surface_ray_delta_m"] or 0 for d in details),
        "unrayed_pavilion_planters": len([d for d in details if d["independent_surface_ray_delta_m"] is None]),
        "failed": failures, "plants": details,
    }
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print({k: v for k, v in result.items() if k != "plants"})
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=HERE / "placement.json")
    parser.add_argument("--append", type=Path)
    parser.add_argument("--subset", action="store_true")
    parser.add_argument("--pavilion", type=Path)
    parser.add_argument("--pavilion-collection", default="R10_Garden")
    parser.add_argument("--pavilion-object-token", default="R10.GARDEN.pavilion.planter.soil")
    parser.add_argument("--output", type=Path, default=HERE / "mesh_review.json")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    verify(args)
