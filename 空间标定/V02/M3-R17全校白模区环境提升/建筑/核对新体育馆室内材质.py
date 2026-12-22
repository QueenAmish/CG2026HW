"""从 000277 前后保存库独立回查木板、固定席、栏杆及进馆地坪。"""

from collections import Counter
import json
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from 应用建筑材质 import digest, reopen_current_library
from 抽查建筑材质 import GYM_REFERENCES, gym_camera, read
from fabric17 import GYM_WALL_INWARD, SOURCE_MAT, component_id, local_objects, signature


CODE = "000277"
GROUPS = ("Exterior_000277", "Interior_000277")
WORK = HERE / "工作" / "新体育馆材料复核"
OUTPUT = HERE / "材质抽查" / CODE
COURT = "369-court-hardwood"
SLAB = "369-L1-main-slab"
ELEMENTS = re.compile(r"^369-(?:zone-[\d]{2}-(?:up|low)-(?:seats|risers|rails)|[we]-grade-door|[nesw]-(?:envelope|plinth)-wall|"
                      r"[we]-l2-l3-rails|court-hardwood|playing-court-lines|l1-main-slab|l2-ring-concourse|north-screen-acoustic-wall|"
                      r"bowl-front-acoustic-walls|folded-seating)$", re.I)
UP = Vector((0., 0., 1.))


def frame_world(x, y, z):
    ref = read(GYM_REFERENCES / "model.json")["coordinate_detail"]
    return Vector((*[ref["center_xy"][i] + ref["u_east"][i] * x + ref["v_north"][i] * y for i in range(2)], z))


