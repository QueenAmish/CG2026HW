"""只追加八处观察范围的连续地表对象和相邻单栋构件，读实际世界三角。"""

import argparse
import gzip
from hashlib import file_digest
import json
from pathlib import Path
import re
import sys

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
LAND = STAGE / "装配" / "校园连续地表.blend"
BUILDINGS = HERE.parent / "材质库"
WORK = STAGE / "工作"
CAPTURE = HERE / "网格回读"
SITE_PREFIX = ("CAMPUS/TERRAIN/", "CAMPUS/PAVE/", "CAMPUS/R05/PAVING/", "CAMPUS/R17/EXTRA/", "R17/BANK/")

CASES = {
    "martin_north": {"code": "000004", "component": "site.north_main.treads.stone", "bbox": [113.9, 39.1, 123., 32.1],
                     "ground": ["CAMPUS/TERRAIN/0/0/0"]},
    "java_northwest": {"code": "000068", "component": "north-west-closed-steps", "bbox": [-32.1, 215.5, -24.5, 206.3],
                       "ground": ["CAMPUS/TERRAIN/-1/0/0"]},
    "swasey_lower": {"code": "000129", "component": "lower-entry-landing", "bbox": [31.8, -144.3, 40.2, -153.2],
                     "ground": ["CAMPUS/TERRAIN/0/-1/0"]},
    "yongfang_bottom": {"code": "000136", "component": "site.stone_steps/limestone", "bbox": [-145.3, -63.5, -122.6, -74.5],
                        "ground": ["CAMPUS/TERRAIN/-1/-1/0"]},
    "chen_lower": {"code": "000139", "component": "B1-OUTSIDE-STAIR", "bbox": [151., -39.8, 162.3, -48.9],
                   "ground": ["CAMPUS/TERRAIN/0/-1/0"]},
    "library_recess": {"code": "000288", "component": "L1-F-N-recess-Escape", "bbox": [216.4, 145.5, 225.1, 136.7],
                       "ground": ["CAMPUS/TERRAIN/0/0/0"]},
    "library_stack": {"code": "000288", "component": "L1-F-Stack-N-Escape", "bbox": [197.8, 117.2, 208.2, 105.1],
                      "ground": ["CAMPUS/TERRAIN/0/0/0"]},
    "teaching_east": {"code": "000291", "component": "east_stair_gallery_ground_stone_sill", "bbox": [187.4, 254.6, 198., 244.4],
                      "ground": ["CAMPUS/TERRAIN/0/0/0", "CAMPUS/TERRAIN/0/1/0"]},
}


