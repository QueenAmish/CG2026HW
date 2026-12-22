"""In-place V01 elevation refit of the 371 and 359 contacts in the R10 assembly."""

import json
import math
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
V02 = ROOT.parent
REVISION = "R10-CONTACT-371-359-R02"
BASELINE = ROOT / "场地" / "园路与场地.npz"
GROUND_ID = "R10/SITE/GROUND"
ALUMNI_ORIGIN = (339.16823322178413, 363.22559430530106)
ALUMNI_YAW = math.radians(20.45)
ALUMNI_LOCAL = (-3.17, 0.0, 16.48, 12.34)
WALK_CENTER = 8.19
EPSILON = .00007


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def matrix_coords(obj):
    xyz = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", xyz)
    local = xyz.reshape(-1, 3).astype(np.float64)
    mat = np.asarray(obj.matrix_world)
    return local @ mat[:3, :3].T + mat[:3, 3]


def original_coords(obj):
    xyz = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", xyz)
    return xyz.reshape(-1, 3)


def triangles(obj):
    obj.data.calc_loop_triangles()
    arr = np.empty(len(obj.data.loop_triangles) * 3, dtype=np.int32)
    obj.data.loop_triangles.foreach_get("vertices", arr)
    return arr.reshape(-1, 3)


def ground_tree(vertices, faces):
    return BVHTree.FromPolygons(vertices.tolist(), faces.tolist(), all_triangles=True)


def altitude(tree, xy):
    point, _, _, _ = tree.ray_cast((*xy, 60.0), (0, 0, -1), 110.0)
    return None if point is None else float(point.z)


def smooth01(x):
    t = np.clip(x, 0, 1)
    return t * t * (3.0 - 2.0 * t)


def alumni_uv(x, y):
    dx, dy = x - ALUMNI_ORIGIN[0], y - ALUMNI_ORIGIN[1]
    c, s = math.cos(ALUMNI_YAW), math.sin(ALUMNI_YAW)
    return c * dx + s * dy, -s * dx + c * dy


def alumni_xy(u, v):
    c, s = math.cos(ALUMNI_YAW), math.sin(ALUMNI_YAW)
    return ALUMNI_ORIGIN[0] + c * u - s * v, ALUMNI_ORIGIN[1] + s * u + c * v


def alumni_target(vertices):
    """Seat the retained deck and sill while returning to the side slopes."""
    x, y, original = vertices.T
    u, v = alumni_uv(x, y)
    lo, south, hi, north = ALUMNI_LOCAL
    du = np.maximum.reduce((lo - u, u - hi, np.zeros_like(u)))
    dv = np.maximum.reduce((south - v, v - north, np.zeros_like(v)))
    d = np.hypot(du, dv)
    # The sunny south lawn rises about 1.1 m beyond the house. Give it the longest transition.
    width = 4.20 + 2.65 * smooth01((2.80 - v) / 2.80) + .55 * smooth01((-3.20 - u) / 3.30)
    weight = 1.0 - smooth01((d - .77) / width)
    sill = 9.35 + .020 * (.50 - np.clip(v / 12.34, 0.0, 1.0))
    grade = original + weight * (sill - original)

    # Use the retained west walkway's actual slope. Protect its two short steps and straight edges.
    approach_margin = abs(v - WALK_CENTER)
    lateral = 1.0 - smooth01((approach_margin - 1.21) / .78)
    long = smooth01((u + 13.0) / 1.05) * (1.0 - smooth01((u + 3.32) / .33))
    travel = 9.24 + .0235 * np.maximum(0.0, -3.75 - u)
    tread_floor = travel - .027
    approach_weight = lateral * long
    result = grade + approach_weight * (tread_floor - grade)

    # The former toe is on exposed grass beside a shallow tread. Continue its low shoulder under the nosing.
    lower_span = (u >= -4.03) & (u <= -3.31) & (approach_margin <= 1.17)
    result[lower_span] = np.minimum(result[lower_span], 9.215)
    return result


