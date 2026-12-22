"""Build isolated optical and pedestrian-scale fixtures from the saved mesh indexes."""

from hashlib import file_digest
from pathlib import Path
import argparse
import json
import math
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from material162 import Graph, RAIN
from surfaces162 import apply, component, get_controls, review
from water162 import FOUNTAIN_JETS, FOUNTAIN_WATER


ROOT = Path(__file__).resolve().parent
WORK = ROOT.parent / "工作"
V02 = ROOT.parent.parent
VIS = ROOT / "局部复验"
ASSETS = V02 / "M3-园北路北门滨江衔接R15" / "材质贴图"
HDR = V02 / "M3-R15.2北湖岸线与草地精修" / "材质" / "partly_cloudy_4k.hdr"
R16 = V02 / "M3-R16北湖西岸岭南学院连续景观"
R11 = V02 / "M3-松园湖白模复核R11"


def json_read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def json_write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf8")


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def material(name, colour, rough=.76, scan=None):
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*colour, 1.)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = rough
    if scan:
        g = Graph(mat.node_tree, (-1200, 180))
        world = g.node("ShaderNodeNewGeometry", "同原版尺寸的基底扫描", 0).outputs["Position"]
        coord = g.vector("MULTIPLY", world, (1 / 2.1, 1 / 2.1, 0))
        image = bpy.data.images.load(str(ASSETS / f"{scan}_diff.jpg"), check_existing=True)
        image.pack()
        colour = g.node("ShaderNodeTexImage", "", 2, {"Vector": coord})
        colour.image = image
        weighted = g.color(.32, mat.diffuse_color, colour.outputs["Color"], column=3)
        g.set(shader.inputs["Base Color"], weighted)
        grain = g.noise(world, 105., 2.4)
        g.set(shader.inputs["Normal"], g.bump(grain, .28, .0012, column=4))
    return mat


def make_obj(scene, cid, points, faces, mats, ids=None):
    mesh = bpy.data.meshes.new(cid)
    mesh.from_pydata(points, [], faces)
    mesh.update()
    for m in mats:
        mesh.materials.append(m)
    if ids is not None:
        mesh.polygons.foreach_set("material_index", np.asarray(ids, dtype=np.int32))
    obj = bpy.data.objects.new(cid, mesh)
    obj["component_id"] = cid
    scene.collection.objects.link(obj)
    return obj


def add_plant_switch(mat):
    group = bpy.data.node_groups.get("局部样板原花植遮罩")
    if group is None:
        group = bpy.data.node_groups.new("局部样板原花植遮罩", "ShaderNodeTree")
        group.interface.new_socket(name="Surface", in_out="OUTPUT", socket_type="NodeSocketShader")
        group.interface.new_socket(name="Weight", in_out="OUTPUT", socket_type="NodeSocketFloat")
        g = Graph(group)
        p = g.node("ShaderNodeNewGeometry", "", 0).outputs["Position"]
        field = g.range(g.noise(p, .055, 2.5), .48, .68, 0., .97)
        plant = g.node("ShaderNodeBsdfPrincipled", "", 6, {"Base Color": (.063, .099, .032, 1.), "Roughness": .88})
        g.node("NodeGroupOutput", "", 7, {"Surface": plant.outputs[0], "Weight": field})
    tree = mat.node_tree
    output = tree.nodes.get("Material Output")
    if output.inputs["Surface"].links[0].from_node.type != "BSDF_PRINCIPLED":
        return
    g = Graph(tree)
    turf = g.node("ShaderNodeGroup", "局部样板草面遮罩", 0)
    turf.node_tree = group
    switch = g.node("ShaderNodeMixShader", "", 1, {
        0: turf.outputs["Weight"], 1: output.inputs["Surface"].links[0].from_socket, 2: turf.outputs["Surface"],
    })
    g.set(output.inputs["Surface"], switch.outputs[0])


