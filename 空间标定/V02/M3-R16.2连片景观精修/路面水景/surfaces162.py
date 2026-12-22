"""R16.2 hardscape, lakes, the Chao Fountain, and Pearl River optical layer.

The normal entry points are apply(scene) and review(scene). Existing meshes,
material indices, shape keys, lights and object IDs are read-only.
"""

from collections import Counter
from hashlib import sha256
import json
import math

import bpy
import numpy as np
from mathutils import Vector

from material162 import (
    DATA, FINISHES, Graph, PREFIX, RAIN, active_pbr_nodes, extend_shader, setup_group,
)
from water162 import (
    FOUNTAIN_JETS, FOUNTAIN_WATER, WATER, WIND, fountain_effects, jet_skin,
    make_mesh, nozzle_layout, optical_volume, water_material,
)


COLLECTION = "R16.2 · 路水细节及光学介质"
RECEIPT = "R162/SURFACE/装配回执"
MANHOLE_ID = PREFIX + "ROAD/369-W/INSPECTION-COVER"
MANHOLE_XY = (369.78, 452.32)
MANHOLE_RADIUS = .318
MANHOLE_OWNERS = (
    "R11/PLAZA/R09-GYM369-NORTH-GROUND",
    "R11/STREET/AUTHENTIC-R09-WEST",
    "R11/SITE/GROUND/359-BASEMENT-CLIP",
    "R14/ROAD/GYM369/NORTH-CONTACT",
)
SONG_GROUND = {
    "R10/SITE/GROUND",
    "R11/SITE/GROUND/359-BASEMENT-CLIP",
    "R11/PLAZA/R09-GYM369-NORTH-GROUND",
    "R11/STREET/AUTHENTIC-R09-WEST",
    "R11/STREET/AUTHENTIC-R09-EAST",
    "R11/SITE/WEST-CONTEXT/387-NARROW-TIN",
}
NORTH_PLANT_MASKS = {
    "R15/NORTH/PLAZA-BEARING-DECK": "north_plaza",
    "R15/NORTH/R07-PAVING-UNITS": "north_plaza",
    "local-frozen-land-display-contact-and-entry-transition": "north_walk",
    "R15/CITY/GROUND/edge_paving": "city_concrete",
    "R15/CITY/GROUND/city_ground": "city_concrete",
}
R16_WALKS = {
    "edge": "ln_edge", "granite": "ln_granite", "service": "service",
    "brick": "ln_brick", "stone": "ln_stone",
}
SONG_STONE = {
    "R12 · 沥青 · 细粒密配": "gym_road",
    "松园 · 松园路花岗岩": "song_granite",
    "松园 · 浅色花岗岩": "song_edge",
    "松园 · 善思堂阶前浅石": "song_plaza",
    "松园 · 深色石缝": "song_joint",
    "松园 · 松涛园广场大板": "song_plaza",
    "松园 · 岸边水洗石": "song_path",
    "松园 · 园路小料石": "song_path",
    "松园 · 回转道灰石": "song_granite",
    "R12 · 广场板面 · 浅灰细花岗岩": "song_plaza",
    "R12 · 南弧 · 细粒火烧花岗岩": "song_granite",
    "R12 · 院前方板 · 暖灰花岗岩": "song_warm",
    "R12 · 路缘 · 浅灰凿面石": "song_edge",
    "R12 · 排水盖 · 灰石接边": "channel",
}
NORTH_STONE = {
    "R15 白模 · 车行沥青": "yuanbei",
    "R15 白模 · 步行承托": "north_walk",
    "R15 白模 · 花岗岩校道": "yixian",
    "R15 白模 · 原实体石板": "yixian",
    "R15 白模 · 北门步行石板": "north_walk",
    "R15 白模 · 齐平石缘": "north_edge",
    "R15 校园 · 园北路 · 细粒沥青": "yuanbei",
    "R15 校园 · 逸仙路 · 花岗岩承托": "yixian",
    "R15 校园 · 北湖通行 · 浅石承托": "north_walk",
    "R15 校园 · 逸仙路 · 浅灰花岗岩板": "yixian",
    "R15 校园 · 北门步行 · 浅暖灰花岗岩板": "north_walk",
    "R15 校园 · 北门齐平边石 · 凿面花岗岩": "north_edge",
}
CHAO_STONE = {
    "BASIN": "chao_tile", "LINING": "chao_tile", "BEDDING": "chao_tile",
    "COPING": "chao_stone", "NOZZLES": "chao_metal", "SUPPLY": "chao_metal",
}


