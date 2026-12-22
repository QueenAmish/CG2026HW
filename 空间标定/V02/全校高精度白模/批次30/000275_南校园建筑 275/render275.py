"""Reopen the saved scene and inspect its real meshes with repeatable cameras."""

import math
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Quaternion, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from basis275 import ALONG, GROUND_UNITS, HERE, INWARD, L2, LENGTH, ROOF_UNDERSIDE, UPPER_UNITS, V02, xyz
from mesh275 import material
from site275 import TILES, read_gz


VISUAL = HERE / "visual"
OLD_LIBRARY = V02 / "M3-R18.7岭南路与北湖东岸" / "交付R18.8" / "装配" / "原位体量与屋面.blend"
OLD_NAME = "体量 · 000275 · 校园楼宇"
STREET_EYE = (.719, -11.807, 15.381)
STREET_AIM = (18.638, -.857, 15.422)
STREET_LENS = 25.53
STREET_ROLL = -.028


def camera(scene, eye, aim, lens=38, scale=None, direct_world=False, downward=False, roll=0):
    cam = bpy.data.objects.get("275 review view")
    if cam is None:
        cam = bpy.data.objects.new("275 review view", bpy.data.cameras.new("275 review view"))
        scene.collection.objects.link(cam)
    cam.location = eye if direct_world else xyz(*eye)
    focus = Vector(aim if direct_world else xyz(*aim))
    rotation = (focus - cam.location).to_track_quat("-Z", "Y")
    cam.rotation_euler = (rotation @ Quaternion((0, 0, 1), roll)).to_euler()
    if downward:
        cam.rotation_euler = (0, 0, math.atan2(ALONG[1], ALONG[0]))
    cam.data.type = "ORTHO" if scale else "PERSP"
    cam.data.lens = lens
    if scale:
        cam.data.ortho_scale = scale
    cam.data.clip_start = .035
    cam.data.clip_end = 300
    scene.camera = cam


def settings(scene, color):
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    if color:
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 21
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 5
        scene.cycles.transmission_bounces = 4
        scene.cycles.diffuse_bounces = 3
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.exposure = .40
        background = scene.world.node_tree.nodes["Background"]
        background.inputs["Color"].default_value = (.44, .606, .82, 1)
        background.inputs["Strength"].default_value = .64
        light = next(ob for ob in scene.objects if ob.type == "LIGHT")
        light.rotation_euler = (.70, -.85, -.44)
        light.data.color = (1.0, .945, .867)
        light.data.energy = 2.05
        light.data.angle = .16
        return
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.view_settings.view_transform = "Standard"
    scene.display.render_aa = "8"
    shade = scene.display.shading
    shade.light = "STUDIO"
    shade.studio_light = "studio.sl"
    shade.background_type = "WORLD"
    shade.color_type = "MATERIAL"
    shade.show_cavity = True
    shade.cavity_type = "BOTH"
    shade.cavity_ridge_factor = 1.14
    shade.cavity_valley_factor = 1.09
    shade.curvature_ridge_factor = 1.07
    shade.curvature_valley_factor = 1.02
    shade.show_shadows = True
    shade.show_object_outline = False
    scene.world.color = (.79, .801, .799)


def paint(scene, key, dimensions):
    scene.render.resolution_x, scene.render.resolution_y = dimensions
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 38
    scene.render.filepath = str(VISUAL / (key + ".png"))
    print("275 render", key, flush=True)
    bpy.ops.render.render(write_still=True)


