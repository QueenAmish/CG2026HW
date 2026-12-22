"""A reversible pair of underside closures within the existing 162 courtyard roof openings."""

from pathlib import Path
import hashlib
import json
import sys

import bpy
import bmesh
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.dont_write_bytecode=True

import ground162171 as site


CONTROLS=HERE/'162双车槽庭下盖板控制.npz'
RECEIPT=HERE/'162双车槽庭下盖板指纹.json'
LIBRARY=HERE/'162庭面下双车槽盖板.blend'
FINGERPRINT=HERE/'162庭面下双车槽盖板小库.json'
LAYER='R17.1 · 162 共享庭面下双槽盖板'
PREFIX='R171/162/COVER/'
STAMP='r171_162_soffit_token'
ROOMS=('WEST','EAST')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def concrete():
    material=bpy.data.materials.new('162 地库盖板 · 哑光现浇灰')
    material.diffuse_color=(.515,.50,.462,1.)
    material.use_nodes=True
    nodes=material.node_tree.nodes
    new=nodes.new
    link=material.node_tree.links.new
    pbr=nodes.get('Principled BSDF')
    pbr.inputs['Roughness'].default_value=.83
    pbr.inputs['Specular IOR Level'].default_value=.26
    coord=new('ShaderNodeTexCoord')
    noise=new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=17.5
    ramp=new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position=.19
    ramp.color_ramp.elements[0].color=(.348,.341,.310,1.)
    ramp.color_ramp.elements[1].position=.81
    ramp.color_ramp.elements[1].color=(.548,.526,.480,1.)
    fine=new('ShaderNodeTexNoise')
    fine.inputs['Scale'].default_value=218.0
    groove=new('ShaderNodeBump')
    groove.inputs['Strength'].default_value=.27
    groove.inputs['Distance'].default_value=.002
    link(coord.outputs['Object'],noise.inputs['Vector'])
    link(coord.outputs['Object'],fine.inputs['Vector'])
    link(noise.outputs['Fac'],ramp.inputs['Fac'])
    link(ramp.outputs['Color'],pbr.inputs['Base Color'])
    link(fine.outputs['Fac'],groove.inputs['Height'])
    link(groove.outputs['Normal'],pbr.inputs['Normal'])
    return material


def add_mesh(parent, key, packed, mat):
    name=('162 · 西车槽庭下盖板' if key=='WEST' else '162 · 东车槽庭下盖板')
    verts=packed[key.lower()+'_vertices']
    origin=np.round(verts.mean(0))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata((verts-origin).tolist(),[],packed[key.lower()+'_faces'].tolist())
    mesh.materials.append(mat)
    mesh.update()
    shell=bmesh.new()
    shell.from_mesh(mesh)
    assert all(ed.is_manifold for ed in shell.edges)
    assert shell.calc_volume(signed=True)>0
    shell.free()
    obj=bpy.data.objects.new(name,mesh)
    obj.location=origin
    obj['component_id']=PREFIX+key
    obj['part_id']='SYSU-SC-DRAFT-PART-000282'
    obj['environment_role']='garage_covered_access_soffit'
    obj['evidence_state']='inferred_at_exact_saved_roof_openings'
    obj['source_components']='B1-ROOF-DECK · B1-DRIVE-'+key
    parent.objects.link(obj)
    return obj


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.threads_mode='FIXED'
    scene.render.threads=2
    token=sha(CONTROLS)
    note=read(RECEIPT)
    assert token==note['control_sha256']
    mat=concrete()
    packed=np.load(CONTROLS)
    group=bpy.data.collections.new(LAYER)
    group[STAMP]=token
    for key in ROOMS:
        add_mesh(group,key,packed,mat)
    bpy.data.libraries.write(str(LIBRARY),{group},fake_user=True,compress=True)
    record={'sha256':sha(LIBRARY),'control_sha256':token,'library_file':LIBRARY.name,'bytes':LIBRARY.stat().st_size,
            'texture_dependencies':0,'read_only_environment_sha256':note['reopened_terrain_sha256']}
    FINGERPRINT.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('162 SOFFIT SOURCE',record,flush=True)