def component(obj):
    return obj.get("component_id") or obj.name


def get_controls():
    return json.loads((DATA / "铺面水岸控制.json").read_text(encoding="utf-8"))


def finish_for(key, role, material_name):
    if key.startswith("R16/FOUNTAIN/"):
        return CHAO_STONE.get(key.rsplit("/", 1)[-1]), False
    if key.startswith(("R16/WALK/", "R16/JOIN/EAST-")):
        return R16_WALKS.get(role), False
    if key.startswith("R16/ROAD/PAVING/"):
        suffix = material_name.rsplit(" · ", 1)[-1]
        return R16_WALKS.get(suffix), False
    if key.startswith("R16/ROAD/BED/"):
        return ("ln_bed" if material_name.endswith(" · backing") else None), False
    if key == "R16/ENTRY038/GRADED-COURT":
        return ("ln_granite" if material_name.endswith(" · paving") else None), False
    if key in SONG_GROUND or key.startswith(("R11/PAVING/", "R12/ROAD/", "R14/ROAD/")):
        profile = SONG_STONE.get(material_name)
        if key.startswith("R14/ROAD/YUANBEI") and profile == "gym_road":
            profile = "yuanbei"
        return profile, False
    if key.startswith("R15/ROAD/"):
        return NORTH_STONE.get(material_name), False
    if key in NORTH_PLANT_MASKS:
        return NORTH_PLANT_MASKS[key], True
    if key == "SITE-graded-surface" and material_name == "paving.002":
        return "north_walk", False
    if key == "R15/NORTH/SOUTH-R07-PLANTING-EDGES" and role == "curb":
        return "north_edge", False
    if key == "R15/CONTEXT/GROUND":
        for marker, profile in (
            ("沥青 · 滨江路", "city_asphalt"),
            ("水泥铺面 · 慢行与城市步道", "city_concrete"),
            ("临水压顶 · 浅灰毛面", "city_curb"),
        ):
            if material_name.endswith(marker):
                return profile, False
        return None, False
    if key in ("R152/SHORE/MORTAR", "R152/SHORE/CAP"):
        return ("north_wet" if "水线湿石" in material_name else "north_coping"), False
    if key.startswith("R11.SHORE."):
        if key.endswith((".retaining-body", ".wet-ashlar")):
            return "song_wet", False
        if key.endswith((".curved-stone-rails", ".stone-coping")):
            return "song_edge", False
        if key.endswith(".closed-banks") and material_name == "松园 · 岸边水洗石":
            return "song_path", False
        return None, False
    if key.startswith("R10.GARDEN.shore.") and key.endswith((".posts", ".retaining_tread", ".west_access_treads")):
        return ("song_edge" if key.endswith(".posts") else "song_step"), False
    if key.startswith("R10.GARDEN.pavilion.terrace."):
        return ("song_step" if "水洗" in material_name else "song_wet"), False
    if key.startswith("R10.GARDEN.road."):
        return "song_edge", False
    if key.startswith("R10.GARDEN.songtao.north.drain."):
        return ("iron" if material_name.endswith("旧铸铁") else "channel"), False
    if key.startswith("R11.STREET.CURB."):
        return "song_edge", False
    if key.startswith("R11.STREET.MARKS."):
        return "mark_campus", False
    if key.startswith("R15/CITY/MARKING/"):
        return "mark_city", False
    if key == "R15/CITY/WATER/QUAY/WALL":
        return "city_quay", False
    if key in ("R15/CITY/WATER/QUAY/COPING", "R15/CITY/FERRY/PONTOON"):
        return "city_coping", False
    if key in ("R15/CITY/GROUND/slow_covered_concrete", "R15/CITY/STRUCT/SLOW/-1", "R15/CITY/STRUCT/SLOW/+1"):
        return "city_slow_concrete", False
    if key.startswith(("R15/CITY/FERRY/", "R15/CITY/GROUND/", "R15/CITY/STRUCT/")):
        for marker, profile in (
            ("沥青 · 滨江路", "city_asphalt"),
            ("水泥铺面 · 慢行与城市步道", "city_concrete"),
            ("沿江慢行 · 细粒铺面", "city_slow"),
            ("临水压顶 · 浅灰毛面", "city_curb"),
            ("挡墙 · 浅灰混凝土", "city_wall"),
        ):
            if material_name.endswith(marker):
                if key.endswith("slow_grade_black"):
                    profile = "city_slow"
                return profile, False
    return None, False


