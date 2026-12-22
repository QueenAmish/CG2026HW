"""Read the saved pavilion terrace and join the exposed stone toe to the lake rim."""

import json
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GROUND_ID = "R10/SITE/GROUND"
WATER_ID = "R10/LAKE/VOLUME"
BODY_ID = "R10.GARDEN.pavilion.terrace.body"
TOE_ID = "R10.GARDEN.pavilion.terrace.wet_toe"
REVISION = "R10-PAVILION-WET-TOE-01"
CENTER = np.asarray((291.25, 338.95))
START, END = 9, 58


def member(scene, cid):
    obj = next((o for o in scene.objects if o.get("component_id") == cid), None)
    if obj is None:
        raise ValueError(f"R10 场地缺少保存构件 {cid}")
    return obj


def xyz_world(obj):
    data = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", data)
    matrix = np.asarray(obj.matrix_world)
    return data.reshape(-1, 3).astype(np.float64) @ matrix[:3, :3].T + matrix[:3, 3]


def triangles(obj):
    obj.data.calc_loop_triangles()
    array = np.empty(len(obj.data.loop_triangles) * 3, dtype=np.int32)
    obj.data.loop_triangles.foreach_get("vertices", array)
    return array.reshape(-1, 3)


def bvh(xyz, faces):
    return BVHTree.FromPolygons(xyz.tolist(), faces.tolist(), all_triangles=True)


def altitude(tree, xy):
    point, _, face, _ = tree.ray_cast((*xy, 48.0), (0., 0., -1.), 70.)
    return (None, None) if point is None else (float(point.z), int(face))


def ground_mesh(scene):
    obj = member(scene, GROUND_ID)
    xyz, tri = xyz_world(obj), triangles(obj)
    if not np.allclose(np.asarray(obj.matrix_world), np.eye(4)):
        raise ValueError("连续地表对象须保持场地的 V01 坐标。")
    return obj, xyz, tri, bvh(xyz, tri)


def terrace_rings(scene):
    obj = member(scene, BODY_ID)
    v = xyz_world(obj)
    rings = v.reshape(8, -1, 3)
    if rings.shape != (8, 80, 3) or not np.allclose(rings[[1, 3, 5], :, 2], [[9.29], [9.79], [10.23]], atol=.001):
        raise ValueError("亭台保存网格的环线或踏面标高与复核样本不符。")
    return obj, rings[[1, 3, 5, 7]]


def water_rim(scene):
    water = member(scene, WATER_ID)
    p = xyz_world(water)
    part = len(p) // 2
    z = float(water["water_display_z_m"])
    top = triangles(water)
    top = top[(top < part).all(1)]
    e = np.sort(np.vstack([top[:, a] for a in ((0, 1), (1, 2), (0, 2))]), axis=1)
    idx, cnt = np.unique(e, axis=0, return_counts=True)
    return z, p[idx[cnt == 1], :2]


