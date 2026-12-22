"""Save, reopen and inspect the signed 168 balcony grade on selected objects only."""

from pathlib import Path
import gzip
import json
import sys

sys.dont_write_bytecode=True

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import balcony168171 as patch


ROOT=HERE.parents[1]
BASE=ROOT/'实景精修/装配/南校园地表与景观.blend'
FIELD=ROOT/'工作/精修/分栋查地/合并后回读/场地索引.json'
FACADE=ROOT/'实景精修/装配/实网格/000130.blend'
INDEX=ROOT/'实景精修/装配/构件定位/000130.json.gz'
SAVE=HERE/'168首层阳台保存回读.blend'
PROOF=HERE/'168首层阳台独立复验.json'
SHOTS=HERE/'168原位静帧'
VIEWS={'EN2':((824.8,371.32,9.82),(820.66,369.01,8.45),32.0),
       'ESH4':((828.9,369.58,10.12),(825.21,366.46,8.51),34.0)}


def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def mat(label,rgba):
    m=bpy.data.materials.new(label)
    m.use_nodes=True
    m.diffuse_color=rgba
    principal=m.node_tree.nodes.get('Principled BSDF')
    principal.inputs['Base Color'].default_value=rgba
    principal.inputs['Roughness'].default_value=.85
    return m


def scene_new():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.edit.use_global_undo=False
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    scene=bpy.context.scene
    scene.render.threads_mode='FIXED'
    scene.render.threads=2
    return scene


def load(scene):
    field=json.loads(FIELD.read_text(encoding='utf-8'))
    plan=json.loads(patch.SIGN.read_text(encoding='utf-8'))
    if field['parent']!=patch.sha(BASE) or field['parent']!=plan['environment_sha256']:
        raise ValueError('Mother scene changed since the signed balcony triangle capture')
    names=[q['name'] for q in field['objects'] if q['key'] in (patch.HOST,'CAMPUS/TERRAIN/3/1/1')]
    g=bpy.data.collections.new('168 · 现签版公共土和车行面选入')
    scene.collection.children.link(g)
    with bpy.data.libraries.load(str(BASE),link=False) as (known,selected):
        assert set(names)<=set(known.objects)
        selected.objects=names
    for o in selected.objects:
        g.objects.link(o)
    scene.view_layers[0].update()
    return seeds_from_objects(scene,selected.objects)


def seeds_from_objects(scene,objects):
    seeds=[]
    for ob in objects:
        obj=ob.evaluated_get(scene.view_layers[0].depsgraph)
        mesh=obj.data
        points=np.empty((len(mesh.vertices),3),np.float32)
        mesh.vertices.foreach_get('co',points.ravel())
        kinds=np.empty(len(mesh.polygons),np.int32)
        mesh.polygons.foreach_get('material_index',kinds)
        flag=mesh.attributes.get('source_surface_code')
        assert flag is not None and flag.domain=='FACE'
        codes=np.empty(len(mesh.polygons),np.int32)
        flag.data.foreach_get('value',codes)
        seeds.append({'name':ob.name,'points':points,'matrix':np.asarray(obj.matrix_world,dtype=float),
                      'faces':[tuple(r.vertices) for r in mesh.polygons], 'mat_indices':kinds,
                      'mat_count':len(obj.material_slots),'codes':codes,'actual_world':patch.coordinates(obj)})
    return seeds