def array(collection, prop, width, dtype):
    result = np.empty(width * len(collection), dtype=dtype)
    collection.foreach_get(prop, result)
    return result


def mesh_stamp(obj):
    mesh = obj.data
    digest = sha256()
    digest.update(np.ascontiguousarray(obj.matrix_world, dtype=np.float64).tobytes())
    for collection, prop, width, dtype in (
        (mesh.vertices, "co", 3, np.float32),
        (mesh.loops, "vertex_index", 1, np.int32),
        (mesh.polygons, "loop_start", 1, np.int32),
        (mesh.polygons, "material_index", 1, np.int32),
    ):
        digest.update(array(collection, prop, width, dtype).tobytes())
    if mesh.shape_keys:
        for key_block in mesh.shape_keys.key_blocks:
            digest.update(array(key_block.data, "co", 3, np.float32).tobytes())
    return {
        "sha256": digest.hexdigest(),
        "vertices": len(mesh.vertices),
        "faces": len(mesh.polygons),
        "shape_keys": list(mesh.shape_keys.key_blocks.keys()) if mesh.shape_keys else [],
        "entity": obj.get("entity_id", ""),
        "part": obj.get("part_id", ""),
        "revision": obj.get("geometry_revision", ""),
    }


def object_mat(slot, material):
    slot.link = "OBJECT"
    slot.material = material


def make_material(scene, specs, groups, materials, original, profile, mixed):
    cache_key = (original.name, profile, mixed)
    if cache_key in materials:
        return materials[cache_key]
    if profile not in groups:
        groups[profile] = setup_group(profile, scene, specs)
    signature = sha256((original.name + str(mixed)).encode("utf-8")).hexdigest()[:10]
    material = original.copy()
    material.name = PREFIX + profile + "/" + signature
    material.use_nodes = True
    material["r162_profile"] = profile
    material["r162_original_mat"] = original.name
    material["r162_original_plant_switch"] = mixed
    material["r162_surface_label"] = FINISHES[profile].label
    if not extend_shader(material, groups[profile], profile, mixed):
        bpy.data.materials.remove(material)
        material = None
    materials[cache_key] = material
    return material


def surface_hit(deps, objects, xy):
    hits = []
    for obj in objects:
        to_local = obj.matrix_world.inverted()
        start = to_local @ Vector((*xy, 80.))
        down = to_local.to_3x3() @ Vector((0, 0, -1))
        hit, point, normal, index = obj.ray_cast(start, down, distance=100., depsgraph=deps)
        if not hit:
            continue
        slot = obj.material_slots[obj.data.polygons[index].material_index].material
        if not slot:
            continue
        source = slot.get("r162_original_mat", slot.name)
        profile, _ = finish_for(component(obj), obj.get("role", ""), source)
        if profile != "gym_road":
            continue
        matrix = obj.matrix_world
        point = matrix @ point
        normal = (matrix.to_3x3().inverted().transposed() @ normal).normalized()
        if normal.z > .90:
            hits.append((point.z, component(obj), normal))
    return max(hits, key=lambda h: h[0]) if hits else None