def context_surface(scene, color):
    group = bpy.data.collections.new("诊断 · 现状地表截面")
    scene.collection.children.link(group)
    old = read_gz(HERE / "terrain_input.json.gz")
    old_v = np.asarray(old["vertices"], dtype=np.float64)
    old_tri = old_v[old["faces"]]
    t = []
    tags = []
    mat_index = {61: 0, 62: 1, 64: 0, 65: 1, 91: 2, 135: 2}
    for source in (61, 62, 64, 65, 91, 135):
        source_tri = np.load(TILES / f"surf{source}.npz")["t"]
        center = source_tri.mean(axis=1)
        mask = (center[:, 0] > 538) & (center[:, 0] < 592) & (center[:, 1] > 164) & (center[:, 1] < 251)
        source_tri = source_tri[mask]
        t.extend(source_tri.tolist())
        tags.extend([mat_index[source]] * len(source_tri))
    old_centers = old_tri.mean(axis=1)
    old_sel = (old_centers[:, 0] > 581.25) & (old_centers[:, 0] < 606) & (old_centers[:, 1] > 164) & (old_centers[:, 1] < 251)
    supplement = old_tri[old_sel].copy()
    supplement[:, :, 2] -= .016
    t.extend(supplement.tolist())
    tags.extend([0] * len(supplement))
    triangles = np.asarray(t, dtype=np.float64)
    vertices = triangles.reshape(-1, 3).tolist()
    mesh = bpy.data.meshes.new("表面来源 · R18.7 地表切片")
    mesh.from_pydata(vertices, [], [tuple(range(i, i + 3)) for i in range(0, len(vertices), 3)])
    mesh.update()
    obj = bpy.data.objects.new("表面来源 · R18.7 地表切片", mesh)
    group.objects.link(obj)
    colors = ((.27, .285, .197), (.122, .127, .128), (.337, .328, .278)) if color else ((.63, .64, .61), (.49, .5, .51), (.70, .70, .68))
    for label, value in zip(("原地表", "原道路", "原路缘"), colors):
        mat = bpy.data.materials.new("诊断 · " + label)
        mat.use_nodes = True
        mat.diffuse_color = (*value, 1)
        node = mat.node_tree.nodes.get("Principled BSDF")
        node.inputs["Base Color"].default_value = (*value, 1)
        node.inputs["Roughness"].default_value = .91
        mesh.materials.append(mat)
    for face, tag in zip(mesh.polygons, tags):
        face.material_index = tag
    return obj


def old_building(scene):
    if not OLD_LIBRARY.is_file():
        raise FileNotFoundError(OLD_LIBRARY)
    with bpy.data.libraries.load(str(OLD_LIBRARY), link=False) as (source, dest):
        matches = [name for name in source.objects if name == OLD_NAME]
        if len(matches) != 1:
            raise ValueError(f"旧体块对象查找失败：{matches}")
        dest.objects = matches
    old = dest.objects[0]
    scene.collection.objects.link(old)
    old.hide_render = False
    for slot in old.material_slots:
        slot.material = material("plaster_shadow", white=True)
    return old


def cut_meshes(objects, point, normal, retain_positive):
    world = Vector(point)
    axis = Vector(normal)
    altered = []
    for ob in objects:
        bounds = [(ob.matrix_world @ Vector(p) - world).dot(axis) for p in ob.bound_box]
        if (max(bounds) < -.00001 and retain_positive) or (min(bounds) > .00001 and not retain_positive):
            ob.hide_render = True
            continue
        if (min(bounds) >= -.00001 and retain_positive) or (max(bounds) <= .00001 and not retain_positive):
            continue
        prior = ob.data
        made = prior.copy()
        bm = bmesh.new()
        bm.from_mesh(made)
        result = bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces],
                                       dist=.000006, plane_co=ob.matrix_world.inverted() @ world,
                                       plane_no=ob.matrix_world.to_3x3().transposed() @ axis,
                                       clear_inner=retain_positive, clear_outer=not retain_positive)
        boundary = [edge for edge in result["geom_cut"] if isinstance(edge, bmesh.types.BMEdge) and edge.is_valid and edge.is_boundary]
        if boundary:
            bmesh.ops.holes_fill(bm, edges=boundary, sides=0)
        bm.to_mesh(made)
        bm.free()
        ob.data = made
        if not len(made.polygons):
            ob.hide_render = True
        altered.append((ob, prior, made))
    return altered


def restore(objects, altered=()):
    for ob, prior, made in altered:
        ob.data = prior
        bpy.data.meshes.remove(made)
    for ob in objects:
        ob.hide_render = False