def close_alumni_seam(xyz, faces, codes, proposed):
    """Match elevations along paired, overlapping 13/120 projection edges without moving their XY."""
    combinations = ((0, 1), (1, 2), (2, 0))
    edge_list = np.sort(np.vstack([faces[:, pair] for pair in combinations]), axis=1)
    edges, first, edge_count = np.unique(edge_list, axis=0, return_index=True, return_counts=True)
    edge_codes = np.tile(codes, len(combinations))[first]
    # Exact region of the inherited 371 platform seam read from the western lawn ray hits.
    corners = xyz[edges, :2]
    x, y = corners.transpose(2, 0, 1)
    near = ((x >= 326.) & (x <= 335.5) & (y >= 360.5) & (y <= 369.7)).all(axis=1)
    boundary = (edge_count == 1) & near
    side_a = edges[boundary & (edge_codes == 13)]
    side_b = edges[boundary & (edge_codes == 120)]
    ends = xyz[side_b, :2]
    constraints = []
    for edge in side_a:
        a, b = xyz[edge, :2]
        axis = b - a
        length = np.linalg.norm(axis)
        offset = ends - a
        separation = np.abs(axis[0] * offset[:, :, 1] - axis[1] * offset[:, :, 0]).max(axis=1) / length
        projection = (offset @ axis) / length**2
        lo = np.maximum(0., projection.min(axis=1))
        hi = np.minimum(1., projection.max(axis=1))
        for j in np.flatnonzero((separation < .00010) & ((hi - lo) * length > .011)):
            ids = [*edge, *side_b[j]]
            other_start, other_end = ends[j]
            delta = other_end - other_start
            for span in (lo[j], hi[j]):
                p = a + span * axis
                target = float(np.clip(np.dot(p - other_start, delta) / np.dot(delta, delta), 0., 1.))
                constraints.append((ids, [1 - span, span, target - 1, -target]))
    if not constraints:
        raise ValueError("未能定位 371 岸侧草地 13/120 材质边界的重合投影边。")
    used = np.unique([ids for ids, _ in constraints])
    positions = {ix: j for j, ix in enumerate(used)}
    matrix = np.zeros((len(constraints), len(used)))
    for row, (ids, values) in enumerate(constraints):
        np.add.at(matrix[row], [positions[i] for i in ids], values)
    starting = proposed[used]
    gaps = matrix @ starting
    u, v = alumni_uv(xyz[used, 0], xyz[used, 1])
    protects_deck = (u >= -3.24) & (u <= .16) & (v >= -.12) & (v <= 12.44)
    weights = np.where(protects_deck, .16, 1.)
    adjustment = weights * np.linalg.lstsq(matrix * weights, -gaps, rcond=.0003)[0]
    fixed = proposed.copy()
    fixed[used] += adjustment
    final_gaps = matrix @ fixed[used]
    maximum_gap = float(np.max(abs(final_gaps)))
    if maximum_gap > .001 or np.max(abs(adjustment)) > .15:
        raise ValueError("371 草地继承竖缝的有限高程协调超出容差。")
    return fixed, {"matched_segments": len(constraints) // 2, "vertices_in_constraints": len(used),
                   "xy_bounds_m": measurable_bounds(xyz, used),
                   "largest_residual_step_before_weld_m": float(np.max(abs(gaps))),
                   "largest_residual_step_after_weld_m": maximum_gap,
                   "greatest_local_adjustment_m": float(np.max(abs(adjustment)))}


def saved_part(scene, part, key):
    obj = next((x for x in scene.objects if x.type == "MESH" and x.get("component_id") == key
                and x.get("part_id", "").endswith(part)), None)
    if obj is None:
        raise ValueError(f"缺少 R10 建筑保存构件 {part}/{key}")
    return obj