def cross(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def hit_rim(p, direction, segments):
    starts = segments[:, 0, :]
    along = segments[:, 1, :] - starts
    delta = starts - p
    det = cross(direction, along)
    with np.errstate(divide="ignore", invalid="ignore"):
        reach = cross(delta, along) / det
        within = cross(delta, direction) / det
    picks = reach[(reach >= .04) & (within >= -1.e-9) & (within <= 1. + 1.e-9) & np.isfinite(reach)]
    return None if not len(picks) else float(min(picks))


def banks(ring, rim):
    out = []
    for i in range(START - 4, END + 6):
        p = ring[i, :2]
        normal = (p - CENTER) / np.linalg.norm(p - CENTER)
        hit = hit_rim(p, normal, rim)
        out.append({"i": i, "edge": p.tolist(), "outflow": normal.tolist(), "dry_gap_m": hit})
    return out


def tread_samples(rings, start=START, end=END):
    data = []
    for j in range(3):
        outer, inner = rings[j], rings[j+1].copy()
        inner[:, 2] = outer[:, 2]
        for i in range(start, end):
            for t in (.07, .28, .5, .72, .93):
                a = (1. - t) * outer[i] + t * outer[i+1]
                b = (1. - t) * inner[i] + t * inner[i+1]
                for w in (.05, .22, .41, .60, .79, .95):
                    data.append((f"tread_{j + 1}", i, (1. - w) * a + w * b))
    top = rings[-1]
    insert = np.asarray((*CENTER, 10.675))
    for i in range(start, end):
        for t in (.12, .46, .80):
            p = top[i] * (1. - t) + top[i+1] * t
            for w in (.06, .26, .46):
                data.append(("upper_deck", i, (1. - w) * p + w * insert))
    return data


def probe_treads(tree, samples):
    out = {}
    for name, index, p in samples:
        xy, z = p[:2], float(p[2])
        elev, _ = altitude(tree, xy)
        if elev is None:
            continue
        out.setdefault(name, []).append({"sector": index, "xyz_m": p.tolist(), "ground_z_m": elev,
                                         "stone_clearance_m": z - elev})
    return out


def diagnoses(scene):
    _, _, _, ground = ground_mesh(scene)
    _, rings = terrace_rings(scene)
    level, rim = water_rim(scene)
    return {"water_display_z_m": level, "rim_to_original_stone": banks(rings[0], rim),
            "samples": probe_treads(ground, tread_samples(rings))}


def eased(t):
    t = max(0.0, min(1.0, t))
    return t*t*(3.0-2.0*t)


def stone_profiles(ring, rim, water_z):
    """Trace the already modeled R10 lake edge, rolling into the land at the two ends."""
    rows = []
    witnesses = []
    for step in range(11*3, 58*3+1):
        i, j = divmod(step, 3)
        s = step / 3.
        p = ring[i, :2]*(1.-j/3.) + ring[i+1, :2]*(j/3.)
        outward = (p - CENTER) / np.linalg.norm(p - CENTER)
        wet = hit_rim(p, outward, rim)
        if wet is None or wet > 3.1:
            continue
        taper = min(eased((s-10.65)/3.05), eased((58.3-s)/5.5))
        width = max(.025, (wet+.025) * taper)
        near_z = 9.235 - .027 * (1.-taper)
        end_z = water_z + .093 + .44*(1.-taper)**1.25
        row = []
        for f, h in ((0., 0.), (.19, .25), (.43, .51), (.72, .83), (.90, 1.), (1., 1.)):
            q = p + (width*f - .105*(1.-f)) * outward
            row.append((*q, near_z*(1.-h)+end_z*h))
        rows.append(row)
        if taper > .999:
            witnesses.append({"sector": s, "rim_xy": (p + wet*outward).tolist(), "toe_relative_to_water_m": end_z-water_z,
                              "toe_width_m": width, "original_gap_m": wet})
    return np.asarray(rows), witnesses


def toe_top_triangles(rows):
    length, breadth, _ = rows.shape
    slices = []
    tags = []
    for u in range(length-1):
        for v in range(breadth-1):
            a = u*breadth + v
            b = (u+1)*breadth + v
            # The exterior direction is to the right when walking the counterclockwise arc.
            slices.extend(((a, a+1, b+1), (a, b+1, b)))
            tags.extend((v, v))
    return rows.reshape(-1, 3), np.asarray(slices, dtype=np.int32), tags


def toe_samples(base, tri):
    table = []
    for t in tri:
        a, b, c = base[t]
        for x, y, z in ((1., 1., 1.), (4., 1., 1.), (1., 4., 1.), (1., 1., 4.)):
            table.append((a*x + b*y + c*z) / (x+y+z))
    return table


def barycentric(coords, xy):
    a, b, c = coords
    u, v = b-a, c-a
    denominator = cross(u, v)
    if abs(denominator) < 1.e-10:
        return None
    p = xy-a
    s, t = cross(p, v) / denominator, cross(u, p) / denominator
    w = np.maximum(0., (1.-s-t, s, t))
    return w / np.sum(w)


def lower_ground(xyz, tri, ground, original_samples, toe):
    raw = []
    for p, offset in [*((p, .020) for _, _, p in original_samples), *((p, .020) for p in toe)]:
        grade, hit = altitude(ground, p[:2])
        if grade is None or grade <= p[2]-offset:
            continue
        indexes = tri[hit]
        weights = barycentric(xyz[indexes, :2], p[:2])
        if weights is None:
            continue
        # Leave the dry southern shoulder independent of the lowered front edge.
        sites = xyz[indexes, :2] - CENTER
        angle = np.degrees(np.arctan2(sites[:, 1], sites[:, 0])) % 360.0
        allowed = (angle <= 219.) | (angle >= 352.)
        available = weights * allowed
        size = np.dot(weights, available)
        if size >= .04:
            raw.append((float(p[2]-offset), indexes, weights, available / size))
    z = xyz[:, 2].copy()
    for target, indexes, weights, direction in sorted(raw, key=lambda x:x[0]):
        amount = np.dot(z[indexes], weights)-target
        if amount > .0001:
            z[indexes] -= amount*direction
    return z, len(raw)


def update_surface(ground, xyz, tri, lower):
    old = xyz[:, 2]
    new_coords = xyz.copy()
    new_coords[:, 2] = lower
    d = old - lower
    changed_faces = tri[np.max(d[tri], axis=1) > .00004]
    triangles_xy = xyz[changed_faces, :2]
    areas = abs(cross(triangles_xy[:,1]-triangles_xy[:,0], triangles_xy[:,2]-triangles_xy[:,0]))/2.
    volume = np.dot(areas, d[changed_faces].mean(axis=1))
    ground.data.vertices.foreach_set("co", new_coords.astype(np.float32).ravel())
    ground.data.update()
    vertices = np.unique(changed_faces)
    return bvh(new_coords, tri), {"vertices_changed": int(np.sum(d > .00004)), "triangles_affected": int(len(changed_faces)),
                                  "xy_bounds_m": [xyz[vertices, :2].min(0).tolist(), xyz[vertices, :2].max(0).tolist()],
                                  "cut_volume_m3": float(volume), "fill_volume_m3": 0.0, "maximum_cut_m": float(max(d))}


def make_toe(scene, top, faces, tags, ground):
    count = len(top)
    bottom = []
    for x, y, z in top:
        actual, _ = altitude(ground, (x, y))
        fit = z-.29 if actual is None else min(z-.17, actual-.075)
        bottom.append((x, y, fit))
    face_list = [tuple(face) for face in faces]
    perimeter = {}
    for face in face_list:
        for a, b in zip(face, (*face[1:], face[0]), strict=True):
            if (b,a) in perimeter:
                del perimeter[(b,a)]
            else:
                perimeter[(a,b)] = True
    base = [tuple(k+count for k in reversed(face)) for face in face_list]
    edge = [(b, a, a+count,b+count) for a,b in perimeter]
    new = bpy.data.meshes.new("亭台 · 闭合贴水石脚和压顶外沿")
    new.from_pydata([*top.tolist(), *bottom], [], [*face_list, *base, *edge])
    new.update()
    if new.validate(verbose=False):
        raise ValueError("亭台新石脚网格的保存面异常。")
    for label in ("含湿苔痕石脚", "荫灰花岗岩", "岚灰花岗岩"):
        new.materials.append(bpy.data.materials["R10 园林 · " + label])
    new.polygons.foreach_set("material_index", [0 if tag >= 3 else 1 if tag < 2 else 2 for tag in tags]+[0]*(len(base)+len(edge)))
    obj = bpy.data.objects.new(new.name, new)
    obj["part_id"] = "SYSU-SC-R10-SITE-SONGYUAN"
    obj["entity_id"] = "SYSU-SC-R10-SITE-PAVILION"
    obj["component_id"] = TOE_ID
    obj["geometry_revision"] = REVISION
    obj["evidence_state"] = "photo_estimated"
    obj["source_ids"] = "G-LAKE-FRONT, G-R04"
    owner = member(scene, BODY_ID).users_collection[0]
    owner.objects.link(obj)
    occurrences = np.empty(len(new.loops), dtype=np.int32)
    new.loops.foreach_get("edge_index", occurrences)
    if not np.all(np.bincount(occurrences, minlength=len(new.edges)) == 2):
        raise ValueError("新石脚体未闭合。")
    return obj


def covered_by_stone(x, y, from_z, radius, meshes):
    positions = ((x,y), (x+radius,y), (x-radius,y), (x,y+radius), (x,y-radius))
    for p in positions:
        for stone in meshes:
            elevation, _ = altitude(stone, p)
            if elevation is not None and elevation > from_z - .018:
                return True
    return False


def keep_grass(scene, old, new, bounds, meshes):
    fixes = []
    (x0,y0),(x1,y1) = bounds

    def close(x,y):
        return x0-.24 <= x <= x1+.24 and y0-.24 <= y <= y1+.24

    for obj in scene.objects:
        cid = obj.get("component_id", "")
        if obj.type != "MESH":
            continue
        if cid.startswith("R10.COVER."):
            mesh = obj.data
            co = np.empty(len(mesh.vertices)*3, dtype=np.float32)
            mesh.vertices.foreach_get("co", co)
            point = co.reshape(-1,3)
            keep = np.empty(len(point), dtype=bool)
            mesh.attributes["gc_keep"].data.foreach_get("value", keep)
            lowered, covered = 0, 0
            for i, (x,y,z) in enumerate(point):
                if not keep[i] or not close(x,y):
                    continue
                if covered_by_stone(x,y,z,.087,meshes):
                    keep[i] = False
                    covered +=1
                    continue
                before, _ = altitude(old,(x,y))
                after, _ = altitude(new,(x,y))
                if before is not None and after is not None and abs(after-before) > .00008:
                    point[i,2] += after-before
                    lowered += 1
            if covered or lowered:
                mesh.vertices.foreach_set("co", point.ravel())
                mesh.attributes["gc_keep"].data.foreach_set("value", keep)
                mesh.update()
                fixes.append({"id": cid, "hidden_clumps": covered, "reseated_clumps": lowered})
        elif (cid.startswith("R10.GARDEN.plants.") or cid == "R10.GARDEN.shore.herbs.wet_joints"):
            mesh = obj.data
            co = np.empty(len(mesh.vertices)*3, dtype=np.float32)
            mesh.vertices.foreach_get("co", co)
            point = co.reshape(-1,20,3)
            hidden = []
            lowered = 0
            for i, (x,y,z) in enumerate(point[:,1,:]):
                if not close(x,y):
                    continue
                reach = float(np.linalg.norm(point[i,:,:2] - (x,y), axis=1).max())
                if covered_by_stone(x,y,z,reach,meshes):
                    hidden.extend(range(20*i,20*i+20))
                    continue
                before, _ = altitude(old,(x,y))
                after, _ = altitude(new,(x,y))
                if before is not None and after is not None and abs(after-before) > .00008:
                    point[i,:,2] += after-before
                    lowered += 1
            if hidden:
                group=obj.vertex_groups.new(name="亭岸石脚草叶避让")
                group.add(hidden,1.0,'REPLACE')
                guard=obj.modifiers.new("隐藏石脚下的原草叶","MASK")
                guard.vertex_group=group.name
                guard.invert_vertex_group=True
            if hidden or lowered:
                mesh.vertices.foreach_set("co",point.ravel())
                mesh.update()
                fixes.append({"id": cid, "hidden_original_blades": len(hidden)//20, "reseated_original_blades": lowered})
    return fixes


def refit(scene):
    """Fit the visible terrace edges after the road and turf passes."""
    if scene.get("r10_pavilion_toe_revision") == REVISION:
        return json.loads(scene["r10_pavilion_toe_receipt"])
    ground, xyz, tri, before = ground_mesh(scene)
    original, rings = terrace_rings(scene)
    level, rim = water_rim(scene)
    profiles, witness = stone_profiles(rings[0], rim, level)
    toe_xyz, toe_faces, toe_tags = toe_top_triangles(profiles)
    samples = tread_samples(rings)
    new_probes = toe_samples(toe_xyz, toe_faces)
    lower, constraints = lower_ground(xyz, tri, before, samples, new_probes)
    after, volumes = update_surface(ground, xyz, tri, lower)
    toe = make_toe(scene, toe_xyz, toe_faces, toe_tags, after)
    guard_meshes = (bvh(toe_xyz, toe_faces), bvh(xyz_world(original), triangles(original)))
    stone_lo, stone_hi = toe_xyz[:,:2].min(0), toe_xyz[:,:2].max(0)
    combined = [np.minimum(stone_lo, volumes["xy_bounds_m"][0]), np.maximum(stone_hi, volumes["xy_bounds_m"][1])]
    vegetation = keep_grass(scene, before, after, combined, guard_meshes)
    old_points, new_points = probe_treads(before,samples), probe_treads(after,samples)
    clearance = {}
    for key in old_points:
        unfit = [r["stone_clearance_m"] for r in old_points[key]]
        fit = [r["stone_clearance_m"] for r in new_points[key]]
        clearance[key] = {"probes": len(fit), "buried_before": sum(z < 0.0 for z in unfit), "buried_after": sum(z < -.002 for z in fit),
                          "worst_before_m": min(unfit), "worst_after_m": min(fit)}
    apron_fit = probe_treads(after, [("wet_toe", i, p) for i,p in enumerate(new_probes)])
    apron_gap = [p["stone_clearance_m"] for p in apron_fit["wet_toe"]]
    result = {"revision": REVISION, "new_component": toe["component_id"], "water_display_z_m": level,
              "constraints_applied": constraints, "terra_surface": volumes, "original_treads": clearance,
              "new_toe_surface": {"witnesses_at_the_fixed_waterline": witness, "support_probes": len(apron_gap),
                                  "minimum_stone_exposure_m": min(apron_gap), "buried_probe_count": sum(z < -.002 for z in apron_gap)},
              "grass_adjustments": vegetation}
    scene["r10_pavilion_toe_revision"] = REVISION
    scene["r10_pavilion_toe_receipt"] = json.dumps(result, ensure_ascii=False, allow_nan=False)
    bpy.context.view_layer.update()
    return result
