"""Independent geometry, site, clearance, and connection checks against the saved files."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from basis275 import (
    DEPTH, FRONT_TIE, GROUND_UNITS, HERE, INWARD, LENGTH, L2, PART, SOURCE_IN,
    SOURCE_OUT, STAIR_STEPS, UPPER_UNITS, json_write, local, xyz,
)
from site275 import Terrain, grid
from stairs275 import plans


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def reopen(file):
    bpy.ops.wm.open_mainfile(filepath=str(HERE / file), load_ui=False)
    bpy.context.scene.view_layers[0].update()
    meshes = list(bpy.data.collections["Campus_Model"].all_objects)
    require(all(ob.type == "MESH" for ob in meshes), "建筑集合内出现诊断或非网格对象")
    require(all(ob["part_id"] == PART for ob in meshes), "部件 ID 与本栋不一致")
    require(not list(bpy.data.libraries), "保存版仍依赖外部 Blender 库")
    require(not [image for image in bpy.data.images if image.source == "FILE"], "出现依赖外部图像的材料")
    result = {ob["component_id"]: ob for ob in meshes}
    require(len(result) == len(meshes), "构件 ID 重复")
    return result


def coordinates(obj):
    flat = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", flat)
    raw = flat.reshape(-1, 3).astype(np.float64)
    matrix = np.array(obj.matrix_world)
    return raw @ matrix[:3, :3].T + matrix[:3, 3]


def topology(obj):
    values = np.empty(len(obj.data.loops), dtype=np.int32)
    obj.data.loops.foreach_get("vertex_index", values)
    totals = np.empty(len(obj.data.polygons), dtype=np.int32)
    obj.data.polygons.foreach_get("loop_total", totals)
    return totals, values


def edge_counts(obj):
    counts = Counter()
    for face in obj.data.polygons:
        radial = list(face.vertices)
        counts.update(tuple(sorted((a, b))) for a, b in zip(radial, radial[1:] + radial[:1]))
    return Counter(counts.values())


def bvh(objects):
    verts = []
    tris = []
    for obj in objects:
        offset = len(verts)
        verts.extend(coordinates(obj).tolist())
        obj.data.calc_loop_triangles()
        tris += [tuple(v + offset for v in face.vertices) for face in obj.data.loop_triangles]
    require(verts and tris, "射线集合无网格")
    return BVHTree.FromPolygons(verts, tris, all_triangles=True)


UP = Vector((0, 0, 1))
DOWN = -UP


def ray_level(tree, s, d, z, positive=False, distance=.4):
    hit = tree.ray_cast(Vector(xyz(s, d, z)), UP if positive else DOWN, distance)[0]
    return None if hit is None else hit.z


def compare_variants(reference, color):
    require(reference.keys() == color.keys(), "白模与实景版的构件清单发生分化")
    counts = Counter(ob.users_collection[0].name for ob in color.values())
    require(set(counts) == {SOURCE_OUT, SOURCE_IN}, "导入集合名不合接口")
    largest = 0.0
    for key, (world, faces, collection) in reference.items():
        obj = color[key]
        require(collection == obj.users_collection[0].name, f"入库集合变化 {key}")
        actual = coordinates(obj)
        require(actual.shape == world.shape, f"网格规模变化 {key}")
        largest = max(largest, float(np.linalg.norm(world - actual, axis=1).max()))
        require(all(np.array_equal(a, b) for a, b in zip(faces, topology(obj))), f"面拓扑不同 {key}")
    require(largest <= .00001, "两份保存文件世界坐标不一致")
    return {"collection_components": dict(counts), "same_world_max_m": largest,
            "same_face_index_order": True, "both_standalone_without_libraries_or_external_images": True}


def entrance_check(mesh, grade):
    obstacle = bvh([ob for ob in mesh.values() if ob.get("walk_role") in ("obstacle", "both")])
    direction = Vector((*INWARD, 0))
    doors = []
    for unit in (*GROUND_UNITS, *UPPER_UNITS):
        floor = grade["unit_floor_z_m"].get(unit.id, L2)
        d0 = unit.recess - .265
        d1 = unit.recess + .225

        def clears(s, height):
            return obstacle.ray_cast(Vector(xyz(s, d0, floor + height)), direction, d1 - d0)[0] is None

        both = [0.0, 0.0]
        for i, sign in enumerate((-1.0, 1.0)):
            for offset in np.arange(.0125, .85, .0125):
                if not all(clears(unit.entry + sign * offset, h) for h in (.32, .98, 1.77, 2.03)):
                    break
                both[i] = float(offset)
        width = sum(both)
        require(width >= .86, f"实际门洞净宽不足 {unit.id}: {width:.3f} m")
        clear_top = 0.0
        for h in np.arange(1.93, 2.40, .01):
            if not clears(unit.entry, float(h)):
                break
            clear_top = float(h)
        require(clear_top >= 2.029, f"门洞净高不足 {unit.id}: {clear_top:.3f} m")
        doors.append({"room_id": unit.id, "clear_width_sample_m": width, "clear_height_sample_m": clear_top,
                      "door_component_id": unit.id + ".door", "world_xyz": xyz(unit.entry, unit.recess, floor)})

    stairs_z = grade["stair_floor_z_m"]
    for x in (17.19, 17.91, 18.68, 19.49, 20.35):
        require(all(obstacle.ray_cast(Vector(xyz(x, -.24, stairs_z + h)), direction, 1.06)[0] is None
                    for h in (.25, 1.02, 1.78, 2.10)), f"梯外口有遮挡 {x:.2f}")
    return {"room_door_openings": doors, "minimum_cleared_width_m": min(row["clear_width_sample_m"] for row in doors),
            "minimum_cleared_height_m": min(row["clear_height_sample_m"] for row in doors),
            "street_stair_portal_clearance_rays": 20}


def site_check(mesh, grade):
    field = Terrain()
    actual_min_inward = min(local(float(x), float(y))[1] for ob in mesh.values() for x, y, _ in coordinates(ob))
    actual_min_clear = float("inf")
    for row in grade["entry_aprons"]:
        for cell in row["cross_sections"]:
            actual_min_clear = min(actual_min_clear, actual_min_inward - cell["local_road_edge_m"])
    require(actual_min_clear >= 1.70, "沿街外缘覆盖或侵入园东路")

    maximum_boundary = 0.0
    support_gap = 0.0
    source_samples = 0
    pose_measurements = []
    for row in grade["entry_aprons"]:
        obj = mesh[row["id"] + ".apron"]
        expected = row["front_edge_xyz"]
        actual = coordinates(obj)[:len(expected)]
        maximum_boundary = max(maximum_boundary, float(np.linalg.norm(actual - expected, axis=1).max()))
        surface = bvh([obj])
        local_rows = row["surface_local"]
        for index, first in enumerate(local_rows[0]):
            s = first[0]
            if index == 0 or index == len(local_rows[0]) - 1:
                continue
            d = FRONT_TIE + .016
            original = field.grade(s, d)
            hit_z = ray_level(surface, s, d, original + .080, distance=.23)
            require(hit_z is not None, f"门前接边无保存网格支承 {row['id']} {s:.3f}")
            support_gap = max(support_gap, abs(original - hit_z))
            source_samples += 1
        center = row["entry_along"]
        pose_measurements.append({"id": row["id"], "toe_xyz_m": xyz(center, FRONT_TIE, field.grade(center, FRONT_TIE)),
                                  "threshold_xyz_m": row["threshold_xyz"], "nosing_points": len(row["step_nosing_xyz"])})
    require(maximum_boundary <= .010 and support_gap <= .030, "门前接点回读超限")

    wall_points = 0
    skirt_sources = Counter()
    minimum_foundation_lap = float("inf")
    for row in grade["below_wall_existing_grade_local"]["east"]:
        s, depth, ground = row
        if s < .035 or s > LENGTH - .035:
            continue
        if 16.62 < s < 21.0:
            ident = "STAIR.rear_footing"
        else:
            unit = next(u for u in GROUND_UNITS if u.start <= s <= u.end)
            ident = unit.id + ".rear_footing"
        geom = bvh([mesh[ident]])
        inner_d = depth - .094
        surface_z, tag = field.sample(s, inner_d)
        bottom_z = ray_level(geom, s, inner_d, surface_z - .83, positive=True, distance=1.38)
        require(bottom_z is not None, f"后墙取样无条基 {s:.3f}")
        minimum_foundation_lap = min(minimum_foundation_lap, surface_z - bottom_z)
        skirt_sources[tag[2]] += 1
        wall_points += 1
    require(minimum_foundation_lap > .12, "后墙地面与条基承托深度不足")

    under_room = 0
    minimum_floor_clearance = float("inf")
    for unit in GROUND_UNITS:
        floor = bvh([mesh[unit.id + ".floor"]])
        z = grade["unit_floor_z_m"][unit.id]
        for s in grid(unit.start + .19, unit.end - .19, .38):
            for d in grid(unit.recess + .20, DEPTH - .30, .42):
                actual = ray_level(floor, s, d, z + .05, distance=.13)
                require(actual is not None, f"铺内地板空洞 {unit.id} {s:.2f} {d:.2f}")
                minimum_floor_clearance = min(minimum_floor_clearance, actual - field.grade(s, d))
                under_room += 1
    require(minimum_floor_clearance >= .021, "现有地表抬起穿入铺内完成面")
    return {"west_to_east_asphalt_min_m": actual_min_clear, "most_westward_saved_offset_m": actual_min_inward,
            "entry_edge_vertices_max_delta_m": maximum_boundary, "public_tie_source_samples": source_samples,
            "public_tie_source_max_delta_m": support_gap, "rear_foundation_samples": wall_points,
            "rear_foundation_min_embedment_m": minimum_foundation_lap, "rear_foundation_surface_sources": dict(skirt_sources),
            "under_shop_floor_samples": under_room, "minimum_saved_floor_over_public_display_terrain_m": minimum_floor_clearance,
            "walk_edge_and_step_nosing_rows": pose_measurements}


def lower_upper_stair_check(mesh, grade):
    support = bvh([ob for ob in mesh.values() if ob.get("walk_role") in {"support", "both"}])
    overhead = bvh([ob for ob in mesh.values() if ob["role"] in {"roof", "floor", "ceiling", "beam", "wall", "stair"}])
    runs = []
    for flight in plans(grade):
        worst_support, min_head = 0.0, float("inf")
        for i in range(STAIR_STEPS):
            level = flight.bottom + (i + 1) * flight.rise
            for x in (flight.center - .44, flight.center, flight.center + .44):
                for t in (.19, .51, .84):
                    d = flight.depth_at(i + t)
                    hit = ray_level(support, x, d, level + .055, distance=.119)
                    require(hit is not None, f"楼梯踏板空缺：{flight.name} {i + 1}")
                    worst_support = max(worst_support, abs(hit - level))
                    head = ray_level(overhead, x, d, level + .075, positive=True, distance=5.3)
                    if head is not None:
                        min_head = min(min_head, head - level)
        require(worst_support < .012 and min_head > 2.05, f"梯段标高或净空异常 {flight.name} {worst_support} {min_head}")
        runs.append({"flight": flight.name, "stations": STAIR_STEPS * 9, "max_tread_height_error_m": worst_support,
                     "minimum_actual_headroom_at_treads_m": min_head, "riser_m": flight.rise, "tread_m": abs(flight.pitch)})

    landing = mesh["Stair.mid.land"]
    bounds = coordinates(landing)
    row = plans(grade)[0]
    flight_wall_mesh = bvh([ob for key, ob in mesh.items() if key in {"L1.partition.04", "L1.partition.05"}])
    probes = []
    for x, direction in ((16.81, (-1., 0.)), (20.81, (1., 0.))):
        lateral = Vector((*direction, 0))
        lateral = Vector(xyz(x + lateral.x, 0, 0)) - Vector(xyz(x, 0, 0))
        for d in (4.25, 4.72, 5.21):
            hit = flight_wall_mesh.ray_cast(Vector(xyz(x, d, row.top - .095)), lateral.normalized(), .27)[0]
            require(hit is not None, "楼梯回转平台未接侧承重墙")
            s, _ = local(hit.x, hit.y)
            local_bounds = [local(p[0], p[1])[0] for p in bounds]
            depth = s - min(local_bounds) if x < 17 else max(local_bounds) - s
            require(depth > .004, "平台接墙进入深度不足")
            probes.append(depth)
    return {"treads": runs, "mid_landing_inserted_wall_samples": len(probes), "worst_landing_seat_m": min(probes)}


def pipe_size_check(mesh):
    checks = []
    chosen = [key for key in mesh if key.startswith(("Stair.turn.", "East.drain.pipe.")) and
              key.endswith((".rail", ".chord", ".0", ".1", ".2", ".3"))]
    for key in chosen:
        obj = mesh[key]
        counts = edge_counts(obj)
        require(set(counts) == {2}, f"扫掠杆件存在开边或重叠边 {key}: {counts}")
        sides = 12 if "drain" in key else 14
        rings = coordinates(obj).reshape(-1, sides, 3)
        centers = rings.mean(axis=1)
        radii = np.linalg.norm(rings - centers[:, None, :], axis=2)
        r_expected = .034 if "drain" in key else .024 if key.endswith(".rail") else .016
        worst = float(np.abs(radii - r_expected).max())
        require(worst < .000055, f"扫掠截面突变 {key}: {worst}")
        lengths = np.linalg.norm(np.diff(centers, axis=0), axis=1)
        traversed = np.r_[0.0, np.cumsum(lengths)]
        closest = float("inf")
        for i, sample in enumerate(centers[:-2]):
            select = np.flatnonzero(traversed > traversed[i] + .17)
            if len(select):
                closest = min(closest, float(np.linalg.norm(centers[select] - sample, axis=1).min()))
        require(closest > r_expected * 2.1, f"扫掠件有远邻管碰撞 {key} {closest:.3f}")
        checks.append({"component": key, "closed_rings": len(rings), "radius_m": r_expected,
                       "radius_max_error_m": worst, "nonadjacent_centerline_min_m": closest})
    return checks


def rail_connections(mesh, grade):
    rails = {side: bvh([mesh[f"Stair.turn.{side}.rail"]]) for side in ("inner", "outer")}
    floors = bvh([mesh[f"Stair.{flight}.body"] for flight in ("lower", "upper")])
    count = 0
    worst_embed = float("inf")
    worst_foot = 0.0
    worst_pt = None
    for flight in plans(grade):
        for side, x in (("north", flight.ends[0] + .056), ("south", flight.ends[1] - .056)):
            rail_side = "outer" if (flight.name == "lower" and side == "north") or (flight.name == "upper" and side == "south") else "inner"
            posts = bvh([mesh[f"Stair.{flight.name}.{side}.posts"]])
            for i in (0, 2, 4, 6, 8, 9):
                d = flight.depth_at(i + .48)
                z = flight.nose_height(i + .48) + .935
                bottom = flight.bottom + flight.rise * (i + 1)
                for dx in (-.009, 0, .009):
                    for dd in (-.008, .008):
                        rail_bottom = ray_level(rails[rail_side], x + dx, d + dd, z - .080, positive=True, distance=.110)
                        rail_top = ray_level(rails[rail_side], x + dx, d + dd, z + .063, distance=.102)
                        post_top = ray_level(posts, x + dx, d + dd, z + .064, distance=.17)
                        require(all(value is not None for value in (rail_bottom, rail_top, post_top)), "扶手与立杆周缘取样缺失")
                        embed = post_top - rail_bottom
                        require(embed > .007 and post_top < rail_top - .006, f"扶手接杆穿出或露缝 {flight.name} {side} {i+1} {embed}")
                        if embed < worst_embed:
                            worst_embed, worst_pt = embed, xyz(x + dx, d + dd, post_top)
                        count += 1
                for dx, dd in ((-.026, -.018), (.026, -.018), (-.025, .020), (.025, .020)):
                    foot = ray_level(posts, x + dx, d + dd, bottom - .043, positive=True, distance=.075)
                    tread = ray_level(floors, x + dx, d + dd, bottom + .05, distance=.10)
                    require(foot is not None and tread is not None, "立杆底脚缺实际踏面")
                    worst_foot = max(worst_foot, abs(foot - tread))
    require(worst_foot < .006, "底脚与踏面分离")
    return {"post_to_handrail_rays": count, "post_to_tread_rays": count * 4 // 6,
            "least_handrail_insert_m": worst_embed, "worst_handrail_join_xyz_m": worst_pt,
            "max_plate_to_tread_delta_m": worst_foot}


def outdoor_unit_mounts(mesh):
    wall_objs = [ob for key, ob in mesh.items() if key.endswith(".east.wall")]
    wall = bvh(wall_objs)
    inward = Vector((*INWARD, 0))
    worst = float("inf")
    critical = None
    unit_count = 0
    samples = 0
    for ident, unit in mesh.items():
        if not ident.startswith("East.hvac."):
            continue
        vertices = coordinates(unit)
        local_s = [local(x, y)[0] for x, y, _ in vertices]
        s0 = (min(local_s) + max(local_s)) / 2
        bottom_z = float(vertices[:, 2].min())
        anchors = bvh([unit])
        for plate in (s0 - .253, s0 + .242):
            for ds in (-.027, .027):
                for z in (bottom_z + .058, bottom_z + .157, bottom_z + .232):
                    s = plate + ds
                    wall_hit = wall.ray_cast(Vector(xyz(s, DEPTH + .067, z)), -inward, .104)[0]
                    bracket_hit = anchors.ray_cast(Vector(xyz(s, DEPTH - .047, z)), inward, .092)[0]
                    require(wall_hit is not None and bracket_hit is not None, f"外机墙座边缘无实墙支承 {ident} {s:.3f}")
                    inset = (wall_hit - bracket_hit).dot(inward)
                    require(.008 < inset < .024, f"外机钢托与墙体承插深度异常 {ident} {inset:.3f} m")
                    if inset < worst:
                        worst = inset
                        critical = {"component_id": ident, "seat_xyz_m": tuple(wall_hit)}
                    samples += 1
        unit_count += 1
    return {"outdoor_units": unit_count, "mounting_plate_edge_rays": samples, "min_wall_insertion_m": worst,
            "minimum_sample_location": critical}


def neighbours(mesh):
    visible_structure = {"wall", "roof", "column", "door", "window", "window_frame", "glazing",
                         "beam", "roof_trim", "balustrade"}
    this = bvh([ob for ob in mesh.values() if ob["role"] in visible_structure])
    campus_white = HERE.parents[1]
    targets = (
        (HERE.parent / "000133_南校园建筑 133", -.018, 0, LENGTH),
        (campus_white / "批次11" / "000028_南校园建筑 028", DEPTH - .016, 5.0, 20.0),
        (campus_white / "批次10" / "000021_南校园建筑 021", DEPTH - .016, 34.0, LENGTH - .08),
    )
    result = []
    for folder, depth, start, end in targets:
        path = folder / "model.blend"
        manifest = json.loads((folder / "model.json").read_text(encoding="utf-8"))
        old_hash = digest(path)
        with bpy.data.libraries.load(str(path), link=False) as (source, dest):
            name = manifest["collection"]
            require(name in source.collections, f"邻栋可追加集合缺失 {folder.name}")
            dest.collections = [name]
        group = dest.collections[0]
        group.name = manifest["part_id"]
        bpy.context.scene.collection.children.link(group)
        bpy.context.scene.view_layers[0].update()
        adj = [ob for ob in group.all_objects if ob.type == "MESH" and ob.get("role") in visible_structure]
        neighbor = bvh(adj)
        cross = this.overlap(neighbor)
        require(not cross, f"本栋和保存版邻栋实体重叠 {folder.name}: {len(cross)}")
        candidate = {"distance_m": float("inf")}
        sample_count = 0
        for s in grid(start + .09, end - .09, 1.25):
            for z in (14.75, 17.58, 20.28):
                own = this.find_nearest(Vector(xyz(s, depth, z)), .82)[0]
                if own is None:
                    continue
                hit, _, _, delta = neighbor.find_nearest(own, 40.0)
                if hit is not None:
                    sample_count += 1
                    if delta < candidate["distance_m"]:
                        candidate = {"distance_m": delta, "275_sample_xyz": tuple(own),
                                     "adjacent_sample_xyz": tuple(hit)}
        require(sample_count > 10 and candidate["distance_m"] > .50, f"邻栋间距异常 {folder.name}")
        require(old_hash == digest(path), f"邻栋正在重写，稍后重试 {folder.name}")
        result.append({"part_id": manifest["part_id"], "relative_building": str(folder.relative_to(campus_white)),
                       "blender_sha256": old_hash, "face_overlap_pairs": len(cross), "samples": sample_count,
                       "closest_observed_pair": candidate})
    return result


def main():
    grade = json.loads((HERE / "site_grade.json").read_text(encoding="utf-8"))
    white = reopen("model.blend")
    geometry_cache = {key: (coordinates(obj), topology(obj), obj.users_collection[0].name) for key, obj in white.items()}
    envelope = ["Roof.slab", "Stair.lower.body", "Stair.upper.body", "Stair.mid.land", "L2.gallery.floor"]
    profile_checks = {key: dict(edge_counts(white[key])) for key in envelope}
    require(all(set(metrics) == {2} for metrics in profile_checks.values()), "屋面、楼板或梯段存在开边")
    reports = {
        "passed": True, "part_id": PART, "blender_version": bpy.app.version_string,
        "topology_edges_per_face_count": profile_checks, "doors": entrance_check(white, grade),
        "site": site_check(white, grade), "stair": lower_upper_stair_check(white, grade),
        "continuous_pipes": pipe_size_check(white), "rod_and_plate_connections": rail_connections(white, grade),
        "outdoor_unit_mounts": outdoor_unit_mounts(white),
    }
    colored = reopen("scene.blend")
    reports["files"] = {name: digest(HERE / name) for name in ("model.blend", "scene.blend", "model.json", "evidence.json", "site_handoff.geojson")}
    reports["variants"] = compare_variants(geometry_cache, colored)
    if "--neighbours" in sys.argv:
        reports["neighbor_saved_meshes"] = neighbours(colored)
    json_write(HERE / "独立保存网格回读.json", reports)
    print("275 saved check passed", reports["variants"], "site samples", reports["site"]["public_tie_source_samples"],
          "door count", len(reports["doors"]["room_door_openings"]), "rail joins", reports["rod_and_plate_connections"]["post_to_handrail_rays"],
          flush=True)


if __name__ == "__main__":
    main()
