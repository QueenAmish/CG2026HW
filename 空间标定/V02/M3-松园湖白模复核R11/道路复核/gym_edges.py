"""Finish the two photographed ground contacts at the 369 gym."""

import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import street_detail as street
from trim_surface import restore


REVISION = "R11-GYM-EDGES-01"
PART = "SYSU-SC-DRAFT-PART-000277"
PREFIX = "R11/GYM369/EDGE/"
CENTER = (422.068590, 450.736351)
ANGLE = math.radians(-4.13717)
C, S = math.cos(ANGLE), math.sin(ANGLE)
EAST_BOX = (462.50, 398.65, 474.30, 400.51)
EAST_RETURN = (471.75, 396.38, 472.35, 398.67)
STAIR_FOOT = (8.10, 16.05)
STAIR_WIDTH = (-47.452, -44.798)
APPROACH_V = (6.62, 8.102)
APPROACH_STEPS = 4
DOOR = (-44.80, 8.70)
SOURCE_W = "AIR24 02:16.8 | AIR21 07:58 | 369 R09 保存构件 | R11 试装配实射"
SOURCE_E = "Google 存档正射 | R11 试装配 50 原机位及地表实射"


def xy(u, v):
    return CENTER[0] + C*u - S*v, CENTER[1] + S*u + C*v


def uv(x, y):
    dx, dy = x - CENTER[0], y - CENTER[1]
    return C*dx + S*dy, -S*dx + C*dy


def world(u, v, z):
    return (*xy(u, v), z)


def pick(scene, cid):
    return next(o for o in scene.objects if o.get("component_id") == cid)


def mesh_bvh(obj):
    return street.tree(street.xyz(obj), street.triangles(obj))


def height(tree, u, v, start, sign):
    p, _, _, _ = tree.ray_cast(world(u, v, start), (0, 0, sign), 80)
    return float(p.z) if p is not None else None


class Solids:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.materials = []

    def rings(self, bottom, top, material=0):
        """Create one closed solid with paired counterclockwise rings."""
        first = len(self.vertices)
        n = len(bottom)
        self.vertices.extend(world(*p) for p in (*bottom, *top))
        self.faces.append(tuple(first+i for i in reversed(range(n))))
        self.faces.append(tuple(first+n+i for i in range(n)))
        for j in range(n):
            k = (j+1) % n
            self.faces.append((first+j, first+k, first+n+k, first+n+j))
        self.materials.extend([material]*(n+2))

    def box(self, u0, u1, v0, v1, z0, z1, material=0):
        span = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
        self.rings([(*q, z0) for q in span], [(*q, z1) for q in span], material)

    def footing(self, u0, u1, v_values, bottom, top):
        """Build a single continuous slab with a sampled, triangulated bed."""
        n = len(v_values)
        for (v, zs) in zip(v_values, bottom, strict=True):
            self.vertices.extend((world(u0, v, zs[0]), world(u1, v, zs[1]),
                                  world(u0, v, top), world(u1, v, top)))
        for k in range(n-1):
            a, b = k*4, (k+1)*4
            self.faces.extend(((a, b, b+1), (a, b+1, a+1),
                               (a+2, a+3, b+3, b+2),
                               (a, a+2, b+2, b),
                               (a+1, b+1, b+3, a+3)))
        p = (n-1)*4
        self.faces.extend(((0, 1, 3, 2), (p, p+2, p+3, p+1)))
        self.materials.extend([0]*len(self.faces))

    def add(self, parent, key, name, mats, source, status):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        if mesh.validate(verbose=False):
            raise ValueError(f"369 助件网格异常 {key}")
        mesh.update()
        for mat in mats:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", self.materials)
        obj = bpy.data.objects.new(name, mesh)
        parent.objects.link(obj)
        obj["component_id"] = PREFIX + key
        obj["entity_id"] = "SYSU-SC-DRAFT-BLDG-000277"
        obj["part_id"] = PART
        obj["geometry_revision"] = REVISION
        obj["source"] = source
        obj["evidence_state"] = status
        return obj


