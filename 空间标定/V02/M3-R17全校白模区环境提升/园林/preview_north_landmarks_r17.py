"""Read the saved planting into small CPU stills at its real registered positions."""

import hashlib
from collections import Counter
import json
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUTPUT = HERE / '北湖标志群落/同机位静态样图'
BUILDINGS = ROOT / '建筑/材质库'
GATE = ROOT / '道路/北门接回/R17北门滨江材质.blend'
GATE_COLLECTION = 'R17 · 北门牌坊及滨江接回'
GROVE_LIBRARY = HERE / '北门校外林团/北门校外林团.blend'
GROVE_COLLECTION = 'R17 · 北门校外两翼林团'
HDR_SKY = ROOT.parent / 'M3-R15.2北湖岸线与草地精修/材质/partly_cloudy_4k.hdr'
VIEWS = {'F01': '北湖校方实景同向', 'F02': '学人馆外露和根际', 'F03': '北湖东岸层次',
         'N08': '学人馆入口与池岸', 'LNG': '岭南堂南庭行植', 'SWG': '松园湖西南林缘'}
CAMPUS_VIEW_WINDOWS = {'F01': (48., 443., 332., 825.), 'F02': (66., 464., 238., 714.),
                       'F03': (87., 485., 276., 755.), 'N08': (73., 506., 205., 626.),
                       'LNG': (4., 298., 219., 477.), 'SWG': (159., 275., 451., 475.)}
PREVIEW_CULL = 'r17_north_temporary_frame_crop'


def fingerprint(p):
    with p.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read_exterior(scene, path, collection):
    if scene.collection.children.get(collection):
        return None
    if not path.is_file():
        return None
    with bpy.data.libraries.load(str(path), link=False) as (library, local):
        if collection not in library.collections:
            raise ValueError(f'{path.name} lacks {collection}')
        local.collections = [collection]
    scene.collection.children.link(local.collections[0])
    return {'name': collection, 'library': str(path.relative_to(ROOT)), 'sha256': fingerprint(path)}


def lighting(scene, *, reference_sky=False):
    for obj in scene.objects:
        if obj.type == 'LIGHT':
            obj.hide_render = True
    sky = bpy.data.worlds.new('北湖同机位小样 · 日间天空')
    sky.use_nodes = True
    bg = sky.node_tree.nodes.get('Background')
    if reference_sky and HDR_SKY.is_file():
        graph = sky.node_tree
        environment = graph.nodes.new('ShaderNodeTexEnvironment')
        environment.image = bpy.data.images.load(str(HDR_SKY), check_existing=True)
        spin = graph.nodes.new('ShaderNodeVectorRotate')
        spin.rotation_type = 'Z_AXIS'
        spin.inputs['Angle'].default_value = math.radians(112.)
        direction = graph.nodes.new('ShaderNodeTexCoord')
        graph.links.new(direction.outputs['Generated'], spin.inputs['Vector'])
        graph.links.new(spin.outputs[0], environment.inputs['Vector'])
        capped = graph.nodes.new('ShaderNodeVectorMath')
        capped.operation = 'MINIMUM'
        capped.inputs[1].default_value = (7., 7., 7.)
        graph.links.new(environment.outputs['Color'], capped.inputs[0])
        graph.links.new(capped.outputs['Vector'], bg.inputs['Color'])
        bg.inputs['Strength'].default_value = 1.50
        source_name = 'R15.2 / Poly Haven Kloofendal 48d Partly Cloudy Pure Sky (CC0)'
    else:
        atmosphere = sky.node_tree.nodes.new('ShaderNodeTexSky')
        types = {item.identifier for item in atmosphere.bl_rna.properties['sky_type'].enum_items}
        atmosphere.sky_type = next(kind for kind in ('MULTIPLE_SCATTERING', 'NISHITA', 'HOSEK_WILKIE') if kind in types)
        if hasattr(atmosphere, 'sun_elevation'):
            atmosphere.sun_elevation = .66
            atmosphere.sun_rotation = 2.62
            atmosphere.sun_disc = False
        bg.inputs['Strength'].default_value = .075
        sky.node_tree.links.new(atmosphere.outputs[0], bg.inputs['Color'])
        source_name = '北湖独立原型日间天空'
    scene.world = sky
    source = bpy.data.lights.new('北湖同机位小样 · 柔射日光', 'SUN')
    source.energy = 1.9
    source.color = (1., .94, .85)
    source.angle = .085
    lamp = bpy.data.objects.new(source.name, source)
    scene.collection.objects.link(lamp)
    lamp.rotation_euler = Vector((-.53, .36, -.77)).to_track_quat('-Z', 'Y').to_euler()
    return source_name


def configure(scene):
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 12
    scene.cycles.adaptive_threshold = .065
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.cycles.transmission_bounces = 3
    scene.cycles.transparent_max_bounces = 4
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    scene.render.resolution_x = 720
    scene.render.resolution_y = 480
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.use_persistent_data = False
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    if hasattr(scene.cycles, 'use_camera_cull'):
        scene.cycles.use_camera_cull = True
        scene.cycles.camera_cull_margin = .12


