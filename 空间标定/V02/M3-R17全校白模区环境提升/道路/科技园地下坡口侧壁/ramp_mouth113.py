"""Reversible five-part terrain relief for the signed 705 basement routes."""

from hashlib import sha256
import json
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
FRAME = HERE.parents[2] / "全校高精度白模/批次23/000113_中大科技园二期/骨架尺度与坐标.json"
KEY = "CAMPUS/TERRAIN/-3/-2/0"
ANCHOR = "E-03 N-02 · 接地与绿地"
MARK = "r171_000113_open_route_faces"
GROUP = "R17.1 · 705 地库三处通路收口"
PREFIX = "R171/000113/BASEMENT-APPROACH/"
TAG = "r171_base_113_relief"
GEOMETRY = "upper and lower ramp thresholds and two B2 stair thresholds"
SLOPE = 3.4 / 20.6
FRAME_DATA = json.loads(FRAME.read_text(encoding="utf-8"))
ORIGIN = np.array(FRAME_DATA["world_origin_sw"])
BASIS = np.array((FRAME_DATA["east_u_dir"], FRAME_DATA["north_v_dir"]))


def to_local(points):
    value = np.array(points, dtype=float, copy=True)
    value[..., :2] = (value[..., :2] - ORIGIN) @ BASIS.T
    return value


def to_world(points):
    value = np.array(points, dtype=float, copy=True)
    value[..., :2] = ORIGIN + value[..., :2] @ BASIS
    return value


def volume(u0, v0, u1, v1, low, high, slope=0.):
    return np.array(((1., 0., 0., -u0), (-1., 0., 0., u1), (0., 1., 0., -v0), (0., -1., 0., v1),
                     (-slope, 0., 1., -low + slope * u0), (0., 0., -1., high)))


CUTS = {
    "ramp_B2_ceiling_side": volume(18.438, 17.188, 18.5, 21.332, 7.293, 10.361),
    "ramp_deck_and_cheeks": volume(18.5, 17.188, 39.1, 21.332, 7.293, 12.411, SLOPE),
    "ramp_B1_lip": volume(39.1, 17.188, 39.164, 21.332, 10.693, 12.411),
    "east_stair_below_B1": volume(64.43, 14.012, 66.258, 14.1, 7.291, 10.361),
    "east_stair_within_opening": volume(64.43, 14.1, 66.258, 14.178, 7.291, 12.411),
    "west_stair_below_B1": volume(.41, 8.2, 2.313, 8.288, 7.291, 10.361),
    "west_stair_within_opening": volume(.41, 8.116, 2.313, 8.2, 7.291, 12.411),
}


def carrier(scene):
    chosen = [o for o in scene.objects if o.type == "MESH" and not o.hide_render
              and (o.get("component_id") == KEY or o.get("feature_id") == KEY or o.get("stable_id") == KEY or o.name == ANCHOR)]
    if len(chosen) != 1:
        raise ValueError("The active 705 public ground carrier cannot be uniquely identified")
    return chosen[0]


def points_in_host(obj):
    vals = np.empty((len(obj.data.vertices), 3), dtype=np.float32)
    obj.data.vertices.foreach_get("co", vals.ravel())
    pose = np.asarray(obj.matrix_world, dtype=float)
    return to_local(vals @ pose[:3, :3].T + pose[:3, 3])


def mesh_fingerprint(obj):
    mark = sha256()
    for data, attr, width, dtype in ((obj.data.vertices, "co", 3, np.float32), (obj.data.loops, "vertex_index", 1, np.int32),
                                    (obj.data.polygons, "material_index", 1, np.int32), (obj.data.polygons, "loop_total", 1, np.int32),
                                    (obj.data.attributes["source_surface_code"].data, "value", 1, np.int32)):
        buf = np.empty(len(data) * width, dtype=dtype)
        data.foreach_get(attr, buf)
        mark.update(buf.tobytes())
    mark.update(np.asarray(obj.matrix_world, dtype=np.float64).tobytes())
    return mark.hexdigest()