def finish_stairs(collection, support, stairs, columns, material):
    stair_tree = mesh_bvh(stairs)
    col_tree = mesh_bvh(columns)
    result = []
    u0, u1 = STAIR_WIDTH
    for key, sign in (("SOUTH", -1), ("NORTH", 1)):
        vs = sorted(sign*v for v in np.linspace(*STAIR_FOOT, 33))
        rows, clearances = [], []
        for v in vs:
            v_probe = sign*float(np.clip(abs(v), 8.13, 16.02))
            seat = height(stair_tree, (u0+u1)/2, v_probe, 0, 1)
            ground = [support.at(*xy(u, v)) for u in (u0, u1)]
            if seat is None or abs(seat - 7.83) > .015 or any(q is None for q in ground):
                raise ValueError(f"369 西首跑的实际座底或接地改变 {key} / {v:.3f}")
            rows.append([min(h[0]-.05, seat-.065) for h in ground])
            clearances.extend(seat - h[0] for h in ground)
        form = Solids()
        form.footing(u0, u1, vs, rows, 7.877)
        obj = form.add(collection, "W-LOWER-FOOTING-"+key, "369 西外梯首跑落地实座 · "+key,
                       [material], SOURCE_W, "photo_estimated")
        transition = approach(collection, key, sign, support, stair_tree, material)
        result.append({"component_id": obj["component_id"], "length_m": 7.95,
                       "outside_underside_clearance_m": [min(clearances), max(clearances)],
                       "bottom_embed_at_bed_samples_m": .05, "seat_overlap_m": .047,
                       "approach": transition})
    checked_columns = []
    for v in (-24., -16.05, 16.05, 24.):
        col_z = height(col_tree, -45.96, v, 0, 1)
        g = support.at(*xy(-45.96, v))
        if col_z is None or g is None or col_z-g[0] > .03:
            raise ValueError(f"369 西首跑以外已有柱脚失去承托 V={v}")
        checked_columns.append({"local_v": v, "column_bottom_z": col_z,
                                "ground_z": g[0], "embed_m": g[0]-col_z})
    return result, checked_columns


def approach(collection, key, sign, support, stair_tree, material):
    u0, u1 = STAIR_WIDTH
    start, end = APPROACH_V
    apron = support.at(*xy(-46.59, sign*(start-.035)))
    first_tread = height(stair_tree, -46.59, sign*8.17, 18., -1)
    if apron is None or first_tread is None or not .25 < first_tread-apron[0] < .95:
        raise ValueError(f"369 西外梯台头高差改变 {key}")
    run = np.linspace(start, end, APPROACH_STEPS+1)
    risers = np.linspace(apron[0], first_tread, APPROACH_STEPS+2)[1:-1]
    form = Solids()
    for j, high in enumerate(risers):
        v0, v1 = sorted((sign*run[j], sign*run[j+1]))
        right = u1 if j == APPROACH_STEPS-1 else -45.52
        support_z = [support.at(*xy(u,v)) for u in (u0,right) for v in (v0,v1)]
        low = min(g[0] for g in support_z)-.05
        form.box(u0,right,v0,v1,low,float(high))
    obj = form.add(collection, "W-TOE-TREADS-"+key, "369 西外梯随现场高差低步过渡 · "+key,
                   [material], SOURCE_W, "inferred")
    return {"component_id": obj["component_id"], "depth_m": end-start, "treads": APPROACH_STEPS,
            "apron_center_z": apron[0], "saved_first_tread_z": first_tread,
            "nominal_rise_m": float(risers[0]-apron[0])}


def recessed_material(name, color, roughness, metallic):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = (*color, 1.)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = mat.diffuse_color
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
    return mat