def section_limits(obj, x_stations, target_z):
    """Recover station ends directly from the upper saved horizontal triangles."""
    vertices = matrix_coords(obj)
    top = vertices[triangles(obj)]
    top = top[np.max(np.abs(top[:, :, 2] - target_z), axis=1) < .002]
    lower = np.full(len(x_stations), np.inf)
    upper = np.full(len(x_stations), -np.inf)
    for tri in top:
        for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            dx = b[0] - a[0]
            if abs(dx) < 1.e-9:
                continue
            lo, hi = sorted((a[0], b[0]))
            inside = (lo <= x_stations) & (x_stations <= hi)
            y = a[1] + (x_stations[inside] - a[0]) * (b[1] - a[1]) / dx
            lower[inside] = np.minimum(lower[inside], y)
            upper[inside] = np.maximum(upper[inside], y)
    filled = np.isfinite(lower)
    if sum(filled) < 10:
        raise ValueError(f"构件 {obj.name} 无法从保存踏面求得轮廓")
    x = x_stations[filled]
    return np.interp(x_stations, x, lower[filled]), np.interp(x_stations, x, upper[filled])


def songtao_profile(scene):
    stairs = saved_part(scene, "000278", "south-steps")
    landing = saved_part(scene, "000278", "south-entrance-platform")
    v = matrix_coords(stairs)
    lowest = v[abs(v[:, 2] - 13.15) < .002]
    x0 = lowest[:, 0].min()
    x1 = lowest[:, 0].max()
    points = np.linspace(x0 + .003, x1 - .003, num=int((x1 - x0) / .15) + 1)
    tread, _ = section_limits(stairs, points, 13.15)
    high, _ = section_limits(stairs, points, 13.45)
    _, deck = section_limits(landing, points, 13.45)
    return points, tread, high, deck


def songtao_target(vertices, profile):
    x, y, original = vertices.T
    pts, toe, high, inner = profile
    lead = np.interp(x, pts, toe)
    top_step = np.interp(x, pts, high)
    rear = np.interp(x, pts, inner)
    south = np.maximum(0.0, lead - y)
    north = np.maximum(0.0, y - rear)
    end = np.maximum.reduce((pts[0] - x, x - pts[-1], np.zeros_like(x)))
    width = np.sqrt((south / 7.7)**2 + (north / 2.85)**2 + (end / 3.95)**2)
    weight = 1.0 - smooth01((width - .115) / .885)
    base_trend = smooth01((y - lead + .15) / np.maximum(top_step - lead + .13, .56))
    rear_trend = smooth01((y - top_step + .11) / np.maximum(rear - top_step + .11, .52))
    target = 13.012 + .123 * base_trend + .073 * rear_trend - .019 * np.minimum(south, 5.0)
    return original + weight * (target - original)


def measurable_bounds(vertices, indexes):
    local = vertices[indexes]
    return [local[:, :2].min(axis=0).tolist(), local[:, :2].max(axis=0).tolist()] if len(local) else None


def face_integral(a, b, c, ds):
    u, v = b - a, c - a
    return abs(u[0] * v[1] - u[1] * v[0]) * float(sum(ds)) / 6


def positive_clip(xy, delta):
    polygon = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        p, za = xy[a], delta[a]
        q, zb = xy[b], delta[b]
        if za >= 0.0:
            polygon.append((p, za))
        if (za > 0.0 and zb < 0.0) or (za < 0.0 and zb > 0.0):
            polygon.append((p + (q - p) * za / (za - zb), 0.0))
    return sum(face_integral(polygon[0][0], polygon[i][0], polygon[i + 1][0],
                             (polygon[0][1], polygon[i][1], polygon[i + 1][1])) for i in range(1, len(polygon) - 1))