def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("局部光学复验 · 同一天空")
    world = scene.world
    world.use_nodes = True
    nt = world.node_tree
    g = Graph(nt, (-720, 120))
    image = bpy.data.images.load(str(HDR), check_existing=True)
    image.pack()
    env = g.node("ShaderNodeTexEnvironment", "Poly Haven CC0 反射参照", 0)
    env.image = image
    bg = nt.nodes.get("Background")
    bg.inputs["Strength"].default_value = .46
    g.set(bg.inputs["Color"], env.outputs["Color"])
    lamp = bpy.data.lights.new("局部单一日照", "SUN")
    lamp.energy = 2.1
    lamp.angle = math.radians(5.0)
    sun = bpy.data.objects.new(lamp.name, lamp)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(26), math.radians(-31), math.radians(-34))
    camera_data = bpy.data.cameras.new("局部固定镜头")
    camera = bpy.data.objects.new(camera_data.name, camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = "CYCLES"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.cycles.device = "CPU"
    scene.cycles.debug_use_compact_bvh = True
    scene.cycles.use_denoising = True
    scene.cycles.denoising_use_gpu = False
    scene.cycles.max_bounces = 10
    scene.cycles.volume_bounces = 2
    scene.cycles.transparent_max_bounces = 8
    scene.render.fps = 24
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.use_file_extension = True
    scene.render.film_transparent = False
    return scene


def set_view(scene, coords, target, lens):
    camera = scene.camera
    camera.location = coords
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = lens
    camera.data.clip_start = .02
    camera.data.clip_end = 500.


def palette_for(names):
    row = []
    for name in names:
        tone = (.225, .219, .192)
        scan = None
        if "沥青" in name or "细粒铺面" in name:
            tone = (.095, .100, .103)
            scan = "asphalt_01"
        elif "花岗" in name or "压顶" in name or "广场" in name:
            tone = (.31, .305, .276)
            scan = "concrete_floor_03"
        elif "草" in name or "soft" in name:
            tone = (.083, .135, .042)
        elif "松园 · 深色石缝" in name or "湿石" in name:
            tone = (.136, .124, .090)
        elif "铸铁" in name:
            tone = (.064, .059, .046)
        surface = material(name, tone, scan=scan)
        if "水泥铺面" in name and "局部花植" in name:
            add_plant_switch(surface)
        row.append(surface)
    return row


def extracted_mesh(scene, data, row, bounds):
    token = row["token"]
    xyz = data[token]
    z = np.min(xyz[:, :, 2], axis=1)
    mean = xyz[:, :, :2].mean(axis=1)
    x0, y0, x1, y1, z0 = bounds
    keep = (
        (mean[:, 0] >= x0) & (mean[:, 0] <= x1) &
        (mean[:, 1] >= y0) & (mean[:, 1] <= y1) & (z >= z0)
    )
    points, ix = np.unique(xyz[keep].reshape(-1, 3), axis=0, return_inverse=True)
    if not len(points):
        return None
    return make_obj(scene, row["key"], points.tolist(), ix.reshape(-1, 3).tolist(), palette_for(row["mats"]),
                    data[token + "_slot"][keep])


def water_obj(scene, data, rows, site, record):
    name = record["owner"]
    level = record["water_z_m"]
    end = material(rows[name]["mats"][0], (.114, .211, .115), rough=.063)
    if site == "song":
        path = V02 / "M3-松园湖精修R10" / "场地" / "松园湖波场.npz"
        with np.load(path) as arr:
            xy = arr["xy"]
            bed = arr["bed"]
            tris = arr["faces"]
            edges = arr["boundary"]
    else:
        full = data[rows[name]["token"]]
        xy, idx = np.unique(full[:, :, :2].reshape(-1, 2), axis=0, return_inverse=True)
        tris = idx.reshape(-1, 3)
        edges = np.concatenate((tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]))
        canonical = np.sort(edges, axis=1)
        _, k, counts = np.unique(canonical, axis=0, return_index=True, return_counts=True)
        edges = edges[k[counts == 1]]
        bed = np.full(len(xy), level - 1.42)
    left = xy[tris[:, 1]] - xy[tris[:, 0]]
    right = xy[tris[:, 2]] - xy[tris[:, 0]]
    if float(np.sum(left[:, 0] * right[:, 1] - left[:, 1] * right[:, 0])) < 0:
        tris = tris[:, ::-1]
        edges = edges[:, ::-1]
    sizes = len(xy)
    p = np.c_[xy, np.full(sizes, level)]
    f = tris
    if site in ("song", "north"):
        p = np.vstack((p, np.c_[xy, bed]))
        sides = np.c_[edges[:, 1], edges[:, 0], edges[:, 0] + sizes]
        more = np.c_[edges[:, 1], edges[:, 0] + sizes, edges[:, 1] + sizes]
        f = np.vstack((f, tris[:, ::-1] + sizes, sides, more))
        blurred = (.201, .151, .065) if site == "song" else (.203, .181, .099)
        make_obj(scene, f"样板 · {site} 光学床", np.c_[xy, bed - .014].tolist(), tris.tolist(),
                 [material(f"检测床 · {site}", blurred, .96)])
    return make_obj(scene, name, p.tolist(), f.tolist(), [end])