def create_manhole(scene, collection, objects):
    supports = [objects[k] for k in MANHOLE_OWNERS if k in objects]
    deps = bpy.context.evaluated_depsgraph_get()
    samples = [MANHOLE_XY]
    samples.extend(
        (MANHOLE_XY[0] + MANHOLE_RADIUS * math.cos(i * math.tau / 24),
         MANHOLE_XY[1] + MANHOLE_RADIUS * math.sin(i * math.tau / 24))
        for i in range(24)
    )
    hits = [surface_hit(deps, supports, point) for point in samples]
    if any(h is None for h in hits):
        return None
    profile = np.asarray(samples) - np.asarray(MANHOLE_XY)
    matrix = np.c_[profile, np.ones(len(profile))]
    altitudes = np.array([h[0] for h in hits])
    slope_x, slope_y, z = np.linalg.lstsq(matrix, altitudes, rcond=None)[0]
    fitted = matrix @ np.asarray((slope_x, slope_y, z))
    high = float(np.max(altitudes - fitted))
    if high > .012:
        return None
    top = z + high + .0015
    verts, faces, mat_ids = [], [], []

    def point(x, y, dz):
        return (MANHOLE_XY[0] + x, MANHOLE_XY[1] + y, top + slope_x * x + slope_y * y + dz)

    def profile_loop(radius, drop, count=96):
        return [point(radius * math.cos(i * math.tau / count), radius * math.sin(i * math.tau / count), drop)
                for i in range(count)]

    def loops(rows, style, solid=False):
        count, base = len(rows[0]), len(verts)
        for row in rows:
            verts.extend(row)
        for i in range(len(rows) if not solid else len(rows) - 1):
            lower = base + i * count
            upper = base + ((i + 1) % len(rows)) * count
            for j in range(count):
                k = (j + 1) % count
                faces.append((lower + j, lower + k, upper + k, upper + j))
                mat_ids.append(style)
        if solid:
            faces.extend((tuple(range(base + count - 1, base - 1, -1)),
                          tuple(range(base + count * (len(rows) - 1), base + count * len(rows)))))
            mat_ids.extend((style, style))

    # The seat reaches the original road surface. The readily removed
    # casting, annular interface, and small antiskid diamonds are modelled.
    loops([profile_loop(r, h) for r, h in ((.318, -.027), (.318, -.0009), (.314, .0027),
                                           (.282, .0029), (.277, -.002), (.276, -.026))], 0)
    loops([profile_loop(r, h) for r, h in ((.273, -.021), (.275, -.002),
                                           (.271, .0020), (.258, .0028))], 1, solid=True)
    for i in range(-6, 7):
        for j in range(-5, 6):
            cx, cy = i * .038 + (.010 if j % 2 else 0.), j * .043
            if math.hypot(cx, cy) > .246 or (abs(i) <= 1 and abs(j) >= 4):
                continue
            corners = ((.013, 0.), (0., .0056), (-.013, 0.), (0., -.0056))
            rows = [[point(cx + s * dx, cy + s * dy, level) for dx, dy in corners]
                    for s, level in ((1., .0026), (.81, .0054))]
            loops(rows, 1, solid=True)
    for cx in (-.172, .172):
        corners = ((-.016, -.007), (.016, -.007), (.016, .007), (-.016, .007))
        loops([[point(cx + dx, dy, h) for dx, dy in corners] for h in (.0031, .00355)], 2, solid=True)

    mats = []
    for key, color, metal, roughness in (
        ("frame", (.064, .062, .054, 1.), .50, .72),
        ("cover", (.082, .079, .065, 1.), .61, .60),
        ("lift-pocket", (.019, .019, .016, 1.), .27, .75),
    ):
        mat = bpy.data.materials.new(PREFIX + "IRON/" + key)
        mat.diffuse_color = color
        mat.use_nodes = True
        shader = mat.node_tree.nodes.get("Principled BSDF")
        g = Graph(mat.node_tree, (-900, -200))
        pos = g.node("ShaderNodeNewGeometry", "铸铁实际物理尺度", 0).outputs["Position"]
        grain = g.noise(pos, 370., 2., label="细砂模铸痕")
        patina = g.range(g.noise(pos, 32., 2.1), .43, .77, 0., .32, label="边缘褐氧化")
        set_color = g.color(patina, color, (.149, .085, .045, 1.))
        g.set(shader.inputs["Base Color"], set_color)
        g.set(shader.inputs["Normal"], g.bump(grain, .29, .00049))
        shader.inputs["Roughness"].default_value = roughness
        shader.inputs["Metallic"].default_value = metal
        mats.append(mat)
    mesh = make_mesh(collection, "ROAD/369-W/INSPECTION-COVER", verts, faces, mats[0],
                     "flush_inspection_cover", "AIR21 00:07:58 · 369 west T junction")
    for material in mats[1:]:
        mesh.data.materials.append(material)
    mesh.data.polygons.foreach_set("material_index", np.asarray(mat_ids, dtype=np.int32))
    mesh["evidence_status"] = "photo_estimated"
    mesh["part_id"] = "SYSU-SC-DRAFT-PART-000277"
    mesh["r162_support_sample_z"] = [float(position) for position in altitudes]
    mesh["r162_cover_plane_center_z"] = float(top)
    mesh["r162_cover_plane_slope"] = [float(slope_x), float(slope_y)]
    mesh["r162_cover_supports"] = sorted({h[1] for h in hits})
    mesh["r162_support_max_relief_m"] = float(np.max(np.abs(altitudes - fitted)))
    mesh["r162_photo_xy_uncertainty_m"] = .75
    return mesh