def read(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8-sig") as stream:
            return json.load(stream)
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def digest(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def cid(obj):
    return str(obj.get("component_id") or obj.get("feature_id") or obj.name)


def limits(spec):
    x, top, right, y = spec["bbox"]
    return (x, y, right, top)


def in_bounds(bounds, box):
    if not bounds or len(bounds) != 2:
        return False
    low, high = bounds
    return low[0] <= box[2] and low[1] <= box[3] and high[0] >= box[0] and high[1] >= box[1]


def array(collection, field, width, dtype):
    result = np.empty(len(collection) * width, dtype=dtype)
    collection.foreach_get(field, result)
    return result.reshape((-1, width)) if width > 1 else result


def extract(obj, box):
    mesh = obj.data
    mesh.calc_loop_triangles()
    if not mesh.loop_triangles:
        return None
    transform = np.array(obj.matrix_world, dtype=np.float64)
    local = array(mesh.vertices, "co", 3, np.float32)
    xyz = local @ transform[:3, :3].T + transform[:3, 3]
    corners = array(mesh.loop_triangles, "vertices", 3, np.int32)
    faces = array(mesh.loop_triangles, "polygon_index", 1, np.int32)
    slot = array(mesh.polygons, "material_index", 1, np.int32)
    tri = xyz[corners]
    low, high = np.min(tri, axis=1), np.max(tri, axis=1)
    inside = (low[:, 0] <= box[2]) & (low[:, 1] <= box[3]) & (high[:, 0] >= box[0]) & (high[:, 1] >= box[1])
    return (tri[inside], np.column_stack((faces[inside], slot[faces[inside]]))) if np.any(inside) else None


def terrain_names(box, ground):
    metadata = read(WORK / "环境构件索引.json.gz")
    return {row["name"] for row in metadata if row["kind"] == "MESH" and row.get("visible") and
            (row["id"] in ground or (row["id"].startswith(SITE_PREFIX) and in_bounds(row.get("bounds"), box)))}


def nearby_building_names(code, box):
    index = read(WORK / "外观构件索引.json.gz")[code]
    return {row["name"] for row in index if not row["hidden"] and in_bounds(row.get("bounds"), box)}


def append(path, names, kind, code):
    scene = bpy.context.scene
    with bpy.data.libraries.load(str(path), link=False) as (available, selected):
        local = set(available.objects)
        chosen = set(names) & local
        if kind == "building" and code in {"000129", "000139"}:
            extra = re.compile(r"半地下|原位推定外阶|lower.entry|B1.FLOOR|B1.GROUND|floor-B1|下沉|外阶挡土", re.I)
            chosen.update(name for name in local if extra.search(name))
        selected.objects = sorted(chosen)
    result = []
    for obj in selected.objects:
        if obj and obj.type == "MESH" and not obj.hide_render:
            scene.collection.objects.link(obj)
            result.append(obj)
    return result


def capture(key):
    spec = CASES[key]
    code = spec["code"]
    meter_box = limits(spec)
    signed = read(BUILDINGS / "回读" / f"{code}.json")
    source = BUILDINGS / f"{code}.blend"
    current_ground = digest(LAND)
    source_sha = digest(source)
    promised = read(STAGE / "复核" / "门阶公共地表首轮汇总.json")["scene"]
    if current_ground != promised or source_sha != signed["library_sha256"]:
        raise ValueError("连续地表或建筑签名与核验记录不一致")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    land = append(LAND, terrain_names(meter_box, spec["ground"]), "terrain", code)
    building = append(source, nearby_building_names(code, meter_box), "building", code)
    bpy.context.view_layer.update()
    if spec["component"] not in {cid(obj) for obj in building}:
        raise ValueError(f"签名库中找不到所查实体 {spec['component']}")
    if not set(spec["ground"]).issubset({cid(obj) for obj in land}):
        raise ValueError(f"连续环境中找不到所查地表 {spec['ground']}")
    meta = []
    storage = {}
    for kind, objects in (("terrain", land), ("building", building)):
        for obj in objects:
            sampled = extract(obj, meter_box)
            if sampled is None:
                continue
            geometry, slots = sampled
            label = str(len(meta))
            storage[label] = geometry
            storage[f"slot_{label}"] = slots
            meta.append({"key": label, "id": cid(obj), "object": obj.name, "use": kind, "role": str(obj.get("role", "")),
                         "room": str(obj.get("room_id", "")), "level": str(obj.get("level", obj.get("level_id", ""))),
                         "materials": [s.material.name if s.material else None for s in obj.material_slots],
                         "triangles": len(geometry), "vertex_bounds_m": [np.min(geometry, axis=(0, 1)).tolist(), np.max(geometry, axis=(0, 1)).tolist()]})
    CAPTURE.mkdir(exist_ok=True)
    geom_path = CAPTURE / f"{key}.npz"
    np.savez_compressed(geom_path, **storage)
    write(CAPTURE / f"{key}.json", {"case": key, "code": code, "targets": spec, "world_box_m": meter_box,
                                  "terrain_sha": current_ground, "library_sha": source_sha,
                                  "probe_geometry_sha": digest(geom_path), "objects": meta})
    print(f"{key} 地表 {len(land)} 件，单栋邻接件 {len(building)}，范围内三角 {sum(x['triangles'] for x in meta)} 面", flush=True)


def main():
    parse = argparse.ArgumentParser(description=__doc__)
    parse.add_argument("--case", nargs="+", choices=tuple(CASES), required=True)
    opt = parse.parse_args(sys.argv[sys.argv.index("--") + 1:])
    for key in opt.case:
        capture(key)


if __name__ == "__main__":
    main()
