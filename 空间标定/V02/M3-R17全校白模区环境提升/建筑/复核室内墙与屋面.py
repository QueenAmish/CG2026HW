"""逐栋寻找位于实际屋面之上并能从外部命中的室内墙体。"""

import argparse
import json
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fabric17 import component_id, controls
from 应用建筑材质 import digest, reopen_current_library


ROOT = HERE.parent / "预审白模库"
REPORT = HERE / "工作" / "隔墙与屋面逐栋回读"
PARTITION = re.compile(r"(?:^|[./_-])(partition|internal|int|interior|inside|room|隔墙|内墙)(?:$|[./_-])", re.I)
THIN_CLOSURE = re.compile(r"side.clos|closure|parapet|flashing|边收口|封檐|女儿墙", re.I)
WALL_NAMES = re.compile(r"(?:^|[\s./_-])(partitions?|roomwalls?|room.wall|int.wall|internal.wall)(?:$|[\s./_-])|隔墙|房墙|室内墙|内隔墙", re.I)
ROOF_NAMES = re.compile(r"(?:^|[./_-])(?:roofs?|tiledeck|roofing|瓦面|屋面|屋顶)(?:$|[./_-])|屋面|屋顶|筒瓦|屋瓦", re.I)
LIBRARY_ROOM_WALL = re.compile(r"^L[1-5]-(?!F-).+-(?:SIDE|DIV|OPENING|EAST|SOUTH|NORTH|WEST|ENCLOSE|WALL)$", re.I)
ARCHIVED_PARTITION_KEYS = {
    "000001": r"^302-L[12]-(?:[EW]-(?:CORRIDOR|CROSS|SOUTH-USAGE|NORTH-USAGE)|TEAM-|B-[EW]-)",
    "000008": r"^L\d+-[SN]-.+-(?:entry|side)$",
    "000024": r"-(?:corridor-wall|party-wall|bath-wall|shaft-side)",
    "000071": r"-inner-[NSEW]$",
    "000173": r"^425-.+partition walls$",
    "000266": r"-(?:hall-wall|end-wall|hall-and-door|north-end|hall-side|west-side)$",
    "000267": r"^part-\d+-",
    "000280": r"^L[123]-W-",
    "000284": r"^PART\.",
    "000294": r"^WK-R-.+-walls$",
}
ROOF = {"roof", "roof_deck", "roof_tile", "roof_tiles", "canopy", "roof_structure", "canopy_roof"}
THRESHOLD = .08
WORLD_UP = Vector((0, 0, 1))
DIRECTIONS = [(name, Vector(axis).normalized()) for name, axis in
              (("东", (1, 0, 0)), ("北", (0, 1, 0)), ("西", (-1, 0, 0)), ("南", (0, -1, 0)),
               ("东北", (1, 1, 0)), ("西北", (-1, 1, 0)), ("西南", (-1, -1, 0)), ("东南", (1, -1, 0)))]


def bounds(obj):
    points = [obj.matrix_world @ Vector(point) for point in obj.bound_box]
    return tuple(Vector([fn(p[i] for p in points) for i in range(3)]) for fn in (min, max))


def intersects(plan, point):
    low, high = plan
    return all(low[i] - .016 <= point[i] <= high[i] + .016 for i in range(2))


