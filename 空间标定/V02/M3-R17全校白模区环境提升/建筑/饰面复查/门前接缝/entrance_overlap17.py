"""Restore the display contact of two proven coplanar entry surfaces before packing."""

import bmesh
from mathutils import Vector


MARKER = "R17 · 门坪共面修订"
DORM_DECK = "L1-S-PORCH-DECK"
DORM_DUPLICATE = "161-SOUTH-PORCH-APRON"
TEACHING_STAIR = "west_gate_stone_risers_and_bearing_landing"
TEACHING_DECK = "L2_west_portico_bearing_slab"
DORM_FLOOR_Z = 10.62
TEACHING_FLOOR_Z = 17.77
TEACHING_SEAM = ((135.885409, 254.370654), (138.502887, 269.018643))
SEAM_LAP = .004
SEAM_DROP = .0008


def cid(obj):
    return str(obj.get("component_id") or obj.get("feature_id") or "")


def objects_for(scene, keys):
    result = {}
    for obj in scene.objects:
        tag = cid(obj)
        if obj.type == "MESH" and tag in keys:
            if tag in result:
                raise ValueError(f"构件编号重复。{tag}")
            result[tag] = obj
    if keys - result.keys():
        raise ValueError(f"需在原构件本地追加后、实网格合批前修接。缺少 {sorted(keys - result.keys())}")
    return result


def points(obj):
    return [obj.matrix_world @ v.co for v in obj.data.vertices]


def world_height_band(obj):
    z = [p.z for p in points(obj)]
    return min(z), max(z)


def editable(obj):
    if obj.library or obj.data.library:
        raise ValueError(f"当前构件仍为链接网格。{obj.name}")
    if obj.data.users > 1:
        obj.data = obj.data.copy()


def dorm_fix(apron):
    lo, high = world_height_band(apron)
    if abs(lo - 10.39) > .002 or abs(high - DORM_FLOOR_Z) > .002 or len(apron.data.vertices) != 48:
        raise ValueError("161 门廊重复底板与五条原嵌缝的网格不符合已核版本")
    editable(apron)
    bm = bmesh.new()
    try:
        bm.from_mesh(apron.data)
        tra = apron.matrix_world.copy()
        inv = tra.inverted()
        floor = {v for v in bm.verts if (tra @ v.co).z < DORM_FLOOR_Z - .05}
        duplicate = floor | {edge.other_vert(v) for v in floor for edge in v.link_edges}
        if len(floor) != 4 or len(duplicate) != 8:
            raise ValueError("没有在门廊重复件中找到一块独立底板")
        bmesh.ops.delete(bm, geom=list(duplicate), context="VERTS")
        lifted = 0
        for v in bm.verts:
            p = tra @ v.co
            if abs(p.z - DORM_FLOOR_Z) < .0002:
                p.z = DORM_FLOOR_Z + .0008
                v.co = inv @ p
                lifted += 1
        if lifted != 20 or len(bm.verts) != 40:
            raise ValueError("原五条接缝未完整保留")
        bm.normal_update()
        bm.to_mesh(apron.data)
        apron.data.update()
    finally:
        bm.free()
    apron[MARKER] = "独立重复底板去重；五条原嵌缝仍着同原材质，高于结构踏面 0.8 mm"
    return {"removed_duplicate_closed_boxes": 1, "original_joint_strips_preserved": 5,
            "joint_cap_height_above_main_deck_m": .0008}


def teaching_seam():
    (x0, y0), (x1, y1) = TEACHING_SEAM
    a = Vector((x0, y0, 0.))
    n = Vector((y1 - y0, x0 - x1, 0.)).normalized()
    return a, n


