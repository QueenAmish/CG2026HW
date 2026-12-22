"""CPU stills of the two photo-directed tree habits in an isolated test scene."""

from pathlib import Path
import math
import sys

import bpy
import numpy as np
from mathutils import Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from garden_instances_r17 import root_batches
from garden_ground_r17 import ground_batch
from ecology_r17 import ground_shader, habitat
from reuse_r16_r17 import V02
from survey_candidates import read
from tree_forms_r17 import prototype


def camera_at(scene, eye, target, lens, name='全冠与相邻树形'):
    data = bpy.data.cameras.new(name)
    camera = bpy.data.objects.new(data.name, data)
    camera.location = eye
    camera.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    camera.data.lens = lens
    scene.collection.objects.link(camera)
    scene.camera = camera
    return camera


def trial_habitat():
    span, size = 56., 448
    a = (np.arange(size) + .5) * span / size - span / 2
    y, x = np.meshgrid(a, a, indexing='ij')
    d = np.hypot(x * .84 + .14, y * 1.10 - .063)
    noise = (.46 * np.sin(x * 2.46 + np.cos(y * 2.91)) + .41 * np.sin(.73 + y * 3.84 - .61 * x)
             + .13 * np.cos(x * 5.91 - y * 7.13))
    woodland = .34 + .54 * np.exp(-((x + 1.8) / 7.8) ** 2 - ((y - 1.2) / 11.) ** 2)
    root_zone = np.exp(-d * d / 6.05)
    bare = np.clip(.08 + .83 * root_zone + noise * .18 + woodland * .07, .02, .97)
    wet = np.clip(.21 + .18 * woodland + .17 * root_zone - .07 * noise, .10, .81)
    grass = np.clip(1 - bare + .09 * noise, .026, .98)
    raw = np.stack((grass, woodland, wet, bare), axis=-1).astype('f4')
    image = bpy.data.images.new('R17 · 独立坡根土草场', width=size, height=size, alpha=True)
    image.colorspace_settings.name = 'Non-Color'
    image.alpha_mode = 'CHANNEL_PACKED'
    image.pixels.foreach_set(raw.ravel())
    image.pack()
    return habitat(image, (-span / 2, -span / 2), (span, span), '坡根独立校样')


def floor(scene, rise, field):
    mesh = bpy.data.meshes.new('原型土面')
    verts = [(x, y, rise * x) for x, y in ((-32, -25), (32, -25), (32, 27), (-32, 27))]
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new(mesh.name, mesh)
    shade = bpy.data.materials.new('原型 CC0 林下土与短草')
    shade.use_nodes = True
    n, link = shade.node_tree.nodes, shade.node_tree.links.new
    branches = n.new('ShaderNodeGroup')
    branches.node_tree = ground_shader(field)
    link(branches.outputs[0], n.get('Material Output').inputs['Surface'])
    mesh.materials.append(shade)
    scene.collection.objects.link(ob)