def road_scene(scene, baseline, rows):
    bound = (354.3, 442.0, 383.2, 463.8, 6.0)
    for k in (
        "R11/PLAZA/R09-GYM369-NORTH-GROUND",
        "R11/STREET/AUTHENTIC-R09-WEST",
        "R11/SITE/GROUND/359-BASEMENT-CLIP",
    ):
        extracted_mesh(scene, baseline, rows[k], bound)
    scene.view_layers[0].update()
    deps = bpy.context.evaluated_depsgraph_get()
    detail = json_read(R11 / "道路复核" / "道路细部证据与落位.json")
    mark = next(r for r in detail["clear_line_groups"] if r["id"] == "369-west-T-zebra")
    points, faces = [], []
    for stripe in mark["stripes"]:
        a, b = np.asarray(stripe["endpoints_xy_m"])
        edge = b - a
        normal = np.array((-edge[1], edge[0])) * (.5 * stripe["width_m"] / np.linalg.norm(edge))
        strip = [a - normal, b - normal, b + normal, a + normal]
        p = []
        for x, y in strip:
            hit, found, _, _, _, _ = scene.ray_cast(deps, (x, y, 15), (0, 0, -1), distance=10.)
            if hit:
                p.append((x, y, found.z + .005))
        if len(p) == 4:
            faces.append(tuple(range(len(points), len(points) + 4)))
            points.extend(p)
    if faces:
        coat = material("R11 · 场地划线旧白漆", (.60, .61, .56), .79)
        make_obj(scene, "R11.STREET.MARKS.369-west-T-zebra", points, faces, [coat])
    view = {
        "A_西T口井盖与骨料": ((371.5, 451.1, 8.09), (369.75, 452.31, 7.57), 46.),
        "B_西T口接线与路面横坡": ((376.5, 450.3, 9.15), (366.0, 452.31, 7.54), 33.),
    }
    return view