def neutral_views(scene, meshes, wants):
    middle = Vector(xyz(LENGTH / 2, 3.30, 17.20))
    cardinal = {
        "south": ((0, -84, 0), 16.5, (1050, 790)), "east": ((86, 0, 0), 51.5, (1580, 640)),
        "north": ((0, 84, 0), 16.5, (1050, 790)), "west": ((-86, 0, 0), 51.5, (1580, 640)),
    }
    for key, (offset, scale, dimensions) in cardinal.items():
        if wants(key):
            camera(scene, middle + Vector(offset), middle, scale=scale, direct_world=True)
            paint(scene, key, dimensions)

    rows = {
        "exterior": ((-12.6, -34.9, 23.8), (22.0, 1.15, 16.90), 34, (1480, 850)),
        "roof": ((LENGTH / 2, 3.24, 75.0), (LENGTH / 2, 3.24, 20.45), None, (1500, 630)),
        "corner_northwest": ((-2.7, -5.7, 16.40), (3.4, .67, 16.24), 29, (1240, 780)),
        "corner_southeast": ((LENGTH + 7.0, 12.73, 17.84), (LENGTH - 4.7, 5.58, 17.49), 34, (1240, 780)),
        "entry_stair": ((15.77, -3.60, 15.20), (18.93, 1.61, 16.03), 29, (1140, 850)),
        "stair_rail": ((18.81, 5.05, 16.34), (18.54, 2.25, 15.47), 30, (1180, 870)),
        "stair_rail_base": ((19.033, 2.690, 14.95), (18.424, 2.453, 14.655), 51, (1000, 830)),
        "stair_rail_return": ((19.736, 4.958, 16.81), (18.907, 4.345, 16.535), 46, (1140, 850)),
        "interior": ((6.405, .811, 15.45), (6.41, 5.09, 14.99), 23, (1120, 785)),
        "interior_bakery": ((39.86, .953, 15.50), (39.45, 4.62, 14.87), 24, (1140, 790)),
        "interior_upper": ((8.21, 2.03, 18.81), (9.46, 5.26, 18.48), 25, (1190, 790)),
        "wall_site": ((15.92, -4.41, 14.24), (19.98, .27, 14.58), 35, (1190, 780)),
    }
    sample_context = context_surface(scene, False) if wants("wall_site") or wants("baseline") or wants("matched_white") else None
    if sample_context:
        sample_context.hide_render = True
    for key, (eye, aim, lens, dimensions) in rows.items():
        if not wants(key):
            continue
        if key == "wall_site":
            sample_context.hide_render = False
        if key == "roof":
            camera(scene, eye, aim, scale=51.8, downward=True)
        else:
            camera(scene, eye, aim, lens=lens)
        paint(scene, key, dimensions)
        if key == "wall_site":
            sample_context.hide_render = True

    for key, z in (("floor_L1", 15.77), ("floor_L2", 18.85)):
        if not wants(key):
            continue
        cut = cut_meshes(meshes, xyz(0, 0, z), (0, 0, 1), False)
        if key == "floor_L2":
            for ob in meshes:
                if ob.get("model_level") in {"SITE", "L1", "L1-CEILING"}:
                    ob.hide_render = True
        camera(scene, (LENGTH / 2, 3.11, 60.), (LENGTH / 2, 3.11, z), scale=51.1, downward=True)
        paint(scene, key, (1650, 650))
        restore(meshes, cut)

    if wants("section"):
        cut = cut_meshes(meshes, xyz(17.68, 0, 0), (*ALONG, 0), True)
        camera(scene, (8.05, -3.08, 17.64), (17.72, 2.70, 16.89), scale=12.0)
        paint(scene, "section", (1130, 900))
        restore(meshes, cut)
    if wants("section_long"):
        cut = cut_meshes(meshes, xyz(0, 3.01, 0), (*INWARD, 0), True)
        camera(scene, (LENGTH / 2, -57.1, 19.66), (LENGTH / 2, 3.22, 17.24), scale=50.8)
        paint(scene, "section_long", (1640, 635))
        restore(meshes, cut)
    if wants("section_rail_join"):
        cut = cut_meshes(meshes, xyz(17.079, 0, 0), (*ALONG, 0), True)
        camera(scene, (16.18, 2.17, 15.691), (17.079, 2.452, 15.622), scale=.50)
        paint(scene, "section_rail_join", (1120, 870))
        restore(meshes, cut)

    if wants("matched_white") or wants("baseline"):
        sample_context.hide_render = False
        camera(scene, STREET_EYE, STREET_AIM, lens=STREET_LENS, roll=STREET_ROLL)
        if wants("matched_white"):
            paint(scene, "matched_white", (1416, 798))
        if wants("baseline"):
            for ob in meshes:
                ob.hide_render = True
            old = old_building(scene)
            paint(scene, "baseline", (1416, 798))
            bpy.data.objects.remove(old, do_unlink=True)
            restore(meshes)