def earthwork(vertices, faces, change):
    changed = np.flatnonzero(abs(change) > EPSILON)
    select = np.any(abs(change[faces]) > EPSILON, axis=1)
    active = faces[select]
    v = vertices[active, :2]
    d = change[active]
    a, b = v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]
    area = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2
    net = area * d.mean(axis=1)
    above = (d >= 0.0).all(axis=1)
    mixed = ~(above | (d <= 0.0).all(axis=1))
    fill = sum(net[above]) + sum(positive_clip(cell, value) for cell, value in zip(v[mixed], d[mixed], strict=True))
    cut = float(fill - sum(net))
    return {"affected_vertices": len(changed), "affected_faces": int(sum(select)),
            "changed_vertex_bounds_xy_m": measurable_bounds(vertices, changed),
            "transition_triangle_bounds_xy_m": measurable_bounds(vertices, np.unique(active)),
            "triangle_area_m2": float(sum(area)), "cut_m3": max(0., cut), "fill_m3": float(fill),
            "max_cut_m": float(max(0, -min(change))), "max_fill_m": float(max(0, max(change)))}


def tree_delta(bvh_old, bvh_new, point):
    z0 = altitude(bvh_old, point)
    z1 = altitude(bvh_new, point)
    if z0 is None or z1 is None:
        return 0.0, z0, z1
    return z1 - z0, z0, z1


def bounds_include(bounds, xy):
    if bounds is None:
        return False
    (x0, y0), (x1, y1) = bounds
    return x0 <= xy[0] <= x1 and y0 <= xy[1] <= y1


def relevant(xy, bounds):
    return any(bounds_include(b, xy) for b in bounds)


def updates_for_roots(scene, old_tree, new_tree, bounds):
    updates = []
    for obj in scene.objects:
        part = obj.get("part_id", "")
        if obj.type != "EMPTY" or obj.parent or not part.startswith(("R10-TREES", "R10-UNDERSTORY")):
            continue
        pos = tuple(obj.matrix_world.translation)
        if not relevant(pos, bounds) or obj.get("zone") in {"PH", "CT"}:
            continue
        change, old, new = tree_delta(old_tree, new_tree, pos[:2])
        if abs(change) < EPSILON:
            continue
        features = {"object": obj.name, "id": obj.get("id", obj.get("entity_id", obj.name)),
                    "original_root_xyz_m": pos, "fitted_root_xyz_m": [*pos[:2], pos[2] + change],
                    "delta_z_m": change, "support_z_before_m": old, "support_z_after_m": new}
        updates.append((obj, change, features))
    return updates


def garden_adjustments(scene, old_tree, new_tree, bounds):
    """Move existing grass per closed blade, road edging per vertex, and lamps as rigid items."""
    garden = read(ROOT / "园林" / "构件与坐标.json")
    supported = {record["component_id"]: record for record in garden["support_contacts"] if record["role"] == "R09_ground"}
    adjustments = []
    for obj in scene.objects:
        cid = obj.get("component_id", "")
        if obj.type != "MESH" or not cid.startswith("R10.GARDEN."):
            continue
        if cid.startswith("R10.GARDEN.plants."):
            data = original_coords(obj)
            if len(data) % 20 or not np.allclose(np.asarray(obj.matrix_world), np.eye(4)):
                raise ValueError(f"无法识别闭合草叶的保存网格分段 {cid}")
            groups = data.reshape(-1, 20, 3)
            roots = groups[:, 1, :2].copy()
            values = np.zeros(len(roots))
            for j, p in enumerate(roots):
                if relevant(p, bounds):
                    values[j] = tree_delta(old_tree, new_tree, p)[0]
            if not np.any(abs(values) > EPSILON):
                continue
            groups[:, :, 2] += values[:, np.newaxis]
            record = {"id": cid, "mode": "individual blade roots", "blades": int(np.count_nonzero(abs(values) > EPSILON)),
                      "minimum_delta_m": float(min(values)), "maximum_delta_m": float(max(values))}
            adjustments.append((obj, data, record))
        elif cid.startswith("R10.GARDEN.alumni.west.flush."):
            data = original_coords(obj)
            if not np.allclose(np.asarray(obj.matrix_world), np.eye(4)):
                raise ValueError(f"不可对旋转后的路缘取世界坐标 {cid}")
            values = np.asarray([tree_delta(old_tree, new_tree, p)[0] for p in data[:, :2]])
            if not np.any(abs(values) > EPSILON):
                continue
            data[:, 2] += values
            record = {"id": cid, "mode": "edge stones and bedding", "vertices_changed": int(np.count_nonzero(abs(values) > EPSILON)),
                      "minimum_delta_m": float(min(values)), "maximum_delta_m": float(max(values))}
            adjustments.append((obj, data, record))
        elif cid in supported:
            p = supported[cid]["xy_m"]
            if not relevant(p, bounds):
                continue
            delta, original, fitted = tree_delta(old_tree, new_tree, p)
            if abs(delta) > EPSILON:
                data = original_coords(obj)
                data[:, 2] += delta
                record = {"id": cid, "mode": "rigid change at footing", "anchor_xy_m": p, "delta_z_m": delta,
                          "original_ground_z_m": original, "fitted_ground_z_m": fitted}
                adjustments.append((obj, data, record))
    return adjustments