def apply(scene):
    token=sha(CONTROLS)
    note=read(FINGERPRINT)
    if token!=note['control_sha256'] or sha(LIBRARY)!=note['sha256']:
        return {'passed':False,'reason':'162 signed courtyard soffit package assets no longer correspond'}
    old=scene.collection.children.get(LAYER)
    if old:
        return dict(review(scene),reused=True)
    if not any(obj.get('component_id')==site.PREFIX+'SOIL-REJOIN' for obj in scene.objects):
        return {'passed':False,'reason':'The existing 162 public-soil rejoin is required'}
    chosen=bpy.data.collections.get(LAYER)
    if chosen is None:
        with bpy.data.libraries.load(str(LIBRARY),link=False) as (available,load):
            assert LAYER in available.collections
            load.collections=[LAYER]
        chosen=load.collections[0]
    if chosen.library or chosen.get(STAMP)!=token:
        return {'passed':False,'reason':'An alternate 162 soffit collection is already present'}
    scene.collection.children.link(chosen)
    scene.view_layers[0].update()
    answer=review(scene)
    if not answer['passed']:
        revert(scene)
    return dict(answer,reused=False)


def review(scene):
    group=scene.collection.children.get(LAYER)
    if group is None or group.get(STAMP)!=sha(CONTROLS):
        return {'passed':False,'reason':'The signed 162 cover is absent'}
    site_base=site.source(scene)
    contact=next((obj for obj in scene.objects if obj.get('component_id')==site.PREFIX+'SOIL-REJOIN'),None)
    if contact is None:
        return {'passed':False,'reason':'162 existing revised public-soil fragments missing'}
    candidate={obj.get('component_id'):obj for obj in group.objects}
    if set(candidate)!={PREFIX+key for key in ROOMS}:
        return {'passed':False,'reason':'Expected two new soffit objects'}
    scene.view_layers[0].update()
    packed=np.load(CONTROLS)
    field_range=np.array([[580.,335.,2.],[711.,379.,13.]])
    public=site.evaluated_bvh(scene,site_base,field_range),site.evaluated_bvh(scene,contact,field_range)
    checks={}
    for side in ROOMS:
        cap=candidate[PREFIX+side]
        p,_=site.matrices(cap)
        target=packed[side.lower()+'_vertices']
        if (not p.shape==target.shape) or np.max(abs(p-target))>.00006:
            return {'passed':False,'reason':'Measured signed soffit vertices moved','side':side}
        tree=site.evaluated_bvh(scene,cap,field_range)
        test=packed[side.lower()+'_cap_controls']
        actual=[]
        for x,y,expected,drive in test:
            found=tree.ray_cast((x,y,drive+.08),(0,0,1),5.)[0]
            actual.append(found.z if found is not None else -np.inf)
        observed=np.asarray(actual)
        misses=int((~np.isfinite(observed)).sum())
        lowest=float(np.min(observed-test[:,3]))
        dev=float(np.max(abs(observed-test[:,2])))
        samples=packed[side.lower()+'_public_controls']
        dz=[];remaining=[]
        for x,y,known in samples:
            tops=[location.z for bv in public if (location:=bv.ray_cast((x,y,14.),(0,0,-1),11.)[0]) is not None]
            current=max(tops,default=-np.inf)
            dz.append(abs(current-known))
            over=tree.ray_cast((x,y,13.),(0,0,-1),10.)[0]
            remaining.append(current-(over.z if over is not None else np.inf))
        proof={'covered_drive_controls':len(test),'missing_new_ceiling':misses,'minimum_vehicle_height_m':lowest,
               'maximum_soffit_profile_error_m':dev,'public_surface_controls':len(samples),'public_surface_max_delta_m':float(max(dz)),
               'minimum_cover_above_solid_soffit_m':float(min(remaining))}
        proof['passed']=bool(misses==0 and lowest>=2.278 and dev<=.004 and max(dz)<=.001 and min(remaining)>=.030)
        checks[side]=proof
    return {'passed':all(row['passed'] for row in checks.values()),'roof_undercrossings':checks,
            'geometry_sha256':group[STAMP],'ordinary_courtyard_and_drive_objects_preserved':True}


def revert(scene):
    group=scene.collection.children.get(LAYER)
    if group is None:
        return {'passed':True,'removed':False}
    scene.collection.children.unlink(group)
    scene.view_layers[0].update()
    return {'passed':True,'removed':True}


if __name__=='__main__':
    build()
