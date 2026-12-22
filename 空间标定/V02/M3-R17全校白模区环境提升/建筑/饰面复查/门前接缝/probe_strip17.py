"""Read the actual packed components visible at two diagnostic camera strips."""

import argparse
from bisect import bisect_right
import gzip
from hashlib import file_digest
import json
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[2]
sys.path.insert(0, str(STAGE))
from inspect_area17 import camera, shotlist
from director17 import CACHE, LAND, RUNTIME


CASES = {
    "D06": {"code": "000283", "xs": [49, 93, 146, 193, 232, 276, 304, 350, 381, 415, 465, 492, 535, 592, 658, 691],
            "y": list(range(365, 393, 2)), "bounds": (635., 303., 685., 334.),
            "controls": r"L1-S-(?:PORCH|ENTRY|FACADE)|SOUTH.*(?:RAMP|APR|ENTRY|PORCH|WALK)|GROUND|L1-FLOOR|B1-FLOOR|L1-SLAB"},
    "L02": {"code": "000291", "xs": [326, 361, 392, 422, 464, 485, 543, 562, 585, 614, 644, 666, 694],
            "y": list(range(201, 283, 3)), "bounds": (116., 211., 178., 272.),
            "controls": r"west.*(?:portico|forecourt|entry|gate|stair|floor|footing|landing|apron)|L2.*slab|L2.*deck"},
}
PLANAR_COMPONENTS = {
    "D06": {"L1-S-PORCH-DECK", "161-SOUTH-PORCH-APRON", "L1-S-ENTRY-FRAME"},
    "L02": {"west_gate_stone_risers_and_bearing_landing", "L2_west_portico_bearing_slab",
            "west_shallow_portico_deep_footing_deck", "west_open_rectangular_portico_colonnade"},
}