def partition_samples(obj, bbox):
    low, high = bbox
    mat = obj.matrix_world
    cutoff = min(.32, .14 * (high.z - low.z))
    ranked = []
    for poly in obj.data.polygons:
        if abs(poly.normal.z) >= .88:
            continue
        center = mat @ poly.center
        if center.z <= high.z - .75 * (high.z - low.z):
            continue
        ranked.append(center)
        top = [mat @ obj.data.vertices[i].co for i in poly.vertices]
        height = max(point.z for point in top)
        edge = [v for v in top if v.z > height - .055]
        if len(edge) >= 2:
            edge_center = sum(edge, Vector()) / len(edge)
            ranked.append(center.lerp(edge_center, .76))
    shape = [mat @ vertex.co for vertex in obj.data.vertices]
    shape = [point for point in shape if point.z > high.z - .09]
    shape.sort(key=lambda point: (point.x, point.y))
    ranked.extend(point - cutoff * WORLD_UP for point in shape[::max(1, len(shape) // 12)])
    return ranked[::max(1, len(ranked) // 18)][:24]


def roof_under(point, level, list_of_roofs, depsgraph, cache, verify):
    result = []
    for roof, bbox in list_of_roofs:
        low, high = bbox
        if not intersects(bbox, point) or high.z <= level + .50 or (not verify and low.z >= point.z - THRESHOLD):
            continue
        key = roof.name
        if key not in cache:
            cache[key] = BVHTree.FromObject(roof, depsgraph), roof.matrix_world.inverted_safe()
        mesh, transform = cache[key]
        start = Vector((point.x, point.y, high.z + .20))
        direction = (transform.to_3x3() @ -WORLD_UP).normalized()
        position, normal, *_ = mesh.ray_cast(transform @ start, direction)
        if position is not None:
            z = (roof.matrix_world @ position).z
            normal_z = (transform.to_3x3().transposed() @ normal).normalized().z
            if level + .50 < z and (verify and abs(normal_z) > .30 or not verify and z < point.z - THRESHOLD):
                result.append((z, component_id(roof)))
    roof = max(result, default=None)
    return roof if roof is not None and roof[0] < point.z - THRESHOLD else None


def visible_from_outside(scene, obj, point, reach, depsgraph):
    for name, direction in DIRECTIONS:
        shot = point + direction * reach
        passed, hit, _, _, face, _ = scene.ray_cast(depsgraph, shot, -direction, distance=reach + .18)
        if passed and face == obj and not face.hide_render and (hit - point).length < .17:
            return name, hit
    return None, None


def scan(path, code, verify=False):
    scene = reopen_current_library(path, controls()[code]["building_collection_names"])
    depsgraph = bpy.context.evaluated_depsgraph_get()
    roofs, walls = [], []
    for obj in scene.objects:
        if obj.type != "MESH" or obj.hide_render or not obj.data.polygons:
            continue
        role = str(obj.get("role", "")).lower()
        cid = component_id(obj)
        names = f"{cid}/{obj.name}"
        roof_role = role in ROOF or verify and (role.startswith("roof") or bool(ROOF_NAMES.search(names)))
        inner_wall = role == "wall" and (
            obj.get("room_id") or PARTITION.search(cid) or any(c.name == f"Interior_{code}" for c in obj.users_collection))
        archive = ARCHIVED_PARTITION_KEYS.get(code)
        archived_alias = verify and (WALL_NAMES.search(names) or archive and re.search(archive, cid, re.I)) and role in {
            "", "wall", "wall_panel", "structure", "partition_wall", "interior_wall", "wall_partition", "partition"}
        documented_library = verify and code == "000288" and role == "wall" and LIBRARY_ROOM_WALL.search(cid)
        if roof_role and not (verify and THIN_CLOSURE.search(cid)):
            roofs.append((obj, bounds(obj)))
        elif inner_wall or archived_alias or documented_library or role in {"partition", "partition_wall", "interior_wall", "wall_partition"}:
            walls.append((obj, bounds(obj)))
    ceiling = min((extent[0].z for _, extent in roofs), default=10000.)
    upper_walls = [(obj, extent) for obj, extent in walls if extent[1].z > ceiling + THRESHOLD]
    hits = []
    cache = {}
    for obj, extent in upper_walls:
        matches = []
        for sample in partition_samples(obj, extent):
            roof = roof_under(sample, extent[0].z, roofs, depsgraph, cache, verify)
            if roof is None:
                continue
            direction, hit = visible_from_outside(scene, obj, sample, 140., depsgraph)
            if hit is not None:
                matches.append({"direction": direction, "world_m": list(hit), "roof_id": roof[1], "roof_z_m": roof[0],
                                "height_above_roof_m": hit.z - roof[0]})
        if matches:
            matches.sort(key=lambda row: -row["height_above_roof_m"])
            hits.append({"component_id": component_id(obj), "object": obj.name, "samples": len(matches), "maximum": matches[0]})

    return {"code": code, "source": str(path), "source_sha256": digest(path), "roof_meshes": len(roofs),
            "identified_partition_meshes": len(walls), "partition_meshes_near_roof": len(upper_walls),
            "checks_highest_structural_face": verify, "exterior_ray_witnesses": hits}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--code", nargs="+", choices=tuple(controls()), required=True)
    cli.add_argument("--original-136", action="store_true", help="另记已知穿出的原白模作为复核样本")
    cli.add_argument("--verify", action="store_true", help="复核同位置的最高实体屋面并排除竖向收边")
    opts = cli.parse_args(sys.argv[sys.argv.index("--") + 1:])
    output = REPORT / "实体面复核" if opts.verify else REPORT
    output.mkdir(parents=True, exist_ok=True)
    if opts.original_136:
        original = scan(ROOT / "000136.blend", "000136", opts.verify)
        (output / "000136-original.json").write_text(json.dumps(original, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for code in opts.code:
        path = ROOT / f"{code}.blend"
        revised = HERE / "局部修订" / f"{code}.blend"
        if code == "000136" and revised.is_file():
            path = revised
        record = scan(path, code, opts.verify)
        (output / f"{code}.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{code} 屋面 {record['roof_meshes']} 隔墙 {record['identified_partition_meshes']}，"
              f"同点外露目击 {len(record['exterior_ray_witnesses'])}", flush=True)


if __name__ == "__main__":
    main()
