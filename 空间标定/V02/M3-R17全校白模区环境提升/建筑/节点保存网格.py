"""读取单栋保存网格的北门剖面和图书馆北翼斜撑下口。"""

import argparse
from collections import defaultdict
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from supplement129 import BuildingAxes, PARENT, component_map


V02 = HERE.parents[1]
R09 = V02 / "M3-核心区步行接合R09"
SWASEY = HERE / "怀士堂北门构造"
LIBRARY = V02 / "全校高精度白模" / "335重制-2026-12-10" / "000288_南校园图书馆"


def file_sha(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def local_vertices(obj, coordinates):
    return [coordinates(obj.matrix_world @ point.co) for point in obj.data.vertices]


def cut_at_u(obj, local, u, y_bounds):
    vertices = local_vertices(obj, local)
    obj.data.calc_loop_triangles()
    cuts = []
    for tri in obj.data.loop_triangles:
        points = [vertices[i] for i in tri.vertices]
        split = []
        for start, stop in zip(points, points[1:] + points[:1], strict=True):
            if (start.x < u) != (stop.x < u):
                split.append(start.lerp(stop, (u - start.x) / (stop.x - start.x)))
        if len(split) == 2 and min(p.y for p in split) < y_bounds[1] and max(p.y for p in split) > y_bounds[0]:
            cuts.append([[round(p.y, 5), round(p.z, 5)] for p in split])
    return cuts


def swasey():
    axes = BuildingAxes()
    file = SWASEY / "怀士堂北门_独立试件.blend"
    bpy.ops.wm.open_mainfile(filepath=str(file), load_ui=False, use_scripts=False)
    objects = component_map(bpy.data.collections[PARENT])
    center = -1.8997
    items = ("roof-portico", "portico-columns", "R17-000129-N-PORTICO-BEAM", "R17-000129-N-PORTICO-CAP-W")
    data = {"source_sha256": file_sha(file), "cut_u_m": center, "coordinate_axes": "本栋 V / Z (m)",
            "plot_bounds": [-0.82, 0.73, 25.66, 27.43],
            "curves": {key: cut_at_u(objects[key], axes.local, center, (-0.97, 0.75)) for key in items}}
    return SWASEY / "承梁及柱头保存剖面.json", data


def roof_tree(objects, local):
    vertices, faces, labels = [], [], []
    for obj in objects:
        offset = len(vertices)
        vertices.extend(local_vertices(obj, local))
        for poly in obj.data.polygons:
            faces.append([i + offset for i in poly.vertices])
            labels.append(obj.get("component_id"))
    return BVHTree.FromPolygons(vertices, faces), labels


def islands_by_finish(obj, wanted):
    current = {i for i, slot in enumerate(obj.material_slots) if slot.material and slot.material.name in wanted}
    edges = defaultdict(set)
    labels = {}
    for face in obj.data.polygons:
        if face.material_index not in current:
            continue
        for a, b in face.edge_keys:
            edges[a].add(b)
            edges[b].add(a)
            labels[a] = obj.material_slots[face.material_index].material.name
            labels[b] = labels[a]
    unseen = set(edges)
    while unseen:
        queue = [unseen.pop()]
        component = []
        while queue:
            point = queue.pop()
            component.append(point)
            reachable = edges[point].intersection(unseen)
            queue.extend(reachable)
            unseen.difference_update(reachable)
        yield labels[component[0]], component


def library():
    manifest = json.loads((LIBRARY / "model.json").read_text(encoding="utf-8"))
    frame = manifest["frame"]
    origin = Vector((*frame["origin_xy"], 0.0))
    u_axis, v_axis = [Vector((*axis, 0.0)) for axis in frame["axes"]]

    def local(point):
        p = point - origin
        return Vector((p.dot(u_axis), p.dot(v_axis), p.z))

    source = R09 / "建筑库" / "000288.blend"
    actual = file_sha(source)
    expected = json.loads((R09 / "建筑库指纹.json").read_text(encoding="utf-8"))["建筑库/000288.blend"]
    if actual != expected:
        raise ValueError("R09 000288 指纹与基线不符")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(source), link=False) as (_, selected):
        selected.collections = ["Exterior_000288"]
    exterior = selected.collections[0]
    bpy.context.scene.collection.children.link(exterior)
    bpy.context.view_layer.update()
    objects = component_map(exterior)
    roof_surfaces = [ob for key, ob in objects.items() if key.startswith("R-N-LOW-") or key in {
        "ROOF-FINE-RIBS", "ROOF-HIPS-RIDGES", "ROOF-FOLDED-FASCIA"}]
    tree, labels = roof_tree(roof_surfaces, local)
    monitor = objects["NE-MONITOR"]
    points = local_vertices(monitor, local)
    data = []
    for name, ids in islands_by_finish(monitor, {"335 · Coping", "335 · Frame"}):
        island = [points[i] for i in ids]
        start, stop = min(p.y for p in island), max(p.y for p in island)
        if stop - start <= 3.0:
            continue
        terminal = [point for point in island if point.y > stop - 0.28]
        free = []
        for p in terminal:
            point, _, index, _ = tree.ray_cast(Vector((p.x, p.y, p.z + 0.65)), Vector((0, 0, -1)), 4.0)
            if point is not None:
                free.append({"end_local_m": [round(a, 5) for a in p], "roof": labels[index],
                             "roof_top_z_m": round(point.z, 5), "gap_z_m": round(p.z - point.z, 5)})
        data.append({"source_slot": name, "lower_end_u_m": round(sum(p.x for p in terminal) / len(terminal), 4),
                     "surface_hits_at_lower_end": sorted(free, key=lambda item: item["gap_z_m"])})
    if len(data) != 22:
        raise ValueError(f"应回读 11 对斜杆，实际 {len(data)} 件")
    return HERE / "335北翼斜杆下口回读.json", {
        "source_sha256": actual, "component_id": "NE-MONITOR", "scope": "仅北端低坡屋面，与 V01 同坐标",
        "interpretation": "垂向间隔为模型回读。斜杆实际接法仍需与连续斜照或施工原件对读。",
        "supports": sorted(data, key=lambda row: (row["lower_end_u_m"], row["source_slot"])),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building", choices=("129", "288"))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    target, values = (swasey if args.building == "129" else library)()
    target.write_text(json.dumps(values, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(target)