def quay_fixture(scene):
    path = V02 / "M3-园北路北门滨江衔接R15" / "市政道路" / "市政道路装配.json"
    shore = np.asarray(json_read(path)["bank_stations"])
    shore = shore[(shore[:, 0] > 115) & (shore[:, 0] < 225)]
    tangent = np.gradient(shore[:, :2], axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    normal = np.c_[-tangent[:, 1], tangent[:, 0]]
    for key, width, lower, upper, name, tone in (
        ("WALL", .42, -2.95, .058, "R15 PBR · 挡墙 · 浅灰混凝土", (.289, .265, .222)),
        ("COPING", .55, .025, .148, "R15 PBR · 临水压顶 · 浅灰毛面", (.372, .352, .317)),
    ):
        a = shore[:, :2] - width * normal / 2
        b = shore[:, :2] + width * normal / 2
        low, high = shore[:, 2] + lower, shore[:, 2] + upper
        section = np.stack((np.c_[a, low], np.c_[b, low], np.c_[b, high], np.c_[a, high]), axis=1)
        faces = [(3, 2, 1, 0)]
        for i in range(len(shore) - 1):
            for e in range(4):
                j = (e + 1) % 4
                n = i * 4
                faces.append((n + e, n + j, n + j + 4, n + e + 4))
        n = 4 * (len(shore) - 1)
        faces.append((n, n + 1, n + 2, n + 3))
        make_obj(scene, "R15/CITY/WATER/QUAY/" + key, section.reshape(-1, 3).tolist(), faces,
                 [material(name, tone, scan="concrete_floor_03")])


def shoreline_scene(scene, baseline, rows, site):
    specs = get_controls()
    water_obj(scene, baseline, rows, site, specs["water"][site])
    if site == "north":
        bound = (120, 479, 190, 636, .9)
        for k in ("R15/CONTEXT/GROUND", "R152/SHORE/CAP", "R152/SHORE/MORTAR"):
            extracted_mesh(scene, baseline, rows[k], bound)
        return {
            "A_北湖短波与水线": ((142.7, 482.7, 4.0), (151.0, 502.0, 2.55), 42.),
            "B_北湖长轴倒影": ((142.6194, 486.43698, 4.33848), (176.35, 612.6, 2.68), 36.35),
        }
    if site == "song":
        bound = (230, 313, 319, 400, 6.0)
        for k in ("R11.SHORE.north.regraded-legacy-earth", "R11.SHORE.soft.closed-banks",
                  "R11/SITE/GROUND/359-BASEMENT-CLIP", "R11.SHORE.north.stone-coping"):
            extracted_mesh(scene, baseline, rows[k], bound)
        return {
            "A_松园近岸水下颜色": ((296.0, 373.30, 10.28), (289.55, 372.69, 8.58), 44.),
            "B_松园水面风纹": ((295.3, 368.65, 10.88), (270.2, 354.5, 8.68), 37.),
        }
    for k in ("R15/CITY/GROUND/promenade", "R15/CITY/GROUND/carriageway", "R15/CITY/GROUND/slow_grade_black",
              "R15/CITY/GROUND/city_ground", "R15/CITY/GROUND/edge_paving"):
        extracted_mesh(scene, baseline, rows[k], (-68.0, 632.0, 412.0, 782.0, -4.8))
    quay_fixture(scene)
    return {
        "A_珠江近岸敞水": ((155.0, 741.0, 4.91), (157.7, 749.2, 1.30), 43.),
        "B_珠江风纹与地平": ((151.9, 741.5, 5.15), (179.5, 760.6, 1.45), 35.),
        "C_滨江东路车行与热修接缝": ((-3.50, 659.2, 5.2), (12.8, 657.2, 2.65), 39.),
        "D_珠江石壁水位痕": ((154.1, 750.4, 2.27), (166.5, 746.12, 1.92), 42.),
        "E_滨江修补与轮迹": ((-8.3, 654.2, 3.95), (-13.5, 653.7, 2.85), 43.),
    }


def fountain_scene(scene):
    path = R16 / "建筑" / "超泉" / "工作" / "超泉独立白模.blend"
    with bpy.data.libraries.load(str(path), link=False) as (source, destination):
        destination.objects = [name for name in source.objects if name.startswith(("超泉", "岭南堂南轴"))]
    palette = {
        "pool_structure": ((.055, .183, .201), .49),
        "pool_coping_stone": ((.305, .298, .278), .69),
        "pool_lining_tile": ((.083, .271, .291), .42),
        "garden_bed": ((.13, .144, .077), .81),
        "fountain_metal": ((.191, .136, .062), .64),
        "fountain_water": ((.09, .27, .275), .06),
        "fountain_jets": ((.78, .84, .86), .29),
    }
    for obj in destination.objects:
        if obj is None or obj.type != "MESH" or not component(obj).startswith("R16/FOUNTAIN/"):
            continue
        scene.collection.objects.link(obj)
        finish = obj.get("r16_surface_finish", "garden_bed")
        col, roughness = palette[finish]
        donor = material("局部超泉底样 · " + finish, col, roughness)
        for slot in obj.material_slots:
            slot.link = "OBJECT"
            slot.material = donor
        if obj.animation_data:
            for fcurve in obj.animation_data.drivers:
                for variable in fcurve.driver.variables:
                    variable.targets[0].id = scene
    return {
        "A_超泉池沿水线": ((109.75, 324.6, 15.68), (112.5, 333.38, 14.0), 43.),
        "B_超泉喷水体态": ((109.27, 313.45, 16.98), (113.63, 334.66, 18.30), 31.),
    }


def observe_spray(scene, result):
    by_id = {component(o): o for o in scene.objects}
    cloud = by_id.get("R162/SURFACE/FOUNTAIN/spray")
    if not cloud:
        return None
    scene[FOUNTAIN_WATER] = True
    scene[FOUNTAIN_JETS] = True
    scene.update_tag()
    poses = []
    for frame in (1, 22):
        scene.frame_set(frame)
        scene.view_layers[0].update()
        deps = bpy.context.evaluated_depsgraph_get()
        evaluated = cloud.evaluated_get(deps)
        poses.append([tuple(evaluated.data.vertices[i].co) for i in range(0, len(evaluated.data.vertices), 24)])
    shift = np.linalg.norm(np.asarray(poses[0]) - poses[1], axis=1)
    result["fountain_spray_frame_change"] = {
        "samples": len(shift), "max_m": float(np.max(shift)), "moved_count": int((shift > .002).sum()),
    }
    assert np.count_nonzero(shift > .002) >= len(shift) * .95
    mode_rows = {}
    for label, active, water in (("spray", True, True), ("dry", False, False), ("static", False, True)):
        scene[FOUNTAIN_JETS] = active
        scene[FOUNTAIN_WATER] = water
        scene.update_tag()
        scene.frame_set(1)
        scene.view_layers[0].update()
        state = review(scene)
        mode_rows[label] = state["fountain_visibility"]
        assert state["passed"], state["errors"]
    result["fountain_switch_after_reopen"] = mode_rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("site", choices=("road", "north", "song", "pearl", "chao"))
    parser.add_argument("edition")
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--old", action="store_true")
    parser.add_argument("--width", type=int, default=576)
    parser.add_argument("--samples", type=int, default=12)
    parser.add_argument("--view", nargs="*")
    parser.add_argument("--weather", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    output = VIS / args.edition / args.site
    output.mkdir(parents=True, exist_ok=True)
    filepath = output / "样件.blend"
    names_file = output / "机位.json"
    if args.build:
        scene = setup_scene()
        if args.site == "chao":
            views = fountain_scene(scene)
        else:
            rows = {r["key"]: r for r in json_read(WORK / "地表索引.json")}
            with np.load(WORK / "场地.npz") as data:
                views = road_scene(scene, data, rows) if args.site == "road" else shoreline_scene(scene, data, rows, args.site)
        scene[FOUNTAIN_WATER] = True
        scene[FOUNTAIN_JETS] = False
        scene.frame_set(1)
        scene.view_layers[0].update()
        if not args.old:
            info = apply(scene)
            print("APPLIED", len(info["layers"]), info["unhandled"], info["new_geometry"], flush=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(filepath), compress=True)
        json_write(names_file, views)
    bpy.ops.wm.open_mainfile(filepath=str(filepath), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.frame_set(1)
    scene.view_layers[0].update()
    result = {"fixture_sha256": sha(filepath), "state": "baseline" if args.old else "r162"}
    if not args.old:
        result.update(review(scene))
        observe_spray(scene, result)
        print("REOPEN", args.site, result["passed"], result["errors"], flush=True)
        if not result["passed"]:
            json_write(output / "保存版回读.json", result)
            raise ValueError("局部独立保存复验失败")
    if args.render:
        scene.cycles.samples = args.samples
        scene.render.resolution_x = args.width
        scene.render.resolution_y = round(args.width * .625)
        outputs = {}
        views = json_read(names_file)
        for name, data in views.items():
            if args.view and name[0] not in args.view:
                continue
            set_view(scene, *data)
            waves = (1, 22) if args.site == "chao" and name.startswith("B") else (1,)
            weather = (0., .86) if args.weather and name[0] in ("A", "E") and args.site in ("road", "pearl") else (0.,)
            shots = [(frame, rain) for frame in waves for rain in weather]
            for n, rain in shots:
                if args.site == "chao":
                    scene[FOUNTAIN_JETS] = name.startswith("B")
                if RAIN in scene:
                    scene[RAIN] = rain
                scene.update_tag()
                scene.frame_set(n)
                scene.view_layers[0].update()
                filename = name + (f"_{n:02}" if len(waves) > 1 else "") + ("_雨后" if rain else "") + ".png"
                path = output / filename
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
                outputs[filename] = {"sha256": sha(path), "frame": n, "camera": data, "rain": rain}
        result["views"] = outputs
    json_write(output / "保存版回读.json", result)


if __name__ == "__main__":
    main()