def set_control(scene, name, default, label, minimum=None, maximum=None):
    if name in scene:
        return
    scene[name] = default
    if minimum is not None:
        scene.id_properties_ui(name).update(min=minimum, max=maximum, description=label)
    else:
        scene.id_properties_ui(name).update(description=label)


def apply(scene):
    if RECEIPT in scene:
        return json.loads(scene[RECEIPT])
    specs = get_controls()
    obj_by_id = {component(o): o for o in scene.objects if o.type == "MESH"}
    collection = bpy.data.collections.get(COLLECTION)
    if collection is None:
        collection = bpy.data.collections.new(COLLECTION)
        scene.collection.children.link(collection)
    set_control(scene, RAIN, 0., "干态至降雨后的铺面光学显示倍率", 0., 1.)
    set_control(scene, WIND, 1., "保留原岸线的波面法线振幅倍率", 0., 2.5)
    set_control(scene, FOUNTAIN_WATER, True, "现有静水显示")
    set_control(scene, FOUNTAIN_JETS, False, "配合现有的水柱演示")
    initial = {}
    applied = []
    unhandled = []
    special = {row["owner"]: key for key, row in specs["water"].items()}
    water = {}
    groups = {}
    materials = {}
    for key, obj in sorted(obj_by_id.items()):
        if obj.hide_render and key not in special and key != "R16/FOUNTAIN/JETS":
            continue
        for index, slot in enumerate(obj.material_slots):
            original = slot.material
            if original is None:
                continue
            if key in special:
                name = special[key]
                material = water_material(name, scene, specs["water"][name])
                profile, mixed = "water:" + name, False
                water[name] = (obj, specs["water"][name])
            elif key == "R16/FOUNTAIN/JETS":
                material = jet_skin(scene)
                profile, mixed = "fountain:jet", False
            else:
                profile, mixed = finish_for(key, obj.get("role", ""), original.name)
                if profile is None:
                    continue
                material = make_material(scene, specs, groups, materials, original, profile, mixed)
                if material is None:
                    unhandled.append({"owner": key, "index": index, "material": original.name, "profile": profile})
                    continue
            if key not in initial:
                initial[key] = mesh_stamp(obj)
            name = original.name
            object_mat(slot, material)
            applied.append({
                "owner": key, "index": index, "material": material.name, "original": name,
                "profile": profile, "old_planted_mask": mixed,
            })
    for name in ("pearl", "chao"):
        if name in water:
            _, row = water[name]
            optical_volume(scene, collection, name, row)
    if "chao" in water and "R16/FOUNTAIN/NOZZLES" in obj_by_id:
        fountain_effects(scene, collection, water["chao"][1]["water_z_m"])
    create_manhole(scene, collection, obj_by_id)
    local_meshes = sorted(component(o) for o in collection.objects)
    result = {
        "baseline": specs["baseline_sha256"],
        "datum": specs["units"],
        "layers": applied,
        "profile_counts": dict(Counter(row["profile"] for row in applied)),
        "original_geometry": initial,
        "new_geometry": local_meshes,
        "unhandled": unhandled,
        "controls": {
            RAIN: float(scene[RAIN]), WIND: float(scene[WIND]),
            FOUNTAIN_WATER: bool(scene[FOUNTAIN_WATER]), FOUNTAIN_JETS: bool(scene[FOUNTAIN_JETS]),
        },
    }
    scene[RECEIPT] = json.dumps(result, ensure_ascii=False, allow_nan=False)
    return result