def extract_public():
    plan=json.loads(patch.SIGN.read_text(encoding='utf-8'))
    field=json.loads(FIELD.read_text(encoding='utf-8'))
    if field['parent']==plan['environment_sha256'] and patch.sha(BASE)==plan['environment_sha256']:
        scene=scene_new()
        return scene,load(scene),{'kind':'selective direct append of signed public environment',
                                  'environment_sha256':plan['environment_sha256']}
    earlier=json.loads(PROOF.read_text(encoding='utf-8'))
    assert earlier['passed'] and earlier['native_public_source_sha256']==plan['environment_sha256']
    assert patch.sha(SAVE)==earlier['native_saved_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(SAVE),use_scripts=False,load_ui=False)
    scene=bpy.context.scene
    assert patch.review(scene)['passed'] and patch.revert(scene)['passed']
    hold=[o for o in scene.objects if o.name.startswith(('E+03 N+01 · 接地与绿地','E+03 N+01 · 地面道路与广场'))]
    assert len(hold)==2
    return scene,seeds_from_objects(scene,hold),{'kind':'signed isolated prior capture, with its reversible display change detached',
                                                'environment_sha256':earlier['native_public_source_sha256'],
                                                'isolated_capture_sha256':earlier['native_saved_sha256']}


def put_soil(scene, seeds):
    g=bpy.data.collections.new('168 · 当前签版公共土和车行面精确提取')
    scene.collection.children.link(g)
    native=[]
    for seed in seeds:
        name=seed['name']
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(seed['points'].tolist(),[],seed['faces'])
        mesh.update()
        for i in range(seed['mat_count']):
            rgba=(.30,.322,.271,1.) if i==1 else (.53,.50,.46,1.)
            mesh.materials.append(mat(name+' · '+str(i),rgba))
        mesh.polygons.foreach_set('material_index',seed['mat_indices'])
        a=mesh.attributes.new('source_surface_code','INT','FACE')
        a.data.foreach_set('value',seed['codes'])
        obj=bpy.data.objects.new(name,mesh)
        obj.matrix_world=Matrix(seed['matrix'].tolist())
        g.objects.link(obj)
        native.append(obj)
    scene.view_layers[0].update()
    for seed,obj in zip(seeds,native):
        assert np.array_equal(seed['actual_world'],patch.coordinates(obj))
    return native


def facade_selection(scene):
    with gzip.open(INDEX,'rt',encoding='utf-8') as file:
        index=json.load(file)['parts']['R17_Out_000130']
    rows=[r for r in index if r[0].startswith(('L1_facade_1_','L2_facade_1_'))
          or (r[0].startswith('L1_') and r[1] in ('window','glazing') and r[0].count('_')<=5)]
    names={r[2] for r in rows}
    with bpy.data.libraries.load(str(FACADE),link=False) as (a,s):
        assert names<=set(a.objects)
        s.objects=sorted(names)
    for obj in s.objects:
        scene.collection.objects.link(obj)
    scene.view_layers[0].update()
    data={obj.name:(patch.coordinates(obj),*patch.faces(obj.data)[:2]) for obj in s.objects}
    result=[]
    for name,role,label,a,b,c,d,room in rows:
        coordinates,indices,owners=data[label]
        hit=coordinates[indices[(owners>=c)&(owners<c+d)]]
        if not len(hit):continue
        if hit[:,:,0].max()>=805. and hit[:,:,1].max()>=349.:
            result.append((name,role,hit))
    return result


def geometry(scene,facade):
    sig=json.loads((HERE/'168首层阳台与接地实网格.json').read_text(encoding='utf8'))
    f=HERE/'168首层阳台与接地实网格.npz'
    assert patch.sha(f)==sig['mesh_extract_sha256']
    declared=np.load(f)
    geometry=bpy.data.collections.new('168 · 保存原板和护栏')
    scene.collection.children.link(geometry)
    materials={'balcony_floor':mat('168保留阳台原板',( .735,.709,.652,1.)),
               'railing':mat('168保留原栏与支墩',(.493,.476,.433,1.)),
               'floor':mat('168建筑首层原板',(.538,.506,.456,1.)),
               'site':mat('168保留原入口铺面',(.65,.627,.583,1.)),
               'wall':mat('168墙原开口与墙段',(.68,.64,.578,1.)),
               'window':mat('168既有窗框',(.34,.36,.37,1.)),
               'glazing':mat('168玻璃检查色',(.47,.51,.53,1.))}
    origs=[(r['id'],r['role'],declared[r['mesh_key']]) for r in sig['components'] if r['role'] in materials]
    for name,role,t in origs+facade:
        vertices,inv=np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
        anchor=np.round(vertices.mean(0))
        data=bpy.data.meshes.new(name)
        data.from_pydata((vertices-anchor).tolist(),[],inv.reshape(-1,3).tolist())
        data.materials.append(materials.get(role,materials['wall']))
        data.update()
        obj=bpy.data.objects.new(name,data)
        obj.location=anchor
        obj['published_component']=name
        geometry.objects.link(obj)
    scene.view_layers[0].update()
    return geometry


def signature(obj):
    import hashlib
    blob=hashlib.sha256()
    xyz=patch.coordinates(obj)
    for values in (xyz,*patch.faces(obj.data)):
        blob.update(values.tobytes())
    return blob.hexdigest()


def verify():
    origin,extracted,provenance=extract_public()
    facade=facade_selection(origin)
    scene=scene_new()
    objects=put_soil(scene,extracted)
    structure=geometry(scene,facade)
    initial={o.name:signature(o) for o in [*objects,*structure.objects]}
    proof=patch.apply(scene)
    print('168 first',proof,flush=True)
    assert proof['passed']
    twice=patch.apply(scene)
    assert twice['passed'] and twice['reused']
    for blocks in (bpy.data.images,bpy.data.materials,bpy.data.textures,bpy.data.node_groups,bpy.data.collections):
        for unused in blocks:
            if unused.use_fake_user:
                unused.use_fake_user=False
    bpy.data.orphans_purge(do_recursive=True)
    assert not any(image.packed_file for image in bpy.data.images)
    bpy.ops.wm.save_as_mainfile(filepath=str(SAVE),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(SAVE),use_scripts=False,load_ui=False)
    scene=bpy.context.scene
    reopened=patch.review(scene)
    restored=patch.revert(scene)
    source_retained=all(signature(scene.objects[n])==v for n,v in initial.items())
    back=patch.apply(scene)
    reattached=bool(back['passed'] and back['reattached_saved_layer'])
    patch.revert(scene)
    link_count=sum(len(lib.users_id) for lib in bpy.data.libraries)
    receipt={'passed':reopened['passed'] and restored['passed'] and source_retained and link_count==0 and reattached,
             'native_public_source_sha256':provenance['environment_sha256'],'native_saved_sha256':patch.sha(SAVE),
             'local_capture_provenance':provenance,'published_fixture_bytes':SAVE.stat().st_size,
             'source_identity_after_return':source_retained,'native_library_links':link_count,'reopened_no_scripts':True,
             'first':proof,'repeated_reused':twice['reused'],'reopened':reopened,'rollback':restored,'reattached_after_rollback':reattached}
    write(PROOF,receipt)
    print('168 INDEPENDENT REOPEN',receipt,flush=True)
    assert receipt['passed']


def pictures():
    SHOTS.mkdir(exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SAVE),use_scripts=False,load_ui=False)
    scene=bpy.context.scene
    assert patch.review(scene)['passed']
    assert patch.revert(scene)['passed']
    scene.render.engine='CYCLES'
    scene.cycles.samples=9
    scene.cycles.device='CPU'
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4
    scene.render.threads=2
    scene.render.threads_mode='FIXED'
    scene.render.resolution_x=650
    scene.render.resolution_y=420
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    sun=bpy.data.lights.new('168 · 接地核查日照','SUN')
    sun.energy=1.6
    sun.angle=.24
    look=bpy.data.objects.new(sun.name,sun)
    look.rotation_euler=(.38,-.48,.11)
    scene.collection.objects.link(look)
    world=bpy.data.worlds.new('168 · 中性白模')
    world.use_nodes=True
    world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.58,.58,.56,1.)
    world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.56
    scene.world=world
    cams={}
    for key,(eye,aim,lens) in VIEWS.items():
        c=bpy.data.cameras.new(key);c.lens=lens
        c.clip_start=.03;c.clip_end=100.
        cam=bpy.data.objects.new(key,c);cam.location=eye
        cam.rotation_euler=(Vector(aim)-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.collection.objects.link(cam)
        cams[key]=cam
    hashes={}
    for phase in ('改前','改后'):
        if phase=='改后':
            applied=patch.apply(scene)
            assert applied['passed'],applied
        for key,cam in cams.items():
            scene.camera=cam
            target=SHOTS/f'{key}_{phase}.png'
            scene.render.filepath=str(target)
            bpy.ops.render.render(write_still=True)
            hashes[target.name]=patch.sha(target)
    write(HERE/'168同机位留档.json',{'views':VIEWS,'files':hashes,'native_candidate_sha256':patch.sha(SAVE)})


if __name__=='__main__':
    stage=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'verify'
    (pictures if stage=='shot' else verify)()