def finish_entrance(collection, small_stair, level_one, plinth, trim):
    step = mesh_bvh(small_stair)
    slab = mesh_bvh(level_one)
    samples = [-47.55 + .5*k for k in range(6)]
    treads = [height(step, u, 0, 12, -1) for u in samples]
    landing = height(slab, -44.68, 0, 12, -1)
    if landing is None or abs(landing-DOOR[1]) > .01 or any(z is None for z in treads):
        raise ValueError("369 门外短梯和 L1 保存标高需复核。")

    # Fill the side pockets beside the accepted center stair at the same tread heights.
    wings = Solids()
    for k, z in enumerate(treads[2:], 2):
        u0 = -47.8 + .5*k
        wings.box(u0, u0+.5, -3.292, -1.749, 7.29, z-.003)
        wings.box(u0, u0+.5, 1.749, 3.292, 7.29, z-.003)
    wings.add(collection, "W-THRESHOLD-CHEEKS", "369 西入口短阶两翼实支",
              [plinth], SOURCE_W, "inferred")

    stone = Solids()
    stone.box(-44.818, -44.205, -3.295, 3.295, 8.625, 8.706)
    for v0, v1 in ((-3.313, -3.25), (3.25, 3.313)):
        stone.box(-44.753, -44.205, v0, v1, 8.699, 11.866)
    stone.box(-44.753, -44.205, -3.313, 3.313, 11.866, 11.926)
    stone.add(collection, "W-THRESHOLD-REVEAL", "369 西入口浅石门槛及门窗洞厚收边",
              [trim], SOURCE_W, "photo_estimated")

    # Set back a freestanding, framed screen inside the doorway. The level-one slab
    # already exists and still serves both open passages around the screen.
    reveal = Solids()
    reveal.box(-42.64, -42.50, -1.37, 1.37, 8.688, 8.851)
    reveal.box(-42.64, -42.50, -1.37, 1.37, 11.28, 11.346)
    for v in (-1.34, 0., 1.34):
        reveal.box(-42.64, -42.50, v-.026, v+.026, 8.85, 11.283)
    for v0, v1 in ((-1.317, -.023), (.023, 1.317)):
        reveal.box(-42.621, -42.569, v0, v1, 8.846, 11.283, 1)
    frame = recessed_material("R11 · 369 内挡板深灰金属框", (.091,.104,.100), .58, .28)
    satin = recessed_material("R11 · 369 门内磨砂灰绿挡板", (.134,.165,.149), .60, .08)
    reveal.add(collection, "W-RECESS-SCREEN", "369 西门后退双片视线挡板",
               [frame, satin], SOURCE_W, "inferred")
    return {"existing_tread_z": treads, "existing_l1_z": landing,
            "threshold_top_z": 8.706, "threshold_actual_thickness_m": .081,
            "recess_from_facade_m": 2.16, "passage_to_reveal_m_each_side": 1.88,
            "screen_geometry_status": "inferred", "inside_slab_geometry": "existing"}


def finish_east(ground, asp):
    plan = []
    for key, (x0,y0,x1,y1) in (("369-SE-EDGE", EAST_BOX), ("369-SE-CROSSWALK-RETURN", EAST_RETURN)):
        a,b,c,d = (x0,y0),(x1,y0),(x1,y1),(x0,y1)
        plan.append({"id": key, "style": "light_paver", "mask_triangles": [[a,b,c], [a,c,d]]})
    attr = ground.data.attributes["source_surface_code"]
    codes = np.empty(len(attr.data), dtype=np.int32)
    attr.data.foreach_get("value", codes)
    return restore(ground, street.xyz(ground), street.triangles(ground), codes,
                   plan, {10}, set(), asp)


def apply(scene):
    if scene.get("r11_gym_edges_receipt"):
        return json.loads(scene["r11_gym_edges_receipt"])
    if not scene.get("r11_street_detail_revision"):
        raise ValueError("先接入 R11 已发布道路细部。")
    support = street.Supports(scene)
    materials = bpy.data.materials
    street_asphalt = materials[street.ASPHALT]
    main = support.main
    if np.max(np.abs(np.asarray(main.matrix_world) - np.eye(4))) > 1.e-6:
        raise ValueError("体育馆接地裁分依赖场地世界坐标网格。")
    stairs, columns, step, slab = [pick(scene, name) for name in (
        "369-W-external-stairs", "369-W-stair-columns", "369-west-athlete-step", "369-L1-main-slab")]
    plinth, trim = [materials[name] for name in ("GYM369_plinth", "GYM369_trim")]
    collection = bpy.data.collections.new("R11 · 369 两侧道路接地")
    scene.collection.children.link(collection)
    footing, supported = finish_stairs(collection, support, stairs, columns, plinth)
    entrance = finish_entrance(collection, step, slab, plinth, trim)
    paving = finish_east(main, street_asphalt)
    result = {"revision": REVISION, "west_footings": footing, "existing_upper_columns": supported,
              "west_entrance": entrance, "east_paving": paving,
              "east_boxes_world_xy": [list(EAST_BOX), list(EAST_RETURN)], "east_paving_evidence": SOURCE_E,
              "east_ground_id": main["component_id"]}
    scene["r11_gym_edges_receipt"] = json.dumps(result, ensure_ascii=False)
    return result