def split(poly, plane):
    values = poly[:, :3] @ plane[:3] + plane[3]
    inside, outside = [], []
    for i in range(len(poly)):
        j = (i + 1) % len(poly)
        a, b = values[i], values[j]
        (inside if a >= 0. else outside).append(poly[i])
        if (a < 0.) != (b < 0.):
            cross = poly[i] + a / (a - b) * (poly[j] - poly[i])
            inside.append(cross)
            outside.append(cross)
    return np.asarray(inside), np.asarray(outside)


def area(poly):
    if len(poly) < 3:
        return 0.
    xyz = poly[:, :3] - poly[0, :3]
    return np.linalg.norm(np.cross(xyz, np.roll(xyz, -1, axis=0)).sum(axis=0)) * .5


def subtract(poly, planes):
    remainder = poly
    kept = []
    for plane in planes:
        remainder, outside = split(remainder, plane)
        if area(remainder) <= 1e-9:
            return [poly], 0.
        if area(outside) > 1e-9:
            kept.append(outside)
    return kept, area(remainder)


def patch_triangles(tile):
    mesh = tile.data
    mesh.calc_loop_triangles()
    vertices = points_in_host(tile)
    tris = np.empty((len(mesh.loop_triangles), 3), dtype=np.int32)
    ids = np.empty(len(tris), dtype=np.int32)
    mesh.loop_triangles.foreach_get("vertices", tris.ravel())
    mesh.loop_triangles.foreach_get("polygon_index", ids)
    points = vertices[tris]
    bounds = np.asarray((points.min(1), points.max(1)))
    volume_candidates = {}
    for name, plane in CUTS.items():
        u0, v0, u1, v1 = -plane[0, 3], -plane[2, 3], plane[1, 3], plane[3, 3]
        volume_candidates[name] = set(np.flatnonzero((bounds[1, :, 0] > u0) & (bounds[0, :, 0] < u1)
                                                      & (bounds[1, :, 1] > v0) & (bounds[0, :, 1] < v1) & (bounds[1, :, 2] > 7.29)))
    stats = {name: {"removed_area_m2": 0., "triangles": 0} for name in CUTS}
    affected, leftovers = set(), {}
    for ti in sorted(set().union(*volume_candidates.values())):
        pieces = [np.column_stack((points[ti], np.eye(3)))]
        edited = False
        for name, planes in CUTS.items():
            if ti not in volume_candidates[name]:
                continue
            cut = [subtract(poly, planes) for poly in pieces]
            quantity = sum(removed for _, removed in cut)
            if quantity <= 1e-9:
                continue
            stats[name]["removed_area_m2"] += quantity
            stats[name]["triangles"] += 1
            pieces = [poly for remaining, _ in cut for poly in remaining]
            edited = True
        if edited:
            affected.add(int(ids[ti]))
            leftovers[ti] = pieces
    kept = []
    for ti, face in enumerate(ids):
        if int(face) not in affected:
            continue
        tri = mesh.loop_triangles[ti]
        polys = leftovers.get(ti, [np.column_stack((points[ti], np.eye(3)))])
        kept.extend((int(face), tuple(tri.vertices), tuple(tri.loops), poly) for poly in polys)
    if any(data["triangles"] < 1 for data in stats.values()) or not 25 <= len(affected) <= 1600:
        raise ValueError(f"The signed 705 terrain no longer matches these exact threshold strips: {stats}")
    return sorted(affected), kept, stats