def crop_group():
    graph = bpy.data.node_groups.new('北湖静态检查临时裁出远区实例', 'GeometryNodeTree')
    for mode in ('INPUT', 'OUTPUT'):
        graph.interface.new_socket(name='Geometry', socket_type='NodeSocketGeometry', in_out=mode)
    nodes = graph.nodes
    start = nodes.new('NodeGroupInput')
    finish = nodes.new('NodeGroupOutput')
    cut = nodes.new('GeometryNodeDeleteGeometry')
    cut.domain = 'POINT'
    tag = nodes.new('GeometryNodeInputNamedAttribute')
    tag.data_type = 'BOOLEAN'
    tag.inputs['Name'].default_value = PREVIEW_CULL
    graph.links.new(tag.outputs['Attribute'], cut.inputs['Selection'])
    graph.links.new(start.outputs[0], cut.inputs['Geometry'])
    graph.links.new(cut.outputs[0], finish.inputs[0])
    return graph


def confine_preview(scene, keys):
    windows = [CAMPUS_VIEW_WINDOWS[k] for k in keys]
    point_kinds = {'tree_point_instances', 'ground_point_instances', 'palms', 'shore_planting'}
    filter_node = crop_group()
    counts = {'hidden_meshes_or_anchors': 0, 'excluded_instance_points': 0, 'remaining_instance_points': 0}

    def inside(points):
        keep = np.zeros(len(points), dtype=bool)
        for x0, y0, x1, y1 in windows:
            keep |= ((points[:, 0] >= x0) & (points[:, 0] <= x1) & (points[:, 1] >= y0) & (points[:, 1] <= y1))
        return keep

    for obj in list(scene.objects):
        if obj.hide_render:
            continue
        role = obj.get('r17_north_role') or obj.get('r17_garden_role')
        matrix = obj.matrix_world
        if obj.type == 'EMPTY' and role == 'hero_tree_instance':
            if not inside(np.array([matrix.translation]))[0]:
                obj.hide_render = True
                counts['hidden_meshes_or_anchors'] += 1
            continue
        if obj.type != 'MESH':
            continue
        if role in point_kinds or role == 'archived_broadleaf':
            points = np.empty((len(obj.data.vertices), 3), dtype=np.float32)
            obj.data.vertices.foreach_get('co', points.ravel())
            world_points = points @ np.array(matrix.to_3x3(), dtype=np.float64).T + np.array(matrix.translation)
            keep = inside(world_points)
            counts['remaining_instance_points'] += int(keep.sum())
            counts['excluded_instance_points'] += int((~keep).sum())
            if not keep.any():
                obj.hide_render = True
            elif not keep.all():
                attr = obj.data.attributes.new(PREVIEW_CULL, 'BOOLEAN', 'POINT')
                attr.data.foreach_set('value', ~keep)
                mod = obj.modifiers.new('仅静态小样的循环区域', 'NODES')
                mod.node_group = filter_node
                obj.modifiers.move(len(obj.modifiers) - 1, 0)
            continue
        corners = np.array([matrix @ Vector(q) for q in obj.bound_box])
        left, bottom = corners.min(axis=0)[:2]
        right, top = corners.max(axis=0)[:2]
        if not any(left <= x1 and right >= x0 and bottom <= y1 and top >= y0 for x0, y0, x1, y1 in windows):
            obj.hide_render = True
            counts['hidden_meshes_or_anchors'] += 1
    return counts


