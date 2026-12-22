"""Selectively read live tree emitters from the signed environment without opening its scene."""

import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / '实景精修/装配/南校园地表与景观.blend'
FIELD = ROOT / '工作/精修/分栋查地/总装前通路复核/场地索引.json'
DATA = HERE / '现行实例树位.npz'
RECORD = HERE / '现行实例树位.json'
PLAN = ROOT / '园林/接地复筛/tree_candidates.json'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def attrs(obj, key, width=1, default=0.):
    a = obj.data.attributes.get(key)
    if a is None or a.domain != 'POINT':
        return np.full((len(obj.data.vertices), width), default)
    values = np.empty((len(a.data), width), dtype=np.float32 if width > 1 else
                      (np.bool_ if a.data_type == 'BOOLEAN' else np.float32))
    a.data.foreach_get('vector' if width != 1 else 'value', values.ravel())
    return values


def world(obj):
    local = np.empty((len(obj.data.vertices), 3), dtype=np.float32)
    obj.data.vertices.foreach_get('co', local.ravel())
    matrix = np.asarray(obj.matrix_world, dtype=float)
    return local @ matrix[:3, :3].T + matrix[:3, 3]


def bool_masks(obj):
    """Identify named boolean attributes directly connected to a pre-instancing deletion."""
    picks = []
    for m in obj.modifiers:
        if m.type != 'NODES' or not m.show_render or not m.node_group:
            continue
        for node in m.node_group.nodes:
            if node.bl_idname != 'GeometryNodeDeleteGeometry' or node.domain != 'POINT':
                continue
            socket = node.inputs.get('Selection')
            if not socket or len(socket.links) != 1:
                continue
            source = socket.links[0].from_node
            if (source.bl_idname == 'GeometryNodeInputNamedAttribute'
                    and source.data_type == 'BOOLEAN' and not source.inputs['Name'].is_linked):
                attr = source.inputs['Name'].default_value
                if attr in obj.data.attributes and obj.data.attributes[attr].data_type == 'BOOLEAN':
                    picks.append(attr)
    return picks


def choose(name, hero_names):
    return (
        (name.startswith('R17 · ') and ' 株' in name)
        or name in hero_names
        or (name.startswith('R17 北湖 · ') and ' 株' in name)
        or name.startswith('R17.1 · 北湖校外林团')
    )


def probe_bank(obj):
    found = []
    for mod in obj.modifiers:
        if mod.type != 'NODES' or not mod.node_group:
            continue
        for n in mod.node_group.nodes:
            if n.bl_idname == 'GeometryNodeCollectionInfo':
                group = n.inputs['Collection'].default_value
                if group and '树组' in group.name:
                    found.append(group.name)
    return sorted(set(found))


def capture():
    version = sha(BASE)
    assert version == read(FIELD)['parent'], 'Use the matching official surface release'
    proposed = {r['id']: r for r in read(PLAN)['proposed']}
    hero_names = {'R17 · '+r['label'] for r in proposed.values() if r.get('label')}
    scene = bpy.context.scene
    scene.render.threads_mode, scene.render.threads = 'FIXED', 2
    with bpy.data.libraries.load(str(BASE), link=False) as (src, dst):
        dst.objects = sorted(name for name in src.objects if choose(name, hero_names))
        named = [name for name in src.objects if ('树群' in name or '林缘' in name or '乔木' in name
                or '北湖' in name or '对岸' in name or name.startswith('R17 · ') and ' 株' in name)]
    for obj in dst.objects:
        scene.collection.objects.link(obj)
    scene.view_layers[0].update()

    points, forms, identifiers, inventories = [], [], [], []
    for obj in dst.objects:
        role = obj.get('r17_garden_role', '')
        north = obj.get('r17_north_role', '')
        if obj.hide_render or obj.hide_viewport:
            continue
        if role == 'hero_tree_instance':
            identifier = obj['r17_tree_id']
            row = proposed.get(identifier)
            if row is not None:
                points.append([*tuple(obj.matrix_world.translation), row['crown_radius_m'],
                    row['height_m'], *row['crown_offset_xy_m']])
                forms.append(row['form'])
                identifiers.append(identifier)
            continue
        if not (obj.type == 'MESH' and len(obj.data.vertices) and not len(obj.data.polygons)):
            continue
        if role != 'tree_point_instances' and north not in {'palms', 'broadleaf', 'archived_broadleaf'}:
            continue
        xyz = world(obj)
        ids = obj.get('r17_tree_ids') or obj.get('r17_north_ids') or []
        assert len(ids) == len(xyz), obj.name
        form = obj.get('r17_tree_form', '') or ('palm_calibrated' if north == 'palms' else 'rounded_broadleaf')
        disabled = np.zeros(len(xyz), dtype=bool)
        masks = bool_masks(obj)
        for attr in masks:
            disabled |= attrs(obj, attr).ravel()
        scale = attrs(obj, 'plant_scale', width=3, default=1.)
        for i in np.flatnonzero(~disabled):
            identifier = str(ids[i])
            row = proposed.get(identifier, {})
            points.append([*xyz[i], float(row.get('crown_radius_m', 3.7 if north == 'palms'
                           else np.max(scale[i, :2])*4.)), float(row.get('height_m', 12.
                           if north == 'palms' else scale[i, 2]*10.)),
                           *row.get('crown_offset_xy_m', (0., 0.))])
            identifiers.append(identifier)
            forms.append(form)
        inventories.append({'source_object': obj.name, 'role': role or north, 'form': form,
            'visible_points_after_native_deletions': int((~disabled).sum()), 'masked_points': int(disabled.sum()),
            'applied_mask_attributes': masks, 'prototype_banks': probe_bank(obj)})
    assert len(points) >= 4500, (len(points), [o.name for o in dst.objects])
    assert sha(BASE) == version
    np.savez_compressed(DATA, plants=np.asarray(points, dtype=np.float64), id=np.asarray(identifiers), form=np.asarray(forms))
    report = {'environment_sha256': version, 'data_sha256': sha(DATA), 'read_only_source': str(BASE.relative_to(ROOT)),
        'candidate_dimensions_source_sha256': sha(PLAN), 'main_native_instances': len(points),
        'emitter_inventory': inventories, 'related_saved_object_names': named,
        'columns': ['physical x_m', 'physical y_m', 'physical z_m', 'design crown radius_m',
                    'design height_m', 'design off-centre x_m', 'design off-centre y_m']}
    RECORD.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Active R17 tree survey', len(points), len(inventories), version, flush=True)


if __name__ == '__main__':
    capture()