def read(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            return json.load(stream)
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def scoped_bounds(bounds, box):
    if not bounds:
        return False
    low, high = bounds
    return (low[0] <= box[2] and high[0] >= box[0] and low[1] <= box[3] and high[1] >= box[1])


def append(scene, path, names):
    with bpy.data.libraries.load(str(path), link=False) as (available, selected):
        chosen = sorted(set(available.objects) & names)
        selected.objects = chosen
    for obj in selected.objects:
        if obj is not None:
            scene.collection.objects.link(obj)
    return [o for o in selected.objects if o is not None]


def ray_at(scene, cam, x, y, width, height):
    frame = cam.data.view_frame(scene=scene)
    x0, x1 = min(p.x for p in frame), max(p.x for p in frame)
    y0, y1 = min(p.y for p in frame), max(p.y for p in frame)
    plane = Vector((x0+(x+.5)/width*(x1-x0), y1-(y+.5)/height*(y1-y0), frame[0].z))
    return cam.matrix_world.translation.copy(), (cam.matrix_world.to_3x3() @ plane).normalized()


def vector(v):
    return [round(float(x), 6) for x in v]


def material_record(obj, index):
    poly = obj.data.polygons[index]
    slot = poly.material_index
    m = obj.material_slots[slot].material if slot < len(obj.material_slots) else None
    values = {"slot": int(slot), "name": m.name if m else None}
    if m:
        values["display_rgba"] = vector(m.diffuse_color)
        if m.node_tree:
            out = next((n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
            if out and out.inputs["Surface"].is_linked:
                surface = out.inputs["Surface"].links[0].from_node
                if surface.type == "BSDF_PRINCIPLED":
                    color = surface.inputs["Base Color"]
                    values["linked"] = color.is_linked
                    if color.is_linked:
                        node = color.links[0].from_node
                        source = node.inputs.get("Source Color")
                        values["source_color"] = vector(source.default_value) if source and not source.is_linked else None
                    else:
                        values["source_color"] = vector(color.default_value)
                    values["transmission"] = round(surface.inputs["Transmission Weight"].default_value, 6)
    return values


def trace(scene, graph, owner, orig, direction, count=6):
    base = orig.copy()
    results = []
    for _ in range(count):
        hit, p, normal, face, obj, _ = scene.ray_cast(graph, orig, direction, distance=84.)
        if not hit:
            break
        name = obj.name
        cid, role = owner(name, face) if name.startswith("R17_") else (None, None)
        results.append({"cid": cid or str(obj.get("component_id") or obj.get("feature_id") or name), "role": role,
                        "object": name, "face": face, "location": vector(p), "normal": vector(normal),
                        "ray_distance": round(float((p-base).length), 5), "material": material_record(obj, face)})
        orig = p + direction * .001
    return results


def capture(key):
    setup = CASES[key]
    code = setup["code"]
    out = HERE / "回读"
    out.mkdir(exist_ok=True)
    baseline = read(STAGE / "预览/片区站位" / f"{key}_初检.json")
    issued = read(RUNTIME / (baseline["group"] + ".json"))
    path = CACHE / (code + ".blend")
    cache_sha = sha(path)
    if issued["inputs"][code] != cache_sha:
        raise ValueError(f"{key} 当前实网格与装配索引不符")
    if sha(LAND) != baseline["source"]:
        raise ValueError(f"{key} 当前连续地表与原机位不符")
    table = read(STAGE / "装配/构件定位" / f"{code}.json.gz")
    groups = table["parts"]
    chosen = [f"R17_Out_{code}"]
    if code in baseline["active_interiors"]:
        chosen.append(f"R17_In_{code}")
    component = [dict(zip(table["columns"], p, strict=True)) for group in chosen for p in groups[group]]
    table_by_mesh = {}
    for entry in component:
        table_by_mesh.setdefault(entry["mesh"], []).append(entry)
    for entries in table_by_mesh.values():
        entries.sort(key=lambda row: row["face_start"])
    start_faces = {mesh: [r["face_start"] for r in values] for mesh, values in table_by_mesh.items()}

    def owner(name, face):
        if name in table_by_mesh:
            i = bisect_right(start_faces[name], face) - 1
            if i >= 0:
                row = table_by_mesh[name][i]
                if row["face_start"] <= face < row["face_start"] + row["face_count"]:
                    return row["component_id"], row["role"]
        return None, None

    scene = bpy.context.scene
    mesh_objects = append(scene, path, set(table_by_mesh))
    env = read(STAGE / "工作/环境构件索引.json.gz")
    public = {r["name"] for r in env if r["kind"] == "MESH" and r["visible"] and
              r["id"].startswith(("CAMPUS/TERRAIN/", "CAMPUS/PAVE/", "CAMPUS/R05/", "CAMPUS/R17/EXTRA/"))
              and scoped_bounds(r.get("bounds"), setup["bounds"])}
    append(scene, LAND, public)
    cam = camera(scene, key, shotlist()[key])
    width = baseline["width"]
    height = round(width * .625)
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.view_layers[0].update()
    graph = bpy.context.evaluated_depsgraph_get()
    results = []
    for x in setup["xs"]:
        for y in setup["y"]:
            orig, direction = ray_at(scene, cam, x, y, width, height)
            hits = trace(scene, graph, owner, orig, direction, count=5)
            results.append({"pixel": [x, y], "hits": hits})

    bounds, store = [], {}
    pattern = re.compile(setup["controls"], re.I)
    meshes = {obj.name: obj for obj in mesh_objects}
    for entry in (e for e in component if pattern.search(e["component_id"])):
        obj = meshes.get(entry["mesh"])
        if obj is None:
            continue
        me = obj.data
        a = entry["vertex_start"]
        b = a + entry["vertex_count"]
        points = np.array([list(obj.matrix_world @ me.vertices[i].co) for i in range(a, b)], dtype=np.float32)
        low, high = points.min(axis=0), points.max(axis=0)
        if not scoped_bounds((low, high), setup["bounds"]):
            continue
        bounds.append({**entry, "bounds": [vector(low), vector(high)]})
        store[entry["component_id"]] = points
        if entry["component_id"] in PLANAR_COMPONENTS[key]:
            f0 = entry["face_start"]
            f1 = f0 + entry["face_count"]
            polys = me.polygons[f0:f1]
            triangles, owners = [], []
            for poly in polys:
                verts = list(poly.vertices)
                for j in range(1, len(verts) - 1):
                    triangles.append([list(obj.matrix_world @ me.vertices[i].co) for i in (verts[0], verts[j], verts[j+1])])
                    owners.append([poly.index, poly.material_index])
            store[f"tri:{entry['component_id']}"] = np.asarray(triangles, dtype=np.float64)
            store[f"tri-id:{entry['component_id']}"] = np.asarray(owners, dtype=np.int32)
    np.savez_compressed(out / f"{key}-构件点.npz", **store)
    report = {"key": key, "code": code, "input_public_sha256": baseline["source"], "input_cache_sha256": cache_sha,
              "assembly_hash_at_test": issued.get("sha256"), "same_assembly_as_image": baseline["base"] == issued.get("sha256"),
              "camera": {"name": cam.name, "world": [vector(row) for row in cam.matrix_world], "lens": cam.data.lens},
              "image_dimensions": [width, height], "public_count": len(public), "geometry_objects": len(mesh_objects),
              "rays": results, "entry_geometry": bounds}
    (out / f"{key}-像素实射.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(key, "rays", len(results), "geometry", len(bounds), "public", len(public), "current camera", cam.name, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--key", choices=list(CASES), required=True)
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1:])
    capture(args.key)
