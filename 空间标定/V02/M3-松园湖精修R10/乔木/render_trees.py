"""Render close foliage and planted-bank views from a saved tree library in Cycles."""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_trees import R09_GRID, SOIL_CODES
from surface import Ground, load_court


SHOTS = {
    "fig_full": {"camera": (250.6, 355.7, 13.7), "target": (234.6, 339.4, 17.2), "lens": 30,
                 "tile": (213, 304, 285, 371), "size": (860, 580)},
    "south_bank": {"camera": (255.0, 347.8, 12.4), "target": (239.4, 335.3, 17.8), "lens": 35,
                   "tile": (213, 304, 285, 371), "size": (840, 560)},
    "root_detail": {"camera": (237.55, 341.75, 11.96), "target": (234.6, 339.6, 10.35), "lens": 46,
                    "tile": (228, 330, 248, 350), "size": (730, 500)},
    "palm_detail": {"camera": (229.85, 375.7, 17.6), "target": (217.7, 380.85, 14.7), "lens": 48,
                    "tile": (204, 371, 237, 386), "size": (820, 540)},
    "east_canopy": {"camera": (299.6, 368.3, 12.25), "target": (320.9, 372.1, 17.6), "lens": 42,
                    "tile": (279, 339, 350, 402), "size": (840, 540)},
}


def ground_material(name, first, second, scale):
    mat = bpy.data.materials.new("Preview · " + name)
    mat.diffuse_color = (*second, 1)
    mat.use_nodes = True
    tree = mat.node_tree
    bs = tree.nodes.get("Principled BSDF")
    bs.inputs["Roughness"].default_value = .85
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 3.9
    positions = tree.nodes.new("ShaderNodeTexCoord")
    tree.links.new(positions.outputs["Object"], noise.inputs["Vector"])
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = .22
    ramp.color_ramp.elements[0].color = (*first, 1)
    ramp.color_ramp.elements[1].position = .77
    ramp.color_ramp.elements[1].color = (*second, 1)
    tree.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    tree.links.new(ramp.outputs["Color"], bs.inputs["Base Color"])
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .22
    bump.inputs["Distance"].default_value = .045
    tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], bs.inputs["Normal"])
    return mat


def terrain(collection, bounds, court_shot):
    field = Ground.load(R09_GRID, bounds)
    meshes = [(field, False)]
    if court_shot:
        court, _ = load_court(HERE / "court_support.json")
        meshes.append((court, True))
    materials = [
        ground_material("undergrowth soil", (.040, .036, .024), (.112, .119, .057), 8.5),
        ground_material("paved path", (.122, .110, .092), (.164, .156, .146), 12.0),
        ground_material("pond", (.033, .067, .039), (.049, .071, .043), 2.2),
    ]
    water = materials[2].node_tree.nodes.get("Principled BSDF")
    water.inputs["Roughness"].default_value = .24
    for field, court in meshes:
        flat = field.tris.copy().reshape(-1, 3)
        triangles = np.arange(len(flat)).reshape(-1, 3)
        mesh = bpy.data.meshes.new("Saved court soil" if court else "Local saved ground")
        mesh.from_pydata(flat.tolist(), [], triangles.tolist())
        for mat in materials:
            mesh.materials.append(mat)
        slots = [0 if court or m in SOIL_CODES else (2 if m == 141 else 1) for m in field.codes]
        mesh.polygons.foreach_set("material_index", slots)
        mesh.update()
        obj = bpy.data.objects.new(mesh.name, mesh)
        collection.objects.link(obj)
    floor = bpy.data.meshes.new("Preview foreground falloff")
    floor.from_pydata([(100, 195, 6), (570, 195, 6), (570, 520, 6), (100, 520, 6)], [], [(0, 1, 2, 3)])
    floor.materials.append(materials[0])
    backdrop = bpy.data.objects.new(floor.name, floor)
    collection.objects.link(backdrop)


def lights(scene, collection):
    scene.world = bpy.data.worlds.new("Preview · coastal daylight")
    scene.world.use_nodes = True
    n = scene.world.node_tree.nodes
    link = scene.world.node_tree.links.new
    sky = n.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_elevation = radians(37)
    sky.sun_rotation = radians(118)
    sky.sun_disc = False
    sky.altitude = .12
    background = n.get("Background")
    background.inputs["Strength"].default_value = .36
    link(sky.outputs["Color"], background.inputs["Color"])
    backplate = n.new("ShaderNodeBackground")
    backplate.inputs["Color"].default_value = (.48, .63, .78, 1)
    camera_rays = n.new("ShaderNodeLightPath")
    combine = n.new("ShaderNodeMixShader")
    link(camera_rays.outputs["Is Camera Ray"], combine.inputs[0])
    link(background.outputs[0], combine.inputs[1])
    link(backplate.outputs[0], combine.inputs[2])
    link(combine.outputs[0], n.get("World Output").inputs["Surface"])
    sun = bpy.data.lights.new("Preview sun", "SUN")
    sun.energy = 2.7
    sun.color = (1.0, .88, .74)
    sun.angle = radians(6.0)
    lamp = bpy.data.objects.new(sun.name, sun)
    lamp.rotation_euler = Vector((-.38, -.52, -.76)).to_track_quat("-Z", "Y").to_euler()
    collection.objects.link(lamp)


def render(args):
    scene = bpy.context.scene
    root = bpy.data.collections["R10_Trees"]
    review = bpy.data.collections.new("Temporary plant review")
    scene.collection.children.link(review)
    lights(scene, review)
    choice = SHOTS[args.shot]
    terrain(review, choice["tile"], args.shot == "palm_detail")
    # Render only trees whose crowns or supported setting could enter this view.
    xmin, ymin, xmax, ymax = choice["tile"]
    for obj in list(root.all_objects):
        trunk = obj.parent or obj
        x, y, z = trunk.location
        obj.hide_render = not (xmin - 11 < x < xmax + 11 and ymin - 11 < y < ymax + 11)
    cam = bpy.data.cameras.new("Plant review camera")
    cam.lens = choice["lens"]
    cam.clip_end = 230
    view = bpy.data.objects.new(cam.name, cam)
    view.location = choice["camera"]
    view.rotation_euler = (Vector(choice["target"]) - view.location).to_track_quat("-Z", "Y").to_euler()
    review.objects.link(view)
    scene.camera = view
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 2
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.resolution_x, scene.render.resolution_y = choice["size"]
    scene.render.resolution_percentage = args.percent
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = .12
    scene.render.image_settings.file_format = "PNG"
    output = args.output.resolve()
    scene.render.filepath = str(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shot", choices=sorted(SHOTS), default="south_bank")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--percent", type=int, default=100)
    parser.add_argument("--samples", type=int, default=18)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    render(args)