def ground_identification(ground, world):
    if ground.get("component_id") != GROUND_ID or not np.allclose(np.asarray(ground.matrix_world), np.eye(4)):
        raise ValueError("R10 地表应保持 V01 世界原点与单位变换。")
    with np.load(BASELINE) as data:
        expected, original_faces = data["vertices"], data["faces"]
    faces, codes = original_faces[:, :3], original_faces[:, 3]
    if world.shape != expected.shape or np.max(np.abs(world - expected)) > .00004:
        raise ValueError("输入顶点偏离已冻结的 R10 园路地形。")
    saved = triangles(ground)
    if saved.shape != faces.shape or not np.array_equal(saved, faces):
        raise ValueError("R10 连续地表保存面与冻结三角面索引不同。")
    return faces, codes


def refit(ground, scene):
    """Refit exactly the existing R10 ground in-place and return the application receipt."""
    if ground.get("contact_refit_revision") == REVISION:
        return json.loads(scene["contact_refit_summary"])
    xyz = matrix_coords(ground)
    faces, codes = ground_identification(ground, xyz)
    prior = xyz[:, 2].copy()
    alumni, seam = close_alumni_seam(xyz, faces, codes, alumni_target(xyz))
    songtao = songtao_target(xyz, songtao_profile(scene))
    da, ds = alumni - prior, songtao - prior
    if np.any((np.abs(da) > EPSILON) & (np.abs(ds) > EPSILON)):
        raise ValueError("两处接合范围重叠。")
    da[abs(da) < EPSILON] = 0.0
    ds[abs(ds) < EPSILON] = 0.0
    quantities = {"371": earthwork(xyz, faces, da), "359-south": earthwork(xyz, faces, ds)}
    bounds = [r["transition_triangle_bounds_xy_m"] for r in quantities.values()]
    after = xyz.copy()
    after[:, 2] += da + ds
    old_tree, new_tree = ground_tree(xyz, faces), ground_tree(after, faces)
    roots = updates_for_roots(scene, old_tree, new_tree, bounds)
    garden = garden_adjustments(scene, old_tree, new_tree, bounds)

    ground.data.vertices.foreach_set("co", after.astype(np.float32).ravel())
    ground.data.update()
    for obj, change, item in roots:
        obj.location.z += change
        if "root_z_display" in obj:
            obj["root_z_display"] = float(obj["root_z_display"]) + change
        obj["r10_ground_shift_m"] = change
    for obj, data, item in garden:
        obj.data.vertices.foreach_set("co", data.ravel())
        obj.data.update()
    ground["contact_refit_revision"] = REVISION
    bpy.context.view_layer.update()
    receipt = {"revision": REVISION, "ground_component_id": GROUND_ID, "original_vertices": len(xyz),
               "original_triangles": len(faces), "topology_or_xy_changes": 0,
               "earthwork": quantities, "alumni_inherited_edge": seam,
               "tree_anchors": [x[2] for x in roots], "garden_adjustments": [x[2] for x in garden]}
    scene["contact_refit_summary"] = json.dumps(receipt, ensure_ascii=False, allow_nan=False)
    return receipt
