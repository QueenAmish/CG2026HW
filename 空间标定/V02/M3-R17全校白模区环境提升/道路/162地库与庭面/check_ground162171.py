"""Read, save and reopen the independent 162 local work with the signed public terrain."""

import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from capture162_ground171 import EXPECTED_LAND, ENV, GIVEN, append, sha
import ground162171 as ground


PROOF=HERE/'162显示修订独立复验.json'
SAVE=HERE/'162地库与庭面局部复验.blend'


def new():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    options=bpy.context.preferences
    options.filepaths.save_version=0
    options.filepaths.file_preview_type='NONE'
    options.edit.use_global_undo=False
    scene=bpy.context.scene
    scene.render.threads_mode='FIXED'
    scene.render.threads=3
    return scene


def simple(name, rgba):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=rgba
    mat.use_nodes=True
    mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=rgba
    mat.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.87
    return mat


def site(scene, optional_road=False):
    ids=[ground.SOIL]
    if optional_road:
        ids.append('CAMPUS/TERRAIN/2/1/1')
    data=json.loads((GIVEN/'场地索引.json').read_text(encoding='utf-8'))
    names=[r['name'] for r in data['objects'] if r['key'] in ids]
    collection=bpy.data.collections.new('162周边 · 实际土面只读抽取')
    scene.collection.children.link(collection)
    host=append(ENV,names,collection)
    for obj in host.values():
        for i,slot in enumerate(obj.material_slots):
            value=slot.material.diffuse_color[:] if slot.material else (.56,.55,.51,1.)
            slot.material=simple(f'Neutral detail · {obj.name} · {i}',tuple(value))
    return ground.source(scene)


def construction(scene, *, full=False):
    # Independent verification geometry is the exact faces read from the final split model; only material color changes.
    p=HERE/'162局部实网格.npz'
    m=json.loads((HERE/'162局部实网格索引.json').read_text(encoding='utf-8'))
    assert sha(p)==m['its_sha256']
    archive=np.load(p)
    colors={'floor':(.66,.655,.64,1.),'column':(.64,.64,.62,1.),'foundation':(.59,.585,.57,1.),
            'site':(.57,.57,.55,1.),'wall':(.65,.645,.63,1.),'stair':(.72,.72,.70,1.),'rail':(.30,.315,.32,1.)}
    stage=bpy.data.collections.new('162与161 · 原实网格选择')
    scene.collection.children.link(stage)
    protected={'B1-ROOF-DECK','B1-FLOOR','B1-DRIVE-EAST','B1-DRIVE-WEST','B1-DRIVE-EAST-WALLS','B1-DRIVE-WEST-WALLS',
               'SITE-ENTRY-WALK','SITE-NORTH-PORCH-LANDING','SITE-PLINTH','SITE-NORTH-PORCH-FOUNDATION',
               'L1-FLOOR-PLATE','L1-STRUCTURAL-SLAB','B1-CLOSING-WALLS','ST-CENTRAL-B1-L1-TREADS',
               'ST-CENTRAL-B1-L1-GUARDS','L1-S-PORCH-DECK','161-SITE-STRUCTURAL-PLINTH'}
    materials={r:simple('原保存构件·'+r,v) for r,v in colors.items()}
    for row in m['components']:
        if row['code'] not in ('000282','000283') or not (full or row['id'] in protected):
            continue
        triangles=archive[row['mesh_key']]
        all_xyz=triangles.reshape(-1,3)
        xyz,face=np.unique(all_xyz,axis=0,return_inverse=True)
        cent=np.round(xyz.mean(0))
        mesh=bpy.data.meshes.new(row['id'])
        mesh.from_pydata((xyz-cent).tolist(),[],face.reshape(-1,3).tolist())
        mesh.materials.append(materials[row['role']])
        mesh.update()
        obj=bpy.data.objects.new(row['id'],mesh)
        obj.location=cent
        stage.objects.link(obj)
        obj['source_component_id']=row['id']
        obj['source_part']=row['code']
    scene.view_layers[0].update()
    return stage


def mesh_digest(obj):
    h=hashlib.sha256()
    v,t=ground.matrices(obj)
    ids,owner, loop=ground.vertex_indices(obj.data)
    material=np.empty(len(obj.data.polygons),dtype=np.int32)
    obj.data.polygons.foreach_get('material_index',material)
    for arr in (v,ids,owner,loop,material):
        h.update(arr.tobytes())
    return h.hexdigest()


def verify():
    assert sha(ENV)==EXPECTED_LAND
    scene=new()
    original=site(scene, True)
    structure=construction(scene)
    before=mesh_digest(original)
    roadway=next(obj for obj in scene.objects if obj.name.startswith('E+02 N+01 · 地面道路与广场'))
    original_road=mesh_digest(roadway)
    previous_structure={o.name:mesh_digest(o) for o in structure.objects}
    first=ground.apply(scene)
    print('162 first',first,flush=True)
    if not first['passed']:
        PROOF.write_text(json.dumps({'passed':False,'failure':first},ensure_ascii=False,indent=2),encoding='utf-8')
        raise ValueError('162 independent initial application failed')
    repeat=ground.apply(scene)
    site_unchanged=mesh_digest(original)==before
    material_loaded=sum(len(library.users_id) for library in bpy.data.libraries)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(SAVE),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(SAVE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    after=ground.review(scene)
    withdrawal=ground.revert(scene)
    pristine=mesh_digest(ground.source(scene))==before
    probe_road=next(obj for obj in scene.objects if obj.name.startswith('E+02 N+01 · 地面道路与广场'))
    road_keep=mesh_digest(probe_road)==original_road
    buildings=all(mesh_digest(scene.objects[name])==digest for name,digest in previous_structure.items())
    links=sum(len(library.users_id) for library in bpy.data.libraries)
    result={'passed':all((site_unchanged,first['passed'],repeat['passed'],repeat['reused'],after['passed'],withdrawal['passed'],
                         pristine,road_keep,buildings,links==0,sha(ENV)==EXPECTED_LAND)),
            'public_source_sha256':EXPECTED_LAND,'independent_local_file_sha256':sha(SAVE),
            'baseline_raw_mesh_unchanged':site_unchanged,'saved_disabled_scripts':True,'private_archives_only':material_loaded==0,
            'native_road_mesh_equal':road_keep,'native_161_162_architecture_mesh_equal':buildings,
            'saved_external_dependencies':links,'baseline_after_withdrawal_matches':pristine,
            'startup':first,'reopened_review':after,'repeat_uses_same_modifier':repeat['reused'],'withdrawal':withdrawal}
    PROOF.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('162 VERIFY',result,flush=True)
    if not result['passed']:
        raise ValueError('162 independent saved validation failed')


if __name__=='__main__':
    verify()