def ground_detail(group, view, rise, field):
    rng = np.random.default_rng(170391)
    dx, dy = np.meshgrid(np.arange(-5.3, 6.2, .245), np.arange(-6.2, 5.1, .245))
    xy = np.column_stack((dx.ravel(), dy.ravel())) + rng.uniform(-.119, .119, (dx.size, 2))
    radius = np.linalg.norm(xy, axis=1)
    visible = radius > .82
    xy, radius = xy[visible], radius[visible]
    chance = np.clip((radius - .63) * .34 + .21, .16, .93)
    selected = rng.random(len(xy)) < chance
    xy, radius = xy[selected], radius[selected]
    substrate = np.column_stack((xy, xy[:, 0] * rise - .002))
    dale = np.sin(xy[:, 0] * 1.47 + np.sin(xy[:, 1] * 1.6))
    assets = np.where(radius < 1.48, 20, np.where((radius < 2.9) | (dale > .63), 4, np.where(dale < -.41, 16, 0)))
    assets += rng.integers(0, 4, size=len(xy))
    data = dict(xyz=substrate, rotation_z=rng.uniform(0, math.tau, size=len(xy)),
                asset=assets, scale=rng.uniform(.77, 1.12, size=(len(xy), 2)),
                normal=np.tile(np.asarray((-rise, 0., 1.0)), (len(xy), 1)))
    ground_batch(group, '树下小样', data, np.arange(len(xy)), view, field=field)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.cycles.adaptive_threshold = .065
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 2
    scene.render.resolution_x = 782
    scene.render.resolution_y = 590
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    world = bpy.data.worlds.new('园林原型阴冷天空')
    world.use_nodes = True
    nodes = world.node_tree.nodes
    background = nodes['Background']
    sky = nodes.new('ShaderNodeTexEnvironment')
    sky_path = V02 / 'M3-R15.2北湖岸线与草地精修/材质/partly_cloudy_4k.hdr'
    sky.image = bpy.data.images.load(str(sky_path))
    sky.image.pack()
    world.node_tree.links.new(sky.outputs['Color'], background.inputs['Color'])
    background.inputs['Strength'].default_value = .69
    scene.world = world
    sun = bpy.data.lights.new('弱软日光', 'SUN')
    sun.energy = 2.4
    sun.angle = math.radians(8)
    light = bpy.data.objects.new(sun.name, sun)
    light.rotation_euler = (math.radians(31), math.radians(-15), math.radians(27))
    scene.collection.objects.link(light)
    group = bpy.data.collections.new('R17 · 两类重点树局部静态校样')
    scene.collection.children.link(group)
    plan = read(HERE / '布局草案/tree_candidates.json')
    survey = read(HERE / '布局草案/保存环境试算.json')
    sketches = {r['id']: r for r in plan['proposed']}
    support = {r['id']: r for r in survey['points']}
    rise = .037
    field = trial_habitat()
    floor(scene, rise, field)
    row = sketches['BLACKSTONE_W_S']
    root_offset = (0., 0., 0.)
    palma = sketches['LIBRARY_W_N']
    palm_offset = (7.7, 2.0, 7.7 * rise)
    for j, (src, off) in enumerate(((row, root_offset), (palma, palm_offset))):
        h, r, d, c = [src[k] for k in ('height_m', 'crown_radius_m', 'diameter_m', 'clear_bole_m')]
        pack = prototype(src['form'], 'near', 191 + j, size=(h, r, d, c),
                         sector_scales=src['crown_sector_scales'], lean=src['crown_offset_xy_m'])
        model = bpy.data.objects.new(src['label'], None)
        model.location = off
        model.instance_type = 'COLLECTION'
        model.instance_collection = pack
        group.objects.link(model)
    z0 = row['xy_z_m']
    nearby = []
    for branch in support[row['id']]['root_trials']:
        xyz = [[p['xy_z_m'][0] - z0[0], p['xy_z_m'][1] - z0[1], (p['xy_z_m'][0] - z0[0]) * rise]
               for p in branch['anchors']]
        nearby.append({'anchors': [{'xy_z_m': p} for p in xyz]})
    root_batches(group, [{**row, 'xy_z_m': root_offset}], {row['id']: {'root_trials': nearby}})
    for j, (form, x, y, scale) in enumerate((('rounded_broadleaf', -9.6, 9.4, .83),
                                             ('open_canopy', 10.9, 13.8, .77),
                                             ('fig_forked', 1.4, 17.6, .93),
                                             ('small_dappled', -5.5, 12.2, .69))):
        asset = prototype(form, 'middle', 24 + j)
        tree = bpy.data.objects.new('独立样台林缘 ' + form, None)
        tree.instance_type = 'COLLECTION'
        tree.instance_collection = asset
        tree.scale = (scale, scale, scale)
        tree.location = (x, y, x * rise)
        group.objects.link(tree)
    camera_at(scene, (10., -21., 5.7), (2.8, .0, 7.8), 31)
    ground_detail(group, scene.camera, rise, field)
    target = HERE / '原型'
    target.mkdir(exist_ok=True)
    flags = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if '样件' in flags:
        from garden_instances_r17 import activate_tree_view
        full = scene.camera
        root_camera = camera_at(scene, (-2.55, -5.37, 1.34), (0., .09, .72), 40, '树皮、板根与伏根')
        leaf_camera = camera_at(scene, (2.07, -2.10, .265), (.24, -.68, .12), 47, '卷缘叶脉与矮茬土面')
        for unit in (full, root_camera, leaf_camera):
            unit['r17_bench_camera'] = True
        scene.camera = full
        activate_tree_view(full)
        scene['r17_prototype_scope'] = '独立形态、树皮、根脚和地被验证场地'
        scene['r17_actual_world_installation'] = False
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(target / '榕树与林下地被_独立原型.blend'), compress=True)
    if not flags or '形' in flags:
        scene.render.filepath = str(target / '老榕与棕榈冠形试样.png')
        bpy.ops.render.render(write_still=True)
    camera = scene.camera
    camera.location = (-2.55, -5.37, 1.34)
    camera.rotation_euler = (Vector((0., .09, .72)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.lens = 40
    if not flags or '根' in flags:
        scene.render.filepath = str(target / '老榕根颈及伏根试样.png')
        bpy.ops.render.render(write_still=True)
    camera.location = (2.07, -2.10, .265)
    camera.rotation_euler = (Vector((.24, -.68, .12)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.lens = 47
    if not flags or '叶' in flags:
        scene.render.filepath = str(target / '根际短草与卷缘叶试样.png')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