def ceiling_light(scene, group, name, pos, power, tint, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.color = tint
    data.size = size
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    obj.location = xyz(*pos)
    return obj


def color_views(scene, wants):
    context = context_surface(scene, True)
    lights = bpy.data.collections.new("诊断 · 店内参考照明")
    scene.collection.children.link(lights)
    fixtures = []
    for unit in (*GROUND_UNITS, *UPPER_UNITS):
        level_z = 16.794 if unit.id.startswith("L1") else ROOF_UNDERSIDE - .145
        temperature = (1.0, .895, .762) if unit.use in {"coffee", "bakery", "produce", "gifts", "supplies"} else (1., .955, .872)
        for i, depth in enumerate((unit.recess + 1.13, 4.84)):
            fixtures.append(ceiling_light(scene, lights, "验收用店内灯 " + unit.id + str(i),
                                          (unit.center, depth, level_z), 32, temperature, .83))
    rows = {
        "scene_street": (STREET_EYE, STREET_AIM, STREET_LENS, (1490, 838), True),
        "scene_aerial": ((-12.8, -36.4, 31.40), (20.60, 1.20, 17.11), 34, (1490, 870), True),
        "scene_shop_walk": ((36.57, -2.94, 15.34), (37.89, .68, 16.03), 24, (1280, 850), True),
        "scene_stair_walk": ((15.54, -3.91, 15.18), (19.06, 1.60, 16.22), 26, (1280, 850), True),
        "scene_salon": ((8.17, 2.03, 18.85), (9.28, 5.27, 18.45), 25, (1280, 850), False),
    }
    for key, (eye, aim, lens, size, show_context) in rows.items():
        if wants(key):
            context.hide_render = not show_context
            camera(scene, eye, aim, lens=lens, roll=STREET_ROLL if key == "scene_street" else 0)
            paint(scene, key, size)
    if wants("scene_reference_dusk"):
        background = scene.world.node_tree.nodes["Background"]
        background.inputs["Color"].default_value = (.06, .104, .212, 1)
        background.inputs["Strength"].default_value = .20
        scene.view_settings.exposure = .61
        scene.cycles.samples = 28
        next(ob for ob in scene.objects if ob.type == "LIGHT" and ob.data.type == "SUN").data.energy = .025
        for fixture in fixtures:
            fixture.data.energy *= 1.80
        for i, s in enumerate((2.22, 6.48, 10.72, 14.82, 18.94, 22.74, 26.95, 30.84, 35.29, 40.12, 44.95)):
            tint = (.58, .689, 1.0) if i < 5 else (.81, .902, 1.0)
            ceiling_light(scene, lights, f"验收用檐灯 {i + 1}", (s, -.299, ROOF_UNDERSIDE - .107), 14, tint, .66)
        letters = material("letter_white")
        source = letters.node_tree.nodes["Principled BSDF"]
        source.inputs["Emission Color"].default_value = (.89, .88, .81, 1)
        source.inputs["Emission Strength"].default_value = 1.35
        context.hide_render = False
        camera(scene, STREET_EYE, STREET_AIM, lens=STREET_LENS, roll=STREET_ROLL)
        paint(scene, "scene_reference_dusk", (1416, 798))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    color = "--color" in args
    chosen = {arg for arg in args if not arg.startswith("--")}
    wants = lambda key: not chosen or key in chosen
    source = HERE / ("scene.blend" if color else "model.blend")
    VISUAL.mkdir(exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    scene = bpy.context.scene
    scene.view_layers[0].update()
    settings(scene, color)
    meshes = list(bpy.data.collections["Campus_Model"].all_objects)
    if color:
        color_views(scene, wants)
    else:
        neutral_views(scene, meshes, wants)


if __name__ == "__main__":
    main()
