"""Reopen the grass library, check its instances and roots, and take matched R10 views."""

import argparse
from collections import Counter
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_groundcover import Context, GROUND_ID, MOTHER, POINTS, SOIL_CODES, STATS, digest, read, write
from seat_groundcover import seat_groundcover


ASSET = HERE / "grass.blend"
RENDER_KEYS = ("09_湖边林荫", "02_亭台与湖岸", "06_同舟轩西廊", "17_松园路")


def read_points(obj):
    size = len(obj.data.vertices)
    coords = np.empty(size * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", coords)
    out = {"xyz_m": coords.reshape(-1, 3)}
    for key, dtype, alias in (("gc_variant", np.int32, "variant"), ("gc_saved_face", np.int32, "saved_face"),
                              ("gc_surface_code", np.int32, "ground_code"), ("gc_root_embed_m", np.float32, "embed"),
                              ("gc_keep", bool, "keep")):
        array = np.empty(size, dtype=dtype)
        obj.data.attributes[key].data.foreach_get("value", array)
        out[alias] = array
    return out


def closed_model(obj):
    refs = np.empty(len(obj.data.loops), dtype=np.int32)
    obj.data.loops.foreach_get("edge_index", refs)
    counts = np.bincount(refs, minlength=len(obj.data.edges))
    return bool(np.all(counts == 2))


def standalone(manifest):
    bpy.ops.wm.open_mainfile(filepath=str(ASSET), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    top = [c.name for c in scene.collection.children]
    collection = bpy.data.collections[manifest["collection"]]
    data = {obj["component_id"]: read_points(obj) for obj in collection.objects}
    prototypes = [obj for obj in bpy.data.objects if str(obj.get("component_id", "")).startswith("R10.GC.")]
    rule = all(closed_model(o) and o.get("actual_blades", 0) in range(4, 9) for o in prototypes)
    evaluated = Counter()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for row in depsgraph.object_instances:
        if row.is_instance and row.parent:
            k = row.parent.get("component_id", "")
            if k.startswith("R10.COVER."):
                evaluated[k] += 1
    per_part = [{"component_id": key, "count": len(item["xyz_m"]), "evaluated_gn_instances": int(evaluated[key])}
                for key, item in data.items()]
    with np.load(POINTS) as file:
        for row in manifest["point_components"]:
            item = data[row["component_id"]]
            for key in ("xyz_m", "variant", "saved_face", "ground_code"):
                if not np.array_equal(item[key], file[row["archive_prefix"] + "_" + key]):
                    raise RuntimeError(f"Saved point archive disagrees at {row['component_id']}/{key}")
    external = [item.name for item in [*bpy.data.collections, *bpy.data.objects, *bpy.data.meshes,
                                      *bpy.data.node_groups, *bpy.data.materials] if item.library is not None]
    unbundled_texture = [i.filepath for i in bpy.data.images if i.source == "FILE" and i.packed_file is None]
    ok = (top == ["R10_Groundcover"] and rule and not external and not unbundled_texture and
          len(prototypes) == sum(len(v) for v in manifest["prototypes"].values()) and
          all(k["count"] == k["evaluated_gn_instances"] for k in per_part) and sum(evaluated.values()) == manifest["count"])
    return data, {"passed": ok, "top_collections": top, "closed_prototypes": len(prototypes), "parts": per_part,
                  "actual_gn_instances": sum(evaluated.values()), "local_only_external_assets": external, "unbundled_texture_paths": unbundled_texture}


def source_checks(ctx, item_data, manifest):
    specs = {d["component_id"]: d for d in manifest["point_components"]}
    failures = []
    counts = Counter()
    max_root_delta, embed_range = 0., [1., -1.]
    with np.load(POINTS) as table:
        for cid, item in item_data.items():
            zone = specs[cid]["zone"]
            named = specs[cid]["archive_prefix"]
            radii = table[named + "_clear_radius_m"]
            for i, (x, y, z) in enumerate(item["xyz_m"]):
                x, y, z = float(x), float(y), float(z)
                support = ctx.surface(x, y)
                counts["roots_rayed"] += 1
                if support is None:
                    failures.append({"id": cid, "index": i, "reason": "ground miss"})
                    continue
                height, nz, face, code = support
                gap = height - z
                error = abs(gap - item["embed"][i])
                max_root_delta = max(max_root_delta, float(error))
                embed_range[0] = min(embed_range[0], gap)
                embed_range[1] = max(embed_range[1], gap)
                if error > .002 or gap < .0045 or gap > .012 or code not in SOIL_CODES or nz < .57:
                    failures.append({"id": cid, "index": i, "reason": "support mismatched", "surface": code, "embed_m": gap})
                if i % 9 == 0:
                    counts["radial_keepout_checks"] += 1
                    water = zone in {"north", "pavilion", "south", "wet_joint"} and code in {142,143,0,31}
                    if not ctx.can_root(x, y, support, float(radii[i]), water):
                        failures.append({"id": cid, "index": i, "reason": "radial clearance"})
    return {"passed": not failures and ctx.ground_fingerprint == manifest["ground_geometry_sha256"],
            "ground_geometry_sha256": ctx.ground_fingerprint, **counts,
            "worst_designed_root_offset_error_m": max_root_delta, "ground_embed_range_m": embed_range, "failed": failures}


def append_grass(scene):
    with bpy.data.libraries.load(str(ASSET), link=False) as (source, loaded):
        if "R10_Groundcover" not in source.collections:
            raise RuntimeError("The R10 groundcover top collection is missing")
        loaded.collections = ["R10_Groundcover"]
    group = loaded.collections[0]
    scene.collection.children.link(group)
    bpy.context.view_layer.update()
    diagnostics = {"collection": group.name, "root_object_count": len(group.objects),
                   "local_root_objects": sum(obj.library is None and obj.data.library is None for obj in group.objects)}
    return diagnostics


def render_tests(scene, width, samples, keys, label):
    scene.render.engine = "CYCLES"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.adaptive_threshold = .090
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * .625)
    scene.render.resolution_percentage = 100
    folder = HERE / label
    folder.mkdir(exist_ok=True)
    results = []
    for name in keys:
        scene.camera = scene.objects[name]
        path = folder / f"{name}.png"
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        results.append({"view": name, "path": path.relative_to(HERE).as_posix(), "sha256": digest(path),
                        "width": width, "cycles_cpu_threads": 3, "samples": samples})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=MOTHER)
    parser.add_argument("--render", nargs="*", choices=RENDER_KEYS)
    parser.add_argument("--width", type=int, default=840)
    parser.add_argument("--samples", type=int, default=14)
    parser.add_argument("--label", default="预览")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    manifest = read(STATS)
    if manifest["sha256"] != digest(ASSET) or manifest["root_archive_sha256"] != digest(POINTS):
        raise ValueError("草被模型或逐点索引已偏离记录。")
    point_data, library = standalone(manifest)
    source_digest = digest(args.source)
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    context = Context(scene)
    roots = source_checks(context, point_data, manifest)
    handoff = append_grass(scene)
    ground = next(o for o in scene.objects if o.get("component_id") == GROUND_ID)
    seat_test = seat_groundcover(ground, scene)
    agrees = all(row["excluded_roots_on_invalid_final_surface"] == 0 and row["moved_roots"] == 0 for row in seat_test)
    result = {"passed": library["passed"] and roots["passed"] and agrees and source_digest == manifest["source_scene_sha256"],
              "garden_asset_sha256": manifest["sha256"], "standalone": library, "root_readback": roots, "scene_append": handoff,
              "seating_on_unchanged_ground": seat_test, "sample_scene_sha256": source_digest,
              "sample_readonly_verified": source_digest == digest(args.source)}
    output = HERE / "保存版草被复核.json"
    if output.exists() and args.render is None:
        old = read(output)
        if old.get("garden_asset_sha256") == result["garden_asset_sha256"]:
            result.update({key: old[key] for key in ("cycles",) if key in old})
    write(output, result)
    print("Grass review", result["passed"], library["actual_gn_instances"], roots["roots_rayed"],
          len(roots["failed"]), "footprint", roots["radial_keepout_checks"], flush=True)
    if not result["passed"]:
        print(roots["failed"][:15], flush=True)
        raise RuntimeError("Read 保存版草被复核.json for groundcover mismatches")
    if args.render is not None:
        result["cycles"] = render_tests(scene, args.width, args.samples, args.render or list(RENDER_KEYS), args.label)
        result["sample_readonly_verified"] = source_digest == digest(args.source)
        write(output, result)


if __name__ == "__main__":
    main()