def make_geo_nodes(tile):
    nodes = bpy.data.node_groups.new(GROUP + " · 原面显示", "GeometryNodeTree")
    for direction in ("INPUT", "OUTPUT"):
        nodes.interface.new_socket(name="Geometry", in_out=direction, socket_type="NodeSocketGeometry")
    original = nodes.nodes.new("NodeGroupInput")
    final = nodes.nodes.new("NodeGroupOutput")
    named = nodes.nodes.new("GeometryNodeInputNamedAttribute")
    named.data_type = "BOOLEAN"
    named.inputs["Name"].default_value = MARK
    delete = nodes.nodes.new("GeometryNodeDeleteGeometry")
    delete.domain = "FACE"
    nodes.links.new(original.outputs["Geometry"], delete.inputs["Geometry"])
    nodes.links.new(named.outputs["Attribute"], delete.inputs["Selection"])
    nodes.links.new(delete.outputs["Geometry"], final.inputs["Geometry"])
    modifier = tile.modifiers.new(MARK, "NODES")
    modifier.node_group = nodes
    while tile.modifiers.find(MARK) > 0:
        tile.modifiers.move(tile.modifiers.find(MARK), 0)


def make_component(collection, suffix, mesh):
    obj = bpy.data.objects.new(mesh.name, mesh)
    collection.objects.link(obj)
    obj["component_id"] = PREFIX + suffix
    obj["part_id"] = "SYSU-SC-DRAFT-PART-000113"
    obj["entity_id"] = "SYSU-SC-DRAFT-BLDG-000113"
    obj["geometry_revision"] = "R171-000113-MOUTHS-01"
    obj["evidence_state"] = "inferred appearance along signed boards and sleeves"
    return obj


def join_patch(tile, collection, kept):
    source = tile.data
    inv = np.asarray(tile.matrix_world.inverted(), dtype=float)
    inverse = lambda p: to_world(p) @ inv[:3, :3].T + inv[:3, 3]
    coords, faces = [], []
    for _, _, _, poly in kept:
        faces.append(list(range(len(coords), len(coords) + len(poly))))
        coords.extend(inverse(poly[:, :3]).tolist())
    mesh = bpy.data.meshes.new("705 地库口 · 公共土网格局部裁接")
    mesh.from_pydata(coords, [], faces)
    patch = make_component(collection, "TERRAIN-EDGES", mesh)
    patch.matrix_world = tile.matrix_world.copy()
    for slot in tile.material_slots:
        mesh.materials.append(slot.material)
    for face, (old, _, _, _) in zip(mesh.polygons, kept, strict=True):
        face.material_index = source.polygons[old].material_index
        face.use_smooth = source.polygons[old].use_smooth
    transferable = {"INT": "value", "FLOAT": "value", "BOOLEAN": "value", "FLOAT_VECTOR": "vector", "FLOAT2": "vector",
                    "FLOAT_COLOR": "color", "BYTE_COLOR": "color", "INT8": "value"}
    structural = {"position", "material_index", "sharp_face", "sharp_edge", MARK}
    for attr in source.attributes:
        if attr.name.startswith(".") or attr.name in structural or attr.data_type not in transferable or attr.domain not in {"FACE", "POINT", "CORNER"}:
            continue
        prop = transferable[attr.data_type]
        new = mesh.attributes.new(attr.name, attr.data_type, attr.domain)
        offset = 0
        for old, original_points, original_loops, poly in kept:
            if attr.domain == "FACE":
                setattr(new.data[offset], prop, getattr(attr.data[old], prop))
                offset += 1
                continue
            original_rows = original_points if attr.domain == "POINT" else original_loops
            values = np.array([getattr(attr.data[index], prop) for index in original_rows])
            for bary in poly[:, 3:]:
                value = values[np.argmax(bary)] if attr.data_type in {"INT", "INT8", "BOOLEAN"} else bary @ values
                setattr(new.data[offset], prop, value.tolist())
                offset += 1
    if all(source.polygons[old].use_smooth for old, _, _, _ in kept):
        normals = [tuple(bary @ np.asarray([source.corner_normals[i].vector[:] for i in original_loops]))
                   for _, _, original_loops, poly in kept for bary in poly[:, 3:]]
        if normals:
            mesh.normals_split_custom_set(normals)
    mesh.update()
    return patch


