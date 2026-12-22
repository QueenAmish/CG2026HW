"""Extract the live West and North East-Lake ground, water and root anchors without opening the estate."""

from pathlib import Path
import hashlib
import json
import sys

sys.dont_write_bytecode=True

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
GARDEN=HERE.parent
ROOT=GARDEN.parent
BASE=ROOT/'实景精修/装配/南校园地表与景观.blend'
SHAPES=HERE/'对岸实面与树脚.npz'
RECORD=HERE/'对岸实面与树脚.json'
SCOPE=(455.,-125.,576.,-35.)
CAM_DIR=ROOT/'实景精修/检查图/场景实景复核'
MAIN_TILES=('E+01 N-01','E+02 N-01','E+01 N+00','E+02 N+00')
WATER_H=16.06047058


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path,content):
    path.write_text(json.dumps(content,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def bound_name(name):
    if name.startswith(MAIN_TILES):
        return any(x in name for x in ('接地与绿地','道路与广场','运动场','水面'))
    return any(t in name for t in ('北岸真实岸脚','西岸局部湿岸','园东湖西与南岸','园东湖北西岸',
                                    '园东湖北岸','园东湖西岸','临水石砌收口','连续铺面承托',
                                    '素石岸壁','贴岸 · 近岸砾石','贴岸 · 湿脚矮茎',
                                    '贴岸 · 伏生叶','R17/SPORT/way-262345163'))


def flora_name(name):
    return (name.startswith('R17 · east_lake_hill ·') and ' 株' in name) or name.startswith('R17.1 · 园东湖 · ')


def select(scene, preview=False):
    with bpy.data.libraries.load(str(BASE),link=False) as (catalog, chosen):
        names=[name for name in catalog.objects if bound_name(name) or flora_name(name)]
        if preview:
            names.extend(name for name in catalog.objects if (
                'R17 · east_lake_hill ·' in name and '地被' in name) or name.startswith((
                    'R03 地表裁切 ·','主步道','石柱','R17/SPORT/way-262345163','东南旧缓岸至原R03前的接续',
                    'E+00 N-01 · 接地与绿地','贴岸 · 腐叶和小枝')))
        chosen.objects=sorted(set(names))
    layer=bpy.data.collections.new('园东湖当前真实地面和树脚 · 独立只读选件')
    scene.collection.children.link(layer)
    for obj in chosen.objects:
        if obj is not None:
            layer.objects.link(obj)
    scene.view_layers[0].update()
    return list(layer.objects)


def positions(obj):
    coords=np.empty((len(obj.data.vertices),3),np.float32)
    obj.data.vertices.foreach_get('co',coords.ravel())
    pose=np.asarray(obj.matrix_world,dtype=np.float64)
    return coords@pose[:3,:3].T+pose[:3,3]


def kind(obj,material,z):
    role=obj.get('r17_extra_surface_kind','')
    if role=='bank_stone':
        return 'hard'
    label=material.name if material else ''
    name=obj.name+' '+label
    if ('园东湖' in name or '水面' in name) and '路水 · 园东湖' in label and abs(z-WATER_H)<.008:
        return 'water'
    if any(word in name for word in ('运动场','R17/SPORT','篮球')):
        return 'sports'
    if any(word in name for word in ('临水石面','低铺边','花岗岩','压顶','踏面','铺装','道路与广场',
                                     '道路与地面','硬地','步行硬地','车道','步行铺','卵石路','护石','素石岸壁','承托层','铺面下')):
        return 'hard'
    if any(word in name for word in ('校园土草过渡','草坪和绿地','湿土','毛管水线','泥、旧砾','缓岸收圆','局部地表过渡')):
        return 'soil'
    if any(word in name for word in ('湿脚矮茎','近岸砾石','零星低植','伏生叶','旧石湿脚')):
        return 'existing_detail'
    return 'unknown'


def data_triangles(obj):
    mesh=obj.data
    mesh.calc_loop_triangles()
    v=np.empty((len(mesh.loop_triangles),3),np.int32)
    m=np.empty(len(v),np.int32)
    mesh.loop_triangles.foreach_get('vertices',v.ravel())
    mesh.loop_triangles.foreach_get('material_index',m)
    return positions(obj)[v],m


def main():
    base_stamp=sha(BASE)
    scene=bpy.context.scene
    scene.render.threads_mode='FIXED';scene.render.threads=2
    objects=select(scene)
    log={}
    packs={}
    roots=[]
    count=0
    for obj in objects:
        if obj.type!='MESH' or obj.hide_render:
            continue
        maybe_flora=obj.get('r17_tree_ids') or obj.get('r171_east_spawn_ids')
        if maybe_flora:
            identity=obj.get('r17_tree_ids') or obj.get('r171_east_spawn_ids')
            xyz=positions(obj)
            a=SCOPE
            for i,(point,tree_id) in enumerate(zip(xyz,identity)):
                if not (a[0]<=point[0]<=a[2] and a[1]<=point[1]<=a[3]):
                    continue
                dims=obj.data.attributes.get('plant_scale')
                size=dims.data[i].vector[:] if dims else None
                roots.append({'id':tree_id,'host':obj.name,'point':point.tolist(),'model_scale':list(size) if size else None,
                              'form':obj.get('r17_tree_form') or obj.get('r171_east_spawn_kind'),
                              'source':'R09-related retained tree' if obj.get('r17_tree_ids') else 'signed East Lake R3'})
            continue
        if not bound_name(obj.name):
            continue
        raw,mat=data_triangles(obj)
        i,j,k,l=SCOPE
        bounds=(raw[:,:,0].max(1)>=i)&(raw[:,:,0].min(1)<=k)&(raw[:,:,1].max(1)>=j)&(raw[:,:,1].min(1)<=l)
        keep=np.flatnonzero(bounds)
        if not len(keep):continue
        ident=obj.get('feature_id') or obj.get('component_id') or obj.get('stable_id') or obj.name
        for u in sorted(set(mat[keep])):
            retained=raw[keep[mat[keep]==u]]
            slots=obj.material_slots
            material=slots[u].material if len(slots)>u else None
            category=kind(obj,material,float(retained[:,:,2].mean()))
            label=f't{count:03d}'
            packs[label]=retained
            log[label]={'identity':ident,'object':obj.name,'slot':material.name if material else '',
                        'case':category,'triangle_count':len(retained),'lo':retained.min((0,1)).tolist(),'hi':retained.max((0,1)).tolist()}
            count+=1
    assert any(entry['case']=='water' for entry in log.values())
    assert len(roots)>110
    np.savez_compressed(SHAPES,**packs)
    assert base_stamp==sha(BASE)
    write(RECORD,{'native_environment_sha256':base_stamp,'extracted_sha256':sha(SHAPES),'native_scope':SCOPE,
                  'sources':log,'actual_tree_points':roots,'water_z_m':WATER_H,
                  'cameras':{k:read(CAM_DIR/f'{k}_日间复核.json') for k in ('E07','T01')}})
    print('Far shore native extraction',len(roots),len(log),SHAPES.stat().st_size,base_stamp,flush=True)


if __name__=='__main__':
    main()