def teaching_fix(stair):
    anchor, inward = teaching_seam()
    original = points(stair)
    max_depth = max((p - anchor).dot(inward) for p in original)
    vertices = [i for i, p in enumerate(original) if (p - anchor).dot(inward) > .04]
    if not .54 < max_depth < .56 or len(vertices) != 4:
        raise ValueError("一教西阶内侧收边与已核板界不吻合")
    if any(abs((original[i] - anchor).dot(inward) - max_depth) > .0002 for i in vertices):
        raise ValueError("一教西阶有其他构件进入西廊板内")
    editable(stair)
    world = stair.matrix_world.copy()
    inverse = world.inverted()
    bm = bmesh.new()
    try:
        bm.from_mesh(stair.data)
        bm.verts.ensure_lookup_table()
        end = {bm.verts[i] for i in vertices}
        block = end | {edge.other_vert(v) for v in end for edge in v.link_edges}
        if len(block) != 8:
            raise ValueError("西阶顶段收边已与其他石件合并")
        edges = {e for v in block for e in v.link_edges if all(q in block for q in e.verts)}
        faces = {f for v in block for f in v.link_faces if all(q in block for q in f.verts)}
        end_top = [v for v in end if abs((world @ v.co).z - TEACHING_FLOOR_Z) < .0002]
        if len(end_top) != 2:
            raise ValueError("无法定位西阶板叠缝的两个踏面顶点")
        for v in end:
            p = world @ v.co
            u = (p - anchor).dot(inward)
            v.co = inverse @ (p + inward * (SEAM_LAP - u))
        # Split just outside the slab to keep the surrounding tread at its authored elevation.
        bmesh.ops.bisect_plane(bm, geom=[*block, *edges, *faces], dist=.000001,
                              plane_co=inverse @ (anchor - inward * .0002),
                              plane_no=(world.to_3x3().transposed() @ inward).normalized(),
                              use_snap_center=False, clear_outer=False, clear_inner=False)
        for v in end_top:
            p = world @ v.co
            p.z -= SEAM_DROP
            v.co = inverse @ p
        bm.normal_update()
        bm.to_mesh(stair.data)
        stair.data.update()
    finally:
        bm.free()
    stair[MARKER] = "顶段石平台内侧终止于原二层西廊板外边，保留各阶实际高程"
    return {"moved_inboard_end_vertices": len(vertices), "landing_shortening_m": round(max_depth - SEAM_LAP, 6),
            "hidden_end_lap_m": SEAM_LAP, "hidden_end_top_recess_m": SEAM_DROP, "walk_top_z_m": TEACHING_FLOOR_Z}


def review(scene, code):
    if code == "000283":
        actual = objects_for(scene, {DORM_DECK, DORM_DUPLICATE})
        deck, joints = actual[DORM_DECK], actual[DORM_DUPLICATE]
        deck_high = world_height_band(deck)[1]
        joint_low, joint_high = world_height_band(joints)
        ok = bool(joints.get(MARKER)) and len(joints.data.vertices) == 40 and (
            abs(deck_high - DORM_FLOOR_Z) < .0001 and abs(joint_high - DORM_FLOOR_Z - .0008) < .00012
            and joint_low > DORM_FLOOR_Z - .004)
        return {"code": code, "passed": ok, "deck_top_z_m": round(deck_high, 6),
                "joint_strip_bounds_z_m": [round(joint_low, 6), round(joint_high, 6)]}
    if code == "000291":
        actual = objects_for(scene, {TEACHING_STAIR, TEACHING_DECK})
        stair, deck = actual[TEACHING_STAIR], actual[TEACHING_DECK]
        a, inward = teaching_seam()
        far = [p for p in points(stair) if (p-a).dot(inward) > .003]
        after = max(((p - a).dot(inward) for p in far), default=0.)
        far_top = max((p.z for p in far), default=0.)
        tops = [world_height_band(x)[1] for x in (stair, deck)]
        ok = bool(stair.get(MARKER)) and abs(after - SEAM_LAP) < .00015 and (
            abs(far_top - TEACHING_FLOOR_Z + SEAM_DROP) < .00015) and all(
            abs(z - TEACHING_FLOOR_Z) < .0001 for z in tops)
        return {"code": code, "passed": ok, "step_and_deck_top_z_m": [round(z, 6) for z in tops],
                "stair_inboard_projection_past_deck_boundary_m": round(after, 6),
                "highest_hidden_lap_z_m": round(far_top, 6)}
    return {"code": code, "passed": True, "unrelated": True}


def apply(scene, code):
    detail = {}
    if code == "000283":
        source = objects_for(scene, {DORM_DECK, DORM_DUPLICATE})[DORM_DUPLICATE]
        if not source.get(MARKER):
            detail = dorm_fix(source)
    elif code == "000291":
        source = objects_for(scene, {TEACHING_STAIR, TEACHING_DECK})[TEACHING_STAIR]
        if not source.get(MARKER):
            detail = teaching_fix(source)
    result = review(scene, code)
    result.update(detail)
    return result