def edge_material():
    name = "705 · 素混凝土坡缘收口"
    if (old := bpy.data.materials.get(name)) is not None:
        return old
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (.365, .351, .322, 1.)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = mat.diffuse_color
    bsdf.inputs["Roughness"].default_value = .82
    return mat


def cast_edges(collection):
    # A low integral curb laps the real ramp at 22 mm, with a short recess at each travel threshold.
    for sign, v, suffix in ((-1., 17.24, "SOUTH-FASCIA"), (1., 21.28, "NORTH-FASCIA")):
        shell = []
        starts = (18.58, 19.02, 38.60, 39.02)
        caps = (.018, .115, .115, .018)
        for u, cap in zip(starts, caps, strict=True):
            deck = 7.32 + (u - 18.5) * SLOPE
            profile = ((-.022, -.085), (.096, -.085), (.101, cap - .012), (.089, cap), (-.014, cap), (-.022, cap - .009))
            shell.extend((u, v + sign * offset, deck + z) for offset, z in profile)
        faces = [tuple(reversed(range(6))), tuple(range(18, 24))]
        for row in range(len(starts) - 1):
            a = row * 6
            faces.extend((a+i, a+(i+1)%6, a+(i+1)%6+6, a+i+6) for i in range(6))
        if sign < 0:
            faces = [row[::-1] for row in faces]
        geo = bpy.data.meshes.new("705 车坡 · " + ("南侧坡缘" if sign < 0 else "北侧坡缘"))
        loc = to_world((starts[0], v, 7.32))
        geo.from_pydata((to_world(shell) - loc).tolist(), [], faces)
        geo.materials.append(edge_material())
        obj = make_component(collection, suffix, geo)
        obj.location = loc