def polygon_boundary(mesh):
    edge_uses = Counter(
        tuple(sorted(pair))
        for face in mesh.polygons
        for pair in face.edge_keys
    )
    return {
        "boundary_edges": sum(1 for n in edge_uses.values() if n == 1),
        "nonmanifold_edges": sum(1 for n in edge_uses.values() if n > 2),
    }


def read_manhole(obj, objects):
    deps = bpy.context.evaluated_depsgraph_get()
    supports = [objects[k] for k in MANHOLE_OWNERS if k in objects]
    rings = [MANHOLE_XY]
    rings.extend(
        (MANHOLE_XY[0] + MANHOLE_RADIUS * math.cos(i * math.tau / 24),
         MANHOLE_XY[1] + MANHOLE_RADIUS * math.sin(i * math.tau / 24))
        for i in range(24)
    )
    rows = []
    for xy in rings:
        ground = surface_hit(deps, supports, xy)
        if not ground:
            rows.append({"xy_m": xy, "missing": True})
            continue
        plane = obj["r162_cover_plane_center_z"] + sum(
            s * (a - b) for s, a, b in zip(obj["r162_cover_plane_slope"], xy, MANHOLE_XY)
        )
        rows.append({"xy_m": xy, "support": ground[1], "plane_over_ground_m": float(plane - ground[0])})
    cover_tests = []
    # Use separate saved geometry hits on the top of the casting and ring.
    # The lid is inside the outer flange radius and above the same saved road.
    inverse = obj.matrix_world.inverted()
    for i in range(24):
        angle = i * math.tau / 12.
        radius = .232 if i < 12 else .301
        xy = (MANHOLE_XY[0] + radius * math.cos(angle), MANHOLE_XY[1] + radius * math.sin(angle))
        ground = surface_hit(deps, supports, xy)
        near = inverse @ Vector((*xy, 9.))
        found, where, _, _ = obj.ray_cast(near, inverse.to_3x3() @ Vector((0, 0, -1)), distance=3., depsgraph=deps)
        if not found or not ground:
            cover_tests.append({"xy_m": xy, "missing": True})
            continue
        z = (obj.matrix_world @ where).z
        cover_tests.append({"xy_m": xy, "z_m": z, "actual_relief_m": float(z - ground[0])})
    passed = all("missing" not in r and -.002 <= r["plane_over_ground_m"] <= .025 for r in rows)
    passed &= all("missing" not in r and -.003 <= r["actual_relief_m"] <= .028 for r in cover_tests)
    return {
        "passed": passed,
        "photo_estimated_xy": list(MANHOLE_XY),
        "surface_samples": rows,
        "saved_casting_top_hits": cover_tests,
        **polygon_boundary(obj.data),
    }


