"""Read nearby signed R17 exterior meshes in their native metre coordinates."""
from pathlib import Path
import bpy, hashlib, json, numpy as np
from collections import defaultdict

HERE=Path(__file__).resolve().parent
R17=HERE.parents[2]/'M3-R17全校白模区环境提升'
OUT=HERE/'既有邻栋实网与色谱.json'

def digest(path):
    with open(path,'rb') as file:
        return hashlib.file_digest(file,'sha256').hexdigest()

def read(code):
    path=R17/'实景精修/装配/实网格'/f'{code}.blend'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(path),link=True) as (catalog,target):
        assert 'R17_Out_'+code in catalog.collections
        target.collections=['R17_Out_'+code]
    group=target.collections[0]
    bpy.context.scene.collection.children.link(group)
    bpy.context.view_layer.update()
    points=[]; mats=defaultdict(float); rgb={}
    for o in group.all_objects:
        if o.type!='MESH' or o.hide_render:continue
        mesh=o.data; m=len(mesh.polygons)
        if not m:continue
        x=np.zeros((len(mesh.vertices),3),dtype='f')
        mesh.vertices.foreach_get('co',x.ravel())
        trans=np.asarray(o.matrix_world,dtype='d');w=x@trans[:3,:3].T+trans[:3,3]
        points.append(w)
        areas=np.empty(m,'f');idx=np.empty(m,'i')
        mesh.polygons.foreach_get('area',areas)
        mesh.polygons.foreach_get('material_index',idx)
        sums=np.bincount(idx,weights=areas,minlength=len(o.material_slots))
        for slot,area in zip(o.material_slots,sums):
            if not slot.material: continue
            key=slot.material.name
            mats[key]+=float(area);rgb[key]=[round(float(v),5) for v in slot.material.diffuse_color[:3]]
    xyz=np.concatenate(points)
    result=dict(sha256=digest(path),group=group.name,vertices=len(xyz),
                minimum=xyz.min(0).tolist(),maximum=xyz.max(0).tolist(),
                swatches=[dict(slot=k,linear=rgb[k]) for k,_ in sorted(mats.items(),key=lambda kv:-kv[1])[:14]])
    print(code,len(xyz),xyz.min(0).round(2),xyz.max(0).round(2),result['swatches'][:3],flush=True)
    from mathutils.geometry import convex_hull_2d
    # Hull of the occupied cells, accurate to the V01 decimetre.
    cells=np.unique(np.round(xyz[:,:2],1),axis=0)
    result['envelope_xy']=cells[convex_hull_2d([tuple(v) for v in cells])].tolist()
    return result

if __name__=='__main__':
    OUT.write_text(json.dumps({c:read(c) for c in ['000052','000040','000291']},
                              ensure_ascii=False,indent=2)+'\n',encoding='utf8')