def terrain_bvh(objects, depsgraph):
    groups, faces = [], []
    for obj in objects:
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.data
        mesh.calc_loop_triangles()
        coords = points_in_host(evaluated)
        ids = np.empty((len(mesh.loop_triangles), 3), dtype=np.int32)
        mesh.loop_triangles.foreach_get("vertices", ids.ravel())
        tris = coords[ids]
        low, high = tris.min(1), tris.max(1)
        keep = (low[:, 0] < 66.5) & (high[:, 0] > .3) & (low[:, 1] < 21.5) & (high[:, 1] > 8.) & (low[:, 2] < 13.)
        groups.append(tris[keep])
    all_tris = np.concatenate(groups)
    faces = np.arange(all_tris.size // 3, dtype=np.int32).reshape((-1, 3))
    return BVHTree.FromPolygons(all_tris.reshape((-1, 3)), faces, all_triangles=True)


def unresolved(tree):
    sections = {"ramp_B2": [], "ramp_B1": [], "east_stair": [], "west_stair": [], "ramp_edges_and_track": []}
    for end, a0, a1, floor in (("ramp_B2", 18.414, 18.565, 7.32), ("ramp_B1", 39.04, 39.2, 10.72)):
        for v in np.linspace(17.277, 21.243, 38):
            for dz in (.025, .08, .18, .32, .61, .95, 1.25, 1.65, 2.05, 2.56, 2.99):
                origin = (a0, v, floor + dz)
                sections[end].append((origin, (1., 0., 0.), a1 - a0))
    for end, u0, u1, v0, v1 in (("east_stair",64.487,66.204,13.98,14.194), ("west_stair",.467,2.258,8.10,8.31)):
        for u in np.linspace(u0, u1, 28):
            for z in (7.35,7.44,7.58,7.74,8.03,8.40,8.85,9.25,9.65,10.07,10.30):
                sections[end].append(((u, v0, z), (0., 1., 0.), v1-v0))
    for u in np.linspace(18.51, 39.09, 97):
        level = 7.32 + (u - 18.5)*SLOPE
        for v in (17.239,17.249,17.258,17.278,17.42,18.33,19.26,20.19,21.10,21.242,21.262,21.271,21.281):
            sections["ramp_edges_and_track"].append(((u,v,level+1.8), (0.,0.,-1.), 1.776))
    answer = {}
    for name, probes in sections.items():
        hits = []
        for start, direction, distance in probes:
            point, _, _, _ = tree.ray_cast(Vector(start), Vector(direction), distance)
            if point is not None:
                hits.append([round(p,6) for p in point])
        answer[name] = {"count": len(probes), "terrain_hits": len(hits), "examples": hits[:10]}
    return answer


def installed(scene):
    return next((coll for coll in scene.collection.children if coll.get(TAG)), None)


def review(scene):
    try:
        tile = carrier(scene)
        coll = installed(scene)
        mark = tile.data.attributes.get(MARK)
        if coll is None or mark is None or tile.modifiers.get(MARK) is None:
            return {"passed": False, "error": "The 705 relief is not installed"}
        scene.view_layers[0].update()
        depsgraph = scene.view_layers[0].depsgraph
        terrain = [tile, *(o for o in coll.objects if o.get("component_id") == PREFIX + "TERRAIN-EDGES")]
        tests = unresolved(terrain_bvh(terrain, depsgraph))
        unchanged = mesh_fingerprint(tile) == coll["mesh_fingerprint"]
        stats = json.loads(coll["cut_statistics"])
        return {"passed": bool(unchanged and all(r["terrain_hits"] == 0 for r in tests.values())), "source_mesh_identical": unchanged,
                "masked_faces": int(np.asarray([v.value for v in mark.data]).sum()), "separate_components": [o["component_id"] for o in coll.objects],
                "tests": tests, "cut_statistics": stats}
    except (AttributeError, IndexError, KeyError, ValueError, RuntimeError) as error:
        return {"passed": False, "error": str(error)}


def apply(scene):
    coll = None
    try:
        tile = carrier(scene)
        if installed(scene):
            return {"added": 0, **review(scene)}
        if tile.library or tile.data.library or MARK in tile.data.attributes or MARK in tile.modifiers:
            raise ValueError("Apply 705 relief to the writable primary field, before library linking")
        scene.view_layers[0].update()
        ids, kept, stats = patch_triangles(tile)
        coll = bpy.data.collections.new(GROUP)
        coll[TAG] = GEOMETRY
        coll["mesh_fingerprint"] = mesh_fingerprint(tile)
        coll["cut_statistics"] = json.dumps(stats)
        coll["source_mesh"] = tile.data
        scene.collection.children.link(coll)
        join_patch(tile, coll, kept)
        cast_edges(coll)
        if tile.data.users > 2:
            tile.data = tile.data.copy()
        flag = tile.data.attributes.new(MARK, "BOOLEAN", "FACE")
        for face in ids:
            flag.data[face].value = True
        make_geo_nodes(tile)
        result = review(scene)
        if not result["passed"]:
            undo(scene)
        return {"added": int(result["passed"]), **result}
    except (AttributeError, IndexError, KeyError, ValueError, RuntimeError, TypeError) as error:
        if coll is not None:
            undo(scene)
        return {"passed": False, "added": 0, "error": str(error)}


def undo(scene):
    coll = installed(scene)
    if coll is None:
        return {"passed": True, "removed": 0}
    tile = carrier(scene)
    if (modifier := tile.modifiers.get(MARK)) is not None:
        nodes = modifier.node_group
        tile.modifiers.remove(modifier)
        if nodes and not nodes.users:
            bpy.data.node_groups.remove(nodes)
    if (flag := tile.data.attributes.get(MARK)) is not None:
        tile.data.attributes.remove(flag)
    if tile.data != coll["source_mesh"]:
        tile.data = coll["source_mesh"]
    stable = mesh_fingerprint(tile) == coll["mesh_fingerprint"]
    count = len(coll.objects)
    for obj in list(coll.objects):
        mesh = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if not mesh.users:
            bpy.data.meshes.remove(mesh)
    bpy.data.collections.remove(coll)
    scene.view_layers[0].update()
    return {"passed": stable, "removed": count}