def prototype_still():
    sys.path.insert(0, str(HERE))
    from north_plants_r17 import palm_library, shore_stock

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    shown = [('tall_palm', 0, (-3.8, 3., 0.)), ('tall_palm', 1, (3.9, 4.5, 0.)),
             ('low_palm', 0, (-4.5, -3.5, 0.)), ('low_palm', 1, (1.2, -1., 0.)),
             ('fan_palm', 1, (5.4, -.2, 0.))]
    for role, variant, xyz in shown:
        tree = palm_library(role, 'near').objects[variant]
        anchor = bpy.data.objects.new(tree.name, None)
        anchor.instance_type = 'COLLECTION'
        anchor.instance_collection = tree.instance_collection
        anchor.location = xyz
        scene.collection.objects.link(anchor)
    rng = random.Random(7102)
    for i in range(180):
        theta = rng.random() * math.tau
        distance = .34 + 1.91 * rng.random() ** .72
        foot = shown[2 + i % 3][2]
        kind = ('runners', 'forb', 'shrub')[i % 3]
        mesh = shore_stock(kind, i % 2, True)
        clump = bpy.data.objects.new(mesh.name, mesh)
        clump.location = (foot[0] + math.cos(theta) * distance, foot[1] + math.sin(theta) * distance, -.007)
        clump.rotation_euler.z = theta * 1.53
        amount = rng.uniform(.54, 1.19)
        clump.scale = (amount, amount, amount * rng.uniform(.86, 1.11))
        scene.collection.objects.link(clump)
    dry = bpy.data.meshes.new('北湖独立树样的接触面')
    dry.from_pydata([(-200., -200., 0.), (200., -200., 0.), (200., 200., 0.), (-200., 200., 0.)], [], [(0, 1, 2, 3)])
    top = bpy.data.objects.new(dry.name, dry)
    scene.collection.objects.link(top)
    soil = bpy.data.materials.new('独立原型 · 米制湿土')
    soil.use_nodes = True
    nodes = soil.node_tree.nodes
    links = soil.node_tree.links
    pbr = nodes.get('Principled BSDF')
    pbr.inputs['Roughness'].default_value = .9
    diffuse = nodes.new('ShaderNodeTexNoise')
    diffuse.inputs['Scale'].default_value = 6.8
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (.105, .075, .044, 1.)
    ramp.color_ramp.elements[1].color = (.187, .172, .091, 1.)
    links.new(nodes.new('ShaderNodeTexCoord').outputs['Object'], diffuse.inputs['Vector'])
    links.new(diffuse.outputs['Fac'], ramp.inputs[0])
    links.new(ramp.outputs['Color'], pbr.inputs['Base Color'])
    dry.materials.append(soil)
    eye = (17.7, -25.1, 4.7)
    aim = (.0, 1.7, 7.9)
    optics = bpy.data.cameras.new('棕榈结构与连续地被试样')
    optics.lens = 38.
    camera = bpy.data.objects.new(optics.name, optics)
    camera.location = eye
    camera.rotation_euler = (Vector(aim) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(camera)
    scene.camera = camera
    lighting(scene)
    configure(scene)
    scene.render.filepath = str(OUTPUT.parent / '独立棕榈及根际原型.png')
    bpy.ops.render.render(write_still=True)


def main():
    if '--stock' in sys.argv:
        return prototype_still()
    scene = bpy.context.scene
    source = Path(bpy.data.filepath)
    if not scene.get('r17_landmark_planting'):
        raise ValueError('Open the saved North Lake garden assembly for the same-view stills')
    arguments = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['F01']
    keys = [value for value in arguments if value in VIEWS]
    retired_coping_faces = 0
    if '--clean-old-rim' in arguments:
        sys.path.insert(0, str(ROOT))
        from old_rim17 import audit_rim, clear_old_rim
        clear_old_rim(scene)
        checked = audit_rim(scene)
        if not checked['passed']:
            raise ValueError('The temporary lake preview still contains old vertical coping polygons')
        retired_coping_faces = sum(checked['retired'].values())
    OUTPUT.mkdir(exist_ok=True, parents=True)
    cameras = {o.get('r17_north_view'): o for o in scene.objects if o.get('r17_north_view')}
    supplemental = []
    codes = {'F01': ('000049',), 'F02': ('000049',), 'N08': ('000049',), 'LNG': ('000002',)}
    for code in sorted({c for key in keys for c in codes.get(key, ())}):
        if item := read_exterior(scene, BUILDINGS / f'{code}.blend', 'Exterior_' + code):
            supplemental.append(item)
    if 'F01' in keys and (item := read_exterior(scene, GATE, GATE_COLLECTION)):
        supplemental.append(item)
    if '--gate-groves' in arguments:
        if not GROVE_LIBRARY.is_file():
            raise ValueError('The independently checked exterior grove package is missing')
        if item := read_exterior(scene, GROVE_LIBRARY, GROVE_COLLECTION):
            supplemental.append(item)
    scene.view_layers[0].update()
    crop = confine_preview(scene, keys)
    light_source = lighting(scene, reference_sky=True)
    configure(scene)
    scene.view_settings.exposure = .15
    source_hash = fingerprint(source)
    journal = OUTPUT / '静态样图相机与来源.json'
    table = json.loads(journal.read_text(encoding='utf-8')) if journal.is_file() else {}
    if table.get('source_sha256') != source_hash:
        table = {'source_sha256': source_hash, 'views': {}}
    for key in keys:
        cam = cameras[key]
        scene.camera = cam
        cam.data.clip_end = 500.
        scene.view_layers[0].update()
        palm_lods = Counter()
        for entry in bpy.context.evaluated_depsgraph_get().object_instances:
            if not entry.is_instance or not entry.instance_object:
                continue
            name = entry.instance_object.name
            if name.startswith(('R17 · tall_palm · ', 'R17 · low_palm · ')) and '环痕老茎' in name:
                _, species, level, *_ = name.split(' · ')
                palm_lods[species + ' ' + level] += 1
        target = OUTPUT / (key + '_' + VIEWS[key] + '.png')
        scene.render.filepath = str(target)
        bpy.ops.render.render(write_still=True)
        table['views'][key] = dict(image=target.name, sha256=fingerprint(target), eye=list(cam.location),
                                   matrix_world=[list(row) for row in cam.matrix_world], lens_mm=cam.data.lens,
                                   supplemental=supplemental, temporary_spatial_preview=crop, lighting=light_source,
                                   temporarily_retired_old_coping_faces=retired_coping_faces,
                                   native_palm_instance_tiers=dict(palm_lods))
        journal.write_text(json.dumps(table, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