def review(scene):
    if RECEIPT not in scene:
        return {"passed": False, "errors": ["R16.2 路水未装配"]}
    receipt = json.loads(scene[RECEIPT])
    data = get_controls()
    issues = []
    objs = {component(o): o for o in scene.objects if o.type == "MESH"}
    for key, stamp in receipt["original_geometry"].items():
        if key not in objs or mesh_stamp(objs[key]) != stamp:
            issues.append(f"原网格或位置回读不符 {key}")
    for row in receipt["layers"]:
        key, i, profile = row["owner"], row["index"], row["profile"]
        if key not in objs or i >= len(objs[key].material_slots):
            issues.append(f"材质槽不可读 {key}[{i}]")
            continue
        material = objs[key].material_slots[i].material
        if profile.startswith(("water:", "fountain:")):
            if not material or material.get("r162_profile") != profile:
                issues.append(f"活动水材质缺失 {key}[{i}]")
        elif not any(n.node_tree.name == PREFIX + "PBR/" + profile for n in active_pbr_nodes(material)):
            issues.append(f"活动硬面 PBR 分支缺失 {key}[{i}]")
    for result in receipt["unhandled"]:
        issues.append(f"原材质的硬面分支未识别 {result['owner']}[{result['index']}]")
    for key in receipt["new_geometry"]:
        if key not in objs:
            issues.append(f"缺少 R16.2 补件 {key}")
    wrows = {}
    for name, control in data["water"].items():
        owner = control["owner"]
        obj = objs.get(owner)
        if not obj:
            continue
        mat = obj.material_slots[0].material
        if mat is None or not mat.use_nodes:
            issues.append(f"水材质不可读 {owner}")
            continue
        nodes = mat.node_tree.nodes
        bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            issues.append(f"水面无菲涅耳节点 {owner}")
            continue
        end = next(n for n in nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
        medium_obj = objs.get(PREFIX + "MEDIUM/" + name)
        physical = bool(end.inputs["Volume"].is_linked)
        manifold = {}
        if medium_obj:
            med = medium_obj.material_slots[0].material
            terminal = next(n for n in med.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
            physical = bool(terminal.inputs["Volume"].is_linked)
            manifold = polygon_boundary(medium_obj.data)
        level = control["water_z_m"]
        ior = float(bsdf.inputs["IOR"].default_value)
        positions = array(obj.data.vertices, "co", 3, np.float32).reshape(-1, 3)
        matrix = np.asarray(obj.matrix_world)
        z = positions @ matrix[2, :3] + matrix[2, 3]
        level_error = float(np.min(np.abs(z - level))) if len(z) else 100.
        wrows[name] = {
            "owner": owner, "ior": ior, "display_z_m": level, "coupled_volume": physical,
            "medium_shell": manifold,
            "shore_vertex_count": control["border_vertex_count"],
            "wave_term_count": len(WATER[name].waves),
            "shape_keys_retained": bool(obj.data.shape_keys),
            "actual_base_vertex_count_at_level": int((np.abs(z - level) < .004).sum()),
            "closest_base_vertex_level_error_m": level_error,
        }
        if abs(ior - 1.333) > .00001 or not physical or any(manifold.values()) or level_error > .01:
            issues.append(f"光学回读不符 {owner}")
    visible = {}
    for key in ("FOUNTAIN/spray", "FOUNTAIN/splash", "FOUNTAIN/mist/core", "FOUNTAIN/mist/outer", "MEDIUM/chao"):
        obj = objs.get(PREFIX + key)
        if not obj:
            continue
        visible[key] = [not obj.hide_render, not obj.hide_viewport]
        want = bool(scene[FOUNTAIN_WATER] if key == "MEDIUM/chao" else scene[FOUNTAIN_JETS])
        if visible[key] != [want, want]:
            issues.append(f"超泉显示开关分离 {key}")
    mrows = read_manhole(objs[MANHOLE_ID], objs) if MANHOLE_ID in objs else None
    if mrows and (not mrows["passed"] or mrows["boundary_edges"] or mrows["nonmanifold_edges"]):
        issues.append("体育馆西夹道井盖与路面不平，或装配有开边")
    if MANHOLE_ID not in objs:
        owners = [objs[k] for k in MANHOLE_OWNERS if k in objs]
        if surface_hit(bpy.context.evaluated_depsgraph_get(), owners, MANHOLE_XY):
            issues.append("体育馆西夹道井盖承托未解算")
    return {
        "passed": not issues,
        "errors": issues,
        "materials": receipt["profile_counts"],
        "original_surfaces_rechecked": len(receipt["original_geometry"]),
        "water": wrows,
        "new_geometry": receipt["new_geometry"],
        "manhole": mrows,
        "fountain_visibility": visible,
        "controls": {RAIN: float(scene[RAIN]), WIND: float(scene[WIND])},
    }