def surface_trace(obj):
    counts = Counter(p.material_index for p in obj.data.polygons)
    tops = Counter()
    if component_id(obj) == COURT:
        for face in obj.data.polygons:
            if (obj.matrix_world.to_3x3() @ face.normal).normalized().z > .95:
                tops[face.material_index] += face.area
    entries = []
    for slot, faces in sorted(counts.items()):
        mat_slot = obj.material_slots[slot]
        material = mat_slot.material
        record = {"slot": slot, "faces": faces, "link": mat_slot.link, "material": material.name if material else None}
        if material and material.node_tree:
            original = material.get(SOURCE_MAT)
            record["source_material"] = original.name if original else material.name
            surface = next((n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            finish = material.node_tree.nodes.get("R17 Surface Finish")
            record["finish"] = finish.label if finish else None
            if finish:
                record["color_target_linear"] = list(finish.inputs["Color Target"].default_value[:3])
                record["finish_roughness"] = finish.inputs["Material Roughness"].default_value
                record["texture_stretch"] = list(finish.inputs["Texture Stretch"].default_value)
                record["shader_group"] = finish.node_tree.name
                rotation = next((n for n in finish.node_tree.nodes if n.type == "VECTOR_ROTATE"), None)
                if rotation:
                    record["grain_rotation_radians"] = rotation.inputs["Angle"].default_value
            record["metallic"] = surface.inputs["Metallic"].default_value if surface else None
            record["room_face_coating"] = any(node.label == "馆内侧面" for node in material.node_tree.nodes)
        if tops:
            record["upward_area_m2"] = round(tops[slot], 3)
        entries.append(record)
    return entries


def route_trace(scene):
    deps = bpy.context.evaluated_depsgraph_get()
    entries = {}
    for name, sign in (("东侧贵宾及无障碍路线", 1), ("西侧运动员路线", -1)):
        stations = []
        for x in (45.0, 44.53, 41.0, 34.85, 29.2, 24.1, 21.79, 20.9, 19.06):
            point = frame_world(sign * x, .27, 9.36)
            hit, position, normal, index, obj, _ = scene.ray_cast(deps, point, -UP, distance=1.25)
            row = {"station_u_m": sign * x, "v_m": .27, "support": component_id(obj) if hit else None}
            if hit:
                row["support_z_m"] = round(position.z, 5)
                material = obj.material_slots[obj.data.polygons[index].material_index].material if 0 <= index < len(obj.data.polygons) else None
                row["material"] = material.name if material else None
            stations.append(row)
        origin = frame_world(sign * 45.35, .27, 10.05)
        direction = (frame_world(sign * 42.90, .27, 10.05) - origin).normalized()
        hit, point, normal, index, obj, _ = scene.ray_cast(deps, origin, direction, distance=2.45)
        entries[name] = {"support": stations, "center_door_ray_blocker": component_id(obj) if hit else None}
    return entries


def wall_face_trace(objects):
    by_id = {component_id(obj).lower(): obj for obj in objects}
    traces = {}
    for side, direct in GYM_WALL_INWARD.items():
        inside = Vector(direct)
        for band, z in (("envelope", 22.70), ("plinth", 12.48)):
            key = f"369-{side}-{band}-wall"
            obj = by_id[key]
            mat = obj.matrix_world
            inverse = mat.inverted_safe()
            limit = min((mat @ v.co).dot(inside) for v in obj.data.vertices) + .17
            rows = []
            for local_tangent in (-14.96, -4.86, 4.92):
                at = frame_world(0., local_tangent, z) if side in "ew" else frame_world(local_tangent, 0., z)
                row = {}
                for name, origin, direction in (("exterior", at - 72. * inside, inside), ("interior", at, -inside)):
                    hit, vertex, normal, _ = obj.ray_cast(inverse @ origin, inverse.to_3x3() @ direction)
                    if hit:
                        world = mat @ vertex
                        alignment = (inverse.to_3x3().transposed() @ normal).normalized().dot(inside)
                        offset = world.dot(inside) - limit
                        row[name] = {"xyz": list(world), "fits_inner_coating_mask": bool(alignment > .88 and offset > 0.),
                                     "inward_normal_dot": round(alignment, 5), "inward_plane_distance_m": round(offset, 5)}
                if len(row) == 2:
                    rows.append(row)
            traces[key] = rows
    return traces


def under_stands_trace(scene):
    deps = bpy.context.evaluated_depsgraph_get()
    results = {}
    for key in ("gym_east_access", "gym_west_access"):
        eye, target, lens, _, _ = gym_camera(key)
        orient = (target - eye).to_track_quat("-Z", "Y")
        stripes = []
        for x in (250, 400, 550):
            previous = None
            for y in range(16, 212):
                direction = orient @ Vector(((x - 400.) * 36. / (800. * lens), (302.5 - y) * 36. / (800. * lens), -1.))
                hit, location, _, _, piece, _ = scene.ray_cast(deps, eye, direction.normalized(), distance=125.)
                cid = component_id(piece) if hit else None
                if cid != previous:
                    stripes.append({"pixel": [x, y], "first_object": cid,
                                    "distance_m": round((location - eye).length, 4) if hit else None})
                    previous = cid
        results[key] = stripes
    return results


def load(path):
    scene = reopen_current_library(path, GROUPS)
    objs = [obj for group in GROUPS for obj in local_objects(bpy.data.collections[group])]
    mesh, slots = signature(objs)
    by_id = {component_id(obj): surface_trace(obj) for obj in objs}
    return {"library_sha256": digest(path), "geometry_sha256": mesh, "slot_sha256": slots,
            "surfaces": by_id, "route": route_trace(scene), "wall_faces": wall_face_trace(objs),
            "under_stands": under_stands_trace(scene)}


def geometry_route(routes):
    return {key: {"center_door_ray_blocker": value["center_door_ray_blocker"],
                  "support": [{k: v for k, v in item.items() if k != "material"} for item in value["support"]]}
            for key, value in routes.items()}


def main():
    original = load(WORK / "旧材质库.blend")
    revised = load(HERE / "材质库" / "000277.blend")
    pipe = read(HERE / "材质库" / "回读" / "000277.json")
    court = revised["surfaces"][COURT]
    structural = revised["surfaces"][SLAB]
    lines = revised["surfaces"]["369-playing-court-lines"]
    changed = sorted(key for key, values in revised["surfaces"].items() if original["surfaces"].get(key) != values)
    unexpected = [key for key in changed if not ELEMENTS.fullmatch(key)]
    fixed = [row for key in changed if re.match(r"^369-zone-\d+-(?:up|low)-seats$", key) for row in revised["surfaces"][key]]
    rails = [row for key in changed if re.match(r"^369-zone-\d+-(?:up|low)-rails$", key) for row in revised["surfaces"][key]]
    supported = all(row["support"] for route in revised["route"].values() for row in route["support"]
                    if abs(row["station_u_m"]) <= 44.8)
    same_route = geometry_route(original["route"]) == geometry_route(revised["route"])
    same_overhead = original["under_stands"] == revised["under_stands"]
    wall_proved = all(rows and all(not row["exterior"]["fits_inner_coating_mask"] and row["interior"]["fits_inner_coating_mask"]
                                   for row in rows) for rows in revised["wall_faces"].values())
    verified = (pipe["passed"] and pipe["library_sha256"] == revised["library_sha256"] and
                pipe["external_libraries"] == 0 and pipe["loose_texture_dependencies"] == [] and
                original["geometry_sha256"] == revised["geometry_sha256"] == pipe["geometry_reopened"] and
                same_route and same_overhead and supported and wall_proved and
                original["surfaces"].keys() == revised["surfaces"].keys() and not unexpected and
                {row["source_material"] for row in court} == {"GYM369_court", "GYM369_floor"} and
                all(row["finish"] == "court_wood" and row["upward_area_m2"] > 250. and row.get("grain_rotation_radians") for row in court) and
                structural[0]["finish"] == "gym_concourse" and len(lines) == 3 and
                all(row["finish"] == "gym_court_line" for row in lines) and len(fixed) > 40 and len(rails) > 25 and
                all(row["finish"] == "gym_rail" and abs(row["metallic"] - .82) < .0001 for row in rails))
    result = {"passed": verified, "old_library_sha256": original["library_sha256"], "new_library_sha256": revised["library_sha256"],
              "geometry_sha256": revised["geometry_sha256"], "affected_components": changed, "unexpected_changes": unexpected,
              "court_before": original["surfaces"][COURT], "court_reopened": court, "first_level_slabs_reopened": structural,
              "court_line_slots_reopened": lines,
              "seat_slots_reopened": len(fixed), "railing_slots_reopened": len(rails), "same_route_geometry": same_route,
              "inner_wall_face_test_passed": wall_proved, "wall_application_checks_reopened": revised["wall_faces"],
              "under_stands_same_geometry": same_overhead, "approach_overhead_rays_reopened": revised["under_stands"],
              "route_reopened": revised["route"], "affected_slots_reopened": {key: revised["surfaces"][key] for key in changed}}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "保存库材料复验.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print({"passed": verified, "affected": len(changed), "unexpected": unexpected, "seat": len(fixed), "rails": len(rails),
           "court_areas": [row.get("upward_area_m2") for row in court], "support": supported, "room_faces": wall_proved}, flush=True)
    if not verified:
        raise ValueError("新体育馆主要材料和通行读数须逐项比对")


if __name__ == "__main__":
    main()
